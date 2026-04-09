"""
Test what the backend parser is actually returning
"""
import sys
sys.path.insert(0, 'backend')

from backend.health_risk_engine.pdf_parser import get_pdf_parser
import json

# Sample report with all demographic data
test_report = '''
PATIENT DEMOGRAPHICS:
Name: Jennifer Margaret Davis
Age: 38 years
Gender: Female
DOB: January 15, 1985

VITAL SIGNS:
Blood Pressure: 150/95 mmHg
Height: 165 cm
Weight: 68 kg

LABORATORY RESULTS:
Glucose: 115 mg/dL
Total Cholesterol: 240 mg/dL
Triglycerides: 210 mg/dL
HbA1c: 7.2%
'''

print("\n" + "="*80)
print("BACKEND PARSER TEST - What Metrics Are Being Extracted?")
print("="*80)

parser = get_pdf_parser()
metrics = parser.extract_metrics(test_report)

print("\nEXTRACTED METRICS:")
print("-" * 80)

has_age = 'age' in metrics
has_gender = 'gender' in metrics
has_bp = 'blood_pressure' in metrics

for key, value in metrics.items():
    marker = "✓" if key in ['age', 'gender', 'blood_pressure'] else " "
    print(f"{marker} {key:25} = {value}")

print("\n" + "-" * 80)
print("CRITICAL FIELDS CHECK:")
print("-" * 80)
age_str = f'(Value: {metrics.get("age")})' if has_age else '(MISSING - THIS IS THE PROBLEM!)'
gender_str = f'(Value: {metrics.get("gender")})' if has_gender else '(MISSING - THIS IS THE PROBLEM!)'
bp_str = f'(Value: {metrics.get("blood_pressure")})' if has_bp else '(MISSING)'
print(f"✓ age in metrics:         {has_age} {age_str}")
print(f"✓ gender in metrics:      {has_gender} {gender_str}")
print(f"✓ blood_pressure in metrics: {has_bp} {bp_str}")

print("\n" + "-" * 80)
print("FORM FIELD MAPPING:")
print("-" * 80)

output = {
    'age': metrics.get('age'),
    'gender': metrics.get('gender'),
    'bp': metrics.get('blood_pressure'),
    'glucose': metrics.get('glucose'),
    'bmi': metrics.get('bmi'),
}

print(f"\nForm Fields After Mapping:")
for field_id, value in output.items():
    status = "✓ WILL FILL" if value else "✗ CANNOT FILL (no value)"
    print(f"  {field_id:15} → {status}")

print("\n" + "="*80)
print("DIAGNOSIS")
print("="*80)

missing_fields = [k for k, v in output.items() if not v]
if missing_fields:
    print(f"\n🔴 PROBLEM: Backend is not returning these fields:")
    for field in missing_fields:
        print(f"   ❌ {field}")
    print(f"\nThese fields cannot auto-fill because the metrics don't contain them!")
else:
    print(f"\n✅ All fields found in metrics!")

# Simulate what gets sent to form
print("\n" + "-" * 80)
print("SIMULATED FORM AUTO-FILL PAYLOAD:")
print("-" * 80)
print(json.dumps(output, indent=2))
