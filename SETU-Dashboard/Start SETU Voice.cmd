@echo off
cd /d "%~dp0"
set SETU_PORT=8780
python -u server.py --open
if errorlevel 1 pause
