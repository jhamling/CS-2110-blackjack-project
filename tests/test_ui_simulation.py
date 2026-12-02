import os
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.constants import MAX_BET, MIN_BET          # noqa: E402
from blackjack.game import simulation as simulation_module  # noqa: E402
from blackjack.game.simulation import BOTS, MIN_SIM_ROUNDS  # noqa: E402
from blackjack.ui.screens import simulation as screen_module  # noqa: E402
from blackjack.ui.states import SETUP, SIMULATION       # noqa: E402
from tests.test_ui_checklist import CheckedApp, click, key  # noqa: E402

# BJ-48: Simulation mode in the pygame UI: bots only, 10,000+ rounds, no cards drawn, a slice per frame,
# then each bot's result per 100 hands. Most tests shrink the round choices so they run fast.

SMALL_CHOICES = (900, 1200)        # a few frames per bot


class SimulationTestCase(unittest.TestCase):
    # Opens Simulation mode from the setup screen's button

    def setUp(self):
        self.app = CheckedApp()
        click(self.app, self.app.screens[SETUP].simulation_button.rect.center)
        self.screen = self.app.screens[SIMULATION]

    def tearDown(self):
        pygame.quit()

    def small(self):
        # Fewer rounds per bot so the test runs fast (still a few frames per bot)
        self.screen.rounds_picker.choices = SMALL_CHOICES

    def run_to_the_end(self, max_frames=10_000):
        # Frames until every bot is done; fails if it never finishes
        frames = 0
        while self.screen.running():
            self.app.update(1 / 60)
            frames += 1
            self.assertLess(frames, max_frames)
        return frames


class TestGettingThere(SimulationTestCase):

    def test_from_setup_and_back(self):
        self.assertEqual(self.app.state, SIMULATION)
        key(self.app, pygame.K_BACKSPACE)
        self.assertEqual(self.app.state, SETUP)
        click(self.app, self.app.screens[SETUP].simulation_button.rect.center)
        click(self.app, self.screen.back.rect.center)
        self.assertEqual(self.app.state, SETUP)

    def test_esc_goes_back_instead_of_quitting(self):
        key(self.app, pygame.K_ESCAPE)
        self.assertEqual(self.app.state, SETUP)

    def test_draws_before_any_run(self):
        self.app.draw(self.app.screen)
        self.assertEqual(self.screen.results, [])


class TestRoundsPicker(SimulationTestCase):

    def test_at_least_10000_rounds(self):
        self.assertEqual(MIN_SIM_ROUNDS, 10_000)
        self.assertEqual(self.screen.rounds, MIN_SIM_ROUNDS)
        self.assertTrue(all(choice >= MIN_SIM_ROUNDS for choice in screen_module.ROUND_CHOICES))

    def test_minus_and_plus(self):
        self.assertFalse(self.screen.minus.enabled)                 # already the smallest
        click(self.app, self.screen.plus.rect.center)
        self.assertEqual(self.screen.rounds, screen_module.ROUND_CHOICES[1])
        key(self.app, pygame.K_LEFT)
        self.assertEqual(self.screen.rounds, MIN_SIM_ROUNDS)
        for _ in range(10):
            key(self.app, pygame.K_RIGHT)
        self.assertEqual(self.screen.rounds, screen_module.ROUND_CHOICES[-1])
        self.assertFalse(self.screen.plus.enabled)


