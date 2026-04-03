"""
health_risk_engine/engine.py

Central risk engine for AI-Powered Preventive Health Risk Assessment System.
Loads models once and provides unified risk calculation with confidence scoring.
"""

from .model_loader import MODELS
import numpy as np
import pandas as pd

def estimate_diabetes_risk(age, bmi, glucose=None):
    """
    Estimate diabetes risk based on BMI, glucose, and age.
    Returns estimated risk between 0 and 1.
    """
    risk = 0.0
    
    # Glucose is primary factor for diabetes
    if glucose:
        glucose_val = float(glucose) if glucose else 100
        if glucose_val > 200:
            risk += 0.4  # Very high glucose
        elif glucose_val > 150:
            risk += 0.3  # High glucose
        elif glucose_val > 125:
            risk += 0.2  # Elevated glucose (prediabetic)
        elif glucose_val > 100:
            risk += 0.1
    
    # BMI factor (significant for diabetes)
    if bmi > 35:
        risk += 0.25  # Severe obesity
    elif bmi > 30:
        risk += 0.20  # Obese
    elif bmi > 25:
        risk += 0.10  # Overweight
    
    # Age factor (less critical than glucose for diabetes)
    if age > 65:
        risk += 0.15
    elif age > 50:
        risk += 0.10
    elif age > 40:
        risk += 0.05
    
    return min(1.0, max(0.0, risk))


def estimate_heart_risk(age, bmi, blood_pressure=None, smoking=None):
    """
    Estimate heart disease risk based on age, BP, BMI, and lifestyle.
    The key factors for heart disease: age, blood pressure, cholesterol (BMI proxy), smoking.
    Returns estimated risk between 0 and 1.
    """
    risk = 0.0
    
    # Age is a MAJOR risk factor for heart disease
    if age > 70:
        risk += 0.35
    elif age > 60:
        risk += 0.25
    elif age > 50:
        risk += 0.15
    elif age > 40:
        risk += 0.08
    
    # Blood pressure (critical for heart)
    if blood_pressure:
        # Parse BP if in "systolic/diastolic" format
        if isinstance(blood_pressure, str) and '/' in blood_pressure:
            bp_val = float(blood_pressure.split('/')[0].strip())
        else:
            bp_val = float(blood_pressure) if blood_pressure else 120
        
        if bp_val > 180:
            risk += 0.25  # Stage 3 hypertension
        elif bp_val > 160:
            risk += 0.20  # Stage 2 hypertension
        elif bp_val > 140:
            risk += 0.15  # Stage 1 hypertension
        elif bp_val > 130:
            risk += 0.10  # Elevated
    
    # BMI (less critical than for diabetes)
    if bmi > 35:
        risk += 0.10
    elif bmi > 30:
        risk += 0.08
    elif bmi > 25:
        risk += 0.05
    
    # Smoking significantly increases heart risk
    if smoking and str(smoking).lower() == 'yes':
        risk += 0.20
    
    return min(1.0, max(0.0, risk))

def calculate_confidence_level(user_data):
    """
    Calculate confidence level based on available data.
    Returns: "Low" | "Medium" | "High"
    """
    required_fields = ['age', 'sex', 'bmi']
    medical_fields = ['glucose', 'bp', 'smoking']
    comprehensive_fields = ['glucose', 'bp', 'smoking', 'cholesterol', 'heart_rate']
    
    # Check which fields are present
    has_required = all(user_data.get(f) is not None for f in required_fields)
    has_medical = sum(1 for f in medical_fields if user_data.get(f) is not None) >= 2
    has_comprehensive = sum(1 for f in comprehensive_fields if user_data.get(f) is not None) >= 3
    
    if has_comprehensive:
        return "High"
    elif has_required and has_medical:
        return "Medium"
    else:
        return "Low"

