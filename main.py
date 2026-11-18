# Start the game (run from the repo root):
#   python main.py              pygame window
#   python main.py --terminal   terminal version

import sys

if __name__ == "__main__":
    if "--terminal" in sys.argv[1:]:
        from blackjack.ui.terminal import play
        play()
    else:
        from blackjack.ui.app import run
        run()
