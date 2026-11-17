from constants import HI_LO_VALUES, MIN_DECKS_LEFT


class Counter:
    # Hi-Lo card counter. The table owns one shared counter: bots read it, the UI shows it.
    # Table feeds it every card as it turns face up, and resets it on every reshuffle.

    def __init__(self):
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
        return f"Running count: {self.running_count:+}"


# test

if __name__ == "__main__":
    from card import Card
    from shoe import Shoe

    counter = Counter()
    for rank in ("2", "5", "K", "A", "9", "3"):
        counter.seeCard(Card(rank, "Spades"))
    print(counter)                          # Running count: +1  (2, 5, 3 = +3; K, A = -2; 9 = 0)

    shoe = Shoe(6)
    print(counter.trueCount(shoe))          # 1 / 6 decks = 0.1666...
    while shoe.cards_left() > 10:
        shoe.deal_out()
    print(counter.trueCount(shoe))          # 2.0 (10 cards < half a deck, so divides by 0.5)

    counter.reset()
    print(counter)                          # Running count: +0
