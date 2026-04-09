# Health Risk Prediction - Results Storage & Admin Guide

## Overview
The Unified Health Dashboard automatically saves all prediction results. Users can upload a health report and get predictions for diabetes, heart disease, and skin conditions all in one interface.

---

## For Users (Patients)

### How to Use Unified Health Dashboard

1. **Open** the Unified Dashboard: `unified-health-dashboard.html`
   - Single interface for all health predictions
   - Supports: Diabetes, Heart Disease, and Skin Disease predictions

2. **Enter Your Name** (Required for saving results)
   - This field is mandatory to save your results
   - Used to track which patient completed which tests

3. **Upload Health Report**
   - Open either the Diabetes page or Heart page
   - You can run BOTH tests separately and each result is saved

4. **Fill in Your Health Information**
   - Complete all required fields with your health metrics
   - Different fields appear based on the selected model

   **Diabetes Test Fields:**
   - Glucose, BMI, Age, Pregnancies

   **Heart Disease Test Fields:**
   - Age, Sex, Chest Pain Type
   - Resting Blood Pressure, Cholesterol
   - Fasting Blood Sugar, EKG Results
   - Maximum Heart Rate, Exercise Induced Angina
   - ST Depression, Slope, Vessels, Thal

5. **Click "Predict"**
   - System analyzes your data
   - Shows risk level: **Low, Moderate, or High**
   - Returns percentage probability

6. **Results Automatically Saved**
   - Your name + disease type + results saved
   - Timestamp recorded
   - Can test multiple times (each saves separately)

---

## For Admins

### Access Health Results Dashboard

#### Option 1: Admin Results Page
- **URL:** `admin-results.html`
- Dedicated page for viewing all health predictions
- Real-time statistics and filtering

#### Option 2: Admin Dashboard
- **URL:** `admin.html`
- Click "Health Results" tab in the admin panel
- Integrated with other admin functions

### What You Can See

#### Statistics Panel
- **Total Tests:** Number of all predictions recorded
- **Diabetes Tests:** Count of diabetes predictions
- **Heart Tests:** Count of heart predictions
- **High Risk Cases:** Patients with ≥70% probability

#### Results Table
Shows for each test:
- **Patient Name:** Who took the test
- **Disease Type:** Diabetes or Heart (with color badges)
- **Risk Probability:** Percentage likelihood
- **Risk Level:** Low (<30%), Moderate (30-70%), High (≥70%)
- **Test Date & Time:** When test was taken
- **Details Button:** View input values used for prediction

#### Search & Filter
- **Search by Name:** Find specific patient results
- **Refresh Button:** Reload latest data from server
- **Clear All Button:** Delete all saved results (requires confirmation)

#### View Details
Click "Details" button to expand and see:
- Exact prediction value (0 or 1)
- All input health metrics used in calculation
- Detailed analysis information

---

## Data Storage

### Storage Location
- Results saved in: `backend/results/health_results.json`
- File is created automatically on first prediction
- JSON format for easy backup and analysis

### Result Data Structure
```json
{
  "name": "John Doe",
  "disease": "diabetes",
  "timestamp": "2026-02-11 19:52:51",
  "prediction": 0,
  "probability": 0.02,
  "inputs": {
    "Age": 45,
    "Glucose": 120,
    "BloodPressure": 70,
    ...
  }
}
```

### Backup Recommendations
- Regularly backup `backend/results/health_results.json`
- Server maintains file, no database setup required
- Pure JSON = human-readable and portable

---

## Risk Level Interpretation

### Low Risk (<30% Probability)
- ✅ Unlikely to have the disease
- Maintain current healthy lifestyle
- No urgent action needed

### Moderate Risk (30-70% Probability)
- ⚠️ Moderate likelihood
- Recommend further testing/medical consultation
- Monitor health more closely

### High Risk (≥70% Probability)
- 🚨 High likelihood
- Urgent consultation with healthcare professional needed
- Consider immediate medical evaluation

---

## Important Notes

⚠️ **Disclaimer:**
- This AI tool is for educational and screening purposes only
- Not a substitute for professional medical diagnosis
- Always consult healthcare professionals for medical decisions
- Results based on entered data accuracy

✅ **Best Practices:**
- Ensure accurate health measurements (use medical equipment)
- Review results with healthcare provider
- Test multiple times to track health changes
- Maintain patient privacy and confidentiality

---

## Technical Details

### API Endpoints
- `GET /api/results` — Retrieve all saved results
- `GET /api/results/by-name/<name>` — Get results by patient name
- `DELETE /api/results/clear` — Clear all results
- `POST /predict` — Make a prediction (includes `user_name` field)

### Models Used
- **Diabetes:** Logistic Regression (Pima Indians dataset, 8 features)
- **Heart:** Logistic Regression (UCI Cleveland dataset, 13 features)
- Accuracy: ~75-82% (models trained on historical health data)

### System Requirements
- Flask server running on `http://127.0.0.1:5000`
- JavaScript enabled in browser
- JSON file storage (no database needed)

---

## Troubleshooting

### "Error loading results"
**Problem:** Backend unavailable  
**Solution:** Ensure Flask server is running: `python backend/app.py`

### Results not saving
**Problem:** User name field empty  
**Solution:** Enter name when prompted (required field)

### Can't see test results in admin
**Problem:** Results loading slowly  
**Solution:** Click "Refresh" button or wait a few seconds

### Need to delete one result
**Problem:** Only "Clear All" option available  
**Solution:** Manually edit `backend/results/health_results.json` and remove the entry

---

## Support
- Ensure backend Flask server is running
- Check browser console (F12) for JavaScript errors
- Verify network connectivity to `http://127.0.0.1:5000`
- Check file permissions for `backend/results/` folder

---

**Last Updated:** February 11, 2026  
**Features:** Result Storage, Admin Dashboard, Multi-Disease Support
