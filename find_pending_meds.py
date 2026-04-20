#!/usr/bin/env python
"""Debug medication status - find a medication that is pending"""

import requests
import json

BASE_URL = "http://127.0.0.1:5000"
USER_ID = "user_1775764564097_q760wi"

print("\n" + "="*80)
print("FINDING PENDING MEDICATIONS")
print("="*80 + "\n")

try:
    response = requests.get(
        f"{BASE_URL}/api/medications/today",
        params={"user_id": USER_ID},
        timeout=5
    )
    
    data = response.json()
    meds = data.get('medications', [])
    
    print(f"Total medications: {len(meds)}\n")
    
    pending_meds = []
    for med in meds:
        status = med.get('status')
        med_id = med.get('id')
        name = med.get('medication_name')
        time = med.get('scheduled_time')
        dosage = med.get('dosage')
        
        print(f"ID {med_id}: {name} ({dosage}) at {time} - Status: {status}")
        
        if status == 'pending':
            pending_meds.append(med)
    
    print(f"\n{'─'*80}")
    print(f"Pending medications: {len(pending_meds)}")
    
    if pending_meds:
        med = pending_meds[0]
        print(f"\nUsing first pending medication for testing:")
        print(f"  ID: {med['id']}")
        print(f"  Name: {med['medication_name']}")
        print(f"  Command to test mark-as-taken:")
        print(f"  python -c \"import requests; r = requests.post('http://127.0.0.1:5000/api/medications/mark-taken', json={{'user_id': '{USER_ID}', 'medication_id': {med['id']}, 'taken_date': '2026-04-20'}}); print(r.json())\"")
    else:
        print("\n✗ No pending medications found!")
        print("  All medications are already marked as taken.")
        print("  This means the test medication from previous test is already marked.")
        
except Exception as e:
    print(f"Error: {e}")

print("\n" + "="*80 + "\n")
