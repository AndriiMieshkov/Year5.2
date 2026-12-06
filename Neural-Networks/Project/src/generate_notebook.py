#!/usr/bin/env python3
"""Run once to generate landmark_detection.ipynb."""

from pathlib import Path
import nbformat as nbf

nb = nbf.v4.new_notebook()
nb.metadata['kernelspec'] = {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}
nb.metadata['language_info'] = {'name': 'python', 'version': '3.11.0'}

M = nbf.v4.new_markdown_cell
C = nbf.v4.new_code_cell
cells = []

# ──────────────────────────────────────────────────────────────────────────────
# 0 · Title
# ──────────────────────────────────────────────────────────────────────────────
cells.append(M("""\
# Craniofacial Landmark Detection

**Dataset**: Necker–Enfants Malades clinical images — views: ear / face / profile
**Task**: predict (x, y) anatomical landmark coordinates from cropped images

Steps:
1. **EDA** — annotation quality, outlier detection, visualisation
2. **Baseline (HRNet-W18)** — load architecture from `kyuriy/bl-aidy`, HP search (LR grid), train with best LR
3. **Alternative models** — MobileNetV2 · ResNet50 · EfficientNet-B0, two-phase training (freeze → fine-tune)
4. **Full comparison** — MRE · SDR @ 2/4/8 px · FPS for all models

> **Kaggle**: enable *Internet* (Settings → Internet = On) for pretrained weight downloads."""))

# ──────────────────────────────────────────────────────────────────────────────
# 1 · Install
# ──────────────────────────────────────────────────────────────────────────────
cells.append(C("""\
import subprocess, sys

def _pip(*pkgs):
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', *pkgs])

_pip('timm', 'matplotlib', 'kagglehub')"""))

# ──────────────────────────────────────────────────────────────────────────────
# 2 · Imports
# ──────────────────────────────────────────────────────────────────────────────
cells.append(C("""\
import os, sys, glob, random, time, warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from pathlib import Path
class AttrDict(dict):
    # supports both cfg['KEY'] and cfg.KEY (equivalent to yacs CfgNode)
    __getattr__ = dict.__getitem__
    __setattr__ = dict.__setitem__
    __delattr__ = dict.__delitem__
from PIL import Image

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
import torchvision.models as models
import timm
import kagglehub

warnings.filterwarnings('ignore')
print(f'PyTorch {torch.__version__} | timm {timm.__version__}')"""))

# ──────────────────────────────────────────────────────────────────────────────
# 3 · Configuration
# ──────────────────────────────────────────────────────────────────────────────
cells.append(C("""\
SEED = 42
random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)

IS_KAGGLE = os.path.exists('/kaggle/working')
DATA_ROOT = Path(
    '/kaggle/input/datasets/andriimieshkov/aidy-craniofacial'
    '/data_for_HRNET_training_pseudonymized'
) if IS_KAGGLE else Path('data')

DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
print(f'Device : {DEVICE}\\nData   : {DATA_ROOT.resolve()}')

VIEW        = 'ear'          # 'ear' | 'face' | 'profile'
N_LM_MAP    = {'ear': 41, 'face': 105, 'profile': 73}
N_LANDMARKS = N_LM_MAP[VIEW]
INPUT_SIZE  = 256
BATCH_SIZE  = 32

LR_GRID       = [1e-4, 5e-4, 1e-3, 5e-3]
WD_GRID       = [1e-5, 1e-4, 1e-3]
N_HP_EPOCHS   = 10    # epochs per trial
PHASE1_EPOCHS = 20    # frozen backbone
PHASE2_EPOCHS = 40    # full fine-tune
WEIGHT_DECAY  = 1e-4  # updated after WD search"""))

# ──────────────────────────────────────────────────────────────────────────────
# EDA header
# ──────────────────────────────────────────────────────────────────────────────
cells.append(M("""\
## 1. Exploratory Data Analysis"""))

# EDA — stats
cells.append(C("""\
def load_df(view, split):
    return pd.read_csv(DATA_ROOT / view / f'{split}.csv', index_col=0)

print(f\"{'View':<10} {'Train':>8} {'Val':>8} {'Test':>8} {'Landmarks':>12}\")
print('-' * 50)
for v in ['ear', 'face', 'profile']:
    sz = [len(load_df(v, s)) for s in ('train', 'val', 'test')]
    print(f\"{v:<10} {sz[0]:>8} {sz[1]:>8} {sz[2]:>8} {N_LM_MAP[v]:>12}\")

df = load_df(VIEW, 'train')
cc = [c for c in df.columns if c.startswith('original_')]
xc = [c for c in cc if c.endswith('_x')];  yc = [c for c in cc if c.endswith('_y')]
ax = df[xc].values.flatten();  ay = df[yc].values.flatten()
xo = (np.abs(ax - ax.mean()) > 3*ax.std()).sum()
yo = (np.abs(ay - ay.mean()) > 3*ay.std()).sum()
print(f'\\n[{VIEW}]  NaN={df[cc].isna().sum().sum()}  '
      f'scale [{df["scale"].min():.2f}, {df["scale"].max():.2f}]  '
      f'3σ outliers x={xo} y={yo}')"""))

