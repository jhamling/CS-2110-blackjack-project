import random
import unittest

from blackjack.cards.card import Card
from blackjack.cards.shoe import Shoe, ShoeView
from blackjack.constants import BET, HI_LO_VALUES, KO_BIG_BET_UNITS, KO_KEY_COUNTS, KO_VALUES, MIN_BET
from blackjack.counting.counter import Counter
from blackjack.counting.ko import initial_running_count, key_count, ko_running_count
from blackjack.game.seating import create_table
from blackjack.game.simulation import simulate
from blackjack.players.basic_strategy_bot import BasicStrategyBot
from blackjack.players.ko_bot import KOBot
from blackjack.players.roster import BOTS
from tests.test_cards import make_hand

# BJ-47: the Knock-Out (KO) count and the KO Rookie bot, without pygame


def seen(*ranks):
    # A Counter that has seen these cards
    counter = Counter()
    for rank in ranks:
        counter.see_card(Card(rank, "Clubs"))
    return counter


class TestKOCount(unittest.TestCase):

    def test_card_values(self):
        # 2-7 = +1, 8-9 = 0, 10-A = -1 (only the 7 differs from Hi-Lo)
        for rank in "234567":
            self.assertEqual(KO_VALUES[rank], 1, rank)
        for rank in "89":
            self.assertEqual(KO_VALUES[rank], 0, rank)
        for rank in ("10", "J", "Q", "K", "A"):
            self.assertEqual(KO_VALUES[rank], -1, rank)
        differ = [rank for rank in KO_VALUES if KO_VALUES[rank] != HI_LO_VALUES[rank]]
        self.assertEqual(differ, ["7"])

    def test_one_deck_adds_up_to_plus_four(self):
        self.assertEqual(sum(KO_VALUES[rank] * 4 for rank in KO_VALUES), 4)

    def test_initial_running_count(self):
        # 4 - 4 x decks: 1 -> 0, 2 -> -4, 6 -> -20, 8 -> -28 (the book's examples, p. 63)
        for decks, irc in ((1, 0), (2, -4), (4, -12), (6, -20), (8, -28)):
            self.assertEqual(initial_running_count(decks), irc, decks)

    def test_whole_shoe_ends_at_plus_four(self):
        # Count every card of a full shoe from the IRC: always +4, whatever the deck count
        for decks in range(1, 9):
            counter = Counter()
            for card in Shoe(decks).cards:
                counter.see_card(card)
            self.assertEqual(ko_running_count(counter, decks), 4, decks)

    def test_running_count_from_the_shared_counter(self):
        counter = seen("2", "7", "7", "K", "A", "8", "5")             # KO: +1 +1 +1 -1 -1 0 +1 = +2
        self.assertEqual(ko_running_count(counter, 6), -20 + 2)
        self.assertEqual(counter.running_count, 0)                    # Hi-Lo: the 7s are 0 -> 0
        self.assertEqual(counter.running_count_for(HI_LO_VALUES), counter.running_count)

    def test_reshuffle_resets_the_tally(self):
        counter = seen("2", "3", "4")
        counter.reset()
        self.assertEqual(ko_running_count(counter, 2), -4)

    def test_key_counts(self):
        # The cited values (constants.KO_KEY_COUNTS): every deck count the setup screen allows has one,
        # and more decks never means a higher trigger
        self.assertEqual(key_count(2), 1)                              # stated in the book, p. 77
        self.assertEqual([key_count(d) for d in (1, 4, 6, 8)], [2, -1, -4, -6])
        self.assertEqual(sorted(KO_KEY_COUNTS), list(range(1, 9)))
        triggers = [key_count(d) for d in range(1, 9)]
        self.assertEqual(triggers, sorted(triggers, reverse=True))
        with self.assertRaises(ValueError):
            key_count(9)


class FakeShoe:
    # Just the deck count a bot can see
    def __init__(self, decks):
        self.decks = decks

    def num_decks(self):
        return self.decks

    def decks_left(self):
        return self.decks


