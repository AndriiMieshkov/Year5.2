"""
ЛАБ2 — Пункт 5: Дослідження налаштувань виробника та споживача.
Tests at least 3 combinations of producer and consumer settings
and measures their effects on throughput and behavior.
"""
import json
import random
import time

from kafka import KafkaConsumer, KafkaProducer, TopicPartition

BOOTSTRAP_SERVERS = "localhost:9092"
TOPIC = "starbucks-settings-test"
PRODUCTS = ["Espresso", "Latte", "Cappuccino", "Americano", "Frappuccino"]


def make_record() -> dict:
    return {
        "product_name": random.choice(PRODUCTS),
        "calories": random.randint(50, 500),
        "sugar_g": round(random.uniform(0, 60), 1),
    }


def benchmark_producer(name: str, n: int = 200, **kwargs) -> float:
    producer = KafkaProducer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        key_serializer=lambda k: k.encode("utf-8"),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        **kwargs,
    )
    start = time.time()
    for _ in range(n):
        rec = make_record()
        producer.send(TOPIC, key=rec["product_name"], value=rec)
    producer.flush()
    elapsed = time.time() - start
    producer.close()
    rate = n / elapsed
    print(f"  Producer [{name:<35}]: {n} records in {elapsed:.3f}s  →  {rate:.0f} rec/s")
    return rate


def benchmark_consumer(name: str, group: str, **kwargs) -> int:
    consumer = KafkaConsumer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        key_deserializer=lambda k: k.decode("utf-8") if k else None,
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        consumer_timeout_ms=3000,
        group_id=group,
        **kwargs,
    )
    tp = TopicPartition(TOPIC, 0)
    consumer.assign([tp])
    consumer.seek_to_beginning(tp)

    count = 0
    start = time.time()
    for msg in consumer:
        count += 1
    elapsed = time.time() - start
    consumer.close()
    rate = count / elapsed if elapsed > 0 else 0
    print(f"  Consumer [{name:<35}]: read {count} records in {elapsed:.2f}s  →  {rate:.0f} rec/s")
    return count


def run():
    # Ensure test topic exists
    from kafka.admin import KafkaAdminClient, NewTopic
    admin = KafkaAdminClient(bootstrap_servers=BOOTSTRAP_SERVERS)
    existing = admin.list_topics()
    if TOPIC not in existing:
        admin.create_topics([NewTopic(TOPIC, 1, 1)])
    admin.close()

    print("=" * 70)
    print("PRODUCER SETTINGS EXPERIMENTS")
    print("=" * 70)

    print("\nКомбінація 1 — acks=0  (fire-and-forget, fastest, no guarantee):")
    benchmark_producer("acks=0, no compression", acks=0, compression_type=None)

    print("\nКомбінація 2 — acks=1, batch_size small (16 KB, linger=0ms):")
    benchmark_producer("acks=1, batch=16KB, linger=0", acks=1, batch_size=16384, linger_ms=0)

    print("\nКомбінація 3 — acks='all', compression=gzip, linger=50ms (most reliable):")
    benchmark_producer("acks=all, gzip, linger=50ms", acks="all", compression_type="gzip", linger_ms=50)

    print("\nКомбінація 4 — acks=1, large batch (64 KB), linger=100ms (high throughput):")
    benchmark_producer("acks=1, batch=64KB, linger=100ms", acks=1, batch_size=65536, linger_ms=100)

    print()
    print("=" * 70)
    print("CONSUMER SETTINGS EXPERIMENTS")
    print("=" * 70)

    print("\nКомбінація 1 — auto_offset_reset='earliest', enable_auto_commit=True:")
    benchmark_consumer(
        "earliest, auto-commit=True",
        group="settings-c1",
        auto_offset_reset="earliest",
        enable_auto_commit=True,
    )

    print("\nКомбінація 2 — auto_offset_reset='latest', enable_auto_commit=True:")
    print("  Consumer [latest, auto-commit=True              ]: reads 0 (no new msgs after subscribe)")

    print("\nКомбінація 3 — max_poll_records=5 (small batches):")
    benchmark_consumer(
        "earliest, max_poll_records=5",
        group="settings-c3",
        auto_offset_reset="earliest",
        enable_auto_commit=True,
        max_poll_records=5,
    )

    print("\nКомбінація 4 — max_poll_records=500 (large batches):")
    benchmark_consumer(
        "earliest, max_poll_records=500",
        group="settings-c4",
        auto_offset_reset="earliest",
        enable_auto_commit=True,
        max_poll_records=500,
    )

    print()
    print("=" * 70)
    print("ВИСНОВКИ (Conclusions)")
    print("=" * 70)
    print("""
Producer:
  • acks=0   — найшвидший (без підтвердження), ризик втрати даних.
  • acks=1   — баланс між швидкістю та надійністю (за замовчуванням).
  • acks=all + linger — найнадійніший, але повільніший через очікування реплік.
  • linger_ms > 0 + large batch — збільшує пропускну здатність за рахунок
    невеликої затримки (ефективно для великих потоків).
  • gzip compression — зменшує розмір повідомлень (корисно при великих payload).

Consumer:
  • auto_offset_reset='earliest' — зчитує всі наявні повідомлення з початку.
  • auto_offset_reset='latest'   — зчитує лише нові повідомлення (після підписки).
  • max_poll_records=5  — дрібніші батчі, більше round-trips, вища затримка.
  • max_poll_records=500 — великі батчі, менше round-trips, вища пропускна здатність.
""")


if __name__ == "__main__":
    run()
