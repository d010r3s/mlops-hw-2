from kafka import KafkaProducer
import pandas as pd, json, time, os


def run_producer():
    KAFKA_BROKER = 'kafka:9092'

    producer = KafkaProducer(
        bootstrap_servers=[KAFKA_BROKER],
        value_serializer=lambda x: json.dumps(x).encode('utf-8')
    )

    csv_path = os.path.join("input", "test.csv")
    df = pd.read_csv(csv_path)

    for i, row in df.iterrows():
        msg = row.to_dict()

        msg_id = f"{msg.get('transaction_time', 'unknown')}_{msg.get('merch', 'merchant')}_{i}"
        msg["transaction_id"] = msg_id

        producer.send('predictions', value=msg)
        print(f"Sent: {msg_id}")
        time.sleep(0.3)

    print("Finished sending all messages.")


if __name__ == "__main__":
    run_producer()
