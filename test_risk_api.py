#!/usr/bin/env python
"""Test risk score API and chart data"""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent / 'backend'))

from app import app, _build_raw_chart_series
from storage import get_report_storage

def test_chart_data():
    with app.app_context():
        storage = get_report_storage()
        
        # Get reports for user
        user_id = 'user_1775764564097_q760wi'
        reports = storage.get_reports_by_user_id(user_id)
        
        print(f"\n{'='*80}")
        print("RISK SCORE GRAPH DEBUG")
        print(f"{'='*80}")
        print(f"\nTotal reports for user: {len(reports)}")
        
        # Show raw data
        print(f"\n{'─'*80}")
        print("RAW DATABASE VALUES (first 5):")
        print(f"{'─'*80}")
        for i, report in enumerate(reports[:5], 1):
            risk = report.get('risk_score')
            glucose = report.get('user_glucose')
            bp = report.get('user_bp')
            bmi = report.get('user_bmi')
            date = report.get('created_at')
            print(f"{i}. Risk: {risk:>6} | Glucose: {glucose:>6} | BP: {bp:>8} | BMI: {bmi:>5} | Date: {date}")
        
        # Show converted data
        print(f"\n{'─'*80}")
        print("CONVERTED CHART DATA (0-100 scale):")
        print(f"{'─'*80}")
        chart_data = _build_raw_chart_series(reports)
        
        risk_scores = chart_data['risk_scores']
        glucose = chart_data['glucose']
        bp = chart_data['bp_systolic']
        bmi = chart_data['bmi']
        
        print(f"\nRisk Scores (0-100): {risk_scores}")
        print(f"Glucose (50-200):    {glucose}")
        print(f"BP Systolic (80-200): {bp}")
        print(f"BMI (10-50):         {bmi}")
        
        # Calculate variance
        print(f"\n{'─'*80}")
        print("DATA VARIANCE ANALYSIS:")
        print(f"{'─'*80}")
        
        risk_clean = [r for r in risk_scores if r is not None]
        glucose_clean = [g for g in glucose if g is not None]
        bp_clean = [b for b in bp if b is not None]
        bmi_clean = [b for b in bmi if b is not None]
        
        def calc_range(values):
            if not values:
                return 0, 0, 0
            return min(values), max(values), max(values) - min(values)
        
        if risk_clean:
            rmin, rmax, rrange = calc_range(risk_clean)
            print(f"\nRisk Scores:")
            print(f"  Min: {rmin:.2f}, Max: {rmax:.2f}, Range: {rrange:.2f}")
            print(f"  Values: {[f'{v:.2f}' for v in risk_clean]}")
        else:
            print(f"\nRisk Scores: NO DATA")
            
        if glucose_clean:
            gmin, gmax, grange = calc_range(glucose_clean)
            print(f"\nGlucose:")
            print(f"  Min: {gmin:.2f}, Max: {gmax:.2f}, Range: {grange:.2f}")
            print(f"  Values: {[f'{v:.2f}' for v in glucose_clean]}")
        else:
            print(f"\nGlucose: NO DATA")
            
        if bp_clean:
            bmin, bmax, brange = calc_range(bp_clean)
            print(f"\nBP Systolic:")
            print(f"  Min: {bmin:.2f}, Max: {bmax:.2f}, Range: {brange:.2f}")
            print(f"  Values: {[f'{v:.2f}' for v in bp_clean]}")
        else:
            print(f"\nBP Systolic: NO DATA")
            
        if bmi_clean:
            bmin, bmax, brange = calc_range(bmi_clean)
            print(f"\nBMI:")
            print(f"  Min: {bmin:.2f}, Max: {bmax:.2f}, Range: {brange:.2f}")
            print(f"  Values: {[f'{v:.2f}' for v in bmi_clean]}")
        else:
            print(f"\nBMI: NO DATA")
        
        print(f"\n{'='*80}\n")

if __name__ == '__main__':
    test_chart_data()
