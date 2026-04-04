"""
List all Flask routes in the running server
"""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Import and check routes
from app import app

print("\nAll registered routes:")
print("="*60)
for rule in app.url_map.iter_rules():
    if 'parse' in rule.rule.lower() or 'api' in rule.rule.lower():
        print(f"{rule.rule:50} {rule.methods}")
print("="*60)
