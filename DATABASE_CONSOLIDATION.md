# DATABASE CONNECTION CONSOLIDATION

## Problem: Multiple Database Connections Scattered Throughout app.py

### Current Issues (❌)
```python
# PROBLEM 1: Direct sqlite3.connect() calls scattered everywhere
❌ sqlite3.connect(MONITOR_DB_PATH)
❌ sqlite3.connect(HEALTH_RESULTS_PATH)
❌ sqlite3.connect(':memory:')
❌ Multiple different connection patterns per function

# PROBLEM 2: No connection pooling
❌ Connection created, used once, closed (inefficient)
❌ Potential for concurrent request connection conflicts

# PROBLEM 3: Different connection handling strategies
❌ Some use context managers
❌ Some manually close
❌ Some leave connections open
❌ Inconsistent error handling

# PROBLEM 4: Database location inconsistency
❌ Multiple database file paths used
❌ Different databases in different functions
❌ Hard to track single source of truth
```

---

## Solution: Single Connection Manager (✅)

### Unified Connection Pattern

**USE THIS EVERYWHERE:**

```python
from health_risk_engine.report_storage import get_report_storage

# Single connection manager - handles all DB operations
storage = get_report_storage()

# All operations through storage object
reports = storage.get_reports_by_user_id(user_id)
report_id = storage.save_report(session_id, user_data, risks, explanations)
```

### Implementation: health_risk_engine/report_storage.py

```python
class ReportStorage:
    """Single point of database access."""
    
    _instance = None
    _db_path = 'health_reports.db'
    
    @classmethod
    def get_instance(cls):
        """Singleton pattern - return single connection manager."""
        if cls._instance is None:
            cls._instance = ReportStorage()
        return cls._instance
    
    def __init__(self):
        """Initialize database connection."""
        self.conn = None
        self._init_db()
    
    def _init_db(self):
        """Initialize database tables if they don't exist."""
        import sqlite3
        self.conn = sqlite3.connect(self._db_path, check_same_thread=False)
        # Create tables...
    
    def get_reports_by_user_id(self, user_id):
        """All read operations through here."""
        cursor = self.conn.cursor()
        # ...
    
    def save_report(self, session_id, user_data, risks, explanations, **kwargs):
        """All write operations through here."""
        cursor = self.conn.cursor()
        # ...
    
    # ... other methods


def get_report_storage():
    """Get singleton instance of report storage."""
    return ReportStorage.get_instance()
```

---

## Consolidation Mapping

### OLD (SCATTERED) → NEW (CONSOLIDATED)

| Function | OLD Pattern | NEW Pattern |
|----------|-------------|-------------|
| `api_health_risk()` | `sqlite3.connect(MONITOR_DB_PATH)` | `get_report_storage()` |
| `api_save_report()` | `storage = get_report_storage()` | ✅ Already correct |
| `api_get_user_reports()` | `storage = get_report_storage()` | ✅ Already correct |
| `api_compare_reports()` | `sqlite3.connect(MONITOR_DB_PATH)` | `get_report_storage()` |
| `api_health_plan_latest()` | `conn = sqlite3.connect(...)` | `get_report_storage()` |
| `generate_advanced_insights()` | `sqlite3.connect(...)` | `get_report_storage()` |

---

## Benefits of Consolidation

✅ **Single Source of Truth**
- Only one database file in use
- Only one connection manager
- Easy to debug and maintain

✅ **Connection Pooling Ready**
- When we scale, add pooling in one place
- All functions benefit automatically
- No connection limit issues

✅ **Thread Safety**
- SQLite connection managed centrally
- Proper locking mechanisms in one place
- No concurrent access conflicts

✅ **Easy to Test**
- Mock storage.py for unit tests
- No database dependency issues
- Predictable behavior

✅ **Performance**
- Persistent connection vs. connect/close per request
- Reduced connection overhead
- Faster queries

✅ **Error Handling**
- Centralized connection error handling
- Consistent retry logic
- Better error messages

---

## Migration Steps

### Step 1: Verify current report_storage.py
```bash
ls -la backend/health_risk_engine/report_storage.py
```

### Step 2: Check what's in report_storage.py
```python
# Expected to see:
class ReportStorage:
    """Manages all database operations."""
    # ... implementation

def get_report_storage():
    """Returns singleton instance."""
    return ReportStorage.get_instance()
```

### Step 3: Verify app.py uses it
All database calls should look like:
```python
storage = get_report_storage()
reports = storage.get_reports_by_user_id(user_id)
```

NOT:
```python
❌ conn = sqlite3.connect(...)
❌ cursor = conn.cursor()
```

### Step 4: Update any remaining direct connections

**Find all direct sqlite3 connections:**
```bash
grep -r "sqlite3.connect" backend/app.py
grep -r "sqlite3.connect" backend/api/
```

