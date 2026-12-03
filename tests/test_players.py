import unittest

from blackjack.cards.card import Card
from blackjack.cards.shoe import Shoe, ShoeView
from blackjack.constants import BET, BLACKJACK, HIT, LOSSES, PUSHES, STAND, WINS
from blackjack.counting.counter import Counter
from blackjack.game.betting import get_outcome, is_valid_bet, payout
from blackjack.constants import DOUBLE, SPLIT, SURRENDER
from blackjack.players.basic_strategy_bot import BasicStrategyBot
from blackjack.players.bot import Bot
from blackjack.players.hilo_bot import HiLoBot, ramp_start, ramp_units
from blackjack.players.mimic_bot import MimicBot
from blackjack.players.strategy_chart import HARD, HI_LO_DEVIATIONS, HI_LO_SURRENDER, PAIRS, SOFT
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

    def test_base_bot_has_no_strategy(self):
        with self.assertRaises(NotImplementedError):
            self.bot.choose_action(make_hand("10", "6", bet=10), Card("10", "Clubs"), self.counter, self.shoe)

    def test_chart_keys(self):
        self.assertEqual(self.bot.chart_key(make_hand("10", "6", bet=10), Card("10", "Clubs")), ("hard", 16, 10))
        self.assertEqual(self.bot.chart_key(make_hand("A", "7", bet=10), Card("6", "Clubs")), ("soft", 18, 6))
        self.assertEqual(self.bot.chart_key(make_hand("8", "8", bet=10), Card("A", "Clubs")), ("pairs", 8, 11))

    def test_unaffordable_pair_uses_hard_table(self):
        broke = Bot("Broke", 5)
        self.assertEqual(broke.chart_key(make_hand("8", "8", bet=10), Card("A", "Clubs"))[0], "hard")


class TestMimicBot(unittest.TestCase):
    # BJ-17: always bets the minimum, hits below 17, stands on 17+, never splits

    def setUp(self):
        self.bot = MimicBot("Mimic", 1000)
        self.counter = Counter()
        self.shoe = ShoeView(Shoe(6))

    def action(self, *ranks, up="10"):
        return self.bot.choose_action(make_hand(*ranks, bet=10), Card(up, "Clubs"), self.counter, self.shoe)

    def test_always_bets_minimum(self):
        self.counter.running_count = 30                 # a huge count changes nothing
        record = self.bot.choose_bet(self.counter, self.shoe, 10)
        self.assertEqual((record["amount"], record["bet_units"], record["strategy"]), (10, 1.0, "Mimic"))

    def test_hits_below_17(self):
        for ranks in (("10", "6"), ("2", "3"), ("A", "5"), ("10", "2", "4")):
            self.assertEqual(self.action(*ranks)["action"], HIT, ranks)

    def test_stands_on_17_and_up(self):
        for ranks in (("10", "7"), ("A", "6"), ("10", "8"), ("9", "5", "4")):   # soft 17 stands too
            self.assertEqual(self.action(*ranks)["action"], STAND, ranks)

    def test_never_splits(self):
        for ranks, expected in ((("8", "8"), HIT), (("A", "A"), HIT), (("10", "10"), STAND)):
            record = self.action(*ranks)
            self.assertEqual(record["action"], expected, ranks)
            self.assertIn("never splits", record["reason"])

    def test_ignores_up_card(self):
        for up in ("2", "6", "10", "A"):
            self.assertEqual(self.action("10", "6", up=up)["action"], HIT)
            self.assertEqual(self.action("10", "7", up=up)["action"], STAND)

    def test_record_has_no_chart(self):
        record = self.action("10", "6")
        self.assertIsNone(record["chart_key"])
        self.assertEqual(record["reason"], "16 is under 17, hit like the dealer")


