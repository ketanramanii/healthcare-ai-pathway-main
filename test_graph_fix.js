// Simple JavaScript validation for raw chart data handling.

const CHART_RANGES = {
  risk: { min: 0, max: 1 },
  bp: { min: 80, max: 200 },
  glucose: { min: 50, max: 200 },
  bmi: { min: 10, max: 50 }
};

function roundToTwo(value) {
  if (value === null || value === undefined || value === '') return null;
  const number = Number(value);
  if (!Number.isFinite(number)) return null;
  return Number(number.toFixed(2));
}

function chartValues(values) {
  return Array.isArray(values) ? values.map(roundToTwo) : [];
}

function shouldShowGraph(chartData) {
  return Array.isArray(chartData?.dates) && chartData.dates.length >= 3;
}

function buildChartDatasets(chartData) {
  if (!shouldShowGraph(chartData)) {
    return { showGraph: false, message: 'At least 3 saved assessments are needed to show graphs' };
  }

  return {
    showGraph: true,
    charts: {
      risk: {
        yRange: CHART_RANGES.risk,
        values: chartValues(chartData.risk_scores)
      },
      glucose: {
        yRange: CHART_RANGES.glucose,
        values: chartValues(chartData.glucose)
      },
      bp: {
        yRange: CHART_RANGES.bp,
        values: chartValues(chartData.bp_systolic)
      },
      bmi: {
        yRange: CHART_RANGES.bmi,
        values: chartValues(chartData.bmi)
      }
    }
  };
}

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

function testGraphLogic() {
  console.log('Testing raw chart data logic...');

  const mockApiData = {
    dates: [
      '2026-04-19T02:09:54',
      '2026-04-19T02:30:31',
      '2026-04-19T02:35:04'
    ],
    risk_scores: [0.24, 0.33, 0.29],
    glucose: [100.128, 85, 129.987],
    bp_systolic: [120.333, 150, 135.5],
    bmi: [25, 35.555, 40.999]
  };

  const datasets = buildChartDatasets(mockApiData);

  assert(datasets.showGraph === true, 'Expected graph to render with 3 points');
  assert(datasets.charts.risk.values[0] === 0.24, 'Risk value should be in decimal (0-1) format');
  assert(datasets.charts.risk.values[1] === 0.33, 'Risk value should show proper decimal variation');
  assert(datasets.charts.risk.values[2] === 0.29, 'Risk value should display as decimal');
  assert(datasets.charts.glucose.values[0] === 100.13, 'Glucose should round to 2 decimals');
  assert(datasets.charts.bp.values[0] === 120.33, 'BP should round to 2 decimals and show variation');
  assert(datasets.charts.bp.values[1] === 150, 'BP systolic should show increased value');
  assert(datasets.charts.bmi.values[1] === 35.55, 'BMI should round to 2 decimals');
  assert(datasets.charts.bp.values[2] === 135.5, 'BP should show third data point');

  assert(datasets.charts.risk.yRange.min === 0 && datasets.charts.risk.yRange.max === 1, 'Risk range must be 0-1 (decimal format)');
  assert(datasets.charts.bp.yRange.min === 80 && datasets.charts.bp.yRange.max === 200, 'BP range must be 80-200');
  assert(datasets.charts.glucose.yRange.min === 50 && datasets.charts.glucose.yRange.max === 200, 'Glucose range must be 50-200');
  assert(datasets.charts.bmi.yRange.min === 10 && datasets.charts.bmi.yRange.max === 50, 'BMI range must be 10-50');

  const shortData = {
    dates: ['2026-04-19T02:09:54', '2026-04-19T02:30:31'],
    risk_scores: [20, 25],
    glucose: [100, 105],
    bp_systolic: [120, 122],
    bmi: [25, 26]
  };
  const shortResult = buildChartDatasets(shortData);
  assert(shortResult.showGraph === false, 'Expected message instead of graph with fewer than 3 points');

  console.log('All graph data tests passed.');
}

testGraphLogic();