# EDA — density plots
cells.append(C("""\
fig, axes = plt.subplots(1, 3, figsize=(15, 5))
for ax, v in zip(axes, ['ear', 'face', 'profile']):
    df_ = load_df(v, 'train')
    xc_ = [c for c in df_.columns if c.startswith('original_') and c.endswith('_x')]
    yc_ = [c for c in df_.columns if c.startswith('original_') and c.endswith('_y')]
    xs = (df_[xc_].values - df_['center_w'].values[:, None]).flatten()
    ys = (df_[yc_].values - df_['center_h'].values[:, None]).flatten()
    ax.hexbin(xs, ys, gridsize=50, cmap='Blues', mincnt=1)
    ax.set_title(f'{v.capitalize()} – {N_LM_MAP[v]} landmarks  (n={len(df_)})')
    ax.set_xlabel('x – center_w (px)');  ax.set_ylabel('y – center_h (px)')
    ax.set_aspect('equal');  ax.grid(True, alpha=0.3)
plt.suptitle('Landmark density — train split (centered)', y=1.01)
plt.tight_layout();  plt.savefig('eda.png', dpi=100, bbox_inches='tight');  plt.show()"""))

# EDA — sample images
cells.append(C("""\
def show_samples(view, n=4):
    df_ = load_df(view, 'train').sample(frac=1, random_state=SEED).reset_index(drop=True)
    img_dir = DATA_ROOT / view / 'images'
    xc_ = [c for c in df_.columns if c.startswith('original_') and c.endswith('_x')]
    yc_ = [c for c in df_.columns if c.startswith('original_') and c.endswith('_y')]
    fig, axes = plt.subplots(1, n, figsize=(4*n, 4));  shown = 0
    for _, row in df_.iterrows():
        if shown >= n: break
        p = img_dir / row['image_name']
        if not p.exists(): continue
        img = np.array(Image.open(p).convert('RGB'))
        cr = row['scale']*200;  cx, cy = row['center_w'], row['center_h']
        axes[shown].imshow(img)
        axes[shown].add_patch(patches.Rectangle(
            (cx-cr/2, cy-cr/2), cr, cr, lw=2, edgecolor='red', facecolor='none'))
        axes[shown].scatter(row[xc_].values, row[yc_].values, s=5, c='lime', alpha=0.85)
        axes[shown].set_title(row['image_name'][:22], fontsize=7);  axes[shown].axis('off')
        shown += 1
    if shown == 0: print(f'No images at {img_dir}'); plt.close(); return
    plt.suptitle(f'{view.capitalize()} – GT landmarks (green) & crop box (red)')
    plt.tight_layout();  plt.savefig(f'samples_{view}.png', dpi=100, bbox_inches='tight');  plt.show()

for v in ['ear', 'face', 'profile']:
    show_samples(v)"""))

# ──────────────────────────────────────────────────────────────────────────────
# Dataset header
# ──────────────────────────────────────────────────────────────────────────────
cells.append(M("""\
## 2. Dataset & Data Pipeline

`crop_size = scale × 200` px · centred at `(center_w, center_h)` · resized to 256 × 256
Landmarks normalised to `[0, 1]` within the crop.  Augmentation: horizontal flip + brightness."""))

# LandmarkDataset
cells.append(C("""\
class LandmarkDataset(Dataset):
    _MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    _STD  = np.array([0.229, 0.224, 0.225], dtype=np.float32)

    def __init__(self, df, img_dir, n_lm, sz=INPUT_SIZE, augment=False):
        self.df = df.reset_index(drop=True);  self.img_dir = Path(img_dir)
        self.n_lm = n_lm;  self.sz = sz;  self.augment = augment
        self.xc = [f'original_{i}_x' for i in range(n_lm)]
        self.yc = [f'original_{i}_y' for i in range(n_lm)]

    def __len__(self): return len(self.df)

    def _crop(self, img, cx, cy, scale):
        cs = int(round(scale*200));  w, h = img.size
        l = int(round(cx-cs/2));  t = int(round(cy-cs/2))
        pl=max(0,-l); pt=max(0,-t); pr=max(0,l+cs-w); pb=max(0,t+cs-h)
        if pl or pt or pr or pb:
            cv = Image.new('RGB', (w+pl+pr, h+pt+pb), 0)
            cv.paste(img, (pl,pt));  img=cv;  l+=pl;  t+=pt
        crop = img.crop((l,t,l+cs,t+cs)).resize((self.sz,self.sz), Image.BILINEAR)
        return np.asarray(crop, dtype=np.uint8), l-pl, t-pt, cs

    def __getitem__(self, idx):
        row  = self.df.iloc[idx]
        img  = Image.open(self.img_dir / row['image_name']).convert('RGB')
        crop, cl, ct, cs = self._crop(img, row['center_w'], row['center_h'], row['scale'])
        xs = row[self.xc].values.astype(np.float32);  ys = row[self.yc].values.astype(np.float32)
        xn = np.clip((xs-cl)/cs, 0, 1);  yn = np.clip((ys-ct)/cs, 0, 1)
        if self.augment and random.random() < 0.5:
            crop = crop[:,::-1].copy();  xn = 1.0 - xn
        if self.augment and random.random() < 0.3:
            crop = np.clip(crop.astype(np.float32)*np.float32(random.uniform(0.8,1.2)),0,255).astype(np.uint8)
        img_t = torch.from_numpy(((crop.astype(np.float32)/255.0 - self._MEAN)/self._STD).transpose(2,0,1))
        lm    = torch.from_numpy(np.stack([xn,yn],axis=1).flatten())
        meta  = torch.tensor([row['scale'],cl,ct,cs], dtype=torch.float32)
        return img_t, lm, meta"""))