def get_risk_category(risk_value):
    """Convert numeric risk to category."""
    if risk_value is None:
        return "Unknown"
    if risk_value < 0.05:
        return "Very Low"
    elif risk_value < 0.30:
        return "Low"
    elif risk_value < 0.60:
        return "Moderate"
    else:
        return "High"

def identify_risk_factors(user_data, risk_results):
    """Identify and return top risk factors."""
    factors = []
    
    age = user_data.get('age')
    bmi = user_data.get('bmi')
    glucose = user_data.get('glucose')
    smoking = user_data.get('smoking')
    
    # Age risk
    if age and age > 50:
        factors.append(f"Age {age}: Increased risk with age")
    
    # BMI risk
    if bmi:
        if bmi > 30:
            factors.append(f"BMI {bmi}: Obesity (BMI > 30)")
        elif bmi > 25:
            factors.append(f"BMI {bmi}: Overweight (BMI > 25)")
    
    # Glucose risk
    if glucose:
        if glucose > 200:
            factors.append(f"Glucose {glucose}: Very high (>200)")
        elif glucose > 125:
            factors.append(f"Glucose {glucose}: High (>125)")
    
    # Smoking risk
    if smoking == 'yes':
        factors.append("Smoking: Active smoker")
    
    return factors[:3]  # Top 3 factors

def suggest_specialist(risk_results, user_data):
    """Suggest relevant specialists based on risks."""
    specialists = []
    
    heart_risk = risk_results.get('heart_risk')
    diabetes_risk = risk_results.get('diabetes_risk')
    
    if heart_risk and heart_risk > 0.3:
        specialists.append("Cardiologist - for heart health assessment")
    
    if diabetes_risk and diabetes_risk > 0.3:
        specialists.append("Endocrinologist - for diabetes screening")
    
    if not specialists:
        specialists.append("General Practitioner - for routine checkup")
    
    return specialists

