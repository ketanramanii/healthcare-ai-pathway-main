import sys
sys.path.insert(0, r'c:\Users\Anas Inamdar\healthcare-ai-pathway-main\backend')

from app import app

print("Testing routes with Flask test client:")
with app.test_client() as client:
    endpoints_to_test = [
        ('/health', 'GET'),
        ('/dashboard', 'GET'),
        ('/testupload', 'GET'),
        ('/verify-server-fresh', 'GET'),
        ('/api/parse-report', 'GET'),
        ('/api/health-risk', 'GET'),
    ]
    
    for endpoint, method in endpoints_to_test:
        if method == 'GET':
            resp = client.get(endpoint)
        else:
            resp = client.post(endpoint)
        print(f"{method:4} {endpoint:30} -> {resp.status_code}")

print("\n" + "="*60)
print("Testing with HTTP requests to http://127.0.0.1:5000:")
import requests
import time
time.sleep(1)

for endpoint, method in endpoints_to_test:
    try:
        if method == 'GET':
            resp = requests.get(f'http://127.0.0.1:5000{endpoint}', timeout=2)
        else:
            resp = requests.post(f'http://127.0.0.1:5000{endpoint}', timeout=2)
        print(f"{method:4} {endpoint:30} -> {resp.status_code}")
    except Exception as e:
        print(f"{method:4} {endpoint:30} -> ERROR: {e}")
