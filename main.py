#!/usr/bin/env python3
"""Strategic Conquest 3.01 - A faithful Python rebuild of the classic Mac game.

Original game by Peter Merrill (1984), published by PBI Software / Delta Tao Software.
This is a standalone Python/pygame implementation based on version 3.01 rules
(without Artillery and Helicopters, which were added in version 4.0).

Usage:
    python main.py [--difficulty N] [--seed S] [--player 1|2] [--size small|medium|large]

Options:
    --difficulty N   AI difficulty level 1-15 (default: 5)
    --seed S         Random seed for map generation (default: random)
    --player 1|2     Which player is human (default: 1)
    --size SIZE      Map size: small (48x32), medium (96x64), large (124x96)
"""

import argparse
import sys
import os

# Add the script directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from constants import MAP_WIDTH, MAP_HEIGHT
import constants
from game import Game
from ui import GameUI


def main():
    parser = argparse.ArgumentParser(description="Strategic Conquest 3.01")
    parser.add_argument("--difficulty", type=int, default=5,
                        help="AI difficulty level 1-15 (default: 5)")
    parser.add_argument("--seed", type=int, default=None,
                        help="Random seed for map generation")
    parser.add_argument("--player", type=int, default=1, choices=[1, 2],
                        help="Which player is human (default: 1)")
    parser.add_argument("--size", type=str, default="medium",
                        choices=["small", "medium", "large"],
                        help="Map size (default: medium)")
    parser.add_argument("--mode", type=str, default="classic",
                        choices=["classic", "4.0"],
                        help="Game mode: classic (3.01) or 4.0 (default: classic)")

    args = parser.parse_args()

    # Validate difficulty
    difficulty = max(1, min(15, args.difficulty))

    # Set game mode (affects available unit types)
    constants.set_game_mode(args.mode)

    # Set map size
    if args.size == "small":
        constants.MAP_WIDTH = 48
        constants.MAP_HEIGHT = 32
    elif args.size == "large":
        constants.MAP_WIDTH = 124
        constants.MAP_HEIGHT = 96
    # medium is the default (96x64)

    print("=" * 50)
    print("  STRATEGIC CONQUEST 3.01")
    print("  A Python tribute to the classic Mac game")
    print("=" * 50)
    print()
    print(f"  Map size: {constants.MAP_WIDTH}x{constants.MAP_HEIGHT} ({args.size})")
    print(f"  AI Difficulty: {difficulty}/15")
    print(f"  Human Player: {args.player}")
    print(f"  Game Mode: {args.mode}")
    if args.seed:
        print(f"  Seed: {args.seed}")
    print()
    print("  Starting game...")
    print()

    # Create game
    game = Game(seed=args.seed, ai_difficulty=difficulty, human_player=args.player, game_mode=args.mode)

    # Override map dimensions if needed
    if args.size != "medium":
        game.map.width = constants.MAP_WIDTH
        game.map.height = constants.MAP_HEIGHT

    # Create and run UI
    try:
        ui = GameUI(game)
        ui.run()
    except ImportError as e:
        print(f"Error: pygame is required. Install it with: pip install pygame")
        print(f"Details: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error running game: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    print()
    print("Thanks for playing Strategic Conquest 3.01!")


if __name__ == "__main__":
    main()
