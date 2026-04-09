"""
Quick test of the parse-report endpoint
"""
import requests
import time
import os

# Give server time to start
time.sleep(2)

print("Testing /api/parse-report endpoint...\n")

# Test 1: Server connectivity
try:
    response = requests.get('http://127.0.0.1:5000/health', timeout=5)
    print(f"✅ Server is running (status: {response.status_code})")
except Exception as e:
    print(f"❌ Server not responding: {e}")
    exit(1)

# Test 2: File upload
print("\nTesting file upload...")

# Create a test file
test_file_path = 'test_upload.txt'
with open(test_file_path, 'w') as f:
    f.write("""
MEDICAL REPORT
Date: 2024-01-15

Blood Pressure: 135/85 mmHg
Fasting Glucose: 120 mg/dL
HbA1c: 6.5%
Total Cholesterol: 200 mg/dL
LDL Cholesterol: 130 mg/dL
HDL Cholesterol: 40 mg/dL
Triglycerides: 150 mg/dL
BMI: 27.0
""")

try:
    with open(test_file_path, 'rb') as f:
        files = {'file': f}
        response = requests.post(
            'http://127.0.0.1:5000/api/parse-report',
            files=files,
            timeout=10
        )
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Success! Extracted {len([k for k in data.get('metrics', {}) if k != 'extracted_text_preview'])} metrics:")
        for key, value in data.get('metrics', {}).items():
            if key != 'extracted_text_preview':
                print(f"  • {key}: {value}")
    else:
        print(f"Response: {response.text[:300]}")
        
except requests.exceptions.ConnectionError:
    print("❌ Could not connect to backend. Make sure it's running on port 5000")
except Exception as e:
    print(f"❌ Error: {e}")
    
finally:
    if os.path.exists(test_file_path):
        os.remove(test_file_path)
        print("\n✅ Test complete!")
