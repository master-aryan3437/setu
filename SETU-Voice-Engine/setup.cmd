@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv
.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt || exit /b 1
.venv\Scripts\python.exe download.py || exit /b 1
.venv\Scripts\python.exe download_indic.py || exit /b 1
echo Voice engine ready.