# DataLoaders
cells.append(C("""\
def make_loaders(view=VIEW):
    img_dir = DATA_ROOT / view / 'images';  n = N_LM_MAP[view]
    kw = dict(num_workers=4 if IS_KAGGLE else 0, pin_memory=torch.cuda.is_available())
    out = []
    for split, aug in [('train', True), ('val', False), ('test', False)]:
        ds = LandmarkDataset(load_df(view, split), img_dir, n, augment=aug)
        out.append(DataLoader(ds, batch_size=BATCH_SIZE, shuffle=(split=='train'), **kw))
    return out

train_loader, val_loader, test_loader = make_loaders()
imgs, targets, metas = next(iter(train_loader))
print(f'imgs {tuple(imgs.shape)} | targets {tuple(targets.shape)} range [{targets.min():.3f},{targets.max():.3f}]')"""))

# ──────────────────────────────────────────────────────────────────────────────
# Shared utilities (metrics + soft-argmax + training loop)
# ──────────────────────────────────────────────────────────────────────────────
cells.append(C("""\
# ── Loss ──────────────────────────────────────────────────────────────────────
def wing_loss(pred, target, w=10.0, eps=2.0):
    diff = (pred - target).abs()
    C = w * (1.0 - float(np.log(1.0 + w/eps)))
    return torch.where(diff < w, w*torch.log(1.0 + diff/eps), diff - C).mean()

# ── Metrics ───────────────────────────────────────────────────────────────────
@torch.no_grad()
def batch_mre(pred, target, crop_sizes):
    n = pred.shape[1]//2
    p = pred.view(-1,n,2);  t = target.view(-1,n,2);  cs = crop_sizes.view(-1,1,1)
    return ((p-t)*cs).pow(2).sum(-1).sqrt().mean().item()

@torch.no_grad()
def batch_sdr(pred, target, crop_sizes, thresholds=(2,4,8)):
    n = pred.shape[1]//2
    p = pred.view(-1,n,2);  t = target.view(-1,n,2);  cs = crop_sizes.view(-1,1,1)
    re = ((p-t)*cs).pow(2).sum(-1).sqrt()
    return {f'SDR@{thr}': (re<thr).float().mean().item()*100 for thr in thresholds}

def fps_benchmark(model, n_runs=300):
    model.eval().to(DEVICE)
    dummy = torch.randn(1, 3, INPUT_SIZE, INPUT_SIZE, device=DEVICE)
    with torch.no_grad():
        for _ in range(20): model(dummy)
    if DEVICE.type == 'cuda': torch.cuda.synchronize()
    t0 = time.perf_counter()
    with torch.no_grad():
        for _ in range(n_runs): model(dummy)
    if DEVICE.type == 'cuda': torch.cuda.synchronize()
    return n_runs / (time.perf_counter() - t0)

# ── Soft-argmax (heatmaps → normalised coords) ────────────────────────────────
def soft_argmax(hm):
    \"\"\"(B, N, H, W) heatmaps → (B, N*2) normalised [0,1] coordinates.\"\"\"
    B, N, H, W = hm.shape
    flat = hm.view(B, N, -1)
    soft = torch.softmax(flat * 100.0, dim=-1)
    xs = torch.linspace(0, 1, W, device=hm.device)
    ys = torch.linspace(0, 1, H, device=hm.device)
    yy, xx = torch.meshgrid(ys, xs, indexing='ij')
    xc = (soft * xx.flatten()).sum(-1)   # (B, N)
    yc = (soft * yy.flatten()).sum(-1)
    return torch.stack([xc, yc], dim=-1).reshape(B, -1)

# ── Training loop ─────────────────────────────────────────────────────────────
def run_epoch(model, loader, optimizer=None):
    training = optimizer is not None;  model.train(training)
    loss_sum = mre_sum = n = 0
    ctx = torch.enable_grad() if training else torch.no_grad()
    with ctx:
        for imgs, targets, metas in loader:
            imgs    = imgs.to(DEVICE, non_blocking=True)
            targets = targets.to(DEVICE, non_blocking=True)
            cs      = metas[:,3].to(DEVICE)
            preds   = model(imgs);  loss = wing_loss(preds, targets)
            if training:
                optimizer.zero_grad(set_to_none=True);  loss.backward()
                nn.utils.clip_grad_norm_(model.parameters(), 5.0);  optimizer.step()
            bs = len(imgs);  loss_sum += loss.item()*bs
            mre_sum += batch_mre(preds.detach(), targets, cs)*bs;  n += bs
    return loss_sum/n, mre_sum/n"""))

