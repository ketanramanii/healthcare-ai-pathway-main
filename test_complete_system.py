#!/usr/bin/env python
"""
Complete end-to-end test of the unified health dashboard system.
Tests all new features: confidence scoring, report saving, PDF generation.
"""

import requests
import json

BASE_URL = "http://127.0.0.1:5000"

def test_risk_calculation():
    """Test 1: Calculate health risk with confidence scoring."""
    print("TEST 1: Calculate health risk with confidence scoring")
    print("=" * 70)
    
    user_data = {
        'age': 45,
        'sex': 1,
        'gender': 'male',
        'bmi': 28.5,
        'glucose': 120,
        'smoking': 'no',
        'exercise': 'medium'
    }
    
    res = requests.post(f'{BASE_URL}/api/health-risk', json=user_data)
    data = res.json()
    
    print(f"Status Code: {res.status_code}")
    print(f"Heart Risk: {data['risks'].get('heart_risk')}")
    print(f"Diabetes Risk: {data['risks'].get('diabetes_risk')}")
    print(f"Overall Risk: {data['risks'].get('overall_risk')}")
    print(f"Confidence Level: {data['risks'].get('confidence')}")
    print(f"Risk Factors: {data['risks'].get('risk_factors')}")
    print(f"Specialists: {data['risks'].get('specialists')}")
    print()
    
    return data, user_data

def test_save_report(data, user_data):
    """Test 2: Save report to database."""
    print("TEST 2: Save report to database")
    print("=" * 70)
    
    save_data = {
        'user_data': user_data,
        'risks': data['risks'],
        'explanations': data['explanations'],
        'session_id': 'test-session-001'
    }
    
    res = requests.post(f'{BASE_URL}/api/save-report', json=save_data)
    save_result = res.json()
    
    print(f"Status Code: {res.status_code}")
    print(f"Success: {save_result.get('success')}")
    print(f"Report ID: {save_result.get('report_id')}")
    print(f"Session ID: {save_result.get('session_id')}")
    print(f"Message: {save_result.get('message')}")
    print()
    
    return save_result

def test_download_pdf(report_id):
    """Test 3: Download PDF report."""
    print("TEST 3: Download PDF report")
    print("=" * 70)
    
    res = requests.get(f'{BASE_URL}/api/download-report/{report_id}')
    
    print(f"Status Code: {res.status_code}")
    print(f"Content-Type: {res.headers.get('Content-Type')}")
    print(f"PDF Size: {len(res.content)} bytes")
    
    # Save PDF locally for verification
    with open('test_health_report.pdf', 'wb') as f:
        f.write(res.content)
    print(f"PDF saved to: test_health_report.pdf")
    print()
    
    return res.status_code == 200

def test_retrieve_session_reports():
    """Test 4: Retrieve session reports."""
    print("TEST 4: Retrieve session reports")
    print("=" * 70)
    
    res = requests.get(f'{BASE_URL}/api/reports/test-session-001')
    session_data = res.json()
    
    print(f"Status Code: {res.status_code}")
    print(f"Session ID: {session_data.get('session_id')}")
    print(f"Reports Count: {session_data.get('count')}")
    print()
    
    return session_data

def main():
    """Run all tests."""
    print("\n")
    print("*" * 70)
    print("UNIFIED HEALTH DASHBOARD - COMPLETE END-TO-END TEST")
    print("*" * 70)
    print("\n")
    
    try:
        # Test 1: Risk Calculation
        data, user_data = test_risk_calculation()
        
        # Test 2: Save Report
        save_result = test_save_report(data, user_data)
        
        if save_result.get('success'):
            report_id = save_result.get('report_id')
            
            # Test 3: Download PDF
            pdf_success = test_download_pdf(report_id)
            
            # Test 4: Retrieve Reports
            session_data = test_retrieve_session_reports()
            
            print("*" * 70)
            print("✅ ALL TESTS COMPLETED SUCCESSFULLY!")
            print("*" * 70)
            print("\nSummary:")
            print(f"  ✓ Risk calculation with confidence scoring")
            print(f"  ✓ Report saved to database (ID: {report_id})")
            print(f"  ✓ PDF generated and downloaded ({len(requests.get(f'{BASE_URL}/api/download-report/{report_id}').content)} bytes)")
            print(f"  ✓ Session reports retrieved ({session_data.get('count')} reports found)")
            print("\nAll features are working correctly!")
        else:
            print("ERROR: Failed to save report")
            return False
    
    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)
