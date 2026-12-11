@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

echo [1/2] 安装依赖 fonttools + pyinstaller ...
python -m pip install --upgrade fonttools pyinstaller
if errorlevel 1 goto :err

echo [2/2] 打包单文件 exe ...
python -m PyInstaller --onefile --console --clean --noconfirm --name DumpFontNames DumpFontNames.py
if errorlevel 1 goto :err

echo.
echo 完成：dist\DumpFontNames.exe
exit /b 0

:err
echo.
echo [ERROR] 构建失败，看上面的报错。
exit /b 1
