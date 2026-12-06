# ЛАБ3 — Filter & Branch Stream (Variant 14)

## Prerequisites

1. Kafka running (`bash /tmp/kafka/bin/kafka-server-start.sh /tmp/kafka/config/server.properties &`)
2. Topic `starbucks` already populated — run ЛАБ2 producer first:
   ```bash
   python3 ../ЛАБ2/src/producer.py
   ```
3. Install dependency: `python3 -m pip install kafka-python-ng`

## Create output topics

```bash
for T in starbucks-no-milk starbucks-coconut-milk starbucks-other-milk; do
  python3 -c "
from kafka.admin import KafkaAdminClient, NewTopic
a = KafkaAdminClient(bootstrap_servers='localhost:9092')
if '$T' not in a.list_topics(): a.create_topics([NewTopic('$T',1,1)])
a.close(); print('OK: $T')
"
done
```

## Demonstration (run in order)

### Step 1 — Start the stream processor
```bash
python3 src/stream_filter_branch.py
```
Expected: messages routed to 3 topics. Let it run until all 1147 messages are processed, then Ctrl+C.

```
→ starbucks-coconut-milk  | Iced Coffee with milk  kcal=210.0 milk=4
→ starbucks-no-milk       | Vanilla Sweet Cream Cold Brew  kcal=210.0 milk=0
→ starbucks-other-milk    | Caffè Latte  kcal=230.0 milk=5
...
Branch Summary: no-milk=15, coconut=110, other=491, filtered_out=531
```

### Step 2 — Read results from each output topic
```bash
python3 -c "
import json
from kafka import KafkaConsumer, TopicPartition
for topic in ['starbucks-no-milk','starbucks-coconut-milk','starbucks-other-milk']:
    c = KafkaConsumer(bootstrap_servers='localhost:9092',
        value_deserializer=lambda v: json.loads(v.decode()),
        consumer_timeout_ms=2000)
    tp = TopicPartition(topic, 0)
    c.assign([tp]); c.seek_to_beginning(tp)
    msgs = [m.value for m in c]
    c.close()
    print(f'{topic}: {len(msgs)} records')
    for m in msgs[:3]:
        print(f'  {m[\"product_name\"]} | kcal={m[\"calories\"]} | milk={m[\"milk\"]}')
"
```

## Generate report
```bash
python3 -m pip install python-docx   # once
python3 generate_report.py
```
