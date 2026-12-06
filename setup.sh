#!/bin/bash
set -e
cd "$(dirname "$0")"

python3.14 -m venv .venv3146
.venv3146/bin/python -c 'import sys; assert sys.version_info[:3] == (3, 14, 6), sys.version'
.venv3146/bin/python -m pip install --only-binary=:all: -r requirements.txt
.venv3146/bin/python -m pip check
.venv3146/bin/python -m ipykernel install --prefix .venv3146 --name kyc-garden --display-name "Python (KYC Garden)"

echo "Setup complete. Run ./start.sh"
