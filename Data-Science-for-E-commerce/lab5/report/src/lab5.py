"""
Лабораторна робота 5 – Рівень III (9 балів)
Реалізовано ТРИ групи технічних вимог:
  Група 1 – кластеризація даних часового ряду (курс USD/UAH, API НБУ):
             k-means + ієрархічна кластеризація + SVM класифікація
  Група 2 – кластеризація цифрового зображення за кольоровою ознакою (k-means)
  Група 3 – підрахунок об'єктів на цифровому зображенні

Залежності: requests, numpy, matplotlib, scikit-learn, scipy, Pillow
"""

import os
os.environ.setdefault('OMP_NUM_THREADS', '1')
import datetime
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import requests
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.svm import SVC
from sklearn.model_selection import train_test_split
from sklearn.metrics import (silhouette_score, confusion_matrix,
                             classification_report, ConfusionMatrixDisplay)
from scipy.cluster.hierarchy import dendrogram, linkage
from scipy import ndimage

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results')
os.makedirs(RESULTS_DIR, exist_ok=True)


def _save(fig, name):
    fig.savefig(os.path.join(RESULTS_DIR, name), dpi=100, bbox_inches='tight')
    plt.close(fig)
    print(f"  Збережено → results/{name}")


# ══════════════════════════════════════════════════════════════════════════════
# ГРУПА 1 – кластеризація даних часового ряду (курс USD/UAH, API НБУ)
# Методи: k-means, ієрархічна кластеризація, SVM
# ══════════════════════════════════════════════════════════════════════════════

def fetch_nbu_usd(n_days=60):
    """Завантажує курс USD/UAH з API НБУ за останні n_days банківських днів."""
    rows = []
    today = datetime.date.today()
    attempts = 0
    d = today
    while len(rows) < n_days and attempts < n_days + 30:
        url = (f'https://bank.gov.ua/NBUStatService/v1/statdirectory/'
               f'exchange?valcode=USD&date={d.strftime("%Y%m%d")}&json')
        try:
            resp = requests.get(url, timeout=10)
            data = resp.json()
            if data:
                rows.append({'date': d, 'rate': data[0]['rate']})
        except Exception as e:
            print(f"  [warn] {d}: {e}")
        d -= datetime.timedelta(days=1)
        attempts += 1
    rows.reverse()
    rates = np.array([r['rate'] for r in rows])
    print(f"  Завантажено {len(rates)} записів USD/UAH з API НБУ")
    return rates


def build_features(rates, window=10):
    """7 ознак часового ряду: курс, дохідність, ковзні статистики."""
    n = len(rates)
    features = []
    for i in range(window, n):
        w = rates[i - window:i]
        ret = (rates[i] - rates[i-1]) / rates[i-1] if rates[i-1] != 0 else 0
        features.append([
            rates[i],
            ret,
            np.mean(w),
            np.std(w),
            np.min(w),
            np.max(w),
            np.max(w) - np.min(w),
        ])
    return np.array(features)


def elbow_plot(X_sc):
    inertias, ks = [], range(2, 9)
    for k in ks:
        inertias.append(KMeans(n_clusters=k, random_state=42, n_init=10).fit(X_sc).inertia_)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(list(ks), inertias, 'bo-')
    ax.set_xlabel('Кількість кластерів k')
    ax.set_ylabel('Інерція')
    ax.set_title('Метод ліктя для K-means (USD/UAH, API НБУ)')
    _save(fig, 'lab5_elbow.png')


def kmeans_cluster(X_sc, k=3):
    km = KMeans(n_clusters=k, random_state=42, n_init=10)
    labels = km.fit_predict(X_sc)
    sil = silhouette_score(X_sc, labels)
    print(f"  K-means (k={k}): silhouette = {sil:.4f}")
    return labels, sil, km


def hierarchical_cluster(X_sc, n_clusters=3):
    hc = AgglomerativeClustering(n_clusters=n_clusters)
    labels = hc.fit_predict(X_sc)
    sil = silhouette_score(X_sc, labels)
    print(f"  Ієрархічна (k={n_clusters}): silhouette = {sil:.4f}")
    sample = X_sc[:min(80, len(X_sc))]
    Z = linkage(sample, method='ward')
    fig, ax = plt.subplots(figsize=(12, 4))
    dendrogram(Z, ax=ax, truncate_mode='lastp', p=20)
    ax.set_title('Дендрограма ієрархічної кластеризації (Ward, n=80)')
    fig.tight_layout()
    _save(fig, 'lab5_dendrogram.png')
    return labels, sil


