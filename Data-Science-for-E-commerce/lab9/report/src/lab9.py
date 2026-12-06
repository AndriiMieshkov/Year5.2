"""
Лабораторна робота 9 – Рівень I + Бонус
"""
import os
import math
import requests
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results')
os.makedirs(RESULTS_DIR, exist_ok=True)

# HIFLD public API – fire stations dataset (Texas, 300 records)
HIFLD_BASE = (
    'https://services2.arcgis.com/C8EMgrsFcRFL6LrL/arcgis/rest/services/'
    'Fire_Stations/FeatureServer/0/query'
)
HIFLD_PARAMS = {
    'where':             "STATE='TX'",
    'outFields':         'OBJECTID,NAME,CITY,COUNTY,X,Y',
    'returnGeometry':    'false',
    'outSR':             '4326',
    'f':                 'json',
    'resultRecordCount': '300',
}


def _save(fig, name):
    fig.savefig(os.path.join(RESULTS_DIR, name), dpi=100, bbox_inches='tight')
    plt.close(fig)
    print(f"  Збережено → results/{name}")


# ── 1. Завантаження даних ─────────────────────────────────────────────────────

def fetch_stations():
    resp = requests.get(HIFLD_BASE, params=HIFLD_PARAMS, timeout=20)
    features = resp.json()['features']
    records = []
    for f in features:
        a = f['attributes']
        records.append({
            'id':     a.get('OBJECTID'),
            'name':   a.get('NAME', ''),
            'city':   a.get('CITY', ''),
            'county': a.get('COUNTY', ''),
            'lat':    a.get('Y'),
            'lon':    a.get('X'),
        })
    df = pd.DataFrame(records).dropna(subset=['lat', 'lon'])
    df = df[(df['lat'].between(25, 37)) & (df['lon'].between(-107, -93))]
    print(f"  Завантажено {len(df)} пожежних станцій (Texas, HIFLD API)")
    df.to_csv(os.path.join(RESULTS_DIR, 'fire_stations.csv'), index=False)
    return df


# ── 2. Формула Гаверсина ──────────────────────────────────────────────────────
# d = 2R · arcsin(√(sin²(Δφ/2) + cos(φ₁)·cos(φ₂)·sin²(Δλ/2)))

def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


# ── 3. Матриця відстаней ──────────────────────────────────────────────────────

def distance_matrix(df, max_n=50):
    sub = df.head(max_n).reset_index(drop=True)
    n = len(sub)
    dm = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            d = haversine(sub.loc[i, 'lat'], sub.loc[i, 'lon'],
                          sub.loc[j, 'lat'], sub.loc[j, 'lon'])
            dm[i, j] = dm[j, i] = d
    return dm, sub


def avg_distances(dm):
    n = dm.shape[0]
    return np.array([dm[i, np.arange(n) != i].mean() for i in range(n)])


# ── 4. Бонус: аналіз щільності + межі районів ────────────────────────────────

def density_analysis(df, cell_deg=0.5):
    df = df.copy()
    df['lat_bin'] = (df['lat'] / cell_deg).astype(int) * cell_deg
    df['lon_bin'] = (df['lon'] / cell_deg).astype(int) * cell_deg
    density = df.groupby(['lat_bin', 'lon_bin']).size().reset_index(name='count')
    density = density.sort_values('count', ascending=False).reset_index(drop=True)
    top5 = density.head(5).copy()
    top5['centroid_lat'] = top5['lat_bin'] + cell_deg / 2
    top5['centroid_lon'] = top5['lon_bin'] + cell_deg / 2

    print("\n=== Бонус: Топ-5 районів за щільністю ===")
    for _, row in top5.iterrows():
        print(f"  Клітинка ({row['lat_bin']:.1f}°N, {row['lon_bin']:.1f}°W): "
              f"{int(row['count'])} станцій, центроїд ({row['centroid_lat']:.2f}, {row['centroid_lon']:.2f})")

    return density, top5, cell_deg


# ── 5. Фолiум-карта (HTML) ────────────────────────────────────────────────────

