"""
Lab 3 – Level II + Bonus (9 pts)
Variant 05 (May): CP-SAT scheduling + multi-criteria analysis (Voronin) + LP bonus
Install: pip install ortools
"""
import os
import collections
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from ortools.sat.python import cp_model
from ortools.linear_solver import pywraplp

RESULTS_DIR = os.path.join(os.path.dirname(__file__), '..', 'results')
os.makedirs(RESULTS_DIR, exist_ok=True)


# ── 1. CP-SAT Job-shop scheduling (Variant 05) ───────────────────────────────
# 4 jobs, 3 machines; each job = list of (machine, duration) tasks in order.
# Objective: minimize makespan.

JOBS_DATA = [
    [(0, 3), (1, 2), (2, 4)],   # Job 0
    [(1, 3), (0, 5), (2, 2)],   # Job 1
    [(2, 4), (1, 3), (0, 3)],   # Job 2
    [(0, 2), (2, 5), (1, 4)],   # Job 3
]

task_type = collections.namedtuple('task_type', 'start end interval')


def solve_jobshop():
    model = cp_model.CpModel()
    horizon = sum(d for job in JOBS_DATA for _, d in job)
    n_machines = 1 + max(m for job in JOBS_DATA for m, _ in job)

    all_tasks = {}
    machine_to_intervals = collections.defaultdict(list)

    for j, job in enumerate(JOBS_DATA):
        for k, (machine, dur) in enumerate(job):
            suffix = f'_{j}_{k}'
            start = model.NewIntVar(0, horizon, 'start' + suffix)
            end   = model.NewIntVar(0, horizon, 'end'   + suffix)
            iv    = model.NewIntervalVar(start, dur, end, 'iv' + suffix)
            all_tasks[(j, k)] = task_type(start=start, end=end, interval=iv)
            machine_to_intervals[machine].append(iv)

    # Precedence within each job
    for j, job in enumerate(JOBS_DATA):
        for k in range(len(job) - 1):
            model.Add(all_tasks[(j, k + 1)].start >= all_tasks[(j, k)].end)

    # No overlap on each machine
    for m in range(n_machines):
        model.AddNoOverlap(machine_to_intervals[m])

    makespan = model.NewIntVar(0, horizon, 'makespan')
    model.AddMaxEquality(makespan,
                         [all_tasks[(j, len(job) - 1)].end
                          for j, job in enumerate(JOBS_DATA)])
    model.Minimize(makespan)

    solver = cp_model.CpSolver()
    status = solver.Solve(model)

    print("=== CP-SAT Job-shop Scheduling ===")
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        makespan_val = int(solver.ObjectiveValue())
        print(f"Makespan = {makespan_val}")

        assigned = collections.defaultdict(list)
        for j, job in enumerate(JOBS_DATA):
            for k, (m, d) in enumerate(job):
                s = solver.Value(all_tasks[(j, k)].start)
                e = solver.Value(all_tasks[(j, k)].end)
                print(f"  Job {j} task {k}: machine {m}, [{s}, {e}]")
                assigned[m].append((s, d, j, k))

        _plot_gantt(assigned, n_machines, makespan_val)
        return makespan_val
    else:
        print("No solution found")
        return None


def _plot_gantt(assigned, n_machines, makespan):
    colors = plt.cm.Set2.colors
    fig, ax = plt.subplots(figsize=(12, 4))

    for m in range(n_machines):
        for (start, dur, job, task) in assigned[m]:
            ax.broken_barh([(start, dur)], (m - 0.4, 0.8),
                           facecolors=colors[job % len(colors)],
                           edgecolors='black', linewidth=0.8)
            ax.text(start + dur / 2, m, f'J{job}T{task}',
                    ha='center', va='center', fontsize=8)

    ax.set_yticks(range(n_machines))
    ax.set_yticklabels([f'Machine {i}' for i in range(n_machines)])
    ax.set_xlabel('Time')
    ax.set_xlim(0, makespan + 1)
    ax.set_title(f'Gantt Chart – Job-shop (makespan = {makespan})')
    handles = [plt.Rectangle((0, 0), 1, 1, color=colors[j % len(colors)])
               for j in range(len(JOBS_DATA))]
    ax.legend(handles, [f'Job {j}' for j in range(len(JOBS_DATA))],
              loc='upper right')
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS_DIR, 'lab3_gantt.png'), dpi=100)
    plt.close(fig)
    print("Gantt chart saved → results/lab3_gantt.png")


# ── 2. Multi-criteria analysis – Voronin non-linear compromise scheme ─────────
# Bank credit proposals — criteria and values defined by student.
# F_k_norm[i] = x_k[i] / sum(x_k)          (for мін criteria)
#             = (1/x_k[i]) / sum(1/x_k)     (for мах criteria)
# Integro[j]  = sum_k( G_k * (1 - F_k_norm[k,j])^(-1) )
# Lower Integro → better alternative.

ALT_NAMES = ['ПриватБанк', 'Ощадбанк', 'Укрексімбанк', 'Райффайзен', 'ПУМБ']

# Each entry: (direction, [values per alternative])
CREDIT_CRITERIA = {
    'Ставка (%)':          ('мін', [15.5, 17.0, 14.8, 16.2, 18.5]),
    'Термін (міс)':        ('мах', [60,   84,   48,   72,   36  ]),
    'Сума макс (тис UAH)': ('мах', [500,  300,  600,  400,  250 ]),
    'Час оформл. (дні)':   ('мін', [3,    5,    4,    2,    7   ]),
    'Кредит. рейтинг':     ('мах', [85,   78,   90,   88,   72  ]),
}


