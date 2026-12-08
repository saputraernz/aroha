#!/bin/sh
# Jalankan Aroha di macOS / Linux: sh jalankan.sh
cd "$(dirname "$0")"
python3 -m pip install -r requirements.txt
python3 app.py
