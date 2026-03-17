@echo off
cd /d "%~dp0"
python -m pip install flask feedparser APScheduler requests deep-translator
python app.py
pause
