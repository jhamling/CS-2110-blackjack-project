# Start the game (run from the repo root):
#   python main.py              pygame window
#   python main.py --terminal   terminal version
#   python main.py --seed 7     the same shoes every game (and Simulation mode run)
#   python main.py --demo       the demo's seed and decks (BJ-60, docs/demo.md)

import argparse

from blackjack.constants import DEMO_DECKS, DEMO_SEED

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Blackjack with card-counting bots")
    parser.add_argument("--terminal", action="store_true", help="text-only version in the terminal")
    parser.add_argument("--seed", type=int, help="random seed: the same seed deals the same shoes")
    parser.add_argument("--demo", action="store_true", help=f"the live demo: seed {DEMO_SEED}, {DEMO_DECKS} decks")
    args = parser.parse_args()
    if args.terminal:
        from blackjack.ui.terminal import play
        play()
    else:
        from blackjack.ui.app import run
        run(seed=DEMO_SEED if args.demo else args.seed, decks=DEMO_DECKS if args.demo else None)