class TestBasicStrategyBot(unittest.TestCase):
    # BJ-18: always bets the minimum, chart lookup checks pairs -> soft -> hard,
    # splits only when the hand can split and the bankroll covers it

    def setUp(self):
        self.bot = BasicStrategyBot("Basic", 1000)
        self.counter = Counter()
        self.shoe = ShoeView(Shoe(6))

    def action(self, *ranks, up="10", bot=None):
        bot = bot or self.bot
        return bot.choose_action(make_hand(*ranks, bet=10), Card(up, "Clubs"), self.counter, self.shoe)

    def test_always_bets_minimum(self):
        self.counter.running_count = 30
        record = self.bot.choose_bet(self.counter, self.shoe, 10)
        self.assertEqual((record["amount"], record["strategy"]), (10, "Basic"))

    def test_charts_are_dicts_keyed_by_total_and_up(self):
        self.assertEqual(HARD[(16, 10)], SURRENDER)
        self.assertEqual(HARD[(16, 8)], HIT)
        self.assertEqual(SOFT[(18, 6)], DOUBLE)
        self.assertEqual(SOFT[(18, 7)], STAND)
        self.assertTrue(PAIRS[(8, 11)])
        for chart in (HARD, SOFT, PAIRS):
            self.assertEqual({up for _, up in chart}, set(range(2, 12)))    # every up card, Ace = 11

    def test_chart_spot_checks(self):
        # From BJ-36: 16 vs 10 hit (BJ-70: surrender on 2 cards), 12 vs 4 stand, soft 18 vs 9 hit, A,A split,
        # 10,10 stand, 9,9 vs 7 stand
        cases = [(("10", "6"), "10", SURRENDER), (("10", "4", "2"), "10", HIT), (("10", "2"), "4", STAND), (("A", "7"), "9", HIT),
                 (("A", "A"), "10", SPLIT), (("10", "10"), "6", STAND), (("9", "9"), "7", STAND),
                 (("10", "3"), "6", STAND), (("10", "3"), "7", HIT), (("A", "7"), "8", STAND),
                 (("A", "7"), "6", DOUBLE), (("A", "6"), "3", DOUBLE), (("A", "2"), "4", HIT),
                 (("8", "8"), "A", SPLIT), (("9", "9"), "8", SPLIT), (("4", "4"), "5", SPLIT),
                 (("4", "4"), "4", HIT), (("6", "6"), "7", HIT), (("2", "2"), "7", SPLIT)]
        for ranks, up, expected in cases:
            self.assertEqual(self.action(*ranks, up=up)["action"], expected, (ranks, up))

    def test_lookup_order_and_record(self):
        record = self.action("8", "8", up="6")
        self.assertEqual((record["chart_key"], record["tables_checked"]), (("pairs", 8, 6), ["pairs"]))
        record = self.action("10", "10", up="6")              # pair the chart doesn't split -> hard
        self.assertEqual((record["chart_key"], record["tables_checked"]), (("hard", 20, 6), ["pairs", "hard"]))
        record = self.action("A", "7", up="9")
        self.assertEqual((record["chart_key"], record["tables_checked"]), (("soft", 18, 9), ["soft"]))
        self.assertEqual(record["reason"], "soft 18 vs 9 -> hit")

    def test_five_five_plays_as_hard_ten(self):
        record = self.action("5", "5", up="6")                  # hard 10 vs 6 -> double
        self.assertEqual((record["action"], record["chart_key"]), (DOUBLE, ("hard", 10, 6)))

    def test_doubles_per_chart(self):
        # BJ-44: 11 vs 2-10, 10 vs 2-9, 9 vs 3-6
        ups = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "A"]
        for ranks, doubles_vs in ((("6", "5"), ups[:9]), (("6", "4"), ups[:8]), (("5", "4"), ups[1:5])):
            for up in ups:
                expected = DOUBLE if up in doubles_vs else HIT
                self.assertEqual(self.action(*ranks, up=up)["action"], expected, (ranks, up))
        self.assertEqual(self.action("A", "9", up="6")["action"], STAND)      # soft 20 never doubles
        self.assertEqual(self.action("A", "8", up="6")["action"], STAND)      # soft 19: only if dealer hits soft 17
        self.assertEqual(self.action("4", "4", up="6")["action"], SPLIT)      # pair first

    def test_soft_doubles_per_chart(self):
        # BJ-67: A,2-A,3 vs 5-6, A,4-A,5 vs 4-6, A,6-A,7 vs 3-6; otherwise hit, except A,7 stands vs 2, 7, 8
        ups = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "A"]
        for second, doubles_vs in (("2", ups[3:5]), ("3", ups[3:5]), ("4", ups[2:5]), ("5", ups[2:5]),
                                   ("6", ups[1:5]), ("7", ups[1:5])):
            for up in ups:
                if up in doubles_vs:
                    expected = DOUBLE
                elif second == "7" and up in ("2", "7", "8"):
                    expected = STAND
                else:
                    expected = HIT
                self.assertEqual(self.action("A", second, up=up)["action"], expected, (second, up))

    def test_soft_double_fallbacks(self):
        # Can't double: soft 18 stands, smaller soft totals hit
        record = self.action("A", "3", "4", up="5")             # soft 18 in 3 cards
        self.assertEqual(record["action"], STAND)
        self.assertEqual(record["reason"], "soft 18 vs 5 -> stand (chart says double, but can't double this hand)")
        self.assertEqual(self.action("A", "2", "3", up="5")["action"], HIT)        # soft 16 in 3 cards
        poor = BasicStrategyBot("Poor", 5)                      # can't cover a second $10 bet
        self.assertEqual(self.action("A", "7", up="4", bot=poor)["action"], STAND)
        self.assertEqual(self.action("A", "6", up="4", bot=poor)["action"], HIT)

    def test_double_falls_back_to_hit(self):
        record = self.action("2", "3", "6", up="6")             # 11 with 3 cards: can't double
        self.assertEqual(record["action"], HIT)
        self.assertIn("can't double", record["reason"])
        poor = BasicStrategyBot("Poor", 5)                      # can't cover a second $10 bet
        self.assertEqual(self.action("6", "5", up="6", bot=poor)["action"], HIT)

    def test_mimic_never_doubles(self):
        mimic = MimicBot("Mimic", 1000)
        self.assertEqual(self.action("6", "5", up="6", bot=mimic)["action"], HIT)

    def test_no_split_without_bankroll(self):
        broke = BasicStrategyBot("Broke", 5)                  # can't cover a second $10 bet
        record = self.action("8", "8", up="6", bot=broke)
        self.assertEqual((record["action"], record["chart_key"]), (STAND, ("hard", 16, 6)))
        self.assertIn("can't afford to split", record["reason"])
        record = self.action("A", "A", up="6", bot=broke)     # A,A unsplit = soft 12
        self.assertEqual((record["action"], record["chart_key"]), (HIT, ("soft", 12, 6)))


