"""
Лабораторна робота 8 – Рівень II (9 балів)
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.svm import SVC
from sklearn.preprocessing import MinMaxScaler
from sklearn.model_selection import train_test_split, GridSearchCV, StratifiedKFold
from sklearn.metrics import (classification_report, confusion_matrix,
                             ConfusionMatrixDisplay, roc_auc_score, roc_curve)
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest

DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sample_data.xlsx')
DESC_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data_description.xlsx')
RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results')
os.makedirs(RESULTS_DIR, exist_ok=True)

# 21 scoring indicators (Variant 05)
FEATURES = [
    'loan_amount', 'loan_days', 'gender_id', 'children_count_id', 'education_id',
    'fact_addr_owner_type_id', 'has_immovables', 'has_movables', 'employment_type_id',
    'organization_type_id', 'organization_branch_id', 'empoyees_count_id',
    'seniority_years', 'monthly_income', 'income_frequency_id', 'income_source_id',
    'monthly_expenses', 'other_loans_has_closed', 'other_loans_active',
    'other_loans_about_current', 'other_loans_about_monthly',
]
assert len(FEATURES) == 21


# ── Data dictionary ───────────────────────────────────────────────────────────

def load_description():
    """Завантажує data_description.xlsx та виводить опис 21 обраного індикатора."""
    desc = pd.read_excel(DESC_PATH, engine='openpyxl')
    desc = desc[['Field_in_data', 'Description_of_information']].dropna(subset=['Field_in_data'])
    desc_map = dict(zip(desc['Field_in_data'], desc['Description_of_information']))
    print("=== 21 скоринговий індикатор (data_description.xlsx) ===")
    for i, f in enumerate(FEATURES, 1):
        print(f"  {i:2d}. {f}: {desc_map.get(f, '—')}")
    return desc_map


# ── Load & clean ──────────────────────────────────────────────────────────────

def load_clean():
    df = pd.read_excel(DATA_PATH, engine='openpyxl')

    # Binary target: 1 = risky (had overdue), 0 = safe
    df['target'] = (df['overdue_days'] > 0).astype(int)

    X = df[FEATURES].copy()
    y = df['target'].values

    # Fill missing values
    for col in X.columns:
        if X[col].isnull().any():
            X[col] = X[col].fillna(X[col].median())

    print(f"Loaded: {len(X)} applicants, {y.mean()*100:.1f}% risky")
    print(f"Class distribution: safe={int((y==0).sum())}, risky={int((y==1).sum())}")
    return X.values, y, X.columns.tolist()


# ── Normalization (min-max) ───────────────────────────────────────────────────
# x_norm = (x - x_min) / (x_max - x_min)

def normalize(X_tr, X_te):
    scaler = MinMaxScaler()
    return scaler.fit_transform(X_tr), scaler.transform(X_te), scaler


# ── SVM with GridSearchCV ─────────────────────────────────────────────────────

def train_svm(X_tr, y_tr):
    param_grid = {'C': [0.1, 1, 10], 'gamma': ['scale', 0.01], 'kernel': ['rbf']}
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    gs = GridSearchCV(SVC(probability=True, random_state=42),
                      param_grid, cv=cv, scoring='roc_auc', n_jobs=-1)
    gs.fit(X_tr, y_tr)
    print(f"\nBest SVM params: {gs.best_params_}  (CV AUC={gs.best_score_:.4f})")
    return gs.best_estimator_


# ── Fraud detection – IsolationForest ────────────────────────────────────────

def detect_fraud(X, feature_names, contamination=0.05):
    iso = IsolationForest(contamination=contamination, random_state=42)
    fraud_labels = iso.fit_predict(X)   # -1 = outlier/fraud, 1 = normal
    n_fraud = (fraud_labels == -1).sum()
    print(f"\nFraud detection: {n_fraud} suspicious applications "
          f"({n_fraud/len(X)*100:.1f}%)")
    return fraud_labels


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    load_description()
    X, y, feat_names = load_clean()
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2,
                                               stratify=y, random_state=42)
    X_tr_n, X_te_n, scaler = normalize(X_tr, X_te)

    # SVM
    svm = train_svm(X_tr_n, y_tr)
    y_pred = svm.predict(X_te_n)
    y_prob = svm.predict_proba(X_te_n)[:, 1]

    print("\n=== Classification Report ===")
    print(classification_report(y_te, y_pred, target_names=['Safe', 'Risky'],
                                zero_division=0))

    auc = roc_auc_score(y_te, y_prob)
    print(f"ROC-AUC = {auc:.4f}")

    # ── Бінарна скорингова оцінка (0 = кредит буде повернено, 1 = ризик) ────────
    score_df = pd.DataFrame({
        'scoring_binary': y_pred,           # 0 або 1
        'risk_probability': np.round(y_prob, 4),
        'actual': y_te,
        'verdict': np.where(y_pred == 0, 'Кредит буде повернено', 'Ризик неповернення'),
    })
    score_df.index.name = 'applicant_idx'
    print("\n=== Скорингова оцінка (перші 15 заявок тестової вибірки) ===")
    print(score_df.head(15).to_string())
    score_df.to_csv(os.path.join(RESULTS_DIR, 'lab8_scoring.csv'))
    print(f"  Збережено → results/lab8_scoring.csv  ({len(score_df)} заявок)")

    # Confusion matrix
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    ConfusionMatrixDisplay(confusion_matrix(y_te, y_pred),
                           display_labels=['Safe', 'Risky']).plot(ax=axes[0])
    axes[0].set_title('Confusion Matrix (SVM)')

    # ROC curve
    fpr, tpr, _ = roc_curve(y_te, y_prob)
    axes[1].plot(fpr, tpr, label=f'ROC (AUC={auc:.3f})')
    axes[1].plot([0, 1], [0, 1], 'k--')
    axes[1].set_xlabel('FPR'); axes[1].set_ylabel('TPR')
    axes[1].set_title('ROC Curve'); axes[1].legend()

    # PCA 2D cluster view
    pca = PCA(n_components=2)
    X_2d = pca.fit_transform(scaler.transform(X))
    axes[2].scatter(X_2d[:, 0], X_2d[:, 1], c=y, cmap='bwr', alpha=0.5, s=15)
    axes[2].set_title('Applicants in PCA space\n(red=risky, blue=safe)')
    axes[2].set_xlabel('PC1'); axes[2].set_ylabel('PC2')

    plt.tight_layout()
    fig.savefig(os.path.join(RESULTS_DIR, 'lab8_svm.png'), dpi=100, bbox_inches='tight')
    plt.close(fig)
    print("  Збережено → results/lab8_svm.png")

    # Feature importance (via SVM coefficients in linear case → use permutation proxy)
    print("\nTop-5 features by variance (proxy importance):")
    variances = np.var(scaler.transform(X), axis=0)
    top5 = sorted(zip(feat_names, variances), key=lambda x: x[1], reverse=True)[:5]
    for name, var in top5:
        print(f"  {name}: variance={var:.4f}")

    # Fraud detection
    fraud_labels = detect_fraud(X, feat_names)
    fraud_mask = fraud_labels == -1

    # Visualize fraud on PCA
    fig2, ax2 = plt.subplots(figsize=(8, 5))
    ax2.scatter(X_2d[~fraud_mask, 0], X_2d[~fraud_mask, 1],
                c='steelblue', alpha=0.4, s=15, label='Normal')
    ax2.scatter(X_2d[fraud_mask, 0], X_2d[fraud_mask, 1],
                c='red', s=40, label='Suspicious (fraud)')
    ax2.set_title('Fraud detection (IsolationForest) in PCA space')
    ax2.set_xlabel('PC1'); ax2.set_ylabel('PC2'); ax2.legend()
    fig2.savefig(os.path.join(RESULTS_DIR, 'lab8_fraud.png'), dpi=100, bbox_inches='tight')
    plt.close(fig2)
    print("  Збережено → results/lab8_fraud.png")


if __name__ == '__main__':
    main()
