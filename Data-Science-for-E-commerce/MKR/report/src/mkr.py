"""
МКР — Білет №2, Питання 3
"""
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy import stats

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results')
os.makedirs(RESULTS_DIR, exist_ok=True)

# ── Параметри моделі ──────────────────────────────────────────────────────────
A0, A1, A2 = 5.0, 2.0, -0.3   # справжні коефіцієнти квадратичного закону
SIGMA = 3.0                    # стандартне відхилення нормальної похибки
N = 60                         # кількість вимірів
X_MIN, X_MAX = -5.0, 10.0

np.random.seed(42)


def generate_measurements():
    """Генерує виміри: y_meas = y_true + ε, ε ~ N(0, σ²)."""
    x = np.linspace(X_MIN, X_MAX, N)
    y_true = A0 + A1 * x + A2 * x**2
    eps = np.random.normal(0, SIGMA, N)
    y_meas = y_true + eps
    return x, y_true, y_meas, eps


def fit_model(x, y_meas):
    """МНК-апроксимація поліномом 2-го ступеня."""
    coeffs = np.polyfit(x, y_meas, 2)   # [a2, a1, a0]
    a2_f, a1_f, a0_f = coeffs
    y_fit = np.polyval(coeffs, x)
    return a0_f, a1_f, a2_f, y_fit


def compute_stats(y_meas, y_fit):
    """Статистичні характеристики залишків."""
    res = y_meas - y_fit
    mean_e  = np.mean(res)
    std_e   = np.std(res, ddof=1)
    rmse    = np.sqrt(np.mean(res**2))
    ss_res  = np.sum(res**2)
    ss_tot  = np.sum((y_meas - np.mean(y_meas))**2)
    r2      = 1 - ss_res / ss_tot
    w_stat, p_val = stats.shapiro(res)
    return {'mean': mean_e, 'std': std_e, 'rmse': rmse,
            'r2': r2, 'sw_w': w_stat, 'sw_p': p_val, 'residuals': res}


def main():
    print("=== МКР Білет №2 — Модель виміру (квадратичний закон + N(0,σ²)) ===\n")

    x, y_true, y_meas, eps = generate_measurements()
    a0_f, a1_f, a2_f, y_fit = fit_model(x, y_meas)
    s = compute_stats(y_meas, y_fit)

    print(f"Модель: y(x) = {A0} + {A1}·x + ({A2})·x²,  σ = {SIGMA},  N = {N}")
    print(f"\nПараметри апроксимації (МНК):")
    print(f"  a0: {A0:.4f} → {a0_f:.4f}  (похибка {abs(A0-a0_f):.4f})")
    print(f"  a1: {A1:.4f} → {a1_f:.4f}  (похибка {abs(A1-a1_f):.4f})")
    print(f"  a2: {A2:.4f} → {a2_f:.4f}  (похибка {abs(A2-a2_f):.4f})")
    print(f"\nСтатистичні характеристики залишків:")
    print(f"  M[ε] = {s['mean']:.4f}   (очікується ≈ 0)")
    print(f"  σ[ε] = {s['std']:.4f}    (задано σ = {SIGMA})")
    print(f"  RMSE = {s['rmse']:.4f}")
    print(f"  R²   = {s['r2']:.4f}")
    print(f"\nТест Шапіро-Уілка (нормальність залишків):")
    verdict = "нормальний розподіл підтверджується ✓" if s['sw_p'] > 0.05 else "відхилення від нормальності"
    print(f"  W = {s['sw_w']:.4f},  p = {s['sw_p']:.4f}  →  {verdict}")

    # ── Графіки ───────────────────────────────────────────────────────────────
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))

    # 1. Модель виміру
    axes[0].scatter(x, y_meas, s=20, alpha=0.6, color='steelblue', label='Виміри $y_{meas}$')
    axes[0].plot(x, y_true, 'g-', lw=2, label='Справжній сигнал $y(x)$')
    axes[0].plot(x, y_fit, 'r--', lw=2,
                 label=f'МНК: {a2_f:.2f}x²+{a1_f:.2f}x+{a0_f:.2f}\n(R²={s["r2"]:.3f})')
    axes[0].set_title('Модель виміру: квадратичний закон + $N(0,σ²)$')
    axes[0].set_xlabel('x'); axes[0].set_ylabel('y')
    axes[0].legend(fontsize=8); axes[0].grid(True, alpha=0.3)

    # 2. Залишки
    axes[1].scatter(x, s['residuals'], s=18, color='orange', alpha=0.7, label='Залишки ε')
    axes[1].axhline(0, color='k', lw=1)
    axes[1].axhline(s['mean'], color='r', lw=1.5, linestyle='--',
                    label=f'M[ε] = {s["mean"]:.3f}')
    axes[1].axhline( s['std'], color='g', lw=1.5, linestyle=':',
                    label=f'±σ[ε] = {s["std"]:.2f}')
    axes[1].axhline(-s['std'], color='g', lw=1.5, linestyle=':')
    axes[1].set_title('Залишки апроксимації')
    axes[1].set_xlabel('x'); axes[1].set_ylabel('$ε = y_{meas} - y_{fit}$')
    axes[1].legend(fontsize=8); axes[1].grid(True, alpha=0.3)

    # 3. Розподіл похибок
    axes[2].hist(s['residuals'], bins=15, density=True,
                 color='steelblue', edgecolor='black', alpha=0.7, label='Гістограма ε')
    xn = np.linspace(s['residuals'].min(), s['residuals'].max(), 200)
    axes[2].plot(xn, stats.norm.pdf(xn, s['mean'], s['std']),
                 'r-', lw=2.5, label=f'$N({s["mean"]:.2f},\\ {s["std"]:.2f}^2)$')
    axes[2].set_title(f'Розподіл похибок виміру\n(Шапіро-Уілк: p={s["sw_p"]:.3f})')
    axes[2].set_xlabel('ε'); axes[2].set_ylabel('Щільність')
    axes[2].legend(fontsize=8); axes[2].grid(True, alpha=0.3)

    fig.suptitle('МКР Білет №2: Модель виміру — квадратичний закон + нормальна похибка',
                 fontsize=12)
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS_DIR, 'mkr_model.png'), dpi=100, bbox_inches='tight')
    plt.close(fig)
    print("\n  Збережено → results/mkr_model.png")


if __name__ == '__main__':
    main()
