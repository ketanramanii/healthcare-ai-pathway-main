#!/usr/bin/env python
"""Check exact API response structure"""

import requests
import json

BASE_URL = "http://127.0.0.1:5000"
USER_ID = "user_1775764564097_q760wi"

print("\n" + "="*80)
print("API RESPONSE STRUCTURE CHECK")
print("="*80 + "\n")

try:
    response = requests.get(
        f"{BASE_URL}/api/medications/today",
        params={"user_id": USER_ID},
        timeout=5
    )
    
    data = response.json()
    print("Full Response:")
    print(json.dumps(data, indent=2))
    
    print("\n" + "─"*80)
    print("Medications Array:")
    meds = data.get('medications', [])
    for i, med in enumerate(meds):
        print(f"\n[{i}] Medication Object:")
        for key, value in med.items():
            print(f"  {key}: {value!r} (type: {type(value).__name__})")
        
        print(f"\n  med.id for button: onclick=\"markMedicationTaken({med.get('id')})\"")
        
except Exception as e:
    print(f"Error: {e}")

print("\n" + "="*80 + "\n")