def make_map(df, top5, cell_deg):
    import folium
    m = folium.Map(location=[df['lat'].mean(), df['lon'].mean()], zoom_start=6)

    # All stations
    for _, row in df.iterrows():
        folium.CircleMarker(
            [row['lat'], row['lon']], radius=3,
            color='blue', fill=True, fill_opacity=0.5,
            popup=f"{row.get('name','')} ({row.get('city','')})"
        ).add_to(m)

    # Top-5 density areas: boundary rectangle + centroid marker
    colors = ['red', 'orange', 'green', 'purple', 'darkred']
    for i, (_, row) in enumerate(top5.iterrows()):
        lat0, lon0 = row['lat_bin'], row['lon_bin']
        # Rectangle = boundary of the grid cell
        folium.Rectangle(
            bounds=[[lat0, lon0], [lat0 + cell_deg, lon0 + cell_deg]],
            color=colors[i], weight=2, fill=True, fill_opacity=0.15,
            tooltip=f"Rank {i+1}: {int(row['count'])} stations"
        ).add_to(m)
        # Centroid marker
        folium.Marker(
            [row['centroid_lat'], row['centroid_lon']],
            popup=f"Rank {i+1}: {int(row['count'])} stations",
            icon=folium.Icon(color=colors[i], icon='fire', prefix='fa')
        ).add_to(m)

    path = os.path.join(RESULTS_DIR, 'lab9_map.html')
    m.save(path)
    print(f"  Збережено → results/lab9_map.html")


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    print("=== Лабораторна робота 9 – GIS система (пожежні станції) ===\n")

    try:
        df = fetch_stations()
    except Exception as e:
        print(f"  API недоступне: {e}\n  Використовується синтетичні дані.")
        np.random.seed(42)
        n = 150
        df = pd.DataFrame({
            'id':     range(n),
            'name':   [f'Station_{i}' for i in range(n)],
            'city':   np.random.choice(['Houston', 'Dallas', 'Austin', 'San Antonio'], n),
            'county': np.random.choice(['Harris', 'Dallas', 'Travis', 'Bexar'], n),
            'lat':    np.random.uniform(29, 33, n),
            'lon':    np.random.uniform(-100, -95, n),
        })
        df.to_csv(os.path.join(RESULTS_DIR, 'fire_stations.csv'), index=False)

    # ── Матриця відстаней (50 станцій) ───────────────────────────────────────
    dm, sub50 = distance_matrix(df, max_n=50)
    avgs = avg_distances(dm)
    overall_avg = avgs.mean()

    print(f"\n  Середня відстань між станціями (вибірка 50): {overall_avg:.2f} км")
    print(f"  Мін. середня: {avgs.min():.2f} км  ({sub50.loc[avgs.argmin(), 'name']})")
    print(f"  Макс. середня: {avgs.max():.2f} км  ({sub50.loc[avgs.argmax(), 'name']})")

    # Верифікація одиниць виміру
    print(f"\n  Верифікація: {overall_avg:.2f} км = {overall_avg * 0.621371:.2f} миль "
          f"= {overall_avg * 1000:.0f} м")

    # ── Графік 1: матриця відстаней + гістограма + географія ─────────────────
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))

    im = axes[0].imshow(dm[:20, :20], cmap='viridis')
    axes[0].set_title('Матриця відстаней (перші 20 станцій, км)')
    axes[0].set_xlabel('Станція №'); axes[0].set_ylabel('Станція №')
    fig.colorbar(im, ax=axes[0])

    axes[1].hist(avgs, bins=15, edgecolor='black', color='steelblue')
    axes[1].axvline(overall_avg, color='r', linestyle='--',
                    label=f'Середня = {overall_avg:.1f} км')
    axes[1].set_title('Розподіл середніх відстаней')
    axes[1].set_xlabel('Середня відстань (км)'); axes[1].set_ylabel('Кількість станцій')
    axes[1].legend()

    axes[2].scatter(df['lon'], df['lat'], s=10, alpha=0.5, color='blue', label='Станція')
    axes[2].set_xlabel('Довгота'); axes[2].set_ylabel('Широта')
    axes[2].set_title('Пожежні станції Texas (географія)')
    axes[2].legend()

    fig.suptitle('Лабораторна робота 9: сітка відстаней між пожежними станціями', fontsize=12)
    fig.tight_layout()
    _save(fig, 'lab9_distances.png')

    # ── Бонус: щільність + межі районів ──────────────────────────────────────
    density, top5, cell_deg = density_analysis(df)

    fig2, ax2 = plt.subplots(figsize=(11, 8))
    ax2.scatter(df['lon'], df['lat'], s=8, alpha=0.4, color='blue', label='Станції')

    colors = ['red', 'orange', 'green', 'purple', 'brown']
    for i, (_, row) in enumerate(top5.iterrows()):
        lat0, lon0 = row['lat_bin'], row['lon_bin']
        clat, clon = row['centroid_lat'], row['centroid_lon']
        # Межі (boundary rectangle)
        rect = mpatches.Rectangle(
            (lon0, lat0), cell_deg, cell_deg,
            linewidth=2, edgecolor=colors[i], facecolor=colors[i], alpha=0.15,
            label=f'Ранг {i+1}: {int(row["count"])} ст.'
        )
        ax2.add_patch(rect)
        # Центроїд
        ax2.scatter(clon, clat, s=250, color=colors[i], marker='*', zorder=5)
        ax2.annotate(f"  #{i+1} n={int(row['count'])}", (clon, clat),
                     fontsize=9, color=colors[i], fontweight='bold')

    ax2.set_title('Щільність пожежних станцій: топ-5 районів\n(межі клітинок 0.5°×0.5° + центроїди ★)')
    ax2.set_xlabel('Довгота'); ax2.set_ylabel('Широта')
    ax2.legend(loc='upper left', fontsize=8)
    fig2.tight_layout()
    _save(fig2, 'lab9_density.png')

    # ── Folium-карта (HTML) ───────────────────────────────────────────────────
    make_map(df, top5, cell_deg)

    print("\nГотово. Файли збережено в папці lab9/report/results/")


if __name__ == '__main__':
    main()
