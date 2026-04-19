#!/usr/bin/env python
"""
Debug script to identify the save report error.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from health_risk_engine.report_storage import get_report_storage
import json

print("\n" + "="*70)
print("DEBUGGING: Database Save Issue")
print("="*70 + "\n")

# Try to initialize storage
print("1. Initializing report storage...")
try:
    storage = get_report_storage()
    print("   ✅ Storage initialized successfully")
except Exception as e:
    print(f"   ❌ Failed to initialize: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Check if database file exists
import os
db_path = storage.db_path
print(f"\n2. Checking database file: {db_path}")
if os.path.exists(db_path):
    print(f"   ✅ Database file exists")
    file_size = os.path.getsize(db_path)
    print(f"   📊 Size: {file_size} bytes")
else:
    print(f"   ⚠️  Database file does not exist - will be created on first save")

# Try direct save with minimal data
print("\n3. Testing direct save with minimal data...")
try:
    minimal_data = {
        "session_id": "debug-test",
        "user_data": {"age": 45},
        "risk_results": {
            "heart_risk": 0.23,
            "diabetes_risk": 0.25,
            "overall_risk": "0.24",  # Already string for TEXT column
            "confidence": "Low",
            "risk_factors": [],
            "specialists": []
        },
        "explanations": {}
    }
    
    report_id = storage.save_report(
        session_id=minimal_data["session_id"],
        user_data=minimal_data["user_data"],
        risk_results=minimal_data["risk_results"],
        explanations=minimal_data["explanations"]
    )
    
    if report_id:
        print(f"   ✅ Saved successfully with report ID: {report_id}")
    else:
        print(f"   ❌ save_report returned None")
        
except Exception as e:
    print(f"   ❌ Error during save: {e}")
    import traceback
    traceback.print_exc()

# Try to retrieve the report
print("\n4. Testing retrieve...")
try:
    if report_id:
        report = storage.get_report(report_id)
        if report:
            print(f"   ✅ Report retrieved successfully")
            print(f"   📊 Report keys: {list(report.keys())}")
            print(f"   💾 Overall risk stored as: {report.get('overall_risk')} (type: {type(report.get('overall_risk')).__name__})")
        else:
            print(f"   ❌ Could not retrieve report")
except Exception as e:
    print(f"   ❌ Error during retrieve: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*70)
print("DEBUG COMPLETE")
print("="*70 + "\n")
