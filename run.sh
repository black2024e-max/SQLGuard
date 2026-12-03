#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
if ! command -v sqlmap >/dev/null 2>&1; then
  echo "SQLMap is missing. Install it with: sudo apt install sqlmap"
  exit 1
fi
echo
echo "Open http://127.0.0.1:5000 in your browser"
python app.py
