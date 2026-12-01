from blackjack.constants import RANK_VALUES, SUITS


class Card:

    # Basic card values as integers
    # Follows normal blackjack convention Face cards = 10
    # Important to remember that A can equal 1 if 10 would bust the player *handle in counting logic*

    def __init__(self, rank, suit):
        # A card with a rank from RANK_VALUES and a suit from SUITS; anything else raises ValueError
        if rank not in RANK_VALUES:
            raise ValueError(f"Invalid rank: {rank}")
        self.rank = rank

        if suit not in SUITS:
            raise ValueError(f"Invalid suit: {suit}")
        self.suit = suit

    def get_value(self):
        # Blackjack value: 2-10 as printed, J/Q/K 10, A 11 (Hand drops an ace to 1 when 11 would bust)
        return RANK_VALUES[self.rank]

    # checks if A is important for counting logic
    def is_ace(self):
        return self.rank == "A"
    
    def __repr__(self):
        # How a card shows in lists and test failures
        return f"Card({self.rank!r}, {self.suit!r})"   # Card('K', 'Spades')

    def __str__(self):
        # How a card shows in the terminal game
        return f"{self.rank} of {self.suit}"           # K of Spades
