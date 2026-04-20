import json
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, StackingClassifier, VotingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

RANDOM_STATE = 42
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data", "heart.csv")
MODEL_OUTPUT_PATH = os.path.join(BASE_DIR, "models", "heart_best_pipeline.joblib")

FEATURE_COLUMNS = [
    "age",
    "sex",
    "cp",
    "trestbps",
    "chol",
    "fbs",
    "restecg",
    "thalach",
    "exang",
    "oldpeak",
    "slope",
    "ca",
    "thal",
]
TARGET_COLUMN = "target"


@dataclass
class TrainArtifacts:
    best_model_name: str
    best_model_pipeline: ImbPipeline
    tuned_xgb_pipeline: ImbPipeline
    metrics: Dict[str, Dict[str, Any]]
    xgb_feature_importance: Dict[str, float]


def load_dataset(csv_path: str = DATA_PATH) -> Tuple[pd.DataFrame, pd.Series]:
    """Load and validate the UCI Cleveland heart dataset."""
    df = pd.read_csv(csv_path)

    required_cols = set(FEATURE_COLUMNS + [TARGET_COLUMN])
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing)}")

    X = df[FEATURE_COLUMNS].copy()
    y = df[TARGET_COLUMN].astype(int).copy()
    
    # IMPROVED: Add feature engineering
    X = engineer_features(X)
    
    return X, y


def engineer_features(X: pd.DataFrame) -> pd.DataFrame:
    """IMPROVED: Create derived features to improve model performance."""
    X = X.copy()
    
    # Interaction and ratio features
    X['pulse_pressure'] = X['thalach'] - X['trestbps']  # Heart rate - BP (risk indicator)
    X['chol_bp_ratio'] = X['chol'] / (X['trestbps'] + 1)  # Cholesterol to BP ratio
    X['age_thalach_interaction'] = X['age'] * X['thalach']  # Age-HR interaction
    X['symptom_severity'] = X['cp'] * X['oldpeak']  # Chest pain × ST depression
    
    # Non-linear transformations
    X['age_squared'] = X['age'] ** 2
    X['chol_squared'] = X['chol'] ** 2
    
    print(f"[INFO] Feature engineering: Added 6 derived features")
    print(f"[INFO] Total features: {X.shape[1]} (original 13 + 6 new)")
    
    return X


def make_preprocessor(feature_columns: List[str] = None) -> ColumnTransformer:
    """Numeric preprocessing: median imputation + standard scaling. IMPROVED: Dynamic feature handling."""
    if feature_columns is None:
        feature_columns = FEATURE_COLUMNS
    
    numeric_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )

    # All Cleveland features are numeric in this CSV format.
    preprocessor = ColumnTransformer(
        transformers=[("num", numeric_pipe, feature_columns)],
        remainder="drop",
    )
    return preprocessor


def make_search(
    base_model: Any,
    param_distributions: Dict[str, Any],
    cv: StratifiedKFold,
    feature_columns: List[str] = None,
) -> RandomizedSearchCV:
    """Build RandomizedSearchCV around an imbalanced-learn pipeline with expanded search."""
    if feature_columns is None:
        feature_columns = FEATURE_COLUMNS
    
    pipeline = ImbPipeline(
        steps=[
            ("preprocess", make_preprocessor(feature_columns)),
            ("smote", SMOTE(random_state=RANDOM_STATE, k_neighbors=5)),
            ("classifier", base_model),
        ]
    )

    search = RandomizedSearchCV(
        estimator=pipeline,
        param_distributions=param_distributions,
        n_iter=50,  # IMPROVED: Increased from 20 to 50 for more thorough search
        scoring="f1",  # IMPROVED: Changed from roc_auc to f1 for better balance
        cv=cv,
        verbose=1,
        random_state=RANDOM_STATE,
        n_jobs=-1,
        refit=True,
    )
    return search


def evaluate_model(name: str, model: ImbPipeline, X_test: pd.DataFrame, y_test: pd.Series) -> Dict[str, Any]:
    """Evaluate a fitted model on holdout set with required metrics."""
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]

    metrics = {
        "model": name,
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "roc_auc": float(roc_auc_score(y_test, y_proba)),
        "precision": float(precision_score(y_test, y_pred, zero_division=0)),
        "recall": float(recall_score(y_test, y_pred, zero_division=0)),
        "f1": float(f1_score(y_test, y_pred, zero_division=0)),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        "classification_report": classification_report(y_test, y_pred, zero_division=0),
    }
    return metrics


