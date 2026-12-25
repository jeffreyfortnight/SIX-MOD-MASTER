@echo off
setlocal
cd /d "%~dp0"
set ELECTRON_BUILDER_COMPRESSION_LEVEL=3
call npm ci || goto fail
call npm run build || goto fail
call npx electron-builder --win --x64 || goto fail
echo Done: release\SIX-Radio-Editor.exe
pause
exit /b 0
:fail
echo Build failed. Check the output above.
pause
exit /b 1
