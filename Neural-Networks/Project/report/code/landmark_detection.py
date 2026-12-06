"""
Landmark Detection for Craniofacial Syndromes
Key algorithm implementations for the project report.
"""

import math
import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision.transforms as T
import torchvision.transforms.functional as TF
from torch.utils.data import Dataset
import timm
import pandas as pd
import numpy as np
from PIL import Image


# =============================================================================
# SECTION 1: Dataset pipeline - crop and normalise landmarks
# =============================================================================

class LandmarkDataset(Dataset):
    """Dataset for anatomical landmark detection (ear / face / profile views)."""

    def __init__(self, csv_path, img_dir, n_landmarks, augment=False):
        self.df = pd.read_csv(csv_path)
        self.img_dir = img_dir
        self.n_landmarks = n_landmarks
        self.augment = augment

        coord_cols = []
        for i in range(n_landmarks):
            coord_cols += [f"original_{i}_x", f"original_{i}_y"]
        self.coord_cols = coord_cols

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        img_path = f"{self.img_dir}/{row['image_name']}"
        image = Image.open(img_path).convert("RGB")

        scale = float(row["scale"])
        cw = float(row["center_w"])
        ch = float(row["center_h"])

        # Crop size in original image pixels
        crop_size = scale * 200.0

        # Crop the region of interest centred at (cw, ch)
        half = crop_size / 2.0
        left   = int(round(cw - half))
        top    = int(round(ch - half))
        right  = int(round(cw + half))
        bottom = int(round(ch + half))
        image = TF.crop(image, top, left, bottom - top, right - left)

        # Resize cropped region to 256x256
        image = image.resize((256, 256), Image.BILINEAR)

        # Read raw (original-space) landmark coordinates
        coords = row[self.coord_cols].values.astype(np.float32)
        coords = coords.reshape(-1, 2)  # (N, 2)

        # Normalise coordinates to [0, 1] within the crop
        coords[:, 0] = (coords[:, 0] - left) / crop_size
        coords[:, 1] = (coords[:, 1] - top)  / crop_size

        # Optional augmentation: horizontal flip + brightness / contrast jitter
        if self.augment:
            if torch.rand(1).item() < 0.5:
                image = TF.hflip(image)
                coords[:, 0] = 1.0 - coords[:, 0]
            image = T.ColorJitter(
                brightness=0.2, contrast=0.2
            )(image)

        image = TF.to_tensor(image)
        image = TF.normalize(image,
                             mean=[0.485, 0.456, 0.406],
                             std=[0.229, 0.224, 0.225])

        # Flat target vector of length 2*N
        target = torch.tensor(coords.flatten(), dtype=torch.float32)
        return image, target, torch.tensor(crop_size, dtype=torch.float32)


# =============================================================================
# SECTION 2: Loss function and evaluation metrics
# =============================================================================

def wing_loss(pred, target, w=10.0, eps=2.0):
    """
    Wing loss (Feng et al., CVPR 2018).

    For each coordinate difference x:
        W(x) = w * ln(1 + |x| / eps)      if |x| < w
               |x| - C                    otherwise
    where C = w - w * ln(1 + w / eps).

    Args:
        pred   : (B, 2N) predicted normalised coordinates
        target : (B, 2N) ground-truth normalised coordinates
        w      : wing width parameter (default 10.0)
        eps    : curvature parameter (default 2.0)

    Returns:
        Scalar mean loss over all elements.
    """
    C = w - w * math.log(1.0 + w / eps)
    diff = torch.abs(pred - target)
    loss = torch.where(
        diff < w,
        w * torch.log(1.0 + diff / eps),
        diff - C
    )
    return loss.mean()


def batch_mre(pred, target, crop_sizes):
    """
    Mean Radial Error (MRE) in original pixel space.

    pred, target : (B, 2N) normalised coordinates in [0, 1]
    crop_sizes   : (B,)   crop size in pixels for each sample

    Returns:
        Scalar MRE averaged over all samples and landmarks.
    """
    B = pred.shape[0]
    N = pred.shape[1] // 2

    # Reshape to (B, N, 2) and convert to pixel distances
    p = pred.view(B, N, 2)
    t = target.view(B, N, 2)
    s = crop_sizes.view(B, 1, 1)              # broadcast over N and xy

    radial = torch.norm((p - t) * s, dim=2)  # (B, N)
    return radial.mean().item()


def batch_sdr(pred, target, crop_sizes, threshold):
    """
    Success Detection Rate (SDR) at a pixel threshold.

    Returns percentage of landmarks whose radial error < threshold.
    """
    B = pred.shape[0]
    N = pred.shape[1] // 2

    p = pred.view(B, N, 2)
    t = target.view(B, N, 2)
    s = crop_sizes.view(B, 1, 1)

    radial = torch.norm((p - t) * s, dim=2)  # (B, N)
    rate = (radial < threshold).float().mean().item() * 100.0
    return rate


# =============================================================================
# SECTION 3: Model architectures
# =============================================================================

class SoftArgmax(nn.Module):
    """
    Differentiable soft-argmax over a (B, N, H, W) heatmap tensor.

    Applies softmax with temperature T over the spatial dimensions,
    then computes the expected (x, y) position:
        x_hat = sum_{u,v}  u  * softmax(T * H)_{u,v}
        y_hat = sum_{u,v}  v  * softmax(T * H)_{u,v}

    Returns normalised coordinates in [0, 1], shape (B, 2N).
    """

    def __init__(self, temperature=100.0):
        super().__init__()
        self.T = temperature

    def forward(self, hm):
        B, N, H, W = hm.shape
        # Flatten spatial dims and apply temperature-scaled softmax
        hm_flat = (hm * self.T).view(B, N, -1)
        weights = F.softmax(hm_flat, dim=-1).view(B, N, H, W)

        # Coordinate grids normalised to [0, 1]
        ys = torch.linspace(0, 1, H, device=hm.device)
        xs = torch.linspace(0, 1, W, device=hm.device)
        grid_y, grid_x = torch.meshgrid(ys, xs, indexing="ij")

        x_hat = (weights * grid_x).sum(dim=(2, 3))  # (B, N)
        y_hat = (weights * grid_y).sum(dim=(2, 3))  # (B, N)

        # Interleave x, y -> (B, 2N) matching the target layout
        coords = torch.stack([x_hat, y_hat], dim=2).view(B, 2 * N)
        return coords


