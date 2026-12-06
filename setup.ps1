$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = '.\.venv\Scripts\python.exe'
if (!(Test-Path $python)) {
    & py -3.14 -m venv .venv
    if ($LASTEXITCODE) { throw 'Install 64-bit Python 3.14.6 and retry setup.' }
}
& $python -c "import struct, sys; assert sys.version_info[:3] == (3,14,6) and struct.calcsize('P') == 8, sys.version"
if ($LASTEXITCODE) { throw 'This project expects a Python 3.14.6 virtual environment.' }
& $python -m pip install --only-binary=:all: -r requirements.txt
if ($LASTEXITCODE) { throw 'Wheel installation failed. Check the package index and interpreter version.' }
& $python -m pip check
if ($LASTEXITCODE) { throw 'Dependency conflict.' }
& $python -c "import database.store; import mysql.connector, dotenv, sklearn, scipy, seaborn, matplotlib, nbclient, nbformat, ipykernel, jupyterlab, fastapi, uvicorn, pytest, httpx; from kyc_core import initialize_directories; initialize_directories()"
if ($LASTEXITCODE) { throw 'Environment verification failed.' }
& $python -m ipykernel install --prefix .venv --name kyc-garden --display-name 'Python (KYC Garden)'
if ($LASTEXITCODE) { throw 'Kernel installation failed.' }
