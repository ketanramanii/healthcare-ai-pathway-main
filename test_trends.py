#!/usr/bin/env python3
import requests
import json

base = 'http://127.0.0.1:5000'
user_id = 'test_user_123'

print("="*60)
print("TEST: Save 2 assessments and verify trends")
print("="*60)

# Assessment 1
print("\n1. Running FIRST assessment...")
payload1 = {
    'user_id': user_id,
    'age': 45,
    'sex': 1,
    'gender': 'male',
    'bmi': 30,
    'bp': '140/90',
    'glucose': 120,
    'smoking': 'yes'
}
r1 = requests.post(f'{base}/api/health-risk', json=payload1)
print(f"   Status: {r1.status_code}")
risks1 = r1.json().get('risks', {})
print(f"   Heart: {risks1.get('heart_risk', 0)*100:.0f}%, Diabetes: {risks1.get('diabetes_risk', 0)*100:.0f}%")

# Save report 1
print("\n2. Saving FIRST report...")
save_payload1 = {
    'user_id': user_id,
    'user_data': payload1,
    'risks': risks1,
    'explanations': r1.json().get('explanations', {}),
    'risk_score': r1.json().get('risk_score')
}
r_save1 = requests.post(f'{base}/api/save-report', json=save_payload1)
print(f"   Status: {r_save1.status_code}, Report ID: {r_save1.json().get('report_id')}")

# Assessment 2 with different values
print("\n3. Running SECOND assessment with same user_id...")
payload2 = {
    'user_id': user_id,
    'age': 45,
    'sex': 1,
    'gender': 'male',
    'bmi': 32,  # Changed
    'bp': '150/100',  # Changed
    'glucose': 135,  # Changed
    'smoking': 'yes'
}
r2 = requests.post(f'{base}/api/health-risk', json=payload2)
print(f"   Status: {r2.status_code}")
risks2 = r2.json().get('risks', {})
print(f"   Heart: {risks2.get('heart_risk', 0)*100:.0f}%, Diabetes: {risks2.get('diabetes_risk', 0)*100:.0f}%")

# Save report 2
print("\n4. Saving SECOND report...")
save_payload2 = {
    'user_id': user_id,
    'user_data': payload2,
    'risks': risks2,
    'explanations': r2.json().get('explanations', {}),
    'risk_score': r2.json().get('risk_score')
}
r_save2 = requests.post(f'{base}/api/save-report', json=save_payload2)
print(f"   Status: {r_save2.status_code}, Report ID: {r_save2.json().get('report_id')}")

# Check comparison
print("\n5. Checking comparison...")
r_compare = requests.get(f'{base}/api/compare-reports?user_id={user_id}')
comp_data = r_compare.json()
print(f"   Status: {r_compare.status_code}")
print(f"   Comparison: {json.dumps(comp_data.get('comparison'), indent=6)}")

print("\n✅ Test complete! Trends should now be visible on history page.")
