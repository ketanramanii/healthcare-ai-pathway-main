import requests
import time

time.sleep(1)

# Test testupload endpoint
r = requests.get('http://127.0.0.1:5000/testupload')
print(f'Status: {r.status_code}')
ct = r.headers.get('content-type')
print(f'Content-Type: {ct}')
print(f'Body preview: {r.text[:300]}')

# Also test with a simple health endpoint for comparison
r2 = requests.get('http://127.0.0.1:5000/health')
print(f'\n/health Status: {r2.status_code}')
print(f'/health Content-Type: {r2.headers.get("content-type")}')
