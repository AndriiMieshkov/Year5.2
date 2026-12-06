# Лабораторна робота 9 – Рівень I + Бонус (9 балів)
**Варіант 05 (травень)**

## Мета
ГІС-аналіз реальних даних пожежних частин штату Техас (HIFLD):
побудова матриці відстаней, аналіз середніх відстаней, аналіз щільності розміщення.

## Джерело даних
- **HIFLD National Fire Stations Dataset**
- URL: https://hifld-geoplatform.opendata.arcgis.com/datasets/geoplatform::fire-stations
- API: `https://services2.arcgis.com/C8EMgrsFcRFL6LrL/arcgis/rest/services/Fire_Stations/FeatureServer/0/query`
- Фільтр: `STATE = 'TX'`, ліміт 300 записів

## Формули

**Формула гаверсину (відстань між точками на сфері):**
$$d = 2R \arcsin\!\sqrt{\sin^2\!\frac{\Delta\varphi}{2} + \cos\varphi_1\cos\varphi_2\sin^2\!\frac{\Delta\lambda}{2}}$$
де $R = 6371$ км, $\varphi$ – широта, $\lambda$ – довгота.

**Конвертація одиниць:**
$$d_{\text{miles}} = d_{\text{km}} \times 0{,}621371, \qquad d_{\text{m}} = d_{\text{km}} \times 1000$$

**Середня відстань для станції $i$:**
$$\bar{d}_i = \frac{1}{n-1}\sum_{j \neq i} d_{ij}$$

**Щільність (grid-based, комірка $0{,}5°\times0{,}5°$):**
$$\rho_{\text{cell}} = \text{count(stations in cell)}$$

---

## Програмний код

```python
"""
Lab 9 – Level I + Bonus (9 pts)
Variant 05 (May): GIS – fire station distance matrix, average distances, density analysis
Install: pip install folium
"""
import os, math, requests
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

HIFLD_BASE = (
    'https://services2.arcgis.com/C8EMgrsFcRFL6LrL/arcgis/rest/services/'
    'Fire_Stations/FeatureServer/0/query'
)
HIFLD_PARAMS = {
    'where': "STATE='TX'",
    'outFields': 'OBJECTID,NAME,CITY,COUNTY,X,Y',
    'returnGeometry': 'false',
    'outSR': '4326',
    'f': 'json',
    'resultRecordCount': '300',
}

def fetch_stations():
    resp = requests.get(HIFLD_BASE, params=HIFLD_PARAMS, timeout=20)
    features = resp.json()['features']
    records = [{'id': f['attributes']['OBJECTID'],
                'name': f['attributes']['NAME'],
                'city': f['attributes']['CITY'],
                'county': f['attributes']['COUNTY'],
                'lat': f['attributes']['Y'],
                'lon': f['attributes']['X']} for f in features]
    df = pd.DataFrame(records).dropna(subset=['lat', 'lon'])
    return df[(df['lat'].between(25, 37)) & (df['lon'].between(-107, -93))]

def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2 * R * math.asin(math.sqrt(a))

def distance_matrix(df, max_n=50):
    sub = df.head(max_n).reset_index(drop=True)
    n = len(sub)
    dm = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            d = haversine(sub.loc[i,'lat'], sub.loc[i,'lon'],
                          sub.loc[j,'lat'], sub.loc[j,'lon'])
            dm[i, j] = dm[j, i] = d
    return dm, sub

def density_analysis(df, cell_deg=0.5):
    df = df.copy()
    df['lat_bin'] = (df['lat'] / cell_deg).astype(int) * cell_deg
    df['lon_bin'] = (df['lon'] / cell_deg).astype(int) * cell_deg
    density = df.groupby(['lat_bin','lon_bin']).size().reset_index(name='count')
    return density.sort_values('count', ascending=False), density.head(5)
```

---

## Результати

### 1. Вхідні дані
| Параметр | Значення |
|---|---|
| Джерело | HIFLD Geoplatform (реальні дані) |
| Кількість станцій (TX) | **300** |
| Вибірка для матриці відстаней | перші 50 станцій |

### 2. Матриця відстаней (50×50) та географія

![Матриця відстаней та гістограма](lab9_distances.png)

### 3. Середня відстань між станціями

| Метрика | км | милі | м |
|---|---|---|---|
| Загальна середня (вибірка 50) | **501,08** | 311,36 | 501 082 |
| Мінімальна середня | **353,09** | — | — |
| Максимальна середня | **829,78** | — | — |

- Станція з **мінімальною** середньою відстанню: `LITTLE YORK FIRE DEPARTMENT STATION 83` (центр Houston)
- Станція з **максимальною** середньою відстанню: `WEST VALLEY FIRE DEPARTMENT - VINTON STATION` (захід Техасу)

### Бонус: Топ-5 районів за щільністю (комірка 0,5°×0,5°)

| Район (lat°N, lon°W) | Кількість станцій | Центроїд |
|---|---|---|
| 29,5°N, -95,0°W | **49** | (29,75; -94,75) |
| 29,5°N, -95,5°W | **28** | (29,75; -95,25) |
| 30,0°N, -95,5°W | **14** | (30,25; -95,25) |
| 29,0°N, -95,0°W | **13** | (29,25; -94,75) |
| 30,0°N, -95,0°W | **13** | (30,25; -94,75) |

> Найвища щільність — район Х'юстон (Harris County), що відповідає найбільшому місту Техасу.

![Карта щільності](lab9_density.png)

---

## Висновки

1. Отримано реальні дані про 300 пожежних частин штату Техас з відкритої бази HIFLD (Homeland Infrastructure Foundation-Level Data).
2. За формулою гаверсину побудовано матрицю відстаней 50×50; середня відстань між станціями у вибірці становить **501 км**.
3. Аналіз щільності показав, що 49 зі 300 станцій (~16%) зосереджені в одній комірці 0,5°×0,5° навколо Х'юстона — найбільший кластер пожежної охорони.
4. Станція з мінімальною середньою відстанню (*Little York FD Station 83*) розташована в центрі густонаселеного Х'юстона; станція з максимальною (*West Valley FD – Vinton*) — у малозаселеному західному Техасі.
