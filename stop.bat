@echo off
echo Stopping VMAIL services...

for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do taskkill /PID %%a /F 2>nul
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5173 ^| findstr LISTENING') do taskkill /PID %%a /F 2>nul

taskkill /FI "WindowTitle eq VMAIL Backend*" /T /F 2>nul
taskkill /FI "WindowTitle eq VMAIL Frontend*" /T /F 2>nul

echo Done.
