import pickle
import numpy as np
import pandas as pd

base = r'C:\Users\ketan\Downloads\healthcare-ai-pathway-main\backend'
features = ["Glucose", "BMI", "Age", "Pregnancies"]

# Load model and scaler
with open(f'{base}/diabetes_model.pkl', 'rb') as f:
    model = pickle.load(f)
with open(f'{base}/diabetes_scaler.pkl', 'rb') as f:
    scaler = pickle.load(f)

print("Model type:", type(model).__name__)
print("Scaler n_features:", scaler.n_features_in_)
print("Scaler feature means:", scaler.mean_)
print("Scaler feature stds:", scaler.scale_)
print()

# Load dataset and compute metrics
df = pd.read_csv(f'{base}/data/diabetes.csv')
X = df[features]
y = df['Outcome']

from sklearn.model_selection import train_test_split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
X_test_scaled = scaler.transform(X_test)
X_test_df = pd.DataFrame(X_test_scaled, columns=features)
print("Test Accuracy:", model.score(X_test_df, y_test))

# Test with high-risk values
high_risk = pd.DataFrame([[189, 37.3, 52, 7]], columns=features)
scaled = scaler.transform(high_risk)
print("\nHigh-risk input (raw):", high_risk.values)
print("High-risk input (scaled):", scaled)
pred = model.predict(pd.DataFrame(scaled, columns=features))
proba = model.predict_proba(pd.DataFrame(scaled, columns=features))
print("Prediction:", pred)
print("Probabilities:", proba)
print("Risk probability (positive class):", proba[0][1])

# distribution of positive class in training
print("\nOutcome distribution in dataset:", dict(y.value_counts()))
print("% diabetic:", y.mean())
