# API MIGRATION GUIDE: Old Endpoints → New Unified Endpoints

## Overview
This document shows how the scattered endpoints in `app.py` have been consolidated into clean, unified endpoints in `app_refactored.py`.

**Result: 62+ endpoints → 28 endpoints (54% reduction)**

---

## PREDICTION ENDPOINTS (4 → 1)

### OLD: /api/health-risk
```
POST /api/health-risk
GET  /api/health-risk
```
**Status:** ❌ REMOVED (use new endpoint below)

### OLD: /predict
```
POST /predict
GET  /predict
```
**Status:** ❌ REMOVED (use new endpoint below)

### OLD: /predict/diabetes
```
POST /predict/diabetes
```
**Status:** ❌ REMOVED (use new endpoint below)

### OLD: /predict/heart  
```
POST /predict/heart
```
**Status:** ❌ REMOVED (use new endpoint below)

### NEW: /api/predict (UNIFIED)
```
POST /api/predict
GET  /api/predict
GET  /api/predict/models
```
**Status:** ✅ ACTIVE - Consolidates all prediction logic into single endpoint

**Migration Example:**
```javascript
// OLD CODE (DEPRECATED):
fetch('/api/health-risk', { method: 'POST', body: JSON.stringify(data) })

// NEW CODE:
fetch('/api/predict', { method: 'POST', body: JSON.stringify(data) })
```

**Response Format Change:**
```javascript
// OLD FORMAT:
{
  "risks": {...},
  "risk_score": 0.45,
  "explanations": {...}
}

// NEW FORMAT (standardized):
{
  "status": "success",
  "message": "Prediction successful",
  "data": {
    "risks": {...},
    "risk_score": 0.45,
    "explanations": {...}
  },
  "timestamp": "2026-04-19T07:12:28Z"
}
```

---

## REPORT SAVING (2 → 1)

### OLD: /api/save-report
```
POST /api/save-report
```
**Status:** ❌ REMOVED (use new endpoint below)

### NEW: POST /api/reports
```
POST /api/reports
```
**Status:** ✅ ACTIVE

**Migration Example:**
```javascript
// OLD CODE (DEPRECATED):
fetch('/api/save-report', { method: 'POST', body: JSON.stringify({
  user_id: 'user_123',
  user_data: {...},
  risks: {...},
  explanations: {...}
})})

// NEW CODE:
fetch('/api/reports', { method: 'POST', body: JSON.stringify({
  user_id: 'user_123',
  user_data: {...},
  risks: {...},
  explanations: {...}
})})
```

---

## REPORT RETRIEVAL (3 → 1)

### OLD: /api/reports/<session_id>
```
GET /api/reports/<session_id>
```
**Status:** ❌ REMOVED (use new endpoint below)

### OLD: /api/get-reports
```
GET /api/get-reports?user_id=X
```
**Status:** ❌ REMOVED (use new endpoint below)

### OLD: /api/results
```
GET /api/results
GET /api/results/by-name/<name>
DELETE /api/results/clear
```
**Status:** ❌ REMOVED (use new endpoint below)

### NEW: GET /api/reports
```
GET  /api/reports?user_id=X&limit=10&offset=0
GET  /api/reports/:id
DELETE /api/reports/:id
GET  /api/reports/latest?user_id=X
```
**Status:** ✅ ACTIVE - Consolidates all report retrieval into RESTful pattern

**Migration Example:**
```javascript
// OLD CODE:
fetch('/api/get-reports?user_id=user_123')

// NEW CODE:
fetch('/api/reports?user_id=user_123')
```

---

## REPORT DOWNLOAD (1 → 0)

### OLD: /api/download-report/<id>
```
GET /api/download-report/<id>
```
**Status:** ❌ REMOVED - Use GET /api/reports/:id for data

**Note:** PDF generation can be handled via GET /api/reports/:id/pdf (future enhancement)

---

## REPORT COMPARISON (1 → 1)

### OLD: /api/compare-reports
```
GET /api/compare-reports?user_id=X&report_id1=1&report_id2=2
```
**Status:** ⚠️ MOVED (same functionality)

### NEW: GET /api/dashboard/compare
```
GET /api/dashboard/compare?user_id=X&report_id1=1&report_id2=2
```
**Status:** ✅ ACTIVE - Moved under dashboard namespace

**Migration:**
```javascript
// OLD:
fetch('/api/compare-reports?user_id=user_123')

// NEW:
fetch('/api/dashboard/compare?user_id=user_123')
```

---