class FakeShoe:
    # Only what a bot can see: decks left. Lets a test pick an exact true count
    def __init__(self, decks_left):
        self._decks = decks_left

    def decks_left(self):
        return self._decks


class TestHiLoBot(unittest.TestCase):
    # BJ-19: same chart as Basic Strategy, bets with the ramp, reason shows the count

    def bet(self, running_count, decks_left=1.0, bankroll=1000):
        counter = Counter()
        counter.running_count = running_count
        return HiLoBot("Hi-Lo", bankroll).choose_bet(counter, FakeShoe(decks_left), 10)

    def test_ramp_units(self):
        # BJ-65: 1 unit at TC <= 1, then floor(2 x (TC - 1)) units, at most 12 (RAMP_MAX_UNITS)
        for tc, units in ((-4, 1), (0, 1), (1, 1), (1.4, 1), (1.5, 1), (1.9, 1), (2, 2), (2.5, 3), (3, 4),
                          (3.7, 5), (5, 8), (7, 12), (8, 12), (12, 12)):
            self.assertEqual(ramp_units(tc), units, tc)
        # The table max (in units) caps it too: 5 units at the game's $50 max, reached at TC 3.5
        for tc, units in ((2, 2), (3, 4), (3.5, 5), (12, 5)):
            self.assertEqual(ramp_units(tc, max_units=5), units, tc)

    def test_ramp_start_is_the_inverse_of_ramp_units(self):
        for units in range(2, 13):
            tc = ramp_start(units)
            self.assertEqual(ramp_units(tc), units, units)
            self.assertEqual(ramp_units(tc - 0.01), units - 1, units)

    def test_bets_follow_the_ramp(self):
        self.assertEqual(self.bet(0)["amount"], 10)
        self.assertEqual(self.bet(-6)["amount"], 10)
        self.assertEqual(self.bet(6, decks_left=3.0)["amount"], 20)     # RC +6 / 3 decks = TC +2 -> 2 units
        self.assertEqual(self.bet(9, decks_left=3.0)["amount"], 40)     # RC +9 / 3 decks = TC +3 -> 4 units
        record = self.bet(12)
        self.assertEqual((record["amount"], record["bet_units"]), (50, 5))

    def test_never_over_bankroll(self):
        record = self.bet(4, bankroll=35)                               # TC +4 wants 6 units (capped at 5, $50)
        self.assertEqual((record["amount"], record["bet_units"]), (30, 3))
        self.assertIn("wanted 5 units, bankroll only covers 3", record["reason"])

    def test_reason_shows_count(self):
        record = self.bet(9.3, decks_left=3.0)                          # TC +3.1 -> 4 units
        self.assertEqual(record["reason"], "TC +3.1 -> bet $40")
        self.assertAlmostEqual(record["true_count"], 3.1)
        self.assertEqual(record["strategy"], "Hi-Lo")

    def test_plays_same_chart_as_basic(self):
        # Wherever no deviation applies, Hi-Lo plays exactly the Basic Strategy chart. No single count turns
        # every deviation off (16 vs T stands at TC >= 0, 12 vs 4 hits below 0), so try a few counts
        hilo, basic = HiLoBot("Hi-Lo", 1000), BasicStrategyBot("Basic", 1000)
        for running_count in (-18, -6, 3, 30):                          # TC -3, -1, +0.5, +5 on 6 decks
            counter, shoe = Counter(), FakeShoe(6.0)
            counter.running_count = running_count
            for ranks in (("10", "6"), ("A", "7"), ("8", "8"), ("10", "10"), ("5", "5"), ("10", "2"),
                          ("10", "3"), ("6", "4"), ("6", "5"), ("5", "4")):
                for up in ("2", "3", "4", "5", "6", "7", "9", "10", "A"):
                    a = hilo.choose_action(make_hand(*ranks, bet=10), Card(up, "Clubs"), counter, shoe)
                    b = basic.choose_action(make_hand(*ranks, bet=10), Card(up, "Clubs"), counter, shoe)
                    if a["deviation"]:
                        self.assertIn(a["chart_key"], HI_LO_DEVIATIONS, (ranks, up))
                        self.assertEqual(a["chart_action"], b["action"], (ranks, up))
                    else:
                        self.assertEqual((a["action"], a["chart_key"]), (b["action"], b["chart_key"]), (ranks, up))


