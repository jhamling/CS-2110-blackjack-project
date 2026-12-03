from blackjack.constants import (MIN_BET, MAX_BET, WINS, LOSSES, PUSHES, DEALING, INSURANCE, INSURE, NO_INSURANCE,
                                 DEALER_CHECK, PLAYER_TURN, BOT_TURN, DEALER_TURN, SETTLE, ROUND_OVER)
from blackjack.game.betting import bet_problem
from blackjack.game.seating import create_table
from blackjack.players.roster import BOTS


# Terminal version of the game.
# Drives the table only through table.phase / step(), the same way the pygame screens will


def play_round(table):
    # One round after bets are in: deal, turns, dealer, results
    while table.phase != ROUND_OVER:
        phase = table.phase
        if phase == INSURANCE and table.waiting_for_input():
            you = table.insurance_waiting[0]
            answer = input(f"Dealer shows an Ace. Insurance for ${you.insurance_cost():g} (pays 2:1)? (y/n): ")
            if answer.strip() == "y" and not you.can_insure():
                print("Can't insure: your bankroll can't cover half your bet")
                continue
            table.insure(you, answer.strip() == "y")
            continue
        if phase == PLAYER_TURN:
            hand = table.current_hand(table.active)
            print(f"\nYour hand: {hand}   Dealer shows: {table.dealer.get_up_card()}   "
                  f"{table.counter}  true {table.counter.true_count(table.shoe):+.1f}")
            action = input("(h)it, (s)tand, (d)ouble, s(p)lit, su(r)render: ").strip()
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
            elif action == "r":
                if not table.surrender(table.active, hand):
                    print("Can't surrender: only on your first 2 cards, not after a split")
            else:
                print("Unknown action")
            continue

        bot = table.active
        table.step()
        if phase == DEALING and table.phase != DEALING:
            for player in table.seated():
                print(f"{player.name}: {player.hands[0]}")
            print(f"Dealer: {table.dealer}")
        elif phase == INSURANCE:
            for record in table.decision_log:
                if record["round"] == table.round_number and record["action"] in (INSURE, NO_INSURANCE):
                    print(f"  {record['bot']}: {record['reason']}")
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
    for player in table.seated():
        if player.insurance:
            print(f"  {player.name}: insurance {player.insurance_net:+}")


def print_summary(table):
    # Every seat's results for the session, including bankroll and EV history
    print("\n===== Session summary =====")
    for s in table.session_stats():
        print(f"{s['name']}: {s['hands_played']} hands  W/L/P {s[WINS]}/{s[LOSSES]}/{s[PUSHES]}  "
              f"net {s['net']:+}  bankroll ${s['bankroll']}")
        print(f"  bankroll history {s['bankroll_history']}")
        print(f"  EV history       {[round(ev, 2) for ev in s['ev_history']]}")


def setup():
    # Terminal version of the setup screen: pick the bots (0-3) and the decks, re-asking until valid
    while True:
        bots = input(f"Bots to seat ({', '.join(BOTS)} or all; space-separated, Enter for none): ").split()
        if [b.lower() for b in bots] == ["all"]:
            bots = list(BOTS)
        decks = input("Decks (1-8, Enter = 6): ").strip() or "6"
        try:
            num_decks = int(decks)
        except ValueError:
            print(f"Can't start: decks must be a whole number from 1 to 8, not {decks!r}")
            continue
        try:
            table = create_table(bots, num_decks=num_decks)
        except ValueError as error:          # a bot choice or deck count that isn't allowed
            print(f"Can't start: {error}")
            continue
        names = [p.name for p in table.players[1:]] or ["no bots"]
        print(f"Seated: You, {', '.join(names)} · {decks} deck(s)")
        return table


def play():
    # The terminal game: setup, then rounds until you quit (q) or go broke, then the summary
    table = setup()
    you = table.players[0]

    while you in table.players:
        print(f"\n===== New round =====  {', '.join(str(p) for p in table.players)}")
        bet = input(f"Your bet ({MIN_BET}-{min(MAX_BET, you.bankroll)}, q to quit): ").strip()
        if bet == "q":
            break
        try:
            amount = int(bet) if bet else None             # None: nothing typed
        except ValueError:
            print(f"Bets are whole dollars, not {bet!r}")
            continue
        problem = bet_problem(amount, you.bankroll)
        if problem:
            print(problem)
            continue
        table.take_bets({you: amount})
        play_round(table)

        if table.end_round():
            print("Cut card reached, shoe reshuffled")
        if you not in table.players:
            print("You're broke and leave the table")

    print_summary(table)
