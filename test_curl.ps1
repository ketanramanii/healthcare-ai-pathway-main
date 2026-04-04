#!/usr/bin/env powershell
# Test API with curl

Write-Host "Testing /api/parse-report endpoint with curl..."

# Create a test file
$testFile = "test_curl_report.txt"
@"
Blood Pressure: 120/80 mmHg
Glucose: 100 mg/dL
HbA1c: 5.8%
"@ | Out-File $testFile -Encoding UTF8

try {
    Write-Host "Sending POST request..."
    $response = curl.exe -X POST `
        -F "file=@$testFile" `
        http://127.0.0.1:5000/api/parse-report `
        -v 2>&1
    
    Write-Host "Response:"
    Write-Host $response
}
finally {
    Remove-Item $testFile -Force -ErrorAction SilentlyContinue
}
