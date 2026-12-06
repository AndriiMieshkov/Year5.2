# ЛАБ6 — ELT Pipeline with Data Validation (Apache Airflow)

## Prerequisites

```bash
python3 -m pip install pandas
```

Airflow is **optional** — you can run the full pipeline without it (see Option B).

## Option A — With Apache Airflow

Install:
```bash
python3 -m pip install apache-airflow
export AIRFLOW_HOME=~/airflow
airflow db migrate        # Airflow 3.x
airflow standalone        # starts webserver + scheduler, prints admin password
```

Copy DAG and run:
```bash
cp src/dag_starbucks_elt.py ~/airflow/dags/
airflow dags trigger starbucks_elt
```

Open `http://localhost:8080` → find `starbucks_elt` → click ▶ to trigger → watch graph view.

## Option B — Without Airflow (recommended for demo)

```bash
python3 src/run_dag.py
```

Expected output:
```
============================================================
ЛАБ6 — ELT Pipeline with Data Validation
============================================================
[extract] 1147 rows from CSV
[load_to_db] 1147 rows → SQLite
[transform_high_cal] 616 records with calories > 200
[transform_no_milk] 165 beverages, total calories: 11722
[validate_data]
  PASS  No null product_name
  PASS  calories in [0,1500]
  PASS  milk types valid (0-5)
  PASS  No duplicate rows
[branch_validation] → validation_passed
[validation_passed] Pipeline complete ✓
```

The SQLite database is created at `src/airflow_starbucks.db` and contains tables:
`starbucks`, `starbucks_high_cal`, `starbucks_no_milk`.

## Generate report
```bash
python3 generate_report.py
```
