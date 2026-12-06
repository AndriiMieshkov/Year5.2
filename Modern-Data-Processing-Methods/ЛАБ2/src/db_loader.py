"""
ЛАБ2 — Пункт 1: Завантаження даних до бази даних (SQLite).
Reads starbucks.csv and loads it into a local SQLite database.
"""
import csv
import os
import sqlite3

CSV_PATH = os.path.join(os.path.dirname(__file__), "../task/starbucks.csv")
DB_PATH = os.path.join(os.path.dirname(__file__), "starbucks.db")


def load():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("DROP TABLE IF EXISTS starbucks")
    cursor.execute("""
        CREATE TABLE starbucks (
            product_name    TEXT,
            size            TEXT,
            milk            INTEGER,
            whip            INTEGER,
            serv_size_m_l   REAL,
            calories        REAL,
            total_fat_g     REAL,
            saturated_fat_g REAL,
            trans_fat_g     TEXT,
            cholesterol_mg  REAL,
            sodium_mg       REAL,
            total_carbs_g   REAL,
            fiber_g         TEXT,
            sugar_g         REAL,
            caffeine_mg     REAL
        )
    """)

    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = [tuple(row.values()) for row in reader]

    cursor.executemany("INSERT INTO starbucks VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    conn.commit()

    count = cursor.execute("SELECT COUNT(*) FROM starbucks").fetchone()[0]
    print(f"Loaded {count} rows into '{DB_PATH}' (table: starbucks)")

    sample = cursor.execute(
        "SELECT product_name, size, calories, milk FROM starbucks LIMIT 5"
    ).fetchall()
    print("\nSample rows:")
    print(f"  {'product_name':<42} {'size':<8} {'kcal':<6} milk")
    for r in sample:
        print(f"  {r[0]:<42} {r[1]:<8} {r[2]:<6} {r[3]}")

    conn.close()
    return DB_PATH


if __name__ == "__main__":
    load()