def calculate_health_risk(user_data):
    """
    Runs all available models and returns structured risk output with confidence.
    user_data: dict of user input values
    Returns:
        {
            "heart_risk": float or None,
            "diabetes_risk": float or None,
            "overall_risk": str,
            "confidence": str,
            "risk_factors": list,
            "specialists": list
        }
    """
    risks = {}
    
    # Extract common fields
    age = user_data.get('age')
    bmi = user_data.get('bmi')
    glucose = user_data.get('glucose')
    sex = user_data.get('sex')
    
    print(f"[DEBUG] Extracted fields: age={age}, bmi={bmi}, glucose={glucose}, sex={sex}")
    
    # Diabetes Risk Estimation - Focus on glucose, BMI, age
    diabetes_model = MODELS.get('diabetes')
    if diabetes_model and glucose and bmi and age:
        try:
            # For diabetes, we can estimate with basic features
            # Use 0 for pregnancies (unknown) and estimate from available data
            diabetes_input = [[float(glucose), float(bmi), float(age), 0]]
            risks['diabetes_risk'] = float(diabetes_model.predict_proba(diabetes_input)[0][1])
            print(f"[DEBUG] Diabetes risk calculated from model: {risks['diabetes_risk']}")
        except Exception as e:
            print(f"[WARN] Diabetes model prediction failed: {e}, using estimation")
            # Fallback to diabetes-specific estimation
            if glucose and bmi and age:
                risks['diabetes_risk'] = estimate_diabetes_risk(float(age), float(bmi), float(glucose))
                print(f"[DEBUG] Diabetes risk (estimated): {risks['diabetes_risk']}")
            else:
                risks['diabetes_risk'] = None
    else:
        # Fallback: estimate diabetes risk from available data
        if glucose and bmi and age:
            risks['diabetes_risk'] = estimate_diabetes_risk(float(age), float(bmi), float(glucose))
            print(f"[DEBUG] Diabetes risk (estimated): {risks['diabetes_risk']}")
        else:
            risks['diabetes_risk'] = None
            print(f"[DEBUG] Insufficient data for diabetes risk")
    
    # Heart Risk Estimation - Focus on age, BP, smoking
    if age and bmi:
        heart_risk_calculated = False
        
        # Try to use heart model if available
        heart_model_obj = MODELS.get('heart')
        if heart_model_obj:
            try:
                # Extract actual model from dict
                if isinstance(heart_model_obj, dict):
                    model_pipeline = heart_model_obj.get('model_pipeline')
                    feature_columns = heart_model_obj.get('feature_columns', [])
                else:
                    model_pipeline = heart_model_obj
                    feature_columns = []
                
                if model_pipeline and sex is not None:
                    # Build feature dict with available data
                    chol = user_data.get('cholesterol', 200)
                    bp_raw = user_data.get('bp') or user_data.get('blood_pressure', 120)
                    # Parse BP if in "systolic/diastolic" format
                    if isinstance(bp_raw, str) and '/' in bp_raw:
                        bp = float(bp_raw.split('/')[0].strip())
                    else:
                        bp = float(bp_raw) if bp_raw else 120
                    
                    heart_rate = user_data.get('heart_rate', 70)
                    fbs = 1 if (glucose and float(glucose) > 125) else 0
                    exang = 0
                    
                    feature_dict = {
                        'age': float(age),
                        'sex': int(sex),
                        'cp': 2,
                        'trestbps': bp,
                        'chol': float(chol),
                        'fbs': int(fbs),
                        'restecg': 1,
                        'thalach': float(heart_rate),
                        'exang': int(exang),
                        'oldpeak': 0.5,
                        'slope': 1,
                        'ca': 0,
                        'thal': 2
                    }
                    
                    # Create DataFrame with proper column order
                    if feature_columns:
                        feature_df = pd.DataFrame([{col: feature_dict.get(col, 0) for col in feature_columns}])
                    else:
                        feature_df = pd.DataFrame([feature_dict])
                    
                    risks['heart_risk'] = float(model_pipeline.predict_proba(feature_df)[0][1])
                    print(f"[DEBUG] Heart risk calculated from model: {risks['heart_risk']}")
                    heart_risk_calculated = True
            except Exception as e:
                print(f"[WARN] Heart model failed ({type(e).__name__}), using heart-specific estimation")
        
        # If we don't have heart risk yet, use heart-specific estimation
        if not heart_risk_calculated:
            bp = user_data.get('bp') or user_data.get('blood_pressure')
            smoking = user_data.get('smoking')
            risks['heart_risk'] = estimate_heart_risk(float(age), float(bmi), bp, smoking)
            print(f"[DEBUG] Heart risk (estimated): {risks['heart_risk']}")
    else:
        risks['heart_risk'] = None
        print(f"[DEBUG] Insufficient data for heart risk")
    
    # Aggregate overall risk
    risk_values = [v for v in risks.values() if v is not None]
    if not risk_values:
        risks['overall_risk'] = 'Unknown'
        print(f"[DEBUG] No risk values to calculate overall risk")
    else:
        avg = float(np.mean(risk_values))
        if avg < 0.3:
            risks['overall_risk'] = 'Low'
        elif avg < 0.6:
            risks['overall_risk'] = 'Moderate'
        else:
            risks['overall_risk'] = 'High'
        print(f"[DEBUG] Overall risk: {risks['overall_risk']} (avg={avg})")
    
    # Add confidence level
    confidence = calculate_confidence_level(user_data)
    risks['confidence'] = confidence
    print(f"[DEBUG] Confidence level: {confidence}")
    
    # Add risk factors
    risk_factors = identify_risk_factors(user_data, risks)
    risks['risk_factors'] = risk_factors
    print(f"[DEBUG] Risk factors: {risk_factors}")
    
    # Add specialist suggestions
    specialists = suggest_specialist(risks, user_data)
    risks['specialists'] = specialists
    print(f"[DEBUG] Specialists: {specialists}")
    
    return risks
