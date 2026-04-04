import requests
import json

# Test the server
print("Testing server connectivity...")

# Test 1: Known endpoint
try:
    response = requests.get('http://127.0.0.1:5000/health', timeout=2)
    print(f"✅ Server responds to /health: {response.status_code}")
except Exception as e:
    print(f"❌ Server not accessible: {e}")
    exit(1)

# Test 2: Parse-report endpoint
print("\nTesting /api/parse-report endpoint...")
try:
    # Create test file
    with open('simple_test.txt', 'w') as f:
        f.write("Blood Pressure: 120/80\nGlucose: 100")
    
    with open('simple_test.txt', 'rb') as f:
        response = requests.post('http://127.0.0.1:5000/api/parse-report', files={'file': f})
    
    print(f"Status Code: {response.status_code}")
    print(f"Response Headers: {dict(response.headers)}")
    print(f"Response Text: {response.text[:300]}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\n✅ API Working! Extracted:")
        for k, v in data.get('metrics', {}).items():
            if k != 'extracted_text_preview':
                print(f"  {k}: {v}")
    else:
        print(f"❌ Unexpected status {response.status_code}")
        
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
finally:
    import os
    if os.path.exists('simple_test.txt'):
        os.remove('simple_test.txt')
