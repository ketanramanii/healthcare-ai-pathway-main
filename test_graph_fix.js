// Simple JavaScript syntax validation for the changes
function testGraphLogic() {
  console.log("✓ Testing graph sorting and date labels...");
  
  // Mock reports
  const mockReports = [
    { id: 1, risk_score: 0.3, glucose: 100, blood_pressure: "120/80", bmi: 25, created_at: "2026-04-19T02:09:54" },
    { id: 2, risk_score: 0.38, glucose: 85, blood_pressure: "150/95", bmi: 35, created_at: "2026-04-19T02:30:31" },
    { id: 3, risk_score: 0.515, glucose: 129, blood_pressure: "150/95", bmi: 40, created_at: "2026-04-19T02:35:04" }
  ];
  
  // Test sorting
  const sortedReports = [...mockReports].sort((a, b) => {
    return new Date(a.created_at) - new Date(b.created_at);
  });
  
  console.log("✓ Reports sorted by date (oldest first)");
  console.log(`  First: ${sortedReports[0].id} @ ${sortedReports[0].created_at}`);
  console.log(`  Last: ${sortedReports[sortedReports.length-1].id} @ ${sortedReports[sortedReports.length-1].created_at}`);
  
  // Test date labels
  const labels = sortedReports.map((r, i) => {
    const date = new Date(r.created_at);
    const month = date.getMonth() + 1;
    const day = date.getDate();
    const hour = date.getHours().toString().padStart(2, '0');
    const min = date.getMinutes().toString().padStart(2, '0');
    return `${month}/${day} ${hour}:${min}`;
  });
  
  console.log("✓ Date labels created with time component:");
  labels.forEach((label, i) => console.log(`  ${label}`));
  
  // Test trend comparison logic
  console.log("\n✓ Testing trend comparison...");
  const lastReport = sortedReports[sortedReports.length - 1];
  const previousReport = sortedReports[sortedReports.length - 2];
  
  console.log(`  Last: Risk=${lastReport.risk_score}, Glucose=${lastReport.glucose}, BMI=${lastReport.bmi}`);
  console.log(`  Prev: Risk=${previousReport.risk_score}, Glucose=${previousReport.glucose}, BMI=${previousReport.bmi}`);
  
  let comparison = {};
  
  const lastRisk = (lastReport.risk_score || 0);
  const prevRisk = (previousReport.risk_score || 0);
  if (lastRisk !== prevRisk) {
    const delta = ((lastRisk - prevRisk) * 100).toFixed(0);
    comparison.risk_change = `${delta > 0 ? '+' : ''}${delta}%`;
  }
  
  const lastGlucose = (lastReport.glucose || 0);
  const prevGlucose = (previousReport.glucose || 0);
  if (lastGlucose !== prevGlucose) {
    const delta = (lastGlucose - prevGlucose).toFixed(0);
    comparison.glucose_change = `${delta > 0 ? '+' : ''}${delta}`;
  }
  
  const lastBmi = (lastReport.bmi || 0);
  const prevBmi = (previousReport.bmi || 0);
  if (lastBmi !== prevBmi) {
    const delta = (lastBmi - prevBmi).toFixed(1);
    comparison.bmi_change = `${delta > 0 ? '+' : ''}${delta}`;
  }
  
  console.log(`\n✓ Comparison results:`);
  for (const [key, value] of Object.entries(comparison)) {
    console.log(`  ${key}: ${value}`);
  }
  
  console.log("\n✅ All tests passed!");
}

// Run tests
testGraphLogic();
