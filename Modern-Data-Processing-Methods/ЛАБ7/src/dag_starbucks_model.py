"""
ЛАБ7 — ML model training in Apache Airflow with XCom.

Extends the ЛАБ6 ELT pipeline with a machine learning stage:
  - Task: prepare features from SQLite
  - Task: train LogisticRegression (predict high_calorie = Calories > 200)
  - XCom: push model_id and train accuracy
  - Task: evaluate on test set
  - XCom: pull model_id and report results

DAG structure:
  extract → load_to_db → prepare_features → train_model → evaluate_model
"""
import os
import pickle
import sqlite3
import uuid
from datetime import datetime, timedelta

import pandas as pd
from airflow import DAG
from airflow.operators.python import PythonOperator

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "../../ЛАБ2/task/starbucks.csv")
DB_PATH = os.path.join(BASE_DIR, "airflow_starbucks_lab7.db")
MODEL_DIR = os.path.join(BASE_DIR, "models")
os.makedirs(MODEL_DIR, exist_ok=True)

FEATURE_COLS = ["total_fat_g", "sugar_g", "caffeine_mg", "serv_size_m_l", "whip"]
TARGET_COL = "high_calorie"
TEST_RATIO = 0.2

default_args = {
    "owner": "airflow",
    "retries": 1,
    "retry_delay": timedelta(minutes=1),
}


# ── Tasks ─────────────────────────────────────────────────────────────────────

def extract(**context):
    df = pd.read_csv(CSV_PATH)
    print(f"Extracted {len(df)} rows")
    context["ti"].xcom_push(key="row_count", value=len(df))


def load_to_db(**context):
    df = pd.read_csv(CSV_PATH)
    conn = sqlite3.connect(DB_PATH)
    df.to_sql("starbucks", conn, if_exists="replace", index=False)
    conn.close()
    print(f"Loaded {len(df)} rows into '{DB_PATH}'")


def prepare_features(**context):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM starbucks", conn)
    conn.close()

    for col in FEATURE_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    df[TARGET_COL] = (df["calories"].astype(float) > 200).astype(int)
    df = df.dropna(subset=FEATURE_COLS + [TARGET_COL])

    conn = sqlite3.connect(DB_PATH)
    df[FEATURE_COLS + [TARGET_COL]].to_sql("features", conn, if_exists="replace", index=False)
    conn.close()
    print(f"Feature table ready: {len(df)} rows, target balance: {df[TARGET_COL].value_counts().to_dict()}")
    context["ti"].xcom_push(key="feature_count", value=len(df))


def train_model(**context):
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    from sklearn.metrics import accuracy_score

    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM features", conn)
    conn.close()

    X = df[FEATURE_COLS].values
    y = df[TARGET_COL].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_RATIO, random_state=42, stratify=y
    )

    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s = scaler.transform(X_test)

    model = LogisticRegression(max_iter=500, random_state=42)
    model.fit(X_train_s, y_train)

    train_acc = accuracy_score(y_train, model.predict(X_train_s))
    test_acc = accuracy_score(y_test, model.predict(X_test_s))

    model_id = str(uuid.uuid4())[:8]
    model_path = os.path.join(MODEL_DIR, f"model_{model_id}.pkl")
    with open(model_path, "wb") as f:
        pickle.dump({"model": model, "scaler": scaler}, f)

    print(f"Model ID: {model_id}")
    print(f"Train accuracy: {train_acc:.4f}  |  Test accuracy: {test_acc:.4f}")
    print(f"Model saved: {model_path}")

    context["ti"].xcom_push(key="model_id", value=model_id)
    context["ti"].xcom_push(key="train_accuracy", value=round(train_acc, 4))
    context["ti"].xcom_push(key="test_accuracy", value=round(test_acc, 4))
    context["ti"].xcom_push(key="model_path", value=model_path)


def evaluate_model(**context):
    from sklearn.metrics import classification_report, confusion_matrix

    model_id = context["ti"].xcom_pull(task_ids="train_model", key="model_id")
    model_path = context["ti"].xcom_pull(task_ids="train_model", key="model_path")
    train_acc = context["ti"].xcom_pull(task_ids="train_model", key="train_accuracy")
    test_acc = context["ti"].xcom_pull(task_ids="train_model", key="test_accuracy")

    print(f"\n=== Evaluation Report (model_id={model_id}) ===")
    print(f"Train accuracy : {train_acc}")
    print(f"Test  accuracy : {test_acc}")

    with open(model_path, "rb") as f:
        bundle = pickle.load(f)

    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM features", conn)
    conn.close()

    from sklearn.model_selection import train_test_split
    X = df[FEATURE_COLS].values
    y = df[TARGET_COL].values
    _, X_test, _, y_test = train_test_split(X, y, test_size=TEST_RATIO, random_state=42, stratify=y)

    X_test_s = bundle["scaler"].transform(X_test)
    y_pred = bundle["model"].predict(X_test_s)

    print("\nClassification report:")
    print(classification_report(y_test, y_pred, target_names=["low-cal", "high-cal"]))
    print("Confusion matrix:")
    print(confusion_matrix(y_test, y_pred))
    context["ti"].xcom_push(key="evaluation_done", value=True)


# ── DAG ───────────────────────────────────────────────────────────────────────

with DAG(
    dag_id="starbucks_model_training",
    description="Train a calorie classifier on Starbucks data using XComs",
    schedule=None,
    start_date=datetime(2024, 1, 1),
    catchup=False,
    default_args=default_args,
    tags=["lab7", "starbucks", "ml"],
) as dag:

    t_extract = PythonOperator(task_id="extract", python_callable=extract)
    t_load = PythonOperator(task_id="load_to_db", python_callable=load_to_db)
    t_features = PythonOperator(task_id="prepare_features", python_callable=prepare_features)
    t_train = PythonOperator(task_id="train_model", python_callable=train_model)
    t_evaluate = PythonOperator(task_id="evaluate_model", python_callable=evaluate_model)

    t_extract >> t_load >> t_features >> t_train >> t_evaluate
