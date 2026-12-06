"""
ЛАБ7 — Run all DAG tasks directly without Airflow.
python3 src/run_dag.py
"""
import os, sqlite3, uuid, pickle
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
CSV_PATH    = os.path.join(BASE_DIR, "../../ЛАБ2/task/starbucks.csv")
DB_PATH     = os.path.join(BASE_DIR, "airflow_starbucks_lab7.db")
MODEL_DIR   = os.path.join(BASE_DIR, "models")
FEATURE_COLS = ["total_fat_g","sugar_g","caffeine_mg","serv_size_m_l","whip"]
TARGET_COL   = "high_calorie"
os.makedirs(MODEL_DIR, exist_ok=True)


class TI:
    def __init__(self): self._x = {}
    def xcom_push(self, key, value): self._x[key] = value; print(f"  [XCom push] {key} = {repr(value)}")
    def xcom_pull(self, task_ids=None, key=None): v = self._x.get(key); print(f"  [XCom pull] {key} = {repr(v)}"); return v


def extract(ti, **_):
    df = pd.read_csv(CSV_PATH)
    print(f"[extract] {len(df)} rows"); ti.xcom_push("row_count", len(df))

def load_to_db(ti, **_):
    df = pd.read_csv(CSV_PATH)
    conn = sqlite3.connect(DB_PATH); df.to_sql("starbucks", conn, if_exists="replace", index=False); conn.close()
    print(f"[load_to_db] {len(df)} rows → {DB_PATH}")

def prepare_features(ti, **_):
    conn = sqlite3.connect(DB_PATH); df = pd.read_sql("SELECT * FROM starbucks", conn); conn.close()
    for col in FEATURE_COLS: df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    df[TARGET_COL] = (df["calories"].astype(float) > 200).astype(int)
    df = df.dropna(subset=FEATURE_COLS + [TARGET_COL])
    conn = sqlite3.connect(DB_PATH)
    df[FEATURE_COLS + [TARGET_COL]].to_sql("features", conn, if_exists="replace", index=False); conn.close()
    balance = df[TARGET_COL].value_counts().to_dict()
    print(f"[prepare_features] {len(df)} rows  low-cal={balance.get(0,0)} high-cal={balance.get(1,0)}")
    ti.xcom_push("feature_count", len(df))

def train_model(ti, **_):
    conn = sqlite3.connect(DB_PATH); df = pd.read_sql("SELECT * FROM features", conn); conn.close()
    X, y = df[FEATURE_COLS].values, df[TARGET_COL].values
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    scaler = StandardScaler()
    X_tr = scaler.fit_transform(X_train); X_te = scaler.transform(X_test)
    model = LogisticRegression(max_iter=500, random_state=42); model.fit(X_tr, y_train)
    tr_acc = accuracy_score(y_train, model.predict(X_tr))
    te_acc = accuracy_score(y_test,  model.predict(X_te))
    mid = str(uuid.uuid4())[:8]
    path = os.path.join(MODEL_DIR, f"model_{mid}.pkl")
    with open(path, "wb") as f: pickle.dump({"model": model, "scaler": scaler}, f)
    print(f"[train_model] model_id={mid}  train_acc={tr_acc:.4f}  test_acc={te_acc:.4f}")
    ti.xcom_push("model_id", mid); ti.xcom_push("train_accuracy", round(tr_acc, 4))
    ti.xcom_push("test_accuracy", round(te_acc, 4)); ti.xcom_push("model_path", path)

def evaluate_model(ti, **_):
    mid    = ti.xcom_pull(key="model_id")
    tr_acc = ti.xcom_pull(key="train_accuracy")
    te_acc = ti.xcom_pull(key="test_accuracy")
    path   = ti.xcom_pull(key="model_path")
    print(f"\n[evaluate_model] model_id={mid}  train={tr_acc}  test={te_acc}")
    with open(path, "rb") as f: bundle = pickle.load(f)
    conn = sqlite3.connect(DB_PATH); df = pd.read_sql("SELECT * FROM features", conn); conn.close()
    X, y = df[FEATURE_COLS].values, df[TARGET_COL].values
    _, X_test, _, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    y_pred = bundle["model"].predict(bundle["scaler"].transform(X_test))
    print(classification_report(y_test, y_pred, target_names=["low-cal(<=200)", "high-cal(>200)"]))
    print("Confusion matrix:\n", confusion_matrix(y_test, y_pred))
    ti.xcom_push("evaluation_done", True)


if __name__ == "__main__":
    print("=" * 60)
    print("ЛАБ7 — ML Model Training Pipeline with XCom")
    print("=" * 60)
    ti = TI()
    extract(ti); load_to_db(ti); prepare_features(ti); train_model(ti); evaluate_model(ti)
