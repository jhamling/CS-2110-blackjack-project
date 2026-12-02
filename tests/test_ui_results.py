import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.cards.card import Card                   # noqa: E402
from blackjack.cards.hand import Hand                   # noqa: E402
from blackjack.constants import LOSSES, PUSHES, STARTING_BANKROLL, WINS  # noqa: E402
from blackjack.ui.app import App                        # noqa: E402
from blackjack.ui.screens import results, summary       # noqa: E402
from blackjack.ui.settings import RED, RESULT_COLORS, REVEAL_DELAY  # noqa: E402
from blackjack.ui.states import BETTING, PLAYER_TURN, RESULTS, SETUP, SUMMARY  # noqa: E402


def key(app, k):
    app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=""))


def click(app, button):
    app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=button.rect.center))


def hand(*ranks, net=0, outcome=None):
    h = Hand(bet=10)
    for rank in ranks:
        h.add_card(Card(rank, "Clubs"))
    if outcome:
        h.settle(outcome, net)
    return h


class ResultsTestCase(unittest.TestCase):
    # Sets up a game with every bot; play_round() plays one real round (standing) and stops on RESULTS

    def setUp(self):
        random.seed(8)
        self.app = App(fullscreen=False)
        self.app.screens[SETUP].name_box.text = "You"
        key(self.app, pygame.K_RETURN)                  # setup -> betting
        assert self.app.table is not None
        self.table = self.app.table
        self.you = self.table.players[0]

    def tearDown(self):
        pygame.quit()

    def play_round(self):
        key(self.app, pygame.K_RETURN)                  # lock in $10
        self.app.update(REVEAL_DELAY)
        for _ in range(300):
            if self.app.state == RESULTS:
                return
            if self.app.state == PLAYER_TURN:
                key(self.app, pygame.K_s)
            self.app.update(1.0)
        self.fail(f"stuck in {self.app.state}")

    @property
    def screen(self):
        return self.app.screens[RESULTS]


class TestResultsBanner(ResultsTestCase):
    # BJ-32: round results banner

    def set_round(self, dealer_ranks, *your_hands):
        self.table.dealer.hand = hand(*dealer_ranks)
        self.you.hands = list(your_hands)

    def test_win_loss_push(self):
        self.set_round(("10", "9"), hand("10", "K", net=20, outcome=WINS))
        self.assertEqual(results.banner(self.table), ("Dealer has 19 · you won $20", RESULT_COLORS["WIN"]))
        self.set_round(("10", "9"), hand("10", "7", net=-10, outcome=LOSSES))
        self.assertEqual(results.banner(self.table), ("Dealer has 19 · you lost $10", RESULT_COLORS["LOSS"]))
        self.set_round(("10", "9"), hand("10", "9", outcome=PUSHES))
        self.assertEqual(results.banner(self.table), ("Dealer has 19 · you broke even", RESULT_COLORS["PUSH"]))

    def test_split_hands_add_up(self):
        self.set_round(("10", "6", "8"), hand("8", "K", net=10, outcome=WINS), hand("8", "9", net=10, outcome=WINS))
        self.assertEqual(results.banner(self.table)[0], "Dealer busts (24) · you won $20")

    def test_dealer_blackjack(self):
        self.set_round(("A", "K"), hand("10", "9", net=-10, outcome=LOSSES))
        self.assertTrue(results.banner(self.table)[0].startswith("Dealer has blackjack"))

    def test_game_over_when_broke(self):
        self.set_round(("10", "9"), hand("10", "7", net=-10, outcome=LOSSES))
        self.you.bankroll = 5
        text, color = results.banner(self.table)
        self.assertIn("Game over", text)
        self.assertEqual(color, RED)