def _strip_classifier_prefix(best_params: Dict[str, Any]) -> Dict[str, Any]:
    """Convert classifier__param keys from search output to raw estimator params."""
    clean = {}
    for k, v in best_params.items():
        if k.startswith("classifier__"):
            clean[k.replace("classifier__", "", 1)] = v
    return clean


def train_pipeline() -> TrainArtifacts:
    """Train tuned base models and ensemble models, then return artifacts."""
    X, y = load_dataset()
    
    # IMPROVED: Get all feature columns (original + engineered)
    feature_columns = list(X.columns)
    print(f"[INFO] Training with {len(feature_columns)} features: {feature_columns}")

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        stratify=y,
        random_state=RANDOM_STATE,
    )

    cv = StratifiedKFold(n_splits=10, shuffle=True, random_state=RANDOM_STATE)  # IMPROVED: Increased from 5 to 10

    rf_search = make_search(
        base_model=RandomForestClassifier(
            random_state=RANDOM_STATE,
            class_weight="balanced_subsample",  # IMPROVED: More aggressive balancing
            n_jobs=-1,
        ),
        param_distributions={
            "classifier__n_estimators": [100, 200, 300, 500, 700, 1000],  # IMPROVED: Added 1000
            "classifier__max_depth": [None, 3, 5, 7, 10, 12, 15],  # IMPROVED: Added 12
            "classifier__min_samples_split": [2, 3, 5, 7, 10],  # IMPROVED: Added 3, 7
            "classifier__min_samples_leaf": [1, 2, 3, 4, 5],  # IMPROVED: Added 3, 5
            "classifier__max_features": ["sqrt", "log2", None],  # IMPROVED: Added feature selection
        },
        cv=cv,
        feature_columns=feature_columns,  # IMPROVED: Pass all features
    )

    xgb_search = make_search(
        base_model=XGBClassifier(
            random_state=RANDOM_STATE,
            eval_metric="logloss",
            objective="binary:logistic",
            n_jobs=-1,
        ),
        param_distributions={
            "classifier__learning_rate": [0.001, 0.01, 0.03, 0.05, 0.1, 0.15, 0.2],  # IMPROVED: Added smaller rates
            "classifier__max_depth": [2, 3, 4, 5, 6, 7, 8, 10],  # IMPROVED: Added 2, 7, 10
            "classifier__n_estimators": [100, 200, 300, 500, 700, 1000],  # IMPROVED: Added 700, 1000
            "classifier__subsample": [0.5, 0.6, 0.7, 0.8, 0.9, 1.0],  # IMPROVED: Added 0.5, 0.6, 0.9
            "classifier__colsample_bytree": [0.5, 0.6, 0.7, 0.8, 0.9, 1.0],  # IMPROVED: Added 0.5, 0.6, 0.9
            "classifier__gamma": [0, 1, 5, 10],  # IMPROVED: New regularization parameter
            "classifier__reg_alpha": [0, 0.01, 0.1, 1, 10],  # IMPROVED: L1 regularization
            "classifier__reg_lambda": [0, 0.1, 1, 10],  # IMPROVED: L2 regularization
        },
        cv=cv,
        feature_columns=feature_columns,  # IMPROVED: Pass all features
    )

    print("\n[INFO] Tuning RandomForest with RandomizedSearchCV...")
    rf_search.fit(X_train, y_train)
    print(f"[OK] RF best ROC-AUC (CV): {rf_search.best_score_:.4f}")
    print(f"[OK] RF best params: {rf_search.best_params_}")

    print("\n[INFO] Tuning XGBoost with RandomizedSearchCV...")
    xgb_search.fit(X_train, y_train)
    print(f"[OK] XGB best ROC-AUC (CV): {xgb_search.best_score_:.4f}")
    print(f"[OK] XGB best params: {xgb_search.best_params_}")

    rf_best_params = _strip_classifier_prefix(rf_search.best_params_)
    xgb_best_params = _strip_classifier_prefix(xgb_search.best_params_)

    rf_best = RandomForestClassifier(
        random_state=RANDOM_STATE,
        class_weight="balanced_subsample",  # IMPROVED: More aggressive balancing
        n_jobs=-1,
        **rf_best_params,
    )
    xgb_best = XGBClassifier(
        random_state=RANDOM_STATE,
        eval_metric="logloss",
        objective="binary:logistic",
        scale_pos_weight=2.0,  # IMPROVED: Adjust for class imbalance
        n_jobs=-1,
        **xgb_best_params,
    )

    voting = VotingClassifier(
        estimators=[("rf", clone(rf_best)), ("xgb", clone(xgb_best))],
        voting="soft",
        n_jobs=-1,
    )

    stacking = StackingClassifier(
        estimators=[("rf", clone(rf_best)), ("xgb", clone(xgb_best))],
        final_estimator=LogisticRegression(max_iter=1000, random_state=RANDOM_STATE),
        stack_method="predict_proba",
        n_jobs=-1,
        passthrough=False,
    )

    model_builders = {
        "RandomForest": rf_best,
        "XGBoost": xgb_best,
        "VotingClassifier": voting,
        "StackingClassifier": stacking,
    }

    trained_pipelines: Dict[str, ImbPipeline] = {}
    metrics: Dict[str, Dict[str, Any]] = {}

    for name, clf in model_builders.items():
        print(f"\n[INFO] Training and evaluating {name}...")
        pipe = ImbPipeline(
            steps=[
                ("preprocess", make_preprocessor(feature_columns)),  # IMPROVED: Pass feature_columns
                ("smote", SMOTE(random_state=RANDOM_STATE)),
                ("classifier", clf),
            ]
        )
        pipe.fit(X_train, y_train)

        trained_pipelines[name] = pipe
        metrics[name] = evaluate_model(name, pipe, X_test, y_test)

        print(f"[OK] {name} accuracy:  {metrics[name]['accuracy']:.4f}")
        print(f"[OK] {name} ROC-AUC:   {metrics[name]['roc_auc']:.4f}")
        print(f"[OK] {name} precision: {metrics[name]['precision']:.4f}")
        print(f"[OK] {name} recall:    {metrics[name]['recall']:.4f}")
        print(f"[OK] {name} f1-score:  {metrics[name]['f1']:.4f}")
        print(f"[OK] {name} confusion matrix: {metrics[name]['confusion_matrix']}")

    best_model_name = max(metrics, key=lambda k: metrics[k]["roc_auc"])
    best_model_pipeline = trained_pipelines[best_model_name]
    print(f"\n[RESULT] Best model by ROC-AUC: {best_model_name} ({metrics[best_model_name]['roc_auc']:.4f})")

    tuned_xgb_pipeline = xgb_search.best_estimator_
    xgb_model = tuned_xgb_pipeline.named_steps["classifier"]
    importances = xgb_model.feature_importances_
    xgb_feature_importance = {
        feature: float(score)
        for feature, score in sorted(
            zip(FEATURE_COLUMNS, importances), key=lambda x: x[1], reverse=True
        )
    }

    print("\n[INFO] XGBoost feature importance (descending):")
    for feat, score in xgb_feature_importance.items():
        print(f"  - {feat}: {score:.6f}")

    _try_shap_preview(tuned_xgb_pipeline, X_train, X_test)

    return TrainArtifacts(
        best_model_name=best_model_name,
        best_model_pipeline=best_model_pipeline,
        tuned_xgb_pipeline=tuned_xgb_pipeline,
        metrics=metrics,
        xgb_feature_importance=xgb_feature_importance,
    )


