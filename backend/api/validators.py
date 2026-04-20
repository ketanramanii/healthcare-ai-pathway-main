"""
validators.py

Input validation and smart imputation for healthcare predictions.
Ensures missing data is handled realistically (not with zeros).
"""

from typing import Dict, List, Tuple, Any
from health_risk_engine.pdf_parser import CRITICAL_FEATURES, map_to_model_features, get_missing_features


# ============================================================================
# REALISTIC DEFAULT VALUES (NOT ZEROS!)
# Based on population-wide medical standards
# ============================================================================

REALISTIC_DEFAULTS = {
    # Heart disease features (from UCI Heart Disease dataset statistics)
    'cp': 1,              # Average chest pain type (typical)
    'trestbps': 131,      # Average resting BP (normal range 120-140)
    'chol': 246,          # Average total cholesterol (slightly elevated)
    'fbs': 0,             # Most people: fasting BS <= 120 (this can be 0)
    'restecg': 0,         # Most people: normal resting ECG
    'thalach': 122,       # Average max heart rate achieved
    'exang': 0,           # Most people: no exercise-induced angina (this can be 0)
    'oldpeak': 0.5,       # Average ST depression (slight)
    'slope': 2,           # Average ST slope (upsloping)
    'ca': 0,              # Most people: no calcified arteries (this can be 0)
    'thal': 2,            # Most common: normal thalassemia type
    
    # Diabetes features (from UCI Diabetes dataset statistics)
    'Pregnancies': 3,     # Average for women of childbearing age
    'Glucose': 120,       # Average glucose level (elevated but common)
    'BloodPressure': 69,  # Average diastolic BP
    'SkinThickness': 20,  # Average (for those who have it measured)
    'Insulin': 80,        # Average fasting insulin
    'BMI': 32,            # Average BMI (overweight range)
    'DiabetesPedigreeFunction': 0.47,  # Average
    'Age': 40,            # Average age in dataset
    
    # Common vital signs
    'age': 45,
    'sex': 1,             # Roughly equal male/female
    'glucose': 120,       # Average fasting glucose
    'bmi': 26,            # Average BMI (slightly overweight)
    'bp': '120/80',       # Standard normal BP
}

# Features that should NEVER use smart defaults
# (They should be provided or explicitly None)
REQUIRED_FEATURES = {
    'diabetes': ['Glucose', 'BMI', 'Age'],  # Minimum for diabetes
    'heart': ['age', 'sex', 'trestbps'],     # Minimum for heart
}

# Features that have realistic 0 values (don't impute these)
CAN_BE_ZERO = {
    'fbs', 'exang', 'ca', 'Pregnancies', 'SkinThickness', 'Insulin'
}


def validate_input(data: Dict[str, Any], model_type: str = None) -> Tuple[Dict[str, Any], List[str]]:
    """
    Validate input data for medical predictions.
    
    Args:
        data: Raw input dictionary
        model_type: 'heart', 'diabetes', or None (auto-detect)
    
    Returns:
        Tuple of (cleaned_data, missing_features)
        - cleaned_data: Input with None values explicit
        - missing_features: List of features not provided or empty
    """
    
    if not isinstance(data, dict):
        raise ValueError("Data must be a dictionary")
    
    # Define required features for each model type
    heart_features = ['age', 'sex', 'cp', 'trestbps', 'chol', 'fbs', 'restecg', 'thalach', 'exang', 'oldpeak', 'slope', 'ca', 'thal']
    diabetes_features = ['Glucose', 'BMI', 'Age', 'DiabetesPedigreeFunction', 'Insulin', 'BloodPressure', 'SkinThickness', 'Pregnancies']
    
    cleaned = {}
    missing = []
    
    # Auto-detect model type if not specified
    if model_type is None:
        if 'age' in data or 'sex' in data or 'cp' in data:
            model_type = 'heart'
        else:
            model_type = 'diabetes'
    
    # Determine which features to check based on model type
    expected_features = heart_features if model_type == 'heart' else diabetes_features
    
    # Preserve all provided values (convert to None if missing)
    for key, value in data.items():
        if value is None or value == '' or value == 'undefined':
            cleaned[key] = None
            missing.append(key)
        else:
            try:
                # Try to convert to appropriate type
                if isinstance(value, str) and key not in ['name', 'gender', 'bp', 'symptoms', 'user_id', 'session_id']:
                    # Try to parse numeric strings
                    if '.' in str(value):
                        cleaned[key] = float(value)
                    else:
                        cleaned[key] = int(value)
                else:
                    cleaned[key] = value
            except (ValueError, TypeError):
                cleaned[key] = value
    
    # ✅ NEW: Identify features that were NOT provided in the input
    for feature in expected_features:
        if feature.lower() not in [k.lower() for k in data.keys()]:
            missing.append(feature)
    
    # Remove duplicates from missing list
    missing = list(set(missing))
    
    return cleaned, missing