# ──────────────────────────────────────────────────────────────────────────────
# Baseline header
# ──────────────────────────────────────────────────────────────────────────────
cells.append(M("""\
## 3. Baseline — HRNet-W18

The Kaggle model hub package contains the full HRNet source code and ImageNet pretrained weights.
Steps:
1. Parse the view-specific YAML config
2. Instantiate `HRNet` from `lib/models/hrnet.py`
3. Load ImageNet pretrained weights (partial match, strict=False)
4. Wrap with a **soft-argmax** adapter so the output matches our evaluation protocol (B, N×2) normalised coords
5. Run LR hyperparameter search (frozen backbone)
6. Fine-tune with best LR using the same two-phase strategy as the alternatives"""))

# Baseline — download + load architecture
cells.append(C("""\
import yaml

# ── Download ──────────────────────────────────────────────────────────────────
model_path = kagglehub.model_download('kyuriy/bl-aidy/pyTorch/default')
hrnet_root = os.path.join(model_path, 'HRNet-Facial-Landmark-Detection')
print(f'HRNet root: {hrnet_root}')

# ── Add HRNet to import path ──────────────────────────────────────────────────
if hrnet_root not in sys.path:
    sys.path.insert(0, hrnet_root)

# ── Parse YAML config ─────────────────────────────────────────────────────────
cfg_path = os.path.join(hrnet_root, 'experiments', VIEW, f'{VIEW}.yaml')
with open(cfg_path) as f:
    raw_cfg = yaml.safe_load(f)

def to_attrdict(obj):
    \"\"\"Recursively convert dicts to AttrDict (supports both cfg.KEY and cfg['KEY']).\"\"\"
    if isinstance(obj, dict):
        return AttrDict({k: to_attrdict(v) for k, v in obj.items()})
    if isinstance(obj, list):
        return [to_attrdict(x) for x in obj]
    return obj

cfg = to_attrdict(raw_cfg)
cfg.MODEL.NUM_JOINTS = N_LANDMARKS   # override for current VIEW
print(f'Config loaded. NUM_JOINTS={cfg.MODEL.NUM_JOINTS}')
print(f'HEATMAP_SIZE={cfg.MODEL.HEATMAP_SIZE}  IMAGE_SIZE={cfg.MODEL.IMAGE_SIZE}')"""))

# Baseline — instantiate + load pretrained weights
cells.append(C("""\
baseline = None

try:
    from lib.models.hrnet import get_face_alignment_net

    # Build HRNet (random init at this point)
    hrnet_model = get_face_alignment_net(cfg).to(DEVICE)

    # Load ImageNet pretrained backbone weights (strict=False: skip head mismatches)
    pretrained_path = os.path.join(
        hrnet_root, 'hrnetv2_pretrained', 'hrnetv2_w18_imagenet_pretrained.pth')
    if os.path.exists(pretrained_path):
        sd_pre   = torch.load(pretrained_path, map_location='cpu')
        sd_model = hrnet_model.state_dict()
        matched  = {k: v for k, v in sd_pre.items()
                    if k in sd_model and sd_model[k].shape == v.shape}
        sd_model.update(matched)
        hrnet_model.load_state_dict(sd_model, strict=False)
        print(f'Loaded {len(matched)}/{len(sd_model)} weight tensors from ImageNet pretrained')
    else:
        print('[!] hrnetv2_w18_imagenet_pretrained.pth not found — random init')

    n_params = sum(p.numel() for p in hrnet_model.parameters()) / 1e6
    print(f'HRNet-W18 params: {n_params:.1f} M')

    # Wrap: HRNet outputs heatmaps (B, N, 64, 64) → soft-argmax → (B, N*2) coords
    class HRNetCoordNet(nn.Module):
        def __init__(self, hrnet): super().__init__();  self.hrnet = hrnet
        def forward(self, x): return soft_argmax(self.hrnet(x))

    baseline = HRNetCoordNet(hrnet_model)
    print('Baseline model ready.')

except Exception as exc:
    print(f'[!] HRNet loading failed: {exc}')
    print('    Proceeding without baseline.')"""))

