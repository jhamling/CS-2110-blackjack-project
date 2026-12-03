from blackjack.constants import PLAYING, STOOD, BUST, BLACKJACK, SETTLED, DOUBLE_AFTER_SPLIT


class Hand:
    # One hand of cards and its bet. status: playing / stood / bust / blackjack / settled;
    # once settled, outcome (WINS / LOSSES / PUSHES / BLACKJACK) and net $ won or lost

    def __init__(self, bet=0, is_split=False):
        # An empty hand for this bet; is_split marks a hand made by splitting
        self.cards = []
        self.bet = bet
        self.is_split = is_split    # split hands can't be a natural blackjack
        self.status = PLAYING
        self.outcome = None         # WINS / LOSSES / PUSHES / BLACKJACK once settled
        self.net = 0                # $ won (+) or lost (-) on this hand once settled
        self.doubled = False        # doubled down: bet doubled, exactly one more card

    def add_card(self, card):
        # Adds a card and updates the status: bust over 21, blackjack on a 2-card 21, otherwise
        # auto-stands on 21
        self.cards.append(card)
        if self.is_bust():
            self.status = BUST
        elif self.is_blackjack():
            self.status = BLACKJACK
        elif self.get_value() == 21:
            self.status = STOOD     # auto-stand at 21

    def _value_and_soft(self):
        # Count every ace as 11, then drop aces to 1 one at a time while busting
        total = sum(card.get_value() for card in self.cards)
        soft_aces = sum(1 for card in self.cards if card.is_ace())
        while total > 21 and soft_aces > 0:
            total -= 10
            soft_aces -= 1
        return total, soft_aces > 0

    def get_value(self):
        # Best total: aces count 11 unless that would bust
        return self._value_and_soft()[0]

    def is_soft(self):
        # True when an ace is still being counted as 11
        return self._value_and_soft()[1]

    def is_bust(self):
        # Over 21
        return self.get_value() > 21

    def is_blackjack(self):
        # A natural: 21 with the first 2 cards, never after a split
        return len(self.cards) == 2 and self.get_value() == 21 and not self.is_split

    def can_split(self):
        # Two cards of the same rank (whether the bankroll covers it is Player.can_split)
        return len(self.cards) == 2 and self.cards[0].rank == self.cards[1].rank

    def can_double(self):
        # First 2 cards only, still being played (split hands too if DOUBLE_AFTER_SPLIT)
        return (len(self.cards) == 2 and self.status == PLAYING
                and (DOUBLE_AFTER_SPLIT or not self.is_split))

    def can_surrender(self):
        # Late surrender (BJ-70): the first 2 cards only, still being played, and not a split hand
        return len(self.cards) == 2 and self.status == PLAYING and not self.is_split

    def split(self):
        # Moves the second card into a new hand with the same bet; returns the new hand
        if not self.can_split():
            raise ValueError("Hand can't be split")
        new_hand = Hand(self.bet, is_split=True)
        new_hand.cards.append(self.cards.pop())
        self.is_split = True
        return new_hand

    def stand(self):
        # No more cards; only a hand that's still being played can stand
        if self.status == PLAYING:
            self.status = STOOD

    def settle(self, outcome=None, net=0):
        # Marks the hand as paid: outcome is WINS / LOSSES / PUSHES / BLACKJACK / SURRENDERED, net the $ won (+) or lost (-)
        self.status = SETTLED
        self.outcome = outcome
        self.net = net

    def __str__(self):
        # e.g. 'K of Spades, 7 of Hearts (17)' for the terminal game
        return ", ".join(str(card) for card in self.cards) + f" ({self.get_value()})"