def impute_missing_values(data: Dict[str, Any], model_type: str = 'heart') -> Dict[str, Any]:
    """
    Smart imputation of missing values using realistic population defaults.
    
    Args:
        data: Validated input data (may have None values)
        model_type: 'heart' or 'diabetes'
    
    Returns:
        Data with missing values intelligently imputed
    """
    
    imputed = data.copy()
    imputations_applied = []
    
    # ========================================================================
    # HEART DISEASE IMPUTATION
    # ========================================================================
    
    if model_type == 'heart' or 'age' in data:
        # Age-specific imputations
        age = imputed.get('age')
        if age is not None:
            try:
                age_val = float(age)
            except (ValueError, TypeError):
                age_val = 45  # Default age if unparseable
        else:
            age_val = 45
        
        # Max heart rate - age-dependent (standard formula)
        if imputed.get('thalach') is None and model_type != 'diabetes':
            # Formula: 220 - age (Karvonen formula, adjusted for fitness)
            estimated_max_hr = 220 - age_val
            imputed['thalach'] = max(60, min(200, estimated_max_hr))
            imputations_applied.append(f"thalach={imputed['thalach']} (age-adjusted)")
        
        # Cholesterol - check if it's extremely low (imputation indicator)
        if imputed.get('chol') is None or imputed.get('chol') == 0:
            imputed['chol'] = REALISTIC_DEFAULTS['chol']
            imputations_applied.append(f"chol={imputed['chol']} (population average)")
        
        # Blood pressure - parse if string
        if imputed.get('trestbps') is None:
            if isinstance(imputed.get('bp'), str) and '/' in str(imputed.get('bp', '')):
                try:
                    systolic = float(str(imputed['bp']).split('/')[0].strip())
                    imputed['trestbps'] = systolic
                    imputations_applied.append(f"trestbps={systolic} (from BP string)")
                except (ValueError, IndexError):
                    imputed['trestbps'] = REALISTIC_DEFAULTS['trestbps']
                    imputations_applied.append(f"trestbps={imputed['trestbps']} (invalid BP format)")
            else:
                imputed['trestbps'] = REALISTIC_DEFAULTS['trestbps']
                imputations_applied.append(f"trestbps={imputed['trestbps']} (population average)")
        
        # Other heart features
        heart_features = ['cp', 'fbs', 'restecg', 'exang', 'oldpeak', 'slope', 'ca', 'thal']
        for feat in heart_features:
            if imputed.get(feat) is None:
                imputed[feat] = REALISTIC_DEFAULTS[feat]
                imputations_applied.append(f"{feat}={imputed[feat]}")
    
    # ========================================================================
    # DIABETES IMPUTATION
    # ========================================================================
    
    if model_type == 'diabetes' or 'Glucose' in data:
        diabetes_features = ['Glucose', 'BloodPressure', 'SkinThickness', 'Insulin', 
                            'BMI', 'DiabetesPedigreeFunction', 'Age', 'Pregnancies']
        
        for feat in diabetes_features:
            if imputed.get(feat) is None:
                imputed[feat] = REALISTIC_DEFAULTS[feat]
                imputations_applied.append(f"{feat}={imputed[feat]}")
    
    # Log imputations
    if imputations_applied:
        print(f"[IMPUTATION] Applied smart defaults: {', '.join(imputations_applied)}")
    
    return imputed


def calculate_confidence(
    data: Dict[str, Any], 
    missing_features: List[str],
    model_type: str = 'heart'
) -> Tuple[str, float]:
    """
    Calculate prediction confidence based on data completeness.
    
    Args:
        data: Input data (after imputation)
        missing_features: List of features that were missing
        model_type: 'heart' or 'diabetes'
    
    Returns:
        Tuple of (confidence_level, confidence_score)
        - confidence_level: 'HIGH', 'MEDIUM', 'LOW'
        - confidence_score: 0.0-1.0 (proportion of features provided)
    """
    
    # Determine total required features based on model type
    if model_type == 'heart':
        total_features = 13  # All heart features
        critical_features = ['age', 'sex', 'trestbps', 'chol', 'thalach']
    else:  # diabetes
        total_features = 8   # All diabetes features
        critical_features = ['Glucose', 'BMI', 'Age']
    
    # Count provided features (non-None before imputation)
    provided_count = len([f for f in data if data.get(f) is not None])
    
    # Count critical features that were provided
    critical_provided = len([f for f in critical_features if f in data and data.get(f) is not None])
    
    # Calculate completeness score
    completeness = provided_count / total_features if total_features > 0 else 0
    
    # Determine confidence level
    critical_ratio = critical_provided / len(critical_features) if critical_features else 0
    
    if critical_ratio >= 1.0 and completeness >= 0.7:
        confidence_level = 'HIGH'
        score = 0.85 + (completeness - 0.7) * 0.15  # 0.85-1.0 range
    elif critical_ratio >= 0.6 and completeness >= 0.4:
        confidence_level = 'MEDIUM'
        score = 0.55 + (completeness - 0.4) * 0.3  # 0.55-0.85 range
    else:
        confidence_level = 'LOW'
        score = min(completeness, 0.55)  # 0.0-0.55 range
    
    print(f"[CONFIDENCE] {confidence_level} ({score:.2f}) - Provided: {provided_count}/{total_features}, Critical: {critical_provided}/{len(critical_features)}")
    
    return confidence_level, round(score, 2)


