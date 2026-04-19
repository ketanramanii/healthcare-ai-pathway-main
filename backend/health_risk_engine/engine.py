"""
health_risk_engine/engine.py

Central risk engine for AI-Powered Preventive Health Risk Assessment System.
Loads models once and provides unified risk calculation with confidence scoring.

Enhanced with rule-based clinical adjustments for:
- Family history impact (+5–10%)
- HbA1c influence on diabetes risk
- Cholesterol/LDL impact on heart risk
- Exercise level adjustments
- Symptom-based adjustments
"""

from .model_loader import MODELS
import numpy as np
import pandas as pd


def _safe_percent_change(base_value, new_value):
    """Return percent change from base to new value, safely handling zero base."""
    try:
        base = float(base_value)
        new = float(new_value)
    except (TypeError, ValueError):
        return 0.0

    if abs(base) < 1e-12:
        # When base is zero, fall back to absolute point delta scaled to percent space.
        return (new - base) * 100.0

    return ((new / base) - 1.0) * 100.0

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


# ============================================================================
# ENHANCED RISK ESTIMATION FUNCTIONS
# ============================================================================

def estimate_diabetes_risk(age, bmi, glucose=None, hba1c=None):
    """
    Estimate diabetes risk based on BMI, glucose, age, and HbA1c.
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
    
    # HbA1c is a strong indicator
    if hba1c:
        try:
            hba1c_val = float(hba1c)
            if hba1c_val >= 8.0:
                risk += 0.25  # Uncontrolled diabetes
            elif hba1c_val >= 6.5:
                risk += 0.20  # Diabetes range
            elif hba1c_val >= 5.7:
                risk += 0.12  # Prediabetes range
            elif hba1c_val >= 5.4:
                risk += 0.05  # Upper normal
        except (ValueError, TypeError):
            pass
    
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


def estimate_heart_risk(age, bmi, blood_pressure=None, smoking=None, cholesterol=None):
    """
    Estimate heart disease risk based on age, BP, BMI, lifestyle, and cholesterol.
    The key factors: age, blood pressure, cholesterol, smoking.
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
            try:
                bp_val = float(blood_pressure.split('/')[0].strip())
            except:
                bp_val = 120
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
    
    # Cholesterol (significant for heart)
    if cholesterol:
        try:
            chol_val = float(cholesterol)
            if chol_val > 300:
                risk += 0.12
            elif chol_val > 240:
                risk += 0.10
            elif chol_val > 200:
                risk += 0.05
        except (ValueError, TypeError):
            pass
    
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


# ============================================================================
# CONFIDENCE AND REPORTING FUNCTIONS
# ============================================================================

def calculate_confidence_level(user_data):
    """
    Calculate confidence level based on number of meaningful health parameters available.
    Returns: "Low" | "Medium" | "High" | "Very High"
    """
    # Count meaningful health data points
    health_params = {
        'required': ['age', 'sex', 'bmi'],  # Must have
        'core_metrics': ['glucose', 'bp', 'blood_pressure', 'smoking'],
        'enhanced_metrics': ['hba1c', 'cholesterol', 'ldl', 'hdl', 'triglycerides'],
        'lifestyle': ['exercise'],
        'family_history': ['family_history'],
        'symptoms': ['symptoms']
    }
    
    # Check required fields
    has_required = all(user_data.get(f) is not None for f in health_params['required'])
    if not has_required:
        return "Low"
    
    # Count available data points
    core_count = sum(1 for f in health_params['core_metrics'] if user_data.get(f) is not None)
    enhanced_count = sum(1 for f in health_params['enhanced_metrics'] if user_data.get(f) is not None)
    lifestyle_count = sum(1 for f in health_params['lifestyle'] if user_data.get(f) is not None)
    family_count = sum(1 for f in health_params['family_history'] if user_data.get(f) is not None)
    
    # Calculate total meaningful parameters
    total_params = core_count + (enhanced_count * 1.5) + (lifestyle_count * 0.5) + (family_count * 0.5)
    
    # Determine confidence level
    if total_params >= 6:
        return "Very High"
    elif total_params >= 4:
        return "High"
    elif total_params >= 2:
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
    """Identify and return top risk factors with explanations."""
    factors = []
    
    age = user_data.get('age')
    bmi = user_data.get('bmi')
    glucose = user_data.get('glucose')
    hba1c = user_data.get('hba1c')
    smoking = user_data.get('smoking')
    bp = user_data.get('bp') or user_data.get('blood_pressure')
    cholesterol = user_data.get('cholesterol')
    ldl = user_data.get('ldl')
    hdl = user_data.get('hdl')
    
    # Age risk
    if age and age > 50:
        factors.append(f"Age {age}: Increased risk with age")
    
    # BMI risk
    if bmi:
        if bmi > 30:
            factors.append(f"BMI {bmi}: Obesity (BMI > 30)")
        elif bmi > 25:
            factors.append(f"BMI {bmi}: Overweight (BMI > 25)")
    
    # Glucose/HbA1c risk
    if hba1c:
        try:
            hba1c_val = float(hba1c)
            if hba1c_val >= 6.5:
                factors.append(f"HbA1c {hba1c_val}%: Elevated (≥6.5% indicates diabetes)")
        except:
            pass
    
    if glucose and not hba1c:
        if glucose > 200:
            factors.append(f"Glucose {glucose}: Very high (>200)")
        elif glucose > 125:
            factors.append(f"Glucose {glucose}: High (>125)")
    
    # Blood pressure risk
    if bp:
        if isinstance(bp, str) and '/' in bp:
            try:
                systolic = float(bp.split('/')[0])
                if systolic > 140:
                    factors.append(f"BP {bp}: Stage 1 Hypertension")
            except:
                pass
        elif isinstance(bp, (int, float)) and bp > 140:
            factors.append(f"BP {bp}: Elevated blood pressure")
    
    # Cholesterol risk
    if cholesterol:
        try:
            chol_val = float(cholesterol)
            if chol_val > 240:
                factors.append(f"Total Cholesterol {chol_val}: High (>240)")
        except:
            pass
    
    # LDL risk
    if ldl:
        try:
            ldl_val = float(ldl)
            if ldl_val > 160:
                factors.append(f"LDL Cholesterol {ldl_val}: High (>160)")
        except:
            pass
    
    # Smoking risk
    if smoking and str(smoking).lower() == 'yes':
        factors.append("Smoking: Active smoker (significant risk)")
    
    return factors[:5]  # Top 5 factors


