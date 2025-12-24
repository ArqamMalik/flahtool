# #!/usr/bin/env bash
# # build.sh — Build a true one-file app that bundles esptool and all deps.
# # Usage: bash build.sh [ENTRYPOINT.py]
# set -euo pipefail

# APP_NAME="flash1.1"
# ENTRYPOINT="${1:-esp_tool_gui.py}"
# VENV_DIR=".venv"

# if [[ ! -f "$ENTRYPOINT" ]]; then
#   echo "Error: entrypoint '$ENTRYPOINT' not found."
#   exit 1
# fi

# python3 -V >/dev/null

# # Is this a GUI? keep windowed to avoid console
# OS="$(uname -s | tr '[:upper:]' '[:lower:]')"
# WINDOW_FLAG="--windowed"
# if [[ "$OS" == "mingw"* || "$OS" == "msys"* || "$OS" == "cygwin"* ]]; then
#   WINDOW_FLAG="--noconsole"
# fi

# # venv
# python3 -m venv "$VENV_DIR" 2>/dev/null || true
# # shellcheck source=/dev/null
# source "$VENV_DIR/bin/activate"
# python -m pip install -U pip wheel
# # Bundle-time deps
# python -m pip install "pyinstaller>=6.0" requests pyserial esptool

# # clean
# rm -rf build dist "__pycache__"

# # Build:
# # - --collect-all esptool ensures module data/hooks are included.
# # - hidden-import for pyserial list_ports.
# pyinstaller \
#   --name "ESP32-S3-Builder" \
#   --onefile \
#   --windowed \
#   --clean \
#   --hidden-import=serial.tools.list_ports \
#   --collect-all esptool \
#   flash.py




# echo
# echo "✅ Build complete."
# if [[ "$OS" == "darwin"* ]]; then
#   if [[ -d "dist/${APP_NAME}.app" ]]; then
#     echo "Output: dist/${APP_NAME}.app"
#   else
#     echo "Output: dist/${APP_NAME}"
#   fi
# elif [[ "$OS" == "mingw"* || "$OS" == "msys"* || "$OS" == "cygwin"* ]]; then
#   echo "Output: dist/${APP_NAME}.exe"
# else
#   echo "Output: dist/${APP_NAME}"
# fi

# echo
# echo "🎯 esptool is now bundled and invoked via 'python -m esptool' from inside the app."


#!/usr/bin/env bash
# build.sh — Build one-file GUI for macOS/Linux + portable zip:
#   (app) + esp-idf/ + idf-tools/
#
# Usage:
#   bash build.sh [ENTRYPOINT.py] [ESP_IDF_PATH]
# Example:
#   bash build.sh flash.py ./esp-idf

set -euo pipefail

APP_NAME="ESP32-S3-Builder"
ENTRYPOINT="${1:-flash.py}"
IDF_SRC="${2:-./esp-idf}"
VENV_DIR=".venv"

if [[ ! -f "$ENTRYPOINT" ]]; then
  echo "Error: entrypoint '$ENTRYPOINT' not found."
  exit 1
fi

if [[ ! -f "$IDF_SRC/tools/idf.py" ]]; then
  echo "Error: ESP-IDF not found at '$IDF_SRC' (missing tools/idf.py)."
  echo "Tip: clone esp-idf and pass its path as argument 2."
  exit 1
fi

python3 -V >/dev/null

OS="$(uname -s | tr '[:upper:]' '[:lower:]')"

# ---- macOS: Tk support for Homebrew python@3.14 (needed for tkinter GUI) ----
if [[ "$OS" == "darwin" ]]; then
  if command -v brew >/dev/null 2>&1; then
    PY_VER="$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")' 2>/dev/null || true)"
    PY_PATH="$(command -v python3 || true)"
    if [[ "$PY_VER" == "3.14" ]] && ([[ "$PY_PATH" == /opt/homebrew/* ]] || [[ "$PY_PATH" == /usr/local/* ]]); then
      echo "macOS + Homebrew Python 3.14 detected: ensuring Tkinter support (python-tk@3.14)..."
      brew install tcl-tk || true
      brew install python-tk@3.14 || true
    fi
  fi
fi

# ----------------------------
# venv for PyInstaller only
# ----------------------------
python3 -m venv "$VENV_DIR" 2>/dev/null || true
# shellcheck source=/dev/null
source "$VENV_DIR/bin/activate"

python -m pip install -U pip wheel setuptools
python -m pip install -r requirements.txt

# clean
rm -rf build dist release *.zip "__pycache__"

# ----------------------------
# Build app (PyInstaller)
# ----------------------------
# NOTE: PyInstaller warns that macOS onefile + app bundles is deprecated.
# It still works for now; if it becomes an error, switch macOS to --onedir.
pyinstaller \
  --name "$APP_NAME" \
  --onefile \
  --windowed \
  --clean \
  --hidden-import=serial.tools.list_ports \
  --collect-all esptool \
  --collect-all ttkbootstrap \
  "$ENTRYPOINT"

echo
echo "✅ PyInstaller build complete."

# ----------------------------
# Assemble portable release folder
# ----------------------------
mkdir -p "release/$APP_NAME"

# macOS may output .app when windowed
if [[ -d "dist/${APP_NAME}.app" ]]; then
  cp -R "dist/${APP_NAME}.app" "release/$APP_NAME/"
else
  cp "dist/$APP_NAME" "release/$APP_NAME/"
fi

# Copy esp-idf beside app
cp -R "$IDF_SRC" "release/$APP_NAME/esp-idf"

# Prepare idf-tools inside release bundle
TOOLS_DIR="$(pwd)/release/$APP_NAME/idf-tools"
rm -rf "$TOOLS_DIR"
mkdir -p "$TOOLS_DIR"

echo
echo "🔧 Preparing idf-tools into: $TOOLS_DIR"
echo "   (running ESP-IDF install with CLEAN env — ignores any active venv)"

chmod +x "release/$APP_NAME/esp-idf/install.sh" || true
chmod +x "release/$APP_NAME/esp-idf/export.sh" || true

# Run install.sh in a clean environment so ESP-IDF doesn't detect a virtualenv.
# Preserve a sane PATH that includes Homebrew locations.
env -i \
  PATH="/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin:$PATH" \
  HOME="$HOME" \
  USER="$USER" \
  SHELL="/bin/bash" \
  IDF_TOOLS_PATH="$TOOLS_DIR" \
  ESP_PYTHON="python3" \
  bash "release/$APP_NAME/esp-idf/install.sh"

echo "✅ idf-tools prepared."

# ----------------------------
# Verify export.sh + idf.py works (same clean env)
# ----------------------------
echo
echo "🧪 Verifying export.sh + idf.py ..."
env -i \
  PATH="/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin:$PATH" \
  HOME="$HOME" \
  USER="$USER" \
  SHELL="/bin/bash" \
  IDF_TOOLS_PATH="$TOOLS_DIR" \
  ESP_PYTHON="python3" \
  bash -lc "source \"$(pwd)/release/$APP_NAME/esp-idf/export.sh\" && idf.py --version"

echo "✅ export.sh verification passed."

# ----------------------------
# Zip it
# ----------------------------
ARCH="$(uname -m | tr '[:upper:]' '[:lower:]')"
ZIP_NAME="${APP_NAME}-${OS}-${ARCH}.zip"

( cd release && zip -r "../$ZIP_NAME" "$APP_NAME" >/dev/null )

echo
echo "📦 Portable zip created: $ZIP_NAME"
echo "Layout:"
echo "  $APP_NAME/"
echo "    (app)"
echo "    esp-idf/"
echo "    idf-tools/"
