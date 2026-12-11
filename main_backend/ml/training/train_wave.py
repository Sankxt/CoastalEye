import os
import joblib
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import classification_report, accuracy_score
from ml.datasets.generate_datasets import generate_wave_dataset

FEATURE_NAMES = ["wave_height", "wave_period", "wind_speed", "swell_height"]
TARGET_NAME = "risk_level"

def train_wave_model(data_path: str = None, save_dir: str = None):
    if save_dir is None:
        save_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "models", "high_waves"))
    os.makedirs(save_dir, exist_ok=True)

    if data_path:
        if not os.path.exists(data_path):
            raise FileNotFoundError(f"Wave training dataset not found: {data_path}")
        df = pd.read_csv(data_path)
    else:
        print(
            "Generating synthetic wave dataset for training; reported test "
            "metrics are not real-world forecast validation."
        )
        df = generate_wave_dataset(num_samples=3000)

    X = df[FEATURE_NAMES]
    y = df[TARGET_NAME]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", ExtraTreesClassifier(
            n_estimators=150,
            max_depth=6,
            random_state=42,
            n_jobs=-1
        ))
    ])

    print("Training Marine High Wave & Rough Sea Model (Extra Trees)...")
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print(f"Wave Model Test Accuracy: {acc * 100:.2f}%")
    print("\nClassification Report:\n", classification_report(y_test, y_pred))

    model_path = os.path.join(save_dir, "wave_model.joblib")
    joblib.dump(pipeline, model_path)
    print(f"Model saved successfully to -> {model_path}")
    return pipeline, acc

if __name__ == "__main__":
    train_wave_model()
