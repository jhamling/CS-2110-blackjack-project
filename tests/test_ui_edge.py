import math
import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.cards.card import Card                   # noqa: E402
from blackjack.ui import edge_panel, ev_chart           # noqa: E402
from blackjack.ui.settings import FELT_DARK, REVEAL_DELAY  # noqa: E402
from blackjack.ui.states import BETTING, SETUP, SIMULATION  # noqa: E402
from tests.test_ui_checklist import CheckedApp, click, key  # noqa: E402

# BJ-62: the edge / EV panel on the betting screen, the expected vs actual chart (summary and Simulation mode)


def length(run):
    # Length of a polyline
    return sum(math.dist(a, b) for a, b in zip(run, run[1:]))


class TestChartHelpers(unittest.TestCase):

    def test_dash_runs(self):
        runs = ev_chart.dash_runs([(0, 0), (100, 0)], on=10, off=5)
        self.assertEqual(len(runs), 7)                          # dashes start at 0, 15, 30, ... 90
        for run in runs[:-1]:
            self.assertAlmostEqual(length(run), 10)
        self.assertEqual(runs[0][0], (0, 0))
        self.assertEqual(runs[-1][-1], (100, 0))                # the last dash ends at the end of the line

    def test_dashes_carry_across_segments(self):
        # Short segments (one per round): dashes still come out 10 long, crossing the segment ends
        points = [(x, 0) for x in range(0, 101, 3)]
        runs = ev_chart.dash_runs(points, on=10, off=5)
        for run in runs[:-1]:
            self.assertAlmostEqual(length(run), 10)
        self.assertAlmostEqual(sum(length(run) for run in runs), 6 * 10 + 9)    # 6 full dash + gap, then 9 of a dash

    def test_chart_range_without_a_floor(self):
        self.assertEqual(ev_chart.chart_range([[0, -3400, 5100]], baseline=0, step=1000, floor=None), (-4000, 6000))
        self.assertEqual(ev_chart.chart_range([[-50]], step=100), (0, 100))     # the summary's floor is $0
        self.assertEqual(ev_chart.nice_step([[0, -3400, 5100]]), 2000)
        self.assertEqual(ev_chart.nice_step([[-6670, 4300]]), 2000)
        self.assertEqual(ev_chart.nice_step([[0, 30]]), 5)
        self.assertEqual(ev_chart.nice_step([[0, 0]]), 1)

    def test_money_label(self):
        self.assertEqual(ev_chart.money_label(1200), "$1,200")
        self.assertEqual(ev_chart.money_label(-300), "-$300")


class TestEdgePanelHelpers(unittest.TestCase):

    def test_bar_fill_from_the_middle(self):
        bar = pygame.Rect(0, 0, 100, 10)
        self.assertIsNone(edge_panel.bar_fill(bar, 0, 1))
        self.assertEqual(edge_panel.bar_fill(bar, 0.5, 1), pygame.Rect(50, 0, 25, 10))
        self.assertEqual(edge_panel.bar_fill(bar, -0.5, 1), pygame.Rect(25, 0, 25, 10))
        self.assertEqual(edge_panel.bar_fill(bar, 9, 1), pygame.Rect(50, 0, 50, 10))     # clamped to the end

    def test_text(self):
        self.assertEqual(edge_panel.percent(0.0045), "+0.45%")
        self.assertEqual(edge_panel.percent(-0.003), "-0.30%")
        self.assertEqual(edge_panel.ev_text(0.12), "+$0.12")
        self.assertEqual(edge_panel.ev_text(-0.05), "-$0.05")
        self.assertEqual(edge_panel.ev_text(0.001), "$0.00")


