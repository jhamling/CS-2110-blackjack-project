import unittest

from blackjack.cards.card import Card
from blackjack.constants import BASE_EDGE, EDGE_PER_TRUE_COUNT, MIN_BET
from blackjack.game.betting import estimated_edge
from blackjack.game.simulation import Simulation, chart_every
from blackjack.game.table import Table
from blackjack.players.basic_strategy_bot import BasicStrategyBot
from blackjack.players.hilo_bot import HiLoBot
from blackjack.players.mimic_bot import MimicBot
from blackjack.players.player import Player

# BJ-62: the estimated edge from the true count, each seat's bet x edge (expected value), and the expected /
# actual histories Simulation mode charts


class TestEstimatedEdge(unittest.TestCase):

    def test_base_edge_plus_half_a_percent_per_true_count(self):
        self.assertAlmostEqual(estimated_edge(0), BASE_EDGE)
        self.assertAlmostEqual(EDGE_PER_TRUE_COUNT, 0.005)
        self.assertAlmostEqual(estimated_edge(3), BASE_EDGE + 0.015)
        self.assertAlmostEqual(estimated_edge(-2), BASE_EDGE - 0.010)
        self.assertLess(estimated_edge(0), 0)                   # off the top the house is favored...
        self.assertGreater(estimated_edge(2), 0)                # ...and the player is from about TC +1

    def test_table_edge_follows_the_true_count(self):
        table = Table([Player("You", 100)], num_decks=2)
        self.assertAlmostEqual(table.shoe_edge(), BASE_EDGE)    # fresh shoe: count 0
        for _ in range(4):
            table.counter.see_card(Card("5", "Hearts"))          # running +4
        true_count = table.counter.true_count(table.shoe)
        self.assertAlmostEqual(table.shoe_edge(), estimated_edge(true_count))
        self.assertGreater(table.shoe_edge(), BASE_EDGE)


class TestRoundEV(unittest.TestCase):

    def test_bet_times_edge_plus_play_edge(self):
        you, mimic, basic = Player("You", 100), MimicBot("Mimic", 100), BasicStrategyBot("Basic", 100)
        table = Table([you, mimic, basic], num_decks=6)
        for _ in range(6):
            table.counter.see_card(Card("4", "Spades"))
        edge = table.shoe_edge()
        table.take_bets({you: 20})
        self.assertAlmostEqual(you.round_ev, 20 * edge)
        self.assertAlmostEqual(basic.round_ev, MIN_BET * edge)                      # plays basic strategy
        self.assertAlmostEqual(mimic.round_ev, MIN_BET * (edge + MimicBot.play_edge))   # bad play costs it
        self.assertLess(MimicBot.play_edge, -0.05)

    def test_ev_history_is_a_running_total(self):
        bot = BasicStrategyBot("Basic", 1000)
        table = Table([bot], num_decks=6)
        evs = []
        for _ in range(5):
            table.take_bets({})
            evs.append(bot.round_ev)
            while table.step():
                pass
            table.end_round()
        self.assertEqual(len(bot.ev_history), 6)
        self.assertEqual(bot.ev_history[0], 0)
        self.assertAlmostEqual(bot.ev_history[-1], sum(evs))

    def test_counter_expects_more_on_a_high_count(self):
        # Same shoe edge for both: the Hi-Lo bot bets more on a high count, so its bet x edge is bigger
        flat, counter = BasicStrategyBot("Basic", 1000), HiLoBot("Hi-Lo", 1000)
        table = Table([flat, counter], num_decks=6)
        for _ in range(20):
            table.counter.see_card(Card("3", "Clubs"))           # TC about +3.3
        table.take_bets({})
        self.assertGreater(counter.hands[0].bet, flat.hands[0].bet)
        self.assertGreater(flat.round_ev, 0)
        self.assertGreater(counter.round_ev, flat.round_ev)


class TestSimulationHistory(unittest.TestCase):

    def test_chart_every(self):
        self.assertEqual(chart_every(10_000), 20)
        self.assertEqual(chart_every(100_000), 200)
        self.assertEqual(chart_every(300), 1)
        self.assertEqual(chart_every(1001, points=500), 3)

    def test_history_starts_at_zero_and_ends_at_the_net(self):
        for bankroll in (None, 1_000):
            simulation = Simulation(BasicStrategyBot, seed=3, bankroll=bankroll)
            simulation.run(400)
            actual, expected = simulation.history(every=20)
            self.assertEqual(len(actual), len(expected))
            self.assertEqual(len(actual), 400 // 20 + 1)
            self.assertEqual((actual[0], expected[0]), (0, 0))
            self.assertAlmostEqual(actual[-1], simulation.results()["net"])
            self.assertAlmostEqual(expected[-1], simulation.bot.ev_history[-1])

    def test_actual_closes_in_on_expected(self):
        # Mimic's bad play makes its expected loss big enough that 20,000 rounds land close to it
        simulation = Simulation(MimicBot, seed=11)
        simulation.run(20_000)
        actual, expected = simulation.history()
        self.assertLess(expected[-1], 0)
        self.assertLess(abs(actual[-1] - expected[-1]) / abs(expected[-1]), 0.25)


if __name__ == "__main__":
    unittest.main()