def assess_data_quality(
    data: Dict[str, Any],
    missing_features: List[str],
    imputations_applied: int = 0
) -> Dict[str, Any]:
    """
    Assess overall quality of input data for prediction.
    
    Returns:
        {
            'quality': 'GOOD'|'FAIR'|'POOR',
            'provided_features': count,
            'missing_features': count,
            'imputations_applied': count,
            'recommendation': 'Upload medical report for better accuracy'
        }
    """
    
    total_features = len(data)
    provided = total_features - len(missing_features)
    
    if provided >= total_features * 0.8:
        quality = 'GOOD'
        recommendation = 'High data quality. Predictions should be reliable.'
    elif provided >= total_features * 0.5:
        quality = 'FAIR'
        recommendation = 'Some data missing. Upload medical report for better accuracy.'
    else:
        quality = 'POOR'
        recommendation = 'Limited data provided. Predictions may be inaccurate. Upload medical report or add more health information.'
    
    return {
        'quality': quality,
        'provided_features': provided,
        'missing_features': len(missing_features),
        'imputations_applied': imputations_applied,
        'recommendation': recommendation
    }


def validate_feature_ranges(data: Dict[str, Any], model_type: str = 'heart') -> List[str]:
    """
    Check if values are within reasonable medical ranges.
    
    Returns:
        List of warnings for out-of-range values
    """
    warnings = []
    
    # Define reasonable ranges
    ranges = {
        'age': (1, 120),
        'glucose': (20, 500),
        'Glucose': (20, 500),
        'bmi': (10, 80),
        'BMI': (10, 80),
        'trestbps': (60, 250),
        'chol': (50, 600),
        'thalach': (40, 220),
        'oldpeak': (0, 7),
        'Pregnancies': (0, 20),
        'DiabetesPedigreeFunction': (0, 2.5),
    }
    
    for feature, (min_val, max_val) in ranges.items():
        if feature in data and data[feature] is not None:
            try:
                val = float(data[feature])
                if val < min_val or val > max_val:
                    warnings.append(f"{feature}={val} (outside typical range {min_val}-{max_val})")
            except (ValueError, TypeError):
                pass
    
    return warnings


# ============================================================================
# INTEGRATION HELPERS
# ============================================================================

def prepare_prediction_input(raw_data: Dict[str, Any], model_type: str = 'heart') -> Dict[str, Any]:
    """
    Complete pipeline: validate, impute, and check quality.
    
    This is the single function to call before prediction.
    
    Returns:
        {
            'data': imputed_data_dict,
            'confidence': 'HIGH'|'MEDIUM'|'LOW',
            'missing_features': [],
            'quality': 'GOOD'|'FAIR'|'POOR',
            'warnings': [],
            'recommendation': 'Upload medical report...'
        }
    """
    
    # Step 1: Map parsed report aliases to exact model feature names, then validate.
    mapped_features = map_to_model_features(raw_data) if model_type == 'heart' else {}
    prediction_data = {
        **raw_data,
        **{key: value for key, value in mapped_features.items() if value is not None}
    }

    cleaned, missing = validate_input(prediction_data, model_type)
    if model_type == 'heart':
        missing = get_missing_features(mapped_features)
    initial_missing_count = len(missing)
    
    # Step 2: Impute
    imputed = impute_missing_values(cleaned, model_type)
    imputations = initial_missing_count  # How many were imputed
    
    # Step 3: Calculate confidence
    confidence_level, confidence_score = calculate_confidence(cleaned, missing, model_type)
    
    # Step 4: Assess quality
    quality_info = assess_data_quality(cleaned, missing, imputations)
    
    # Step 5: Check ranges
    range_warnings = validate_feature_ranges(imputed, model_type)
    
    return {
        'data': imputed,
        'confidence': confidence_level,
        'confidence_score': confidence_score,
        'missing_features': missing,
        'quality': quality_info['quality'],
        'warnings': range_warnings,
        'recommendation': quality_info['recommendation'],
        'metadata': {
            'provided_features': quality_info['provided_features'],
            'imputed_features': imputations,
            'total_features': quality_info['provided_features'] + quality_info['missing_features'],
        }
    }