class TestEdgePanelOnBetting(unittest.TestCase):

    def setUp(self):
        random.seed(7)
        self.app = CheckedApp()
        self.app.screens[SETUP].name_box.text = "You"
        key(self.app, pygame.K_RETURN)                          # setup -> betting, every bot seated
        self.assertEqual(self.app.state, BETTING)
        table = self.app.table
        assert table is not None                                # setup made it (narrows App.table's type)
        self.table = table
        self.betting = self.app.screens[BETTING]

    def tearDown(self):
        pygame.quit()

    def panel_is_drawn(self):
        # The full panel's background shows below where the small 'hidden' panel ends
        surface = self.app.screen
        self.app.draw(surface)
        point = (edge_panel.PANEL.right - 30, edge_panel.PANEL.bottom - 4)    # a bare corner of the panel
        canvas = pygame.transform.smoothscale(surface, (1280, 720)) if surface.get_width() != 1280 else surface
        return tuple(canvas.get_at(point))[:3] == FELT_DARK

    def test_every_bar_previews_before_lock_in(self):
        you = self.table.players[0]
        self.betting.bet = 40
        ev = edge_panel.seat_ev(self.table, you, 40)
        assert ev is not None
        self.assertAlmostEqual(ev, 40 * self.table.shoe_edge())
        self.assertIsNone(edge_panel.seat_ev(self.table, you))                  # empty / invalid bet box
        previews = {bot: edge_panel.seat_ev(self.table, bot) for bot in self.table.players[1:]}
        self.assertTrue(all(ev is not None for ev in previews.values()))
        key(self.app, pygame.K_RETURN)                                          # lock in
        for player in self.table.players:
            self.assertAlmostEqual(edge_panel.seat_ev(self.table, player), player.round_ev)
        for bot, ev in previews.items():
            self.assertAlmostEqual(bot.round_ev, ev)                            # the preview was right
        self.assertAlmostEqual(you.round_ev, 40 * self.table.shoe_edge())

    def test_preview_matches_the_real_bet_on_a_high_count(self):
        for _ in range(20):
            self.table.counter.see_card(Card("5", "Diamonds"))                   # Hi-Lo and KO raise
        log_before = len(self.table.decision_log)
        previews = {bot: self.table.preview_bet(bot) for bot in self.table.players[1:]}
        self.assertEqual(len(self.table.decision_log), log_before)              # previewing logs nothing
        self.assertTrue(all(not bot.hands for bot in previews))                 # ...and places nothing
        self.assertGreater(max(previews.values()), self.table.min_bet)
        key(self.app, pygame.K_RETURN)
        for bot, amount in previews.items():
            self.assertEqual(bot.hands[0].bet, amount)

    def test_off_to_start_e_shows_it_and_it_hides_with_the_count(self):
        self.assertFalse(self.app.show_edge)                                    # off to start: less to take in
        self.assertFalse(self.panel_is_drawn())
        key(self.app, pygame.K_e)
        self.assertTrue(self.panel_is_drawn())
        key(self.app, pygame.K_c)                                               # hide the count
        self.assertFalse(self.app.show_count)
        self.assertFalse(self.panel_is_drawn())
        key(self.app, pygame.K_e)                                               # can't turn it off / on now
        self.assertTrue(self.app.show_edge)
        key(self.app, pygame.K_c)
        self.assertTrue(self.panel_is_drawn())                                  # back with the count

    def test_draws_through_a_round(self):
        key(self.app, pygame.K_RETURN)
        self.app.draw(self.app.screen)                                          # bets locked: every bar
        self.app.update(REVEAL_DELAY)


class TestSimulationChart(unittest.TestCase):

    def setUp(self):
        self.app = CheckedApp()
        click(self.app, self.app.screens[SETUP].simulation_button.rect.center)
        self.screen = self.app.screens[SIMULATION]
        self.screen.rounds_picker.choices = (900, 1200)        # a few frames per bot

    def tearDown(self):
        pygame.quit()

    def run_to_the_end(self):
        while self.screen.running():
            self.app.update(1 / 60)

    def test_chart_after_a_run(self):
        self.assertFalse(self.screen.chart_button.enabled)      # nothing to chart yet
        key(self.app, pygame.K_RETURN)
        self.app.update(1 / 60)
        self.assertFalse(self.screen.chart_button.enabled)      # not mid-run
        self.run_to_the_end()
        self.assertTrue(self.screen.chart_button.enabled)
        self.assertEqual(len(self.screen.histories), len(self.screen.results))
        every = self.screen.chart_every
        for (actual, expected), result in zip(self.screen.histories, self.screen.results):
            self.assertEqual(len(actual), result["rounds"] // every + 1)
            self.assertAlmostEqual(actual[-1], result["net"])
            self.assertEqual(len(expected), len(actual))

        key(self.app, pygame.K_g)
        self.assertTrue(self.screen.show_chart)
        self.assertEqual(self.screen.chart_button.label, "Table (G)")
        self.app.draw(self.app.screen)
        click(self.app, self.screen.chart_button.rect.center)
        self.assertFalse(self.screen.show_chart)
        self.app.draw(self.app.screen)

    def test_run_again_goes_back_to_the_table(self):
        key(self.app, pygame.K_RETURN)
        self.run_to_the_end()
        key(self.app, pygame.K_g)
        key(self.app, pygame.K_RETURN)                          # run again
        self.assertFalse(self.screen.show_chart)
        self.assertEqual(self.screen.histories, [])


if __name__ == "__main__":
    unittest.main()
