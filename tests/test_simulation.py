import unittest
from unittest.mock import patch

from blackjack.constants import LOSSES, MIN_BET, PUSHES, WINS
from blackjack.players.strategy_chart import HI_LO_DEVIATIONS
from blackjack.game.simulation import BOTS, simulate
from blackjack.players.basic_strategy_bot import BasicStrategyBot
from blackjack.players.hilo_bot import HiLoBot
from blackjack.players.mimic_bot import MimicBot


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
        # Deviations (BJ-45) change some plays, so they're switched off for this check
        basic = simulate(BasicStrategyBot, 2000, seed=9)
        with patch.dict(HI_LO_DEVIATIONS, clear=True):
            hilo = simulate(HiLoBot, 2000, seed=9)
        for key in ("hands", WINS, LOSSES, PUSHES):
            self.assertEqual(basic[key], hilo[key], key)
        self.assertGreater(hilo["avg_bet"], basic["avg_bet"])


if __name__ == "__main__":
    unittest.main()