# ──────────────────────────────────────────────────────────────────────────────
# HP search header
# ──────────────────────────────────────────────────────────────────────────────
cells.append(M("""\
## 4. Hyperparameter Search (HRNet baseline)

Two sequential grid searches on a **frozen backbone** (`N_HP_EPOCHS` epochs each trial, only `head` trainable):

1. **Learning rate** — `LR_GRID = [1e-4, 5e-4, 1e-3, 5e-3]`  (weight decay fixed at 1e-4)
2. **Weight decay** — `WD_GRID = [1e-5, 1e-4, 1e-3]`  (LR fixed at best from step 1)

Both best values are reused for all subsequent training."""))

# HP search — LR then WD on HRNet
cells.append(C("""\
BEST_LR = 1e-3   # fallback defaults
BEST_WD = 1e-4

if baseline is not None:
    # Save ImageNet pretrained state to reset between trials
    init_sd = {k: v.cpu().clone() for k, v in baseline.hrnet.state_dict().items()}

    def _freeze_head_only():
        for name, p in baseline.hrnet.named_parameters():
            p.requires_grad = name.startswith('head')
        return [p for p in baseline.parameters() if p.requires_grad]

    def _trial(lr, wd):
        baseline.hrnet.load_state_dict(init_sd);  baseline.to(DEVICE)
        trainable = _freeze_head_only()
        opt = optim.AdamW(trainable, lr=lr, weight_decay=wd)
        for _ in range(N_HP_EPOCHS):
            run_epoch(baseline, train_loader, optimizer=opt)
        _, mre = run_epoch(baseline, val_loader)
        return mre

    # ── Step 1: LR search ────────────────────────────────────────────────────
    lr_results = {}
    print(f'Step 1 — LR search  (WD=1e-04, {N_HP_EPOCHS} epochs each)')
    print('=' * 48)
    for lr_try in LR_GRID:
        mre = _trial(lr_try, 1e-4)
        lr_results[lr_try] = mre
        print(f'  LR={lr_try:.0e}   val_MRE={mre:.2f} px')
    BEST_LR = min(lr_results, key=lr_results.get)
    print(f'=> Best LR = {BEST_LR:.0e}  (val_MRE={lr_results[BEST_LR]:.2f} px)')

    # ── Step 2: WD search ────────────────────────────────────────────────────
    wd_results = {}
    print(f'\\nStep 2 — Weight-decay search  (LR={BEST_LR:.0e}, {N_HP_EPOCHS} epochs each)')
    print('=' * 48)
    for wd_try in WD_GRID:
        mre = _trial(BEST_LR, wd_try)
        wd_results[wd_try] = mre
        print(f'  WD={wd_try:.0e}   val_MRE={mre:.2f} px')
    BEST_WD = min(wd_results, key=wd_results.get)
    print(f'=> Best WD = {BEST_WD:.0e}  (val_MRE={wd_results[BEST_WD]:.2f} px)')

    WEIGHT_DECAY = BEST_WD   # update global used by two_phase_train

    # ── Plot both searches ───────────────────────────────────────────────────
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4))
    lrs = list(lr_results.keys());  ax1.semilogx(lrs, [lr_results[l] for l in lrs], 'o-', color='steelblue', ms=8)
    ax1.axvline(BEST_LR, color='red', ls='--', label=f'Best={BEST_LR:.0e}')
    ax1.set(xlabel='Learning Rate', ylabel='Val MRE (px)', title='Step 1 — LR search');  ax1.legend();  ax1.grid(alpha=0.3)
    wds = list(wd_results.keys());  ax2.semilogx(wds, [wd_results[w] for w in wds], 'o-', color='darkorange', ms=8)
    ax2.axvline(BEST_WD, color='red', ls='--', label=f'Best={BEST_WD:.0e}')
    ax2.set(xlabel='Weight Decay', ylabel='Val MRE (px)', title='Step 2 — WD search');  ax2.legend();  ax2.grid(alpha=0.3)
    plt.suptitle('Hyperparameter search — HRNet baseline (frozen backbone)', y=1.02)
    plt.tight_layout();  plt.savefig('hp_search.png', dpi=100, bbox_inches='tight');  plt.show()
    print(f'\\nFinal HP: LR={BEST_LR:.0e}  WD={BEST_WD:.0e}')
else:
    print(f'Baseline not loaded — using defaults LR={BEST_LR:.0e}  WD={BEST_WD:.0e}')"""))

# ──────────────────────────────────────────────────────────────────────────────
# Two-phase train utility
# ──────────────────────────────────────────────────────────────────────────────
cells.append(M("""\
## 5. Two-Phase Training

For every model (HRNet baseline + 3 alternatives):
- **Phase 1** (`PHASE1_EPOCHS` epochs, LR = `BEST_LR`): backbone frozen — fast convergence
- **Phase 2** (`PHASE2_EPOCHS` epochs, LR = `BEST_LR × 0.1`): full fine-tune — domain adaptation"""))

