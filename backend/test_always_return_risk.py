#!/usr/bin/env python3
"""
Test script: Verify API ALWAYS returns numeric risk scores
Usage: python test_always_return_risk.py
"""

import requests
import json
import sys

BACKEND_URL = "http://localhost:5000"

def print_section(title):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}\n")

def test_minimal_input():
    """Test with only age - should still return numeric risks"""
    print_section("TEST 1: Minimal Input (Age Only)")
    
    data = {"age": 45}
    print(f"Request: {json.dumps(data)}\n")
    
    response = requests.post(f"{BACKEND_URL}/api/health-risk", json=data)
    
    if response.status_code != 200:
        print(f"❌ ERROR: {response.status_code}")
        print(response.text)
        return False
    
    result = response.json()
    
    # Verify numeric risks
    checks = [
        ("overall_risk is numeric", isinstance(result.get('overall_risk'), (int, float))),
        ("heart_risk is numeric", isinstance(result.get('risks', {}).get('heart_risk'), (int, float))),
        ("diabetes_risk is numeric", isinstance(result.get('risks', {}).get('diabetes_risk'), (int, float))),
        ("overall_risk is not null", result.get('overall_risk') is not None),
        ("overall_risk is not 'Unknown'", result.get('overall_risk') != 'Unknown'),
        ("confidence is 'LOW'", result.get('data_quality', {}).get('confidence') == 'LOW'),
        ("missing_features is list", isinstance(result.get('data_quality', {}).get('missing_features'), list)),
        ("note present for LOW confidence", 'note' in result),
    ]
    
    print("Results:")
    all_passed = True
    for check_name, passed in checks:
        status = "✅" if passed else "❌"
        print(f"  {status} {check_name}")
        if not passed:
            all_passed = False
    
    print(f"\nRisk Values:")
    print(f"  • overall_risk: {result.get('overall_risk')}")
    print(f"  • heart_risk: {result.get('risks', {}).get('heart_risk')}")
    print(f"  • diabetes_risk: {result.get('risks', {}).get('diabetes_risk')}")
    print(f"  • confidence: {result.get('data_quality', {}).get('confidence')}")
    
    if 'note' in result:
        print(f"  • note: {result['note']}")
    
    return all_passed

def test_partial_input():
    """Test with partial data"""
    print_section("TEST 2: Partial Input (Age + BMI + Glucose)")
    
    data = {
        "age": 35,
        "bmi": 30,
        "glucose": 115
    }
    print(f"Request: {json.dumps(data)}\n")
    
    response = requests.post(f"{BACKEND_URL}/api/health-risk", json=data)
    
    if response.status_code != 200:
        print(f"❌ ERROR: {response.status_code}")
        print(response.text)
        return False
    
    result = response.json()
    
    checks = [
        ("overall_risk is numeric", isinstance(result.get('overall_risk'), (int, float))),
        ("heart_risk is numeric", isinstance(result.get('risks', {}).get('heart_risk'), (int, float))),
        ("diabetes_risk is numeric", isinstance(result.get('risks', {}).get('diabetes_risk'), (int, float))),
        ("confidence is 'MEDIUM'", result.get('data_quality', {}).get('confidence') == 'MEDIUM'),
    ]
    
    print("Results:")
    all_passed = True
    for check_name, passed in checks:
        status = "✅" if passed else "❌"
        print(f"  {status} {check_name}")
        if not passed:
            all_passed = False
    
    print(f"\nRisk Values:")
    print(f"  • overall_risk: {result.get('overall_risk')}")
    print(f"  • confidence: {result.get('data_quality', {}).get('confidence')}")
    
    return all_passed

