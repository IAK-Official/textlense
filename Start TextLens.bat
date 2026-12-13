@echo off
rem Starts TextLens: two windows open (backend and website), then the browser.
rem To stop TextLens, close both windows.
rem Works inside the textlens folder and next to it.
set "ROOT=%~dp0"
if exist "%~dp0textlens\backend" set "ROOT=%~dp0textlens\"
cd /d "%ROOT%backend"
start "TextLens backend" cmd /k .venv\Scripts\python.exe -m uvicorn main:app --port 8000
cd /d "%ROOT%frontend"
start "TextLens website" cmd /k npm run dev
timeout /t 12 /nobreak >nul
start "" http://localhost:3000
