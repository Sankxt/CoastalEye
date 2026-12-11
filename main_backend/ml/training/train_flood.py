import os
import joblib
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import classification_report, accuracy_score
from ml.datasets.generate_datasets import generate_flood_dataset

FEATURE_NAMES = ["rainfall_24h", "tide_level", "wave_height", "distance_from_coast", "elevation"]
TARGET_NAME = "risk_level"

def train_flood_model(data_path: str = None, save_dir: str = None):
    if save_dir is None:
        save_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "models", "flood"))
    os.makedirs(save_dir, exist_ok=True)

    if data_path:
        if not os.path.exists(data_path):
            raise FileNotFoundError(f"Flood training dataset not found: {data_path}")
        df = pd.read_csv(data_path)
    else:
        print(
            "Generating synthetic flood dataset for training; reported test "
            "metrics are not real-world forecast validation."
        )
        df = generate_flood_dataset(num_samples=3000)

    X = df[FEATURE_NAMES]
    y = df[TARGET_NAME]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", RandomForestClassifier(
            n_estimators=150,
            max_depth=6,
            random_state=42,
            n_jobs=-1
        ))
    ])

    print("Training Coastal Inundation Model (Random Forest)...")
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print(f"Flood Model Test Accuracy: {acc * 100:.2f}%")
    print("\nClassification Report:\n", classification_report(y_test, y_pred))

    model_path = os.path.join(save_dir, "flood_model.joblib")
    joblib.dump(pipeline, model_path)
    print(f"Model saved successfully to -> {model_path}")
    return pipeline, acc

if __name__ == "__main__":
    train_flood_model()
