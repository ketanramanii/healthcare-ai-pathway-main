# Medication Functionality Debug Guide

## Overview
This guide will help you test and debug the two medication issues:
1. "Mark as Taken" button not working
2. Medication notifications not showing

## Setup
- Backend server running on http://127.0.0.1:5000
- Two HTML files with debugging enabled:
  - `health/template/health-plan-medication.html` - Medication management page
  - `health/template/notifications-center.html` - Notifications center page
  - `frontend_debug.html` - Standalone debug page for testing

## Testing "Mark as Taken" Button

### Method 1: Using Browser Developer Console (Recommended)

1. **Open the medication page**:
   - Go to: `http://127.0.0.1:5000/health/template/health-plan-medication.html`
   - OR navigate from your app to the medication management page

2. **Open Developer Console**:
   - Press: `F12` or `Ctrl+Shift+I` (Windows) / `Cmd+Option+I` (Mac)
   - Select the "Console" tab

3. **Check for pending medications**:
   ```javascript
   // Copy & paste this in the console
   fetch('http://127.0.0.1:5000/api/medications/today?user_id=user_1775764564097_q760wi')
     .then(r => r.json())
     .then(d => console.log('Pending:', d.medications.filter(m => m.status === 'pending')))
   ```

4. **Click the "Mark as Taken" button** on a pending medication

5. **Check the console output**:
   - You should see logs like:
     ```
     [DEBUG] markMedicationTaken called with ID: 4
     [DEBUG] Payload: {user_id: "user_1775764564097_q760wi", medication_id: 4, taken_date: "2026-04-20"}
     [DEBUG] API Response status: 200
     [DEBUG] Mark-taken success: {success: true, message: "Medication marked as taken"}
     [DEBUG] Calling loadMedications to refresh UI...
     [DEBUG] loadMedications called
     [DEBUG] Fetching from: http://127.0.0.1:5000/api/medications/today?...
     [DEBUG] Received medications: [...]
     [DEBUG] loadMedications completed
     ```

### Method 2: Using Frontend Debug Page

1. **Open the standalone debug page**:
   - Open `frontend_debug.html` in your browser (or navigate to the HTML file)
   - This provides a clean interface for testing without other page elements

2. **Load medications**:
   - Click "Refresh List" button
   - You should see all your medications listed

3. **Click "Mark as Taken"** on any pending medication:
   - Check the debug log panel at the bottom
   - Check the status messages at the top
   - Verify the medication status changes from "Pending" to "Taken"

### What to Look For

**If it works:**
- Button click is registered
- API call succeeds (status 200)
- Medication list updates
- Status changes from "Pending" to "Taken" or "⏳" to "✓"

**If it doesn't work:**
- Check the console for errors
- Look for specific error messages
- Check if loadMedications is being called
- Verify API response contains success: true

## Testing Medication Notifications

### Method 1: Using Console to Simulate

1. **Open medication page console** (see above)

2. **Get your next medication time**:
   ```javascript
   fetch('http://127.0.0.1:5000/api/medications/today?user_id=user_1775764564097_q760wi')
     .then(r => r.json())
     .then(d => {
       const pending = d.medications.filter(m => m.status === 'pending');
       console.log('Next medication time:', pending[0]?.scheduled_time);
     })
   ```

3. **Manually trigger notification polling**:
   ```javascript
   // Call the polling function directly
   pollMedicationNotifications()
   ```

4. **Check the console** for debug messages

### Method 2: Wait for Scheduled Time

1. **Note the scheduled time** of a pending medication

2. **Wait until that time arrives** (or create a test with near-future time)

3. **Monitor the console** for polling logs

4. **Watch for the alert** to appear

### Notification Debugging - Time Matching

The notification shows when:
- Current time matches medication's scheduled_time (HH:MM format)
- Medication status is "pending"
- Alert hasn't been shown yet (checked via sessionStorage)

**Debug the time matching**:
```javascript
// In console, check what times are being compared
const now = new Date();
const current = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
console.log('Current time:', current);

// Check medication scheduled times
fetch('http://127.0.0.1:5000/api/medications/today?user_id=user_1775764564097_q760wi')
  .then(r => r.json())
  .then(d => {
    d.medications.forEach(m => {
      console.log(`Med: ${m.medication_name}, Scheduled: ${m.scheduled_time}, Pending: ${m.status === 'pending'}`);
    });
  })
```

## Expected Behavior

### Mark as Taken - Expected Flow
1. User clicks button
2. API call made to `/api/medications/mark-taken`
3. Database updated
4. `loadMedications()` called
5. UI refreshes
6. Status shows "Taken" (or ✓)

### Notifications - Expected Flow
1. Page polls every 60 seconds (or when `pollMedicationNotifications()` is called)
2. Fetches medications from `/api/medications/today`
3. Checks if any pending medication's time matches current time
4. If match found and not already shown, displays alert
5. On notifications-center page, also shows in UI

## Troubleshooting

### Button Click Not Working
- [ ] Check console for JavaScript errors
- [ ] Verify user_id is set in localStorage
- [ ] Verify medication_id is being passed to function
- [ ] Check API response status code
- [ ] Check if loadMedications is being called
- [ ] Verify backend server is running

### Notifications Not Showing
- [ ] Check if polling is being called
- [ ] Verify time comparison logic in console
- [ ] Check if Notification permission is granted
- [ ] Verify sessionStorage alert key tracking
- [ ] Check if alert() is being called
- [ ] Check if medication status is "pending"

### Cross-Page Synchronization Issues
- [ ] Changes on health-plan-medication.html should reflect on notifications-center.html
- [ ] Both pages call the same API endpoints
- [ ] If changes don't sync, the issue is likely in how loadReminders/loadMedications refresh

## Test Data

**User ID**: `user_1775764564097_q760wi`
**Medications**: 
- ID 4: Aspirin 500mg at 17:26 (default: pending)
- ID 1: Aspirin 500mg at 14:37 (default: taken)

**Note**: Test data may change. Use the fetch commands above to get current data.

## API Endpoints for Manual Testing

### Get Today's Medications
```
GET http://127.0.0.1:5000/api/medications/today?user_id=user_1775764564097_q760wi
```

Response:
```json
{
  "success": true,
  "medications": [
    {
      "id": 4,
      "user_id": "user_1775764564097_q760wi",
      "medication_name": "aspirin",
      "dosage": "500",
      "scheduled_time": "17:26",
      "status": "pending"
    }
  ]
}
```

### Mark Medication as Taken
```
POST http://127.0.0.1:5000/api/medications/mark-taken
Content-Type: application/json

{
  "user_id": "user_1775764564097_q760wi",
  "medication_id": 4,
  "taken_date": "2026-04-20"
}
```

Response:
```json
{
  "success": true,
  "message": "Medication marked as taken"
}
```

## Console Log Levels

**[DEBUG]**: Normal flow information
**[ERROR]**: Error that prevents functionality
**[WARN]**: Warning but execution continues

Filter console by clicking the level indicators at the top.