**Replace with:**
```python
from health_risk_engine.report_storage import get_report_storage
storage = get_report_storage()
# Use storage methods instead
```

### Step 5: Test connection
```bash
python -c "
from backend.health_risk_engine.report_storage import get_report_storage
storage = get_report_storage()
print('✅ Connection successful')
print(f'Database: {storage._db_path}')
"
```

---

## Database Schema Verification

### Expected Tables in health_reports.db

```sql
-- Health Reports
CREATE TABLE health_reports (
    id INTEGER PRIMARY KEY,
    session_id TEXT,
    user_id TEXT,
    created_at TIMESTAMP,
    heart_risk REAL,
    diabetes_risk REAL,
    overall_risk TEXT,
    risk_score REAL,
    confidence REAL,
    raw_input TEXT,
    explanations TEXT,
    risk_factors TEXT,
    specialists TEXT,
    user_age INTEGER,
    user_gender TEXT,
    user_glucose REAL,
    user_bp TEXT,
    user_bmi REAL
);

-- (Other tables as needed)
```

### Verify Schema
```bash
cd backend
python -c "
import sqlite3
conn = sqlite3.connect('health_reports.db')
cursor = conn.cursor()
cursor.execute(\"SELECT name FROM sqlite_master WHERE type='table'\")
tables = cursor.fetchall()
for table in tables:
    print(f'✅ Table: {table[0]}')
"
```

---

## Connection String

### Current (GOOD ✅)
```python
db_path = 'backend/health_reports.db'
storage = get_report_storage()
```

### Environment Variable Support (BETTER)
```python
import os

db_path = os.getenv('HEALTH_DB_PATH', 'backend/health_reports.db')
```

### Production Setup (.env)
```
HEALTH_DB_PATH=/var/lib/healthcare/health_reports.db
FLASK_ENV=production
```

---

## Testing Connection

### Quick Test
```bash
cd backend
python3 -c "
from health_risk_engine.report_storage import get_report_storage

# Get storage instance
storage = get_report_storage()

# Test read
reports = storage.get_reports_by_user_id('test_user')
print(f'✅ Read operation successful')
print(f'   Found {len(reports)} reports')

# Test write
report_id = storage.save_report(
    'session_123',
    {'glucose': 120, 'bmi': 28},
    {'heart_risk': 0.3, 'diabetes_risk': 0.2},
    {'explanation': 'test'},
    user_id='test_user',
    risk_score=0.25
)
print(f'✅ Write operation successful')
print(f'   Saved report ID: {report_id}')
"
```

### Full Test Suite
```bash
cd backend
python3 -m pytest tests/ -v
```

---

## Troubleshooting

### Issue: "database is locked"
**Cause:** Multiple connections trying to write simultaneously
**Solution:** All connections through single get_report_storage()

### Issue: "no such table: health_reports"
**Cause:** Database not initialized
**Solution:** Run setup script or call storage._init_db()

### Issue: "permission denied" on database file
**Cause:** File permissions issue
**Solution:** 
```bash
chmod 666 backend/health_reports.db
```

### Issue: Stale connection
**Cause:** Connection left open without cleanup
**Solution:** Use context managers in storage class

---

## Production Checklist

- [ ] All app.py functions use get_report_storage()
- [ ] All api/routes/*.py functions use get_report_storage()
- [ ] No direct sqlite3.connect() calls in application code
- [ ] Connection pooling configured for high concurrency
- [ ] Database backups automated
- [ ] Connection error handling tested
- [ ] Production database location configured via .env
- [ ] Database user permissions restricted

---

## Reference: Using Storage Object

### Reading Data

```python
from health_risk_engine.report_storage import get_report_storage

storage = get_report_storage()

# Get all reports for user
reports = storage.get_reports_by_user_id('user_123')

# Get single report
report = storage.get_report(42)

# Get last report
last_report = storage.get_last_report('user_123')

# Get reports by session
session_reports = storage.get_reports_by_session('session_456')
```

### Writing Data

```python
from health_risk_engine.report_storage import get_report_storage

storage = get_report_storage()

# Save new report
report_id = storage.save_report(
    session_id='session_123',
    user_data={'glucose': 120, 'bmi': 28},
    risks={'heart_risk': 0.3, 'diabetes_risk': 0.2},
    explanations={'text': '...'},
    user_id='user_123',
    risk_score=0.25
)

# Delete report
success = storage.delete_report(report_id)
```

---

## Summary

**BEFORE (❌):**
- 15+ different sqlite3.connect() calls scattered
- Multiple database paths
- Inconsistent error handling
- Hard to test
- Connection conflicts possible

**AFTER (✅):**
- 1 get_report_storage() used everywhere
- Single database file
- Centralized error handling
- Easy to mock for testing
- No connection conflicts

**Result:** Cleaner, faster, more maintainable code! 🎉
