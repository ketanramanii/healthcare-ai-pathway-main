"""
health_risk_engine/model_loader.py

Loads all ML models for the health risk engine at app startup.
Models are loaded only once and reused for predictions.
"""

import os
import joblib

MODEL_PATHS = {
    'heart': os.path.join(os.path.dirname(__file__), '../models/heart_best_pipeline.joblib'),
    'diabetes': os.path.join(os.path.dirname(__file__), '../models/diabetes.pkl'),
    # Add more models as needed
}

MODELS = {}

def load_models():
    """Load all models into the MODELS dict."""
    for name, path in MODEL_PATHS.items():
        if os.path.exists(path):
            MODELS[name] = joblib.load(path)
        else:
            MODELS[name] = None

# Call at import time
load_models()
