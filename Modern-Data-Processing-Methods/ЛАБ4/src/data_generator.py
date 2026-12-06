"""
ЛАБ4 — Random streaming data generator.
Generates Starbucks-like beverage records with non-null keys and
produces them to two topics for the join demonstration.
"""
import json
import random
import time
from kafka import KafkaProducer

BOOTSTRAP_SERVERS = "localhost:9092"
TOPIC_A = "starbucks-stream-a"
TOPIC_B = "starbucks-stream-b"
DELAY_SEC = 1.0

PRODUCTS = [
    "Espresso", "Latte", "Cappuccino", "Americano", "Macchiato",
    "Flat White", "Cold Brew", "Frappuccino", "Mocha", "Chai Latte",
]
SIZES = ["short", "tall", "grande", "venti"]
MILK_TYPES = [0, 1, 2, 3, 4, 5]


def random_record(product: str) -> dict:
    calories = random.randint(50, 500)
    return {
        "product_name": product,
        "size": random.choice(SIZES),
        "milk": random.choice(MILK_TYPES),
        "whip": random.randint(0, 1),
        "serv_size_m_l": random.randint(100, 700),
        "calories": calories,
        "total_fat_g": round(random.uniform(0, 25), 1),
        "sugar_g": round(random.uniform(0, 60), 1),
        "caffeine_mg": random.randint(0, 300),
    }


def main():
    producer = KafkaProducer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        key_serializer=lambda k: k.encode("utf-8"),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )

    print(f"Generating records to '{TOPIC_A}' and '{TOPIC_B}' (Ctrl+C to stop)...\n")
    sent = 0
    try:
        while True:
            product = random.choice(PRODUCTS)
            rec_a = random_record(product)
            rec_b = random_record(product)

            producer.send(TOPIC_A, key=product, value=rec_a)
            producer.send(TOPIC_B, key=product, value=rec_b)
            sent += 2
            print(
                f"[{sent}] key={product:<15} "
                f"A: kcal={rec_a['calories']:>4}  "
                f"B: kcal={rec_b['calories']:>4}"
            )
            time.sleep(DELAY_SEC)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        producer.flush()
        producer.close()


if __name__ == "__main__":
    main()
