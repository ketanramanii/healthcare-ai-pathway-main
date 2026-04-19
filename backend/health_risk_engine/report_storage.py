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

BASE_DIR = Path(__file__).resolve().parents[1]
HEALTH_DB_PATH = str(BASE_DIR / 'health_reports.db')

class ReportStorage:
    def __init__(self, db_path=HEALTH_DB_PATH):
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

        # Medications table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS medications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                medication_name TEXT NOT NULL,
                dosage TEXT,
                scheduled_time TEXT NOT NULL,
                frequency TEXT DEFAULT 'daily',
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, medication_name, scheduled_time)
            );
        ''')

        # Medication taken tracking (daily)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS medication_taken (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                medication_id INTEGER NOT NULL,
                taken_date DATE NOT NULL,
                taken_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, medication_id, taken_date),
                FOREIGN KEY(medication_id) REFERENCES medications(id)
            );
        ''')

        # Last activity/glucose check tracking
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_activity_tracking (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT UNIQUE NOT NULL,
                last_activity_logged TIMESTAMP,
                last_glucose_check TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        ''')

        # Document uploads table for OCR/PDF parsing audit trail
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS document_uploads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                file_type TEXT,
                extracted_metrics TEXT,
                report_id INTEGER,
                extraction_status TEXT DEFAULT 'success',
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(report_id) REFERENCES health_reports(id)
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
            
            # Use current timestamp in ISO format
            now = datetime.now().isoformat()
            
            # Ensure all required fields exist (with sensible defaults)
            confidence = risk_results.get('confidence', 'MEDIUM')
            risk_factors = risk_results.get('risk_factors', [])
            specialists = risk_results.get('specialists', [])
            
            # Handle JSON serialization of complex fields
            try:
                risk_factors_json = json.dumps(risk_factors) if risk_factors else '[]'
            except:
                risk_factors_json = '[]'
            
            try:
                specialists_json = json.dumps(specialists) if specialists else '[]'
            except:
                specialists_json = '[]'
            
            try:
                explanations_json = json.dumps(explanations) if explanations else '{}'
            except:
                explanations_json = '{}'
            
            try:
                user_data_json = json.dumps(user_data) if user_data else '{}'
            except:
                user_data_json = '{}'
            
            print(f"[DEBUG] Saving report: session={session_id}, confidence={confidence}")
            print(f"[DEBUG] Risk factors JSON length: {len(risk_factors_json)}, Specialists JSON length: {len(specialists_json)}")
            
            cursor.execute('''
                INSERT INTO health_reports (
                    session_id, user_id, user_age, user_gender, user_bmi, user_glucose, user_bp,
                    user_smoking, heart_risk, diabetes_risk, overall_risk,
                    risk_score, confidence, risk_factors, explanations, specialists, raw_input,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                confidence,
                risk_factors_json,
                explanations_json,
                specialists_json,
                user_data_json,
                now,
                now
            ))
            
            conn.commit()
            report_id = cursor.lastrowid
            conn.close()
            
            print(f"[OK] Report saved with ID: {report_id} at {now}")
            return report_id
        
        except Exception as e:
            print(f"[ERROR] Failed to save report: {e}")
            import traceback
            traceback.print_exc()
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

    def add_medication(self, user_id, medication_name, dosage, scheduled_time, frequency='daily', notes=None):
        """Add a medication for a user."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO medications (user_id, medication_name, dosage, scheduled_time, frequency, notes)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (user_id, medication_name, dosage, scheduled_time, frequency, notes))
            
            conn.commit()
            med_id = cursor.lastrowid
            conn.close()
            print(f"[OK] Medication added with ID: {med_id}")
            return med_id
        except Exception as e:
            print(f"[ERROR] Failed to add medication: {e}")
            return None

    def get_user_medications(self, user_id):
        """Get all medications for a user."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM medications WHERE user_id = ? ORDER BY scheduled_time', (user_id,))
            rows = cursor.fetchall()
            conn.close()
            
            medications = [self._row_to_dict(row, cursor.description) for row in rows]
            return medications
        except Exception as e:
            print(f"[ERROR] Failed to get medications: {e}")
            return []

    def mark_medication_taken(self, user_id, medication_id, taken_date):
        """Mark a medication as taken on a specific date."""
        try:
            from datetime import datetime
            conn = sqlite3.connect(self.db_path)
            # Enable foreign keys
            conn.execute('PRAGMA foreign_keys=ON')
            cursor = conn.cursor()
            
            taken_at = datetime.now().isoformat()
            
            print(f"[DEBUG] Marking medication taken: user_id={user_id}, med_id={medication_id}, date={taken_date}")
            
            # First try to update existing record
            cursor.execute('''
                UPDATE medication_taken 
                SET taken_at = ? 
                WHERE user_id = ? AND medication_id = ? AND taken_date = ?
            ''', (taken_at, user_id, medication_id, taken_date))
            
            updated = cursor.rowcount
            print(f"[DEBUG] Updated {updated} rows")
            
            # If no rows were updated, insert new record
            if updated == 0:
                cursor.execute('''
                    INSERT INTO medication_taken (user_id, medication_id, taken_date, taken_at)
                    VALUES (?, ?, ?, ?)
                ''', (user_id, medication_id, taken_date, taken_at))
                print(f"[DEBUG] Inserted new record")
            
            conn.commit()
            conn.close()
            print(f"[OK] Medication marked as taken for user {user_id}, med {medication_id}")
            return 1  # Return success indicator
        except Exception as e:
            print(f"[ERROR] Failed to mark medication as taken: {e}")
            import traceback
            traceback.print_exc()
            return None
            return None

    def get_medication_reminders(self, user_id):
        """Get list of medication reminders (due but not taken today)."""
        try:
            from datetime import datetime
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            today = datetime.now().strftime('%Y-%m-%d')
            current_time = datetime.now().strftime('%H:%M')
            
            # Get medications that are due (scheduled_time <= current_time) but not taken today
            cursor.execute('''
                SELECT m.id, m.medication_name, m.dosage, m.scheduled_time, m.notes
                FROM medications m
                WHERE m.user_id = ? 
                  AND m.scheduled_time <= ? 
                  AND NOT EXISTS (
                    SELECT 1 FROM medication_taken mt 
                    WHERE mt.medication_id = m.id 
                    AND mt.user_id = ? 
                    AND mt.taken_date = ?
                  )
                ORDER BY m.scheduled_time
            ''', (user_id, current_time, user_id, today))
            
            rows = cursor.fetchall()
            conn.close()
            
            reminders = []
            for row in rows:
                med_id, name, dosage, sched_time, notes = row
                reminders.append({
                    'type': 'medication',
                    'medication_id': med_id,
                    'message': f"Time to take {name} ({dosage}) - scheduled at {sched_time}",
                    'details': notes or '',
                    'taken': False
                })
            
            return reminders
        except Exception as e:
            print(f"[ERROR] Failed to get medication reminders: {e}")
            import traceback
            traceback.print_exc()
            return []

    def get_smart_reminders(self, user_id):
        """Get smart activity and glucose check reminders."""
        try:
            from datetime import datetime, timedelta
            reminders = []
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get last activity log and glucose check
            cursor.execute('''
                SELECT last_activity_logged, last_glucose_check 
                FROM user_activity_tracking
                WHERE user_id = ?
            ''', (user_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                last_activity_str, last_glucose_str = row
                now = datetime.now()
                
                # Check activity reminder (no activity in 3 hours)
                if last_activity_str:
                    try:
                        last_activity = datetime.fromisoformat(last_activity_str)
                        hours_since_activity = (now - last_activity).total_seconds() / 3600
                        
                        if hours_since_activity >= 3:
                            reminders.append({
                                'type': 'activity',
                                'message': f'No activity logged for {int(hours_since_activity)} hours. Time to move!',
                                'details': 'Log your steps, exercise, or water intake to stay on track.'
                            })
                    except:
                        pass
                
                # Check glucose check reminder (no check in 24 hours if diabetic/prediabetic)
                if last_glucose_str:
                    try:
                        last_glucose = datetime.fromisoformat(last_glucose_str)
                        hours_since_check = (now - last_glucose).total_seconds() / 3600
                        
                        if hours_since_check >= 24:
                            reminders.append({
                                'type': 'glucose_check',
                                'message': 'Glucose check due! Last check was over 24 hours ago.',
                                'details': 'Regular glucose monitoring helps track your diabetes risk.'
                            })
                    except:
                        pass
            
            return reminders
        except Exception as e:
            print(f"[ERROR] Failed to get smart reminders: {e}")
            return []

    def update_activity_tracking(self, user_id, activity_type='activity'):
        """Update last activity or glucose check timestamp."""
        try:
            from datetime import datetime
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            now = datetime.now().isoformat()
            
            if activity_type == 'glucose':
                cursor.execute('''
                    INSERT INTO user_activity_tracking (user_id, last_glucose_check, created_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(user_id) DO UPDATE SET last_glucose_check = ?
                ''', (user_id, now, now, now))
            else:  # activity
                cursor.execute('''
                    INSERT INTO user_activity_tracking (user_id, last_activity_logged, created_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(user_id) DO UPDATE SET last_activity_logged = ?
                ''', (user_id, now, now, now))
            
            conn.commit()
            conn.close()
            print(f"[OK] Updated {activity_type} tracking for user {user_id}")
            return True
        except Exception as e:
            print(f"[ERROR] Failed to update activity tracking: {e}")
            return False

    def save_document_upload(self, user_id, filename, file_type, extracted_metrics, report_id=None, error_message=None):
        """
        Save document upload record (for OCR/PDF parsing audit trail).
        
        Args:
            user_id: User identifier
            filename: Original filename
            file_type: 'pdf' or 'txt'
            extracted_metrics: Dict of extracted health metrics
            report_id: Optional link to generated report
            error_message: If extraction failed
        
        Returns:
            upload_id: ID of saved upload record
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            status = 'error' if error_message else 'success'
            metrics_json = json.dumps(extracted_metrics) if extracted_metrics else None
            
            cursor.execute('''
                INSERT INTO document_uploads (user_id, filename, file_type, extracted_metrics, report_id, extraction_status, error_message)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, filename, file_type, metrics_json, report_id, status, error_message))
            
            conn.commit()
            upload_id = cursor.lastrowid
            conn.close()
            
            print(f"[OK] Document upload saved with ID: {upload_id}")
            return upload_id
        
        except Exception as e:
            print(f"[ERROR] Failed to save document upload: {e}")
            return None

    def get_user_uploads(self, user_id, limit=20):
        """Retrieve document uploads for a user."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM document_uploads 
                WHERE user_id = ? 
                ORDER BY created_at DESC 
                LIMIT ?
            ''', (user_id, limit))
            
            rows = cursor.fetchall()
            conn.close()
            
            uploads = [self._row_to_dict(row, cursor.description) for row in rows]
            
            # Parse extracted_metrics JSON
            for upload in uploads:
                if upload.get('extracted_metrics'):
                    try:
                        upload['extracted_metrics'] = json.loads(upload['extracted_metrics'])
                    except:
                        pass
            
            return uploads
        
        except Exception as e:
            print(f"[ERROR] Failed to retrieve uploads: {e}")
            return []

    def link_upload_to_report(self, upload_id, report_id):
        """Link a document upload to a generated report."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE document_uploads 
                SET report_id = ? 
                WHERE id = ?
            ''', (report_id, upload_id))
            
            conn.commit()
            conn.close()
            print(f"[OK] Linked upload {upload_id} to report {report_id}")
            return True
        
        except Exception as e:
            print(f"[ERROR] Failed to link upload: {e}")
            return False
    
    def _row_to_dict(self, row, description):
        """Convert database row to dictionary."""
        return {
            description[i][0]: row[i]
            for i in range(len(description))
        }


class ActivityLogger:
    """Daily activity tracking for weekly goals (steps, water, sleep, exercise)."""
    
    def __init__(self, db_path=HEALTH_DB_PATH):
        """Initialize activity logger."""
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        """Initialize daily_activity_logs table."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                log_date DATE NOT NULL,
                steps INTEGER,
                water_glasses REAL,
                sleep_hours REAL,
                active_minutes INTEGER,
                exercise_minutes INTEGER,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, log_date)
            );
        ''')
        
        conn.commit()
        conn.close()
        print(f"[OK] Initialized activity logger at {self.db_path}")
    
    def log_activity(self, user_id, log_date, steps=None, water_glasses=None, 
                    sleep_hours=None, active_minutes=None, exercise_minutes=None, notes=None):
        """
        Log daily activity. Creates or updates entry for the date.
        
        Args:
            user_id: User identifier
            log_date: Date in YYYY-MM-DD format
            steps: Number of steps
            water_glasses: Glasses of water consumed
            sleep_hours: Hours of sleep
            active_minutes: Minutes of activity
            exercise_minutes: Minutes of exercise
            notes: Optional notes
        
        Returns:
            log_id: ID of logged activity
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Try to update first
            cursor.execute('''
                UPDATE daily_activity_logs 
                SET steps=?, water_glasses=?, sleep_hours=?, 
                    active_minutes=?, exercise_minutes=?, notes=?, updated_at=CURRENT_TIMESTAMP
                WHERE user_id=? AND log_date=?
            ''', (steps, water_glasses, sleep_hours, active_minutes, exercise_minutes, notes, user_id, log_date))
            
            # If no rows updated, insert new
            if cursor.rowcount == 0:
                cursor.execute('''
                    INSERT INTO daily_activity_logs 
                    (user_id, log_date, steps, water_glasses, sleep_hours, active_minutes, exercise_minutes, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (user_id, log_date, steps, water_glasses, sleep_hours, active_minutes, exercise_minutes, notes))
                log_id = cursor.lastrowid
            else:
                # Get the id of updated row
                cursor.execute('SELECT id FROM daily_activity_logs WHERE user_id=? AND log_date=?', 
                             (user_id, log_date))
                row = cursor.fetchone()
                log_id = row[0] if row else None
            
            conn.commit()
            conn.close()
            
            print(f"[OK] Activity logged for {user_id} on {log_date}: ID={log_id}")
            return log_id
        
        except Exception as e:
            print(f"[ERROR] Failed to log activity: {e}")
            return None
    
    def get_daily_log(self, user_id, log_date):
        """Get activity log for a specific date."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute(
                'SELECT * FROM daily_activity_logs WHERE user_id=? AND log_date=?',
                (user_id, log_date)
            )
            row = cursor.fetchone()
            conn.close()
            
            if row:
                cursor.execute('PRAGMA table_info(daily_activity_logs)')
                cols = [col[1] for col in cursor.fetchall()]
                return dict(zip(cols, row))
            return None
        
        except Exception as e:
            print(f"[ERROR] Failed to get daily log: {e}")
            return None
    
    def get_weekly_logs(self, user_id, start_date):
        """Get logs for a week starting from start_date (YYYY-MM-DD)."""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM daily_activity_logs 
                WHERE user_id=? AND log_date >= date(?, '-6 days')
                ORDER BY log_date
            ''', (user_id, start_date))
            
            rows = cursor.fetchall()
            conn.close()
            
            return [dict(row) for row in rows]
        
        except Exception as e:
            print(f"[ERROR] Failed to get weekly logs: {e}")
            return []
    
    def calculate_weekly_progress(self, user_id, start_date, step_goal=70000, 
                                 water_goal=8, sleep_goal=49, exercise_goal=150):
        """
        Calculate weekly progress toward goals.
        
        Returns:
            dict with progress percentages and totals
        """
        try:
            logs = self.get_weekly_logs(user_id, start_date)
            
            total_steps = sum(log.get('steps') or 0 for log in logs)
            total_water = sum(log.get('water_glasses') or 0 for log in logs)
            total_sleep = sum(log.get('sleep_hours') or 0 for log in logs)
            total_exercise = sum(log.get('exercise_minutes') or 0 for log in logs)
            
            return {
                'steps': {
                    'total': total_steps,
                    'goal': step_goal,
                    'percentage': min(100, (total_steps / step_goal * 100)) if step_goal else 0,
                    'remaining': max(0, step_goal - total_steps)
                },
                'water': {
                    'total': total_water,
                    'goal': water_goal,
                    'percentage': min(100, (total_water / water_goal * 100)) if water_goal else 0,
                    'remaining': max(0, water_goal - total_water)
                },
                'sleep': {
                    'total': round(total_sleep, 1),
                    'goal': sleep_goal,
                    'percentage': min(100, (total_sleep / sleep_goal * 100)) if sleep_goal else 0,
                    'remaining': max(0, sleep_goal - total_sleep)
                },
                'exercise': {
                    'total': total_exercise,
                    'goal': exercise_goal,
                    'percentage': min(100, (total_exercise / exercise_goal * 100)) if exercise_goal else 0,
                    'remaining': max(0, exercise_goal - total_exercise)
                },
                'logs_count': len(logs)
            }
        
        except Exception as e:
            print(f"[ERROR] Failed to calculate progress: {e}")
            return {}

# Global instances
_storage = None
_activity_logger = None

def get_report_storage():
    """Get or create global report storage instance."""
    global _storage
    if _storage is None:
        _storage = ReportStorage(HEALTH_DB_PATH)
    return _storage

def get_activity_logger():
    """Get or create global activity logger instance."""
    global _activity_logger
    if _activity_logger is None:
        _activity_logger = ActivityLogger(HEALTH_DB_PATH)
    return _activity_logger
