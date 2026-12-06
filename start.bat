@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
    echo Run setup.bat first.
    exit /b 1
)
echo KYC portal: http://127.0.0.1:8001/
echo Dashboard: http://127.0.0.1:8001/dashboard
echo API docs: http://127.0.0.1:8001/docs
".venv\Scripts\python.exe" -m uvicorn main:app --host 127.0.0.1 --port 8001
exit /b %errorlevel%