class TestHiLoDeviations(unittest.TestCase):
    # BJ-45: the counter changes plays at certain true counts; the log shows "deviation"

    def action(self, *ranks, up, true_count, bot_class: type[BasicStrategyBot] = HiLoBot):
        counter = Counter()
        counter.running_count = true_count              # 1 deck left, so running count = true count
        return bot_class("Bot", 1000).choose_action(make_hand(*ranks, bet=10), Card(up, "Clubs"),
                                                    counter, FakeShoe(1.0))

    # BJ-66: every Illustrious 18 play but insurance: (hand, up card, index, chart play, deviation play)
    AT_OR_ABOVE = (
        # 16 vs 10, 15 vs 10 and 16 vs 9 surrender on 2 cards (BJ-70), so these stands are for 3-card hands
        (("10", "4", "2"), "10", 0, HIT, STAND), (("10", "3", "2"), "10", 4, HIT, STAND),
        (("10", "2"), "3", 2, HIT, STAND), (("10", "2"), "2", 3, HIT, STAND), (("10", "4", "2"), "9", 5, HIT, STAND),
        (("10", "10"), "5", 5, STAND, SPLIT), (("10", "10"), "6", 4, STAND, SPLIT),
        (("6", "4"), "10", 4, HIT, DOUBLE), (("6", "4"), "A", 4, HIT, DOUBLE), (("6", "5"), "A", 1, HIT, DOUBLE),
        (("5", "4"), "2", 1, HIT, DOUBLE), (("5", "4"), "7", 3, HIT, DOUBLE),
    )
    BELOW = (                                       # chart says stand; hit below the index
        (("10", "2"), "4", 0), (("10", "2"), "5", -2), (("10", "2"), "6", -1),
        (("10", "3"), "2", -1), (("10", "3"), "3", -2),
    )

    def test_each_deviation_at_its_index(self):
        # Just below the index the chart's play, at the index the deviation
        for ranks, up, index, chart, play in self.AT_OR_ABOVE:
            below = self.action(*ranks, up=up, true_count=index - 0.1)
            at = self.action(*ranks, up=up, true_count=index)
            self.assertEqual((below["action"], below["deviation"]), (chart, False), (ranks, up))
            self.assertEqual((at["action"], at["deviation"], at["chart_action"]), (play, True, chart), (ranks, up))

    def test_each_hit_below_deviation(self):
        # Just below the index hit, at the index the chart's stand
        for ranks, up, index in self.BELOW:
            below = self.action(*ranks, up=up, true_count=index - 0.1)
            at = self.action(*ranks, up=up, true_count=index)
            self.assertEqual((below["action"], below["deviation"], below["chart_action"]), (HIT, True, STAND),
                             (ranks, up))
            self.assertEqual((at["action"], at["deviation"]), (STAND, False), (ranks, up))

    def test_every_deviation_is_tested(self):
        keys = {self.action(*ranks, up=up, true_count=index)["chart_key"]
                for ranks, up, index, _, _ in self.AT_OR_ABOVE}
        keys |= {self.action(*ranks, up=up, true_count=index - 1)["chart_key"] for ranks, up, index in self.BELOW}
        self.assertEqual(keys, set(HI_LO_DEVIATIONS))

    def test_split_tens_record_uses_the_pairs_key(self):
        record = self.action("10", "10", up="6", true_count=4)
        self.assertEqual((record["chart_key"], record["tables_checked"]), (("pairs", 10, 6), ["pairs"]))
        self.assertEqual(record["reason"], "pair of 10s vs 6: chart says stand, TC +4.0 >= +4 -> split (deviation)")
        self.assertEqual(self.action("10", "10", up="6", true_count=3)["chart_key"], ("hard", 20, 6))

    def test_hit_below_reason(self):
        record = self.action("10", "2", up="5", true_count=-3)
        self.assertEqual(record["reason"], "hard 12 vs 5: chart says stand, TC -3.0 < -2 -> hit (deviation)")

    def test_double_deviation_needs_a_double(self):
        # 10 vs T in three cards can't double: hits, as the chart says
        record = self.action("2", "3", "5", up="10", true_count=6)
        self.assertEqual((record["action"], record["deviation"]), (HIT, False))

    def test_split_deviation_needs_the_bankroll(self):
        counter = Counter()
        counter.running_count = 6
        poor = HiLoBot("Bot", 5)                        # $5 left after the bet: no second $10 bet
        record = poor.choose_action(make_hand("10", "10", bet=10), Card("6", "Clubs"), counter, FakeShoe(1.0))
        self.assertEqual((record["action"], record["deviation"]), (STAND, False))

    def test_log_shows_deviation(self):
        record = self.action("10", "4", "2", up="10", true_count=1)
        self.assertEqual(record["reason"], "hard 16 vs 10: chart says hit, TC +1.0 >= +0 -> stand (deviation)")

    def test_multi_card_hard_total_counts(self):
        self.assertEqual(self.action("4", "5", "7", up="10", true_count=0)["action"], STAND)    # 16 in 3 cards

    def test_pairs_come_first(self):
        record = self.action("8", "8", up="10", true_count=10)                  # 8,8 is a split, not hard 16
        self.assertEqual((record["action"], record["deviation"]), (SPLIT, False))

    def test_soft_hands_untouched(self):
        self.assertEqual(self.action("A", "5", up="10", true_count=10)["action"], HIT)          # soft 16
        self.assertEqual(self.action("A", "7", up="5", true_count=-10)["action"], DOUBLE)      # soft 18: the chart's

    def test_basic_never_deviates(self):
        record = self.action("10", "4", "2", up="10", true_count=10, bot_class=BasicStrategyBot)
        self.assertEqual((record["action"], record["deviation"]), (HIT, False))
        record = self.action("10", "4", up="10", true_count=10, bot_class=BasicStrategyBot)   # no Fab 4 either
        self.assertEqual((record["action"], record["deviation"]), (HIT, False))


