"""
Лабораторна робота 7 – Рівень II (9 балів)
"""
import os
import warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
from sklearn.pipeline import make_pipeline

warnings.filterwarnings('ignore')

DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Data_Set_5.xlsx')
RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results')
os.makedirs(RESULTS_DIR, exist_ok=True)

MARGIN = 0.25   # assumed profit margin (Sale_amt has no cost column)
FORECAST_MONTHS = 6
POLY_DEG = 2


# ── Load & preliminary analysis ───────────────────────────────────────────────

def load():
    df = pd.read_excel(DATA_PATH, engine='openpyxl')
    df['OrderDate'] = pd.to_datetime(df['OrderDate'])
    df['Year'] = df['OrderDate'].dt.year
    df['Month'] = df['OrderDate'].dt.month
    df['Period'] = df['Year'].astype(str) + '-' + df['Month'].astype(str).str.zfill(2)
    df['Profit'] = df['Sale_amt'] * MARGIN
    return df


def preliminary_analysis(df):
    print("=== Preliminary Analysis ===")
    print(f"Records: {len(df)}, date range: {df['OrderDate'].min().date()} – "
          f"{df['OrderDate'].max().date()}")
    print("\nSales & Profit by Region:")
    summary = df.groupby('Region')[['Sale_amt', 'Profit']].agg(['sum', 'mean'])
    print(summary.round(2).to_string())
    summary.to_csv(os.path.join(RESULTS_DIR, 'region_summary.csv'))

    print("\nSales & Profit by Product:")
    prod = df.groupby('Item')[['Sale_amt', 'Profit']].sum().sort_values('Profit', ascending=False)
    print(prod.round(2).to_string())


# ── Monthly time series per region ────────────────────────────────────────────

def build_timeseries(df):
    ts = (df.groupby(['Region', 'Year', 'Month'])[['Sale_amt', 'Profit']]
          .sum()
          .reset_index()
          .sort_values(['Region', 'Year', 'Month']))
    ts['t'] = ts.groupby('Region').cumcount()
    return ts


# ── Polynomial regression + forecast ─────────────────────────────────────────
# Model: Profit(t) = a0 + a1*t + a2*t^2  (OLS, degree=POLY_DEG)

def fit_forecast(ts, region):
    sub = ts[ts['Region'] == region].reset_index(drop=True)
    t = sub['t'].values.reshape(-1, 1)
    y = sub['Profit'].values

    model = make_pipeline(PolynomialFeatures(POLY_DEG), LinearRegression())
    model.fit(t, y)

    t_last = int(sub['t'].max())
    t_fut = np.arange(t_last + 1, t_last + 1 + FORECAST_MONTHS).reshape(-1, 1)
    y_hist = model.predict(t)
    y_fut = model.predict(t_fut)

    ss_res = np.sum((y - y_hist) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else float('nan')

    return sub, y_hist, y_fut, r2, model


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    df = load()
    preliminary_analysis(df)
    ts = build_timeseries(df)
    regions = sorted(ts['Region'].unique())

    print(f"\n=== Polynomial Regression (deg={POLY_DEG}) + Forecast ===")
    results = {}
    for region in regions:
        sub, y_hist, y_fut, r2, _ = fit_forecast(ts, region)
        results[region] = {'history': sub['Profit'].tolist(),
                           'forecast': y_fut.tolist(), 'r2': r2}
        print(f"  {region}: R²={r2:.4f}, forecast 6m={[round(v,1) for v in y_fut]}")

    # Forecast table
    fc_df = pd.DataFrame({r: results[r]['forecast'] for r in regions},
                         index=[f'Month+{i+1}' for i in range(FORECAST_MONTHS)])
    print("\n=== Forecast Table (Profit by Region) ===")
    print(fc_df.round(2).to_string())
    fc_df.to_csv(os.path.join(RESULTS_DIR, 'forecast_table.csv'))

    # Plot: one subplot per region
    n_reg = len(regions)
    fig, axes = plt.subplots(1, n_reg, figsize=(5 * n_reg, 5), sharey=False)
    if n_reg == 1:
        axes = [axes]

    for ax, region in zip(axes, regions):
        sub = ts[ts['Region'] == region].reset_index(drop=True)
        _, y_hist, y_fut, r2, _ = fit_forecast(ts, region)
        t_hist = sub['t'].values
        t_fut = np.arange(t_hist[-1] + 1, t_hist[-1] + 1 + FORECAST_MONTHS)

        ax.bar(t_hist, sub['Profit'], color='steelblue', alpha=0.6, label='Фактичний прибуток')
        ax.plot(t_hist, y_hist, 'r-', linewidth=2, label=f'Poly fit (R²={r2:.2f})')
        ax.plot(t_fut, y_fut, 'g--o', label='Прогноз')
        ax.set_title(f'Регіон: {region}')
        ax.set_xlabel('Період (місяці)')
        ax.set_ylabel('Прибуток (USD)')
        ax.legend(fontsize=8)

    fig.suptitle(f'Динаміка прибутку по регіонах – прогноз на {FORECAST_MONTHS} місяців\n'
                 f'(Data_Set_5, маржа={MARGIN*100:.0f}%, поліном deg={POLY_DEG})')
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS_DIR, 'lab7_forecast.png'), dpi=100, bbox_inches='tight')
    plt.close(fig)
    print("  Збережено → results/lab7_forecast.png")


if __name__ == '__main__':
    main()
