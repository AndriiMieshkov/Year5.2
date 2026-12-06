# ЛАБ2 — Producers & Consumers

## Setup

```bash
pip install -r src/requirements.txt
```

## Topics

```bash
# Run from the repo root
ЛАБ1/src/bin/kafka-topics.sh --create \
  --topic starbucks \
  --bootstrap-server localhost:9092 \
  --partitions 1 --replication-factor 1
```

## Run

Terminal 1 — consumer (start first so no messages are missed):
```bash
python3 src/consumer.py
```

Terminal 2 — producer (reads starbucks.csv and sends to Kafka):
```bash
python3 src/producer.py
```

The producer sends each row of `starbucks.csv` as a JSON message with `Product_Name` as the key.
The consumer prints each received message with offset, name, size, calories, and milk type.
