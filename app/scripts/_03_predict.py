import numpy as np
import pandas as pd
import joblib
import json
from io_schema import WORK_PREP, WORK_PREDS, MODEL_DIR, OUTPUT_DIR
from utils import log
from catboost import Pool

MODEL_PATH = MODEL_DIR / "model.pkl"
try:
    model = joblib.load(MODEL_PATH)
    log(f"Model loaded successfully from {MODEL_PATH}")
except Exception as e:
    model = None
    log(f"Failed to load model from {MODEL_PATH}: {e}")

CAT_FEATURES = [
    "merch", "cat_id", "name_1", "name_2", "gender",
    "street", "one_city", "us_state", "post_code", "jobs"
]


def main():
    log("Step 3/4 — Predict (CatBoost model, batch mode)")

    try:
        df = pd.read_parquet(WORK_PREP)
        log(f"Loaded preprocessed data: {df.shape}")

        if model is None:
            raise RuntimeError("Model not loaded")

        log("Running batch prediction...")
        test_pool = Pool(df, cat_features=CAT_FEATURES)
        preds = model.predict(test_pool)
        log(f"Predictions done. Shape: {preds.shape}")

        np.save(WORK_PREDS, preds)
        log(f"Saved: {WORK_PREDS}")

        try:
            importances = model.get_feature_importance()
            feature_names = getattr(model, "feature_names_", None)
            if feature_names is None:
                feature_names = [f"f{i}" for i in range(len(importances))]

            top_idx = np.argsort(importances)[::-1][:5]
            top_feats = {
                feature_names[i]: float(importances[i]) for i in top_idx
            }

            json_path = OUTPUT_DIR / "feature_importances_top5.json"
            with open(json_path, "w") as f:
                json.dump(top_feats, f, indent=2)
            log(f"Saved: {json_path} ({len(top_feats)} features)")

        except Exception as e:
            log(f"Could not export feature importances: {e}")

    except Exception as e:
        import traceback
        log("Prediction step failed entirely!")
        log(traceback.format_exc())
        preds = np.zeros(1)
        np.save(WORK_PREDS, preds)
        log("Saved dummy predictions due to fatal error")

def make_prediction(data: dict):
    if model is None:
        return {"error": "Model not loaded"}

    df = pd.DataFrame([data])

    feature_names = getattr(model, "feature_names_", None)
    if feature_names:
        for col in feature_names:
            if col not in df.columns:
                df[col] = 0

        df = df.reindex(columns=feature_names)
    else:
        for col in CAT_FEATURES:
            if col not in df.columns:
                df[col] = "unknown"

    if "transaction_time" in df.columns:
        df["transaction_time"] = pd.to_datetime(df["transaction_time"], errors="coerce").astype("int64") // 10**9

    pool = Pool(df, cat_features=CAT_FEATURES)
    pred = model.predict(pool)[0]

    return {"prediction": float(pred)}




if __name__ == "__main__":
    main()
