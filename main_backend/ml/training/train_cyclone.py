import os
import joblib
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import classification_report, accuracy_score
from ml.datasets.generate_datasets import generate_cyclone_dataset

FEATURE_NAMES = ["central_pressure", "wind_speed", "pressure_drop_per_hour", "sea_surface_temp", "distance_to_landfall"]
TARGET_NAME = "risk_level"

def train_cyclone_model(data_path: str = None, save_dir: str = None):
    if save_dir is None:
        save_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "models", "cyclone"))
    os.makedirs(save_dir, exist_ok=True)

    if data_path:
        if not os.path.exists(data_path):
            raise FileNotFoundError(f"Cyclone training dataset not found: {data_path}")
        df = pd.read_csv(data_path)
    else:
        print(
            "Generating synthetic cyclone dataset for training; reported test "
            "metrics are not real-world forecast validation."
        )
        df = generate_cyclone_dataset(num_samples=3000)

    X = df[FEATURE_NAMES]
    y = df[TARGET_NAME]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", GradientBoostingClassifier(
            n_estimators=120,
            learning_rate=0.08,
            max_depth=4,
            random_state=42
        ))
    ])

    print("Training Cyclone Intensity & Risk Model (Gradient Boosting)...")
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print(f"Cyclone Model Test Accuracy: {acc * 100:.2f}%")
    print("\nClassification Report:\n", classification_report(y_test, y_pred))

    model_path = os.path.join(save_dir, "cyclone_model.joblib")
    joblib.dump(pipeline, model_path)
    print(f"Model saved successfully to -> {model_path}")
    return pipeline, acc

if __name__ == "__main__":
    train_cyclone_model()
