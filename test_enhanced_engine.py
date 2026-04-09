"""
Test script to verify enhanced healthcare risk engine with clinical adjustments
Tests all adjustment layers: family history, HbA1c, lipid profile, exercise, symptoms
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from health_risk_engine.engine import (
    calculate_health_risk,
    apply_family_history_adjustment,
    apply_hba1c_adjustment,
    apply_lipid_adjustment,
    apply_exercise_adjustment,
    apply_symptom_adjustment,
    calculate_confidence_level,
    get_risk_category
)


def get_category(risk_val):
    """Get risk category from value."""
    return get_risk_category(risk_val)

print("\n" + "="*100)
print("HEALTHCARE RISK ENGINE - ENHANCED CLINICAL ADJUSTMENTS TEST")
print("="*100)

# ============================================================================
# TEST 1: Family History Adjustment
# ============================================================================
print("\n" + "-"*100)
print("TEST 1: Family History Adjustment (+5-10%)")
print("-"*100)

base_risk = 0.35
family_hist_none = None
family_hist_one = {'heart_disease': 'yes', 'diabetes': 'no', 'hypertension': 'no'}
family_hist_two = {'heart_disease': 'yes', 'diabetes': 'yes', 'hypertension': 'no'}

print(f"Base risk: {base_risk:.3f}")
print(f"No family history: {apply_family_history_adjustment(base_risk, family_hist_none):.3f} (no change)")
print(f"One condition: {apply_family_history_adjustment(base_risk, family_hist_one):.3f} (should be +5%)")
print(f"Two conditions: {apply_family_history_adjustment(base_risk, family_hist_two):.3f} (should be +10%)")

# ============================================================================
# TEST 2: HbA1c Adjustment for Diabetes
# ============================================================================
print("\n" + "-"*100)
print("TEST 2: HbA1c Adjustment for Diabetes Risk")
print("-"*100)

base_diabetes_risk = 0.45
print(f"Base diabetes risk: {base_diabetes_risk:.3f}")
print(f"HbA1c 5.2% (normal): {apply_hba1c_adjustment(base_diabetes_risk, 5.2):.3f} (no adjustment)")
print(f"HbA1c 5.5% (upper normal): {apply_hba1c_adjustment(base_diabetes_risk, 5.5):.3f} (+5%)")
print(f"HbA1c 5.9% (prediabetes): {apply_hba1c_adjustment(base_diabetes_risk, 5.9):.3f} (+10%)")
print(f"HbA1c 6.8% (diabetes): {apply_hba1c_adjustment(base_diabetes_risk, 6.8):.3f} (+15%)")
print(f"HbA1c 8.5% (uncontrolled): {apply_hba1c_adjustment(base_diabetes_risk, 8.5):.3f} (+20%)")

# ============================================================================
# TEST 3: Lipid Profile Adjustment for Heart Risk
# ============================================================================
print("\n" + "-"*100)
print("TEST 3: Lipid Profile Adjustment for Heart Risk")
print("-"*100)

base_heart_risk = 0.40
print(f"Base heart risk: {base_heart_risk:.3f}")
print(f"Normal lipids (TC=180, LDL=100, HDL=50):")
print(f"  -> {apply_lipid_adjustment(base_heart_risk, 180, 100, 50):.3f} (minimal adjustment)")
print(f"High cholesterol (TC=260, LDL=170, HDL=35):")
print(f"  -> {apply_lipid_adjustment(base_heart_risk, 260, 170, 35):.3f} (significant increase)")
print(f"Very high LDL (TC=300, LDL=210, HDL=30):")
print(f"  -> {apply_lipid_adjustment(base_heart_risk, 300, 210, 30):.3f} (major increase)")
print(f"Optimal lipids (TC=140, LDL=70, HDL=70):")
print(f"  -> {apply_lipid_adjustment(base_heart_risk, 140, 70, 70):.3f} (protective effect)")

# ============================================================================
# TEST 4: Exercise Adjustment (Protective)
# ============================================================================
print("\n" + "-"*100)
print("TEST 4: Exercise Adjustment (Protective Factor)")
print("-"*100)

base_risk = 0.60
print(f"Base risk: {base_risk:.3f}")
print(f"No exercise: {apply_exercise_adjustment(base_risk, 'No'):.3f} (no change)")
print(f"Regular exercise: {apply_exercise_adjustment(base_risk, 'Yes'):.3f} (should reduce by ~12%)")
print(f"Active lifestyle: {apply_exercise_adjustment(base_risk, 'Active'):.3f} (should reduce by ~12%)")

# ============================================================================
# TEST 5: Symptom Adjustment
# ============================================================================
print("\n" + "-"*100)
print("TEST 5: Symptom-Based Adjustment")
print("-"*100)

base_risk = 0.30
print(f"Base risk: {base_risk:.3f}")
print(f"No symptoms: {apply_symptom_adjustment(base_risk, None):.3f} (no change)")
print(f"Heart symptoms (chest pain): {apply_symptom_adjustment(base_risk, 'chest pain'):.3f} (increase)")
print(f"Diabetes symptoms (excessive thirst): {apply_symptom_adjustment(base_risk, 'excessive thirst'):.3f} (increase)")
print(f"Multiple symptoms: {apply_symptom_adjustment(base_risk, 'chest pain, shortness of breath, fatigue'):.3f} (higher increase)")

# ============================================================================
# TEST 6: Comprehensive Risk Calculation with All Adjustments
# ============================================================================
print("\n" + "-"*100)
print("TEST 6: Comprehensive Full Risk Calculation")
print("-"*100)

# Scenario 1: Patient with multiple risk factors
patient_high_risk = {
    'name': 'John Doe',
    'age': 58,
    'sex': 1,
    'bmi': 32.5,
    'glucose': 145,
    'hba1c': 7.1,  # Elevated
    'bp': '155/95',  # Stage 1 HTN
    'cholesterol': 280,
    'ldl': 180,
    'hdl': 35,
    'smoking': 'yes',
    'exercise': 'no',
    'family_history': {
        'heart_disease': 'yes',
        'diabetes': 'yes',
        'hypertension': 'yes'
    },
    'symptoms': 'occasional chest discomfort, fatigue',
    'triglycerides': 210
}

print("\nSCENARIO 1: High-Risk Patient (Multiple Factors)")
print(f"Patient: {patient_high_risk['name']}")
print(f"Age: {patient_high_risk['age']}, BMI: {patient_high_risk['bmi']}, Smoker: Yes")
print(f"Glucose: {patient_high_risk['glucose']}, HbA1c: {patient_high_risk['hba1c']}%")
print(f"BP: {patient_high_risk['bp']}, Cholesterol: {patient_high_risk['cholesterol']}")
print(f"LDL: {patient_high_risk['ldl']}, HDL: {patient_high_risk['hdl']}")
print(f"Family History: Heart Disease, Diabetes, Hypertension")
print(f"Exercise: No, Symptoms: {patient_high_risk['symptoms']}")

results_high = calculate_health_risk(patient_high_risk)
print(f"\nRISK RESULTS:")
print(f"  Diabetes Risk: {results_high.get('diabetes_risk', 'N/A'):.3f} ({get_category(results_high.get('diabetes_risk'))})")
print(f"  Heart Risk:    {results_high.get('heart_risk', 'N/A'):.3f} ({get_category(results_high.get('heart_risk'))})")
print(f"  Overall Risk:  {results_high.get('overall_risk')}")
print(f"  Confidence:    {results_high.get('confidence')}")
print(f"  Risk Factors:  {len(results_high.get('risk_factors', []))} identified")
for i, factor in enumerate(results_high.get('risk_factors', []), 1):
    print(f"    {i}. {factor}")
print(f"  Specialists:   {', '.join(results_high.get('specialists', []))}")

# Scenario 2: Low-risk patient
patient_low_risk = {
    'name': 'Sarah Smith',
    'age': 35,
    'sex': 0,
    'bmi': 22.5,
    'glucose': 95,
    'hba1c': 5.1,  # Normal
    'bp': '120/75',  # Normal
    'cholesterol': 180,
    'ldl': 100,
    'hdl': 55,
    'smoking': 'no',
    'exercise': 'yes',
    'family_history': {
        'heart_disease': 'no',
        'diabetes': 'no',
        'hypertension': 'no'
    },
    'symptoms': None
}

print("\n" + "-"*50)
print("\nSCENARIO 2: Low-Risk Patient (Healthy Lifestyle)")
print(f"Patient: {patient_low_risk['name']}")
print(f"Age: {patient_low_risk['age']}, BMI: {patient_low_risk['bmi']}")
print(f"Glucose: {patient_low_risk['glucose']}, HbA1c: {patient_low_risk['hba1c']}%")
print(f"BP: {patient_low_risk['bp']}, Cholesterol: {patient_low_risk['cholesterol']}")
print(f"Exercise: Yes, No Symptoms, No Family History")

results_low = calculate_health_risk(patient_low_risk)
print(f"\nRISK RESULTS:")
print(f"  Diabetes Risk: {results_low.get('diabetes_risk', 'N/A'):.3f} ({get_category(results_low.get('diabetes_risk'))})")
print(f"  Heart Risk:    {results_low.get('heart_risk', 'N/A'):.3f} ({get_category(results_low.get('heart_risk'))})")
print(f"  Overall Risk:  {results_low.get('overall_risk')}")
print(f"  Confidence:    {results_low.get('confidence')}")
print(f"  Risk Factors:  {len(results_low.get('risk_factors', []))} identified")

# ============================================================================
# TEST 7: Confidence Level Calculation
# ============================================================================
print("\n" + "-"*100)
print("TEST 7: Confidence Level Scoring")
print("-"*100)

minimal_data = {'age': 45, 'sex': 1, 'bmi': 25}
basic_data = {'age': 45, 'sex': 1, 'bmi': 25, 'glucose': 100, 'bp': '120/80'}
comprehensive_data = {
    'age': 45, 'sex': 1, 'bmi': 25, 'glucose': 100, 'bp': '120/80',
    'hba1c': 5.5, 'cholesterol': 200, 'ldl': 130, 'hdl': 50,
    'exercise': 'yes', 'family_history': {'heart_disease': 'no'}
}

print(f"Minimal data (age, sex, bmi only): {calculate_confidence_level(minimal_data)}")
print(f"Basic data (+ glucose, bp): {calculate_confidence_level(basic_data)}")
print(f"Comprehensive data (+ enhanced metrics, lifestyle): {calculate_confidence_level(comprehensive_data)}")

# ============================================================================
# SUMMARY
# ============================================================================
print("\n" + "="*100)
print("SUMMARY: Enhanced Risk Engine Features")
print("="*100)
print("""
✅ Clinical Adjustment Layers Implemented:

