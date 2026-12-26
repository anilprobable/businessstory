@echo off
REM BusinessStory AI Studio V1.4 — Windows One-Click Dashboard Launcher (DEMO MODE)
setlocal
cd /d "%~dp0"
powershell -ExecutionPolicy Bypass -File "%~dp0start_dashboard.ps1"
endlocal
