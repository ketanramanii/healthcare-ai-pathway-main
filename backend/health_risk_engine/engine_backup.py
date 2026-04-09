"""
health_risk_engine/engine.py

Central risk engine for AI-Powered Preventive Health Risk Assessment System.
Loads models once and provides unified risk calculation with confidence scoring.

Enhanced with rule-based clinical adjustments for:
- Family history impact
- HbA1c influence
- Cholesterol/LDL impact
- Exercise level adjustments
- Symptom-based adjustments
"""

from .model_loader import MODELS
import numpy as np
import pandas as pd

# ============================================================================
# CLINICAL ADJUSTMENT LAYER - Rule-Based Enhancements
# ============================================================================

def apply_family_history_adjustment(risk_value, family_history):
    """
    Apply family history adjustment to risk.
    Family history increases risk by 5-10% depending on number of conditions.
    
    Args:
        risk_value: Current risk (0-1)
        family_history: dict with keys: heart_disease, diabetes, hypertension
    
    Returns:
        Adjusted risk (0-1)
    """
    if not family_history or not isinstance(family_history, dict):
        return risk_value
    
    # Count positive family history items
    conditions = [
        family_history.get('heart_disease'),
        family_history.get('diabetes'),
        family_history.get('hypertension')
    ]
    positive_conditions = sum(1 for c in conditions if c and str(c).lower() in ['yes', 'true', '1'])
    
    if positive_conditions == 0:
        adjustment = 0.0
    elif positive_conditions == 1:
        adjustment = 0.05  # +5%
    else:  # 2 or more conditions
        adjustment = 0.10  # +10%
    
    adjusted = risk_value + (risk_value * adjustment)
    print(f"[DEBUG] Family history adjustment: +{adjustment*100:.1f}% (conditions: {positive_conditions}) -> {risk_value:.3f} -> {min(1.0, adjusted):.3f}")
    return min(1.0, adjusted)


def apply_hba1c_adjustment(diabetes_risk, hba1c):
    """
    Apply HbA1c adjustment for diabetes risk.
    HbA1c is a strong indicator of diabetes control/development.
    
    Args:
        diabetes_risk: Current diabetes risk (0-1)
        hba1c: HbA1c value (typically 4-14%)
    
    Returns:
        Adjusted diabetes risk (0-1)
    """
    if not hba1c:
        return diabetes_risk
    
    try:
        hba1c_val = float(hba1c)
        adjustment = 0.0
        
        if hba1c_val >= 8.0:
            adjustment = 0.20  # Uncontrolled diabetes
        elif hba1c_val >= 6.5:
            adjustment = 0.15  # Diabetes range
        elif hba1c_val >= 5.7:
            adjustment = 0.10  # Prediabetes range
        elif hba1c_val >= 5.4:
            adjustment = 0.05  # Upper normal
        # else: no adjustment for normal range
        
        if adjustment > 0:
            adjusted = diabetes_risk + (diabetes_risk * adjustment)
            print(f"[DEBUG] HbA1c adjustment: {hba1c_val}% -> +{adjustment*100:.1f}% -> {diabetes_risk:.3f} -> {min(1.0, adjusted):.3f}")
            return min(1.0, adjusted)
    except (ValueError, TypeError):
        pass
    
    return diabetes_risk