def test_complete_input():
    """Test with all required data"""
    print_section("TEST 3: Complete Input (All 13 Heart Features)")
    
    data = {
        "age": 45,
        "sex": 1,
        "cp": 3,
        "trestbps": 128,
        "chol": 215,
        "fbs": 0,
        "restecg": 2,
        "thalach": 130,
        "exang": 1,
        "oldpeak": 1.4,
        "slope": 1,
        "ca": 0,
        "thal": 3
    }
    print(f"Request: {len(data)} fields provided\n")
    
    response = requests.post(f"{BACKEND_URL}/api/health-risk", json=data)
    
    if response.status_code != 200:
        print(f"❌ ERROR: {response.status_code}")
        print(response.text)
        return False
    
    result = response.json()
    
    checks = [
        ("overall_risk is numeric", isinstance(result.get('overall_risk'), (int, float))),
        ("confidence is 'HIGH'", result.get('data_quality', {}).get('confidence') == 'HIGH'),
        ("missing_features is empty", len(result.get('data_quality', {}).get('missing_features', [])) == 0),
        ("note NOT present for HIGH confidence", 'note' not in result),
    ]
    
    print("Results:")
    all_passed = True
    for check_name, passed in checks:
        status = "✅" if passed else "❌"
        print(f"  {status} {check_name}")
        if not passed:
            all_passed = False
    
    print(f"\nRisk Values:")
    print(f"  • overall_risk: {result.get('overall_risk')}")
    print(f"  • confidence: {result.get('data_quality', {}).get('confidence')}")
    print(f"  • missing_features: {len(result.get('data_quality', {}).get('missing_features', []))} missing")
    
    return all_passed

def test_no_null_values():
    """Verify response contains no null values in risk fields"""
    print_section("TEST 4: No Null Values Check")
    
    data = {"age": 50}
    response = requests.post(f"{BACKEND_URL}/api/health-risk", json=data)
    
    if response.status_code != 200:
        print(f"❌ ERROR: {response.status_code}")
        return False
    
    result = response.json()
    result_json = json.dumps(result)
    
    checks = [
        ("Response doesn't contain null in 'overall_risk'", 
         '"overall_risk": null' not in result_json and result.get('overall_risk') is not None),
        ("Response doesn't contain 'Unknown'", 
         '"Unknown"' not in result_json and result.get('overall_risk') != 'Unknown'),
        ("Heart risk not null", result.get('risks', {}).get('heart_risk') is not None),
        ("Diabetes risk not null", result.get('risks', {}).get('diabetes_risk') is not None),
    ]
    
    print("Results:")
    all_passed = True
    for check_name, passed in checks:
        status = "✅" if passed else "❌"
        print(f"  {status} {check_name}")
        if not passed:
            all_passed = False
    
    return all_passed

def main():
    print("\n" + "=" * 60)
    print("  TESTING: API Always Returns Numeric Risk Scores")
    print("=" * 60)
    
    # Check if backend is running
    try:
        response = requests.get(f"{BACKEND_URL}/api/health-risk")
        print("\n✅ Backend is running on", BACKEND_URL)
    except Exception as e:
        print(f"\n❌ Cannot connect to backend at {BACKEND_URL}")
        print(f"   Error: {e}")
        print("\n   Make sure the Flask app is running:")
        print("   $ cd backend && python app.py")
        return False
    
    results = []
    
    # Run tests
    try:
        results.append(("Test 1: Minimal Input", test_minimal_input()))
        results.append(("Test 2: Partial Input", test_partial_input()))
        results.append(("Test 3: Complete Input", test_complete_input()))
        results.append(("Test 4: No Null Values", test_no_null_values()))
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Summary
    print_section("TEST SUMMARY")
    
    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {status}: {test_name}")
    
    all_passed = all(passed for _, passed in results)
    
    if all_passed:
        print("\n" + "🎉 " * 20)
        print("ALL TESTS PASSED!")
        print("✅ API ALWAYS returns numeric risk scores")
        print("✅ No more null or 'Unknown' values")
        print("✅ Confidence tracked separately")
        print("✅ Users understand data quality")
        print("🎉 " * 20 + "\n")
        return True
    else:
        print("\n❌ Some tests failed. Review output above.")
        return False

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
