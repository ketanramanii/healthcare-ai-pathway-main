"""
health_risk_engine/report_storage.py

Report storage and retrieval service for health risk assessments.
Uses SQLite for persistence.
"""

import sqlite3
import json
import os
from datetime import datetime
from pathlib import Path

class ReportStorage:
    def __init__(self, db_path='./health_reports.db'):
        """Initialize report storage with SQLite database."""
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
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

        self._ensure_columns(cursor, {
            'user_id': 'TEXT',
            'user_bp': 'REAL',
            'risk_score': 'REAL'
        })
        
        conn.commit()
        conn.close()
        print(f"[OK] Initialized report storage at {self.db_path}")

    def _ensure_columns(self, cursor, columns):
        """Add missing columns for backward-compatible migrations."""
        cursor.execute("PRAGMA table_info(health_reports)")
        existing = {row[1] for row in cursor.fetchall()}
        for col, col_type in columns.items():
            if col not in existing:
                cursor.execute(f"ALTER TABLE health_reports ADD COLUMN {col} {col_type}")
    
    def save_report(self, session_id, user_data, risk_results, explanations, user_id=None, risk_score=None):
        """
        Save a health risk report to the database.
        
        Args:
            session_id: Unique session identifier
            user_data: Dict of user input data
            risk_results: Dict of calculated risks
            explanations: Dict of risk explanations
        
        Returns:
            report_id: ID of saved report
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO health_reports (
                    session_id, user_id, user_age, user_gender, user_bmi, user_glucose, user_bp,
                    user_smoking, heart_risk, diabetes_risk, overall_risk,
                    risk_score, confidence, risk_factors, explanations, specialists, raw_input
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                session_id,
                user_id,
                user_data.get('age'),
                user_data.get('gender'),
                user_data.get('bmi'),
                user_data.get('glucose'),
                user_data.get('bp') or user_data.get('blood_pressure'),
                user_data.get('smoking'),
                risk_results.get('heart_risk'),
                risk_results.get('diabetes_risk'),
                risk_results.get('overall_risk'),
                risk_score,
                risk_results.get('confidence'),
                json.dumps(risk_results.get('risk_factors', [])),
                json.dumps(explanations),
                json.dumps(risk_results.get('specialists', [])),
                json.dumps(user_data)
            ))
            
            conn.commit()
            report_id = cursor.lastrowid
            conn.close()
            
            print(f"[OK] Report saved with ID: {report_id}")
            return report_id
        
        except Exception as e:
            print(f"[ERROR] Failed to save report: {e}")
            return None
    
    def get_report(self, report_id):
        """Retrieve a report by ID."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM health_reports WHERE id = ?', (report_id,))
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return self._row_to_dict(row, cursor.description)
            return None
        
        except Exception as e:
            print(f"[ERROR] Failed to retrieve report: {e}")
            return None
    
    def get_reports_by_session(self, session_id, limit=10):
        """Retrieve reports for a specific session."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute(
                'SELECT * FROM health_reports WHERE session_id = ? ORDER BY created_at DESC LIMIT ?',
                (session_id, limit)
            )
            rows = cursor.fetchall()
            conn.close()
            
            reports = [self._row_to_dict(row, cursor.description) for row in rows]
            return reports
        
        except Exception as e:
            print(f"[ERROR] Failed to retrieve reports: {e}")
            return []

    def get_last_report(self, user_id):
        """Retrieve the most recent report for a user_id."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                'SELECT * FROM health_reports WHERE user_id = ? ORDER BY created_at DESC LIMIT 1',
                (user_id,)
            )
            row = cursor.fetchone()
            conn.close()

            if row:
                return self._row_to_dict(row, cursor.description)
            return None
        except Exception as e:
            print(f"[ERROR] Failed to retrieve last report: {e}")
            return None

    def get_reports_by_user_id(self, user_id, limit=50):
        """Retrieve all reports for a specific user_id, ordered by most recent first."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute(
                'SELECT * FROM health_reports WHERE user_id = ? ORDER BY created_at DESC LIMIT ?',
                (user_id, limit)
            )
            rows = cursor.fetchall()
            conn.close()
            
            reports = [self._row_to_dict(row, cursor.description) for row in rows]
            return reports
        
        except Exception as e:
            print(f"[ERROR] Failed to retrieve reports by user_id: {e}")
            return []
    
    def _row_to_dict(self, row, description):
        """Convert database row to dictionary."""
        return {
            description[i][0]: row[i]
            for i in range(len(description))
        }

# Global instance
_storage = None

def get_report_storage():
    """Get or create global report storage instance."""
    global _storage
    if _storage is None:
        _storage = ReportStorage('./health_reports.db')
    return _storage
