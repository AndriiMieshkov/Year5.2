# ЛАБ4 — Aggregations & Stream Join (Variant 14)

## Prerequisites

1. Kafka running
2. ЛАБ2 producer already run (topic `starbucks` has 1147 records)
3. `python3 -m pip install kafka-python-ng`

## Create topics

```bash
python3 -c "
from kafka.admin import KafkaAdminClient, NewTopic
a = KafkaAdminClient(bootstrap_servers='localhost:9092')
needed = ['starbucks-aggregations','starbucks-stream-a','starbucks-stream-b','starbucks-joined']
existing = a.list_topics()
new = [NewTopic(t,1,1) for t in needed if t not in existing]
if new: a.create_topics(new); print('Created:', [t.name for t in new])
a.close()
"
```

## Demonstration

### Part 1 — Aggregations
```bash
python3 src/stream_aggregations.py
```
Reads from `starbucks`, prints running totals every 200 records, writes to `starbucks-aggregations`.

Expected output:
```
[200 records]  high-cal(>200): 62   |  no-milk cal sum: 1347
[400 records]  high-cal(>200): 131  |  no-milk cal sum: 1552
...
Final: total=1147, high_cal=616, no_milk_calories=11722
```

Read aggregation results:
```bash
python3 -c "
import json
from kafka import KafkaConsumer, TopicPartition
c = KafkaConsumer(bootstrap_servers='localhost:9092',
    value_deserializer=lambda v: json.loads(v.decode()),
    consumer_timeout_ms=2000)
tp = TopicPartition('starbucks-aggregations', 0)
c.assign([tp]); c.seek_to_beginning(tp)
for m in c: print(m.value)
c.close()
"
```

### Part 2 — Data generator + Join (open 2 terminals)

**Terminal 1:**
```bash
python3 src/data_generator.py
```
Generates random records to `starbucks-stream-a` and `starbucks-stream-b`.

**Terminal 2** (start after Terminal 1):
```bash
python3 src/stream_join.py
```
Joins both streams by key within 10 s window → `starbucks-joined`.

Expected output (Terminal 2):
```
JOIN # 1  key=Mocha      A.kcal= 360  B.kcal= 301
JOIN # 2  key=Espresso   A.kcal= 422  B.kcal= 390
...
```

Read join results:
```bash
python3 -c "
import json
from kafka import KafkaConsumer, TopicPartition
c = KafkaConsumer(bootstrap_servers='localhost:9092',
    value_deserializer=lambda v: json.loads(v.decode()),
    consumer_timeout_ms=2000)
tp = TopicPartition('starbucks-joined', 0)
c.assign([tp]); c.seek_to_beginning(tp)
for m in c: print(f'key={m.value[\"key\"]}  A.kcal={m.value[\"stream_a\"][\"calories\"]}  B.kcal={m.value[\"stream_b\"][\"calories\"]}')
c.close()
"
```

## Generate report
```bash
python3 generate_report.py
```
