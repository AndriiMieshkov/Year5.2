"""
Lab 1 – Level III (9 pts)
"""
import os
import json
import datetime
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import requests

REPORT_DIR = os.path.join(os.path.dirname(__file__), '..', 'report')
os.makedirs(REPORT_DIR, exist_ok=True)


# ── 1. Web scraping ──────────────────────────────────────────────────────────

def scrape_nbu_usd(n_days=30):
    """Download last n_days daily USD/UAH rates from NBU public API (date-by-date)."""
    rows = []
    today = datetime.date.today()
    for i in range(n_days, 0, -1):
        date = today - datetime.timedelta(days=i)
        url = (f'https://bank.gov.ua/NBUStatService/v1/statdirectory/'
               f'exchange?valcode=USD&date={date.strftime("%Y%m%d")}&json')
        try:
            resp = requests.get(url, timeout=10)
            data = resp.json()
            if data:
                rows.append({'exchangedate': data[0]['exchangedate'],
                             'rate': data[0]['rate']})
        except Exception as e:
            print(f"  [warn] {date}: {e}")
    df = pd.DataFrame(rows)
    df['exchangedate'] = pd.to_datetime(df['exchangedate'], dayfirst=True)
    df.to_json(os.path.join(REPORT_DIR, 'nbu_usd.json'), orient='records',
               force_ascii=False, indent=2)
    df.to_csv(os.path.join(REPORT_DIR, 'nbu_usd.csv'), index=False)
    print(f"Scraped {len(df)} NBU records → report/nbu_usd.csv")
    return df


# ── 3. Statistical characteristics ───────────────────────────────────────────

def stat_chars(arr):
    return dict(mean=float(np.mean(arr)), std=float(np.std(arr)),
                var=float(np.var(arr)), min=float(arr.min()),
                max=float(arr.max()))


# ── 4. Polynomial trend (MNK / least squares) ─────────────────────────────────

def fit_trend(x, y, deg=3):
    """y_hat = a0 + a1*x + a2*x^2 + ... via np.polyfit (LSM)."""
    return np.poly1d(np.polyfit(x, y, deg))


def r2(y, y_hat):
    ss_res = np.sum((y - y_hat) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    return 1 - ss_res / ss_tot


# ── 5. Synthetic model ────────────────────────────────────────────────────────

def synthesize(trend_fn, x, noise_std):
    """x_synth(t) = trend(t) + N(0, sigma)"""
    return trend_fn(x) + np.random.normal(0, noise_std, len(x))


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    # 1–2. Web scraping → save to file
    df = scrape_nbu_usd()
    y = df['rate'].values.astype(float)
    x = np.arange(len(y))

    # 3. Trend dynamics
    p = fit_trend(x, y, deg=3)
    y_hat = p(x)
    score = r2(y, y_hat)
    print(f"R² (polynomial deg=3) = {score:.4f}")

    # 4. Statistical characteristics
    sc = stat_chars(y)
    print("Statistical characteristics (real data):")
    for k, v in sc.items():
        print(f"  {k:5s} = {v:.4f}")

    # 5. Synthetic model + verification
    noise_std = sc['std'] * 0.5
    y_synth = synthesize(p, x, noise_std)
    sc_synth = stat_chars(y_synth)
    print("Statistical characteristics (synthetic model):")
    for k, v in sc_synth.items():
        print(f"  {k:5s} = {v:.4f}")

    # Save stats
    with open(os.path.join(REPORT_DIR, 'stats.json'), 'w') as f:
        json.dump({'real': sc, 'synthetic': sc_synth, 'r2': score,
                   'trend_coeffs': p.coeffs.tolist()}, f, indent=2)

    # 6. Analysis plots
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))

    axes[0, 0].plot(df['exchangedate'], y, label='NBU USD/UAH rate')
    axes[0, 0].plot(df['exchangedate'], y_hat, 'r--', label=f'Trend (deg=3, R²={score:.3f})')
    axes[0, 0].set_title('Real data + polynomial trend')
    axes[0, 0].legend()
    axes[0, 0].tick_params(axis='x', rotation=30)

    axes[0, 1].hist(y, bins=15, edgecolor='black')
    axes[0, 1].axvline(sc['mean'], color='r', linestyle='--', label=f"μ={sc['mean']:.2f}")
    axes[0, 1].set_title('Distribution histogram (real data)')
    axes[0, 1].legend()

    axes[1, 0].plot(y_synth, alpha=0.7, label='Synthetic model')
    axes[1, 0].plot(y_hat, 'r--', label='Trend')
    axes[1, 0].set_title('Synthetic model (trend + noise)')
    axes[1, 0].legend()

    residuals = y - y_hat
    axes[1, 1].hist(residuals, bins=15, edgecolor='black')
    axes[1, 1].set_title(f'Residuals (std={np.std(residuals):.3f})')

    plt.tight_layout()
    fig.savefig(os.path.join(REPORT_DIR, 'lab1_results.png'), dpi=100)
    plt.show()
    print("Saved → report/lab1_results.png")


if __name__ == '__main__':
    main()
