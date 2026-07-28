@echo off
setlocal

python -m pip install -U pyinstaller
if errorlevel 1 exit /b 1

python -m PyInstaller --onefile --windowed --name MarkItDownGUI app.py
if errorlevel 1 exit /b 1

echo Build complete. See dist\MarkItDownGUI.exe
