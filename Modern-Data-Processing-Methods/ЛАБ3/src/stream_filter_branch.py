"""
ЛАБ3 — Variant 14
1. Filter beverages with Calories > 200.
2. Branch by Milk type:
   Milk=0 (none)    → topic starbucks-no-milk
   Milk=4 (coconut) → topic starbucks-coconut-milk
   other            → topic starbucks-other-milk
"""
import json
from kafka import KafkaConsumer, KafkaProducer

BOOTSTRAP_SERVERS = "localhost:9092"
INPUT_TOPIC = "starbucks"
TOPIC_NO_MILK = "starbucks-no-milk"
TOPIC_COCONUT = "starbucks-coconut-milk"
TOPIC_OTHER = "starbucks-other-milk"
GROUP_ID = "lab3-filter-branch"

CALORIE_THRESHOLD = 200


def branch_topic(milk: str) -> str:
    if milk == "0":
        return TOPIC_NO_MILK
    if milk == "4":
        return TOPIC_COCONUT
    return TOPIC_OTHER


def main():
    consumer = KafkaConsumer(
        INPUT_TOPIC,
        bootstrap_servers=BOOTSTRAP_SERVERS,
        auto_offset_reset="earliest",
        enable_auto_commit=True,
        group_id=GROUP_ID,
        key_deserializer=lambda k: k.decode("utf-8") if k else None,
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
    )
    producer = KafkaProducer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        key_serializer=lambda k: k.encode("utf-8"),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )

    counts = {TOPIC_NO_MILK: 0, TOPIC_COCONUT: 0, TOPIC_OTHER: 0, "filtered_out": 0}

    print(f"Stream: {INPUT_TOPIC} → filter >{CALORIE_THRESHOLD} kcal → branch by milk (Ctrl+C to stop)\n")
    try:
        for msg in consumer:
            r = msg.value
            try:
                calories = float(r.get("calories", 0) or 0)
            except ValueError:
                continue

            if calories <= CALORIE_THRESHOLD:
                counts["filtered_out"] += 1
                continue

            dest = branch_topic(str(r.get("milk", "")))
            producer.send(dest, key=msg.key, value=r)
            counts[dest] += 1
            print(
                f"→ {dest:<28} | {r.get('product_name'):<40} "
                f"kcal={calories} milk={r.get('milk')}"
            )
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        producer.flush()
        producer.close()
        consumer.close()
        print("\nSummary:")
        for k, v in counts.items():
            print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
