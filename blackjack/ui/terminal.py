from blackjack.constants import (MIN_BET, MAX_BET, WINS, LOSSES, PUSHES,
                                 DEALING, DEALER_CHECK, PLAYER_TURN, BOT_TURN, DEALER_TURN,
                                 SETTLE, ROUND_OVER)
from blackjack.game.betting import is_valid_bet
from blackjack.game.table import Table
from blackjack.players.basic_strategy_bot import BasicStrategyBot
from blackjack.players.hilo_bot import HiLoBot
from blackjack.players.mimic_bot import MimicBot
from blackjack.players.player import Player


# Terminal version of the game.
# Drives the table only through table.phase / step(), the same way the pygame screens will


def play_round(table):
    # One round after bets are in: deal, turns, dealer, results
    while table.phase != ROUND_OVER:
        phase = table.phase
        if phase == PLAYER_TURN:
            hand = table.current_hand(table.active)
            print(f"\nYour hand: {hand}   Dealer shows: {table.dealer.get_up_card()}   "
                  f"{table.counter}  true {table.counter.trueCount(table.shoe):+.1f}")
            action = input("(h)it, (s)tand, (d)ouble, s(p)lit: ").strip()
            if action == "h":
                print(f"You draw {table.hit(table.active, hand)} -> {hand}")
            elif action == "s":
                table.stand(hand)
            elif action == "d":
                card = table.double(table.active, hand)
                if card is None:
                    print("Can't double: only on your first 2 cards, with enough bankroll to match the bet")
                else:
                    print(f"You double to ${hand.bet} and draw {card} -> {hand}")
            elif action == "p":
                if not table.split(table.active, hand):
                    print("Can't split that hand")
            else:
                print("Unknown action")
            continue

        bot = table.active
        table.step()
        if phase == DEALING and table.phase != DEALING:
            for player in table.seated():
                print(f"{player.name}: {player.hands[0]}")
            print(f"Dealer: {table.dealer}")
        elif phase == DEALER_CHECK:
            if table.phase == SETTLE and table.dealer.hand.is_blackjack():
                print(f"Dealer has blackjack! {table.dealer}")
            elif table.phase == SETTLE:
                print("Every hand is settled, dealer doesn't play")
        elif phase == BOT_TURN and bot is not None:
            last = table.decision_log[-1]
            print(f"  {bot.name} {last['action']}s: {last['reason']}")
            if table.active is not bot:
                print(f"{bot.name}: {' | '.join(str(h) for h in bot.hands)}")
        elif phase == DEALER_TURN and table.phase == DEALER_TURN:
            print(f"Dealer: {table.dealer}")

    print(f"\nDealer final: {table.dealer}")
    for player, hand, result, net in table.round_results():
        print(f"  {player.name}: {hand} -> {result} {net:+}")


def print_summary(table):
    print("\n===== Session summary =====")
    for s in table.session_stats():
        print(f"{s['name']}: {s['hands_played']} hands  W/L/P {s[WINS]}/{s[LOSSES]}/{s[PUSHES]}  "
              f"net {s['net']:+}  bankroll ${s['bankroll']}")
        print(f"  bankroll history {s['bankroll_history']}")
        print(f"  EV history       {[round(ev, 2) for ev in s['ev_history']]}")


def play():
    you = Player("You", 100)
    table = Table([you, MimicBot("Mimic", 100), BasicStrategyBot("Basic", 100), HiLoBot("Hi-Lo", 100)])

    while you in table.players:
        print(f"\n===== New round =====  {', '.join(str(p) for p in table.players)}")
        bet = input(f"Your bet ({MIN_BET}-{min(MAX_BET, you.bankroll)}, q to quit): ").strip()
        if bet == "q":
            break
        if not bet.isdigit() or not is_valid_bet(int(bet), you.bankroll):
            print("Invalid bet")
            continue
        table.take_bets({you: int(bet)})
        play_round(table)

        if table.end_round():
            print("Cut card reached, shoe reshuffled")
        if you not in table.players:
            print("You're broke and leave the table")

    print_summary(table)
