#!/bin/bash
# Modified by ViceHex, 2026-11-29.
# Builds the release files on a Linux machine (no CI needed):
#   ViceHex-<version>-windows-x64.zip   portable: official embeddable Python + dependencies, double-click to start
#   ViceHex-<version>-macos.zip         double-click launcher; sets up its own Python environment on first run
#   ViceHex-<version>-linux-x64.tar.gz  self-contained PyInstaller build
#   SHA256SUMS.txt
# Each package contains a build marker and SHA-256 checksums for manual releases.
# Output goes to build_out/release, or to OUT=<folder>. Needs python3, curl and internet access.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
PYWIN="${PYWIN:-3.14.10}"                    # Python version bundled in the Windows build
VERSION=$(python3 -c "import re; print(re.search(r\"VERSION = '([^']+)'\", open('engine/app.py').read()).group(1))")
OUT="$(realpath -m "${OUT:-$ROOT/build_out/release}")"
case "$ROOT/" in "$OUT"/*) echo "OUT=$OUT would hold the source: not a folder to build into"; exit 1;; esac
case "$OUT" in /|"$(realpath -m "$HOME")") echo "OUT=$OUT is not a folder to build into"; exit 1;; esac
CACHE="$ROOT/build_out/cache"
STAGE="$ROOT/build_out/stage"
rm -rf "$OUT" "$STAGE"
mkdir -p "$OUT" "$CACHE" "$STAGE"
APP_FILES=(engine vendor ui docs LICENSE NOTICE CREDITS.md README.md requirements.txt)

copy_app() {   # copy the app source into $1, without caches
  mkdir -p "$1"
  for f in "${APP_FILES[@]}"; do cp -R "$ROOT/$f" "$1/"; done
  find "$1" -name __pycache__ -prune -exec rm -rf {} +
  find "$1" -type f -name '*.bak.*' -delete
}

zip_dir() {    # zip_dir <parent> <folder> <archive>; keeps the executable bit of launchers and binaries
  python3 - "$1" "$2" "$3" <<'PY'
import os, sys, zipfile
parent, folder, archive = sys.argv[1:]
with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for root, dirs, files in os.walk(os.path.join(parent, folder)):
        dirs.sort()
        for name in sorted(files):
            path = os.path.join(root, name)
            info = zipfile.ZipInfo.from_file(path, os.path.relpath(path, parent))
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(path, 'rb') as f:
                z.writestr(info, f.read())
PY
}

build_json() { # build_json <file> <flavour> [<runtime> <launcher> <readme>]: the release build marker
  # runtime: the bundled Python folder (Windows) or requirements.txt (macOS), as SHA-256 over "<sha256>  <path>" lines
  # sorted by path, or over the file; Linux lists the packaged files.
  VERSION="$VERSION" APP_LIST="${APP_FILES[*]}" python3 - "$@" <<'PY'
import hashlib, json, os, sys
path, flavour, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
b = {'flavour': flavour, 'version': os.environ['VERSION']}
if rest:
    rt, top = rest[0], rest[1:]
    if os.path.isdir(rt):
        lines = []
        for d, _, fs in os.walk(rt):
            for n in fs:
                p = os.path.join(d, n)
                with open(p, 'rb') as f:
                    lines.append((os.path.relpath(p, rt).replace(os.sep, '/'), hashlib.sha256(f.read()).hexdigest()))
        b['runtime'] = hashlib.sha256(''.join('%s  %s\n' % (h, p) for p, h in sorted(lines)).encode()).hexdigest()
    else:
        with open(rt, 'rb') as f:
            b['runtime'] = hashlib.sha256(f.read()).hexdigest()
    b['files'] = os.environ['APP_LIST'].split()
    b['top'] = top
else:
    b['files'] = sorted(set(os.listdir(os.path.dirname(path) or '.')) | {'build.json'})
with open(path, 'w') as f:
    json.dump(b, f, indent=1)
    f.write('\n')
PY
}

echo "== ViceHex $VERSION"
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt pyinstaller

# ---------------------------------------------------------------- Windows (portable)
WIN="$STAGE/win/ViceHex"
copy_app "$WIN/app"
EMBED="$CACHE/python-$PYWIN-embed-amd64.zip"
[ -f "$EMBED" ] || curl -sSfL -o "$EMBED" "https://www.python.org/ftp/python/$PYWIN/python-$PYWIN-embed-amd64.zip"
python3 -c "import zipfile, sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$EMBED" "$WIN/app/python"
PTH=$(ls "$WIN/app/python"/python3*._pth)
printf 'Lib\\site-packages\r\n' >> "$PTH"
WHEELS="$CACHE/wheels-win-$PYWIN"
PYTAG=$(echo "$PYWIN" | awk -F. '{print $1$2}')
.venv/bin/python -m pip download -q --only-binary=:all: --platform win_amd64 --implementation cp --python-version "$PYTAG" \
  -r requirements.txt -d "$WHEELS"
mkdir -p "$WIN/app/python/Lib/site-packages"
for w in "$WHEELS"/*.whl; do python3 -c "import zipfile, sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$w" "$WIN/app/python/Lib/site-packages"; done
printf '%s\r\n' '@echo off' 'title ViceHex' \
  'echo ViceHex is starting. Your browser opens in a moment.' \
  'echo Keep this window open while you use ViceHex. Close it, or click Quit in the page, to stop.' \
  'set VICEHEX_DESKTOP=1' \
  '"%~dp0app\python\python.exe" "%~dp0app\engine\main.py" --open %* || pause & exit /b' > "$WIN/Start ViceHex.bat"
printf '%s\r\n' 'ViceHex for Windows 10 and 11' '' \
  '1. Double-click "Start ViceHex.bat". If Windows SmartScreen appears, click More info, then Run anyway.' \
  '2. When Windows Firewall asks about Python, allow it on private networks. Your PS5 needs to reach this PC.' \
  '3. Your browser opens ViceHex. Follow the steps on screen.' '' \
  'Saves and backups are kept in %LOCALAPPDATA%\ViceHex.' \
  'Full guide: see app\README.md or the project page.' > "$WIN/README.txt"
build_json "$WIN/app/build.json" windows "$WIN/app/python" "Start ViceHex.bat" README.txt
zip_dir "$STAGE/win" ViceHex "$OUT/ViceHex-$VERSION-windows-x64.zip"

# ---------------------------------------------------------------- macOS (launcher + source)
MAC="$STAGE/mac/ViceHex"
copy_app "$MAC/app"
cat > "$MAC/Start ViceHex.command" <<'SH'
#!/bin/bash
# Starts ViceHex. The first run sets up a private Python environment, which needs internet access.
cd "$(dirname "$0")/app" || exit 1
SUPPORT="$HOME/Library/Application Support/ViceHex"
VENV="$SUPPORT/venv"
PY=""
for c in python3.14 python3.13 python3.12 python3.11 python3.10 python3.9 python3; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>/dev/null; then PY="$c"; break; fi
done
if [ -z "$PY" ]; then
  echo "ViceHex needs Python 3.9 or newer. Install it from https://www.python.org/downloads/macos/ and open this again."
  read -n 1 -s -r -p "Press any key to close."; exit 1
fi
mkdir -p "$SUPPORT"
# the Python setup is kept between versions, so a version that needs a new package adds it here (issue #17)
FRESH=""
if [ ! -x "$VENV/bin/python" ]; then
  echo "Setting up ViceHex for the first time. This takes a minute."
  "$PY" -m venv "$VENV" || { echo "Setup failed. Check your internet connection and try again."; rm -rf "$VENV"; read -n 1 -s -r -p "Press any key to close."; exit 1; }
  FRESH=1
fi
if ! "$VENV/bin/python" -c 'import psutil, cryptography' 2>/dev/null; then
  [ -n "$FRESH" ] || echo "Adding what this version of ViceHex needs. This takes a minute."
  if ! "$VENV/bin/python" -m pip install -q -r requirements.txt; then
    if [ -n "$FRESH" ] || ! "$VENV/bin/python" -c 'import cryptography' 2>/dev/null; then
      echo "Setup failed. Check your internet connection and try again."; rm -rf "$VENV"; read -n 1 -s -r -p "Press any key to close."; exit 1
    fi
    # only psutil is missing: everything but sending back to consoles that ask for IPv6 data still works
    echo "ViceHex couldn't add a package it needs (check your internet connection). It starts anyway; start it again once you're online."
  fi
fi
echo "ViceHex is running. Keep this window open while you use it. Close it, or click Quit in the page, to stop."
VICEHEX_DESKTOP=1 exec "$VENV/bin/python" engine/main.py --open
SH
chmod +x "$MAC/Start ViceHex.command"
cat > "$MAC/README.txt" <<'TXT'
ViceHex for macOS

1. Double-click "Start ViceHex.command". If macOS says it can't check the developer, right-click it, choose Open,
   then Open again. You only do this once.
2. The first start sets up ViceHex (needs Python 3.9 or newer and an internet connection).
3. Allow access to devices on your local network when asked. Your PS5 needs to reach this Mac.
4. Your browser opens ViceHex. Follow the steps on screen.

Saves and backups are kept in ~/Library/Application Support/ViceHex.
TXT
build_json "$MAC/app/build.json" macos "$MAC/app/requirements.txt" "Start ViceHex.command" README.txt
zip_dir "$STAGE/mac" ViceHex "$OUT/ViceHex-$VERSION-macos.zip"

# ---------------------------------------------------------------- Linux (PyInstaller)
./scripts/build_linux.sh >/dev/null
cat > build_out/dist/ViceHex/README.txt <<'TXT'
ViceHex for Linux

Run ./ViceHex --open (or ./ViceHex --help for options). curl must be installed.
The PS5 protocol uses ports 1004 to 1006, which Linux keeps for root. Allow them while you use ViceHex:
  sudo sysctl -w net.ipv4.ip_unprivileged_port_start=1004
and set it back afterwards with ...=1024. Saves and backups are kept in ~/.local/share/ViceHex.
TXT
build_json build_out/dist/ViceHex/build.json linux
tar -C build_out/dist -czf "$OUT/ViceHex-$VERSION-linux-x64.tar.gz" ViceHex

(cd "$OUT" && sha256sum ViceHex-* > SHA256SUMS.txt)
rm -rf "$STAGE"
echo "== release files in build_out/release:"
ls -la "$OUT"
cat "$OUT/SHA256SUMS.txt"