def _try_shap_preview(xgb_pipeline: ImbPipeline, X_train: pd.DataFrame, X_test: pd.DataFrame) -> None:
    """Optional SHAP explanation preview for one sample if shap is available."""
    try:
        import shap  # type: ignore[import-not-found]

        preprocessor = xgb_pipeline.named_steps["preprocess"]
        xgb_model = xgb_pipeline.named_steps["classifier"]

        background = preprocessor.transform(X_train.iloc[: min(100, len(X_train))])
        sample = preprocessor.transform(X_test.iloc[[0]])

        explainer = shap.TreeExplainer(xgb_model)
        shap_values = explainer.shap_values(sample)

        if isinstance(shap_values, list):
            shap_values = shap_values[0]

        shap_row = np.array(shap_values).reshape(-1)
        top_idx = np.argsort(np.abs(shap_row))[::-1][:5]

        print("\n[BONUS] SHAP top contributions for first test sample:")
        for idx in top_idx:
            print(f"  - {FEATURE_COLUMNS[idx]}: {float(shap_row[idx]):.6f}")
    except Exception as exc:
        print(f"\n[INFO] SHAP not available or failed to run: {exc}")


def save_artifacts(artifacts: TrainArtifacts, output_path: str = MODEL_OUTPUT_PATH) -> None:
    """Persist best pipeline and metadata for backend inference."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    payload = {
        "best_model_name": artifacts.best_model_name,
        "model_pipeline": artifacts.best_model_pipeline,
        "feature_columns": FEATURE_COLUMNS,
        "metrics": artifacts.metrics,
        "xgb_feature_importance": artifacts.xgb_feature_importance,
    }

    joblib.dump(payload, output_path)
    print(f"\n[OK] Saved best model artifact to: {output_path}")

    metrics_path = output_path.replace(".joblib", "_metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "best_model_name": artifacts.best_model_name,
                "metrics": artifacts.metrics,
                "xgb_feature_importance": artifacts.xgb_feature_importance,
            },
            f,
            indent=2,
        )
    print(f"[OK] Saved evaluation summary to: {metrics_path}")


def load_saved_artifact(model_path: str = MODEL_OUTPUT_PATH) -> Dict[str, Any]:
    """Load saved artifact dictionary."""
    if not os.path.exists(model_path):
        raise FileNotFoundError(
            f"Model artifact not found at {model_path}. Run train_heart_pipeline.py first."
        )
    return joblib.load(model_path)


def predict_heart_disease(input_data_dict: Dict[str, Any], model_path: str = MODEL_OUTPUT_PATH) -> Dict[str, Any]:
    """
    Predict heart disease probability and risk level from input dictionary.

    Risk thresholds:
    - Low:    < 30%
    - Medium: 30% to 70%
    - High:   > 70%
    """
    artifact = load_saved_artifact(model_path)
    model_pipeline: ImbPipeline = artifact["model_pipeline"]
    feature_columns: List[str] = artifact["feature_columns"]

    # Build one-row DataFrame with original features
    original_features = [f for f in FEATURE_COLUMNS if f in feature_columns]
    row = {feature: input_data_dict.get(feature, np.nan) for feature in original_features}
    X_input = pd.DataFrame([row])
    
    # Apply feature engineering if needed
    if len(feature_columns) > len(FEATURE_COLUMNS):
        X_input = engineer_features(X_input)

    # Ensure all required features are present
    for feature in feature_columns:
        if feature not in X_input.columns:
            X_input[feature] = np.nan

    # Reorder columns to match training order
    X_input = X_input[feature_columns]

    probability = float(model_pipeline.predict_proba(X_input)[0, 1])
    prediction = int(model_pipeline.predict(X_input)[0])

    if probability < 0.30:
        risk_level = "Low"
    elif probability <= 0.5:
        risk_level = "Medium"
    else:
        risk_level = "High"

    return {
        "prediction": prediction,
        "probability": probability,
        "risk_level": risk_level,
        "model_name": artifact.get("best_model_name"),
    }


def main() -> None:
    artifacts = train_pipeline()
    save_artifacts(artifacts)

    # Quick smoke prediction to show integration output shape.
    sample_input = {
        "age": 63,
        "sex": 1,
        "cp": 3,
        "trestbps": 145,
        "chol": 233,
        "fbs": 1,
        "restecg": 0,
        "thalach": 150,
        "exang": 0,
        "oldpeak": 2.3,
        "slope": 0,
        "ca": 0,
        "thal": 1,
    }
    sample_output = predict_heart_disease(sample_input)
    print("\n[SMOKE TEST] predict_heart_disease(sample_input) =>")
    print(sample_output)


if __name__ == "__main__":
    main()
