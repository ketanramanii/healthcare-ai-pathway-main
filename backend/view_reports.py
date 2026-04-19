#!/usr/bin/env python
"""View your saved health reports from the database"""

import sqlite3
import json
from pathlib import Path

DB_PATH = Path(__file__).parent / "health_reports.db"

def view_all_reports():
    """View all reports"""
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, user_id, user_age, user_gender, heart_risk, diabetes_risk, 
               overall_risk, risk_score, created_at 
        FROM health_reports 
        ORDER BY created_at DESC
    """)
    
    reports = cursor.fetchall()
    
    print("\n" + "="*80)
    print("📊 ALL HEALTH REPORTS")
    print("="*80)
    print(f"Total Reports: {len(reports)}\n")
    
    if not reports:
        print("No reports found yet.")
        conn.close()
        return
    
    for report in reports:
        report_id, user_id, age, gender, heart, diabetes, risk_level, risk_score, created = report
        print(f"Report ID: {report_id}")
        print(f"  User: {user_id}")
        print(f"  Age: {age} | Gender: {gender}")
        print(f"  Heart Disease Risk: {heart}%")
        print(f"  Diabetes Risk: {diabetes}%")
        print(f"  Overall Risk: {risk_level}")
        print(f"  Risk Score: {risk_score}")
        print(f"  Created: {created}")
        print()
    
    conn.close()

def view_report_details(report_id):
    """View detailed report information"""
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM health_reports WHERE id=?", (report_id,))
    report = cursor.fetchone()
    
    if not report:
        print(f"❌ Report {report_id} not found")
        conn.close()
        return
    
    # Get column names
    cursor.execute("PRAGMA table_info(health_reports)")
    columns = [col[1] for col in cursor.fetchall()]
    
    print("\n" + "="*80)
    print(f"📋 REPORT DETAILS - ID: {report_id}")
    print("="*80)
    
    for col, val in zip(columns, report):
        if col == 'raw_input' and val:
            try:
                data = json.loads(val)
                print(f"{col}:")
                for k, v in data.items():
                    print(f"  - {k}: {v}")
            except:
                print(f"{col}: {val}")
        elif col == 'risk_factors' and val:
            try:
                data = json.loads(val)
                print(f"{col}:")
                for k, v in data.items():
                    print(f"  - {k}: {v}")
            except:
                print(f"{col}: {val}")
        else:
            print(f"{col}: {val}")
    
    conn.close()

def view_uploads():
    """View uploaded documents"""
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT id, user_id, filename, file_type, extraction_status, created_at 
            FROM document_uploads 
            ORDER BY created_at DESC
        """)
        
        uploads = cursor.fetchall()
        
        print("\n" + "="*80)
        print("📄 UPLOADED DOCUMENTS")
        print("="*80)
        print(f"Total Uploads: {len(uploads)}\n")
        
        if not uploads:
            print("No uploads found yet.")
        else:
            for upload in uploads:
                upload_id, user_id, filename, file_type, status, created = upload
                print(f"Upload ID: {upload_id}")
                print(f"  File: {filename} ({file_type})")
                print(f"  User: {user_id}")
                print(f"  Status: {status}")
                print(f"  Created: {created}")
                print()
    except Exception as e:
        print(f"Note: document_uploads table may not exist yet. Error: {e}")
    
    conn.close()

def main():
    print("\n🔍 HEALTHCARE REPORTS VIEWER")
    
    # Check if database exists
    if not DB_PATH.exists():
        print(f"❌ Database not found at {DB_PATH}")
        return
    
    print(f"✅ Database found at: {DB_PATH}")
    
    while True:
        print("\n" + "-"*80)
        print("Options:")
        print("  1. View all reports")
        print("  2. View specific report details")
        print("  3. View uploaded documents")
        print("  4. Exit")
        print("-"*80)
        
        choice = input("Select option (1-4): ").strip()
        
        if choice == "1":
            view_all_reports()
        elif choice == "2":
            try:
                report_id = int(input("Enter report ID: "))
                view_report_details(report_id)
            except ValueError:
                print("❌ Invalid ID format")
        elif choice == "3":
            view_uploads()
        elif choice == "4":
            print("Goodbye!")
            break
        else:
            print("❌ Invalid option")

if __name__ == "__main__":
    main()
