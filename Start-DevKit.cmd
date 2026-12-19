@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONDONTWRITEBYTECODE=1
where git >nul 2>&1 || goto missing
py -3 -c "import tkinter,tomllib" >nul 2>&1
if not errorlevel 1 (
    py -3 desktop.py
    goto done
)
python -c "import tkinter,tomllib" >nul 2>&1 || goto missing
python desktop.py
:done
if errorlevel 1 pause
exit /b
:missing
echo Install Git and Python 3.11 or newer with Tcl/Tk, then reopen this file.
pause
exit /b 1
