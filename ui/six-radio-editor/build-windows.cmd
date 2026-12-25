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
call npx electron-builder --win --x64 --config.directories.output=release-dist || goto fail
set "RELEASE_DIR=%CD%\release-dist"
call node scripts/pack-dist.mjs || goto fail
echo Done:
echo   release-dist\SIX RADIO EDITOR\
echo   release-dist\SIX-Radio-Editor-win-x64.zip
echo   release-dist\SIX-Radio-Editor-Setup.exe
echo   release-dist\SHA256.txt
pause
exit /b 0
:fail
echo Build failed. Check the output above.
pause
exit /b 1
