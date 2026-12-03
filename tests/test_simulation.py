import unittest
from unittest.mock import patch

from blackjack.cards.card import Card
from blackjack.cards.shoe import Shoe, ShoeView
from blackjack.constants import KO_BIG_BET_UNITS, LOSSES, MAX_BET, MIN_BET, PUSHES, RAMP_MAX_UNITS, WINS
from blackjack.counting.counter import Counter
from blackjack.game.table import Table
from blackjack.players.strategy_chart import HI_LO_DEVIATIONS, HI_LO_SURRENDER
from blackjack.game.simulation import BOTS, Simulation, bet_unit, simulate
from blackjack.players.basic_strategy_bot import BasicStrategyBot
from blackjack.players.hilo_bot import HiLoBot
from blackjack.players.ko_bot import KOBot
from blackjack.players.mimic_bot import MimicBot
from blackjack.players.player import Player


class TestSimulation(unittest.TestCase):

    def test_stats_add_up(self):
        for bot_class in BOTS.values():
            r = simulate(bot_class, 500, num_decks=2, seed=3)
            self.assertEqual(r["rounds"], 500)
            self.assertEqual(r["hands"], r[WINS] + r[LOSSES] + r[PUSHES])
            self.assertGreaterEqual(r["hands"], 500)                  # splits add hands
            self.assertGreaterEqual(r["wagered"], 500 * MIN_BET)
            self.assertAlmostEqual(r["edge"], r["net"] / r["wagered"])
            self.assertGreater(r["edge_range"], 0)

    def test_same_seed_same_result(self):
        self.assertEqual(simulate(BasicStrategyBot, 300, seed=5), simulate(BasicStrategyBot, 300, seed=5))
        self.assertNotEqual(simulate(BasicStrategyBot, 300, seed=5), simulate(BasicStrategyBot, 300, seed=6))

    def test_mimic_flat_bets(self):
        self.assertEqual(simulate(MimicBot, 300, seed=1)["avg_bet"], MIN_BET)

    def test_hilo_without_deviations_sees_same_hands_as_basic(self):
        # Same chart + same seed = identical cards and results; only the bet sizes differ.
        # Deviations (BJ-45) and the Fab 4 surrenders (BJ-70) change some plays, so they're switched off for
        # this check. Insurance (BJ-68) only moves money, never cards, so it can stay on
        basic = simulate(BasicStrategyBot, 2000, seed=9)
        with patch.dict(HI_LO_DEVIATIONS, clear=True), patch.dict(HI_LO_SURRENDER, clear=True):
            hilo = simulate(HiLoBot, 2000, seed=9)
        for key in ("hands", WINS, LOSSES, PUSHES):
            self.assertEqual(basic[key], hilo[key], key)
        self.assertGreater(hilo["avg_bet"], basic["avg_bet"])


class TestSimulationInSlices(unittest.TestCase):
    # BJ-48: Simulation mode runs a few hundred rounds a frame; the totals must match one long run

    def test_slices_add_up_to_one_run(self):
        whole = simulate(HiLoBot, 1000, num_decks=2, seed=4)
        sliced = Simulation(HiLoBot, num_decks=2, seed=4)
        for size in (300, 300, 300, 100):
            sliced.run(size)
        self.assertEqual(sliced.results(), whole)

    def test_per_100_hands(self):
        r = simulate(KOBot, 3000, seed=2)
        self.assertAlmostEqual(r["per_100_hands"], r["net"] / r["hands"] * 100)
        self.assertGreater(r["hands"], r["rounds"])                      # splits add hands...
        self.assertLess(abs(r["per_100_hands"]), abs(r["per_100"]) + 1e-9)    # ...so per hand is a bit less
        self.assertGreater(r["per_100_hands_range"], 0)

    def test_needs_a_round_first(self):
        with self.assertRaises(ValueError):
            Simulation(BasicStrategyBot).results()



