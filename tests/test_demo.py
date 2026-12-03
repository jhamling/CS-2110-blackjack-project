import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.constants import BET, DEMO_DECKS, DEMO_SEED, INSURE, MAX_BET  # noqa: E402
from blackjack.ui.app import App                        # noqa: E402
from blackjack.ui.states import BETTING, INSURANCE, PLAYER_TURN, RESULTS, SETUP, SIMULATION, SUMMARY  # noqa: E402

DEMO_ROUNDS = 6         # docs/demo.md plays 6 rounds, then cashes out


def key(app, k):
    app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=""))


class TestDemo(unittest.TestCase):
    # BJ-60: `python main.py --demo` plays the same story every time, as long as you follow docs/demo.md
    # ($10 bets, S on every hand, N to insurance). If a change to the game breaks a beat, pick a new
    # DEMO_SEED (and update docs/demo.md) rather than loosening these checks

    def setUp(self):
        self.app = App(fullscreen=False, seed=DEMO_SEED, decks=DEMO_DECKS)
        self.app.screens[SETUP].name_box.text = "You"

    def tearDown(self):
        pygame.quit()

    def play_demo_round(self):
        # From BETTING: Enter ($10), then S on your hand and N to insurance, until the results
        key(self.app, pygame.K_RETURN)
        for _ in range(2000):
            if self.app.state == RESULTS:
                return
            if self.app.state == PLAYER_TURN:
                key(self.app, pygame.K_s)
            elif self.app.state == INSURANCE and self.app.table and self.app.table.insurance_waiting:
                key(self.app, pygame.K_n)
            else:
                self.app.update(1.0)
        self.fail(f"round stuck in {self.app.state}")

    def play_demo(self):
        # Setup -> DEMO_ROUNDS rounds; returns {round: Hi-Lo's records that round} and the table
        key(self.app, pygame.K_RETURN)
        table = self.app.table
        assert table is not None
        self.assertEqual(table.shoe.num_decks, DEMO_DECKS)
        hilo_records = {}
        for round_number in range(1, DEMO_ROUNDS + 1):
            self.assertEqual(self.app.state, BETTING)
            start = len(table.decision_log)
            self.play_demo_round()
            hilo_records[round_number] = [r for r in table.decision_log[start:] if r["strategy"] == "Hi-Lo"]
            key(self.app, pygame.K_RETURN)                      # next round
        return hilo_records, table

    def test_the_story(self):
        hilo_records, table = self.play_demo()
        bankrolls = {p.name: p.bankroll for p in table.seats}
        # Round 2: a high count, Hi-Lo bets the max and insures (the dealer has blackjack)
        bet, = (r for r in hilo_records[2] if r["action"] == BET)
        self.assertEqual(bet["amount"], MAX_BET)
        self.assertGreaterEqual(bet["true_count"], 3)
        self.assertTrue(any(r["action"] == INSURE for r in hilo_records[2]))
        # Round 4: KO jumps its bet and goes broke
        self.assertLess(bankrolls["KO"], 10)
        # Round 5: Hi-Lo bets the max at a high count again, and loses
        bet, = (r for r in hilo_records[5] if r["action"] == BET)
        self.assertEqual(bet["amount"], MAX_BET)
        # ...so after the session, counting is behind basic strategy anyway
        self.assertLess(bankrolls["Hi-Lo"], bankrolls["Basic"])
        self.assertLess(bankrolls["Hi-Lo"], 100)

    def test_same_story_every_time(self):
        first = [p.bankroll for p in self.play_demo()[1].seats]
        pygame.quit()
        self.setUp()
        self.assertEqual([p.bankroll for p in self.play_demo()[1].seats], first)

    def test_cash_out_then_simulation_uses_the_seed(self):
        self.play_demo()
        key(self.app, pygame.K_x)                               # cash out -> summary
        self.assertEqual(self.app.state, SUMMARY)
        key(self.app, pygame.K_RETURN)                          # new game -> setup
        self.app.change_state(SIMULATION)
        self.app.screens[SIMULATION].start()
        self.assertEqual(self.app.screens[SIMULATION].seed, DEMO_SEED)


if __name__ == "__main__":
    unittest.main()
