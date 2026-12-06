"""
ЛАБ4 — Variant 14 stateless/stateful aggregations:
1. Running count of beverages with Calories > 200.
2. Running sum of Calories for beverages with Milk=0 (no milk).
Results are printed to stdout and written to 'starbucks-aggregations' topic.
"""
import json
import time
from kafka import KafkaConsumer, KafkaProducer

BOOTSTRAP_SERVERS = "localhost:9092"
INPUT_TOPIC = "starbucks"
OUTPUT_TOPIC = "starbucks-aggregations"
GROUP_ID = "lab4-aggregations"
REPORT_EVERY = 10  # emit aggregation result every N records processed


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

    high_cal_count = 0
    no_milk_calories = 0.0
    total = 0

    print(f"Aggregating from '{INPUT_TOPIC}' (Ctrl+C to stop)...\n")
    try:
        for msg in consumer:
            r = msg.value
            try:
                calories = float(r.get("calories", 0) or 0)
                milk = str(r.get("milk", "")).strip()
            except (ValueError, TypeError):
                continue

            total += 1
            if calories > 200:
                high_cal_count += 1
            if milk == "0":
                no_milk_calories += calories

            if total % REPORT_EVERY == 0:
                result = {
                    "timestamp": time.time(),
                    "total_processed": total,
                    "high_calorie_count": high_cal_count,
                    "no_milk_total_calories": round(no_milk_calories, 1),
                }
                producer.send(OUTPUT_TOPIC, key="agg", value=result)
                print(
                    f"[{total} records] "
                    f"high-cal (>200): {high_cal_count}  |  "
                    f"no-milk cal sum: {no_milk_calories:.0f}"
                )
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        producer.flush()
        producer.close()
        consumer.close()
        print(f"\nFinal: total={total}, high_cal={high_cal_count}, no_milk_calories={no_milk_calories:.0f}")


if __name__ == "__main__":
    main()