class TestBankrollAndTableMax(unittest.TestCase):
    # BJ-48: Simulation mode can give each bot a real bankroll and a different table max

    def test_unlimited_by_default(self):
        r = simulate(BasicStrategyBot, 200, seed=1)
        self.assertEqual((r["start_bankroll"], r["final_bankroll"], r["broke_round"]), (None, None, None))
        self.assertEqual((r["min_bet"], r["max_bet"]), (MIN_BET, MAX_BET))

    def test_a_small_bankroll_stops_when_broke(self):
        r = simulate(MimicBot, 10_000, seed=1, bankroll=100, min_bet=10)    # Mimic loses ~7%: 10 units go fast
        self.assertIsNotNone(r["broke_round"])
        self.assertEqual(r["rounds"], r["broke_round"])
        self.assertLess(r["rounds"], 10_000)
        self.assertLess(r["final_bankroll"], 10)
        self.assertEqual(r["final_bankroll"], 100 + r["net"])

    def test_a_bankroll_that_lasts(self):
        r = simulate(BasicStrategyBot, 300, seed=1, bankroll=10_000)
        self.assertIsNone(r["broke_round"])
        self.assertEqual(r["rounds"], 300)
        self.assertEqual(r["final_bankroll"], 10_000 + r["net"])

    def test_hilo_spreads_wider_under_a_higher_max(self):
        # Same shoes; the $50 max caps the ramp at 5 units, a $1,000 max lets it follow the count
        capped = Simulation(HiLoBot, num_decks=6, seed=5, max_bet=MAX_BET)
        wide = Simulation(HiLoBot, num_decks=6, seed=5, max_bet=1_000)
        capped.run(5_000)
        wide.run(5_000)
        self.assertGreater(wide.results()["avg_bet"], capped.results()["avg_bet"])

    def test_bet_unit_is_1_percent_of_the_bankroll(self):
        self.assertEqual([bet_unit(b) for b in (100, 1_000, 10_000)], [1, 10, 100])
        self.assertEqual(bet_unit(None), MIN_BET)                   # unlimited keeps the game's minimum
        self.assertEqual(bet_unit(50), 1)                           # never under $1
        r = simulate(BasicStrategyBot, 200, seed=1, bankroll=10_000, max_bet=1_000)
        self.assertEqual((r["min_bet"], r["max_bet"]), (100, 1_000))
        self.assertGreaterEqual(r["avg_bet"], 100)

    def test_a_max_under_the_unit_means_flat_bets(self):
        # $10,000 bankroll = $100 unit; a $50 max is raised to $100, so even KO can't jump
        sim = Simulation(KOBot, seed=2, bankroll=10_000, max_bet=50)
        self.assertEqual((sim.table.min_bet, sim.table.max_bet), (100, 100))
        sim.run(2_000)
        self.assertEqual(sim.results()["wagered"], sim.results()["avg_bet"] * 2_000)
        basic = simulate(BasicStrategyBot, 2_000, seed=2, bankroll=10_000, max_bet=50)
        self.assertEqual(sim.results()["net"], basic["net"])        # same shoes, same play, same flat bets

    def test_bots_never_bet_over_the_table_max(self):
        counter = Counter()
        counter.running_count = 60                                  # TC +60 on 1 deck: wants the ramp's max
        view = ShoeView(Shoe(1))
        self.assertEqual(HiLoBot("Hi-Lo", 10_000).choose_bet(counter, view, MIN_BET, 100)["amount"], 100)
        self.assertEqual(HiLoBot("Hi-Lo", 10_000).choose_bet(counter, view, MIN_BET, 10_000)["amount"],
                         RAMP_MAX_UNITS * MIN_BET)                  # a huge max: the ramp's own cap
        self.assertEqual(HiLoBot("Hi-Lo", 10_000).choose_bet(counter, view, MIN_BET)["amount"], MAX_BET)
        ko = KOBot("KO", 10_000)
        hot = Counter()
        for _ in range(30):
            hot.see_card(Card("2", "Clubs"))
        self.assertEqual(ko.choose_bet(hot, view, MIN_BET, 10_000)["amount"], KO_BIG_BET_UNITS * MIN_BET)
        self.assertEqual(ko.choose_bet(hot, view, MIN_BET, 30)["amount"], 30)     # a max under 5 units cuts it

    def test_the_table_enforces_its_max(self):
        you = Player("You", 10_000)
        table = Table([you], num_decks=1, max_bet=1_000)
        self.assertEqual(table.take_bets({you: 1_000}), [])
        you2 = Player("You", 10_000)
        strict = Table([you2], num_decks=1)                         # the game's own max
        self.assertEqual(strict.take_bets({you2: 1_000}), [you2])


if __name__ == "__main__":
    unittest.main()
