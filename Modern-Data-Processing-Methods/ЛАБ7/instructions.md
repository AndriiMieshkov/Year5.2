# ЛАБ7 — ML Model Training in Airflow with XCom

## Prerequisites

```bash
python3 -m pip install pandas scikit-learn
```

Airflow is **optional** — you can run the full pipeline without it (see Option B).

## Option A — With Apache Airflow

```bash
python3 -m pip install apache-airflow
export AIRFLOW_HOME=~/airflow
airflow db migrate
airflow standalone
```

Copy DAG and run:
```bash
cp src/dag_starbucks_model.py ~/airflow/dags/
airflow dags trigger starbucks_model_training
```

View XCom values in Airflow UI:
- Open `http://localhost:8080`
- Admin → XComs → filter dag_id = `starbucks_model_training`
- See: `model_id`, `train_accuracy`, `test_accuracy`, `model_path`, `evaluation_done`

## Option B — Without Airflow (recommended for demo)

```bash
python3 src/run_dag.py
```

Expected output:
```
[prepare_features] 1147 rows  low-cal=531 high-cal=616
[train_model] model_id=b6863bbe  train_acc=0.9433  test_acc=0.9652
  [XCom push] model_id = 'b6863bbe'
  [XCom push] train_accuracy = 0.9433
  [XCom push] test_accuracy  = 0.9652

[evaluate_model]
  [XCom pull] model_id = 'b6863bbe'
  [XCom pull] test_accuracy = 0.9652

Classification Report:
                 precision  recall  f1-score
low-cal(<=200)     0.95      0.97    0.96
high-cal(>200)     0.98      0.96    0.97
      accuracy                       0.97
```

The trained model is saved to `src/models/model_<id>.pkl`.

## Generate report
```bash
python3 generate_report.py
```
