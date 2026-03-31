import urllib.request
import json
import subprocess
import sys
import time

# Start server
proc = subprocess.Popen(
    [sys.executable, 'backend/app.py'],
    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    cwd=r'C:\Users\ketan\Downloads\healthcare-ai-pathway-main'
)
time.sleep(3)

url = 'http://127.0.0.1:5000/predict'
payload = {
    'model': 'diabetes',
    'inputs': {
        'Glucose': 189,
        'BMI': 37.3,
        'Age': 52,
        'Pregnancies': 7
    },
    'user_name': 'TestHighRisk'
}

print("Sending:", json.dumps(payload, indent=2))
try:
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=5) as resp:
        result = json.loads(resp.read().decode('utf-8'))
        print("Full API response:")
        print(json.dumps(result, indent=2))
        proba = result.get('probabilities')
        if proba:
            prob_positive = proba[0][1]
            print(f"\nPositive class probability: {prob_positive:.4f} ({prob_positive*100:.1f}%)")
            if prob_positive >= 0.65:
                print("=> SHOULD show: HIGH RISK")
            elif prob_positive >= 0.35:
                print("=> SHOULD show: MODERATE RISK")
            else:
                print("=> SHOULD show: LOW RISK")
except Exception as e:
    print("Error:", e)

proc.terminate()
proc.wait()
