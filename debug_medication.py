#!/usr/bin/env python
"""Debug medication mark-taken functionality"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime

DB_PATH = Path('backend/health_reports.db')

def test_mark_medication():
    """Test marking a medication as taken"""
    
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()
    
    print("\n" + "="*80)
    print("MEDICATION MARK-TAKEN DEBUG TEST")
    print("="*80)
    
    # Get some medications
    cursor.execute("PRAGMA table_info(medications)")
    columns = cursor.fetchall()
    print(f"\nMEDICATION TABLE COLUMNS:")
    for col in columns:
        print(f"  {col[1]}: {col[2]}")
    
    # Get some medications
    cursor.execute("""
        SELECT * FROM medications LIMIT 3
    """)
    
    meds = cursor.fetchall()
    print(f"\nAvailable medications: {len(meds)}")
    for med in meds:
        print(f"  {med}")
    
    # Get today's medications
    today = datetime.now().strftime("%Y-%m-%d")
    cursor.execute("""
        SELECT * FROM medications LIMIT 3
    """)
    
    user_meds = cursor.fetchall()
    print(f"\nUser medications: {len(user_meds)}")
    for med in user_meds:
        print(f"  {med}")
    
    # Check medication_taken table structure
    print(f"\n{'─'*80}")
    print("MEDICATION_TAKEN TABLE STRUCTURE:")
    cursor.execute("PRAGMA table_info(medication_taken)")
    columns = cursor.fetchall()
    for col in columns:
        print(f"  {col[1]}: {col[2]}")
    
    # Check existing entries
    cursor.execute("SELECT * FROM medication_taken LIMIT 3")
    entries = cursor.fetchall()
    print(f"\nExisting medication_taken entries: {len(entries)}")
    for entry in entries[:3]:
        print(f"  {entry}")
    
    print(f"\n{'─'*80}")
    print("API ENDPOINT TEST:")
    print(f"Endpoint: /api/medications/mark-taken")
    print(f"Method: POST")
    print(f"Required fields:")
    print(f"  - user_id: (from localStorage)")
    print(f"  - medication_id: (medication ID)")
    print(f"  - taken_date: YYYY-MM-DD format")
    
    print(f"\n{'─'*80}")
    print("TROUBLESHOOTING CHECKLIST:")
    print(f"  ✓ Check if localStorage.getItem('user_id') returns a value")
    print(f"  ✓ Check if medication_id is being passed correctly")
    print(f"  ✓ Check browser console for errors")
    print(f"  ✓ Check if API response returns success: true")
    print(f"  ✓ Check if Notification permission is 'granted'")
    
    print(f"\n{'='*80}\n")
    
    conn.close()

if __name__ == '__main__':
    test_mark_medication()
