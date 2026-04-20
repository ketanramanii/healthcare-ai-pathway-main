# Risk Score Percentage Display - Complete Fix

## Problem Solved
The Overall Risk Score graph was showing risk values at 0% scale when they should be displayed as 20%-35% range based on actual data (0.24-0.33).

## Solution: Decimal Storage + Percentage Display

### Data Format (Backend)
**File:** `backend/app.py`

Risk scores are stored and transmitted in **decimal format (0-1 range)**:
- Database: `0.24`, `0.33`, `0.29` (decimal)
- API returns: `0.24`, `0.33`, `0.29` (unchanged)

### Display Format (Frontend)
**File:** `health/template/health-history.html`

Risk scores are formatted as **percentages only for display**:
- Chart Y-axis: `23%`, `28%`, `33%` (multiplied by 100 for labels only)
- Tooltips: `Overall Risk Score (%): 28.5%`
- Report cards: `Risk: 28.5% (Moderate)`

### Chart Ranges
**File:** `health/template/health-history.html` - Line 288

```javascript
const CHART_RANGES = {
  risk: { min: 0, max: 1 },      // Decimal format (0-1)
  bp: { min: 80, max: 200 },      // mmHg
  glucose: { min: 50, max: 200 }, // mg/dL
  bmi: { min: 10, max: 50 }       // kg/m²
};
```

## Dynamic Scaling Algorithm (Improved)

For a dataset like `[0.24, 0.24, 0.33, 0.29]`:

1. **Find data range:** min=0.24, max=0.33, range=0.09
2. **Add padding:** 0.09 × 15% = 0.0135
3. **Calculate axis:** 0.224 ≤ Y ≤ 0.344
4. **Display as:** 22% ≤ Y ≤ 34%
5. **Result:** Clear variation visible instead of flat line

## Formatting Examples

### Report Display
```
Report #4567
Age 45, male, BMI 35
Heart: 24.0% | Diabetes: 33.0% | Risk: 28.5% (Moderate)
```

### Chart Tooltip
```
Overall Risk Score (%): 28.5%
```

### Y-Axis Labels
```
34%
31%
28%
25%
22%
```

## Key Features

✅ **Decimal storage** - Preserves precision and prevents rounding errors  
✅ **Percentage display** - Users see familiar percentage format  
✅ **Dynamic scaling** - Shows variation clearly instead of flat lines  
✅ **10% unit gaps** - Y-axis shows 20%, 30%, 40%, etc. based on data  
✅ **Backward compatible** - Works with existing data without conversion  

## Technical Details

### Tooltip Formatting
**Lines 388-390** - Multiply by 100 for display:
```javascript
if (chartType === 'risk') {
  const percentage = (value * 100).toFixed(1);
  return label + ': ' + percentage + '%';
}
```

### Y-Axis Label Formatting
**Lines 406-408** - Multiply by 100 for display:
```javascript
if (chartType === 'risk') {
  return (value * 100).toFixed(0) + '%';
}
```

### Data Flow
```
Database (0.24, 0.33)
    ↓
API (0.24, 0.33) [NO conversion]
    ↓
Frontend Chart (0.24, 0.33)
    ↓
Display Layer: ×100 for labels only
    ↓
User sees: 24%, 33% with proper spacing
```

## Testing Results

✅ **Risk Score Test:** Data range 0.24-0.33 displays as 23%-34%  
✅ **Dynamic Scaling:** Properly handles 0-1 range with 5% minimum zoom  
✅ **Identical Values:** Automatic expansion when all values are the same  
✅ **Percentage Formatting:** Both labels and tooltips show % symbol  

## Files Modified

1. **backend/app.py** (Line 540-558)
   - Removed ×100 multiplication
   - Keeps risk in decimal format (0-1)

2. **health/template/health-history.html**
   - Line 288: Updated CHART_RANGES (risk: 0-1)
   - Line 322: Improved dynamic scaling algorithm
   - Line 388: Tooltip formatting (×100 for display)
   - Line 406: Y-axis label formatting (×100 for display)
   - Line 459: Chart title with "(%)" notation

3. **test_graph_fix.js**
   - Updated test data and CHART_RANGES for 0-1 format

4. **test_dynamic_scaling.js**
   - Updated algorithm and test cases for decimal format
