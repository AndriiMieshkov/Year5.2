# fix.md — Lab 2 report corrections

All issues found by comparing the fixed `lab2.py` output (run 2026-05-17) against the `.docx` report.

---

## 1. Section 3.1 — Anomaly detection model description

**change text**

Location: paragraph "Використано метод ковзного вікна з правилом трьох сигм. Дані вважаються аномальними, якщо:"

Old text (implied):
> Дані вважаються аномальними, якщо |y[i] - mean(window)| > 3·σ(window)

New text:
> Для виявлення аномалій використано метод ковзного вікна на основі медіани та MAD (Median Absolute Deviation), стійкого до самих викидів:
> Точка вважається аномальною, якщо |y[i] - median(W)| > 3 · 1.4826 · MAD(W),
> де W — вікно розміром 10 спостережень навколо точки i, а коефіцієнт 1.4826 забезпечує узгодженість оцінки з σ при нормальному законі розподілу.

---

## 2. Section 3.1 — Polynomial degree is hardcoded as 4

**change text**

Location: paragraph "Детермінована модель (Регресія): Поліном 4-го степеня…"

Old text:
> Детермінована модель (Регресія): Поліном 4-го степеня для опису глобального тренду

New text:
> Детермінована модель (Регресія): Поліноміальна модель з автоматичним вибором степеня (1–5) за критерієм R², з порогом покращення 0.01. За результатами роботи програми обрано поліном 5-го степеня.

---

## 3. Section 3.1 — No mention of α-β-γ filter option

**change text**

Location: paragraph "Динамічна модель (Фільтр Калмана): alpha-beta фільтр…"

Old text:
> Динамічна модель (Фільтр Калмана): alpha-beta фільтр для рекурентного згладжування та оцінки швидкості зміни процесу.

New text:
> Динамічна модель (Фільтр Калмана): рекурентне згладжування α-β або α-β-γ фільтром, що обирається автоматично залежно від показника якості R² α-β фільтра. Якщо R²(α-β) ≥ 0.85 — використовується α-β фільтр; якщо R²(α-β) < 0.85 — α-β-γ фільтр (додатково відстежує прискорення). Для запобігання явищу «розбіжності» оцінка швидкості обмежується значенням ±5σ спостережень.

---

## 4. Section 3.2 — "Модуль імпорту" describes Oschadbank

**change text**

Location: paragraph "Модуль імпорту: Завантаження даних Oschadbank та автоматичне заповнення пропущених значень НБУ."

New text:
> Модуль отримання даних: Парсинг курсу USD/UAH через публічний API НБУ (bank.gov.ua) за останні 30 днів — аналогічно до Лр_1.

---

## 5. Section 3.2 — "Модуль фільтрації" only mentions α-β

**change text**

Location: paragraph "Модуль фільтрації: Реалізація alpha-beta фільтра Калмана з параметрами alpha=0.4, beta=0.1."

New text:
> Модуль фільтрації: Реалізація α-β фільтра (α=0.4, β=0.1) та α-β-γ фільтра (α=0.5, β=0.4, γ=0.1). Автоматичний вибір між ними за порогом R²=0.85. Захист від розбіжності: обмеження швидкості ±5σ.

---

## 6. Section 3.2 — Forecast stated as "30 днів" (wrong)

**change text**

Location: paragraph "Модуль прогнозування: Екстраполяція тренду на 30 днів вперед."

New text:
> Модуль прогнозування: Екстраполяція тренду на 15 кроків (0.5 × 30 спостережень) відповідно до умови завдання.

---

## 7. Section 3.5 — Program code is the old version

**change code**

Replace the entire code block with the current `lab2.py`:

