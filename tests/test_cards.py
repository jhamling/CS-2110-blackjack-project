import unittest

from blackjack.cards.card import Card
from blackjack.cards.hand import Hand
from blackjack.cards.shoe import Shoe, ShoeView
from blackjack.constants import BLACKJACK, BUST, STOOD


def make_hand(*ranks, bet=0, is_split=False):
    hand = Hand(bet=bet, is_split=is_split)
    for rank in ranks:
        hand.add_card(Card(rank, "Spades"))
    return hand


class TestCard(unittest.TestCase):

    def test_values(self):
        self.assertEqual(Card("K", "Spades").get_value(), 10)
        self.assertEqual(Card("A", "Hearts").get_value(), 11)
        self.assertGreater(Card("K", "Spades").get_value(), Card("9", "Hearts").get_value())

    def test_str(self):
        self.assertEqual(str(Card("K", "Spades")), "K of Spades")

    def test_invalid_card(self):
        with self.assertRaises(ValueError):
            Card("1", "Spades")
        with self.assertRaises(ValueError):
            Card("K", "Stars")


class TestHand(unittest.TestCase):

    def test_blackjack(self):
        hand = make_hand("A", "K")
        self.assertTrue(hand.is_blackjack())
        self.assertEqual(hand.status, BLACKJACK)

    def test_soft_hand_drops_ace(self):
        hand = make_hand("A", "6")
        self.assertEqual((hand.get_value(), hand.is_soft()), (17, True))
        hand.add_card(Card("9", "Clubs"))
        self.assertEqual((hand.get_value(), hand.is_soft()), (16, False))

    def test_bust(self):
        hand = make_hand("K", "Q", "5")
        self.assertTrue(hand.is_bust())
        self.assertEqual(hand.status, BUST)

    def test_auto_stand_at_21(self):
        self.assertEqual(make_hand("7", "7", "7").status, STOOD)

    def test_split(self):
        pair = make_hand("8", "8", bet=25)
        self.assertTrue(pair.can_split())
        second = pair.split()
        self.assertEqual((pair.get_value(), second.get_value(), second.bet), (8, 8, 25))

    def test_split_hand_is_not_blackjack(self):
        self.assertFalse(make_hand("A", "K", is_split=True).is_blackjack())


class TestShoe(unittest.TestCase):

    def test_full_shoe(self):
        shoe = Shoe(6)
        self.assertEqual(shoe.cards_left(), 312)
        self.assertEqual(shoe.decks_left(), 6.0)
        self.assertTrue(209 <= shoe.cut_position <= 259)    # 67%-83% penetration

    def test_empty_shoe_returns_none(self):
        shoe = Shoe(1)
        while shoe.cards_left():
            shoe.deal_out()
        self.assertIsNone(shoe.deal_out())
        shoe.shuffle()
        self.assertEqual(shoe.cards_left(), 52)

    def test_view_hides_cards(self):
        view = ShoeView(Shoe(2))
        self.assertEqual(view.cards_left(), 104)
        self.assertFalse(hasattr(view, "cards"))
        self.assertFalse(hasattr(view, "deal_out"))


if __name__ == "__main__":
    unittest.main()
