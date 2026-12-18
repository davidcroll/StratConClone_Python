#!/usr/bin/env bash
# Strategic Conquest 3.01 launcher script with interactive setup

cd "$(dirname "$0")"

# Check if pygame is installed
if ! python3 -c "import pygame" 2>/dev/null; then
    echo "pygame not found. Installing..."
    pip install -r requirements.txt
fi

echo ""
echo "========================================"
echo "  STRATEGIC CONQUEST 3.01 - Setup"
echo "========================================"
echo ""

# AI Difficulty
while true; do
    read -p "AI difficulty (1-15, default 5): " input
    difficulty=${input:-5}
    if [[ "$difficulty" =~ ^[0-9]+$ ]] && [ "$difficulty" -ge 1 ] && [ "$difficulty" -le 15 ]; then
        break
    fi
    echo "Please enter a number between 1 and 15."
done

# Map size
echo ""
echo "Map size:"
echo "  1) Small   (48x32)"
echo "  2) Medium  (96x64) - original"
echo "  3) Large   (124x96)"
while true; do
    read -p "Choose (1-3, default 2): " input
    case ${input:-2} in
        1) size="small"; break;;
        2) size="medium"; break;;
        3) size="large"; break;;
        *) echo "Please enter 1, 2, or 3.";;
    esac
done

# Player side
echo ""
while true; do
    read -p "Play as player (1 or 2, default 1): " input
    player=${input:-1}
    if [ "$player" = "1" ] || [ "$player" = "2" ]; then
        break
    fi
    echo "Please enter 1 or 2."
done

# Seed
echo ""
read -p "Random seed (press Enter for random): " seed

# Build command
cmd="python3 main.py --difficulty $difficulty --size $size --player $player"
if [ -n "$seed" ]; then
    cmd="$cmd --seed $seed"
fi

echo ""
echo "Starting game..."
echo ""

# Run the game
$cmd
