#!/usr/bin/env python
"""
Migrate database schema - recreate with new schema.
"""

import sqlite3
import os
import shutil

db_path = "backend/health_reports.db"

print("\n" + "="*70)
print("DATABASE MIGRATION: Complete Schema Refresh")
print("="*70 + "\n")

if not os.path.exists(db_path):
    print(f"❌ Database not found: {db_path}")
    exit(1)

print(f"Database: {db_path}")
print(f"Old file size: {os.path.getsize(db_path)} bytes\n")

try:
    # Backup old database
    backup_path = db_path + ".backup"
    print(f"1. Creating backup...")
    shutil.copy2(db_path, backup_path)
    print(f"   ✅ Backup created: {backup_path}\n")
    
    # Connect and drop the old table
    print(f"2. Dropping old table...")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get current tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    print(f"   Current tables: {tables}")
    
    # Drop health_reports table if it exists
    if 'health_reports' in tables:
        cursor.execute("DROP TABLE health_reports")
        conn.commit()
        print(f"   ✅ Old health_reports table dropped\n")
    
    # Create new table with correct schema
    print(f"3. Creating new table with correct schema...")
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS health_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            user_id TEXT,
            user_age INTEGER,
            user_gender TEXT,
            user_bmi REAL,
            user_glucose REAL,
            user_bp REAL,
            user_smoking TEXT,
            user_smoking_years INTEGER,
            heart_risk REAL,
            diabetes_risk REAL,
            overall_risk TEXT,
            risk_score REAL,
            confidence TEXT,
            risk_factors TEXT,
            explanations TEXT,
            specialists TEXT,
            raw_input TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    ''')
    conn.commit()
    conn.close()
    print(f"   ✅ New health_reports table created\n")
    
    print(f"New file size: {os.path.getsize(db_path)} bytes")
    print("\n✅ Migration complete!")
    print(f"   Old data backed up to: {backup_path}")
    print(f"   New database ready for use\n")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()

print(pecialists TEXT,
            raw_input TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    ''')
    conn.commit()
    conn.close()
    print(f"   ✅ New health_reports table created\n")
    
    print(f"New file size: {os.path.getsize(db_path)} bytes")
    print("\n✅ Migration complete!")
    print(f"   Old data backed up to: {backup_path}")
    print(f"   New database ready for use\n")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("="*70 + "\n")