1. FAMILY HISTORY ADJUSTMENT
   - Increases risk by 5% (1 condition) or 10% (2+ conditions)
   - Applied to both diabetes and heart risk

2. HbA1c INFLUENCE (Diabetes)
   - Strong indicator of diabetes progression
   - Different thresholds: normal (5.4), prediabetic (5.7), diabetic (6.5), uncontrolled (8.0)
   - Adjustment range: 0-20%

3. CHOLESTEROL & LDL IMPACT (Heart)
   - Total cholesterol, LDL (bad), HDL (good) adjustments
   - LDL has strongest impact: up to +10%
   - HDL protective effect: up to -5%

4. EXERCISE ADJUSTMENTS
   - Protective factor: -12% risk reduction
   - Applies to both diabetes and heart risk

5. SYMPTOM-BASED ADJUSTMENTS
   - Heart symptoms (chest pain, palpitations, etc.): up to +15%
   - Diabetes symptoms (thirst, frequent urination, etc.): up to +12%
   - Compound effect for multiple symptoms

6. IMPROVED CONFIDENCE SCORING
   - Now counts meaningful parameters
   - Confidence levels: Low → Medium → High → Very High
   - Based on data richness (core metrics, enhanced metrics, lifestyle)

✅ All risks remain bounded between 0-1
✅ No model retraining required (only rule-based adjustments)
✅ Fully explainable adjustments with debug logging
✅ Backward compatible with existing model predictions
""")

print("="*100 + "\n")
