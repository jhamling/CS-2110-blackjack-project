import random

from blackjack.cards.card import Card
from blackjack.constants import RANK_VALUES, SUITS, CARDS_PER_DECK, PENETRATION_RANGES


def penetration_range(num_decks):
    # Use the closest listed format at or below num_decks (e.g. 4 decks -> double-deck range)
    key = max(k for k in PENETRATION_RANGES if k <= num_decks)
    return PENETRATION_RANGES[key]


class Shoe:

    def __init__(self, num_decks):
        if num_decks < 1:
            raise ValueError(f"num_decks must be at least 1, got {num_decks}")
        self.num_decks = num_decks
        self.cards = []
        self.cut_position = 0
        self.dealt = 0
        self.shuffle()

    def shuffle(self, keep_out=()):
        # Rebuild the full shoe so dealt cards come back in.
        # keep_out = cards still on the table (mid-round reshuffle); they stay out of the new shoe
        self.cards = [Card(rank, suit)
                      for _ in range(self.num_decks)
                      for suit in SUITS
                      for rank in RANK_VALUES]
        for card in keep_out:
            match = next(c for c in self.cards if c.rank == card.rank and c.suit == card.suit)
            self.cards.remove(match)
        random.shuffle(self.cards)
        low, high = penetration_range(self.num_decks)
        self.cut_position = int(len(self.cards) * random.uniform(low, high))
        self.dealt = 0

    def deal_out(self):
        # Returns None instead of crashing when the shoe is empty
        if not self.cards:
            return None
        self.dealt += 1
        return self.cards.pop()

    def cards_left(self):
        return len(self.cards)

    def decks_left(self):
        return self.cards_left() / CARDS_PER_DECK

    def needs_shuffle(self):
        return self.dealt >= self.cut_position


class ShoeView:
    # What a real player can see of the shoe: how much is left (from the discard tray),
    # never which cards are in it. Bots get this instead of the Shoe itself.

    def __init__(self, shoe):
        self._shoe = shoe

    def cards_left(self):
        return self._shoe.cards_left()

    def decks_left(self):
        return self._shoe.decks_left()
