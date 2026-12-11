@echo off
setlocal EnableExtensions
chcp 65001 >nul
set "SCRIPT=%~dp0DumpFontNames.py"
set "PYEXE="

rem 1) The Python bundled with DeepSeek Harness (always has fontTools).
if exist "%USERPROFILE%\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe" (
    "%USERPROFILE%\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe" -c "import fontTools" >nul 2>nul
    if not errorlevel 1 set "PYEXE=%USERPROFILE%\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
)

rem 2) The py launcher, then plain python, if they have fontTools.
if not defined PYEXE (
    py -3 -c "import fontTools" >nul 2>nul
    if not errorlevel 1 set "PYEXE=py -3"
)
if not defined PYEXE (
    python -c "import fontTools" >nul 2>nul
    if not errorlevel 1 set "PYEXE=python"
)

if not defined PYEXE (
    echo [ERROR] No Python with fontTools was found.
    echo Install it with:  python -m pip install fonttools
    echo.
    pause
    exit /b 1
)

if "%~1"=="" (
    echo Usage:
    echo   Drag one or more font files onto this .cmd file.
    echo   Or run:
    echo     DumpFontNames.cmd "C:\Windows\Fonts\msyh.ttc"
    echo     DumpFontNames.cmd "C:\Windows\Fonts\msyh.ttc" --face 0 --ids 1,4,6,16
    echo.
    pause
    exit /b 1
)

%PYEXE% "%SCRIPT%" %*
set "RC=%ERRORLEVEL%"
echo.
rem Keep the window open after a drag-and-drop run.  For scripts, set
rem DUMPFONT_NOPAUSE=1 before calling this file.
if /i not "%DUMPFONT_NOPAUSE%"=="1" pause
exit /b %RC%