def voronin_nonlinear(matrix, directions, weights=None):
    """
    matrix     : (n_crit, n_alt) array
    directions : list of 'мін'/'мах' per criterion
    weights    : equal by default (G_k coefficients)
    Returns Integro score array; lower is better.
    """
    n_crit, n_alt = matrix.shape
    if weights is None:
        weights = np.ones(n_crit)
    g_norm = weights / weights.sum()

    F_norm = np.zeros_like(matrix, dtype=float)
    for i, d in enumerate(directions):
        row = matrix[i].astype(float)
        if d == 'мах':
            inv = 1.0 / (row + 1e-12)
            F_norm[i] = inv / inv.sum()
        else:
            F_norm[i] = row / (row.sum() + 1e-12)

    denom = np.clip(1.0 - F_norm, 1e-9, None)
    integro = np.sum(g_norm[:, None] * (denom ** -1), axis=0)
    return integro, F_norm


def solve_multicriteria():
    crits = list(CREDIT_CRITERIA.keys())
    directions = [v[0] for v in CREDIT_CRITERIA.values()]
    matrix = np.array([v[1] for v in CREDIT_CRITERIA.values()], dtype=float)

    integro, F_norm = voronin_nonlinear(matrix, directions)
    best_idx = np.argmin(integro)

    print("\n=== Multi-criteria Analysis (Voronin non-linear scheme) ===")
    for a, s in zip(ALT_NAMES, integro):
        mark = " ← optimal" if a == ALT_NAMES[best_idx] else ""
        print(f"  {a}: Integro = {s:.4f}{mark}")

    # Bar chart
    fig, ax = plt.subplots(figsize=(10, 4))
    colors_bar = ['green' if i == best_idx else 'steelblue'
                  for i in range(len(ALT_NAMES))]
    ax.bar(ALT_NAMES, integro, color=colors_bar)
    ax.set_title('Voronin Integro score (lower = better)')
    ax.set_ylabel('Integro')
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS_DIR, 'lab3_multicriteria.png'), dpi=100)
    plt.close(fig)

    # 3D OLAP cube – normalized criteria per alternative
    fig3 = plt.figure(figsize=(12, 7))
    ax3 = fig3.add_subplot(projection='3d')
    clr = ['#4bb2c5', '#c5b47f', '#EAA228', '#579575', '#839557']
    xg = np.arange(len(ALT_NAMES), dtype=float)
    for i in range(len(crits)):
        ax3.bar(xg, F_norm[i], zs=i, zdir='y',
                color=clr[i % len(clr)], alpha=0.8)
    ax3.set_xlabel('Alternative')
    ax3.set_ylabel('Criterion')
    ax3.set_zlabel('Normalized value')
    ax3.set_xticks(xg)
    ax3.set_xticklabels([a[:8] for a in ALT_NAMES], fontsize=7)
    ax3.set_yticks(range(len(crits)))
    ax3.set_yticklabels([c[:10] for c in crits], fontsize=7)
    ax3.set_title('OLAP cube – F_norm per criterion and alternative')
    fig3.tight_layout()
    fig3.savefig(os.path.join(RESULTS_DIR, 'lab3_olap_cube.png'), dpi=100)
    plt.close(fig3)
    print("Charts saved → results/lab3_multicriteria.png, lab3_olap_cube.png")

    return ALT_NAMES[best_idx]


# ── 3. Bonus: Linear Programming (OR-Tools LP) ───────────────────────────────
# Problem from Lecture_6:
# Maximize  5x1 + 4x2
# Subject to:  6x1 + 4x2 <= 24,  x1 + 2x2 <= 6,  x1, x2 >= 0

def solve_lp():
    solver = pywraplp.Solver.CreateSolver('GLOP')
    x1 = solver.NumVar(0, solver.infinity(), 'x1')
    x2 = solver.NumVar(0, solver.infinity(), 'x2')

    solver.Add(6 * x1 + 4 * x2 <= 24)
    solver.Add(x1 + 2 * x2 <= 6)
    solver.Maximize(5 * x1 + 4 * x2)

    status = solver.Solve()
    print("\n=== Bonus: Linear Programming ===")
    if status == pywraplp.Solver.OPTIMAL:
        x1v, x2v = x1.solution_value(), x2.solution_value()
        obj = solver.Objective().Value()
        print(f"Maximize 5x1 + 4x2  s.t. 6x1+4x2<=24, x1+2x2<=6")
        print(f"  x1 = {x1v:.4f},  x2 = {x2v:.4f},  obj = {obj:.4f}")

        fig, ax = plt.subplots(figsize=(6, 5))
        t = np.linspace(0, 5, 200)
        ax.plot(t, (24 - 6 * t) / 4, label='6x1+4x2=24')
        ax.plot(t, (6 - t) / 2,      label='x1+2x2=6')
        ax.fill_between(t, 0,
                        np.minimum((24 - 6*t)/4, (6-t)/2).clip(0),
                        alpha=0.2, label='Feasible region')
        ax.scatter([x1v], [x2v], color='red', zorder=5, s=100, label='Optimal')
        ax.set_xlim(0, 5); ax.set_ylim(0, 7)
        ax.set_xlabel('x1'); ax.set_ylabel('x2')
        ax.legend(); ax.set_title('LP graphical solution')
        fig.tight_layout()
        fig.savefig(os.path.join(RESULTS_DIR, 'lab3_lp.png'), dpi=100)
        plt.close(fig)
        print("Chart saved → results/lab3_lp.png")


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    solve_jobshop()
    best = solve_multicriteria()
    print(f"\nBest alternative (multi-criteria): {best}")
    solve_lp()


if __name__ == '__main__':
    main()
