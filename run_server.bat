@echo off
REM Starts the Early Disease Prediction and Classification System on port 56000.
cd /d "%~dp0"
echo Open  http://127.0.0.1:56000/accounts/login/  in your browser.
python manage.py runserver 56000
pause
