"""
ЛАБ6 — Run all DAG tasks directly without Airflow.
python3 src/run_dag.py
"""
import os, sqlite3
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "../../ЛАБ2/task/starbucks.csv")
DB_PATH  = os.path.join(BASE_DIR, "airflow_starbucks.db")


class TI:
    """Minimal XCom-like task instance."""
    def __init__(self): self._x = {}
    def xcom_push(self, key, value): self._x[key] = value; print(f"  [XCom] {key} = {value}")
    def xcom_pull(self, task_ids=None, key=None): return self._x.get(key)

def ctx(): c = type("C", (), {})(); c.ti = TI(); return c


def extract(ti=None, **_):
    df = pd.read_csv(CSV_PATH)
    print(f"[extract] {len(df)} rows from CSV")
    ti.xcom_push("row_count", len(df))

def load_to_db(ti=None, **_):
    df = pd.read_csv(CSV_PATH)
    conn = sqlite3.connect(DB_PATH)
    df.to_sql("starbucks", conn, if_exists="replace", index=False)
    conn.close()
    print(f"[load_to_db] {len(df)} rows → SQLite ({DB_PATH})")

def transform_high_cal(ti=None, **_):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM starbucks WHERE calories > 200", conn); conn.close()
    sqlite3.connect(DB_PATH).execute("DROP TABLE IF EXISTS starbucks_high_cal")
    df.to_sql("starbucks_high_cal", sqlite3.connect(DB_PATH), if_exists="replace", index=False)
    print(f"[transform_high_cal] {len(df)} records with calories > 200")
    ti.xcom_push("high_cal_count", len(df))

def transform_no_milk(ti=None, **_):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM starbucks WHERE milk = 0", conn); conn.close()
    df.to_sql("starbucks_no_milk", sqlite3.connect(DB_PATH), if_exists="replace", index=False)
    total = float(df["calories"].sum())
    print(f"[transform_no_milk] {len(df)} beverages, total calories: {total:.0f}")
    ti.xcom_push("no_milk_total_cal", total)

def validate_data(ti=None, **_):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM starbucks", conn); conn.close()
    errors = []
    tests = [
        ("No null product_name",  df["product_name"].isna().sum() == 0),
        ("calories in [0,1500]",  len(df[(df["calories"] < 0) | (df["calories"] > 1500)]) == 0),
        ("milk types valid (0-5)", len(df[~df["milk"].isin([0,1,2,3,4,5])]) == 0),
        ("No duplicate rows",      df.duplicated().sum() == 0),
    ]
    print("[validate_data]")
    for name, ok in tests:
        status = "PASS" if ok else "FAIL"
        print(f"  {status}  {name}")
        if not ok: errors.append(name)
    ti.xcom_push("validation_errors", errors)
    ti.xcom_push("validation_passed", len(errors) == 0)

def branch_validation(ti=None, **_):
    passed = ti.xcom_pull(key="validation_passed")
    result = "validation_passed" if passed else "validation_failed"
    print(f"[branch_validation] → {result}")
    return result

def on_pass(**_):  print("[validation_passed] Pipeline complete ✓")
def on_fail(ti=None, **_):
    errors = ti.xcom_pull(key="validation_errors")
    raise ValueError(f"Validation FAILED: {errors}")


if __name__ == "__main__":
    print("=" * 60)
    print("ЛАБ6 — ELT Pipeline with Data Validation")
    print("=" * 60)
    c = ctx()
    ti = c.ti
    extract(ti=ti); load_to_db(ti=ti)
    transform_high_cal(ti=ti); transform_no_milk(ti=ti)
    validate_data(ti=ti)
    result = branch_validation(ti=ti)
    if result == "validation_passed": on_pass(ti=ti)
    else: on_fail(ti=ti)
