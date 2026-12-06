"""
Лабораторна робота 4

Джерело даних: API Національного банку України
  https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?date=YYYYMMDD&json

"""

import os
import sys
from datetime import datetime, timedelta

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures

# ── Конфігурація ──────────────────────────────────────────────────────────────

CURRENCIES    = ['USD', 'EUR', 'GBP', 'PLN']  # валюти для аналізу
OBSERVE_DAYS  = 14                             # кількість днів спостереження
FORECAST_DAYS = 7                              # прогноз на тиждень
NBU_URL = ('https://bank.gov.ua/NBUStatService/v1/statdirectory/'
           'exchange?date={date}&json')

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results')
os.makedirs(RESULTS_DIR, exist_ok=True)


# ── 1. Отримання даних з НБУ ─────────────────────────────────────────────────

def fetch_rates_for_date(date) -> dict:
    """Завантажує офіційні курси НБУ на задану дату."""
    url = NBU_URL.format(date=date.strftime('%Y%m%d'))
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        return {item['cc']: item['rate']
                for item in resp.json()
                if item['cc'] in CURRENCIES}
    except Exception as exc:
        print(f"  [попередження] {date}: {exc}")
        return {}


def collect_historical_data(n_days: int = OBSERVE_DAYS) -> pd.DataFrame:
    """Збирає курси валют за останні n_days банківських днів."""
    today = datetime.now().date()
    rows, date, attempts = [], today, 0
    while len(rows) < n_days and attempts < n_days + 20:
        rates = fetch_rates_for_date(date)
        if rates:
            rows.append({'date': date, **rates})
            print(f"  ✓ {date}: " + ", ".join(f"{k}={v:.4f}" for k, v in rates.items()))
        date -= timedelta(days=1)
        attempts += 1
    df = pd.DataFrame(rows).set_index('date').sort_index()
    df.index = pd.to_datetime(df.index)
    return df


# ── 2. Прогнозування курсів на тиждень ───────────────────────────────────────

def forecast_week(historical: pd.DataFrame) -> pd.DataFrame:
    """Поліноміальна регресія (degree=2) – прогноз на 7 днів для кожної валюти."""
    x = np.arange(len(historical)).reshape(-1, 1)
    last_date = historical.index[-1].date()
    future_dates = [last_date + timedelta(days=i) for i in range(1, FORECAST_DAYS + 1)]

    forecasts = {}
    for currency in CURRENCIES:
        if currency not in historical.columns:
            continue
        y = historical[currency].values
        model = make_pipeline(PolynomialFeatures(degree=2), LinearRegression())
        model.fit(x, y)
        x_future = np.arange(len(historical),
                              len(historical) + FORECAST_DAYS).reshape(-1, 1)
        forecasts[currency] = model.predict(x_future)

    df_fc = pd.DataFrame(forecasts, index=pd.to_datetime(future_dates))
    df_fc.index.name = 'date'
    return df_fc


# ── 3. OLAP-візуалізація ──────────────────────────────────────────────────────

def _save(fig, name: str):
    path = os.path.join(RESULTS_DIR, name)
    fig.savefig(path, dpi=120, bbox_inches='tight')
    plt.close(fig)
    print(f"  Збережено → results/{name}")