```python
"""
Lab 2 – Level III (9 pts)
Variant 05 (May): anomaly detection, polynomial regression (MNK),
alpha-beta / alpha-beta-gamma filter, forecast
"""
import os
import datetime
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import requests

RESULTS_DIR = os.path.join(os.path.dirname(__file__), '..', 'results')
os.makedirs(RESULTS_DIR, exist_ok=True)


# ── 1. Get data (same source as Lab 1: NBU USD/UAH API) ──────────────────────

def scrape_nbu_usd(n_days=30):
    """Download last n_days daily USD/UAH rates from NBU public API."""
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
    print(f"Scraped {len(df)} NBU records")
    return df['rate'].values.astype(float)


# ── 2. Model with anomalies ───────────────────────────────────────────────────

def inject_anomalies(y, ratio=0.05, seed=42):
    rng = np.random.default_rng(seed)
    noisy = y.copy()
    idx = rng.choice(len(y), max(1, int(len(y) * ratio)), replace=False)
    noisy[idx] *= rng.uniform(1.4, 1.8, len(idx))
    return noisy, idx


# ── 3. Anomaly detection – sliding window median+MAD ─────────────────────────

def detect_anomalies(y, window=10, k=3):
    """Flag points where |y[i] - median(window)| > k * 1.4826*MAD(window).
    Uses median+MAD instead of mean+std — robust when the anomaly itself
    is inside the window and would otherwise inflate the variance estimate.
    """
    flags = np.zeros(len(y), dtype=bool)
    for i in range(len(y)):
        lo = max(0, i - window // 2)
        hi = min(len(y), i + window // 2)
        seg = y[lo:hi]
        if len(seg) > 1:
            med = np.median(seg)
            mad = np.median(np.abs(seg - med))
            sigma_mad = 1.4826 * mad  # consistent estimator of σ under normality
            if sigma_mad > 0 and np.abs(y[i] - med) > k * sigma_mad:
                flags[i] = True
    return flags


def clean_anomalies(y, flags, window=10):
    cleaned = y.copy()
    for i in np.where(flags)[0]:
        lo = max(0, i - window // 2)
        hi = min(len(y), i + window // 2)
        good = y[lo:hi][~flags[lo:hi]]
        cleaned[i] = np.median(good) if len(good) > 0 else np.median(y)
    return cleaned


# ── 4. Quality indicator ──────────────────────────────────────────────────────

def r2(y, y_hat):
    ss_res = np.sum((y - y_hat) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    return 1 - ss_res / ss_tot


# ── 5. Polynomial regression (MNK) with degree selection ─────────────────────

def poly_fit(x, y, deg):
    return np.poly1d(np.polyfit(x, y, deg))


def best_poly(x, y, max_deg=5):
    """Select degree 1..max_deg with highest R², only upgrading if gain > 0.01."""
    best_p, best_deg, best_r2 = None, 1, -np.inf
    for deg in range(1, max_deg + 1):
        p = poly_fit(x, y, deg)
        score = r2(y, p(x))
        if score > best_r2 + 0.01:
            best_p, best_r2, best_deg = p, score, deg
    return best_p, best_deg, best_r2


# ── 5 (Group 2). Alpha-beta and Alpha-beta-gamma filters ─────────────────────
# Prediction:  x̂(n|n-1) = x̂(n-1|n-1) + v̂(n-1|n-1)·T
# Update:      x̂(n|n)   = x̂(n|n-1) + α·r(n)
#              v̂(n|n)   = v̂(n|n-1) + (β/T)·r(n)    [α-β]
#              â(n|n)   = â(n-1|n-1) + (γ/T²)·r(n)  [α-β-γ only]
# Anti-divergence: velocity clamped to ±5σ of observations

def kalman_ab(z, alpha=0.4, beta=0.1, T=1.0):
    sigma = np.std(z)
    x_est = np.zeros(len(z))
    v_est = np.zeros(len(z))
    x_est[0] = z[0]
    for n in range(1, len(z)):
        x_pred = x_est[n - 1] + v_est[n - 1] * T
        innov = z[n] - x_pred
        x_est[n] = x_pred + alpha * innov
        v_est[n] = np.clip(v_est[n - 1] + (beta / T) * innov, -5 * sigma, 5 * sigma)
    return x_est, v_est


def kalman_abg(z, alpha=0.5, beta=0.4, gamma=0.1, T=1.0):
    sigma = np.std(z)
    x_est = np.zeros(len(z))
    v_est = np.zeros(len(z))
    a_est = np.zeros(len(z))
    x_est[0] = z[0]
    for n in range(1, len(z)):
        x_pred = x_est[n - 1] + v_est[n - 1] * T + 0.5 * a_est[n - 1] * T ** 2
        v_pred = v_est[n - 1] + a_est[n - 1] * T
        innov = z[n] - x_pred
        x_est[n] = x_pred + alpha * innov
        v_est[n] = np.clip(v_pred + (beta / T) * innov, -5 * sigma, 5 * sigma)
        a_est[n] = a_est[n - 1] + (gamma / T ** 2) * innov
    return x_est, v_est


# ── 6. Forecast (0.5 × observation interval) ─────────────────────────────────

def forecast_poly(p, n_obs):
    n_ahead = n_obs // 2
    x_fut = np.arange(n_obs, n_obs + n_ahead)
    return x_fut, p(x_fut)


def forecast_kalman(x_est, v_est, n_obs, T=1.0):
    n_ahead = n_obs // 2
    x_fut = np.arange(n_obs, n_obs + n_ahead)
    y_fut = np.array([x_est[-1] + v_est[-1] * T * i for i in range(1, n_ahead + 1)])
    return x_fut, y_fut


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    # 1. Get data (NBU USD/UAH, same source as Lab 1)
    y_orig = scrape_nbu_usd()
    n = len(y_orig)
    x = np.arange(n)

    # 2. Inject anomalies
    y_noisy, anom_idx = inject_anomalies(y_orig)
    print(f"Injected {len(anom_idx)} anomalies ({len(anom_idx)/n*100:.1f}%)")

    # 3. Detect & clean
    flags = detect_anomalies(y_noisy)
    y_clean = clean_anomalies(y_noisy, flags)
    print(f"Detected {np.sum(flags)} anomalies")

    # 4–5 (Group 1). Polynomial regression on noisy data AND cleaned data
    p_noisy, deg_noisy, r2_noisy = best_poly(x, y_noisy)
    p_clean, deg_clean, r2_clean = best_poly(x, y_clean)
    print(f"Poly (noisy)  deg={deg_noisy}, R²={r2_noisy:.4f}")
    print(f"Poly (clean)  deg={deg_clean}, R²={r2_clean:.4f}")

    # 5 (Group 2). Choose α-β or α-β-γ based on α-β quality
    y_ab, v_ab = kalman_ab(y_clean)
    r2_ab = r2(y_clean, y_ab)
    if r2_ab >= 0.85:
        y_filter, v_filter = y_ab, v_ab
        filter_name = 'α-β'
        filter_label = f'α-β filter (R²={r2_ab:.3f})'
        print(f"Using α-β filter: R²={r2_ab:.4f}")
    else:
        y_filter, v_filter = kalman_abg(y_clean)
        r2_abg = r2(y_clean, y_filter)
        filter_name = 'α-β-γ'
        filter_label = f'α-β-γ filter (R²={r2_abg:.3f})'
        print(f"α-β R²={r2_ab:.4f} < 0.85 → switching to α-β-γ: R²={r2_abg:.4f}")

    # 6. Forecast 0.5 × n steps
    x_fut_p, y_poly_fut = forecast_poly(p_clean, n)
    x_fut_k, y_kal_fut = forecast_kalman(y_filter, v_filter, n)
    print(f"Forecast horizon: {len(x_fut_p)} steps (0.5 × {n})")

    # Plots
    fig, axes = plt.subplots(3, 1, figsize=(12, 12))

    axes[0].plot(y_noisy, label='Noisy data', alpha=0.6)
    axes[0].scatter(np.where(flags)[0], y_noisy[flags], color='red',
                    zorder=5, label='Detected anomalies', s=40)
    axes[0].plot(y_clean, 'g', label='Cleaned', alpha=0.8)
    axes[0].set_title('Anomaly detection (sliding window median+MAD, 3σ threshold)')
    axes[0].legend()

    axes[1].plot(y_clean, label='Cleaned data', alpha=0.7)
    axes[1].plot(p_noisy(x), 'b:', label=f'Poly noisy deg={deg_noisy} (R²={r2_noisy:.3f})')
    axes[1].plot(p_clean(x), 'r--', label=f'Poly clean deg={deg_clean} (R²={r2_clean:.3f})')
    axes[1].plot(y_filter, 'g-', label=filter_label)
    axes[1].set_title('Polynomial regression (MNK) vs filter')
    axes[1].legend()

    axes[2].plot(x, y_clean, label='Historical')
    axes[2].plot(x_fut_p, y_poly_fut, 'r--', label=f'Poly forecast +{len(x_fut_p)} steps')
    axes[2].plot(x_fut_k, y_kal_fut, 'g--', label=f'{filter_name} forecast +{len(x_fut_k)} steps')
    axes[2].set_title(f'Forecast (next {len(x_fut_p)} steps = 0.5 × {n})')
    axes[2].legend()

    plt.tight_layout()
    fig.savefig(os.path.join(RESULTS_DIR, 'lab2_results.png'), dpi=100)
    plt.show()
    print(f"Saved → results/lab2_results.png")


if __name__ == '__main__':
    main()
```

