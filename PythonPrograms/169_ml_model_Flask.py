"""
169_ml_model_flask.py
Train scikit-learn model + serve via Flask API
Run train: python 169_ml_model_flask.py train
Run serve: python 169_ml_model_flask.py serve
Test: curl -X POST localhost:5000/predict -H "Content-Type: application/json" \
      -d '{"features": [5.1, 3.5, 1.4, 0.2]}'

pip install scikit-learn flask pandas joblib numpy
"""
import sys
import json
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, classification_report
from flask import Flask, request, jsonify

MODEL_PATH = Path("iris_model.joblib")
METRICS_PATH = Path("iris_metrics.json")

# ==================== TRAIN ====================
def train_and_save():
    """Train Iris classifier + save pipeline to disk"""
    print("Loading data...")
    iris = load_iris()
    X, y = iris.data, iris.target
    feature_names = iris.feature_names
    target_names = iris.target_names.tolist()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # Pipeline: scaler + model. Ensures same preprocessing at train and serve time
    pipe = Pipeline([
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(max_iter=200, random_state=42))
    ])

    print("Training...")
    pipe.fit(X_train, y_train)

    # Eval
    preds = pipe.predict(X_test)
    acc = accuracy_score(y_test, preds)
    report = classification_report(y_test, preds, target_names=target_names, output_dict=True)

    metrics = {
        "accuracy": round(acc, 4),
        "n_train": len(X_train),
        "n_test": len(X_test),
        "feature_names": feature_names,
        "target_names": target_names,
        "classes": target_names,
    }

    print(f"Accuracy: {acc:.4f}")
    print(classification_report(y_test, preds, target_names=target_names))

    # Save model + metadata
    joblib.dump({"pipeline": pipe, "meta": metrics}, MODEL_PATH)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2))
    print(f"Saved model to {MODEL_PATH}")
    print(f"Saved metrics to {METRICS_PATH}")

# ==================== FLASK APP ====================
app = Flask(__name__)

# Load model once at startup, not per request
MODEL = None
META = None

def load_model():
    global MODEL, META
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"{MODEL_PATH} not found. Run: python 169_ml_model_flask.py train")
    bundle = joblib.load(MODEL_PATH)
    MODEL = bundle["pipeline"]
    META = bundle["meta"]
    print(f"Loaded model. Features: {META['feature_names']}")
    return MODEL, META

@app.before_first_request
def _startup():
    load_model()

@app.route("/health", methods=["GET"])
def health():
    """Liveness + readiness check"""
    if MODEL is None:
        return jsonify({"status": "error", "msg": "model not loaded"}), 503
    return jsonify({"status": "ok", "model": "iris_lr", "version": "1.0.0"})

@app.route("/metadata", methods=["GET"])
def metadata():
    """Return model info for clients"""
    if META is None:
        return jsonify({"error": "model not loaded"}), 503
    return jsonify(META)

@app.route("/predict", methods=["POST"])
def predict():
    """
    Single prediction
    Body: {"features": [5.1, 3.5, 1.4, 0.2]}
    """
    if MODEL is None:
        return jsonify({"error": "model not loaded"}), 503

    try:
        data = request.get_json(force=True)
        feats = data.get("features")
        if feats is None:
            return jsonify({"error": "missing 'features' key"}), 400

        X = np.array(feats, dtype=float).reshape(1, -1) # 1 row, n features
        if X.shape[1]!= len(META["feature_names"]):
            return jsonify({
                "error": f"expected {len(META['feature_names'])} features, got {X.shape[1]}",
                "feature_names": META["feature_names"]
            }), 400

        # Predict
        proba = MODEL.predict_proba(X)[0].tolist()
        pred_idx = int(np.argmax(proba))
        pred_label = META["target_names"][pred_idx]

        return jsonify({
            "prediction": pred_label,
            "prediction_idx": pred_idx,
            "probabilities": dict(zip(META["target_names"], [round(p, 4) for p in proba]))
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/predict_batch", methods=["POST"])
def predict_batch():
    """
    Batch prediction
    Body: {"instances": [[5.1,3.5,1.4,0.2], [6.2,3.4,5.4,2.3]]}
    """
    if MODEL is None:
        return jsonify({"error": "model not loaded"}), 503

    try:
        data = request.get_json(force=True)
        instances = data.get("instances")
        if not isinstance(instances, list):
            return jsonify({"error": "'instances' must be list of lists"}), 400

        X = np.array(instances, dtype=float)
        if X.shape[1]!= len(META["feature_names"]):
            return jsonify({"error": f"expected {len(META['feature_names'])} features per row"}), 400

        proba = MODEL.predict_proba(X)
        pred_idx = np.argmax(proba, axis=1)
        pred_labels = [META["target_names"][i] for i in pred_idx]

        results = []
        for i in range(len(instances)):
            results.append({
                "prediction": pred_labels[i],
                "prediction_idx": int(pred_idx[i]),
                "probabilities": dict(zip(META["target_names"], [round(p, 4) for p in proba[i]]))
            })
        return jsonify({"predictions": results})

    except Exception as e:
        return jsonify({"error": str(e)}), 400

# ==================== CLI ====================
def serve():
    app.run(host="0.0.0.0", port=5000, debug=False)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python 169_ml_model_flask.py [train|serve]")
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd == "train":
        train_and_save()
    elif cmd == "serve":
        serve()
    else:
        print("Unknown command")