def plot_olap_3d_cube(historical: pd.DataFrame, forecast: pd.DataFrame):
    """3D OLAP-куб: Дата × Валюта × Курс (грн).

    Вимір 1 (X): часова вісь (спостережені дні + прогноз)
    Вимір 2 (Y): валюта
    Вимір 3 (Z): курс у гривнях
    Суцільна лінія = факт, пунктир = прогноз.
    """
    combined = pd.concat([historical, forecast])
    n_dates  = len(combined)
    n_hist   = len(historical)
    avail    = [c for c in CURRENCIES if c in combined.columns]
    colors   = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728']

    fig = plt.figure(figsize=(14, 8))
    ax  = fig.add_subplot(111, projection='3d')
    x_idx = np.arange(n_dates)

    for ci, (currency, color) in enumerate(zip(avail, colors)):
        rates = combined[currency].values
        # Фактичні дані
        ax.plot(x_idx[:n_hist], [ci] * n_hist, rates[:n_hist],
                color=color, linewidth=2.5, label=f'{currency}')
        # Перехід + прогноз
        bridge_x = x_idx[n_hist - 1:]
        bridge_z = np.concatenate([[rates[n_hist - 1]], rates[n_hist:]])
        ax.plot(bridge_x, [ci] * len(bridge_x), bridge_z,
                color=color, linewidth=2, linestyle='--', alpha=0.75)
        ax.scatter(x_idx[n_hist:], [ci] * (n_dates - n_hist),
                   rates[n_hist:], color=color, s=35, zorder=5)

    # Вертикальна площина «факт | прогноз»
    sep = n_hist - 0.5
    z_min, z_max = combined[avail].values.min(), combined[avail].values.max()
    for y_ in [0, len(avail) - 1]:
        ax.plot([sep, sep], [y_, y_], [z_min, z_max], 'k--', alpha=0.3, linewidth=1)

    date_labels = [d.strftime('%m-%d') for d in combined.index]
    step = max(1, n_dates // 8)
    ax.set_xticks(x_idx[::step])
    ax.set_xticklabels(date_labels[::step], fontsize=7, rotation=15)
    ax.set_yticks(range(len(avail)))
    ax.set_yticklabels(avail, fontsize=9)
    ax.set_xlabel('Дата', labelpad=8)
    ax.set_ylabel('Валюта', labelpad=8)
    ax.set_zlabel('Курс (грн)', labelpad=8)
    ax.set_title('OLAP-куб: курси валют – факт і прогноз на тиждень', pad=12)
    ax.legend(loc='upper left', fontsize=9)
    _save(fig, 'lab4_olap_cube.png')


def plot_time_series(historical: pd.DataFrame, forecast: pd.DataFrame):
    """2D часові ряди з виділеним прогнозним горизонтом."""
    avail  = [c for c in CURRENCIES if c in historical.columns]
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728']

    fig, axes = plt.subplots(len(avail), 1, figsize=(12, 3 * len(avail)))
    if len(avail) == 1:
        axes = [axes]

    for ax, currency, color in zip(axes, avail, colors):
        ax.plot(historical.index, historical[currency],
                color=color, linewidth=2, marker='.', label='Факт (НБУ)')
        bridge = pd.concat([historical[[currency]].tail(1), forecast[[currency]]])
        ax.plot(bridge.index, bridge[currency],
                color=color, linewidth=2, linestyle='--',
                marker='o', markersize=4, label='Прогноз')
        ax.axvspan(historical.index[-1], forecast.index[-1],
                   alpha=0.07, color=color)
        ax.set_title(f'{currency} / UAH')
        ax.set_ylabel('Курс (грн)')
        ax.legend(fontsize=8)
        ax.grid(True, alpha=0.3)

    fig.suptitle('Прогноз курсів валют на тиждень (НБУ)', fontsize=13)
    fig.tight_layout()
    _save(fig, 'lab4_forecast.png')


def plot_olap_heatmap(historical: pd.DataFrame, forecast: pd.DataFrame):
    """OLAP-зріз у вигляді теплової карти: Валюта × Дата."""
    combined = pd.concat([historical, forecast])
    avail    = [c for c in CURRENCIES if c in combined.columns]
    matrix   = combined[avail].T.values  # (валюта × дата)

    fig, ax = plt.subplots(figsize=(14, 3 + len(avail)))
    im = ax.imshow(matrix, aspect='auto', cmap='YlOrRd')
    plt.colorbar(im, ax=ax, label='Курс (грн)')

    date_labels = [d.strftime('%m-%d') for d in combined.index]
    ax.set_xticks(range(len(combined)))
    ax.set_xticklabels(date_labels, rotation=45, fontsize=7)
    ax.set_yticks(range(len(avail)))
    ax.set_yticklabels(avail)
    ax.axvline(len(historical) - 0.5, color='steelblue', linewidth=2.5,
               linestyle='--', label='Прогноз →')
    ax.set_title('OLAP-зріз: Валюта × Дата (факт | прогноз)', fontsize=12)
    ax.legend(loc='upper right')
    _save(fig, 'lab4_heatmap.png')


# ── Головна функція ───────────────────────────────────────────────────────────

def main():
    print("=== Лабораторна робота 4: Прогнозування курсу валют ===\n")

    print(f"1. Завантаження даних НБУ за останні {OBSERVE_DAYS} днів...")
    historical = collect_historical_data(OBSERVE_DAYS)

    if historical.empty:
        print("Помилка: дані не отримано. Перевірте інтернет-з'єднання.")
        sys.exit(1)

    avail = list(historical.columns)
    print(f"\n   Отримано {len(historical)} записів. Валюти: {avail}")
    print("\n   Останні 5 рядків:")
    print(historical.tail(5).to_string())

    print(f"\n2. Побудова прогнозу на {FORECAST_DAYS} днів (поліноміальна регресія, degree=2)...")
    forecast = forecast_week(historical)
    print(forecast.to_string())

    print("\n3. OLAP-візуалізація результатів...")
    plot_olap_3d_cube(historical, forecast)
    plot_time_series(historical, forecast)
    plot_olap_heatmap(historical, forecast)

    print("\n=== Підсумок прогнозу ===")
    for currency in CURRENCIES:
        if currency in forecast.columns:
            v0   = forecast[currency].iloc[0]
            v1   = forecast[currency].iloc[-1]
            diff = v1 - v0
            sign = "↑" if diff > 0 else "↓"
            print(f"  {currency}: {v0:.4f} → {v1:.4f} грн  ({sign}{abs(diff):.4f})")

    print("\nГотово. Графіки збережено в папці lab4/report/results/")


if __name__ == '__main__':
    main()