---

## 8. Section IV (Висновки) — multiple outdated statements

**change text**

[272] Old:
> Поліноміальна регресія 4-го степеня показала кращу здатність до апроксимації складних коливань курсу порівняно з моделями нижчих порядків (високе значення R^2).

New:
> Поліноміальна регресія з автоматичним вибором степеня (обрано deg=5, R²=0.59 для очищених даних) показала суттєве покращення якості апроксимації порівняно з тренуванням на зашумлених даних (R²=0.17), що підтверджує ефективність попередньої фільтрації аномалій.

[273] Old:
> alpha-beta фільтр Калмана забезпечив якісне згладжування…

New:
> α-β-γ фільтр Калмана (обраний автоматично, оскільки R²(α-β)=0.64 < 0.85) забезпечив якісне згладжування шумів із відстеженням прискорення процесу. Захист від розбіжності реалізовано через обмеження оцінки швидкості значенням ±5σ.

[274] Old:
> Побудований прогноз на 30 днів дозволяє оцінити ймовірний розвиток процесу…

New:
> Побудований прогноз на 15 кроків (0.5 × 30 спостережень згідно з умовою завдання) дозволяє оцінити ймовірний розвиток процесу, хоча його точність обмежена детермінованою природою полінома та відносною стаціонарністю курсу USD/UAH за аналізований період.

---

## 9. Replace Рис.1 image

**change image**

Replace with the new `results/lab2_results.png` generated by the latest run. The new chart shows:
- Plot 1: NBU USD/UAH data (~43.6–44.1 грн) with injected spike and median+MAD detection
- Plot 2: polynomial fits on both noisy and cleaned data + selected filter
- Plot 3: 15-step forecast (instead of old 30-step)

---

## 10. Project structure note

**change text** (section 3.3 or wherever project structure is described)

Output files now go to `results/` (not `report/`):

```
lab2/
├── src/
│   └── lab2.py
├── results/
│   └── lab2_results.png
├── report/
│   └── Мєшков_Андрій(укр.)_ІМ-52мп_2.docx
└── task/
    └── task.md
```
