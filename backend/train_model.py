import os
import sys
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
import pickle
import json
from xgboost import XGBClassifier

base_dir = os.path.dirname(os.path.abspath(__file__))

# ===== TRAIN DIABETES MODEL =====
print("\n📊 Training Diabetes Model...")
diabetes_data_path = os.path.join(base_dir, 'data', 'diabetes.csv')
diabetes_model_path = os.path.join(base_dir, 'diabetes_model.pkl')
diabetes_scaler_path = os.path.join(base_dir, 'diabetes_scaler.pkl')

try:
    df_diabetes = pd.read_csv(diabetes_data_path)
    
    # Handle both 'Outcome' and 'target' columns
    if 'Outcome' in df_diabetes.columns:
        y_diabetes = df_diabetes['Outcome']
    elif 'target' in df_diabetes.columns:
        y_diabetes = df_diabetes['target']
    else:
        y_diabetes = df_diabetes.iloc[:, -1]

    # Filter to 4 key features (matching backend config)
    features = ["Glucose", "BMI", "Age", "Pregnancies"]
    X_diabetes = df_diabetes[features]
    
    # Train/test split
    X_train, X_test, y_train, y_test = train_test_split(X_diabetes, y_diabetes, test_size=0.2, random_state=42)
    
    # NOTE: XGBoost is a tree-based model - StandardScaler is NOT required.
    # Training directly on DataFrame embeds feature names into the model,
    # which ensures accurate predictions when a DataFrame is passed later.
    model_diabetes = XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        scale_pos_weight=y_train.value_counts()[0] / y_train.value_counts()[1],  # handle class imbalance
        random_state=42,
        eval_metric='logloss'
    )
    model_diabetes.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False
    )
    
    import joblib

    # Save model using joblib (as requested, and named diabetes_xgb.pkl)
    diabetes_model_path = diabetes_model_path.replace('diabetes_model.pkl', 'diabetes_xgb.pkl')
    joblib.dump(model_diabetes, diabetes_model_path)
    
    # Save a dummy identity scaler so the API code doesn't break
    # (we'll handle this in app.py to skip scaling for diabetes)
    # Actually save None marker file
    import json as _json
    with open(diabetes_scaler_path.replace('.pkl', '_skip.txt'), 'w') as f:
        f.write('no_scaler')
    
    # Also remove old scaler if present so app.py knows not to scale
    if os.path.exists(diabetes_scaler_path):
        os.remove(diabetes_scaler_path)
    
    accuracy = model_diabetes.score(X_test, y_test)
    train_accuracy = model_diabetes.score(X_train, y_train)
    print(f"✅ Diabetes XGBoost Model trained (no scaling)")
    print(f"   Train Accuracy: {train_accuracy:.3f}")
    print(f"   Test Accuracy: {accuracy:.3f}")
    print(f"   Model saved to {diabetes_model_path}")
    
    # Quick sanity check
    high_risk_test = pd.DataFrame([[189, 37.3, 52, 7]], columns=features)
    prob = model_diabetes.predict_proba(high_risk_test)[0][1]
    print(f"   Sanity check (Glucose=189, BMI=37.3, Age=52, Preg=7): {prob*100:.1f}% diabetic risk")

except Exception as e:
    print(f"❌ Diabetes model training failed: {e}")
    import traceback
    traceback.print_exc()



# ===== TRAIN HEART MODEL =====
print("\n📊 Training Heart Model...")
heart_data_path = os.path.join(base_dir, 'data', 'heart.csv')
heart_model_path = os.path.join(base_dir, 'heart_model.pkl')
heart_scaler_path = os.path.join(base_dir, 'heart_scaler.pkl')

try:
    df_heart = pd.read_csv(heart_data_path)
    
    # Handle 'target' column
    if 'target' in df_heart.columns:
        X_heart = df_heart.drop('target', axis=1)
        y_heart = df_heart['target']
    else:
        X_heart = df_heart.iloc[:, :-1]
        y_heart = df_heart.iloc[:, -1]
    
    # Train model with scaling
    X_train, X_test, y_train, y_test = train_test_split(X_heart, y_heart, test_size=0.2, random_state=42)
    
    # Scale features
    scaler_heart = StandardScaler()
    X_train_scaled = scaler_heart.fit_transform(X_train)
    X_test_scaled = scaler_heart.transform(X_test)
    
    # Train model
    model_heart = LogisticRegression(max_iter=1000, random_state=42)
    model_heart.fit(X_train_scaled, y_train)
    
    # Save model and scaler
    with open(heart_model_path, 'wb') as f:
        pickle.dump(model_heart, f)
    
    with open(heart_scaler_path, 'wb') as f:
        pickle.dump(scaler_heart, f)
    
    accuracy = model_heart.score(X_test_scaled, y_test)
    train_accuracy = model_heart.score(X_train_scaled, y_train)
    print(f"✅ Heart Model trained")
    print(f"   Train Accuracy: {train_accuracy:.3f}")
    print(f"   Test Accuracy: {accuracy:.3f}")
    print(f"   Model saved to {heart_model_path}")
    print(f"   Scaler saved to {heart_scaler_path}")
except Exception as e:
    print(f"❌ Heart model training failed: {e}")
    import traceback
    traceback.print_exc()

print("\n✅ Training complete!")
