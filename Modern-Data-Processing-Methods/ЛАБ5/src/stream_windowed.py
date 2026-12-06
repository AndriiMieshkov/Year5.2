"""
ЛАБ5 — Windowed stateful aggregations (Variant 14).
Consumes from 'starbucks' topic and applies three window types:

  1. Tumbling window  — 30 s, non-overlapping
  2. Hopping window   — 60 s window, advances every 20 s
  3. Session window   — closes after 15 s of inactivity per key

Aggregation per window: count of records and sum of Calories.
Results are written to 'starbucks-windowed' topic.
"""
import json
import time
from collections import defaultdict
from kafka import KafkaConsumer, KafkaProducer

BOOTSTRAP_SERVERS = "localhost:9092"
INPUT_TOPIC = "starbucks"
OUTPUT_TOPIC = "starbucks-windowed"
GROUP_ID = "lab5-windowed"

TUMBLING_SIZE = 30       # seconds
HOPPING_SIZE = 60        # seconds
HOPPING_ADVANCE = 20     # seconds
SESSION_GAP = 15         # seconds of inactivity to close session


class TumblingWindow:
    def __init__(self, size_sec: float):
        self.size = size_sec
        self.windows: dict[int, dict] = {}  # bucket_id → {count, cal_sum}

    def _bucket(self, ts: float) -> int:
        return int(ts // self.size)

    def add(self, ts: float, calories: float):
        b = self._bucket(ts)
        if b not in self.windows:
            self.windows[b] = {"count": 0, "cal_sum": 0.0}
        self.windows[b]["count"] += 1
        self.windows[b]["cal_sum"] += calories

    def flush_closed(self, now: float) -> list[dict]:
        current = self._bucket(now)
        closed = []
        for b in list(self.windows):
            if b < current:
                w = self.windows.pop(b)
                closed.append({
                    "type": "tumbling",
                    "start": b * self.size,
                    "end": (b + 1) * self.size,
                    **w,
                })
        return closed


class HoppingWindow:
    def __init__(self, size_sec: float, advance_sec: float):
        self.size = size_sec
        self.advance = advance_sec
        # List of (start, end, {count, cal_sum})
        self.windows: list[tuple[float, float, dict]] = []

    def add(self, ts: float, calories: float):
        # Ensure all hops that cover ts exist
        # hop_start = floor(ts/advance)*advance going back size/advance hops
        hops_back = int(self.size / self.advance)
        base = (int(ts // self.advance)) * self.advance
        starts = [base - i * self.advance for i in range(hops_back)]
        starts = [s for s in starts if s + self.size > ts >= s]

        existing = {s: agg for s, _, agg in self.windows}
        for s in starts:
            if s not in existing:
                self.windows.append((s, s + self.size, {"count": 0, "cal_sum": 0.0}))
                existing[s] = self.windows[-1][2]
            existing[s]["count"] += 1
            existing[s]["cal_sum"] += calories

    def flush_closed(self, now: float) -> list[dict]:
        closed = []
        remaining = []
        for s, e, agg in self.windows:
            if e <= now:
                closed.append({"type": "hopping", "start": s, "end": e, **agg})
            else:
                remaining.append((s, e, agg))
        self.windows = remaining
        return closed


class SessionWindow:
    """One session per key; closed when gap > SESSION_GAP seconds."""
    def __init__(self, gap_sec: float):
        self.gap = gap_sec
        # key → {start, last_ts, count, cal_sum}
        self.sessions: dict[str, dict] = {}

    def add(self, key: str, ts: float, calories: float):
        if key not in self.sessions:
            self.sessions[key] = {"start": ts, "last_ts": ts, "count": 0, "cal_sum": 0.0}
        self.sessions[key]["last_ts"] = ts
        self.sessions[key]["count"] += 1
        self.sessions[key]["cal_sum"] += calories

    def flush_closed(self, now: float) -> list[dict]:
        closed = []
        for key in list(self.sessions):
            s = self.sessions[key]
            if now - s["last_ts"] > self.gap:
                closed.append({
                    "type": "session",
                    "key": key,
                    "start": s["start"],
                    "end": s["last_ts"],
                    "count": s["count"],
                    "cal_sum": s["cal_sum"],
                })
                del self.sessions[key]
        return closed


def main():
    consumer = KafkaConsumer(
        INPUT_TOPIC,
        bootstrap_servers=BOOTSTRAP_SERVERS,
        auto_offset_reset="earliest",
        enable_auto_commit=True,
        group_id=GROUP_ID,
        key_deserializer=lambda k: k.decode("utf-8") if k else None,
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        consumer_timeout_ms=5000,
    )
    producer = KafkaProducer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        key_serializer=lambda k: k.encode("utf-8"),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )

    tumbling = TumblingWindow(TUMBLING_SIZE)
    hopping = HoppingWindow(HOPPING_SIZE, HOPPING_ADVANCE)
    session = SessionWindow(SESSION_GAP)

    def emit_results(results: list[dict]):
        for r in results:
            wtype = r["type"]
            producer.send(OUTPUT_TOPIC, key=wtype, value=r)
            print(
                f"[{wtype:<10}] "
                f"start={r['start']:.0f}  end={r['end']:.0f}  "
                f"count={r['count']}  cal_sum={r['cal_sum']:.0f}"
            )

    print(f"Windowed aggregation from '{INPUT_TOPIC}' (Ctrl+C to stop)...\n")
    try:
        while True:
            records_polled = False
            for msg in consumer:
                records_polled = True
                r = msg.value
                try:
                    calories = float(r.get("calories", 0) or 0)
                except ValueError:
                    continue

                now = time.time()
                key = msg.key or "unknown"
                tumbling.add(now, calories)
                hopping.add(now, calories)
                session.add(key, now, calories)

            # Flush closed windows after each poll batch
            now = time.time()
            emit_results(tumbling.flush_closed(now))
            emit_results(hopping.flush_closed(now))
            emit_results(session.flush_closed(now))

            if not records_polled:
                # No new messages; sleep briefly then re-poll
                time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        # Flush all remaining windows
        now = time.time() + 999
        emit_results(tumbling.flush_closed(now))
        emit_results(hopping.flush_closed(now))
        emit_results(session.flush_closed(now))
        producer.flush()
        producer.close()
        consumer.close()


if __name__ == "__main__":
    main()
