#!/usr/bin/env python
"""Complete test of medication mark-taken workflow"""

import requests
import json
from datetime import datetime

BASE_URL = "http://127.0.0.1:5000"
USER_ID = "user_1775764564097_q760wi"
MED_ID = 1
TODAY = datetime.now().strftime("%Y-%m-%d")

print("\n" + "="*80)
print("MEDICATION MARK-TAKEN WORKFLOW TEST")
print("="*80)

# Step 1: Get medications
print(f"\n[STEP 1] Getting medications for today...")
try:
    response = requests.get(
        f"{BASE_URL}/api/medications/today",
        params={"user_id": USER_ID},
        timeout=5
    )
    
    if response.status_code != 200:
        print(f"✗ Failed to get medications: {response.status_code}")
        print(f"  Response: {response.text}")
        exit(1)
    
    data = response.json()
    meds = data.get('medications', [])
    print(f"✓ Got {len(meds)} medications")
    
    # Find the test medication
    test_med = next((m for m in meds if m['id'] == MED_ID), None)
    if not test_med:
        print(f"✗ Medication ID {MED_ID} not found")
        exit(1)
    
    status_before = test_med.get('status')
    print(f"  Test medication status BEFORE: {status_before}")
    print(f"  Med Name: {test_med.get('medication_name')}")
    print(f"  Dosage: {test_med.get('dosage')}")
    print(f"  Time: {test_med.get('scheduled_time')}")
    
except Exception as e:
    print(f"✗ Error: {str(e)}")
    exit(1)

# Step 2: Mark as taken
print(f"\n[STEP 2] Marking medication {MED_ID} as taken...")
try:
    response = requests.post(
        f"{BASE_URL}/api/medications/mark-taken",
        json={
            "user_id": USER_ID,
            "medication_id": MED_ID,
            "taken_date": TODAY
        },
        timeout=5
    )
    
    if response.status_code != 200:
        print(f"✗ Failed to mark medication: {response.status_code}")
        print(f"  Response: {response.text}")
        exit(1)
    
    result = response.json()
    if result.get('success'):
        print(f"✓ Medication marked as taken in database")
    else:
        print(f"✗ API returned success=false: {result}")
        exit(1)
        
except Exception as e:
    print(f"✗ Error: {str(e)}")
    exit(1)

# Step 3: Verify status changed
print(f"\n[STEP 3] Verifying status changed...")
try:
    response = requests.get(
        f"{BASE_URL}/api/medications/today",
        params={"user_id": USER_ID},
        timeout=5
    )
    
    if response.status_code != 200:
        print(f"✗ Failed to get medications: {response.status_code}")
        exit(1)
    
    data = response.json()
    meds = data.get('medications', [])
    test_med = next((m for m in meds if m['id'] == MED_ID), None)
    
    if not test_med:
        print(f"✗ Medication ID {MED_ID} not found after marking")
        exit(1)
    
    status_after = test_med.get('status')
    print(f"✓ Test medication status AFTER: {status_after}")
    
    if status_after == 'taken':
        print(f"\n✓ SUCCESS: Status correctly changed from '{status_before}' to 'taken'")
    else:
        print(f"\n✗ FAILED: Status did not change to 'taken', still '{status_after}'")
        exit(1)
        
except Exception as e:
    print(f"✗ Error: {str(e)}")
    exit(1)

# Step 4: Database verification
print(f"\n[STEP 4] Verifying database record...")
try:
    import sqlite3
    db_path = 'health_reports.db'
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM medication_taken 
        WHERE user_id = ? AND medication_id = ? AND taken_date = ?
        ORDER BY created_at DESC LIMIT 1
    """, (USER_ID, MED_ID, TODAY))
    
    record = cursor.fetchone()
    conn.close()
    
    if record:
        print(f"✓ Found medication_taken record:")
        print(f"  user_id: {record[1]}")
        print(f"  medication_id: {record[2]}")
        print(f"  taken_date: {record[3]}")
        print(f"  taken_at: {record[4]}")
    else:
        print(f"✗ No medication_taken record found")
        
except Exception as e:
    print(f"⚠ Database check failed: {str(e)}")

print("\n" + "="*80)
print("TEST COMPLETE")
print("="*80 + "\n")