def suggest_specialist(risk_results, user_data):
    """Suggest relevant specialists based on risks and data."""
    specialists = []
    
    heart_risk = risk_results.get('heart_risk')
    diabetes_risk = risk_results.get('diabetes_risk')
    hba1c = user_data.get('hba1c')
    cholesterol = user_data.get('cholesterol')
    
    if heart_risk and heart_risk > 0.3:
        specialists.append("Cardiologist - for heart health assessment")
    
    if diabetes_risk and diabetes_risk > 0.3:
        specialists.append("Endocrinologist - for diabetes screening and management")
    
    if hba1c:
        try:
            hba1c_val = float(hba1c)
            if hba1c_val >= 5.7 and diabetes_risk and diabetes_risk > 0.2:
                specialists.append("Registered Dietitian - for nutrition and lifestyle counseling")
        except:
            pass
    
    if cholesterol:
        try:
            chol_val = float(cholesterol)
            if chol_val > 240 and heart_risk and heart_risk > 0.2:
                specialists.append("Lipidologist - for cholesterol management")
        except:
            pass
    
    if not specialists:
        specialists.append("General Practitioner - for routine checkup and preventive care")
    
    return specialists


# ============================================================================
# MAIN RISK CALCULATION ENGINE
# ============================================================================

def calculate_health_risk(user_data):
    """
    Runs all available models, applies clinical adjustments, and returns structured risk output.
    
    user_data: dict of user input values
    Returns:
        {
            "heart_risk": float (0-1),
            "diabetes_risk": float (0-1),
            "overall_risk": str,
            "confidence": str,
            "risk_factors": list,
            "specialists": list,
            "adjustments_applied": dict (for transparency)
        }
    """
    risks = {}
    adjustments_log = {}
    
    # Extract common fields
    age = user_data.get('age')
    bmi = user_data.get('bmi')
    glucose = user_data.get('glucose')
    hba1c = user_data.get('hba1c')
    sex = user_data.get('sex')
    family_history = user_data.get('family_history')
    exercise = user_data.get('exercise')
    symptoms = user_data.get('symptoms')
    cholesterol = user_data.get('cholesterol')
    ldl = user_data.get('ldl')
    hdl = user_data.get('hdl')
    triglycerides = user_data.get('triglycerides')
    
    print(f"[DEBUG] Input data: age={age}, bmi={bmi}, glucose={glucose}, hba1c={hba1c}, cholesterol={cholesterol}")
    
    # ========== DIABETES RISK CALCULATION ==========
    base_diabetes_risk = None
    diabetes_model = MODELS.get('diabetes')
    
    if diabetes_model and glucose and bmi and age:
        try:
            diabetes_input = [[float(glucose), float(bmi), float(age), 0]]
            base_diabetes_risk = float(diabetes_model.predict_proba(diabetes_input)[0][1])
            print(f"[DEBUG] Diabetes risk from model: {base_diabetes_risk:.3f}")
        except Exception as e:
            print(f"[WARN] Diabetes model failed: {e}, using estimation")
            base_diabetes_risk = estimate_diabetes_risk(float(age), float(bmi), float(glucose), float(hba1c) if hba1c else None)
            print(f"[DEBUG] Diabetes risk (estimated): {base_diabetes_risk:.3f}")
    elif glucose and bmi and age:
        base_diabetes_risk = estimate_diabetes_risk(float(age), float(bmi), float(glucose), float(hba1c) if hba1c else None)
        print(f"[DEBUG] Diabetes risk (estimated): {base_diabetes_risk:.3f}")
    else:
        # Always estimate even with minimal data (imputed values provided)
        age_val = float(age) if age else 45
        bmi_val = float(bmi) if bmi else 26
        glucose_val = float(glucose) if glucose else 120
        base_diabetes_risk = estimate_diabetes_risk(age_val, bmi_val, glucose_val, float(hba1c) if hba1c else None)
        print(f"[DEBUG] Diabetes risk (estimated from imputed data): {base_diabetes_risk:.3f}")
    
    # Apply diabetes adjustments
    if base_diabetes_risk is not None:
        adjusted_diabetes_risk = base_diabetes_risk
        
        # HbA1c adjustment (specific for diabetes)
        if hba1c:
            adjusted_diabetes_risk = apply_hba1c_adjustment(adjusted_diabetes_risk, hba1c)
            adjustments_log['hba1c'] = f"{_safe_percent_change(base_diabetes_risk, adjusted_diabetes_risk):+.1f}%"
        
        # Family history adjustment
        if family_history:
            adjusted_diabetes_risk = apply_family_history_adjustment(adjusted_diabetes_risk, family_history)
            adjustments_log['family_history'] = f"{_safe_percent_change(base_diabetes_risk, adjusted_diabetes_risk):+.1f}%"
        
        # Exercise adjustment (protective)
        if exercise and str(exercise).lower() == 'yes':
            adjusted_diabetes_risk = apply_exercise_adjustment(adjusted_diabetes_risk, exercise)
            adjustments_log['exercise'] = f"{_safe_percent_change(base_diabetes_risk, adjusted_diabetes_risk):+.1f}%"
        
        # Symptom adjustment (if diabetes symptoms present)
        if symptoms:
            adjusted_diabetes_risk = apply_symptom_adjustment(adjusted_diabetes_risk, symptoms)
        
        risks['diabetes_risk'] = adjusted_diabetes_risk
        print(f"[DEBUG] Final diabetes risk after adjustments: {adjusted_diabetes_risk:.3f}")
    else:
        # Always assign numeric value (no None returned)
        risks['diabetes_risk'] = base_diabetes_risk if base_diabetes_risk is not None else 0.2
    
    # ========== HEART RISK CALCULATION ==========
    base_heart_risk = None
    if age and bmi:
        heart_risk_calculated = False
        
        # Try to use heart model if available
        heart_model_obj = MODELS.get('heart')
        if heart_model_obj:
            try:
                if isinstance(heart_model_obj, dict):
                    model_pipeline = heart_model_obj.get('model_pipeline')
                    feature_columns = heart_model_obj.get('feature_columns', [])
                else:
                    model_pipeline = heart_model_obj
                    feature_columns = []
                
                if model_pipeline and sex is not None:
                    # Build feature dict
                    chol = cholesterol or 200
                    bp_raw = user_data.get('bp') or user_data.get('blood_pressure', 120)
                    if isinstance(bp_raw, str) and '/' in bp_raw:
                        try:
                            bp = float(bp_raw.split('/')[0].strip())
                        except:
                            bp = 120
                    else:
                        bp = float(bp_raw) if bp_raw else 120
                    
                    heart_rate = user_data.get('heart_rate', 70)
                    fbs = 1 if (glucose and float(glucose) > 125) else 0
                    
                    feature_dict = {
                        'age': float(age),
                        'sex': int(sex),
                        'cp': 2,
                        'trestbps': bp,
                        'chol': float(chol),
                        'fbs': int(fbs),
                        'restecg': 1,
                        'thalach': float(heart_rate),
                        'exang': 0,
                        'oldpeak': 0.5,
                        'slope': 1,
                        'ca': 0,
                        'thal': 2
                    }
                    
                    if feature_columns:
                        feature_df = pd.DataFrame([{col: feature_dict.get(col, 0) for col in feature_columns}])
                    else:
                        feature_df = pd.DataFrame([feature_dict])
                    
                    base_heart_risk = float(model_pipeline.predict_proba(feature_df)[0][1])
                    print(f"[DEBUG] Heart risk from model: {base_heart_risk:.3f}")
                    heart_risk_calculated = True
            except Exception as e:
                print(f"[WARN] Heart model failed: {e}, using estimation")
        
        # If no model-based risk yet, use estimation
        if not heart_risk_calculated:
            bp = user_data.get('bp') or user_data.get('blood_pressure')
            smoking = user_data.get('smoking')
            base_heart_risk = estimate_heart_risk(float(age), float(bmi), bp, smoking, cholesterol)
            print(f"[DEBUG] Heart risk (estimated): {base_heart_risk:.3f}")
        
        # Apply heart adjustments
        if base_heart_risk is not None:
            adjusted_heart_risk = base_heart_risk
            
            # Lipid adjustment (cholesterol, LDL, HDL)
            if cholesterol or ldl or hdl:
                adjusted_heart_risk = apply_lipid_adjustment(adjusted_heart_risk, cholesterol, ldl, hdl)
                adjustments_log['lipid_profile'] = f"{_safe_percent_change(base_heart_risk, adjusted_heart_risk):+.1f}%"
            
            # Family history adjustment
            if family_history:
                adjusted_heart_risk = apply_family_history_adjustment(adjusted_heart_risk, family_history)
                adjustments_log['family_history'] = f"{_safe_percent_change(base_heart_risk, adjusted_heart_risk):+.1f}%"
            
            # Exercise adjustment (protective)
            if exercise and str(exercise).lower() == 'yes':
                adjusted_heart_risk = apply_exercise_adjustment(adjusted_heart_risk, exercise)
                adjustments_log['exercise'] = f"{_safe_percent_change(base_heart_risk, adjusted_heart_risk):+.1f}%"
            
            # Symptom adjustment (if heart symptoms present)
            if symptoms:
                adjusted_heart_risk = apply_symptom_adjustment(adjusted_heart_risk, symptoms)
            
            risks['heart_risk'] = adjusted_heart_risk
            print(f"[DEBUG] Final heart risk after adjustments: {adjusted_heart_risk:.3f}")
    else:
        # Always estimate even with minimal data (imputed values provided)
        age_val = float(age) if age else 45
        bmi_val = float(bmi) if bmi else 26
        bp_raw = user_data.get('bp') or user_data.get('blood_pressure') or user_data.get('trestbps', 120)
        if isinstance(bp_raw, str) and '/' in bp_raw:
            try:
                bp = float(bp_raw.split('/')[0].strip())
            except:
                bp = 120
        else:
            bp = float(bp_raw) if bp_raw else 120
        smoking = user_data.get('smoking')
        base_heart_risk = estimate_heart_risk(age_val, bmi_val, bp, smoking, cholesterol)
        risks['heart_risk'] = base_heart_risk
        print(f"[DEBUG] Heart risk (estimated from imputed data): {base_heart_risk:.3f}")
    
    # ========== OVERALL RISK AGGREGATION ==========
    # Always calculate overall risk as numeric average (NEVER Unknown or None)
    risk_values = [risks.get('heart_risk', 0.2), risks.get('diabetes_risk', 0.2)]
    risk_values = [v for v in risk_values if v is not None]
    
    if risk_values:
        avg = float(np.mean(risk_values))
        # Store numeric overall_risk (not string category)
        risks['overall_risk'] = avg
        # For display, determine category
        if avg < 0.3:
            risks['overall_risk_category'] = 'Low'
        elif avg < 0.6:
            risks['overall_risk_category'] = 'Moderate'
        else:
            risks['overall_risk_category'] = 'High'
        print(f"[DEBUG] Overall risk: {risks['overall_risk']:.3f} ({risks['overall_risk_category']})")
    else:
        # Fallback (should never happen with imputation)
        risks['overall_risk'] = 0.2
        risks['overall_risk_category'] = 'Low'
        print(f"[DEBUG] Fallback overall risk: 0.2")
    
    # ========== CONFIDENCE & RECOMMENDATIONS ==========
    confidence = calculate_confidence_level(user_data)
    # NOTE: Confidence is now only in data_quality field of API response, not in risks
    # This avoids duplicate confidence indicators in the UI
    print(f"[DEBUG] Confidence level: {confidence}")
    
    risk_factors = identify_risk_factors(user_data, risks)
    risks['risk_factors'] = risk_factors
    print(f"[DEBUG] Risk factors identified: {len(risk_factors)}")
    
    specialists = suggest_specialist(risks, user_data)
    risks['specialists'] = specialists
    
    # Store adjustments for transparency
    risks['adjustments_applied'] = adjustments_log
    
    return risks
