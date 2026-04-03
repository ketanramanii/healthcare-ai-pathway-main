#!/usr/bin/env python3
import requests
import json

base = 'http://127.0.0.1:5000'

# Test 1: Health-risk prediction
print("=" * 60)
print("TEST 1: /api/health-risk prediction")
print("=" * 60)

payload = {
    'user_id': 'new_user_2',
    'age': 35,
    'sex': 0,
    'gender': 'female',
    'bmi': 24,
    'bp': '120/80',
    'glucose': 95,
    'smoking': 'no',
    'exercise': 'high'
}

r = requests.post(f'{base}/api/health-risk', json=payload)
print(f'Status: {r.status_code}')
d = r.json()
print(f'Overall Risk: {d.get("risks", {}).get("overall_risk")}')
print(f'Heart Risk: {d.get("risks", {}).get("heart_risk")}')
print(f'Diabetes Risk: {d.get("risks", {}).get("diabetes_risk")}')
print(f'Has recommendations: {bool(d.get("recommendations"))}')

# Test 2: Get-reports endpoint
print("\n" + "=" * 60)
print("TEST 2: /api/get-reports")
print("=" * 60)

r2 = requests.get(f'{base}/api/get-reports?user_id=test_user_123')
print(f'Status: {r2.status_code}')
d2 = r2.json()
print(f'User ID: {d2.get("user_id")}')
print(f'Report count: {d2.get("count")}')
if d2.get('reports'):
    report = d2['reports'][0]
    print(f'Latest report ID: {report.get("id")}')
    print(f'Overall Risk: {report.get("overall_risk")}')

# Test 3: Compare-reports endpoint
print("\n" + "=" * 60)
print("TEST 3: /api/compare-reports")
print("=" * 60)

r3 = requests.get(f'{base}/api/compare-reports?user_id=test_user_123')
print(f'Status: {r3.status_code}')
d3 = r3.json()
print(f'Comparison available: {d3.get("comparison") is not None}')
if d3.get("comparison"):
    print(f'Comparison data: {json.dumps(d3["comparison"], indent=2)}')

print("\n✅ All API tests completed!")
