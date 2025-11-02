from kafka import KafkaConsumer, errors
import psycopg2
import json
import time
from datetime import datetime


def run_db_writer():
    print("Waiting for PostgreSQL...")

    conn = None
    for i in range(10):
        try:
            conn = psycopg2.connect(
                dbname="fraud_scores",
                user="user",
                password="pass",
                host="postgres"
            )
            print("Connected to PostgreSQL")
            break
        except psycopg2.OperationalError:
            print(f"PostgreSQL not ready yet ({i + 1}/10). Retrying in 5 seconds...")
            time.sleep(5)

    if conn is None:
        raise Exception("Could not connect to PostgreSQL after 10 retries")

    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS scores (
            transaction_id VARCHAR PRIMARY KEY,
            score FLOAT,
            fraud_flag INT,
            created_at TIMESTAMP DEFAULT NOW()
        );
    """)
    conn.commit()

    print("Waiting for Kafka broker...")
    consumer = None
    for i in range(10):
        try:
            consumer = KafkaConsumer(
                'predictions',
                bootstrap_servers=['kafka:9092'],
                value_deserializer=lambda x: json.loads(x.decode('utf-8')),
                auto_offset_reset='earliest',
                enable_auto_commit=True,
                group_id='db-writer-group'
            )
            print("Connected to Kafka broker successfully!")
            break
        except errors.NoBrokersAvailable:
            print(f"Kafka not ready yet ({i + 1}/10). Retrying in 5 seconds...")
            time.sleep(5)

    if consumer is None:
        raise Exception("Could not connect to Kafka broker after 10 retries")

    print("Listening to Kafka topic 'predictions'...")

    for msg in consumer:
        try:
            data = msg.value
            transaction_id = data.get("transaction_id")
            score = float(data.get("prediction", 0))
            fraud_flag = 1 if score > 0.5 else 0

            cur.execute(
                """
                INSERT INTO scores (transaction_id, score, fraud_flag, created_at)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (transaction_id) DO NOTHING;
                """,
                (transaction_id, score, fraud_flag, datetime.utcnow())
            )
            conn.commit()
            print(f"💾 Saved {transaction_id} → DB (score={score:.4f}, flag={fraud_flag})")

        except Exception as e:
            conn.rollback()
            print(f"❌ Error inserting message: {e}")
            print(f"Message content: {msg.value}")


if __name__ == "__main__":
    run_db_writer()