class TestRunning(SimulationTestCase):

    def test_real_run_of_10000_rounds(self):
        # The issue's minimum, for real: every bot, 10,000 rounds each, a slice per frame
        key(self.app, pygame.K_RETURN)
        self.assertTrue(self.screen.running())
        frames = self.run_to_the_end()
        self.assertGreaterEqual(frames, len(BOTS) * MIN_SIM_ROUNDS // screen_module.ROUNDS_PER_FRAME)
        self.assertEqual([r["bot"] for r in self.screen.results], [bot.strategy for bot in BOTS.values()])
        for result in self.screen.results:
            self.assertEqual(result["rounds"], MIN_SIM_ROUNDS)
            self.assertAlmostEqual(result["per_100_hands"], result["net"] / result["hands"] * 100)
        self.app.draw(self.app.screen)

    def test_slices_never_go_past_the_frame_budget(self):
        self.small()
        key(self.app, pygame.K_RETURN)
        self.app.update(1 / 60)
        self.assertLessEqual(self.screen.current.rounds, screen_module.ROUNDS_PER_FRAME)

    def test_controls_locked_while_running(self):
        self.small()
        key(self.app, pygame.K_RETURN)
        self.app.update(1 / 60)
        self.app.draw(self.app.screen)                              # progress bar, first rows
        self.assertFalse(self.screen.run_button.enabled)
        self.assertFalse(self.screen.plus.enabled)
        key(self.app, pygame.K_RIGHT)
        self.assertEqual(self.screen.rounds, SMALL_CHOICES[0])      # can't change it mid-run
        self.run_to_the_end()
        self.assertTrue(self.screen.run_button.enabled)
        self.assertEqual(self.screen.run_button.label, "Run again (Enter)")

    def test_every_bot_sees_the_same_shoes(self):
        self.small()
        # Basic and KO play the same chart: same shoes means the same hands and results, only bets differ
        key(self.app, pygame.K_RETURN)
        self.run_to_the_end()
        by_bot = {r["bot"]: r for r in self.screen.results}
        for field in ("hands", "wins", "losses", "pushes"):
            self.assertEqual(by_bot["Basic"][field], by_bot["KO"][field], field)

    def test_uses_the_decks_from_setup(self):
        self.small()
        self.app.screens[SETUP].decks = 2
        key(self.app, pygame.K_RETURN)
        self.app.update(1 / 60)
        self.assertEqual(self.screen.current.table.shoe.num_decks, 2)

    def test_back_stops_a_run(self):
        self.small()
        key(self.app, pygame.K_RETURN)
        self.app.update(1 / 60)
        key(self.app, pygame.K_BACKSPACE)
        self.assertEqual(self.app.state, SETUP)
        self.assertFalse(self.screen.running())



class TestBankrollAndMax(SimulationTestCase):
    # Starting bankroll ($100 / $1,000 / $10,000 / unlimited) and table max ($50 / $100 / $1,000 / $10,000)

    def test_choices(self):
        self.assertEqual(screen_module.BANKROLL_CHOICES, (100, 1_000, 10_000, None))
        self.assertEqual(screen_module.MAX_BET_CHOICES, (MAX_BET, 100, 1_000, 10_000))
        self.assertIsNone(self.screen.bankroll)                     # unlimited by default: measures the edge
        self.assertEqual(self.screen.max_bet, MAX_BET)              # the game's own max by default

    def test_clicking_the_pickers(self):
        bankroll, max_bet = self.screen.bankroll_picker, self.screen.max_bet_picker
        for _ in range(3):
            click(self.app, bankroll.minus.rect.center)
        self.assertEqual(self.screen.bankroll, 100)
        self.assertFalse(bankroll.minus.enabled)
        click(self.app, max_bet.plus.rect.center)
        click(self.app, max_bet.plus.rect.center)
        self.assertEqual(self.screen.max_bet, 1_000)
        self.app.draw(self.app.screen)

    def test_a_small_bankroll_runs_out(self):
        # 10 units can't last 900 rounds for every bot: a broke bot stops on that round, and the run still finishes
        self.small()
        self.screen.bankroll_picker.choices, self.screen.bankroll_picker.index = (100,), 0
        with patch.object(simulation_module, "UNITS_PER_BANKROLL", 10):     # a $10 unit: 10 units of bankroll
            key(self.app, pygame.K_RETURN)
            self.run_to_the_end()
        self.assertEqual(len(self.screen.results), len(BOTS))
        for result in self.screen.results:
            self.assertEqual((result["start_bankroll"], result["min_bet"]), (100, 10))
            if result["broke_round"] is not None:
                self.assertEqual(result["rounds"], result["broke_round"])
                self.assertLess(result["final_bankroll"], 10)
                self.assertEqual(screen_module.bankroll_cell(result), "Broke")
                self.assertEqual(screen_module.result_cells(result)[4], f"{result['broke_round']:,}")   # Rounds
        self.assertTrue(any(r["broke_round"] is not None for r in self.screen.results))
        self.app.draw(self.app.screen)

    def test_unlimited_shows_what_each_bot_would_have_made(self):
        self.small()
        key(self.app, pygame.K_RETURN)
        self.run_to_the_end()
        for result in self.screen.results:
            net = result["net"]
            self.assertEqual(screen_module.bankroll_cell(result), f"{'+' if net >= 0 else '-'}${abs(net):,.0f}")
        self.assertEqual(screen_module.bankroll_cell({"broke_round": None, "final_bankroll": None, "net": -1120}),
                         "-$1,120")
        self.app.draw(self.app.screen)

    def test_limits_line(self):
        self.assertEqual(self.screen.limits_text(), f"Bets ${MIN_BET} to ${MAX_BET}: 1 to {MAX_BET // MIN_BET} units")
        self.screen.bankroll_picker.index = 2                       # $10,000: $100 unit
        self.screen.max_bet_picker.index = 2                        # $1,000
        self.assertEqual(self.screen.limits_text(),
                         "Bets $100 to $1,000: 1 to 10 units (a unit is 1% of the bankroll)")
        self.screen.max_bet_picker.index = 0                        # $50: raised to the $100 unit
        self.assertEqual(self.screen.max_bet, 100)
        self.assertIn("1 to 1 unit, so the counters can't raise their bets", self.screen.limits_text())

    def test_the_run_uses_the_picked_max(self):
        self.small()
        self.screen.bankroll_picker.index = 2                       # $10,000
        self.screen.max_bet_picker.index = 2                        # $1,000
        key(self.app, pygame.K_RETURN)
        self.app.update(1 / 60)
        self.assertEqual(self.screen.current.table.max_bet, 1_000)
        self.assertEqual(self.screen.current.start_bankroll, 10_000)
        self.assertEqual(self.screen.current.table.min_bet, 100)    # 1% of $10,000

    def test_pickers_locked_while_running(self):
        self.small()
        key(self.app, pygame.K_RETURN)
        self.app.update(1 / 60)
        click(self.app, self.screen.bankroll_picker.minus.rect.center)
        self.assertIsNone(self.screen.bankroll)


if __name__ == "__main__":
    unittest.main()
