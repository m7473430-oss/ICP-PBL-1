@echo off
cd /d "%~dp0"
if not exist app.py (echo Please right-click the zip and choose Extract All first. & pause & exit /b)
set PY=python
where py >nul 2>nul && set PY=py
%PY% --version >nul 2>nul || (echo Python is not installed. Get it from python.org and run this again. & pause & exit /b)
echo Preparing the app. The first time can take a few minutes...
%PY% -m pip install -r requirements.txt || (echo Installation failed. Check your internet and send a screenshot. & pause & exit /b)
%PY% -m streamlit run app.py
pause
