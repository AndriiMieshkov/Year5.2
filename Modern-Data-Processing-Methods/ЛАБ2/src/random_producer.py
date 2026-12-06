"""
ЛАБ2 — Пункт 3: Власний виробник (Custom Producer).
Generates random Starbucks-themed streaming records and writes them
to the Kafka topic 'starbucks-random'.
"""
import json
import random
import time

from kafka import KafkaProducer

TOPIC = "starbucks-random"
BOOTSTRAP_SERVERS = "localhost:9092"
NUM_RECORDS = 50
DELAY_SEC = 0.1

PRODUCTS = [
    "Espresso", "Latte", "Cappuccino", "Americano", "Macchiato",
    "Flat White", "Cold Brew", "Frappuccino", "Mocha", "Chai Latte",
    "Matcha Latte", "Iced Tea", "Hot Chocolate", "Caramel Macchiato",
]
SIZES = ["short", "tall", "grande", "venti"]
MILK_NAMES = {0: "none", 1: "nonfat", 2: "2%", 3: "soy", 4: "coconut", 5: "whole"}


def random_record(product: str) -> dict:
    milk = random.randint(0, 5)
    calories = random.randint(5, 600)
    return {
        "product_name": product,
        "size": random.choice(SIZES),
        "milk": milk,
        "milk_name": MILK_NAMES[milk],
        "whip": random.randint(0, 1),
        "serv_size_m_l": random.randint(90, 710),
        "calories": calories,
        "total_fat_g": round(random.uniform(0, 30), 1),
        "sugar_g": round(random.uniform(0, 80), 1),
        "caffeine_mg": random.randint(0, 350),
        "source": "random_generator",
    }


def run(n: int = NUM_RECORDS):
    producer = KafkaProducer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        acks=1,
        batch_size=16384,
        linger_ms=10,
        key_serializer=lambda k: k.encode("utf-8"),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )

    print(f"Generating {n} random records → topic '{TOPIC}'")
    print(f"{'#':<4} {'product_name':<22} {'size':<8} {'milk':<8} {'kcal'}")
    print("-" * 60)

    for i in range(1, n + 1):
        product = random.choice(PRODUCTS)
        rec = random_record(product)
        producer.send(TOPIC, key=product, value=rec)
        print(f"{i:<4} {rec['product_name']:<22} {rec['size']:<8} {rec['milk_name']:<8} {rec['calories']}")
        time.sleep(DELAY_SEC)

    producer.flush()
    producer.close()
    print(f"\nDone. Sent {n} records to topic '{TOPIC}'.")


if __name__ == "__main__":
    run()
