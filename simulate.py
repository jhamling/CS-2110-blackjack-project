# Bots-only simulation: plays many rounds with each bot and prints its edge and $ per 100 hands.
# The game has the same thing on screen: Simulation mode on the setup screen (BJ-48).
#
#   python simulate.py                          # 100,000 rounds per bot, 6 decks
#   python simulate.py --rounds 500000 --seed 7
#   python simulate.py --bots basic hilo --decks 1
#   python simulate.py --bankroll 10000 --max-bet 1000  # a real bankroll (bet unit = 1% of it; a bot stops
#                                                       # when broke) and table max
#
# Each bot plays alone on a shoe seeded the same way, with unlimited bankroll unless --bankroll is given.

import argparse
import time

from blackjack.constants import LOSSES, MAX_BET, PUSHES, WINS
from blackjack.game.simulation import BOTS, bet_unit, simulate


def positive_int(text):
    # argparse type for --rounds: a whole number of at least 1
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} isn't a whole number")
    if value < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return value


def parse_args():
    # Command-line options: --rounds, --decks, --seed, --bots
    parser = argparse.ArgumentParser(description="Simulate bot-only rounds and compare each bot's edge.")
    parser.add_argument("--rounds", type=positive_int, default=100_000, help="rounds per bot (default 100000)")
    parser.add_argument("--decks", type=int, choices=range(1, 9), default=6, metavar="1-8",
                        help="decks in the shoe (default 6)")
    parser.add_argument("--seed", type=int, default=1, help="random seed, same seed = same shoes (default 1)")
    parser.add_argument("--bots", nargs="+", choices=list(BOTS), default=list(BOTS),
                        help="which bots to run (default: all)")
    parser.add_argument("--bankroll", type=positive_int, default=None,
                        help="each bot's starting bankroll; it stops when broke (default: unlimited)")
    parser.add_argument("--max-bet", type=positive_int, default=MAX_BET,
                        help=f"table maximum bet (default {MAX_BET}, the game's)")
    return parser.parse_args()


def main():
    # Runs every chosen bot alone at a table and prints its edge with a 95% range
    args = parse_args()
    bankroll = "unlimited" if args.bankroll is None else f"${args.bankroll:,}"
    unit = bet_unit(args.bankroll)          # 1% of the bankroll ($10 when unlimited)
    print(f"{args.rounds:,} rounds per bot · {args.decks} deck(s) · seed {args.seed} · bankroll {bankroll} · "
          f"bets ${unit:,} to ${max(args.max_bet, unit):,}\n")
    print(f"{'Bot':<7} {'Edge (% of wagered)':>22} {'$ per 100 hands':>20} {'$ per 100 rounds':>20} "
          f"{'Avg bet':>8} {'Hands':>9} {'W / L / P':>24}")

    for name in args.bots:
        start = time.perf_counter()
        r = simulate(BOTS[name], args.rounds, num_decks=args.decks, seed=args.seed, bankroll=args.bankroll,
                     max_bet=args.max_bet)
        seconds = time.perf_counter() - start
        edge = f"{r['edge'] * 100:+.2f}% ± {r['edge_range'] * 100:.2f}%"
        per_100 = f"{r['per_100']:+.2f} ± {r['per_100_range']:.2f}"
        per_100_hands = f"{r['per_100_hands']:+.2f} ± {r['per_100_hands_range']:.2f}"
        wlp = f"{r[WINS]:,} / {r[LOSSES]:,} / {r[PUSHES]:,}"
        print(f"{r['bot']:<7} {edge:>22} {per_100_hands:>20} {per_100:>20} {'$' + format(r['avg_bet'], '.2f'):>8}"
              f" {r['hands']:>9,} {wlp:>24}   ({seconds:.1f}s)")
        if r["broke_round"] is not None:
            print(f"{'':<7} broke on round {r['broke_round']:,}")
        elif r["final_bankroll"] is not None:
            print(f"{'':<7} ends with ${r['final_bankroll']:,.0f}")

    print("\n± is a 95% confidence range. If two bots' ranges overlap, run more rounds before")
    print("calling one better. Counting only helps through bigger bets on high counts, so the")
    print("Hi-Lo edge needs lots of rounds to show up.")


if __name__ == "__main__":
    main()
