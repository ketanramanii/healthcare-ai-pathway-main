#!/usr/bin/env python
"""Test UI consistency fixes"""

import requests
import json

BASE_URL = "http://127.0.0.1:5000"

print("\n" + "="*70)
print("TESTING: UI CONSISTENCY FIXES")
print("="*70 + "\n")

# Test 1: Minimal data (should show LOW confidence)
print("TEST 1: Minimal Data (Age Only)")
print("-" * 70)

data = {
    'age': 45,
    'gender': 'male'
}

response = requests.post(f'{BASE_URL}/api/health-risk', json=data)
result = response.json()

confidence = result.get('data_quality', {}).get('confidence')
missing = result.get('data_quality', {}).get('missing_features', [])

print(f"✓ Confidence: {confidence}")
print(f"✓ Missing Features: {missing}")
print(f"✓ Heart Risk: {result.get('risks', {}).get('heart_risk')}")
print(f"✓ Overall Risk: {result.get('risks', {}).get('overall_risk')}")

# Check for duplicate confidence badges (should only be 1 in API response)
risks = result.get('risks', {})
if 'confidence' in risks and result.get('data_quality', {}).get('confidence'):
    print("\n⚠️ WARNING: Duplicate confidence in response")
else:
    print("\n✅ FIXED: No duplicate confidence fields")

# Check insights don't make trend claims without historical data
print("\nInsights Generated:")
for insight in result.get('insights', []):
    print(f"  • {insight}")
    
    # Check if insight assumes trends without data
    if 'decreasing' in insight.lower() or 'increasing' in insight.lower():
        if 'based on' not in insight.lower():
            print("    ⚠️ WARNING: Insight assumes trend without validation")

print("\n" + "="*70 + "\n")

# Test 2: Complete data (should show HIGH confidence)
print("TEST 2: Complete Data (All Heart Features)")
print("-" * 70)

data2 = {
    'age': 50,
    'sex': 1,
    'cp': 3,
    'trestbps': 130,
    'chol': 220,
    'fbs': 0,
    'restecg': 2,
    'thalach': 130,
    'exang': 1,
    'oldpeak': 1.5,
    'slope': 1,
    'ca': 0,
    'thal': 3,
    'glucose': 110,
    'bmi': 28,
    'smoking': 'no'
}

response2 = requests.post(f'{BASE_URL}/api/health-risk', json=data2)
result2 = response2.json()

confidence2 = result2.get('data_quality', {}).get('confidence')
missing2 = result2.get('data_quality', {}).get('missing_features', [])

print(f"✓ Confidence: {confidence2}")
print(f"✓ Missing Features: {len(missing2)} items")
print(f"✓ Heart Risk: {result2.get('risks', {}).get('heart_risk')}")

if len(missing2) == 0:
    print("\n✅ FIXED: No missing features for complete data")
else:
    print(f"\n⚠️ Still has missing: {missing2}")

print("\n" + "="*70)
print("✅ TEST COMPLETE")
print("="*70 + "\n")