## DASHBOARD & MONITORING (5 → 3)

### OLD: /api/monitor/history
```
GET /api/monitor/history?user_id=X
```
**Status:** ❌ REMOVED (use new endpoint below)

### OLD: /api/monitor/latest
```
GET /api/monitor/latest?user_id=X
```
**Status:** ❌ REMOVED (use GET /api/reports/latest instead)

### NEW: Dashboard Endpoints
```
GET  /api/dashboard?user_id=X
GET  /api/dashboard/trends?user_id=X&days=30
GET  /api/dashboard/compare?user_id=X
```
**Status:** ✅ ACTIVE

---

## MEDICATIONS (4 → 4 standardized)

### OLD: /api/medications/add
```
POST /api/medications/add
```
**Status:** ❌ REMOVED

### OLD: /api/medications/list
```
GET /api/medications/list?user_id=X
```
**Status:** ❌ REMOVED

### OLD: /api/medications/mark-taken
```
POST /api/medications/mark-taken
```
**Status:** ❌ REMOVED

### OLD: /api/medications
```
GET  /api/medications?user_id=X
POST /api/medications
```
**Status:** ❌ REMOVED (unclear dual-purpose)

### NEW: Standardized Medication Endpoints
```
GET    /api/medications?user_id=X
POST   /api/medications
DELETE /api/medications/:id
POST   /api/medications/:id/taken
```
**Status:** ✅ ACTIVE - Now follows RESTful pattern

**Migration Examples:**
```javascript
// OLD: Add medication
fetch('/api/medications/add', { method: 'POST', body: JSON.stringify(data) })
// NEW:
fetch('/api/medications', { method: 'POST', body: JSON.stringify(data) })

// OLD: List medications
fetch('/api/medications/list?user_id=user_123')
// NEW:
fetch('/api/medications?user_id=user_123')

// OLD: Mark taken
fetch('/api/medications/mark-taken', { method: 'POST', body: JSON.stringify({
  user_id: 'user_123',
  medication_id: 42
})})
// NEW:
fetch('/api/medications/42/taken', { method: 'POST', body: JSON.stringify({
  user_id: 'user_123'
})})
```

---

## REMINDERS (1 → 2)

### OLD: /api/reminders
```
GET /api/reminders?user_id=X
```
**Status:** ⚠️ MAINTAINED (same endpoint)

### OLD: /api/health-plan/reminders
```
POST /api/health-plan/reminders
```
**Status:** ❌ REMOVED (consolidated below)

### NEW: Unified Reminder Endpoints
```
GET    /api/reminders?user_id=X
POST   /api/reminders
POST   /api/reminders/:id/complete
```
**Status:** ✅ ACTIVE - Consolidated reminder management

---

## ACTIVITY TRACKING (4 → 3)

### OLD: /api/daily-activity/log
```
POST /api/daily-activity/log
```
**Status:** ❌ REMOVED

### OLD: /api/daily-activity/today
```
GET /api/daily-activity/today?user_id=X
```
**Status:** ❌ REMOVED

### OLD: /api/daily-activity/week
```
GET /api/daily-activity/week?user_id=X
```
**Status:** ❌ REMOVED

### OLD: /api/activity-tracking/update
```
POST /api/activity-tracking/update
```
**Status:** ❌ REMOVED (redundant with /api/daily-activity/log)

### NEW: Consolidated Activity Endpoints
```
POST /api/activity/log
GET  /api/activity/today?user_id=X&date=2026-04-19
GET  /api/activity/week?user_id=X
```
**Status:** ✅ ACTIVE - Under /api/activity namespace

**Migration:**
```javascript
// OLD:
fetch('/api/daily-activity/log', { method: 'POST', body: JSON.stringify(data) })
// NEW:
fetch('/api/activity/log', { method: 'POST', body: JSON.stringify(data) })
```

---

## HEALTH PLAN (3 → 2)

### OLD: /api/health-plan/latest
```
GET /api/health-plan/latest?user_id=X
```
**Status:** ❌ REMOVED

### OLD: /api/health-plan/daily
```
POST /api/health-plan/daily
```
**Status:** ❌ REMOVED (consolidated)

### OLD: /api/health-plan/diet
```
POST /api/health-plan/diet
```
**Status:** ❌ REMOVED (consolidated)

### NEW: Unified Health Plan Endpoints
```
GET  /api/health-plan?user_id=X
POST /api/health-plan
```
**Status:** ✅ ACTIVE