def apply_lipid_adjustment(heart_risk, total_cholesterol, ldl, hdl):
    """
    Apply lipid profile adjustment for heart disease risk.
    Lipid levels are critical for cardiovascular health.
    
    Args:
        heart_risk: Current heart risk (0-1)
        total_cholesterol: Total cholesterol (mg/dL)
        ldl: LDL cholesterol (mg/dL)
        hdl: HDL cholesterol (mg/dL)
    
    Returns:
        Adjusted heart risk (0-1)
    """
    adjustment = 0.0
    
    # Total cholesterol impact (less accurate than LDL)
    if total_cholesterol:
        try:
            tc = float(total_cholesterol)
            if tc > 300:
                adjustment += 0.08
            elif tc > 240:
                adjustment += 0.06
            elif tc > 200:
                adjustment += 0.03
        except (ValueError, TypeError):
            pass
    
    # LDL impact (bad cholesterol)
    if ldl:
        try:
            ldl_val = float(ldl)
            if ldl_val > 190:
                adjustment += 0.10
            elif ldl_val > 160:
                adjustment += 0.08
            elif ldl_val > 130:
                adjustment += 0.05
            elif ldl_val > 100:
                adjustment += 0.02
        except (ValueError, TypeError):
            pass
    
    # HDL impact (good cholesterol - protective)
    if hdl:
        try:
            hdl_val = float(hdl)
            if hdl_val < 40:
                adjustment += 0.10  # Low HDL is bad
            elif hdl_val < 50:
                adjustment += 0.05
            elif hdl_val > 60:
                adjustment = max(0, adjustment - 0.05)  # High HDL is protective
        except (ValueError, TypeError):
            pass
    
    if adjustment > 0:
        adjusted = heart_risk + (heart_risk * adjustment)
        print(f"[DEBUG] Lipid adjustment: TC={total_cholesterol}, LDL={ldl}, HDL={hdl} -> +{adjustment*100:.1f}% -> {heart_risk:.3f} -> {min(1.0, adjusted):.3f}")
        return min(1.0, adjusted)
    
    return heart_risk


def apply_exercise_adjustment(risk_value, exercise_level):
    """
    Apply exercise level adjustment - protective factor.
    Regular exercise reduces both diabetes and heart disease risk.
    
    Args:
        risk_value: Current risk (0-1)
        exercise_level: 'Yes' / 'No' or similar
    
    Returns:
        Adjusted risk (0-1)
    """
    if not exercise_level:
        return risk_value
    
    if str(exercise_level).lower() in ['yes', 'true', '1', 'regular', 'active']:
        # Regular exercise reduces risk by 10-15%
        adjustment = 0.12
        adjusted = risk_value * (1 - adjustment)
        print(f"[DEBUG] Exercise adjustment: Regular exercise -> -{adjustment*100:.1f}% -> {risk_value:.3f} -> {adjusted:.3f}")
        return max(0.0, adjusted)
    
    return risk_value


def apply_symptom_adjustment(risk_value, symptoms):
    """
    Apply basic symptom-based adjustment.
    Symptoms can provide early warning signs.
    
    Args:
        risk_value: Current risk (0-1)
        symptoms: String or list of symptoms
    
    Returns:
        Adjusted risk (0-1)
    """
    if not symptoms:
        return risk_value
    
    symptom_str = str(symptoms).lower()
    adjustment = 0.0
    
    # Heart-related symptoms
    heart_symptoms = ['chest pain', 'chest tightness', 'shortness of breath', 'palpitations', 'dizziness', 'fainting']
    # Diabetes-related symptoms  
    diabetes_symptoms = ['excessive thirst', 'frequent urination', 'fatigue', 'blurred vision', 'numbness', 'tingling']
    
    # Count symptom matches
    heart_matches = sum(1 for s in heart_symptoms if s in symptom_str)
    diabetes_matches = sum(1 for s in diabetes_symptoms if s in symptom_str)
    
    if heart_matches > 0:
        adjustment = min(0.15, 0.05 * heart_matches)  # Max +15%
    if diabetes_matches > 0:
        adjustment = max(adjustment, min(0.12, 0.04 * diabetes_matches))  # Max +12%
    
    if adjustment > 0:
        adjusted = risk_value + (risk_value * adjustment)
        print(f"[DEBUG] Symptom adjustment: {symptom_str[:50]}... -> +{adjustment*100:.1f}% -> {risk_value:.3f} -> {min(1.0, adjusted):.3f}")
        return min(1.0, adjusted)
    
    return risk_value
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
