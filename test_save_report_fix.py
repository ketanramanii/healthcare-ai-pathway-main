#!/usr/bin/env python
"""
Test script to verify the save report fix for numeric overall_risk values.
"""

import requests
import json

BASE_URL = "http://127.0.0.1:5000"

def test_full_flow():
    """Test the complete flow: predict → save report"""
    print("\n" + "="*70)
    print("TESTING: Full Flow with Save Report Fix")
    print("="*70 + "\n")
    
    # Step 1: Make prediction with minimal input
    print("Step 1: Get prediction with minimal input...")
    prediction_payload = {
        "age": 45,
        "gender": "male"
    }
    
    res = requests.post(f'{BASE_URL}/api/health-risk', json=prediction_payload)
    print(f"Status: {res.status_code}")
    
    if res.status_code != 200:
        print(f"❌ Prediction failed: {res.json()}")
        return False
    
    data = res.json()
    print(f"✅ Prediction received")
    
    # Verify structure
    risks = data.get('risks', {})
    print(f"\nRisks returned:")
    print(f"  - heart_risk: {risks.get('heart_risk')} (type: {type(risks.get('heart_risk')).__name__})")
    print(f"  - diabetes_risk: {risks.get('diabetes_risk')} (type: {type(risks.get('diabetes_risk')).__name__})")
    print(f"  - overall_risk: {risks.get('overall_risk')} (type: {type(risks.get('overall_risk')).__name__})")
    print(f"  - confidence: {risks.get('confidence')}")
    print(f"  - risk_factors: {len(risks.get('risk_factors', []))} factors")
    print(f"  - specialists: {risks.get('specialists')}")
    
    # Verify overall_risk is numeric
    if not isinstance(risks.get('overall_risk'), (int, float)):
        print(f"❌ overall_risk is not numeric: {type(risks.get('overall_risk'))}")
        return False
    
    print(f"✅ overall_risk is numeric")
    
    # Step 2: Save report with the predictions
    print("\nStep 2: Saving report to database...")
    save_payload = {
        'user_id': 'test-user-001',
        'user_data': {
            'age': 45,
            'gender': 'male',
            'user_id': 'test-user-001'
        },
        'risks': risks,
        'explanations': data.get('explanations', {}),
        'session_id': 'test-session-001'
    }
    
    print(f"Save payload keys: {list(save_payload.keys())}")
    print(f"Risks keys: {list(risks.keys())}")
    
    res_save = requests.post(f'{BASE_URL}/api/save-report', json=save_payload)
    print(f"Status: {res_save.status_code}")
    
    save_data = res_save.json()
    print(f"Response: {json.dumps(save_data, indent=2)}")
    
    if not save_data.get('success'):
        print(f"❌ Save failed: {save_data.get('error')}")
        return False
    
    report_id = save_data.get('report_id')
    print(f"✅ Report saved successfully with ID: {report_id}")
    
    # Step 3: Retrieve the saved report
    print(f"\nStep 3: Retrieving saved report {report_id}...")
    res_get = requests.get(f'{BASE_URL}/api/reports/test-session-001')
    print(f"Status: {res_get.status_code}")
    
    if res_get.status_code == 200:
        response_data = res_get.json()
        reports_data = response_data.get('reports', [])
        print(f"✅ Retrieved {len(reports_data)} report(s)")
        
        if reports_data:
            report = reports_data[0]
            print(f"\nReport details:")
            print(f"  - heart_risk: {report.get('heart_risk')}")
            print(f"  - diabetes_risk: {report.get('diabetes_risk')}")
            print(f"  - overall_risk: {report.get('overall_risk')} (type: {type(report.get('overall_risk')).__name__})")
            print(f"  - confidence: {report.get('confidence')}")
    
    print("\n" + "="*70)
    print("✅ ALL TESTS PASSED!")
    print("="*70 + "\n")
    return True

if __name__ == '__main__':
    try:
        success = test_full_flow()
        exit(0 if success else 1)
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
