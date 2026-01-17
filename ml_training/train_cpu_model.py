"""
ML Training Script for CPU Tier Classifier (Feature #1)

This script:
1. Connects to the SQLite database.
2. Loads all CPU data into a pandas DataFrame.
3. Defines features (X) and target (y).
4. Trains a RandomForestClassifier.
5. Saves the trained model to a .joblib file.
"""

import sys
import pandas as pd
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import joblib

# --- 1. Add project root to path ---
# This allows us to import from 'app'
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.database import DATABASE_URL  # Import our DB URL
from app import models, constants

# --- 2. Database Connection URL ---
# SQLAlchemy engine requires a full URL
db_url = DATABASE_URL

print("Starting CPU tier model training...")

try:
    # --- 3. Load Data with Pandas ---
    print(f"Loading data from {db_url}...")
    # Use pandas to read directly from a SQL query
    # This is much easier than using SQLAlchemy sessions for a simple read
    df = pd.read_sql_table(models.CPU.__tablename__, db_url)

    print(f"Loaded {len(df)} CPU records.")

    # --- 4. Define Features (X) and Target (y) ---
    features = [
        "cores",
        "threads",
        "base_clock",
        "boost_clock"
    ]
    # Handle potential None in 'boost_clock' by filling with 'base_clock'
    df['boost_clock'] = df['boost_clock'].fillna(df['base_clock'])
    
    X = df[features]
    y = df["tier"] # The 'tier' string we manually added

    print("Features (X):")
    print(X.head())
    print("\nTarget (y):")
    print(y.head())

    # --- 5. Train the Model ---
    # We don't have enough data for a real train/test split,
    # but we'll do it to show the process.
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    print(f"Training on {len(X_train)} samples, testing on {len(X_test)}...")

    # Initialize the RandomForestClassifier
    # We use class_weight='balanced' as we may have few "Ultra" samples
    model = RandomForestClassifier(
        n_estimators=100, 
        random_state=42, 
        class_weight='balanced'
    )
    
    # Train the model
    model.fit(X_train, y_train)

    # --- 6. Evaluate (for our own info) ---
    y_pred = model.predict(X_test)
    # Map back to enum for display (optional but nice)
    try:
        y_test_names = [constants.PerformanceTier(t).name for t in y_test]
        y_pred_names = [constants.PerformanceTier(p).name for p in y_pred]
        print("\nTest Set Predictions:")
        print(f"Actual: {y_test_names}")
        print(f"Predicted: {y_pred_names}")
        print(f"Test Accuracy: {accuracy_score(y_test, y_pred):.2f}")
    except Exception as e:
        print(f"Could not print detailed eval: {e}")
        # Fallback for simple display if enum fails
        print("\nTest Set Predictions:")
        print(f"Actual: {list(y_test)}")
        print(f"Predicted: {list(y_pred)}")
        print(f"Test Accuracy: {accuracy_score(y_test, y_pred):.2f}")


    # --- 7. Save the Model ---
    # We train on the FULL dataset for the final model
    print("\nTraining on full dataset for final model...")
    final_model = RandomForestClassifier(
        n_estimators=100, 
        random_state=42, 
        class_weight='balanced'
    )
    final_model.fit(X, y) # Train on ALL data

    model_filename = "cpu_tier_predictor.joblib"
    # Save in the root directory where the API can find it
    model_save_path = project_root / model_filename
    
    joblib.dump(final_model, model_save_path)

    print(f"Model trained and saved to {model_save_path}")
    print("Training complete.")

except Exception as e:
    print(f"\nAn error occurred: {e}")
    print("Please ensure your database file 'pc_builder.db' exists and is seeded.")