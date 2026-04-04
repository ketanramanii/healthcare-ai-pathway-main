"""
Simple test to validate the API endpoint is reachable
"""
import requests
import os

# Create test report
test_file = 'test_sample_report.txt'
report_text = """
MEDICAL REPORT - SAMPLE
Date: January 2024

VITAL SIGNS:
Blood Pressure: 135/85 mmHg
Pulse: 72 bpm

LAB RESULTS:
Fasting Glucose: 120 mg/dL
HbA1c: 6.5%
Total Cholesterol: 200 mg/dL
LDL Cholesterol: 130 mg/dL
HDL Cholesterol: 40 mg/dL
Triglycerides: 150 mg/dL

PHYSICAL MEASUREMENTS:
BMI: 27.0
Weight: 80 kg
Height: 172 cm
"""

with open(test_file, 'w') as f:
    f.write(report_text)

print(f"✅ Created test file: {test_file}")

# Test the endpoint
url = 'http://127.0.0.1:5000/api/parse-report'

try:
    with open(test_file, 'rb') as f:
        files = {'file': f}
        print(f"\n🔗 Sending POST request to: {url}")
        response = requests.post(url, files=files, timeout=5)
    
    print(f"📊 Status Code: {response.status_code}")
    print(f"📦 Response Content:\n{response.text[:500]}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\n✅ Success! Extracted metrics:")
        for key, value in data.get('metrics', {}).items():
            if key != 'extracted_text_preview':
                print(f"  • {key}: {value}")
    else:
        print(f"\n❌ Error: Status {response.status_code}")
        
except Exception as e:
    print(f"❌ Error: {str(e)}")

finally:
    if os.path.exists(test_file):
        os.remove(test_file)
        print(f"\n✅ Cleaned up test file")
