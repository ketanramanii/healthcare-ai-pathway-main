# Flask Backend - Duplicate Routes & Logic Audit

## Executive Summary

**Found 62+ route endpoints across 3 files (app.py, app_refactored.py, upload_routes.py)**

### Critical Duplicates Identified:

1. **Prediction Endpoints (4 duplicates)**
   - `/api/health-risk` (POST) - Unified prediction
   - `/predict` (POST) - Alternative prediction endpoint
   - `/predict/diabetes` (POST) - Disease-specific
   - `/predict/heart` (POST) - Disease-specific

2. **Report Retrieval (3 duplicates)**
   - `/api/reports/<session_id>` (GET) - Session-based
   - `/api/get-reports` (GET) - User-based
   - `/api/results` (GET) - Alternative results endpoint

3. **Medications Management (2 formats)**
   - `/api/medications/add`, `/api/medications/list`, `/api/medications/mark-taken` (multiple endpoints)
   - `/api/medications` (GET/POST) - Combined endpoint

4. **Health Plan (2 duplicates)**
   - `/api/health-plan/latest` (old) + `/api/health-plan` (new)
   - Multiple `/api/health-plan/*` endpoints

5. **Activity Tracking (2 naming schemes)**
   - `/api/daily-activity/log`, `/api/daily-activity/today`, `/api/daily-activity/week`
   - `/api/activity-tracking/update` (alternative)

6. **Document Upload (2 endpoints)**
   - `/api/parse-report` (upload_routes.py blueprint)
   - `/api/reports/upload` (app_refactored.py)

7. **Health-plan-medication page (2 routes)**
   - Template serving route
   - API route (confusion)

---

## Endpoint Inventory by Category

### Template Serving Routes (12 - OK, keep as-is)
```
GET  /dashboard
GET  /home, /health/template/home.html
GET  /health-risk-predictor, /health/template/health-risk-predictor.html
GET  /ai-disease-predictor, /health/template/ai-disease-predictor.html
GET  /schedule-test, /health/template/schedule-test.html
GET  /book-appointment, /health/template/book-appointment.html
GET  /health-plan-medication, /health/template/health-plan-medication.html
GET  /health-history, /health/template/health-history.html
GET  /notifications-center, /health/template/notifications-center.html
GET  /login, /health/template/login.html
GET  /css/<path>
GET  /bluetooth-health-service.js
```

### Prediction Endpoints (4 - CONSOLIDATE TO 1)
```
❌ /api/health-risk (POST) - Main unified
❌ /predict (POST) - Alternative
❌ /predict/diabetes (POST) - Specific
❌ /predict/heart (POST) - Specific

✅ REPLACE ALL WITH: POST /api/predict
```

### Report Saving (1 - OK)
```
POST /api/reports (new refactored)
POST /api/save-report (old) - REMOVE
```

### Report Retrieval (3 - CONSOLIDATE TO 1)
```
❌ GET /api/reports/<session_id> - Session-based
❌ GET /api/get-reports - User-based
❌ GET /api/results - Alternative

✅ REPLACE ALL WITH: GET /api/reports?user_id=X
```

### Report Comparison (1 - OK)
```
GET /api/compare-reports (old)
GET /api/dashboard/compare (new) - REMOVE OLD
```

### Report Download/Latest (2 - CONSOLIDATE)
```
GET /api/download-report/<id> - Download as PDF
GET /api/health-plan/latest - Get latest report (REDUNDANT)
GET /api/reports/latest - Same data (REDUNDANT)

✅ KEEP: GET /api/reports/:id (get specific)
✅ KEEP: GET /api/reports (get all - implicitly latest with limit=1)
✅ REMOVE: /api/health-plan/latest and /api/reports/latest
```

### Health Plan (3 - CONSOLIDATE)
```
❌ GET /api/health-plan/latest (GET latest + generate plan)
❌ POST /api/health-plan/daily (Daily recommendations)
❌ POST /api/health-plan/diet (Diet recommendations)
❌ POST /api/health-plan/reminders (Reminder generation)

✅ REPLACE WITH: GET /api/health-plan?user_id=X
```

### Activity Tracking (4 - CONSOLIDATE TO 3)
```
POST /api/daily-activity/log
GET /api/daily-activity/today
GET /api/daily-activity/week
POST /api/activity-tracking/update (REMOVE - redundant)

✅ REPLACE WITH: New api/routes/activity.py with 3 endpoints
```

