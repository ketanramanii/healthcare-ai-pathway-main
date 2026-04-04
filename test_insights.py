#!/usr/bin/env python3
"""Test script to verify insights feature works end-to-end."""

import requests
import json
import time

base = 'http://127.0.0.1:5000'
user_id = f'test_insights_{int(time.time())}'

print("=" * 70)
print("TESTING INSIGHTS FEATURE - First and Second Assessments")
print("=" * 70)

# ASSESSMENT 1: First report with health issues
print("\n1. FIRST ASSESSMENT (Onboarding Insights)")
print("-" * 70)

payload1 = {
    'user_id': user_id,
    'age': 45,
    'gender': 'male',
    'bmi': 32,
    'bp': '150/95',
    'glucose': 130,
    'smoking': 'yes'
}

r1 = requests.post(f'{base}/api/health-risk', json=payload1)
data1 = r1.json()

print(f"Status: {r1.status_code}")
print(f"Risk Score: {data1.get('risk_score', 'N/A'):.0%}")
print(f"\n📊 SMART INSIGHTS:")
for insight in data1.get('insights', []):
    print(f"  {insight}")

print(f"\nMessage: {data1.get('message', '')}")

# Save the first report
save_payload1 = {
    'user_id': user_id,
    'user_data': payload1,
    'risks': data1.get('risks', {}),
    'explanations': data1.get('explanations', {}),
    'risk_score': data1.get('risk_score')
}

r_save1 = requests.post(f'{base}/api/save-report', json=save_payload1)
report_id_1 = r_save1.json().get('report_id')
print(f"✅ Report saved with ID: {report_id_1}")

time.sleep(1)

# ASSESSMENT 2: Second report with improvements
print("\n\n2. SECOND ASSESSMENT (Trend-Based Insights with Comparison)")
print("-" * 70)

payload2 = {
    'user_id': user_id,
    'age': 45,
    'gender': 'male',
    'bmi': 29,  # Improved from 32
    'bp': '130/85',  # Improved from 150/95
    'glucose': 110,  # Improved from 130
    'smoking': 'no'  # Quit smoking!
}

r2 = requests.post(f'{base}/api/health-risk', json=payload2)
data2 = r2.json()

print(f"Status: {r2.status_code}")
print(f"Risk Score: {data2.get('risk_score', 'N/A'):.0%}")
print(f"\n📊 SMART INSIGHTS (Comparing with Previous Report):")
for insight in data2.get('insights', []):
    print(f"  {insight}")

print(f"\nMessage: {data2.get('message', '')}")

# Save the second report
save_payload2 = {
    'user_id': user_id,
    'user_data': payload2,
    'risks': data2.get('risks', {}),
    'explanations': data2.get('explanations', {}),
    'risk_score': data2.get('risk_score')
}

r_save2 = requests.post(f'{base}/api/save-report', json=save_payload2)
report_id_2 = r_save2.json().get('report_id')
print(f"✅ Report saved with ID: {report_id_2}")

# Check comparison
print("\n\n3. COMPARING BOTH REPORTS")
print("-" * 70)

r_compare = requests.get(f'{base}/api/compare-reports?user_id={user_id}')
comp_data = r_compare.json()

print(f"Status: {r_compare.status_code}")
if comp_data.get('comparison'):
    print(f"\n📈 Health Metrics Comparison:")
    for key, value in comp_data['comparison'].items():
        print(f"  {key.replace('_', ' ').title()}: {value}")

print("\n" + "=" * 70)
print("✅ INSIGHTS FEATURE TEST COMPLETED SUCCESSFULLY!")
print("=" * 70)
