#!/bin/bash
# Modified by ViceHex, 2026-11-29.
# Builds build_out/dist/ViceHex (a folder with the ViceHex executable) and ViceHex-linux.tar.gz.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
PY="${PYTHON:-python3}"
[ -x .venv/bin/python ] || "$PY" -m venv .venv
.venv/bin/pip install -q -r requirements.txt pyinstaller

.venv/bin/python -m PyInstaller "$ROOT/engine/main.py" --name ViceHex --onedir --noconfirm --clean \
  --distpath build_out/dist --workpath build_out/work --specpath build_out \
  --paths "$ROOT/engine" \
  --add-data "$ROOT/vendor:vendor" --add-data "$ROOT/ui:ui" --add-data "$ROOT/engine/workers:engine/workers" \
  --add-data "$ROOT/LICENSE:." --add-data "$ROOT/NOTICE:." --add-data "$ROOT/CREDITS.md:." --add-data "$ROOT/README.md:." --add-data "$ROOT/docs/OFFLINE_FILES.md:docs" --add-data "$ROOT/docs/SAVE_RECOVERY.md:docs" \
  --hidden-import app --hidden-import money --hidden-import garlic --hidden-import savedit --hidden-import statnames \
  --hidden-import tarfile --hidden-import secrets \
  --hidden-import sqlite3 --hidden-import ipaddress --hidden-import select --hidden-import uuid --hidden-import hashlib \
  --hidden-import tempfile --hidden-import argparse --hidden-import contextlib --hidden-import stat --hidden-import zipfile \
  --hidden-import runpy --hidden-import urllib.parse --hidden-import queue \
  --collect-all cryptography --collect-all psutil
cp scripts/start-offline.sh build_out/dist/ViceHex/start-offline.sh
chmod +x build_out/dist/ViceHex/start-offline.sh
tar -C build_out/dist -czf build_out/dist/ViceHex-linux.tar.gz ViceHex
echo "Built build_out/dist/ViceHex"
