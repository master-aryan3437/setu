@echo off
cd /d "%~dp0"
python -u server.py --open
if errorlevel 1 pause
