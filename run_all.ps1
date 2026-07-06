# Smart Bharat Launcher
# Runs backend and frontend servers

Clear-Host
Write-Host "==========================================================" -ForegroundColor Green
Write-Host "   Smart Bharat -- AI-Powered Civic Companion Launcher     " -ForegroundColor Green
Write-Host "==========================================================" -ForegroundColor Green
Write-Host ""

Write-Host "Starting Flask Backend Server on Port 5000..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd backend; .\.venv\Scripts\python app.py" -WindowStyle Normal

Write-Host "Starting Frontend HTTP Server on Port 3000..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "python -m http.server 3000 --directory frontend" -WindowStyle Normal

Write-Host "Launching web companion in default browser..." -ForegroundColor Yellow
Start-Sleep -Seconds 3
Start-Process "http://localhost:3000"

Write-Host ""
Write-Host "Smart Bharat is running!" -ForegroundColor Green
Write-Host "Frontend URL: http://localhost:3000" -ForegroundColor DarkCyan
Write-Host "Backend API:  http://localhost:5000" -ForegroundColor DarkCyan
Write-Host ""
Write-Host "To stop the servers, close the spawned terminal windows." -ForegroundColor Gray
Write-Host ""
