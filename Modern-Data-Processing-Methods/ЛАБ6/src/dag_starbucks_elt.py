"""
ЛАБ6 — ELT pipeline with data validation (Apache Airflow).

DAG structure:
  extract → load_to_db → [transform_high_cal, transform_no_milk]
         → join_transforms → validate_data → [pass_validation / fail_validation]

Data: starbucks.csv (from ЛАБ3 variant)
DB:   SQLite (airflow_starbucks.db, created next to this file)
"""
import os
import sqlite3
from datetime import datetime, timedelta

import pandas as pd
from airflow import DAG
from airflow.operators.python import PythonOperator, BranchPythonOperator
from airflow.operators.empty import EmptyOperator

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "../../ЛАБ2/task/starbucks.csv")
DB_PATH = os.path.join(BASE_DIR, "airflow_starbucks.db")

default_args = {
    "owner": "airflow",
    "retries": 1,
    "retry_delay": timedelta(minutes=1),
}


# ── Tasks ─────────────────────────────────────────────────────────────────────

def extract(**context):
    df = pd.read_csv(CSV_PATH)
    context["ti"].xcom_push(key="row_count", value=len(df))
    print(f"Extracted {len(df)} rows from {CSV_PATH}")


def load_to_db(**context):
    df = pd.read_csv(CSV_PATH)
    conn = sqlite3.connect(DB_PATH)
    df.to_sql("starbucks", conn, if_exists="replace", index=False)
    conn.close()
    print(f"Loaded {len(df)} rows into SQLite table 'starbucks'")


def transform_high_cal(**context):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM starbucks WHERE calories > 200", conn)
    conn.close()
    df.to_sql("starbucks_high_cal", sqlite3.connect(DB_PATH), if_exists="replace", index=False)
    print(f"High-calorie (>200 kcal) records: {len(df)}")
    context["ti"].xcom_push(key="high_cal_count", value=len(df))


def transform_no_milk(**context):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM starbucks WHERE milk = 0", conn)
    conn.close()
    df.to_sql("starbucks_no_milk", sqlite3.connect(DB_PATH), if_exists="replace", index=False)
    total = float(df["calories"].sum()) if "calories" in df.columns else 0
    print(f"No-milk beverages: {len(df)}, total calories: {total:.0f}")
    context["ti"].xcom_push(key="no_milk_total_cal", value=total)


def validate_data(**context):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM starbucks", conn)
    conn.close()

    errors = []

    # Test 1: No null product_name
    nulls = df["product_name"].isna().sum()
    if nulls > 0:
        errors.append(f"FAIL: {nulls} null product_name values")
    else:
        print("PASS: No null product_name")

    # Test 2: calories in valid range [0, 1500]
    out_of_range = df[(df["calories"] < 0) | (df["calories"] > 1500)]
    if len(out_of_range) > 0:
        errors.append(f"FAIL: {len(out_of_range)} calories values out of [0,1500]")
    else:
        print("PASS: All calories in [0, 1500]")

    # Test 3: milk type valid (0–5)
    invalid_milk = df[~df["milk"].isin([0, 1, 2, 3, 4, 5])]
    if len(invalid_milk) > 0:
        errors.append(f"FAIL: {len(invalid_milk)} invalid milk type values")
    else:
        print("PASS: All milk types valid")

    # Test 4: No duplicate rows
    dupes = df.duplicated().sum()
    if dupes > 0:
        errors.append(f"FAIL: {dupes} duplicate rows")
    else:
        print("PASS: No duplicate rows")

    context["ti"].xcom_push(key="validation_errors", value=errors)
    context["ti"].xcom_push(key="validation_passed", value=len(errors) == 0)
    if errors:
        print("Validation ERRORS:\n" + "\n".join(errors))
    else:
        print("All validation tests PASSED.")


def branch_validation(**context):
    passed = context["ti"].xcom_pull(task_ids="validate_data", key="validation_passed")
    return "validation_passed" if passed else "validation_failed"


def on_pass(**context):
    errors = context["ti"].xcom_pull(task_ids="validate_data", key="validation_errors")
    print("Data validation PASSED. Pipeline complete.")


def on_fail(**context):
    errors = context["ti"].xcom_pull(task_ids="validate_data", key="validation_errors")
    raise ValueError("Data validation FAILED:\n" + "\n".join(errors or []))


# ── DAG ───────────────────────────────────────────────────────────────────────

with DAG(
    dag_id="starbucks_elt",
    description="ELT pipeline with data validation for Starbucks dataset",
    schedule=None,
    start_date=datetime(2024, 1, 1),
    catchup=False,
    default_args=default_args,
    tags=["lab6", "starbucks"],
) as dag:

    t_extract = PythonOperator(task_id="extract", python_callable=extract)
    t_load = PythonOperator(task_id="load_to_db", python_callable=load_to_db)
    t_high_cal = PythonOperator(task_id="transform_high_cal", python_callable=transform_high_cal)
    t_no_milk = PythonOperator(task_id="transform_no_milk", python_callable=transform_no_milk)
    t_join = EmptyOperator(task_id="join_transforms", trigger_rule="none_failed")
    t_validate = PythonOperator(task_id="validate_data", python_callable=validate_data)
    t_branch = BranchPythonOperator(task_id="branch_validation", python_callable=branch_validation)
    t_pass = PythonOperator(task_id="validation_passed", python_callable=on_pass)
    t_fail = PythonOperator(task_id="validation_failed", python_callable=on_fail)

    t_extract >> t_load >> [t_high_cal, t_no_milk] >> t_join >> t_validate >> t_branch
    t_branch >> [t_pass, t_fail]