class LandmarkNet(nn.Module):
    """
    CNN backbone with a regression head for direct coordinate prediction.

    Supports: mobilenetv2_100, resnet50, efficientnet_b0 (via timm).
    The classification head is removed; a custom regression head is attached.
    """

    def __init__(self, backbone_name: str, n_landmarks: int, pretrained=True):
        super().__init__()
        self.backbone = timm.create_model(
            backbone_name,
            pretrained=pretrained,
            num_classes=0,      # remove classification head
            global_pool="avg"
        )
        in_features = self.backbone.num_features

        # Regression head: Dropout -> Linear -> ReLU -> Dropout -> Linear(2N)
        self.head = nn.Sequential(
            nn.Dropout(p=0.3),
            nn.Linear(in_features, 512),
            nn.ReLU(inplace=True),
            nn.Dropout(p=0.2),
            nn.Linear(512, n_landmarks * 2),
            nn.Sigmoid()        # clamp output to (0, 1)
        )

    def forward(self, x):
        features = self.backbone(x)   # (B, in_features)
        coords   = self.head(features) # (B, 2*N)
        return coords


class HRNetWrapper(nn.Module):
    """
    Wraps an HRNet-W18 model (heatmap output) with a soft-argmax adapter
    to produce normalised (x, y) coordinates compatible with Wing loss.
    """

    def __init__(self, hrnet, n_landmarks: int, temperature=100.0):
        super().__init__()
        self.hrnet = hrnet
        self.soft_argmax = SoftArgmax(temperature=temperature)
        self.n_landmarks = n_landmarks

    def forward(self, x):
        hm = self.hrnet(x)              # (B, N, 64, 64)
        hm = hm[:, :self.n_landmarks]   # trim extra channels if needed
        coords = self.soft_argmax(hm)   # (B, 2N)
        return coords


# =============================================================================
# SECTION 4: Two-phase training procedure
# =============================================================================

def two_phase_train(
    model,
    train_loader,
    val_loader,
    n_landmarks,
    device,
    phase1_epochs=20,
    phase2_epochs=40,
    lr_phase1=5e-4,
    lr_phase2=5e-5,
    weight_decay=1e-5,
):
    """
    Two-phase training:
      Phase 1 - backbone frozen, only the regression head is updated (20 epochs).
      Phase 2 - all layers unfrozen, full fine-tuning (40 epochs).
    Both phases use AdamW with cosine-annealing learning-rate schedule.
    """
    model.to(device)

    # ---- Phase 1: freeze backbone, train head only -------------------------
    if hasattr(model, "backbone"):
        for p in model.backbone.parameters():
            p.requires_grad_(False)
        trainable = list(model.head.parameters())
    else:
        # HRNet wrapper: freeze encoder, keep soft-argmax (no extra params)
        for p in model.hrnet.parameters():
            p.requires_grad_(False)
        trainable = [p for p in model.parameters() if p.requires_grad]

    optimizer = torch.optim.AdamW(
        trainable, lr=lr_phase1, weight_decay=weight_decay
    )
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
        optimizer, T_max=phase1_epochs
    )

    best_val_mre = float("inf")
    best_state   = None

    for epoch in range(phase1_epochs):
        model.train()
        for imgs, targets, crop_sizes in train_loader:
            imgs, targets = imgs.to(device), targets.to(device)
            preds = model(imgs)
            loss  = wing_loss(preds, targets)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        scheduler.step()

        val_mre = _evaluate(model, val_loader, device)
        if val_mre < best_val_mre:
            best_val_mre = val_mre
            best_state   = {k: v.cpu().clone()
                            for k, v in model.state_dict().items()}

    # ---- Phase 2: unfreeze all, fine-tune with smaller LR -----------------
    for p in model.parameters():
        p.requires_grad_(True)

    optimizer = torch.optim.AdamW(
        model.parameters(), lr=lr_phase2, weight_decay=weight_decay
    )
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
        optimizer, T_max=phase2_epochs
    )

    for epoch in range(phase2_epochs):
        model.train()
        for imgs, targets, crop_sizes in train_loader:
            imgs, targets = imgs.to(device), targets.to(device)
            preds = model(imgs)
            loss  = wing_loss(preds, targets)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        scheduler.step()

        val_mre = _evaluate(model, val_loader, device)
        if val_mre < best_val_mre:
            best_val_mre = val_mre
            best_state   = {k: v.cpu().clone()
                            for k, v in model.state_dict().items()}

    model.load_state_dict(best_state)
    return model, best_val_mre


def _evaluate(model, loader, device):
    """Helper: compute MRE on a data loader (no grad)."""
    model.eval()
    total_mre = 0.0
    n_batches = 0
    with torch.no_grad():
        for imgs, targets, crop_sizes in loader:
            imgs     = imgs.to(device)
            targets  = targets.to(device)
            crop_sizes = crop_sizes.to(device)
            preds    = model(imgs)
            total_mre += batch_mre(preds, targets, crop_sizes)
            n_batches += 1
    return total_mre / max(n_batches, 1)
