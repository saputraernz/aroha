@echo off
REM Klik dua kali file ini untuk menjalankan Aroha di Windows.
cd /d "%~dp0"
set PY=python
where python >nul 2>nul
if errorlevel 1 set PY=py
%PY% -m pip install -r requirements.txt
%PY% app.py
pause