**Migration:**
```javascript
// OLD: Get latest plan with daily recommendations
fetch('/api/health-plan/latest?user_id=user_123')
// NEW:
fetch('/api/health-plan?user_id=user_123')

// OLD: Get diet plan
fetch('/api/health-plan/diet', { method: 'POST', body: JSON.stringify(data) })
// NEW: (included in GET /api/health-plan with include_diet=true)
fetch('/api/health-plan?user_id=user_123&include_diet=true')
```

---

## DOCUMENT UPLOAD (2 → 1)

### OLD: /api/parse-report
```
POST /api/parse-report
```
**Status:** ❌ REMOVED (from upload_routes.py)

### NEW: POST /api/reports/upload
```
POST /api/reports/upload
```
**Status:** ✅ ACTIVE

**Migration:**
```javascript
// OLD:
fetch('/api/parse-report', { method: 'POST', body: formData })
// NEW:
fetch('/api/reports/upload', { method: 'POST', body: formData })
```

---

## DEBUG/UTILITY ENDPOINTS (3 → 0)

### OLD: /verify-server-fresh
```
GET /verify-server-fresh
```
**Status:** ❌ REMOVED (debug only)

### OLD: /testupload
```
GET  /testupload
POST /testupload
```
**Status:** ❌ REMOVED (debug only)

### OLD: /model-check
```
GET /model-check
```
**Status:** ❌ REMOVED (debug only)

---

## MAINTAINED ENDPOINTS (Keep these - not part of refactor)

```
✅ GET  /dashboard              - Template serving
✅ GET  /home                   - Template serving
✅ GET  /health-risk-predictor  - Template serving
✅ GET  /ai-disease-predictor   - Template serving
✅ GET  /health-history         - Template serving
✅ GET  /health-plan-medication - Template serving
✅ GET  /css/<path>             - Static files
✅ GET  /metadata               - Server info
✅ GET  /health                 - Health check
✅ GET  /api                    - API documentation
```

---

## NEW STATUS ENDPOINTS

### ✅ NEW: GET /api
```
API Documentation and endpoint listing
```

### ✅ NEW: GET /api/docs
```
OpenAPI/Swagger documentation
```

### ✅ NEW: GET /health
```
Health check with database status
```

### ✅ NEW: GET /metadata
```
Server metadata and configuration
```

---

## BACKWARD COMPATIBILITY

Certain old endpoints have forwarding shims in `app_refactored.py`:
- ✅ `POST /api/health-risk` → forwards to `/api/predict`
- ✅ `POST /api/save-report` → forwards to `/api/reports`
- ✅ `GET /api/get-reports` → forwards to `/api/reports`

**These forwarding shims will be removed in v3.0**

---

## RESPONSE FORMAT STANDARDIZATION

All responses now follow this standard format:

```json
{
  "status": "success|error|partial",
  "message": "Human-readable message",
  "data": {
    // actual response data
  },
  "timestamp": "2026-04-19T07:12:28Z",
  "errors": ["error1", "error2"]
}
```

**Benefits:**
- Consistent error handling
- Easy client-side processing
- Timestamp tracking
- Pagination support
- Metadata inclusion

---

## IMPLEMENTATION CHECKLIST

- [x] Create unified service layer (PredictionService, ReportService, etc.)
- [x] Create standardized response schemas
- [x] Create consolidated route blueprints
- [x] Create unified Flask application
- [ ] Update frontend to use new endpoints
- [ ] Test all endpoints
- [ ] Remove old app.py when migration complete
- [ ] Update API documentation
- [ ] Deploy new backend

---

## HOW TO USE

### Start New Backend
```bash
cd backend
python app_refactored.py
```

### View API Documentation
```
GET http://localhost:5000/api
```

### Test Endpoint
```bash
curl -X POST http://localhost:5000/api/predict \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_123",
    "glucose": 120,
    "blood_pressure": "130/80",
    "bmi": 28
  }'
```

---

## FRONTEND MIGRATION REQUIRED

Update these frontend files to use new endpoints:

1. **unified-health-dashboard.html**
   - `/api/health-risk` → `/api/predict`
   - `/api/save-report` → `/api/reports`

2. **ai-disease-predictor.html**
   - `/api/health-risk` → `/api/predict`
   - `/api/save-report` → `/api/reports`

3. **health-history.html**
   - `/api/get-reports` → `/api/reports`

4. **health-plan-medication.html**
   - `/api/health-plan/latest` → `/api/health-plan`

See `RESPONSE_FORMAT_CHANGES.md` for detailed response format changes required.
