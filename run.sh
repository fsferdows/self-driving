#!/bin/bash
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_PYTHON="$PROJECT_DIR/.venv/bin/python"

if [ ! -f "$VENV_PYTHON" ]; then
    echo "Error: Virtual environment not found at .venv"
    echo "Please create it or ensure permissions are correct."
    exit 1
fi

echo "Checking dependencies..."
"$VENV_PYTHON" -c "import numpy" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Installing dependencies (this may take a while)..."
    "$PROJECT_DIR/.venv/bin/pip" install -r requirements.txt
fi

echo "Starting Self-Driving Car System..."
"$VENV_PYTHON" main.py
