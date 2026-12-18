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
echo "  STRATEGIC CONQUEST - Setup"
echo "========================================"
echo ""

# Game mode
echo "Game mode:"
echo "  1) Classic 3.01 (original rules, any unit detects subs)"
echo "  2) Version 4.0  (destroyers only detect subs, more units coming)"
while true; do
    read -p "Choose (1-2, default 1): " input
    case ${input:-1} in
        1) mode="classic"; break;;
        2) mode="4.0"; break;;
        *) echo "Please enter 1 or 2.";;
    esac
done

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
cmd="python3 main.py --difficulty $difficulty --size $size --player $player --mode $mode"
if [ -n "$seed" ]; then
    cmd="$cmd --seed $seed"
fi

echo ""
echo "Starting game..."
echo ""

# Run the game
$cmd