class TestKOBot(unittest.TestCase):

    def bet(self, counter, decks=2, bankroll=1000):
        return KOBot("KO", bankroll).choose_bet(counter, FakeShoe(decks), MIN_BET)

    def test_minimum_below_the_key_count(self):
        record = self.bet(Counter())                                   # 2 decks: RC -4 < key +1
        self.assertEqual((record["action"], record["amount"], record["bet_units"]), (BET, MIN_BET, 1))
        self.assertEqual(record["running_count"], -4)
        self.assertEqual(record["reason"], "KO RC -4 < key +1 -> bet $10")

    def test_jumps_at_the_key_count(self):
        # The book's own example (p. 77-78): 2 decks, the RC reaches the key count of +1 -> jump the bet
        counter = seen("2", "3", "4", "5", "6")                         # -4 + 5 = +1
        record = self.bet(counter)
        self.assertEqual(record["amount"], KO_BIG_BET_UNITS * MIN_BET)
        self.assertEqual(record["reason"], f"KO RC +1 >= key +1 -> bet ${KO_BIG_BET_UNITS * MIN_BET}")
        self.assertEqual(self.bet(seen("2", "3", "4", "5"))["amount"], MIN_BET)    # +0: one short

    def test_trigger_follows_the_deck_count(self):
        counter = seen(*["2"] * 16)                                     # 6 decks: -20 + 16 = -4 = key
        self.assertEqual(self.bet(counter, decks=6)["amount"], KO_BIG_BET_UNITS * MIN_BET)
        self.assertEqual(self.bet(counter, decks=8)["amount"], MIN_BET)                # 8 decks: -12 < -6

    def test_never_over_bankroll(self):
        record = self.bet(seen(*["2"] * 5), bankroll=35)
        self.assertEqual((record["amount"], record["bet_units"]), (30, 3))
        self.assertIn("bankroll only covers 3", record["reason"])

    def test_plays_basic_strategy(self):
        # K-O Rookie has no play changes: same chart play as Basic at any count
        hot = seen(*["2"] * 40)
        ko, basic = KOBot("KO", 1000), BasicStrategyBot("Basic", 1000)
        for ranks in (("10", "6"), ("A", "7"), ("8", "8"), ("10", "2"), ("5", "6")):
            for up in ("2", "6", "10", "A"):
                a = ko.choose_action(make_hand(*ranks, bet=10), Card(up, "Clubs"), hot, FakeShoe(6))
                b = basic.choose_action(make_hand(*ranks, bet=10), Card(up, "Clubs"), hot, FakeShoe(6))
                self.assertEqual((a["action"], a["chart_key"]), (b["action"], b["chart_key"]), (ranks, up))
                self.assertEqual(a["running_count"], -20 + 40)
                self.assertIsNone(a["true_count"])


class TestKOAtTheTable(unittest.TestCase):

    def test_in_the_roster_and_seats(self):
        self.assertIs(BOTS["ko"], KOBot)
        table = create_table(["hilo", "ko"], num_decks=2)
        self.assertEqual([p.name for p in table.players[1:]], ["Hi-Lo", "KO"])     # bots are named by strategy
        everyone = create_table(list(BOTS))                             # any number of bots can sit
        self.assertEqual([p.name for p in everyone.players[1:]], ["Mimic", "Basic", "Hi-Lo", "KO"])

    def test_shoe_view_shows_the_deck_count(self):
        self.assertEqual(ShoeView(Shoe(6)).num_decks(), 6)

    def test_bets_use_the_table_count(self):
        # A real table: before the first card the KO bot sees the IRC and bets the minimum
        random.seed(4)
        table = create_table(["ko"], num_decks=1)
        table.take_bets({table.players[0]: MIN_BET})
        record = table.decision_log[-1]
        self.assertEqual((record["strategy"], record["running_count"], record["amount"]), ("KO", 0, MIN_BET))

    def test_simulation_same_hands_as_basic(self):
        # Same chart + same seed = same cards and results as Basic; only the bets differ (it jumps sometimes)
        basic = simulate(BasicStrategyBot, 2000, num_decks=2, seed=9)
        ko = simulate(KOBot, 2000, num_decks=2, seed=9)
        for key in ("hands", "wins", "losses", "pushes"):
            self.assertEqual(basic[key], ko[key], key)
        self.assertGreater(ko["avg_bet"], basic["avg_bet"])


if __name__ == "__main__":
    unittest.main()