cells.append(C("""\
def two_phase_train(model, name, freeze_fn, unfreeze_fn,
                    epochs_p1=PHASE1_EPOCHS, epochs_p2=PHASE2_EPOCHS, best_lr=None):
    \"\"\"
    freeze_fn(model)   — callable that freezes the backbone
    unfreeze_fn(model) — callable that unfreezes all parameters
    \"\"\"
    if best_lr is None: best_lr = BEST_LR
    model = model.to(DEVICE)
    hist  = {'train_loss': [], 'val_loss': [], 'val_mre': [], 'phase_boundary': None}
    best_mre, best_sd = float('inf'), None

    def _phase(n_ep, lr):
        nonlocal best_mre, best_sd
        trainable = [p for p in model.parameters() if p.requires_grad]
        opt   = optim.AdamW(trainable, lr=lr, weight_decay=WEIGHT_DECAY)
        sched = optim.lr_scheduler.CosineAnnealingLR(opt, T_max=n_ep, eta_min=lr/100)
        for ep in range(1, n_ep+1):
            tl, _    = run_epoch(model, train_loader, optimizer=opt)
            vl, vmre = run_epoch(model, val_loader)
            sched.step()
            hist['train_loss'].append(tl);  hist['val_loss'].append(vl)
            hist['val_mre'].append(vmre)
            if vmre < best_mre:
                best_mre = vmre
                best_sd  = {k: v.cpu().clone() for k, v in model.state_dict().items()}
            if ep % 5 == 0 or ep == 1:
                tag = 'P1' if len(hist['val_mre']) <= n_ep else 'P2'
                print(f'  [{tag}] ep {ep:2d}/{n_ep}  val_MRE={vmre:.2f} px')

    print(f'\\nTraining {name}')
    freeze_fn(model)
    print(f'  Phase 1: frozen backbone  {epochs_p1} epochs  LR={best_lr:.0e}')
    _phase(epochs_p1, best_lr)
    hist['phase_boundary'] = len(hist['val_mre'])

    unfreeze_fn(model)
    print(f'  Phase 2: full fine-tune   {epochs_p2} epochs  LR={best_lr*0.1:.0e}')
    _phase(epochs_p2, best_lr * 0.1)

    model.load_state_dict(best_sd)
    ckpt = name.replace(' ','_') + '_best.pth'
    torch.save(best_sd, ckpt)
    print(f'  => Best val MRE = {best_mre:.2f} px  (saved {ckpt})')
    return model, hist"""))

# ──────────────────────────────────────────────────────────────────────────────
# Train HRNet baseline with best LR
# ──────────────────────────────────────────────────────────────────────────────
cells.append(C("""\
trained, histories = {}, {}

if baseline is not None:
    # Reset baseline to ImageNet pretrained weights before final training
    baseline.hrnet.load_state_dict(init_sd)

    def hrnet_freeze(m):
        for name, p in m.hrnet.named_parameters():
            p.requires_grad = name.startswith('head')

    def hrnet_unfreeze(m):
        for p in m.parameters(): p.requires_grad = True

    baseline, hist_bl = two_phase_train(baseline, 'HRNet-W18 (baseline)',
                                         hrnet_freeze, hrnet_unfreeze)
    trained['HRNet-W18'] = baseline;  histories['HRNet-W18'] = hist_bl"""))

# ──────────────────────────────────────────────────────────────────────────────
# Alternative models
# ──────────────────────────────────────────────────────────────────────────────
cells.append(M("""\
## 6. Alternative Models — MobileNetV2 · ResNet50 · EfficientNet-B0

Three pretrained CNN backbones, all using the same two-phase training as the baseline.
Comparison goal: accuracy vs. speed trade-off."""))

