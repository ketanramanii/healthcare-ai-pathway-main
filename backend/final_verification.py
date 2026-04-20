#!/usr/bin/env python
"""
FINAL VERIFICATION SCRIPT
Comprehensive check of all implemented fixes

Run this to verify that all data persistence fixes are working correctly.
"""

import sqlite3
import os
from datetime import datetime

def check_database():
    """Check database and schema"""
    print("\n" + "="*70)
    print("DATABASE VERIFICATION")
    print("="*70)
    
    db_path = "health_reports.db"
    
    if not os.path.exists(db_path):
        print(f"⚠️  Database not found at {db_path}")
        print("   Creating database...")
        from health_risk_engine.report_storage import get_report_storage
        get_report_storage()
        print("   ✓ Database created")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Check for critical tables
    critical_tables = ['health_reports', 'document_uploads']
    
    for table in critical_tables:
        cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}'")
        if cursor.fetchone():
            print(f"✓ Table exists: {table}")
        else:
            print(f"✗ Table MISSING: {table}")
    
    # Count records
    cursor.execute("SELECT COUNT(*) FROM health_reports")
    report_count = cursor.fetchone()[0]
    print(f"\n📊 Reports in database: {report_count}")
    
    cursor.execute("SELECT COUNT(*) FROM document_uploads")
    upload_count = cursor.fetchone()[0]
    print(f"📄 Uploads tracked: {upload_count}")
    
    conn.close()
    return True

def check_imports():
    """Check if all required imports work"""
    print("\n" + "="*70)
    print("IMPORT VERIFICATION")
    print("="*70)
    
    imports = [
        ("flask", "Flask"),
        ("health_risk_engine.report_storage", "ReportStorage"),
        ("health_risk_engine.engine", "HealthRiskEngine"),
    ]
    
    for module, name in imports:
        try:
            __import__(module)
            print(f"✓ {name} imports successfully")
        except ImportError as e:
            print(f"✗ Failed to import {name}: {e}")
            return False
    
    return True

def check_storage_methods():
    """Check if new storage methods exist"""
    print("\n" + "="*70)
    print("STORAGE METHODS VERIFICATION")
    print("="*70)
    
    from health_risk_engine.report_storage import ReportStorage
    
    methods = [
        'save_document_upload',
        'get_user_uploads',
        'link_upload_to_report',
    ]
    
    storage = ReportStorage()
    
    for method_name in methods:
        if hasattr(storage, method_name):
            print(f"✓ Method exists: {method_name}")
        else:
            print(f"✗ Method MISSING: {method_name}")
            return False
    
    return True

def check_schema():
    """Check document_uploads schema"""
    print("\n" + "="*70)
    print("SCHEMA VERIFICATION")
    print("="*70)
    
    conn = sqlite3.connect("health_reports.db")
    cursor = conn.cursor()
    
    # Check document_uploads columns
    cursor.execute("PRAGMA table_info(document_uploads)")
    columns = cursor.fetchall()
    
    expected_columns = [
        'id', 'user_id', 'filename', 'file_type',
        'extracted_metrics', 'report_id', 'extraction_status',
        'error_message', 'created_at'
    ]
    
    actual_columns = [col[1] for col in columns]
    
    print("document_uploads columns:")
    for col in actual_columns:
        if col in expected_columns:
            print(f"  ✓ {col}")
        else:
            print(f"  ? {col} (unexpected)")
    
    missing = set(expected_columns) - set(actual_columns)
    if missing:
        print(f"\n✗ Missing columns: {missing}")
        return False
    
    conn.close()
    return True

def test_save_document_upload():
    """Test saving a document upload record"""
    print("\n" + "="*70)
    print("FUNCTIONALITY TEST: Save Document Upload")
    print("="*70)
    
    try:
        from health_risk_engine.report_storage import get_report_storage
        
        storage = get_report_storage()
        
        # Test save
        upload_id = storage.save_document_upload(
            user_id="test_user_verification",
            filename="test_report.pdf",
            file_type="pdf",
            extracted_metrics={"glucose": 120, "age": 45}
        )
        
        print(f"✓ Saved test upload with ID: {upload_id}")
        
        # Test retrieve
        uploads = storage.get_user_uploads("test_user_verification")
        print(f"✓ Retrieved {len(uploads)} uploads for test user")
        
        if uploads:
            latest = uploads[0]
            print(f"  Latest upload: {latest.get('filename')}")
        
        return True
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return False

def main():
    """Run all verification checks"""
    print("\n")
    print("█" * 70)
    print("  HEALTHCARE AI - FINAL VERIFICATION")
    print("█" * 70)
    
    checks = [
        ("Database Schema", check_database),
        ("Python Imports", check_imports),
        ("Storage Methods", check_storage_methods),
        ("Column Schema", check_schema),
        ("Save/Retrieve", test_save_document_upload),
    ]
    
    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n✗ {name} failed with error: {e}")
            results.append((name, False))
    
    # Summary
    print("\n" + "="*70)
    print("VERIFICATION SUMMARY")
    print("="*70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")
    
    print(f"\n{passed}/{total} checks passed")
    
    if passed == total:
        print("\n🟢 ALL CHECKS PASSED - SYSTEM READY")
        return True
    else:
        print("\n🔴 SOME CHECKS FAILED - REVIEW ABOVE")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
