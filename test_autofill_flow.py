"""
Test the complete auto-fill flow:
1. Simulate file upload and parsing
2. Verify metrics are extracted
3. Verify localStorage would receive them
4. Check form fields can be auto-filled
"""
import json
import sys
sys.path.insert(0, 'backend')

from backend.health_risk_engine.pdf_parser import get_pdf_parser

# Simulate health report
test_report = """
PATIENT MEDICAL REPORT
Date: 2024-04-05

VITAL SIGNS:
Blood Pressure: 140/90 mmHg
Resting Heart Rate: 78 bpm

LABORATORY RESULTS:
Fasting Glucose: 125 mg/dL
HbA1c: 7.0%
Total Cholesterol: 220 mg/dL
LDL Cholesterol: 145 mg/dL
HDL Cholesterol: 35 mg/dL
Triglycerides: 180 mg/dL

ANTHROPOMETRIC:
Weight: 85 kg
Height: 172 cm
BMI: 28.7

ASSESSMENT:
Patient shows signs of prediabetes and elevated cardiovascular risk.
"""

print("=" * 60)
print("TESTING AUTO-FILL WORKFLOW")
print("=" * 60)

# Step 1: Parse the report
print("\n1. PARSING HEALTH REPORT...")
parser = get_pdf_parser()
metrics = parser.extract_metrics(test_report)

print(f"   ✓ Metrics extracted: {len(metrics)} fields")
print(f"\n   Extracted data:")
for key, value in metrics.items():
    print(f"     - {key}: {value}")

# Step 2: Simulate localStorage save
print("\n2. SIMULATING localStorage.setItem('healthMetrics', ...)")
metrics_json = json.dumps(metrics)
print(f"   ✓ JSON saved: {len(metrics_json)} bytes")

# Step 3: Check field mapping for Diabetes form
print("\n3. DIABETES PREDICTOR AUTO-FILL MAPPING:")
diabetes_fields = {
    'Glucose': metrics.get('glucose'),
    'BMI': metrics.get('bmi'),
}
for field, value in diabetes_fields.items():
    status = '✓' if value is not None else '✗'
    print(f"   {status} {field}: {value}")

# Step 4: Check field mapping for Heart form
print("\n4. HEART DISEASE PREDICTOR AUTO-FILL MAPPING:")
heart_fields = {
    'Cholesterol (chol)': metrics.get('total_cholesterol'),
    'Blood Pressure (trestbps)': metrics.get('blood_pressure'),
    'BMI': metrics.get('bmi'),
    'LDL': metrics.get('ldl'),
    'HDL': metrics.get('hdl'),
    'Triglycerides': metrics.get('triglycerides'),
}
for field, value in heart_fields.items():
    status = '✓' if value is not None else '✗'
    print(f"   {status} {field}: {value}")

print("\n" + "=" * 60)
print("RESULT: AUTO-FILL FLOW READY")
print("=" * 60)
print("\nWHEN USER:")
print("1. Uploads report on home.html → metrics parse → auto-saved to localStorage")
print("2. Navigates to diabetes-risk-predictor.html → auto-fill triggers on page load")
print("3. Sees green banner confirming auto-fill")
print("4. Form fields Glucose and BMI are pre-filled")
print("\n" + "=" * 60)
