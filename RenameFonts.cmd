@echo off
setlocal
if not exist "%~dp0DumpFontNames.exe" (
    echo [ERROR] DumpFontNames.exe not found next to this file.
    pause
    exit /b 1
)

rem Drag font files onto this file to rename them to their family name.
rem The exe keeps the window open by itself; set DUMPFONT_NOPAUSE=1 to skip.
"%~dp0DumpFontNames.exe" --rename --quiet %*
