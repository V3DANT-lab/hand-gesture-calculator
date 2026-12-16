#!/usr/bin/env bash
# Bootstrap launcher for the Hand-Gesture Calculator (macOS / Linux).
#
# What this script does, in order:
#   1. cd into the project directory (so it works no matter where you call it from).
#   2. Pick a Python 3 interpreter (python3, then python).
#   3. Create a virtual environment at ./venv if it does not already exist.
#   4. Upgrade pip inside the venv.
#   5. Install the pinned dependencies from requirements.txt.
#   6. Launch main.py.
#
# Re-running this script later just launches the app -- steps 3-5 are skipped
# or are very fast because pip caches wheel downloads.

set -e

# Always operate relative to this script's location.
cd "$(dirname "$0")"

# ---------------------------------------------------------------------------
# 1. Pick a Python 3 interpreter.
# ---------------------------------------------------------------------------
PYTHON=""
if command -v python3 >/dev/null 2>&1; then
    PYTHON="python3"
elif command -v python >/dev/null 2>&1; then
    # Some Windows-like or Homebrew setups alias `python` to Python 3.
    if python -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
        PYTHON="python"
    fi
fi

if [ -z "$PYTHON" ]; then
    echo "[ERROR] Python 3.10/3.11/3.12 was not found on your PATH." >&2
    echo "        MediaPipe 0.10.x does NOT support Python 3.13 -- install 3.11 if needed." >&2
    exit 1
fi

PY_VERSION=$($PYTHON -c 'import sys; print("%d.%d" % sys.version_info[:2])')
echo "[INFO] Using interpreter: $PYTHON (Python $PY_VERSION)"

case "$PY_VERSION" in
    3.10|3.11|3.12) ;;
    *)
        echo "[ERROR] Detected Python $PY_VERSION, but MediaPipe 0.10.x supports only 3.9-3.12." >&2
        echo "        Please install Python 3.11 and re-run this script." >&2
        exit 1
        ;;
esac

# ---------------------------------------------------------------------------
# 2. Create the venv if missing.
# ---------------------------------------------------------------------------
if [ ! -d "venv" ]; then
    echo "[INFO] Creating virtual environment at ./venv ..."
    "$PYTHON" -m venv venv
fi

# shellcheck disable=SC1091
source venv/bin/activate

# ---------------------------------------------------------------------------
# 3. Upgrade pip + install pinned dependencies.
# ---------------------------------------------------------------------------
echo "[INFO] Upgrading pip ..."
pip install --upgrade pip -q

echo "[INFO] Installing dependencies from requirements.txt (this may take a minute) ..."
pip install -q -r requirements.txt

# ---------------------------------------------------------------------------
# 4. Launch the app.
# ---------------------------------------------------------------------------
echo "[INFO] Launching hand-gesture calculator. Press Q or ESC to quit."
echo "[INFO] Controls: SPACE = confirm operand  |  R = reset  |  Q / ESC = quit"
python main.py
