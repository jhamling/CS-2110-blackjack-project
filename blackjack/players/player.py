from blackjack.game.betting import is_valid_bet, get_outcome, insurance_payout, payout, result_label
from blackjack.constants import WINS, LOSSES, PUSHES, MIN_BET, MAX_BET, INSURANCE_COST, SURRENDERED
from blackjack.cards.hand import Hand


class Player:
    # A seat at the table: name, bankroll, this round's hands, and the session's results.
    # The human player is a Player; bots are Players that choose their own moves (bot.py)

    is_bot = False      # Bot (bot.py) overrides this; bots make their own decisions
    # How much this seat's playing decisions add to (or cost) the shoe's edge, per initial bet (BJ-62).
    # 0 = basic strategy; the human player is measured against basic strategy too
    play_edge = 0.0

    def __init__(self, name, bankroll):
        # A new seat with this bankroll (not negative) and no hands or results yet
        if bankroll < 0:
            raise ValueError(f"Bankroll can't be negative, got {bankroll}")
        self.name = name
        self.bankroll = bankroll
        self.hands = []                                       # Hand objects for the current round
        self.results = {WINS: 0, LOSSES: 0, PUSHES: 0}        # per hand, blackjacks count as wins
        self.hands_played = 0                                 # settled hands (a split counts as two)
        self.net = 0                                          # total $ won (+) or lost (-) this session
        self.bankroll_history = [bankroll]                    # starting bankroll, then one entry per round
        self.ev_history = [0]                                 # running total of bet x edge, one entry per round
        self.round_ev = 0                                     # bet x edge for the current round
        self.insurance = 0                                    # this round's insurance stake ($0 = none, BJ-68)
        self.insurance_net = 0                                # what insurance won (+) or lost (-) this round

    def place_bet(self, amount, edge=0, max_bet=MAX_BET, min_bet=MIN_BET):
        # Takes the bet out of the bankroll and starts a hand for it; False if the bet isn't valid.
        # edge = estimated player edge at bet time, used for ev_history; min_bet / max_bet = the table's limits
        if not is_valid_bet(amount, self.bankroll, max_bet, min_bet):
            return False
        self.bankroll -= amount
        self.hands.append(Hand(bet=amount))
        self.round_ev += amount * edge
        return True

    def can_split(self, hand):
        # Split is only legal on a pair the bankroll can cover a second bet for
        return hand.can_split() and hand.bet <= self.bankroll

    def can_double(self, hand):
        # Double is only legal on the first 2 cards, with bankroll to match the bet
        return hand.can_double() and hand.bet <= self.bankroll

    def insurance_cost(self):
        # Insurance costs half the bet on the hand the round started with
        return self.hands[0].bet * INSURANCE_COST if self.hands else 0

    def can_insure(self):
        # Insurance is only legal once per round, with bankroll to cover half the bet
        return bool(self.hands) and self.insurance == 0 and self.insurance_cost() <= self.bankroll

    def take_insurance(self):
        # Puts up the insurance stake; False if it isn't allowed
        if not self.can_insure():
            return False
        self.insurance = self.insurance_cost()
        self.bankroll -= self.insurance
        return True

    def settle_insurance(self, dealer_blackjack):
        # Pays (2:1) or loses the insurance stake once the dealer checks for blackjack; returns the net
        if not self.insurance:
            return 0
        self.bankroll += insurance_payout(self.insurance, dealer_blackjack)
        self.insurance_net = self.insurance * 2 if dealer_blackjack else -self.insurance
        self.net += self.insurance_net
        return self.insurance_net

    def can_surrender(self, hand):
        # Late surrender (BJ-70): the first 2 cards of an unsplit hand; costs nothing extra, so no bankroll check
        return hand.can_surrender()

    def surrender_hand(self, hand):
        # Gives up the hand for half its bet back; False if it can't surrender
        if not self.can_surrender(hand):
            return False
        paid = payout(hand.bet, SURRENDERED)
        self.record_result(result_label(SURRENDERED), paid)
        hand.settle(SURRENDERED, paid - hand.bet)
        self.hands_played += 1
        self.net += hand.net
        return True

    def split_hand(self, hand):
        # Split needs a second bet equal to the first; False if the hand can't split or bankroll can't cover it
        if not self.can_split(hand):
            return False
        self.bankroll -= hand.bet
        new_hand = hand.split()
        self.hands.insert(self.hands.index(hand) + 1, new_hand)   # play it right after the original
        return True

    def double_hand(self, hand):
        # Double down needs a second bet equal to the first; False if the hand can't double
        # or the bankroll can't cover it
        if not self.can_double(hand):
            return False
        self.bankroll -= hand.bet
        hand.bet *= 2
        hand.doubled = True
        return True

    def settle_hand(self, hand, dealer_hand):
        # Pays out one hand against the dealer and records the result; returns the outcome
        outcome = get_outcome(hand, dealer_hand)
        paid = payout(hand.bet, outcome)
        self.record_result(result_label(outcome), paid)
        hand.settle(outcome, paid - hand.bet)
        self.hands_played += 1
        self.net += hand.net
        return outcome

    def record_result(self, outcome, amount=0):
        # outcome is WINS, LOSSES, or PUSHES; amount is what goes back to the bankroll (bet + winnings)
        if outcome not in self.results:
            raise ValueError(f"Invalid outcome: {outcome}")
        self.results[outcome] += 1
        self.bankroll += amount

    def end_round(self):
        # Clear hands for the next round; bankroll and stats stay.
        # Seats that sat out still get an entry so every history lines up round by round
        self.bankroll_history.append(self.bankroll)
        self.ev_history.append(self.ev_history[-1] + self.round_ev)
        self.round_ev = 0
        self.hands = []
        self.insurance = 0
        self.insurance_net = 0

    def stats(self):
        # Session summary for the results / summary screen
        return {
            "name": self.name,
            "hands_played": self.hands_played,
            WINS: self.results[WINS],
            LOSSES: self.results[LOSSES],
            PUSHES: self.results[PUSHES],
            "net": self.net,
            "bankroll": self.bankroll,
            "bankroll_history": list(self.bankroll_history),
            "ev_history": list(self.ev_history),
        }

    def is_broke(self, min_bet=MIN_BET):
        # Broke = can't cover the table minimum
        return self.bankroll < min_bet

    def __repr__(self):
        # e.g. Player('You', 1000) in test failures
        return f"Player({self.name!r}, {self.bankroll!r})"

    def __str__(self):
        # e.g. 'You: $1000' for the terminal game
        return f"{self.name}: ${self.bankroll}"
