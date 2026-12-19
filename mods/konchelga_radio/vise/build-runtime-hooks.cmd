@echo off
rem Build konchelga_runtime_hooks.asi (VISE read-only hooks plugin) with MSVC /W4 /WX.
rem Output: work\build\hooks\konchelga_runtime_hooks.asi (gitignored). Copy it to VODKA\plugins\.
setlocal
set "ROOT=%~dp0..\..\.."
set "MSVC=C:/Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC\14.44.35207"
set "SDK=C:/Program Files (x86)\Windows Kits\10"
set "INCLUDE=%MSVC%\include;%SDK%\Include\10.0.22621.0\ucrt;%SDK%\Include\10.0.22621.0\shared;%SDK%\Include\10.0.22621.0\um;%SDK%\Include\10.0.22621.0\winrt"
set "LIB=%MSVC%\lib\x64;%SDK%\Lib\10.0.22621.0\ucrt\x64;%SDK%\Lib\10.0.22621.0\um\x64"
if not exist "%ROOT%\work\build\hooks" mkdir "%ROOT%\work\build\hooks"
"%MSVC%\bin\Hostx64\x64\cl.exe" /nologo /O2 /W4 /WX /LD /I "%ROOT%\mods\konchelga_radio\vise\sdk" "%ROOT%\mods\konchelga_radio\vise\konchelga_runtime_hooks.c" /Fe:"%ROOT%\work\build\hooks\konchelga_runtime_hooks.asi" /Fo:"%ROOT%\work\build\hooks\konchelga_runtime_hooks.obj"
exit /b %ERRORLEVEL%