cells.append(C("""\
class LandmarkNet(nn.Module):
    def __init__(self, backbone: str, n_lm: int, pretrained: bool = True):
        super().__init__()
        self.backbone = backbone
        self.enc, feat = self._make_encoder(backbone, pretrained)
        self.pool = nn.AdaptiveAvgPool2d(1)
        h = min(512, feat//2)
        self.head = nn.Sequential(
            nn.Dropout(0.3), nn.Linear(feat, h), nn.ReLU(inplace=True),
            nn.Dropout(0.2), nn.Linear(h, n_lm*2),
        )

    def _make_encoder(self, backbone, pretrained):
        try: return self._build(backbone, pretrained)
        except Exception as e:
            if pretrained:
                print(f'[!] Pretrained unavailable ({type(e).__name__}). Using random init.')
                return self._build(backbone, False)
            raise

    def _build(self, backbone, pretrained):
        w = 'DEFAULT' if pretrained else None
        if backbone == 'mobilenet_v2':
            base = models.mobilenet_v2(weights=w);  return base.features, 1280
        elif backbone == 'resnet50':
            base = models.resnet50(weights=w)
            return nn.Sequential(*list(base.children())[:-2]), 2048
        elif backbone == 'efficientnet_b0':
            enc = timm.create_model('efficientnet_b0', pretrained=pretrained,
                                    num_classes=0, global_pool='avg')
            return enc, enc.num_features
        raise ValueError(backbone)

    def forward(self, x):
        f = self.enc(x)
        if self.backbone != 'efficientnet_b0': f = self.pool(f).flatten(1)
        return self.head(f)


ARCHITECTURES = ['mobilenet_v2', 'resnet50', 'efficientnet_b0']
ARCH_NAMES    = ['MobileNetV2',  'ResNet50', 'EfficientNet-B0']

print(f\"{'Model':<20} {'Params (M)':>12}\")
print('-' * 34)
for arch, name in zip(ARCHITECTURES, ARCH_NAMES):
    p = sum(x.numel() for x in LandmarkNet(arch, N_LANDMARKS, pretrained=False).parameters())
    print(f'{name:<20} {p/1e6:>12.1f}')"""))

# Train alternatives
cells.append(C("""\
def lm_freeze(m):
    for p in m.enc.parameters(): p.requires_grad = False

def lm_unfreeze(m):
    for p in m.parameters(): p.requires_grad = True

for arch, name in zip(ARCHITECTURES, ARCH_NAMES):
    model, hist = two_phase_train(LandmarkNet(arch, N_LANDMARKS), name, lm_freeze, lm_unfreeze)
    trained[name] = model;  histories[name] = hist"""))

# Plot curves
cells.append(C("""\
n_models = len(histories)
colors = plt.cm.tab10(np.linspace(0, 0.9, n_models))
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

for (mname, hist), c in zip(histories.items(), colors):
    ep = range(1, len(hist['val_mre'])+1)
    ax1.plot(ep, hist['train_loss'], c=c, label=f'{mname} train')
    ax1.plot(ep, hist['val_loss'],   c=c, ls='--')
    ax2.plot(ep, hist['val_mre'],    c=c, label=mname)
    pb = hist.get('phase_boundary')
    if pb: ax2.axvline(pb, c=c, ls=':', alpha=0.5)

for ax, ttl, yl in [(ax1, 'Wing Loss', 'Loss'), (ax2, f'Val MRE — {VIEW}', 'MRE (px)')]:
    ax.set_title(ttl);  ax.set_xlabel('Epoch');  ax.set_ylabel(yl)
    ax.legend(fontsize=7);  ax.grid(True, alpha=0.3)
plt.tight_layout();  plt.savefig('training_curves.png', dpi=100, bbox_inches='tight');  plt.show()"""))

# ──────────────────────────────────────────────────────────────────────────────
# Results
# ──────────────────────────────────────────────────────────────────────────────
cells.append(M("""\
## 7. Results & Comparison

Full evaluation on the held-out **test set**. Dotted vertical lines in the training curves mark Phase 1→2 transitions."""))

cells.append(C("""\
@torch.no_grad()
def evaluate(model, loader):
    model.eval()
    ps, ts, cs = [], [], []
    for imgs, targets, metas in loader:
        ps.append(model(imgs.to(DEVICE)));  ts.append(targets.to(DEVICE))
        cs.append(metas[:,3].to(DEVICE))
    p = torch.cat(ps);  t = torch.cat(ts);  c = torch.cat(cs)
    return {'MRE': batch_mre(p,t,c), **batch_sdr(p,t,c)}

results, fps_res = {}, {}
for name, model in trained.items():
    results[name] = evaluate(model, test_loader)
    fps_res[name] = fps_benchmark(model)

n_test = len(test_loader.dataset)
print(f'\\nTest set — view: {VIEW}  ({n_test} images)')
print('=' * 74)
print(f\"{'Model':<22} {'MRE(px)':>9} {'SDR@2%':>8} {'SDR@4%':>8} {'SDR@8%':>8} {'FPS':>8}\")
print('-' * 70)
for name in list(trained.keys()):
    r = results[name]
    mre_v=r['MRE']; s2=r['SDR@2']; s4=r['SDR@4']; s8=r['SDR@8']; fps_v=fps_res[name]
    marker = '  ← baseline' if name == 'HRNet-W18' else ''
    print(f'{name:<22} {mre_v:>9.2f} {s2:>7.1f}% {s4:>7.1f}% {s8:>7.1f}% {fps_v:>7.1f}{marker}')

if results:
    best_acc = min(results, key=lambda k: results[k]['MRE'])
    best_spd = max(fps_res, key=fps_res.get)
    print(f'\\nBest accuracy : {best_acc}  (MRE={results[best_acc]["MRE"]:.2f} px)')
    print(f'Best speed    : {best_spd}  ({fps_res[best_spd]:.0f} FPS)')"""))

