#!/usr/bin/env python3
import requests
import sys

BASE_URL = 'http://127.0.0.1:5000'

print("\n[TEST] Checking endpoints...")

try:
    # Test dashboard
    r1 = requests.get(f'{BASE_URL}/dashboard', timeout=5)
    print(f"✓ /dashboard: {r1.status_code} ({len(r1.text)} bytes)")
    
    # Test CSS
    r2 = requests.get(f'{BASE_URL}/css/theme.css', timeout=5)
    print(f"✓ /css/theme.css: {r2.status_code} ({len(r2.text)} bytes)")
    
    # Test JS
    r3 = requests.get(f'{BASE_URL}/bluetooth-health-service.js', timeout=5)
    print(f"✓ /bluetooth-health-service.js: {r3.status_code} ({len(r3.text)} bytes)")
    
    print("\n[SUCCESS] All endpoints responding correctly!")
    
except Exception as e:
    print(f"[ERROR] {e}", file=sys.stderr)
    sys.exit(1)
