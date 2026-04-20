# Overall Risk Score - Percentage Display Format

## Changes Made

### 1. Chart Title Updated
**File:** `health/template/health-history.html` (Line 459)
- Changed: "Overall Risk Score" → "**Overall Risk Score (%)**"
- Shows users immediately that risk is displayed as percentage

### 2. Risk Percentage Display in Reports
**File:** `health/template/health-history.html` (Lines 509-543)
- Now displays risk as: **"Risk: 28.5% (Moderate)"**
- Formats numeric risk values to percentage with 1 decimal place
- Shows both percentage and category label
- Examples:
  - Risk Score 0.24 → "24.0% (Low)"
  - Risk Score 0.33 → "33.0% (Moderate)"
  - Risk Score 0.75 → "75.0% (High)"

### 3. Chart Tooltips Show Percentages
**File:** `health/template/health-history.html` (Lines 388-390, 406-408)
- When hovering over risk score chart points, tooltip shows: **"Overall Risk Score (%): 28.5%"**
- Other metrics still show normal format (glucose: 100.13, BP: 145, BMI: 25.0)
- Only risk scores formatted as percentages

### 4. Y-Axis Labels Show Percentages
**File:** `health/template/health-history.html` (Lines 406-411)
- Y-axis tick labels now show: "25%", "30%", "35%", etc.
- Makes it immediately clear all values are percentages
- Applies only to risk chart via `chartType === 'risk'` check

## Display Examples

### Before
```
Report #1234
Heart: 24% | Diabetes: 33% | High
```

### After
```
Report #1234
Heart: 24% | Diabetes: 33% | Risk: 28.5% (Moderate)
```

### Chart Display
- **Title:** "Overall Risk Score (%)"
- **Y-Axis:** Shows labels like "22%", "26%", "30%", "34%"
- **Tooltip on hover:** "Overall Risk Score (%): 28.5%"
- **Data Points:** Display exact percentage values

## Risk Score Calculations

Risk percentages are calculated from database decimal values (0-1 range):
- 0.24 × 100 = 24%
- 0.33 × 100 = 33%
- 0.75 × 100 = 75%

Risk Categories:
- **Low:** 0-30%
- **Moderate:** 30-60%
- **High:** 60-100%

## Impact on User Experience

✅ **Clear Communication:** Users immediately understand risk as a percentage  
✅ **Consistent Formatting:** All risk displays use percentage format  
✅ **Better Readability:** "28.5%" is more intuitive than "0.285"  
✅ **Professional Appearance:** Matches industry standard risk reporting  
✅ **No Breaking Changes:** Works with existing data and calculations  

## Testing Checklist

- [ ] View Health History page - reports show "Risk: XX.X% (Category)"
- [ ] Hover over risk chart - tooltip shows percentage
- [ ] Check Y-axis labels - show "X%", "Y%", "Z%"
- [ ] Verify chart title - shows "Overall Risk Score (%)"
- [ ] Check different risk levels - 10% (Low), 40% (Moderate), 80% (High)
- [ ] Verify no other metrics affected - glucose, BP, BMI unchanged
