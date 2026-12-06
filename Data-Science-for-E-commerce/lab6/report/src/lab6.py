"""
Лабораторна робота 6 – Рівень II (9 балів)
"""

import os
import datetime
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import requests
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results')
os.makedirs(RESULTS_DIR, exist_ok=True)

WINDOW = 15   # вікно спостереження (кількість вхідних нейронів)
N_AHEAD = 30  # горизонт прогнозу (кроки вперед)


def _save(fig, name):
    fig.savefig(os.path.join(RESULTS_DIR, name), dpi=100, bbox_inches='tight')
    plt.close(fig)
    print(f"  Збережено → results/{name}")


# ── Отримання даних з API НБУ ─────────────────────────────────────────────────

def fetch_nbu_usd(n_days=120):
    """Завантажує курс USD/UAH з API НБУ за останні n_days банківських днів."""
    rows = []
    d = datetime.date.today()
    attempts = 0
    while len(rows) < n_days and attempts < n_days + 40:
        url = (f'https://bank.gov.ua/NBUStatService/v1/statdirectory/'
               f'exchange?valcode=USD&date={d.strftime("%Y%m%d")}&json')
        try:
            resp = requests.get(url, timeout=10)
            data = resp.json()
            if data:
                rows.append(data[0]['rate'])
        except Exception as e:
            print(f"  [warn] {d}: {e}")
        d -= datetime.timedelta(days=1)
        attempts += 1
    rows.reverse()
    series = np.array(rows, dtype=float)
    print(f"  Завантажено {len(series)} записів USD/UAH з API НБУ")
    return series


# ── Формування навчальної вибірки ─────────────────────────────────────────────

def make_windows(series, window):
    """Формує supervised dataset: X = [t-w..t-1], y = t."""
    X, y = [], []
    for i in range(window, len(series)):
        X.append(series[i - window:i])
        y.append(series[i])
    return np.array(X), np.array(y)


# ── Архітектура MLP ───────────────────────────────────────────────────────────
# Вхід:        WINDOW нейронів (MinMax-scaled)
# Прихований 1: 64 нейрони, ReLU
# Прихований 2: 32 нейрони, ReLU
# Вихід:       1 нейрон (лінійна), Adam, early stopping

def build_train(X_tr, y_tr):
    mlp = MLPRegressor(
        hidden_layer_sizes=(64, 32),
        activation='relu',
        solver='adam',
        max_iter=500,
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=20,
        random_state=42,
        verbose=False,
    )
    mlp.fit(X_tr, y_tr)
    return mlp


# ── Рекурсивний прогноз ───────────────────────────────────────────────────────

def forecast(mlp, scaler, last_window, n_ahead):
    """Рекурсивний прогноз: x̂_{t+1} = f(x_{t-w+1}, ..., x_t)."""
    buf = list(last_window)   # scaled values
    preds = []
    for _ in range(n_ahead):
        x = np.array(buf[-WINDOW:]).reshape(1, -1)
        y_sc = mlp.predict(x)[0]
        y = scaler.inverse_transform([[y_sc]])[0, 0]
        preds.append(y)
        buf.append(y_sc)
    return np.array(preds)


# ── Головна функція ───────────────────────────────────────────────────────────

def main():
    print("=== Лабораторна робота 6 – MLP для прогнозування USD/UAH ===\n")

    series = fetch_nbu_usd(n_days=120)

    scaler = MinMaxScaler()
    series_sc = scaler.fit_transform(series.reshape(-1, 1)).ravel()

    X, y = make_windows(series_sc, WINDOW)
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, shuffle=False)

    print(f"  Train: {len(X_tr)} зразків, Test: {len(X_te)} зразків")
    mlp = build_train(X_tr, y_tr)
    print(f"  Ітерацій навчання: {mlp.n_iter_}")

    y_pred_sc = mlp.predict(X_te)
    y_pred = scaler.inverse_transform(y_pred_sc.reshape(-1, 1)).ravel()
    y_true = scaler.inverse_transform(y_te.reshape(-1, 1)).ravel()

    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    mae = mean_absolute_error(y_true, y_pred)
    r2 = r2_score(y_true, y_pred)
    print(f"\n  RMSE = {rmse:.4f}  MAE = {mae:.4f}  R² = {r2:.4f}")

    last_win = series_sc[-WINDOW:]
    y_fut = forecast(mlp, scaler, last_win, N_AHEAD)
    print(f"  Прогноз (наступні {N_AHEAD} днів): "
          f"min={y_fut.min():.4f}, max={y_fut.max():.4f}, last={y_fut[-1]:.4f}")

    # Графік: навчання/тест + прогноз
    n_tr = len(X_tr)
    fig, axes = plt.subplots(2, 1, figsize=(12, 9))

    te_idx = np.arange(n_tr + WINDOW, n_tr + WINDOW + len(y_true))
    axes[0].plot(series[:n_tr + WINDOW], label='Train', alpha=0.6)
    axes[0].plot(te_idx, y_true, label='Test (факт)', alpha=0.8)
    axes[0].plot(te_idx, y_pred, 'r--', label=f'MLP прогноз (R²={r2:.3f})')
    axes[0].set_title('MLP: навчальна та тестова вибірки (USD/UAH, API НБУ)')
    axes[0].set_ylabel('Курс (грн)')
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    hist_x = np.arange(len(series))
    fut_x = np.arange(len(series), len(series) + N_AHEAD)
    axes[1].plot(hist_x, series, label='Історичні дані', alpha=0.7)
    axes[1].plot(fut_x, y_fut, 'r--', label=f'Прогноз +{N_AHEAD} днів')
    axes[1].set_title(f'Рекурсивний прогноз на {N_AHEAD} кроків вперед')
    axes[1].set_ylabel('Курс (грн)')
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    fig.suptitle('Лабораторна робота 6: MLP нейронна мережа (USD/UAH)', fontsize=13)
    fig.tight_layout()
    _save(fig, 'lab6_mlp.png')

    # Графік: крива навчання
    fig2, ax2 = plt.subplots(figsize=(8, 4))
    ax2.plot(mlp.loss_curve_, label='Втрати (train loss)')
    if mlp.validation_scores_ is not None:
        ax2.plot(mlp.validation_scores_, label='Val score (R²)')
    ax2.set_title('Крива навчання MLP')
    ax2.set_xlabel('Ітерація')
    ax2.set_ylabel('MSE / R²')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    _save(fig2, 'lab6_loss.png')

    print("\nГотово. Графіки збережено в папці lab6/report/results/")


if __name__ == '__main__':
    main()