# Prediction visualisation
cells.append(C("""\
@torch.no_grad()
def show_predictions(model, loader, title='', n=6):
    model.eval()
    imgs, targets, _ = next(iter(loader))
    preds = model(imgs[:n].to(DEVICE)).cpu()
    MEAN = np.array([0.485, 0.456, 0.406]);  STD = np.array([0.229, 0.224, 0.225])
    fig, axes = plt.subplots(2, 3, figsize=(12, 8))
    for i, ax in enumerate(axes.flatten()):
        if i >= n: ax.axis('off'); continue
        img  = np.clip(imgs[i].permute(1,2,0).numpy()*STD + MEAN, 0, 1)
        gt   = targets[i].numpy().reshape(-1,2) * INPUT_SIZE
        pred = preds[i].numpy().reshape(-1,2) * INPUT_SIZE
        ax.imshow(img)
        ax.scatter(gt[:,0],   gt[:,1],   s=6, c='lime', alpha=0.85, label='GT')
        ax.scatter(pred[:,0], pred[:,1], s=6, c='red',  alpha=0.85, label='Pred')
        ax.legend(fontsize=7, markerscale=2);  ax.axis('off')
    plt.suptitle(title, fontsize=12);  plt.tight_layout()
    plt.savefig('predictions.png', dpi=100, bbox_inches='tight');  plt.show()

if results:
    best_name = min(results, key=lambda k: results[k]['MRE'])
    show_predictions(trained[best_name], test_loader,
                     title=f'Best: {best_name}  MRE={results[best_name]["MRE"]:.2f} px')"""))

# ──────────────────────────────────────────────────────────────────────────────
# Conclusions
# ──────────────────────────────────────────────────────────────────────────────
cells.append(M("""\
## 8. Conclusions

Comparison of all four models on accuracy (MRE, SDR) and inference speed (FPS)."""))

cells.append(C("""\
RT_THRESHOLD = 30   # FPS threshold for real-time capability

if results:
    sorted_acc = sorted(results.items(), key=lambda x: x[1]['MRE'])
    sorted_fps = sorted(fps_res.items(),  key=lambda x: -x[1])

    best_acc, best_acc_r = sorted_acc[0]
    best_spd, best_spd_f = sorted_fps[0]
    rt_models = [n for n, f in fps_res.items() if f >= RT_THRESHOLD]

    print('=' * 62)
    print('CONCLUSIONS')
    print('=' * 62)

    print(f'\\n1. Most accurate model: {best_acc}')
    print(f'   MRE={best_acc_r["MRE"]:.2f} px  '
          f'SDR@2={best_acc_r["SDR@2"]:.1f}%  '
          f'SDR@4={best_acc_r["SDR@4"]:.1f}%  '
          f'SDR@8={best_acc_r["SDR@8"]:.1f}%')

    print(f'\\n2. Fastest model: {best_spd}  ({best_spd_f:.0f} FPS)')

    if rt_models:
        print(f'\\n3. Real-time capable models (>={RT_THRESHOLD} FPS):')
        for n in rt_models:
            print(f'   {n:<22}  {fps_res[n]:.0f} FPS  MRE={results[n]["MRE"]:.2f} px')
    else:
        print(f'\\n3. No model reaches {RT_THRESHOLD} FPS — real-time use not feasible on this hardware.')

    print('\\n4. Accuracy vs. speed trade-off:')
    for name, _ in sorted_acc:
        flag = '<-- best accuracy' if name == best_acc else ('<-- highest FPS' if name == best_spd else '')
        print(f'   {name:<22}  MRE={results[name]["MRE"]:5.2f} px  {fps_res[name]:6.0f} FPS  {flag}')

    print('\\n5. Summary:')
    if best_acc == best_spd:
        print(f'   {best_acc} is best in both accuracy and speed.')
    else:
        print(f'   For highest accuracy: {best_acc} (MRE={results[best_acc]["MRE"]:.2f} px).')
        print(f'   For highest speed:    {best_spd} ({fps_res[best_spd]:.0f} FPS).')
        if rt_models and best_acc not in rt_models:
            rt_accurate = min(rt_models, key=lambda n: results[n]['MRE'])
            print(f'   Best real-time model: {rt_accurate} '
                  f'(MRE={results[rt_accurate]["MRE"]:.2f} px, {fps_res[rt_accurate]:.0f} FPS).')
else:
    print('No results computed yet.')"""))

# ──────────────────────────────────────────────────────────────────────────────
# Write notebook
# ──────────────────────────────────────────────────────────────────────────────
nb.cells = cells
out = Path(__file__).parent / 'landmark_detection.ipynb'
with open(out, 'w', encoding='utf-8') as f:
    nbf.write(nb, f)
print(f'Written: {out}  ({len(cells)} cells)')
