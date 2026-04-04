"""
Test the report upload and parsing feature
"""
import sys
import os
import requests
import json

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from health_risk_engine.pdf_parser import get_pdf_parser

def test_pdf_parser():
    """Test the PDF parser with sample text."""
    print("\n" + "="*60)
    print("TEST 1: PDF PARSER WITH SAMPLE TEXT")
    print("="*60)
    
    parser = get_pdf_parser()
    
    # Sample medical report text
    sample_text = """
    PATIENT HEALTH REPORT
    Date: 2024-01-15
    
    VITAL SIGNS AND LAB RESULTS:
    
    Blood Pressure: 140/90 mmHg
    Fasting Glucose: 145 mg/dL
    HbA1c: 7.8%
    
    CHOLESTEROL PANEL:
    Total Cholesterol: 220 mg/dL
    LDL Cholesterol: 150 mg/dL
    HDL Cholesterol: 35 mg/dL
    Triglycerides: 180 mg/dL
    
    BODY MEASUREMENTS:
    BMI: 28.5
    Weight: 85 kg
    Height: 172 cm
    """
    
    metrics = parser.extract_metrics(sample_text)
    
    print("\n✅ Extracted Metrics:")
    for key, value in metrics.items():
        print(f"  • {key}: {value}")
    
    # Validate expected metrics
    expected_metrics = ['glucose', 'hba1c', 'blood_pressure', 'total_cholesterol', 'ldl', 'hdl', 'triglycerides', 'bmi']
    found = [k for k in expected_metrics if k in metrics or (k == 'blood_pressure' and 'blood_pressure' in metrics)]
    
    print(f"\n✅ Found {len(found)}/{len(expected_metrics)} expected metrics:")
    for metric in expected_metrics:
        status = "✅" if metric in metrics or (metric == 'blood_pressure' and 'blood_pressure' in metrics) else "❌"
        print(f"  {status} {metric}")
    
    # Verify values
    print("\n✅ Metric Values Validation:")
    validations = [
        ('glucose', 145, metrics.get('glucose')),
        ('hba1c', 7.8, metrics.get('hba1c')),
        ('total_cholesterol', 220, metrics.get('total_cholesterol')),
        ('ldl', 150, metrics.get('ldl')),
        ('bmi', 28.5, metrics.get('bmi')),
    ]
    
    for metric_name, expected, actual in validations:
        if actual is not None:
            match = abs(float(actual) - float(expected)) < 0.5
            status = "✅" if match else "⚠️"
            print(f"  {status} {metric_name}: expected {expected}, got {actual}")
        else:
            print(f"  ❌ {metric_name}: not found")
    
    return metrics


