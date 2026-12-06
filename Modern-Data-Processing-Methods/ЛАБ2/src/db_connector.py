"""
ЛАБ2 — Пункт 2: DB Connector → Kafka.
Reads every row from the SQLite 'starbucks' table and publishes each record
to the Kafka topic 'starbucks-from-db'.  This Python script simulates what
Kafka Connect's JDBC Source Connector does: it polls the database and streams
rows into a Kafka topic.
"""
import json
import os
import sqlite3
import time

from kafka import KafkaProducer

DB_PATH = os.path.join(os.path.dirname(__file__), "starbucks.db")
TOPIC = "starbucks-from-db"
BOOTSTRAP_SERVERS = "localhost:9092"


def run():
    if not os.path.exists(DB_PATH):
        print(f"DB not found: {DB_PATH}  — run db_loader.py first")
        return

    producer = KafkaProducer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        acks=1,
        key_serializer=lambda k: k.encode("utf-8"),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM starbucks").fetchall()
    conn.close()

    sent = 0
    for row in rows:
        rec = dict(row)
        key = rec["product_name"]
        producer.send(TOPIC, key=key, value=rec)
        sent += 1
        if sent <= 5 or sent % 200 == 0:
            print(f"[{sent:>4}] → {TOPIC}  key={key}  kcal={rec['calories']}")

    producer.flush()
    producer.close()
    print(f"\nDB Connector: sent {sent} records to topic '{TOPIC}'")


if __name__ == "__main__":
    run()
