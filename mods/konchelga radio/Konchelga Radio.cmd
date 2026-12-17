@echo off
setlocal
cd /d "%~dp0studio"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

where py >nul 2>nul
if not errorlevel 1 (
  py -3 run.py %*
  goto :done
)
where python >nul 2>nul
if not errorlevel 1 (
  python run.py %*
  goto :done
)
echo Python 3.10+ not found. Install Python from https://www.python.org/ and run again.
pause
:done
endlocal
