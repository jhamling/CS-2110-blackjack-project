from betting import remove_broke_players, estimated_edge, result_label
from constants import (MIN_BET, PLAYING, SETTLED, HIT, STAND, SPLIT,
                       BETTING, DEALING, DEALER_CHECK, PLAYER_TURN, BOT_TURN,
                       DEALER_TURN, SETTLE, ROUND_OVER)
from counter import Counter
from dealer import Dealer
from shoe import Shoe, ShoeView


class Table:
    # Runs rounds for a set of seats. Each method is one step the UI can call on its own:
    # take_bets -> deal_step (x each card) -> check_dealer_blackjack -> player turn (hit/stand/split)
    # -> bot_step -> dealer_step -> settle -> end_round (reshuffle check)
    #
    # self.phase says which step is next. The UI only has to:
    #   - BETTING:     call take_bets(...)
    #   - PLAYER_TURN: call hit/stand/split for self.active
    #   - ROUND_OVER:  show results, then call end_round()
    #   - anything else: call step() (one card / one decision per call, so each one can be drawn)

    def __init__(self, players, num_decks=6):
        self.players = players
        self.seats = list(players)  # every seat that ever sat down, kept for the summary screen
        self.shoe = Shoe(num_decks)
        self.shoe_view = ShoeView(self.shoe)   # what bots get: cards/decks left, never the cards
        self.counter = Counter()    # one shared Hi-Lo count: bots read it, the UI shows it
        self.round_number = 0
        self.decision_log = []      # every bot decision record this session, oldest first (UI draws it)
        self.dealer = Dealer(self.counter)
        self.phase = BETTING
        self.active = None          # player whose turn it is (PLAYER_TURN / BOT_TURN)
        self._deal_order = []       # hands still waiting on a card during DEALING
        self._turn_order = []       # players still waiting on their turn

    def seated(self):
        # Players in the current round (they placed a bet)
        return [player for player in self.players if player.hands]

    def deal_to(self, hand, face_up=True):
        # The one place cards leave the shoe, for players and dealer alike, so every face-up card
        # is counted here. The dealer's hole card is dealt face down and counted when it flips
        # (Dealer.reveal_hole_card)
        card = self.shoe.deal_out()
        hand.add_card(card)
        if face_up:
            self.counter.seeCard(card)
        return card

    def waiting_for_input(self):
        # True when step() can't move on by itself
        return self.phase in (BETTING, PLAYER_TURN, ROUND_OVER)

    def step(self):
        # Runs the next automatic step; returns False (and does nothing) when waiting on input
        if self.phase == DEALING:
            self.deal_step()
        elif self.phase == DEALER_CHECK:
            self.check_dealer_blackjack()
        elif self.phase == BOT_TURN:
            self.bot_step(self.active)
        elif self.phase == DEALER_TURN:
            self.dealer_step()
        elif self.phase == SETTLE:
            self.settle()
        else:
            return False
        return True

    # 1. Bets
    def take_bets(self, bets):
        # bets = {player: amount} for human seats; each bot chooses its own (Bot.choose_bet).
        # Returns the players whose bet was refused (they sit this round out)
        self.round_number += 1
        refused = []
        edge = estimated_edge(self.shoe)     # same shoe state for every seat, before any card is dealt
        for player in self.players:
            if player.is_bot:
                amount = self._log(player.choose_bet(self.counter, self.shoe_view, MIN_BET))["amount"]
            else:
                amount = bets.get(player)
            if amount is None or not player.place_bet(amount, edge):
                refused.append(player)
        if self.seated():
            # 1 card to each seat, dealer up card, 2nd card to each seat, dealer hole card
            one_pass = [player.hands[0] for player in self.seated()] + [self.dealer.hand]
            self._deal_order = one_pass * 2
            self.phase = DEALING
        return refused

    # 2. Deal, one card per call
    def deal_step(self):
        # Deals the next card in deal order and returns it
        hand = self._deal_order.pop(0)
        is_hole_card = hand is self.dealer.hand and len(hand.cards) == 1
        card = self.deal_to(hand, face_up=not is_hole_card)
        if not self._deal_order:
            self.phase = DEALER_CHECK
        return card

    def deal(self):
        # Whole deal at once (no animation)
        while self.phase == DEALING:
            self.deal_step()

    # 3. Dealer blackjack check
    def check_dealer_blackjack(self):
        # Dealer blackjack settles every hand now (player blackjacks push) and returns True.
        # Otherwise player blackjacks are paid 3:2 right away so they aren't compared again.
        dealer_blackjack = self.dealer.hand.is_blackjack()
        if dealer_blackjack:
            self.dealer.reveal_hole_card()
        for player in self.seated():
            for hand in player.hands:
                if dealer_blackjack or hand.is_blackjack():
                    player.settle_hand(hand, self.dealer.hand)
        if dealer_blackjack:
            self.phase = SETTLE
        else:
            # Humans act first, then bots, each in seat order
            seated = self.seated()
            self._turn_order = ([p for p in seated if not p.is_bot] +
                                [p for p in seated if p.is_bot])
            self._next_turn()
        return dealer_blackjack

    def _next_turn(self):
        # Moves to the next player with a hand to play; skips to the dealer when nobody is left
        while self._turn_order:
            player = self._turn_order.pop(0)
            if self.current_hand(player) is not None:
                self.active = player
                self.phase = BOT_TURN if player.is_bot else PLAYER_TURN
                return
        self.active = None
        self.phase = DEALER_TURN if self.dealer_should_play() else SETTLE

    def _end_turn_if_done(self):
        # Called after every action: once the active player has no hands left, the next turn starts
        if self.active is not None and self.current_hand(self.active) is None:
            self._next_turn()

    # 4. Player turn (also used by bots)
    def current_hand(self, player):
        # The hand waiting on a decision, or None when the player is done
        for hand in player.hands:
            if hand.status == PLAYING:
                return hand
        return None

    def hit(self, player, hand):
        # One card; a bust loses and is settled immediately. Hitting 21 auto-stands (Hand.add_card)
        card = self.deal_to(hand)
        if hand.is_bust():
            player.settle_hand(hand, self.dealer.hand)
        self._end_turn_if_done()
        return card

    def stand(self, hand):
        hand.stand()
        self._end_turn_if_done()

    def split(self, player, hand):
        # Splits and deals a second card to each hand; False if not allowed
        if not player.split_hand(hand):
            return False
        new_hand = player.hands[player.hands.index(hand) + 1]
        self.deal_to(hand)
        self.deal_to(new_hand)
        self._end_turn_if_done()      # both hands can auto-stand on 21
        return True

    # 5. Bot turns
    def bot_step(self, bot):
        # Asks the bot for one decision and plays it; returns the decision record,
        # or None once the bot has no hands left to play.
        # The bot sees only its own hand, the dealer's up card, the shared count, and the ShoeView
        hand = self.current_hand(bot)
        if hand is None:
            return None
        record = self._log(bot.choose_action(hand, self.dealer.get_up_card(), self.counter, self.shoe_view))
        action = record["action"]
        if action == HIT:
            self.hit(bot, hand)
        elif action == STAND:
            self.stand(hand)
        elif action == SPLIT and self.split(bot, hand):
            pass
        else:
            raise ValueError(f"{bot.name} chose an illegal action: {action!r} on {hand}")
        return record

    def _log(self, record):
        # Adds a bot decision record to the session log (tagged with the round) and returns it
        record["round"] = self.round_number
        self.decision_log.append(record)
        return record

    # 6. Dealer turn
    def dealer_should_play(self):
        # Skip the dealer if every hand is already settled (all busts / blackjacks)
        return any(hand.status != SETTLED for player in self.seated() for hand in player.hands)

    def dealer_step(self):
        # First call reveals the hole card, then one hit per call; False when the dealer is done
        if not self.dealer.hole_revealed:
            self.dealer.reveal_hole_card()
            return True
        if self.dealer.should_hit():
            self.deal_to(self.dealer.hand)
            return True
        self.phase = SETTLE
        return False

    # 7. Settle
    def settle(self):
        # Compares every hand that isn't settled yet against the dealer
        self.dealer.reveal_hole_card()
        for player in self.seated():
            for hand in player.hands:
                if hand.status != SETTLED:
                    player.settle_hand(hand, self.dealer.hand)
        self.phase = ROUND_OVER

    def round_results(self):
        # One row per hand for the results screen: (player, hand, WINS/LOSSES/PUSHES, net $)
        return [(player, hand, result_label(hand.outcome), hand.net)
                for player in self.seated() for hand in player.hands]

    def session_stats(self):
        # Per-seat summary (Player.stats) for every seat, including ones that went broke and left
        return [player.stats() for player in self.seats]

    # 8. End of round + reshuffle check
    def end_round(self):
        # Clears hands, drops broke seats; returns True if the shoe was reshuffled
        for player in self.players:
            player.end_round()
        self.dealer.clear_hand()
        self.players = remove_broke_players(self.players)
        self.active = None
        self._deal_order = []
        self._turn_order = []
        self.phase = BETTING
        if self.shoe.needs_shuffle():
            self.shoe.shuffle()
            self.counter.reset()
            return True
        return False


