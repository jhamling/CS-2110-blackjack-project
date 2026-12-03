from blackjack.constants import HI_LO_VALUES, MIN_DECKS_LEFT


class Counter:
    # Hi-Lo card counter. The table owns one shared counter: bots read it, the UI shows it.
    # Table feeds it every card as it turns face up, and resets it on every reshuffle.
    # It also tallies how many of each rank have shown since the shuffle (what anyone at the table could
    # see), so other count systems, like the KO bot's (BJ-47), can be worked out from the same cards.

    def __init__(self):
        # A fresh shoe: running count 0, no cards seen
        self.running_count = 0
        self.cards_seen = 0
        self.ranks_seen = {}        # {rank: how many have shown since the shuffle}

    def see_card(self, card):
        # Call once for each face-up card (and the dealer's hole card when it's flipped)
        self.running_count += HI_LO_VALUES[card.rank]
        self.cards_seen += 1
        self.ranks_seen[card.rank] = self.ranks_seen.get(card.rank, 0) + 1

    def true_count(self, shoe):
        # Running count per deck left in the shoe (at least MIN_DECKS_LEFT so it can't divide by zero)
        return self.running_count / max(shoe.decks_left(), MIN_DECKS_LEFT)

    def running_count_for(self, values, start=0):
        # The running count another system would have over the same cards: start + each seen card's value
        # in `values` (e.g. KO_VALUES). With HI_LO_VALUES and start 0 it equals running_count
        return start + sum(values[rank] * seen for rank, seen in self.ranks_seen.items())

    def reset(self):
        # Fresh count after a reshuffle
        self.running_count = 0
        self.cards_seen = 0
        self.ranks_seen = {}

    def __str__(self):
        # e.g. 'Running count: +3'
        return f"Running count: {self.running_count:+}"
