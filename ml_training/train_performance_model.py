"""
ML Training Script for Build Performance Predictor (Feature #2)

REBUILT to use scikit-learn's RandomForestRegressor.
This avoids all TensorFlow/Keras/CUDA/tf-keras dependency bugs.

This script:
1. Connects to the SQLite database.
2. Loads all benchmark data into a pandas DataFrame.
3. Defines features (X) and target (y).
4. Trains a RandomForestRegressor.
5. Saves the trained model to 'performance_predictor.joblib'.
"""

import sys
import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
import joblib
import numpy as np

# --- 1. Add project root to path ---
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.database import DATABASE_URL
from app import models

# --- 2. Database Connection URL ---
db_url = DATABASE_URL

print("Starting performance predictor model training (using scikit-learn)...")

try:
    # --- 3. Load Data with Pandas ---
    print(f"Loading data from {db_url}...")
    df = pd.read_sql_table(models.PerformanceBenchmark.__tablename__, db_url)
    df = df.dropna()
    print(f"Loaded {len(df)} benchmark records.")

    # --- 4. Define Features (X) and Target (y) ---
    features = [
        "cpu_cores", "cpu_threads", "cpu_boost_clock",
        "gpu_vram", "gpu_boost_clock", "ram_capacity", "ram_speed"
    ]
    target = "timespy_score"
    X = df[features]
    y = df[target]
    print("Features (X):")
    print(X.head())
    print("\nTarget (y):")
    print(y.head())

    # --- 5. Split Data ---
    # Tree models do not require feature scaling
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    print(f"\nTraining on {len(X_train)} samples, testing on {len(X_test)}...")

    # --- 6. Build and Train the Model ---
    model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
    
    print("Training the RandomForestRegressor...")
    model.fit(X_train, y_train)
    print("Training complete.")

    # --- 7. Evaluate (for our own info) ---
    y_pred = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    print(f"\nTest Set Mean Absolute Error: {mae:.2f} points")
    
    print("\nSample Test Predictions:")
    for i in range(min(5, len(y_pred))):
        print(f"Actual: {y_test.iloc[i]} \t Predicted: {y_pred[i]:.0f}")

    # --- 8. Save the Final Model ---
    print("\nTraining on full dataset for final model...")
    final_model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
    final_model.fit(X, y) # Train on ALL data

    # --- THIS IS THE FIX ---
    model_filename = "performance_predictor.joblib"
    model_save_path = project_root / model_filename
    joblib.dump(final_model, model_save_path)
    
    print(f"Model trained and saved to {model_save_path}")

    # --- 9. Clean up old files ---
    old_keras_model = project_root / "performance_predictor.keras"
    old_scaler = project_root / "performance_scaler.joblib"
    if old_keras_model.exists():
        old_keras_model.unlink()
        print(f"Cleaned up old file: {old_keras_model.name}")
    if old_scaler.exists():
        old_scaler.unlink()
        print(f"Cleaned up old file: {old_scaler.name}")

except Exception as e:
    print(f"\nAn error occurred: {e}")
    print("Please ensure your database file 'pc_builder.db' exists.")