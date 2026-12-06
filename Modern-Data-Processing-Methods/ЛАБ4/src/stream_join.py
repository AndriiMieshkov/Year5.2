"""
ЛАБ4 — Stream-stream join.
Consumes from 'starbucks-stream-a' and 'starbucks-stream-b'.
Joins records by key within a time window (JOIN_WINDOW_SEC).
Produces joined records to 'starbucks-joined'.

Run data_generator.py first to populate the input topics.
"""
import json
import time
from kafka import KafkaConsumer, KafkaProducer

BOOTSTRAP_SERVERS = "localhost:9092"
TOPIC_A = "starbucks-stream-a"
TOPIC_B = "starbucks-stream-b"
OUTPUT_TOPIC = "starbucks-joined"
GROUP_ID = "lab4-stream-join"
JOIN_WINDOW_SEC = 10.0  # max seconds between matching records


def main():
    from kafka import TopicPartition
    consumer = KafkaConsumer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        enable_auto_commit=False,
        key_deserializer=lambda k: k.decode("utf-8") if k else None,
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        consumer_timeout_ms=10000,
    )
    tp_a = TopicPartition(TOPIC_A, 0)
    tp_b = TopicPartition(TOPIC_B, 0)
    consumer.assign([tp_a, tp_b])
    consumer.seek_to_beginning(tp_a, tp_b)
    producer = KafkaProducer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        key_serializer=lambda k: k.encode("utf-8"),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )

    # buffer[topic][key] = (record, arrived_at)
    buffer = {TOPIC_A: {}, TOPIC_B: {}}
    joined_count = 0

    print(f"Joining '{TOPIC_A}' ⋈ '{TOPIC_B}' by key, window={JOIN_WINDOW_SEC}s (Ctrl+C to stop)...\n")
    try:
        for msg in consumer:
            now = time.time()
            key = msg.key
            topic = msg.topic
            other = TOPIC_B if topic == TOPIC_A else TOPIC_A

            # Evict expired entries from the other buffer
            expired = [k for k, (_, t) in buffer[other].items() if now - t > JOIN_WINDOW_SEC]
            for k in expired:
                del buffer[other][k]

            if key in buffer[other]:
                other_rec, _ = buffer[other].pop(key)
                joined = {
                    "key": key,
                    "stream_a": msg.value if topic == TOPIC_A else other_rec,
                    "stream_b": other_rec if topic == TOPIC_A else msg.value,
                    "joined_at": now,
                }
                producer.send(OUTPUT_TOPIC, key=key, value=joined)
                joined_count += 1
                cal_a = joined["stream_a"].get("calories")
                cal_b = joined["stream_b"].get("calories")
                print(f"[JOIN #{joined_count}] key={key:<15} A.kcal={cal_a}  B.kcal={cal_b}")
            else:
                buffer[topic][key] = (msg.value, now)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        producer.flush()
        producer.close()
        consumer.close()
        print(f"\nTotal joins emitted: {joined_count}")


if __name__ == "__main__":
    main()