class TestResultsButtons(ResultsTestCase):
    # BJ-32: Next Round button, Cash Out button, broke -> game over -> summary

    def test_next_round_button(self):
        self.play_round()
        self.app.draw(self.app.screen)
        click(self.app, self.screen.next_button)
        self.assertEqual(self.app.state, BETTING)
        self.assertTrue(all(not p.hands for p in self.table.players))   # round cleared

    def test_cash_out_button(self):
        self.play_round()
        click(self.app, self.screen.cash_out)
        self.assertEqual(self.app.state, SUMMARY)

    def test_broke_goes_to_summary(self):
        self.play_round()
        self.you.bankroll = 0                            # can't cover another bet
        self.app.draw(self.app.screen)
        self.assertFalse(self.screen.cash_out.enabled)
        self.assertEqual(self.screen.next_button.label, "See summary (Enter)")
        click(self.app, self.screen.next_button)
        self.assertEqual(self.app.state, SUMMARY)
        self.assertEqual(self.app.screens[SUMMARY].title, "Game over")
        self.app.draw(self.app.screen)


class TestSummary(ResultsTestCase):
    # BJ-32: every seat ranked by final bankroll with W/L/P and net $, bankroll chart, new game / quit

    def test_ranked_by_final_bankroll_including_broke_seats(self):
        for player, bankroll in zip(self.table.seats, [400, 1500, 0, 900, 700]):
            player.bankroll = bankroll
        self.table.players = [p for p in self.table.players if p.bankroll > 0]     # the broke one left
        rows = summary.ranked(self.table)
        self.assertEqual([row["bankroll"] for row in rows], [1500, 900, 700, 400, 0])
        self.assertEqual([row["is_you"] for row in rows], [False, False, False, True, False])
        for row in rows:
            self.assertTrue({WINS, LOSSES, PUSHES, "net"} <= set(row))

    def test_net_text(self):
        self.assertEqual(summary.net_text(120), "+$120")
        self.assertEqual(summary.net_text(-40), "-$40")
        self.assertEqual(summary.net_text(0), "$0")

    def test_chart_range_and_points(self):
        self.assertEqual(summary.chart_range([[100, 140, 60]]), (0, 200))           # rounded out to $100s
        self.assertEqual(summary.chart_range([[STARTING_BANKROLL]]), (100, 200))     # never zero height
        rect = pygame.Rect(100, 200, 400, 100)
        points = summary.chart_points([1000, 1100, 900], rect, 2, 900, 1100)
        self.assertEqual(points, [(100, 250), (300, 200), (500, 300)])

    def test_summary_before_any_round(self):
        key(self.app, pygame.K_x)                       # cash out from betting: no chart yet
        self.assertEqual(self.app.state, SUMMARY)
        self.assertEqual(self.app.screens[SUMMARY].title, "Session summary")
        self.app.draw(self.app.screen)

    def test_chart_draws_your_line(self):
        for _ in range(3):
            self.play_round()
            key(self.app, pygame.K_RETURN)
        key(self.app, pygame.K_x)
        self.assertEqual(self.app.state, SUMMARY)
        surface = self.app.screen
        self.app.draw(surface)
        rows = summary.ranked(self.table)
        rounds = max(len(r["bankroll_history"]) for r in rows) - 1
        low, high = summary.chart_range([r["bankroll_history"] for r in rows])
        you = next(row for row in rows if row["is_you"])
        points = summary.chart_points(you["bankroll_history"], summary.CHART, rounds, low, high)
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            middle = ((x1 + x2) // 2, (y1 + y2) // 2)  # yours is drawn last, on top of the others
            self.assertEqual(tuple(surface.get_at(middle))[:3], you["color"])

    def test_new_game_and_quit_buttons(self):
        key(self.app, pygame.K_x)
        screen = self.app.screens[SUMMARY]
        click(self.app, screen.quit)
        self.assertFalse(self.app.running)
        click(self.app, screen.new_game)
        self.assertEqual(self.app.state, SETUP)
        self.assertIsNone(self.app.table)


if __name__ == "__main__":
    unittest.main()
