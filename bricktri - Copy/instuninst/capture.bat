@echo off
REM ===============================================
REM Navigate to the current directory of this .bat file
REM and run Navigatio.py
REM ===============================================

REM Change directory to the folder containing this .bat file
cd /d "%~dp0"

REM Run the Python script
python captureregion.py

REM Pause to keep the window open (optional)
pause
