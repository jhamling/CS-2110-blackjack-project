from blackjack.constants import HI_LO_VALUES, MIN_DECKS_LEFT


class Counter:
    # Hi-Lo card counter. The table owns one shared counter: bots read it, the UI shows it.
    # Table feeds it every card as it turns face up, and resets it on every reshuffle.

    def __init__(self):
        # A fresh shoe: running count 0, no cards seen
        self.running_count = 0
        self.cards_seen = 0

    def seeCard(self, card):
        # Call once for each face-up card (and the dealer's hole card when it's flipped)
        self.running_count += HI_LO_VALUES[card.rank]
        self.cards_seen += 1

    def trueCount(self, shoe):
        # Running count per deck left in the shoe (at least MIN_DECKS_LEFT so it can't divide by zero)
        return self.running_count / max(shoe.decks_left(), MIN_DECKS_LEFT)

    def reset(self):
        # Fresh count after a reshuffle
        self.running_count = 0
        self.cards_seen = 0

    def __str__(self):
        # e.g. 'Running count: +3'
        return f"Running count: {self.running_count:+}"