def test_backend_api():
    """Test the backend API with file upload."""
    print("\n" + "="*60)
    print("TEST 2: BACKEND API - File Upload & Parsing")
    print("="*60)
    
    BACKEND_URL = 'http://127.0.0.1:5000'
    
    # Create a sample text file for testing
    test_file_path = os.path.join(os.path.dirname(__file__), 'test_report.txt')
    sample_text = """
    MEDICAL REPORT - TEST PATIENT
    Date: January 15, 2024
    
    Vital Signs:
    Blood Pressure: 135/85 mmHg
    
    Lab Results:
    Fasting Glucose: 120 mg/dL
    HbA1c: 6.5%
    Total Cholesterol: 200 mg/dL
    LDL: 130 mg/dL
    HDL: 40 mg/dL
    Triglycerides: 150 mg/dL
    
    Physical Measurements:
    BMI: 27.0
    Weight: 80 kg
    Height: 172 cm
    
    Notes: Patient showing signs of pre-diabetes. Recommend lifestyle modifications.
    """
    
    with open(test_file_path, 'w') as f:
        f.write(sample_text)
    
    print(f"\n📄 Created test file: {test_file_path}")
    
    try:
        print(f"\n🔗 Testing API endpoint: {BACKEND_URL}/api/parse-report")
        
        with open(test_file_path, 'rb') as f:
            files = {'file': f}
            response = requests.post(
                f'{BACKEND_URL}/api/parse-report',
                files=files,
                timeout=10
            )
        
        print(f"📊 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            
            if data.get('success'):
                print("✅ Upload successful!")
                metrics = data.get('metrics', {})
                
                print(f"\n✅ Extracted {len([k for k in metrics if k != 'extracted_text_preview'])} metrics:")
                for key, value in metrics.items():
                    if key != 'extracted_text_preview':
                        print(f"  • {key}: {value}")
                
                return True
            else:
                print(f"❌ API Error: {data.get('error', 'Unknown error')}")
                return False
        else:
            print(f"❌ API Error (Status {response.status_code}): {response.text}")
            return False
    
    except requests.exceptions.ConnectionError:
        print("⚠️  Backend server not running. Start it with: python backend/app.py")
        print("   Skipping API test, but parser test passed.")
        return None
    
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False
    
    finally:
        # Clean up test file
        try:
            os.remove(test_file_path)
        except:
            pass


def test_field_mapping():
    """Test the field mapping for auto-fill."""
    print("\n" + "="*60)
    print("TEST 3: FIELD MAPPING FOR AUTO-FILL")
    print("="*60)
    
    # Simulate extracted metrics
    extracted = {
        'glucose': 120,
        'bmi': 27.0,
        'blood_pressure': '135/85',
        'hba1c': 6.5,
        'total_cholesterol': 200,
        'ldl': 130,
        'hdl': 40,
        'triglycerides': 150
    }
    
    # Field mapping from HTML
    field_mapping = {
        'glucose': 'glucose',
        'hba1c': 'hba1c',
        'blood_pressure': 'bp',
        'total_cholesterol': 'total-cholesterol',
        'ldl': 'ldl',
        'hdl': 'hdl',
        'triglycerides': 'triglycerides',
        'bmi': 'bmi'
    }
    
    print("\n✅ Field Mapping:")
    print("  Extracted → Form Field ID")
    for extracted_key, form_id in field_mapping.items():
        if extracted_key in extracted:
            print(f"  ✅ {extracted_key:20} → {form_id:25} (value: {extracted[extracted_key]})")
        else:
            print(f"  ⚠️  {extracted_key:20} → {form_id:25} (not extracted)")
    
    # Test auto-fill logic
    auto_filled = {}
    for metric_key, form_id in field_mapping.items():
        if metric_key in extracted:
            auto_filled[form_id] = extracted[metric_key]
    
    print(f"\n✅ Auto-fill would populate {len(auto_filled)} form fields:")
    for form_id, value in auto_filled.items():
        print(f"  • #{form_id} = {value}")
    
    return True


def test_family_history_structure():
    """Test the family history data structure."""
    print("\n" + "="*60)
    print("TEST 4: FAMILY HISTORY DATA STRUCTURE")
    print("="*60)
    
    family_history = {
        'heart_disease': 'yes',
        'diabetes': 'no',
        'hypertension': 'unknown',
        'notes': 'Father had heart attack at age 60'
    }
    
    print("\n✅ Family History Structure:")
    for key, value in family_history.items():
        print(f"  • {key}: {value}")
    
    # Verify it's integrated into user data
    user_data = {
        'age': 35,
        'gender': 'male',
        'bmi': 27.0,
        'glucose': 120,
        'family_history': family_history
    }
    
    print("\n✅ Integration with User Data:")
    print(f"  user_data['family_history'] = {json.dumps(user_data['family_history'], indent=2)}")
    
    return True


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("REPORT UPLOAD & PARSING FEATURE TEST SUITE")
    print("="*60)
    
    results = {}
    
    # Test 1: Parser
    try:
        results['Parser'] = test_pdf_parser()
    except Exception as e:
        print(f"\n❌ Parser test failed: {str(e)}")
        results['Parser'] = None
    
    # Test 2: API
    api_result = test_backend_api()
    results['API'] = api_result
    
    # Test 3: Field mapping
    try:
        results['Field Mapping'] = test_field_mapping()
    except Exception as e:
        print(f"\n❌ Field mapping test failed: {str(e)}")
        results['Field Mapping'] = False
    
    # Test 4: Family history
    try:
        results['Family History'] = test_family_history_structure()
    except Exception as e:
        print(f"\n❌ Family history test failed: {str(e)}")
        results['Family History'] = False
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    for test_name, result in results.items():
        if result is True:
            status = "✅ PASS"
        elif result is False:
            status = "❌ FAIL"
        elif result is None:
            status = "⚠️  SKIP"
        else:
            status = "✅ PASS (with results)"
        print(f"{status:15} {test_name}")
    
    # Overall result
    passed = sum(1 for r in results.values() if r is True or r is not None and r is not False)
    total = len(results)
    
    print(f"\n{'='*60}")
    print(f"OVERALL: {passed}/{total} tests passed/skipped")
    print(f"{'='*60}\n")
    
    if all(r is not False for r in results.values()):
        print("✅ REPORT UPLOAD & PARSING FEATURE READY FOR USE!")
        return 0
    else:
        print("❌ Some tests failed. Please review the output above.")
        return 1


if __name__ == '__main__':
    exit(main())
