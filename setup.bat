@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
    py -3.14 -m venv .venv || exit /b 1
)
set "KYC_PYTHON=.venv\Scripts\python.exe"
"%KYC_PYTHON%" -c "import struct, sys; assert sys.version_info[:3] == (3, 14, 6) and struct.calcsize('P') == 8, sys.version" || exit /b 1
"%KYC_PYTHON%" -m pip install --only-binary=:all: -r requirements.txt || exit /b 1
"%KYC_PYTHON%" -m pip check || exit /b 1
"%KYC_PYTHON%" -c "import database.store; import mysql.connector, dotenv, sklearn, nbclient, fastapi, uvicorn" || exit /b 1
"%KYC_PYTHON%" -m ipykernel install --prefix .venv --name kyc-garden --display-name "Python (KYC Garden)"
exit /b %errorlevel%
