# ===================================================================
# PERMANENT FIX - Healthcare AI Dashboard Port Issues
# ===================================================================

## PROBLEM THAT WAS FIXED:
The unified dashboard and medication features were showing errors because:
1. Frontend files had hardcoded references to **port 8000** (which wasn't running)
2. Frontend files had hardcoded references to **port 5501** (which wasn't running)  
3. Only the backend on **port 5000** was actually available
4. This caused all navigation and API calls to fail

## PERMANENT SOLUTION IMPLEMENTED:

### What Changed:
1. **Fixed all hardcoded port references:** Updated all HTML files to use port 5000 instead of ports 8000 and 5501
   - ✓ health/template/unified-health-dashboard.html
   - ✓ health/template/health-plan-medication.html
   - ✓ health/template/health-risk-predictor.html
   - ✓ health/template/notifications-center.html
   - ✓ health/template/admin-results.html
   - ✓ template/unified-health-dashboard.html

2. **Added missing backend routes:** Made backend serve all frontend pages
   - ✓ `/health-history` → serves health-history.html
   - ✓ `/notifications-center` → serves notifications-center.html
   - Existing routes continue to work: `/dashboard`, `/home`, `/health-plan-medication`, etc.

3. **Architecture simplified:**
   - Everything now runs from a single backend on port 5000
   - No need for separate Live Server (port 5501) or other ports
   - All frontend navigation stays within the same server

### How It Works Now:
```
User opens browser
    ↓
http://127.0.0.1:5000/dashboard
    ↓
Backend Flask server on port 5000
    ├→ Serves HTML files (unified-health-dashboard.html, etc.)
    ├→ Serves API endpoints (/api/health-risk, /api/medications, etc.)
    └→ All navigation between pages uses port 5000
```

## HOW TO START THE SERVER:

### Option 1: Using PowerShell Script (RECOMMENDED - Easiest)
```powershell
# Run this command in PowerShell from the project root:
.\START_SERVER.ps1
```

This script will:
- Activate the Python virtual environment
- Install dependencies
- Start the backend server
- Display the URLs to access

### Option 2: Manual Start
```powershell
# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r backend/requirements.txt

# Start server
python run_server.py
```

### Option 3: Using Node Command (if you have npm)
```bash
npm start
```

## ACCESSING THE APPLICATION:

Once the server is running, open your browser and go to:

| Feature | URL |
|---------|-----|
| Unified Dashboard | http://127.0.0.1:5000/dashboard |
| Home | http://127.0.0.1:5000/home |
| Health Risk Predictor | http://127.0.0.1:5000/health-risk-predictor |
| Health Plan & Medications | http://127.0.0.1:5000/health-plan-medication |
| Notifications/Reminders | http://127.0.0.1:5000/notifications-center |
| History | http://127.0.0.1:5000/health-history |

## TROUBLESHOOTING:

### Issue: "Unified dashboard shows blank" or "medication error"
**Solution:** Make sure the backend is running on port 5000  
```powershell
# Check if port 5000 is listening:
netstat -ano | findstr "5000"
# Should show: TCP 0.0.0.0:5000 LISTENING
```

### Issue: ModuleNotFoundError
**Solution:** Install required packages  
```powershell
pip install -r backend/requirements.txt
```

### Issue: "Address already in use" port 5000
**Solution:** Port 5000 is already in use. Either:
- Stop the other process using port 5000
- Or modify backend/app.py line that says: `app.run(host='0.0.0.0', port=5000, ...)`

### Issue: Python not found
**Solution:** Install Python 3.8+ from python.org

## PERMANENT CHANGES MADE:

### Files Modified:
1. `health/template/unified-health-dashboard.html` - Fixed openHistory() redirect
2. `health/template/health-plan-medication.html` - Fixed navigation links
3. `health/template/health-risk-predictor.html` - Fixed navigation links  
4. `health/template/notifications-center.html` - Fixed navigation links
5. `health/template/admin-results.html` - Fixed navigation links
6. `template/unified-health-dashboard.html` - Fixed openHistory() redirect
7. `backend/app.py` - Added `/health-history` and `/notifications-center` routes

### Key Changes in app.py:
```python
# Added these routes:
@app.route('/health-history')
def health_history_page():
    return _serve_health_template('health-history.html')

@app.route('/notifications-center')
def notifications_center_page():
    return _serve_health_template('notifications-center.html')
```

These changes ensure the backend serves all required pages.

## WHY THIS IS PERMANENT:

1. **No hardcoded ports in frontend code** - All pages now reference port 5000 consistently
2. **Backend-only architecture** - No external Live Server or other services needed
3. **Startup script provided** - START_SERVER.ps1 handles all setup automatically
4. **All routes configured** - Backend serves all necessary HTML files

## TESTING THE FIX:

To verify everything is working:

1. Start the server: `.\START_SERVER.ps1`
2. Open browser: `http://127.0.0.1:5000/dashboard`
3. You should see the Unified Dashboard without errors
4. Click on "View History" button - should navigate to health-history
5. Click on "Reminders" - should show medication management
6. All navigation should work smoothly

## NEXT TIME YOU OPEN THE PROJECT:

Just run:
```powershell
.\START_SERVER.ps1
```

The application will start automatically without any configuration needed.

====================================================================
Version: April 18, 2026
Fixed: Permanent port issues and hardcoded URL references
====================================================================
