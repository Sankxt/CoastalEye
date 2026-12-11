import os
import sys

# Ensure backend root is on Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from ml.datasets.generate_datasets import generate_all_datasets
from ml.training.train_cyclone import train_cyclone_model
from ml.training.train_flood import train_flood_model
from ml.training.train_wave import train_wave_model

def train_all():
    print("==========================================================")
    print(" CoastalEye AI / ML Training Pipeline Orchestrator")
    print("==========================================================")
    
    # 1. Generate datasets
    print(
        "\n[Step 1/4] Generating synthetic meteorological datasets. "
        "Training metrics are pipeline checks, not real-world validation..."
    )
    datasets_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "datasets"))
    generate_all_datasets(datasets_dir)

    # 2. Train Cyclone Model
    print("\n[Step 2/4] Training Cyclone Intensity & Risk Model...")
    cyclone_csv = os.path.join(datasets_dir, "cyclone_dataset.csv")
    train_cyclone_model(cyclone_csv)

    # 3. Train Flood Model
    print("\n[Step 3/4] Training Coastal Inundation & Flood Model...")
    flood_csv = os.path.join(datasets_dir, "flood_dataset.csv")
    train_flood_model(flood_csv)

    # 4. Train Wave Model
    print("\n[Step 4/4] Training High Wave & Rough Sea Model...")
    wave_csv = os.path.join(datasets_dir, "wave_dataset.csv")
    train_wave_model(wave_csv)

    print("\n==========================================================")
    print(" All ML Models Trained & Exported to ml/models/ Successfully!")
    print("==========================================================")

if __name__ == "__main__":
    train_all()
