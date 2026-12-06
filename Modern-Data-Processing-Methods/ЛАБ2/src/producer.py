import csv
import json
import time
from kafka import KafkaProducer

BOOTSTRAP_SERVERS = "localhost:9092"
TOPIC = "starbucks"
CSV_PATH = "../task/starbucks.csv"
DELAY_SEC = 0.05


def main():
    producer = KafkaProducer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        key_serializer=lambda k: k.encode("utf-8"),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )

    sent = 0
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = row["product_name"]
            producer.send(TOPIC, key=key, value=dict(row))
            sent += 1
            print(f"[{sent}] Sent: {key} | Calories={row['calories']} | Milk={row['milk']}")
            time.sleep(DELAY_SEC)

    producer.flush()
    producer.close()
    print(f"\nDone. Sent {sent} records to topic '{TOPIC}'.")


if __name__ == "__main__":
    main()
