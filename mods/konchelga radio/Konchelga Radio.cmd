@echo off
setlocal
cd /d "%~dp0studio"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

rem Try "python" from PATH first, but only if it actually starts and is 3.10+.
for %%P in (python.exe) do if exist "%%~$PATH:P" (
  "%%~$PATH:P" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
  if not errorlevel 1 (
    "%%~$PATH:P" run.py %*
    goto :done
  )
)

rem Fallback: the Windows py launcher.
py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if not errorlevel 1 (
  py -3 run.py %*
  goto :done
)

echo Python 3.10+ not found. Install Python from https://www.python.org/ and run again.
pause
:done
endlocal