### Medications (4 - CONSOLIDATE TO 2 formats)
```
POST /api/medications/add
GET /api/medications/list
POST /api/medications/mark-taken
GET/POST /api/medications (dual-purpose - CONFUSING)

✅ STANDARDIZE TO RESTful pattern:
   POST /api/medications (add)
   GET /api/medications (list)
   DELETE /api/medications/:id (remove)
   POST /api/medications/:id/taken (mark taken)
```

### Reminders (1 - OK)
```
GET /api/reminders
POST /api/reminders/:id/complete
```

### Document Upload (2 - CONSOLIDATE TO 1)
```
❌ POST /api/parse-report (upload_routes.py)
❌ POST /api/reports/upload (app_refactored.py)

✅ REPLACE ALL WITH: POST /api/reports/upload
```

### Auth - Email OTP (3 - OK, separate concern)
```
POST /auth/email-otp/send
POST /auth/email-otp/verify
POST /auth/email-otp/consume
```

### Auth - Google Fit (4 - OK, separate concern)
```
GET /auth/google/status
GET /auth/google/start
POST /auth/google/exchange-code
POST /auth/google/fit/summary
```

### Monitoring (2 - CONSOLIDATE)
```
GET /api/monitor/history - Get historical data
GET /api/monitor/latest - Get latest

✅ BETTER AS: GET /api/dashboard/trends (already exists)
   DELETE: /api/monitor/* endpoints
```

### Results Endpoints (3 - CONSOLIDATE TO 1)
```
❌ GET /api/results
❌ GET /api/results/by-name/<name>
❌ DELETE /api/results/clear

✅ REPLACE WITH: GET /api/reports?user_id=X
   (already handles all retrieval)
```

### Utility/Debug Endpoints (5 - CLEAN UP)
```
GET /metadata - Keep
GET /health - Keep
GET /verify-server-fresh - REMOVE (debug only)
GET/POST /testupload - REMOVE (debug only)
GET /model-check - REMOVE (debug only)
```

---

## Duplicate Logic Identified

### 1. Risk Calculation Logic
**Duplicated in:**
- `/api/health-risk` function
- `/predict` function
- `/predict/diabetes` function
- `/predict/heart` function

**Solution:** All should call `PredictionService.predict_health_risk()`

### 2. Report Retrieval Logic
**Duplicated in:**
- `api_get_session_reports()`
- `api_get_user_reports()`
- `get_reports_by_user_id()` DB call

**Solution:** All should call `ReportService.get_user_reports()`

### 3. Report Comparison Logic
**Duplicated in:**
- `compare_with_previous()` function
- `api_compare_reports()` endpoint
- `_calculate_comparison()` in services

**Solution:** All should call `DashboardService.get_report_comparison()`

### 4. Database Connection
**Current state:**
- Multiple `sqlite3.connect()` calls scattered throughout
- Different connection handling strategies

**Solution:** Use single `get_report_storage()` from `health_risk_engine/report_storage.py`

### 5. Response Format
**Inconsistent:**
- Some endpoints use `{"success": True, "data": ...}`
- Some use `{"error": "..."}`
- Some use `{"message": "..."}`

**Solution:** Standardize to `{"status": "success|error", "data": ..., "errors": [], "timestamp": ...}`

---

## Consolidation Plan

### Phase 1: Routes to REMOVE
```python
# From app.py - DELETE THESE:
❌ @app.route('/api/health-risk', ...) - Use /api/predict instead
❌ @app.route('/predict', ...) - Use /api/predict instead
❌ @app.route('/predict/diabetes', ...) - Use /api/predict instead
❌ @app.route('/predict/heart', ...) - Use /api/predict instead
❌ @app.route('/api/save-report', ...) - Use POST /api/reports instead
❌ @app.route('/api/reports/<session_id>', ...) - Use GET /api/reports?user_id=X
❌ @app.route('/api/get-reports', ...) - Use GET /api/reports?user_id=X
❌ @app.route('/api/results', ...) - Use GET /api/reports?user_id=X
❌ @app.route('/api/results/by-name/<name>', ...) - Use GET /api/reports?user_id=X
❌ @app.route('/api/results/clear', ...) - Not needed (use DELETE /api/reports/:id)
❌ @app.route('/api/monitor/history', ...) - Use GET /api/dashboard/trends
❌ @app.route('/api/monitor/latest', ...) - Use GET /api/reports?user_id=X&limit=1
❌ @app.route('/api/health-plan/latest', ...) - Use GET /api/health-plan?user_id=X
❌ @app.route('/api/health-plan/daily', ...) - Merged into GET /api/health-plan
❌ @app.route('/api/health-plan/diet', ...) - Merged into GET /api/health-plan
❌ @app.route('/api/health-plan/reminders', ...) - Use POST /api/reminders
❌ @app.route('/api/activity-tracking/update', ...) - Use POST /api/activity/log
❌ @app.route('/api/medications/add', ...) - Use POST /api/medications
❌ @app.route('/api/medications/list', ...) - Use GET /api/medications
❌ @app.route('/api/medications/mark-taken', ...) - Use POST /api/medications/:id/taken
❌ @app.route('/verify-server-fresh', ...) - Debug endpoint, remove
❌ @app.route('/testupload', ...) - Debug endpoint, remove
❌ @app.route('/model-check', ...) - Debug endpoint, remove

# From upload_routes.py - MERGE TO app_refactored.py:
❌ POST /api/parse-report - Use POST /api/reports/upload instead
```