def svm_classify(X_sc, labels):
    X_tr, X_te, y_tr, y_te = train_test_split(
        X_sc, labels, test_size=0.2, random_state=42)
    clf = SVC(kernel='rbf', C=1.0, gamma='scale', random_state=42)
    clf.fit(X_tr, y_tr)
    y_pred = clf.predict(X_te)
    print("\n  === SVM (Група 1): звіт класифікації ===")
    print(classification_report(y_te, y_pred, zero_division=0))
    fig, ax = plt.subplots(figsize=(5, 4))
    ConfusionMatrixDisplay(confusion_matrix(y_te, y_pred)).plot(ax=ax)
    ax.set_title('SVM – матриця плутанини')
    _save(fig, 'lab5_svm_cm.png')


def group1():
    print("--- Група 1: кластеризація часового ряду USD/UAH ---")
    rates = fetch_nbu_usd(n_days=60)
    X = build_features(rates, window=10)
    scaler = StandardScaler()
    X_sc = scaler.fit_transform(X)

    elbow_plot(X_sc)

    km_labels, km_sil, km_model = kmeans_cluster(X_sc, k=3)

    fig, ax = plt.subplots(figsize=(8, 5))
    sc = ax.scatter(X_sc[:, 0], X_sc[:, 1], c=km_labels, cmap='tab10', s=15)
    ax.scatter(km_model.cluster_centers_[:, 0], km_model.cluster_centers_[:, 1],
               marker='x', s=100, linewidths=2, color='black', label='Центроїди')
    ax.set_xlabel('КурсНБУ (scaled)')
    ax.set_ylabel('Дохідність (scaled)')
    ax.set_title('K-means кластери: USD/UAH (ознаки 0 vs 1)')
    ax.legend()
    fig.colorbar(sc, ax=ax, label='Cluster')
    _save(fig, 'lab5_kmeans.png')

    hc_labels, hc_sil = hierarchical_cluster(X_sc, n_clusters=3)
    svm_classify(X_sc, km_labels)

    print(f"\n  K-means silhouette:      {km_sil:.4f}")
    print(f"  Ієрархічна silhouette:   {hc_sil:.4f}")
    return km_sil, hc_sil


# ══════════════════════════════════════════════════════════════════════════════
# ГРУПА 2 – кластеризація зображення за кольоровою ознакою (k-means, RGB)
# Зображення: синтетичне (4 кольорові зони)
# ══════════════════════════════════════════════════════════════════════════════

def _make_color_image():
    """Синтетичне зображення з 4 кольоровими зонами + шум."""
    rng = np.random.default_rng(0)
    img = np.zeros((200, 200, 3), dtype=np.uint8)
    img[:100, :100] = [220, 50,  50]
    img[:100, 100:] = [50,  200, 50]
    img[100:, :100] = [50,  50,  220]
    img[100:, 100:] = [220, 200, 50]
    noise = rng.integers(-15, 16, img.shape, dtype=np.int16)
    img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    return img


def group2(k=4):
    """
    Кластеризація зображення за кольоровими ознаками.
    Формула K-means: мінімізація J = Σ_k Σ_{p∈C_k} ||p_rgb − μ_k||²
    """
    print("\n--- Група 2: кластеризація зображення за кольором ---")
    from PIL import Image, ImageEnhance

    img_arr = _make_color_image()
    # Покращення якості: підвищення контрасту
    img_pil = ImageEnhance.Contrast(Image.fromarray(img_arr)).enhance(1.4)
    img_arr = np.array(img_pil)
    print("  Використовується синтетичне зображення (4 кольорові зони + шум)")

    h, w, c = img_arr.shape
    pixels = img_arr.reshape(-1, c).astype(float)

    km = KMeans(n_clusters=k, random_state=42, n_init=10)
    km.fit(pixels)
    labels = km.labels_
    centers = km.cluster_centers_.astype(np.uint8)

    step = max(1, len(pixels) // 5000)
    sil = silhouette_score(pixels[::step], labels[::step])
    print(f"  K-means (k={k}): silhouette = {sil:.4f}")
    print(f"  Центроїди (RGB): {[tuple(int(v) for v in row) for row in centers]}")

    segmented = centers[labels].reshape(h, w, c)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].imshow(img_arr)
    axes[0].set_title('Вхідне зображення (покращена якість)')
    axes[0].axis('off')
    axes[1].imshow(segmented)
    axes[1].set_title(f'Сегментоване (k={k} кольорових кластери)')
    axes[1].axis('off')
    fig.suptitle('Група 2: кластеризація за кольоровою ознакою (K-means, RGB)')
    fig.tight_layout()
    _save(fig, 'lab5_image_clusters.png')
    return sil


