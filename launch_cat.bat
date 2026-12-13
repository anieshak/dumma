@echo off
cd /d "%~dp0"
python -c "import PyQt6" 2>nul
if errorlevel 1 (
    echo Installing PyQt6...
    pip install -r requirements.txt
)
start "" pythonw desktop_cat.py
