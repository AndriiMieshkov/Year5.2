"""
ЛАБ2 — Пункт 4: Власний споживач (Custom Consumer).
Reads streaming data from BOTH topics:
  - 'starbucks-from-db'  (data loaded via DB connector in point 2)
  - 'starbucks-random'   (random data from custom producer in point 3)
and displays each record on screen.
"""
import json

from kafka import KafkaConsumer, TopicPartition

BOOTSTRAP_SERVERS = "localhost:9092"
TOPICS = ["starbucks-from-db", "starbucks-random"]
GROUP_ID = "lab2-consumer-group"


def run(max_records: int = 20):
    consumer = KafkaConsumer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        enable_auto_commit=True,
        auto_offset_reset="earliest",
        group_id=GROUP_ID,
        key_deserializer=lambda k: k.decode("utf-8") if k else None,
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        consumer_timeout_ms=5000,
    )

    # Assign and seek both partitions from beginning
    tps = [TopicPartition(t, 0) for t in TOPICS]
    consumer.assign(tps)
    consumer.seek_to_beginning(*tps)

    print(f"Consuming from: {TOPICS}")
    print(f"{'offset':<7} {'topic':<22} {'product_name':<42} {'size':<8} {'kcal':<6} {'milk'}")
    print("-" * 105)

    count = 0
    for msg in consumer:
        r = msg.value
        print(
            f"{msg.offset:<7} "
            f"{msg.topic:<22} "
            f"{str(r.get('product_name', '')):<42} "
            f"{str(r.get('size', '')):<8} "
            f"{str(r.get('calories', '')):<6} "
            f"{r.get('milk', '')}"
        )
        count += 1
        if count >= max_records:
            break

    consumer.close()
    print(f"\n... (showed {count} records, Ctrl+C or increase max_records to see more)")


if __name__ == "__main__":
    run()
