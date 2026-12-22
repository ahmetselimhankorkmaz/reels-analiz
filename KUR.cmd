@echo off
cd /d "%~dp0"
py -3.12 -m venv env || (echo Python 3.12 gerekli: https://www.python.org/downloads/ & pause & exit /b)
env\Scripts\python -m pip install -r requirements.txt || (pause & exit /b)
env\Scripts\python kur.py
pause
