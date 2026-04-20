#!/usr/bin/env python
"""Test the mark-taken API endpoint directly"""

import requests
import json
import sys
from datetime import datetime

BASE_URL = "http://127.0.0.1:5000"
ENDPOINT = f"{BASE_URL}/api/medications/mark-taken"

# Test data
test_user_id = "user_1775764564097_q760wi"
test_medication_id = 1
test_date = datetime.now().strftime("%Y-%m-%d")

print("\n" + "="*80)
print("TESTING API: /api/medications/mark-taken")
print("="*80)
print(f"\nEndpoint: {ENDPOINT}")
print(f"Method: POST")
print(f"Payload:")
print(f"  user_id: {test_user_id}")
print(f"  medication_id: {test_medication_id}")
print(f"  taken_date: {test_date}")

# Make the request
try:
    response = requests.post(
        ENDPOINT,
        json={
            "user_id": test_user_id,
            "medication_id": test_medication_id,
            "taken_date": test_date
        },
        headers={"Content-Type": "application/json"},
        timeout=5
    )
    
    print(f"\n{'─'*80}")
    print(f"Response Status: {response.status_code}")
    print(f"Response Headers:")
    for key, value in response.headers.items():
        print(f"  {key}: {value}")
    
    print(f"\nResponse Body:")
    try:
        data = response.json()
        print(json.dumps(data, indent=2))
    except:
        print(response.text)
    
    print(f"\n{'─'*80}")
    if response.status_code == 200:
        print("✓ API call successful!")
    else:
        print(f"✗ API returned status {response.status_code}")
        
except requests.exceptions.ConnectionError:
    print(f"\n✗ ERROR: Could not connect to {BASE_URL}")
    print("  Make sure the backend server is running!")
    sys.exit(1)
except Exception as e:
    print(f"\n✗ ERROR: {str(e)}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("="*80 + "\n")
