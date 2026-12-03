from blackjack.game.betting import remove_broke_players, estimated_edge, result_label
from blackjack.constants import (BET, MAX_BET, MIN_BET, PLAYING, SETTLED, HIT, STAND, SPLIT, DOUBLE, SURRENDER,
                       INSURE, NO_INSURANCE, BETTING, DEALING, INSURANCE, DEALER_CHECK, PLAYER_TURN, BOT_TURN,
                       DEALER_TURN, SETTLE, ROUND_OVER)
from blackjack.counting.counter import Counter
from blackjack.game.dealer import Dealer
from blackjack.cards.shoe import Shoe, ShoeView


class Table:
    # Runs rounds for a set of seats. Each method is one step the UI can call on its own:
    # take_bets -> deal_step (x each card) -> [insurance, dealer Ace only] -> check_dealer_blackjack
    # -> player turn (hit/stand/double/split/surrender)
    # -> bot_step -> dealer_step -> settle -> end_round (reshuffle check)
    #
    # self.phase says which step is next. The UI only has to:
    #   - BETTING:     call take_bets(...)
    #   - INSURANCE:   while waiting_for_input(), call insure(...) for each seat in insurance_waiting
    #   - PLAYER_TURN: call hit/stand/double/split/surrender for self.active
    #   - ROUND_OVER:  show results, then call end_round()
    #   - anything else: call step() (one card / one decision per call, so each one can be drawn)

    def __init__(self, players, num_decks=6, max_bet=MAX_BET, min_bet=MIN_BET):
        # A table for these players (you first, then the bots) with a fresh num_decks shoe.
        # min_bet / max_bet = the table limits (the game uses MIN_BET / MAX_BET; Simulation mode picks its own,
        # BJ-48). A max under the min is raised to the min: everyone flat-bets
        self.players = players
        self.min_bet = min_bet
        self.max_bet = max(max_bet, min_bet)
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
        self.insurance_waiting = [] # human seats yet to answer the insurance offer (INSURANCE)

    def shoe_edge(self):
        # A basic-strategy player's estimated edge on the next round from the current true count (BJ-62)
        return estimated_edge(self.counter.true_count(self.shoe))

    def preview_bet_record(self, bot):
        # The bet record a bot would make if bets were taken now (BJ-62, BJ-56): asks it the same way
        # take_bets does, but places nothing and logs nothing. Bots' bet choices only read the count, so
        # asking early is safe
        return bot.choose_bet(self.counter, self.shoe_view, self.min_bet, self.max_bet)

    def preview_bet(self, bot):
        # What a bot would bet if bets were taken now (see preview_bet_record)
        return self.preview_bet_record(bot)["amount"]

    def last_play(self):
        # The newest hit / stand / double / split decision a bot made this round, or None (BJ-56). Bets and
        # insurance answers are skipped
        for record in reversed(self.decision_log):
            if record["round"] != self.round_number:
                return None
            if record["action"] not in (BET, INSURE, NO_INSURANCE):
                return record
        return None

    def seated(self):
        # Players in the current round (they placed a bet)
        return [player for player in self.players if player.hands]

    def deal_to(self, hand, face_up=True):
        # The one place cards leave the shoe, for players and dealer alike, so every face-up card
        # is counted here. The dealer's hole card is dealt face down and counted when it flips
        # (Dealer.reveal_hole_card)
        if self.shoe.cards_left() == 0:
            self._reshuffle_mid_round()
        card = self.shoe.deal_out()
        hand.add_card(card)
        if face_up:
            self.counter.see_card(card)
        return card

    def _reshuffle_mid_round(self):
        # The shoe ran out mid-round (few decks, many seats, splits): shuffle the discards back in,
        # keeping the cards on the table out. The new count starts from the face-up cards still on
        # the table, since they're out of the new shoe and everyone can see them
        dealer_cards = self.dealer.hand.cards
        player_cards = [card for player in self.seated() for hand in player.hands for card in hand.cards]
        self.shoe.shuffle(keep_out=player_cards + dealer_cards)
        self.counter.reset()
        hole_card = dealer_cards[1] if len(dealer_cards) >= 2 and not self.dealer.hole_revealed else None
        for card in player_cards + dealer_cards:
            if card is not hole_card:
                self.counter.see_card(card)

    def waiting_for_input(self):
        # True when step() can't move on by itself
        return self.phase in (BETTING, PLAYER_TURN, ROUND_OVER) or (self.phase == INSURANCE and
                                                                    bool(self.insurance_waiting))

    def step(self):
        # Runs the next automatic step; returns False (and does nothing) when waiting on input
        if self.waiting_for_input():
            return False
        if self.phase == DEALING:
            self.deal_step()
        elif self.phase == INSURANCE:
            self.bot_insurance()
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
        edge = self.shoe_edge()              # same shoe state for every seat, before any card is dealt
        for player in self.players:
            if player.is_bot:
                amount = self._log(player.choose_bet(self.counter, self.shoe_view, self.min_bet,
                                                     self.max_bet))["amount"]
            else:
                amount = bets.get(player)
            # Each seat's expected value: its bet x (the shoe's edge + what its own play adds or costs)
            if amount is None or not player.place_bet(amount, edge + player.play_edge, self.max_bet,
                                                      self.min_bet):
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
            up_card = self.dealer.get_up_card()
            if up_card is not None and up_card.rank == "A":     # insurance first (BJ-68)
                self.phase = INSURANCE
                self.insurance_waiting = [p for p in self.seated() if not p.is_bot]
        return card

    def deal(self):
        # Whole deal at once (no animation)
        while self.phase == DEALING:
            self.deal_step()

    # 3. Insurance (dealer shows an Ace, BJ-68): human seats answer first, then the bots in one step
    def insure(self, player, take):
        # A human seat's answer to the insurance offer; False (and still waiting) if it can't afford it
        if player not in self.insurance_waiting:
            return False
        if take and not player.take_insurance():
            return False
        self.insurance_waiting.remove(player)
        return True

    def bot_insurance(self):
        # Every seated bot takes insurance or not (each decision is logged), then on to the blackjack check
        for bot in self.seated():
            if bot.is_bot:
                record = self._log(bot.choose_insurance(self.counter, self.shoe_view))
                if record["action"] == INSURE:
                    bot.take_insurance()
        self.phase = DEALER_CHECK

    # 4. Dealer blackjack check
    def check_dealer_blackjack(self):
        # Pays or takes every insurance bet. Dealer blackjack then settles every hand (player blackjacks push)
        # and returns True. Otherwise player blackjacks are paid 3:2 right away so they aren't compared again
        dealer_blackjack = self.dealer.hand.is_blackjack()
        for player in self.seated():
            player.settle_insurance(dealer_blackjack)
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

    # 5. Player turn (also used by bots)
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
        # The hand stops taking cards; the turn moves on once every hand of the player is done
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

    def surrender(self, player, hand):
        # Late surrender (BJ-70): the hand is over, half the bet comes back; False if not allowed
        if not player.surrender_hand(hand):
            return False
        self._end_turn_if_done()
        return True

    def double(self, player, hand):
        # Doubles the bet, deals exactly one card, then the hand stands (a bust settles as a loss).
        # Returns the card, or None if doubling isn't allowed (not 2 cards, or bankroll can't cover it)
        if not player.double_hand(hand):
            return None
        card = self.deal_to(hand)
        if hand.is_bust():
            player.settle_hand(hand, self.dealer.hand)
        else:
            hand.stand()
        self._end_turn_if_done()
        return card

    # 6. Bot turns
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
        elif action == DOUBLE and self.double(bot, hand) is not None:
            pass
        elif action == SURRENDER and self.surrender(bot, hand):
            pass
        else:
            raise ValueError(f"{bot.name} chose an illegal action: {action!r} on {hand}")
        return record

    def _log(self, record):
        # Adds a bot decision record to the session log (tagged with the round) and returns it
        record["round"] = self.round_number
        self.decision_log.append(record)
        return record

    # 7. Dealer turn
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

    # 8. Settle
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

    # 9. End of round + reshuffle check
    def end_round(self):
        # Clears hands, drops broke seats; returns True if the shoe was reshuffled
        for player in self.players:
            player.end_round()
        self.dealer.clear_hand()
        self.players = remove_broke_players(self.players)
        self.active = None
        self._deal_order = []
        self._turn_order = []
        self.insurance_waiting = []
        self.phase = BETTING
        if self.shoe.needs_shuffle():
            self.shoe.shuffle()
            self.counter.reset()
            return True
        return False
