#!/bin/bash
set -e
cd "$(dirname "$0")"

if [ ! -x ".venv3146/bin/python" ]; then
    echo "Run ./setup.sh first."
    exit 1
fi

echo "KYC portal: http://127.0.0.1:8001/"
exec .venv3146/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8001
