# fix.md — Lab 3 report corrections

Issues found by comparing the fixed `lab3.py` output (run 2026-05-17) against the `.docx` report.

---

## 1. Code used `Pr1.xls` from task folder — not allowed

**change code** (already fixed in src)

The original code loaded `task/Lab_work_3/Pr1.xls` (the professor's example file) for the multi-criteria analysis. The task explicitly says: *"Формування показників та критеріїв ефективності, синтез багатокритеріальної оптимізаційної моделі здійснити самостійно."*

All criteria and alternative values are now defined inline in code as `CREDIT_CRITERIA` and `ALT_NAMES` — no external files used.

Also fixed: `REPORT_DIR` path was wrong (`'..', 'report'` from `report/src/` → resolved to `report/report/`). Now `RESULTS_DIR = '../results'` → resolves correctly to `report/results/`.

---

## 2. Section І. Мета — copied from Lab 2

**change text**

Location: paragraph [53]

Old text (wrong — this is Lab 2's Мета):
> Виявити дослідити та узагальнити особливості реалізації процесів статистичного навчання із застосуванням методів обробки Big Data масивів та калмановської рекурентної фільтрації з використанням можливостей мови програмування Python.

New text:
> Виявити, дослідити та узагальнити особливості реалізації методів підтримки прийняття рішень: багатокритеріального оцінювання альтернатив (метод Вороніна), задачі календарного планування (CP-SAT) та лінійного програмування з використанням бібліотеки Google OR-Tools мовою Python.

---

## 3. Section 3.1 — Multi-criteria model describes wrong formula notation

**change text**

Location: paragraph [76]

Old text:
> Оптимальною вважається альтернатива з мінімальним значенням Phi.

New text (consistent with Voronin Integro notation used in code):
> Оптимальною вважається альтернатива з мінімальним значенням Integro (Φ).

---

## 3. Section 3.2 — "Модуль імпорту" describes loading Oschadbank/Pr1.xls

**change text**

Location: any paragraph that mentions loading data from a file for multi-criteria.

The multi-criteria data is no longer loaded from a file. Replace with:
> Модуль даних: Критерії та альтернативи кредитних пропозицій банків задано безпосередньо в коді у вигляді словника `CREDIT_CRITERIA` (5 критеріїв, 5 банків-альтернатив).

---

## 4. Section 3.4 — Results table / figures need updating

**change text** (Integro scores)

The multi-criteria results with the new self-defined data (run 2026-05-17):

| Банк-альтернатива | Integro | Місце |
|---|---|---|
| ПриватБанк | 1.2074 | 3 |
| Ощадбанк | 1.2637 | 4 |
| Укрексімбанк | 1.2232 | 2 |
| **Райффайзен** | **1.1976** | **1 (оптимум)** |
| ПУМБ | 1.3893 | 5 |

LP results (unchanged — from Lecture_6):
> x1 = 3.0000, x2 = 1.5000, obj = 21.0000

CP-SAT results (unchanged):
> Makespan = 15

---

## 5. Section 3.5 — Program code is the old version

**change code**

Replace entire code block with the current `report/src/lab3.py`.

Key differences from old version:
- Removed `DATA_PATH`, `_parse_pr1()`, `pandas` import — no file I/O for multi-criteria
- Added `ALT_NAMES` and `CREDIT_CRITERIA` dict (self-defined bank credit data)
- `REPORT_DIR` → `RESULTS_DIR` pointing to `../results`
- `solve_multicriteria()` uses inline data instead of reading XLS

---

## 6. Section IV Висновки — update multi-criteria conclusion

**change text**

Location: paragraph [378]

Old:
> Об'єктивність рішень: Метод Вороніна дозволив інтегрувати суперечливі критерії (наприклад, ціна та якість) в єдину метрику, що забезпечує математичне обґрунтування вибору найкращої альтернативи.

New:
> Об'єктивність рішень: Метод Вороніна дозволив інтегрувати 5 суперечливих критеріїв оцінювання кредитних пропозицій (відсоткова ставка, термін, максимальна сума, час оформлення, кредитний рейтинг) в єдину метрику Integro. Оптимальною визнано пропозицію Райффайзен банку (Integro = 1.1976) — завдяки найкоротшому часу оформлення (2 дні) та високому кредитному рейтингу (88).

---

## 7. Replace all figures (Рис.1, Рис.2 etc.)

**change image**

Replace with updated charts from `report/results/`:
- `lab3_gantt.png` — Gantt chart, makespan = 15 (unchanged)
- `lab3_multicriteria.png` — Integro bar chart with new bank data (Райффайзен highlighted green)
- `lab3_olap_cube.png` — 3D OLAP cube with new criteria labels
- `lab3_lp.png` — LP graphical solution (unchanged, x1=3, x2=1.5, obj=21)

---

## 8. Project structure note

Current structure matches the target:

```
lab3/
├── Мєшков_Андрій(укр.)_ІМ-52мп_3.docx   ← doc at root
├── report.md                               ← at root
├── fix.md                                  ← at root (this file)
├── report/
│   ├── Мєшков_Андрій(укр.)_ІМ-52мп_3.pdf
│   ├── src/
│   │   └── lab3.py
│   └── results/
│       ├── lab3_gantt.png
│       ├── lab3_multicriteria.png
│       ├── lab3_olap_cube.png
│       └── lab3_lp.png
└── task/
    ├── task.md
    ├── Lab_work_3.pdf
    └── Lab_work_3/
        └── (example files — not used)
```