# Terminal version of a full round (python table.py)
# Drives the table only through table.phase / step(), the same way the pygame screens will

if __name__ == "__main__":
    from betting import is_valid_bet
    from constants import MAX_BET, WINS, LOSSES, PUSHES
    from bot import Bot
    from player import Player

    you = Player("You", 100)
    table = Table([you, Bot("Bot 1", 100), Bot("Bot 2", 100)])

    while you in table.players:
        print(f"\n===== New round =====  {', '.join(str(p) for p in table.players)}")
        bet = input(f"Your bet ({MIN_BET}-{min(MAX_BET, you.bankroll)}, q to quit): ").strip()
        if bet == "q":
            break
        if not bet.isdigit() or not is_valid_bet(int(bet), you.bankroll):
            print("Invalid bet")
            continue
        table.take_bets({you: int(bet)})

        while table.phase != ROUND_OVER:
            phase = table.phase
            if phase == PLAYER_TURN:
                hand = table.current_hand(table.active)
                print(f"\nYour hand: {hand}   Dealer shows: {table.dealer.get_up_card()}   "
                      f"{table.counter}  true {table.counter.trueCount(table.shoe):+.1f}")
                action = input("(h)it, (s)tand, s(p)lit: ").strip()
                if action == "h":
                    print(f"You draw {table.hit(table.active, hand)} -> {hand}")
                elif action == "s":
                    table.stand(hand)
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

        if table.end_round():
            print("Cut card reached, shoe reshuffled")
        if you not in table.players:
            print("You're broke and leave the table")

    print("\n===== Session summary =====")
    for s in table.session_stats():
        print(f"{s['name']}: {s['hands_played']} hands  W/L/P {s[WINS]}/{s[LOSSES]}/{s[PUSHES]}  "
              f"net {s['net']:+}  bankroll ${s['bankroll']}")
        print(f"  bankroll history {s['bankroll_history']}")
        print(f"  EV history       {[round(ev, 2) for ev in s['ev_history']]}")
