import unittest

from blackjack.cards.card import Card
from blackjack.cards.shoe import Shoe, ShoeView
from blackjack.constants import BET, BLACKJACK, HIT, LOSSES, PUSHES, STAND, WINS
from blackjack.counting.counter import Counter
from blackjack.game.betting import get_outcome, is_valid_bet, payout
from blackjack.players.bot import Bot
from blackjack.players.player import Player
from tests.test_cards import make_hand


class TestBetting(unittest.TestCase):

    def test_valid_bet(self):
        self.assertFalse(is_valid_bet(5, 100))      # under the minimum
        self.assertFalse(is_valid_bet(50, 40))      # more than the bankroll
        self.assertTrue(is_valid_bet(25, 100))

    def test_outcomes(self):
        self.assertEqual(get_outcome(make_hand("A", "K"), make_hand("K", "Q")), BLACKJACK)
        self.assertEqual(get_outcome(make_hand("A", "K"), make_hand("A", "Q")), PUSHES)
        self.assertEqual(get_outcome(make_hand("K", "Q", "5"), make_hand("K", "Q", "5")), LOSSES)

    def test_payout(self):
        self.assertEqual(payout(10, BLACKJACK), 25)
        self.assertEqual(payout(10, WINS), 20)
        self.assertEqual(payout(10, PUSHES), 10)
        self.assertEqual(payout(10, LOSSES), 0)


class TestPlayer(unittest.TestCase):

    def test_bet_and_win(self):
        p = Player("Alice", 100)
        self.assertFalse(p.place_bet(150))
        self.assertTrue(p.place_bet(25))
        self.assertEqual(p.bankroll, 75)
        p.record_result(WINS, 50)
        p.end_round()
        self.assertEqual(p.bankroll, 125)
        self.assertEqual(p.bankroll_history, [100, 125])
        self.assertEqual(p.hands, [])

    def test_negative_bankroll(self):
        with self.assertRaises(ValueError):
            Player("Bob", -1)


class TestBot(unittest.TestCase):

    def setUp(self):
        self.bot = Bot("Bot 1", 100)
        self.counter = Counter()
        self.shoe = ShoeView(Shoe(6))

    def test_flat_min_bet(self):
        record = self.bot.choose_bet(self.counter, self.shoe, 10)
        self.assertEqual((record["action"], record["amount"], record["bet_units"]), (BET, 10, 1.0))
        self.assertTrue(record["reason"])

    def test_mimic_rule(self):
        up = Card("10", "Clubs")
        self.assertEqual(self.bot.choose_action(make_hand("10", "6", bet=10), up, self.counter, self.shoe)["action"], HIT)
        self.assertEqual(self.bot.choose_action(make_hand("10", "7", bet=10), up, self.counter, self.shoe)["action"], STAND)

    def test_chart_keys(self):
        self.assertEqual(self.bot.chart_key(make_hand("10", "6", bet=10), Card("10", "Clubs")), ("hard", 16, 10))
        self.assertEqual(self.bot.chart_key(make_hand("A", "7", bet=10), Card("6", "Clubs")), ("soft", 18, 6))
        self.assertEqual(self.bot.chart_key(make_hand("8", "8", bet=10), Card("A", "Clubs")), ("pairs", 8, 11))

    def test_unaffordable_pair_uses_hard_table(self):
        broke = Bot("Broke", 5)
        self.assertEqual(broke.chart_key(make_hand("8", "8", bet=10), Card("A", "Clubs"))[0], "hard")


if __name__ == "__main__":
    unittest.main()
