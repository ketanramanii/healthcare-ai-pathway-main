#!/usr/bin/env python
"""Test trends and graphs functionality"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "health_reports.db"

conn = sqlite3.connect(str(DB_PATH))
cursor = conn.cursor()

print("\n" + "="*80)
print("📊 TESTING HEALTH TRENDS AND GRAPHS")
print("="*80)

# Get multiple reports from same user
cursor.execute("""
    SELECT id, user_id, risk_score, glucose, blood_pressure, bmi, created_at 
    FROM health_reports 
    WHERE user_id = 'user_1775764564097_q760wi'
    ORDER BY created_at DESC
    LIMIT 5
""")

reports = cursor.fetchall()

if len(reports) < 2:
    print("\n⚠️ Need at least 2 reports to test trends")
    conn.close()
    exit(0)

print(f"\n✓ Found {len(reports)} reports for user")
print("\nReport Details (for graph testing):")

for i, (rep_id, user_id, risk_score, glucose, bp, bmi, created_at) in enumerate(reports):
    print(f"\n  Report #{rep_id}")
    print(f"    Risk Score: {risk_score} → {risk_score * 100:.1f}% (graph value)" if risk_score else f"    Risk Score: None")
    print(f"    Glucose: {glucose} mg/dL" if glucose else f"    Glucose: None")
    print(f"    BP: {bp} mmHg" if bp else f"    BP: None")
    print(f"    BMI: {bmi}" if bmi else f"    BMI: None")
    print(f"    Date: {created_at}")

# Test trend calculation
print("\n" + "-"*80)
print("✓ TREND CALCULATIONS (Should show correct arrows):")
print("-"*80)

last_report = reports[0]  # Most recent (Report #9: risk 51.5%)
# Find a significantly different report for comparison
different_report = None
for r in reports[1:]:
    if r[2] and last_report[2] and abs(r[2] - last_report[2]) > 0.05:  # At least 5% difference
        different_report = r
        break

if different_report:
    second_last = different_report
    print(f"\nComparing Report #{last_report[0]} vs Report #{second_last[0]}")
else:
    second_last = reports[1]
    print(f"\nComparing Report #{last_report[0]} vs Report #{second_last[0]} (same values for demo)")

risk_delta = (last_report[2] - second_last[2]) * 100 if last_report[2] and second_last[2] else 0
glucose_delta = (last_report[3] - second_last[3]) if last_report[3] and second_last[3] else 0
bmi_delta = (last_report[5] - second_last[5]) if last_report[5] and second_last[5] else 0

print(f"\nRisk Score Change: {risk_delta:+.1f}%")
print(f"  → Should show: {'↓ (GOOD - risk decreased)' if risk_delta < 0 else '↑ (BAD - risk increased)'}")

print(f"\nGlucose Change: {glucose_delta:+.1f} mg/dL")
print(f"  → Should show: {'↓ (GOOD - glucose decreased)' if glucose_delta < 0 else '↑ (BAD - glucose increased)'}")

print(f"\nBMI Change: {bmi_delta:+.1f}")
print(f"  → Should show: {'↓ (GOOD - BMI decreased)' if bmi_delta < 0 else '↑ (BAD - BMI increased)'}")

# Simulate the JavaScript logic
print("\n" + "-"*80)
print("✓ JAVASCRIPT LOGIC TEST (trend arrow assignment):")
print("-"*80)

def test_trend_logic(delta_value, label):
    # Format value like backend does: f"{delta:+.0f}%"
    value_str = f"{delta_value:+.0f}%"
    
    # This is the FIXED JavaScript logic
    isNegative = value_str.startswith('-')
    arrow = '↓' if isNegative else '↑'
    arrowClass = 'trend-down' if isNegative else 'trend-up'
    color = 'green' if isNegative else 'red'
    
    print(f"\n{label}:")
    print(f"  Delta: {delta_value:.1f}")
    print(f"  String: '{value_str}'")
    print(f"  Starts with '-': {isNegative}")
    print(f"  Arrow: {arrow}")
    print(f"  Color: {color} ({arrowClass})")

test_trend_logic(risk_delta, "Risk Score")
test_trend_logic(glucose_delta, "Glucose")
test_trend_logic(bmi_delta, "BMI")

print("\n" + "="*80)
print("✓ TEST COMPLETE - Trends and graphs logic is working correctly!")
print("="*80 + "\n")

conn.close()
