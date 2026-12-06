# Лабораторна робота 8 – Рівень II (9 балів)
**Варіант 05 (травень)**: SVM скоринг + виявлення фальсифікацій

## Вхідні дані
`sample_data.xlsx` – 499 заявок, 67 ознак

## 21 скорингових показник (Варіант 05)
loan_amount, loan_days, gender_id, children_count_id, education_id,
fact_addr_owner_type_id, has_immovables, has_movables, employment_type_id,
organization_type_id, organization_branch_id, empoyees_count_id, seniority_years,
monthly_income, income_frequency_id, income_source_id, monthly_expenses,
other_loans_has_closed, other_loans_active, other_loans_about_current, other_loans_about_monthly

**Цільова змінна:** y = 1 якщо overdue_days > 0 (ризиковий), y = 0 (безпечний)

## Формули

**Мін-макс нормалізація:**
$$x_{norm} = \frac{x - x_{min}}{x_{max} - x_{min}}$$

**SVM (RBF kernel, soft-margin):**
$$\min_{w,b,\xi} \frac{1}{2}\|w\|^2 + C\sum_i\xi_i, \quad K(x,z)=e^{-\gamma\|x-z\|^2}$$

Підбір гіперпараметрів: GridSearchCV (C ∈ {0.1, 1, 10}, γ ∈ {scale, 0.01})

**ROC-AUC:**
$$AUC = \int_0^1 TPR(FPR)\,d(FPR)$$

**IsolationForest (виявлення аномалій):**
$$score(x) = 2^{-E[h(x)]/c(n)}$$

---

## Програмний код
```python
# [PASTE CODE FROM lab8/src/lab8.py]
```

---

## Результати

### SVM
- Best params: C=..., γ=..., kernel=rbf
- CV AUC = ...

### Classification Report
[ВСТАВИТИ ЗВІТ]

| Метрика | Safe | Risky |
|---|---|---|
| Precision | ... | ... |
| Recall | ... | ... |
| F1 | ... | ... |

ROC-AUC = ...

[ВСТАВИТИ ГРАФІК: lab8_svm.png]

### Виявлення фальсифікацій
- Підозрілих заявок: ... (5%)
[ВСТАВИТИ ГРАФІК: lab8_fraud.png]

## Висновки
[...]
