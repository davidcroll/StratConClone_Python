#!/usr/bin/env bash
# Strategic Conquest 3.01 launcher script

cd "$(dirname "$0")"

# Check if pygame is installed
if ! python3 -c "import pygame" 2>/dev/null; then
    echo "pygame not found. Installing..."
    pip install -r requirements.txt
fi

# Run the game with any passed arguments
python3 main.py "$@"
