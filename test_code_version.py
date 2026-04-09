import sys
sys.path.insert(0, r'c:\Users\Anas Inamdar\healthcare-ai-pathway-main\backend')

from app import app

code_check_val = "test-value-4921"

# Get function code to check if it's the current version
import inspect
src = inspect.getsource(app.view_functions.get('test_upload'))
print("Local test_upload function source:")
print(src[:150])

print("\nNow testing HTTP server...")
import requests
import time
time.sleep(1)

try:
    r = requests.get('http://127.0.0.1:5000/verify-server-fresh')
    print(f"HTTP /verify-server-fresh response status: {r.status_code}")
    print(f"Response: {r.text[:100]}")
except Exception as e:
    print(f"Error: {e}")

# Now let's check with te test client
print("\nTest client response:")
with app.test_client() as client:
    r = client.get('/verify-server-fresh')
    print(f"Status: {r.status_code}")
    print(f"Response: {r.get_json()}")
