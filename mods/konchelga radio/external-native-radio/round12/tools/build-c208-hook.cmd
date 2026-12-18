@echo off
call "C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools/VC/Auxiliary/Build/vcvars64.bat" >nul
if not exist "C:/unreal_project/SIX MOD MASTER/work/session32/build" mkdir "C:/unreal_project/SIX MOD MASTER/work/session32/build"
cl /nologo /O2 /W3 /LD /I "C:/unreal_project/SIX MOD MASTER/mods/konchelga radio/native/vise/sdk" "C:/unreal_project/SIX MOD MASTER/mods/konchelga radio/native/vise/konchelga_c208_hook.c" /Fe:"C:/unreal_project/SIX MOD MASTER/work/session32/build/konchelga_c208_hook.asi" /Fo:"C:/unreal_project/SIX MOD MASTER/work/session32/build/"
exit /b %ERRORLEVEL%
