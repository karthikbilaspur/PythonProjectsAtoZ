"""
162_kafka_producer_consumer.py
Event streaming with confluent-kafka: producer + consumer group
Run producer: python 162_kafka_producer_consumer.py produce
Run consumer: python 162_kafka_producer_consumer.py consume

Needs Kafka running: docker run -d -p 9092:9092 --name kafka apache/kafka:3.7.0
pip install confluent-kafka
"""
import sys
import json
import time
import signal
from typing import Optional
from confluent_kafka import Producer, Consumer, KafkaError, KafkaException
from confluent_kafka.admin import AdminClient, NewTopic

BOOTSTRAP_SERVERS = "localhost:9092"
TOPIC = "user.events"
GROUP_ID = "analytics-service"

# ==================== SERIALIZATION ====================
def json_serializer(obj: dict) -> bytes:
    return json.dumps(obj).encode("utf-8")

def json_deserializer(data: bytes) -> dict:
    return json.loads(data.decode("utf-8"))

# ==================== ADMIN: CREATE TOPIC ====================
def ensure_topic():
    """Create topic if not exists. Run once."""
    admin = AdminClient({"bootstrap.servers": BOOTSTRAP_SERVERS})
    topics = admin.list_topics(timeout=5).topics
    if TOPIC not in topics:
        print(f"Creating topic {TOPIC}")
        fs = admin.create_topics([NewTopic(TOPIC, num_partitions=3, replication_factor=1)])
        for topic, f in fs.items():
            try:
                f.result() # wait
                print(f"Topic {topic} created")
            except Exception as e:
                print(f"Failed to create topic {topic}: {e}")

# ==================== PRODUCER ====================
class EventProducer:
    def __init__(self):
        self.producer = Producer({
            "bootstrap.servers": BOOTSTRAP_SERVERS,
            "linger.ms": 10, # batch for 10ms to improve throughput
            "acks": "all", # wait for all replicas. Safest.
            "enable.idempotence": True, # no dupes on retry
            "retries": 5,
        })

    def delivery_report(self, err, msg):
        """Called once per message to report success or failure"""
        if err is not None:
            print(f"Delivery failed: {err}")
        else:
            print(f"Delivered to {msg.topic()} [{msg.partition()}] offset {msg.offset()}")

    def produce(self, key: str, value: dict):
        """Produce single event. Non-blocking."""
        self.producer.produce(
            topic=TOPIC,
            key=key.encode("utf-8"),
            value=json_serializer(valueHere’s `162_kafka_producer_consumer.py` - event streaming with `confluent-kafka`. Producer + consumer with avro/json, batching, idempotent producer, manual commits, and graceful shutdown.

### 1. Install + Start Kafka
```bash
pip install confluent-kafka
# Fastest local Kafka:
docker run -d --name kafka -p 9092:9092 -e KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://localhost:9092 \
  -e KAFKA_LISTENERS=PLAINTEXT://0.0.0.0:9092 \
  -e KAFKA_CREATE_TOPICS="events:3:1" \
  confluentinc/cp-kafka:7.6.1