class TestSurrender(unittest.TestCase):
    # BJ-70: late surrender in the chart (16 vs 9-A, 15 vs 10) and Hi-Lo's Fab 4 surrender deviations

    def action(self, *ranks, up, true_count, bot_class: type[Bot] = BasicStrategyBot):
        counter = Counter()
        counter.running_count = true_count              # 1 deck left, so running count = true count
        return bot_class("Bot", 1000).choose_action(make_hand(*ranks, bet=10), Card(up, "Clubs"),
                                                    counter, FakeShoe(1.0))

    def test_chart_surrenders(self):
        ups = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "A"]
        for ranks, surrenders_vs in ((("10", "6"), ("9", "10", "A")), (("10", "5"), ("10",)),
                                     (("10", "4"), ()), (("10", "7"), ())):
            for up in ups:
                action = self.action(*ranks, up=up, true_count=0)["action"]
                self.assertEqual(action == SURRENDER, up in surrenders_vs, (ranks, up))

    def test_pairs_and_soft_never_surrender(self):
        self.assertEqual(self.action("8", "8", up="A", true_count=0)["action"], SPLIT)            # 8,8 splits (dealer stands soft 17)
        self.assertEqual(self.action("A", "5", up="10", true_count=0)["action"], HIT)             # soft 16

    def test_falls_back_to_hit(self):
        record = self.action("10", "4", "2", up="10", true_count=0)                              # 16 in 3 cards
        self.assertEqual(record["action"], HIT)
        self.assertEqual(record["reason"], "hard 16 vs 10 -> hit (chart says surrender, but can't surrender this hand)")
        split_hand = make_hand("10", "6", bet=10)
        split_hand.is_split = True                                                 # no surrender after a split
        self.assertFalse(BasicStrategyBot("Bot", 1000).can_surrender(split_hand))

    def test_mimic_never_surrenders(self):
        self.assertEqual(self.action("10", "6", up="10", bot_class=MimicBot, true_count=0)["action"], HIT)

    # Fab 4: (hand, up card, index, chart play) -> surrender at or above the index
    FAB_4 = ((("10", "4"), "10", 3, HIT), (("10", "5"), "9", 2, HIT), (("10", "5"), "A", 1, HIT))

    def test_fab_4_at_its_index(self):
        for ranks, up, index, chart in self.FAB_4:
            below = self.action(*ranks, up=up, true_count=index - 0.1, bot_class=HiLoBot)
            at = self.action(*ranks, up=up, true_count=index, bot_class=HiLoBot)
            self.assertEqual((below["action"], below["deviation"]), (chart, False), (ranks, up))
            self.assertEqual((at["action"], at["deviation"], at["chart_action"]), (SURRENDER, True, chart), (ranks, up))

    def test_15_vs_10_plays_on_below_0(self):
        below = self.action("10", "5", up="10", true_count=-0.1, bot_class=HiLoBot)
        at = self.action("10", "5", up="10", true_count=0, bot_class=HiLoBot)
        self.assertEqual((below["action"], below["deviation"], below["chart_action"]), (HIT, True, SURRENDER))
        self.assertEqual(below["reason"], "hard 15 vs 10: chart says surrender, TC -0.1 < +0 -> hit (deviation)")
        self.assertEqual((at["action"], at["deviation"]), (SURRENDER, False))

    def test_fab_4_keys_are_tested(self):
        self.assertEqual({("hard", 14, 10), ("hard", 15, 9), ("hard", 15, 11), ("hard", 15, 10)}, set(HI_LO_SURRENDER))

    def test_fab_4_needs_a_surrender(self):
        # 3 cards: no surrender, so the play deviations decide (14 vs 10 hits; 15 vs 10 stands at +4)
        self.assertEqual(self.action("10", "2", "2", up="10", true_count=5, bot_class=HiLoBot)["action"], HIT)
        self.assertEqual(self.action("10", "3", "2", up="10", true_count=5, bot_class=HiLoBot)["action"], STAND)

    def test_surrender_beats_the_play_deviations(self):
        # 16 vs 10 at TC +2: the I18 says stand, but a 2-card hand surrenders
        record = self.action("10", "6", up="10", true_count=2, bot_class=HiLoBot)
        self.assertEqual((record["action"], record["deviation"]), (SURRENDER, False))


if __name__ == "__main__":
    unittest.main()
