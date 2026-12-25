@echo off
setlocal
cd /d "%~dp0"
rem Never let host Electron/WorkBuddy shims leak into Electron or node scripts.
set "ELECTRON_RUN_AS_NODE="
set "NODE_OPTIONS="
set ELECTRON_BUILDER_COMPRESSION_LEVEL=3
call npm ci || goto fail
call npm run prepare:runtime || goto fail
call npm run build || goto fail
call npx electron-builder --win --x64 dir nsis || goto fail
call npm run pack:dist || goto fail
echo Done:
echo   release\SIX RADIO EDITOR\
echo   release\SIX-Radio-Editor-win-x64.zip
echo   release\SIX-Radio-Editor-Setup.exe
echo   release\SHA256.txt
pause
exit /b 0
:fail
echo Build failed. Check the output above.
pause
exit /b 1
