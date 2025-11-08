#!/usr/bin/env bash
# build.sh — Build a true one-file app that bundles esptool and all deps.
# Usage: bash build.sh [ENTRYPOINT.py]
set -euo pipefail

APP_NAME="flash1.1"
ENTRYPOINT="${1:-esp_tool_gui.py}"
VENV_DIR=".venv"

if [[ ! -f "$ENTRYPOINT" ]]; then
  echo "Error: entrypoint '$ENTRYPOINT' not found."
  exit 1
fi

python3 -V >/dev/null

# Is this a GUI? keep windowed to avoid console
OS="$(uname -s | tr '[:upper:]' '[:lower:]')"
WINDOW_FLAG="--windowed"
if [[ "$OS" == "mingw"* || "$OS" == "msys"* || "$OS" == "cygwin"* ]]; then
  WINDOW_FLAG="--noconsole"
fi

# venv
python3 -m venv "$VENV_DIR" 2>/dev/null || true
# shellcheck source=/dev/null
source "$VENV_DIR/bin/activate"
python -m pip install -U pip wheel
# Bundle-time deps
python -m pip install "pyinstaller>=6.0" requests pyserial esptool

# clean
rm -rf build dist "__pycache__"

# Build:
# - --collect-all esptool ensures module data/hooks are included.
# - hidden-import for pyserial list_ports.
pyinstaller \
  --name "ESP32-S3-Builder" \
  --onefile \
  --windowed \
  --clean \
  --hidden-import=serial.tools.list_ports \
  --collect-all esptool \
  flash.py




echo
echo "✅ Build complete."
if [[ "$OS" == "darwin"* ]]; then
  if [[ -d "dist/${APP_NAME}.app" ]]; then
    echo "Output: dist/${APP_NAME}.app"
  else
    echo "Output: dist/${APP_NAME}"
  fi
elif [[ "$OS" == "mingw"* || "$OS" == "msys"* || "$OS" == "cygwin"* ]]; then
  echo "Output: dist/${APP_NAME}.exe"
else
  echo "Output: dist/${APP_NAME}"
fi

echo
echo "🎯 esptool is now bundled and invoked via 'python -m esptool' from inside the app."
