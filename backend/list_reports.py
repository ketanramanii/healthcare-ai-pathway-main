#!/usr/bin/env python
"""Quick view of all health reports - no user input needed"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "health_reports.db"

conn = sqlite3.connect(str(DB_PATH))
cursor = conn.cursor()

print("\n" + "="*90)
print("📊 ALL SAVED HEALTH REPORTS")
print("="*90)

cursor.execute("""
    SELECT id, user_id, user_age, user_gender, heart_risk, diabetes_risk, 
           overall_risk, risk_score, created_at 
    FROM health_reports 
    ORDER BY created_at DESC
""")

reports = cursor.fetchall()
print(f"\n📈 Total Reports: {len(reports)}\n")

if not reports:
    print("No reports found yet. Submit a prediction to save your first report!")
else:
    for report in reports:
        report_id, user_id, age, gender, heart, diabetes, risk_level, risk_score, created = report
        print(f"┌─ Report #{report_id}")
        print(f"│  User ID: {user_id}")
        print(f"│  Age: {age} | Gender: {gender}")
        print(f"│  Heart Disease Risk: {heart:.1f}%" if heart else f"│  Heart Disease Risk: N/A")
        print(f"│  Diabetes Risk: {diabetes:.1f}%" if diabetes else f"│  Diabetes Risk: N/A")
        print(f"│  Overall Risk Level: {risk_level}")
        print(f"│  Risk Score: {risk_score if risk_score else 'N/A'}")
        print(f"│  Created: {created}")
        print(f"└" + "─"*80 + "\n")

conn.close()
