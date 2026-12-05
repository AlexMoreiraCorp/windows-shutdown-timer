@echo off
cd /d "%~dp0"
python -c "import pystray" 2>nul || python -m pip install -r requirements.txt
pythonw app.py
