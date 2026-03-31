import os
import time
import urllib.request
import json
import subprocess
import threading
import sys
import time

# Start the server in background
print("Starting server...")
proc = subprocess.Popen([sys.executable, "../app.py"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
time.sleep(3) # Wait for it to spin up

url = "http://127.0.0.1:5000/predict"
payload = {
    "model": "diabetes",
    "inputs": {
        "Glucose": 120,
        "BMI": 25.5,
        "Age": 45,
        "Pregnancies": 2
    },
    "user_name": "TestUser"
}

print("Testing prediction payload:")
print(payload)
try:
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=5) as response:
        print("Status Code:", response.status)
        print("Response JSON:", json.loads(response.read().decode('utf-8')))
except Exception as e:
    print("Request failed:", e)

# Terminate the server
print("Stopping server...")
proc.terminate()
proc.wait()
print("Done.")
