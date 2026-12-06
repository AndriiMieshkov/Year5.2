"""
ЛАБ5 — Producer monitoring (Variant 14: 14 mod 3 = 2 → producer metrics).
Sends records from starbucks.csv to Kafka while collecting and publishing
producer metrics to the 'kafka-monitoring' topic.

Producer metrics tracked:
  - record-send-rate       (records per second sent)
  - request-rate           (requests per second)
  - outgoing-byte-rate     (bytes per second)
  - record-error-rate      (errors per second)
  - request-latency-avg    (avg request latency ms)
  - buffer-available-bytes (bytes still available in record buffer)
  - compression-rate-avg   (compression ratio; 1.0 = no compression)
"""
import csv
import json
import os
import time
from kafka import KafkaProducer

BOOTSTRAP_SERVERS = "localhost:9092"
DATA_TOPIC = "starbucks"
MONITOR_TOPIC = "kafka-monitoring"
CSV_PATH = os.path.join(os.path.dirname(__file__), "../task/starbucks.csv")
METRICS_INTERVAL = 5  # emit metrics every N records


METRIC_KEYS = [
    "record-send-rate",
    "request-rate",
    "outgoing-byte-rate",
    "record-error-rate",
    "request-latency-avg",
    "buffer-available-bytes",
    "compression-rate-avg",
]


def collect_metrics(producer: KafkaProducer) -> dict:
    raw = producer.metrics()
    result = {}
    for group, metrics in raw.items():
        for name, value in metrics.items():
            if name in METRIC_KEYS:
                result[name] = round(value, 4) if isinstance(value, float) else value
    return result


def main():
    data_producer = KafkaProducer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        key_serializer=lambda k: k.encode("utf-8"),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )
    monitor_producer = KafkaProducer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        key_serializer=lambda k: k.encode("utf-8"),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )

    sent = 0
    print(f"Producing to '{DATA_TOPIC}' and monitoring to '{MONITOR_TOPIC}'...\n")

    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            data_producer.send(DATA_TOPIC, key=row["product_name"], value=dict(row))
            sent += 1

            if sent % METRICS_INTERVAL == 0:
                metrics = collect_metrics(data_producer)
                metrics["timestamp"] = time.time()
                metrics["records_sent"] = sent
                monitor_producer.send(MONITOR_TOPIC, key="producer", value=metrics)
                print(f"[{sent} sent] metrics: {metrics}")
                time.sleep(0.1)

    data_producer.flush()
    data_producer.close()

    # Final metrics snapshot
    metrics = collect_metrics(data_producer)
    metrics["timestamp"] = time.time()
    metrics["records_sent"] = sent
    monitor_producer.send(MONITOR_TOPIC, key="producer", value=metrics)
    monitor_producer.flush()
    monitor_producer.close()

    print(f"\nDone. Sent {sent} records. Final metrics: {metrics}")


if __name__ == "__main__":
    main()
