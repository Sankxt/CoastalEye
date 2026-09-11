import os
import sys
import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

def evaluate_all():
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    models_dir = os.path.join(base_dir, "models")
    datasets_dir = os.path.join(base_dir, "datasets")

    model_configs = [
        {
            "name": "Cyclone Intensity Predictor",
            "model_path": os.path.join(models_dir, "cyclone", "cyclone_model.joblib"),
            "data_path": os.path.join(datasets_dir, "cyclone_dataset.csv"),
            "features": ["central_pressure", "wind_speed", "pressure_drop_per_hour", "sea_surface_temp", "distance_to_landfall"],
            "target": "risk_level"
        },
        {
            "name": "Coastal Inundation Predictor",
            "model_path": os.path.join(models_dir, "flood", "flood_model.joblib"),
            "data_path": os.path.join(datasets_dir, "flood_dataset.csv"),
            "features": ["rainfall_24h", "tide_level", "wave_height", "distance_from_coast", "elevation"],
            "target": "risk_level"
        },
        {
            "name": "Marine Rough Sea Predictor",
            "model_path": os.path.join(models_dir, "high_waves", "wave_model.joblib"),
            "data_path": os.path.join(datasets_dir, "wave_dataset.csv"),
            "features": ["wave_height", "wave_period", "wind_speed", "swell_height"],
            "target": "risk_level"
        }
    ]

    print("==========================================================")
    print(" CoastalEye Model Evaluation & Benchmark Summary")
    print("==========================================================")

    for cfg in model_configs:
        print(f"\nEvaluating: {cfg['name']}")
        if not os.path.exists(cfg["model_path"]):
            print(f"  [!] Model file not found at {cfg['model_path']}. Please run train_all.py first.")
            continue
        if not os.path.exists(cfg["data_path"]):
            print(f"  [!] Dataset file not found at {cfg['data_path']}. Please run train_all.py first.")
            continue

        model = joblib.load(cfg["model_path"])
        df = pd.read_csv(cfg["data_path"])
        X = df[cfg["features"]]
        y = df[cfg["target"]]

        y_pred = model.predict(X)
        acc = accuracy_score(y, y_pred)
        precision, recall, f1, _ = precision_recall_fscore_support(y, y_pred, average="weighted")

        print(f"  Accuracy:  {acc * 100:.2f}%")
        print(f"  Precision: {precision * 100:.2f}%")
        print(f"  Recall:    {recall * 100:.2f}%")
        print(f"  F1 Score:  {f1 * 100:.2f}%")
        print(f"  Confusion Matrix:\n{confusion_matrix(y, y_pred)}")

if __name__ == "__main__":
    evaluate_all()