### Phase 2: Update app.py to use refactored endpoints
- Replace all old endpoints with calls to `/api/*` equivalents
- Or deprecate app.py entirely and use only app_refactored.py

### Phase 3: Consolidate into app_refactored.py
- All routes use services layer
- All responses use standardized format
- Single database connection pool

---

## Database Connection Issues

### Current Problems:
```python
# SCATTERED THROUGHOUT:
❌ sqlite3.connect(MONITOR_DB_PATH)  # Multiple separate connections
❌ Different connection handling in different functions
❌ No connection pooling
❌ Risk of database locks with concurrent requests
```

### Solution:
```python
# USE SINGLE CONNECTION MANAGER:
✅ from health_risk_engine.report_storage import get_report_storage()
✅ storage = get_report_storage()  # Already handles connection
✅ Use storage methods for all DB operations
```

---

## Summary of Changes Needed

| Category | Current | Target | Action |
|----------|---------|--------|--------|
| Prediction endpoints | 4 | 1 | Consolidate to POST /api/predict |
| Report retrieval | 3 | 1 | Consolidate to GET /api/reports?user_id=X |
| Report saving | 2 | 1 | Use POST /api/reports |
| Medications | 4 | 4 | Standardize RESTful pattern |
| Activity tracking | 4 | 3 | Remove redundant endpoints |
| Health plan | 4 | 1 | Consolidate to GET /api/health-plan?user_id=X |
| Document upload | 2 | 1 | Use POST /api/reports/upload |
| Monitoring | 2 | 0 | Remove (use /api/dashboard/trends) |
| Results | 3 | 0 | Remove (use /api/reports) |
| Debug endpoints | 3 | 0 | Remove (debug only) |
| **TOTAL** | **62+** | **28** | **54% reduction** |

---

## Response Format Standardization

### Old Inconsistent Formats:
```json
// Format 1:
{"success": true, "report_id": 42}

// Format 2:
{"error": "Failed to save"}

// Format 3:
{"message": "Operation complete", "data": {...}}

// Format 4:
{"risks": {...}, "recommendations": [...]}
```

### New Standardized Format:
```json
{
  "status": "success|error|partial",
  "timestamp": "2026-04-19T07:12:28Z",
  "message": "Human-readable description",
  "data": {
    // Actual response data
  },
  "errors": [
    // Error details if status != success
  ],
  "metadata": {
    // Pagination, limits, etc.
  }
}
```

---

## Implementation Order

1. ✅ Create app_refactored.py with all consolidated endpoints
2. ✅ Create service layer (PredictionService, ReportService, etc.)
3. ✅ Standardize response format using schemas.py
4. ⏳ **NEXT: Deprecate old app.py endpoints**
5. ⏳ **NEXT: Update frontend to use new endpoints**
6. ⏳ **NEXT: Remove unused utility endpoints**
7. ⏳ **NEXT: Clean up database connections**
8. ⏳ **NEXT: Add request logging & monitoring**

---

## Verification Checklist

- [ ] All 28 refactored endpoints tested
- [ ] No duplicate route definitions
- [ ] All routes use service layer methods
- [ ] All responses use standardized format
- [ ] Single database connection used throughout
- [ ] Old app.py routes deprecated or removed
- [ ] Frontend updated to use new endpoints
- [ ] Error handling consistent across all endpoints
- [ ] No orphaned functions from old endpoints
- [ ] Performance tests pass with consolidated routes
