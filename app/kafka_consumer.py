from kafka import KafkaConsumer, KafkaProducer
import json, time
import joblib
import numpy as np
import pandas as pd
import os

def run_consumer():
    KAFKA_BROKER = 'kafka:9092'
    consumer = KafkaConsumer(
        'transactions',
        bootstrap_servers=[KAFKA_BROKER],
        value_deserializer=lambda x: json.loads(x.decode('utf-8')),
        auto_offset_reset='earliest'
    )
    producer = KafkaProducer(
        bootstrap_servers=[KAFKA_BROKER],
        value_serializer=lambda x: json.dumps(x).encode('utf-8')
    )


    model_path = os.path.join(os.path.dirname(__file__), 'model', 'model.pkl')
    model = joblib.load(model_path)

    print("model loaded. Waiting for messages...")

    for msg in consumer:
        data = msg.value
        transaction_id = data.get("transaction_id")

        features = pd.DataFrame([data])[
            ["amount", "lat", "lon", "population_city", "merchant_lat", "merchant_lon"]
        ]

        score = float(model.predict_proba(features)[0][1])
        fraud_flag = int(score > 0.5)

        result = {
            "transaction_id": transaction_id,
            "score": score,
            "fraud_flag": fraud_flag,
        }

        producer.send('predictions', value=result)
        print(f"Predicted {transaction_id}: score={score:.3f}, flag={fraud_flag}")

        time.sleep(0.1)

if __name__ == "__main__":
    run_consumer()
