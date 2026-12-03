from blackjack.constants import DEALER_STANDS_ON
from blackjack.cards.hand import Hand


class Dealer:
    # The house hand: hits on 16 or less, stands on all 17s. The second card (hole card) stays face
    # down until the players are done

    def __init__(self, counter=None):
        # An empty hand, hole card face down. counter = the table's shared Counter
        self.hand = Hand()
        self.hole_revealed = False    # second card stays face down until the players are done
        self.counter = counter        # table's shared Counter; sees the hole card when it flips

    def get_up_card(self):
        # The face-up card players can see
        return self.hand.cards[0] if self.hand.cards else None

    def reveal_hole_card(self):
        # Safe to call more than once: the hole card is only counted the first time it flips
        if self.hole_revealed:
            return
        self.hole_revealed = True
        if self.counter is not None and len(self.hand.cards) >= 2:
            self.counter.see_card(self.hand.cards[1])

    def should_hit(self):
        # Hits on 16 or less, stands on all 17s
        return self.hand.get_value() < DEALER_STANDS_ON

    def clear_hand(self):
        # Fresh hand for the next round
        self.hand = Hand()
        self.hole_revealed = False

    def __str__(self):
        # The dealer's hand for the terminal game, hiding the hole card until it's revealed
        if self.hole_revealed or len(self.hand.cards) < 2:
            return str(self.hand)
        return f"{self.get_up_card()}, [hidden]"
