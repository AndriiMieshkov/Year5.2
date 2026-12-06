# ЛАБ5 — Windowed Aggregations & Producer Monitoring (Variant 14)

## Prerequisites

1. Kafka running
2. ЛАБ2 producer already run (topic `starbucks` populated)
3. `python3 -m pip install kafka-python-ng`

## Create topics

```bash
python3 -c "
from kafka.admin import KafkaAdminClient, NewTopic
a = KafkaAdminClient(bootstrap_servers='localhost:9092')
needed = ['starbucks-windowed', 'kafka-monitoring']
existing = a.list_topics()
new = [NewTopic(t,1,1) for t in needed if t not in existing]
if new: a.create_topics(new); print('Created:', [t.name for t in new])
a.close()
"
```

## Demonstration

### Step 1 — Windowed aggregations
```bash
python3 src/stream_windowed.py
```
Reads `starbucks`, computes tumbling (30 s), hopping (60 s/20 s), session (15 s gap) windows.
Results written to `starbucks-windowed`.

Expected output:
```
=== Tumbling Windows ===
  Window 0: [0s-30s]   records=287  cal_sum=49522
  Window 1: [30s-60s]  records=287  cal_sum=56125
  ...
=== Session Windows (top 5) ===
  key=Iced Caffè Mocha  count=60  cal_sum=18740  duration=72.1s
  ...
```

Read windowed results:
```bash
python3 -c "
import json
from kafka import KafkaConsumer, TopicPartition
c = KafkaConsumer(bootstrap_servers='localhost:9092',
    value_deserializer=lambda v: json.loads(v.decode()),
    consumer_timeout_ms=2000)
tp = TopicPartition('starbucks-windowed', 0)
c.assign([tp]); c.seek_to_beginning(tp)
for m in c: print(m.value)
c.close()
"
```

### Step 2 — Producer monitoring (Variant 14 mod 3 = 2 → producer metrics)
```bash
python3 src/producer_monitor.py
```
Sends 1147 records and every 5 records emits producer metrics to `kafka-monitoring`.

Expected output:
```
[300 sent] metrics: {'record-send-rate': 9.49, 'request-rate': 0.20,
  'outgoing-byte-rate': 2708.41, 'record-error-rate': 0.0,
  'request-latency-avg': 7.84, ...}
```

Read monitoring data:
```bash
python3 -c "
import json
from kafka import KafkaConsumer, TopicPartition
c = KafkaConsumer(bootstrap_servers='localhost:9092',
    value_deserializer=lambda v: json.loads(v.decode()),
    consumer_timeout_ms=2000)
tp = TopicPartition('kafka-monitoring', 0)
c.assign([tp]); c.seek_to_beginning(tp)
for m in c: print(json.dumps(m.value, indent=2))
c.close()
"
```

## Generate report
```bash
python3 generate_report.py
```
