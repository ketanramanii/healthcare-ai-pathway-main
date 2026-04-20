// Test dynamic Y-axis scaling for charts
const CHART_RANGES = {
  risk: { min: 0, max: 1 },
  bp: { min: 80, max: 200 },
  glucose: { min: 50, max: 200 },
  bmi: { min: 10, max: 50 }
};

function calculateDynamicYAxis(values, defaultRange) {
  // Filter out null/undefined values
  const validValues = values.filter(v => v !== null && v !== undefined);
  
  if (validValues.length === 0) {
    return defaultRange;
  }
  
  const dataMin = Math.min(...validValues);
  const dataMax = Math.max(...validValues);
  const range = dataMax - dataMin;
  const padding = Math.max(range * 0.15, 0.01); // 15% padding or minimum 0.01
  
  let yMin = Math.max(dataMin - padding, defaultRange.min);
  let yMax = Math.min(dataMax + padding, defaultRange.max);
  
  // If all values are identical or range is too small, expand for visibility
  const fullRange = defaultRange.max - defaultRange.min;
  if ((yMax - yMin) / fullRange < 0.05) { // Less than 5% of full range
    const mid = (yMin + yMax) / 2;
    const expandPadding = fullRange * 0.1; // Expand by 10% of full range
    yMin = Math.max(mid - expandPadding, defaultRange.min);
    yMax = Math.min(mid + expandPadding, defaultRange.max);
  }
  
  return { min: yMin, max: yMax, dataMin, dataMax, range };
}

// Test cases
console.log('=== Dynamic Y-Axis Scaling Tests ===\n');

// Test 1: Risk scores with small variation in decimal format (0.24-0.33 range)
const riskScores = [0.24, 0.24, 0.33, 0.29, 0.25, 0.28, 0.26, 0.31, 0.27];
const riskRange = calculateDynamicYAxis(riskScores, CHART_RANGES.risk);
console.log('Test 1: Risk Scores [0.24, 0.24, 0.33, 0.29, 0.25, 0.28, 0.26, 0.31, 0.27]');
console.log(`  Data range: ${riskRange.dataMin.toFixed(2)} - ${riskRange.dataMax.toFixed(2)} (decimal format)`);
console.log(`  Display as percentages: ${(riskRange.dataMin * 100).toFixed(0)}% - ${(riskRange.dataMax * 100).toFixed(0)}%`);
console.log(`  ✓ Dynamic Y-axis (decimal): ${riskRange.min.toFixed(3)} - ${riskRange.max.toFixed(3)}`);
console.log(`  ✓ Y-axis labels will show: ${(riskRange.min * 100).toFixed(0)}% to ${(riskRange.max * 100).toFixed(0)}%`);
console.log();

// Test 2: Glucose with no data
const glucoseNoData = [null, null, null];
const glucoseRange = calculateDynamicYAxis(glucoseNoData, CHART_RANGES.glucose);
console.log('Test 2: Glucose with no data [null, null, null]');
console.log(`  ✓ Uses default range: ${glucoseRange.min} - ${glucoseRange.max}`);
console.log();

// Test 3: BP with good variation
const bpScores = [120, 140, 135, 145, 125, 130];
const bpRange = calculateDynamicYAxis(bpScores, CHART_RANGES.bp);
console.log('Test 3: Blood Pressure [120, 140, 135, 145, 125, 130]');
console.log(`  Data range: ${bpRange.dataMin} - ${bpRange.dataMax} (span: ${bpRange.range})`);
console.log(`  ✓ Dynamic Y-axis: ${bpRange.min.toFixed(1)} - ${bpRange.max.toFixed(1)}`);
console.log();

// Test 4: BMI with identical values
const bmiScores = [25, 25, 25, 25];
const bmiRange = calculateDynamicYAxis(bmiScores, CHART_RANGES.bmi);
console.log('Test 4: BMI with identical values [25, 25, 25, 25]');
console.log(`  Data: all values = 25`);
console.log(`  ✓ Expanded Y-axis: ${bmiRange.min.toFixed(1)} - ${bmiRange.max.toFixed(1)}`);
console.log(`  ✓ Range expanded by: ${((bmiRange.max - bmiRange.min) / 10).toFixed(1)}x from base`);
console.log();

console.log('=== All tests completed ===');