# ══════════════════════════════════════════════════════════════════════════════
# ГРУПА 3 – підрахунок об'єктів на цифровому зображенні
# Метод: grayscale → Gaussian blur → бінаризація → морфологічне замикання
#         → зв'язані компоненти (scipy.ndimage.label)
# ══════════════════════════════════════════════════════════════════════════════

def _make_objects_image():
    """Синтетичне зображення з 6 круглими об'єктами."""
    img = np.zeros((200, 200), dtype=np.uint8)
    for (cx, cy, r) in [(35, 35, 18), (100, 35, 22), (165, 35, 16),
                        (50, 150, 20), (130, 155, 25), (175, 145, 14)]:
        Y, X = np.ogrid[:200, :200]
        img[(X - cx)**2 + (Y - cy)**2 <= r**2] = 220
    return img


def group3(threshold=100, min_size=50):
    """
    Підрахунок об'єктів:
      1. Gaussian blur (фільтрація шуму)
      2. Порогова бінаризація: B(x,y) = 1 якщо I(x,y) > T
      3. Морфологічне замикання (заповнення дрібних дір)
      4. scipy.ndimage.label → зв'язані компоненти
    """
    print("\n--- Група 3: підрахунок об'єктів на зображенні ---")
    from PIL import Image, ImageFilter

    img_arr = _make_objects_image()
    print("  Використовується синтетичне зображення (6 кругів)")

    img_pil = Image.fromarray(img_arr).filter(ImageFilter.GaussianBlur(radius=2))
    img_filtered = np.array(img_pil)

    binary = img_filtered > threshold
    binary = ndimage.binary_closing(binary, structure=np.ones((5, 5)))

    labeled, n_raw = ndimage.label(binary)
    sizes = ndimage.sum(binary, labeled, range(1, n_raw + 1))
    n_objects = int(np.sum(np.array(sizes) >= min_size))

    print(f"  Поріг бінаризації: {threshold}")
    print(f"  Компонент знайдено: {n_raw}, після фільтрації (≥{min_size} px): {n_objects}")

    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    axes[0].imshow(img_arr, cmap='gray')
    axes[0].set_title('Оригінал (grayscale)')
    axes[0].axis('off')
    axes[1].imshow(binary, cmap='gray')
    axes[1].set_title(f'Бінарне (поріг={threshold})')
    axes[1].axis('off')
    axes[2].imshow(labeled, cmap='nipy_spectral')
    axes[2].set_title(f'Компоненти: {n_objects} об\'єктів')
    axes[2].axis('off')
    fig.suptitle('Група 3: підрахунок об\'єктів (бінаризація + зв\'язані компоненти)')
    fig.tight_layout()
    _save(fig, 'lab5_object_count.png')
    return n_objects


# ══════════════════════════════════════════════════════════════════════════════
# Головна функція
# ══════════════════════════════════════════════════════════════════════════════

def main():
    print("=== Лабораторна робота 5 – Рівень III (три групи технічних вимог) ===\n")
    km_sil, hc_sil = group1()
    g2_sil = group2()
    n_obj = group3()
    print(f"\n=== Підсумок ===")
    print(f"  Група 1 – K-means silhouette: {km_sil:.4f}, Ієрархічна: {hc_sil:.4f}")
    print(f"  Група 2 – Силует кластеризації зображення: {g2_sil:.4f}")
    print(f"  Група 3 – Підраховано об'єктів: {n_obj}")
    print("\nГотово. Графіки збережено в папці lab5/report/results/")


if __name__ == '__main__':
    main()
