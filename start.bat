@echo off
echo ========================================
echo   VMAIL - Starting Application
echo ========================================
echo.

echo [1/2] Starting Backend (FastAPI)...
cd /d "%~dp0backend"
start "VMAIL Backend" cmd /k "python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

echo [2/2] Starting Frontend (Vite)...
timeout /t 3 /nobreak >nul
cd /d "%~dp0frontend"
start "VMAIL Frontend" cmd /k "npm run dev"

cd /d "%~dp0"

echo.
echo ========================================
echo   VMAIL is starting!
echo ========================================
echo   Backend:  http://localhost:8000
echo   Frontend: http://localhost:5173
echo   API Docs: http://localhost:8000/docs
echo ========================================
echo.
pause
