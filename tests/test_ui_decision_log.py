import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.game.table import Table                  # noqa: E402
from blackjack.players.player import Player             # noqa: E402
from blackjack.ui import decision_log as dl, draw       # noqa: E402
from blackjack.ui.app import App                        # noqa: E402
from blackjack.ui.settings import DECISION_LOG_SIZE, REVEAL_DELAY, WINDOW_SIZE  # noqa: E402
from blackjack.ui.states import BOT_TURNS, PLAYER_TURN, RESULTS, SETUP  # noqa: E402


def setUpModule():
    pygame.init()
    draw.reset_caches()


def record(i, bot="Basic", reason=None):
    return {"bot": bot, "reason": reason or f"hard {i} vs 10 -> hit"}


class TestDecisionLog(unittest.TestCase):
    # BJ-31: the last ~6 bot decisions with reasons, in a list; the oldest drops off when it's full

    def test_keeps_the_last_six_oldest_first(self):
        log = dl.DecisionLog()
        self.assertEqual(log.size, DECISION_LOG_SIZE)
        self.assertEqual(DECISION_LOG_SIZE, 6)
        for i in range(10):
            log.add(record(i))
        self.assertIsInstance(log.entries, list)
        self.assertEqual([r["reason"] for r in log.entries], [f"hard {i} vs 10 -> hit" for i in range(4, 10)])

    def test_entry_text(self):
        self.assertEqual(dl.entry_text(record(16)), "Basic: hard 16 vs 10 -> hit")

    def test_sync_copies_new_records_and_restarts_for_a_new_table(self):
        table = Table([Player("You", 1000)], num_decks=1)
        log = dl.DecisionLog()
        table.decision_log.extend(record(i) for i in range(3))
        log.sync(table)
        self.assertEqual(len(log.entries), 3)
        log.sync(table)                                 # nothing new: no duplicates
        self.assertEqual(len(log.entries), 3)
        table.decision_log.extend(record(i) for i in range(3, 9))
        log.sync(table)
        self.assertEqual([r["reason"] for r in log.entries], [f"hard {i} vs 10 -> hit" for i in range(3, 9)])

        new_game = Table([Player("You", 1000)], num_decks=1)
        log.sync(new_game)
        self.assertEqual(log.entries, [])
        table.decision_log.clear()                      # a cleared log also starts over
        log.sync(table)
        self.assertEqual(log.entries, [])

    def test_long_reasons_wrap_to_two_lines(self):
        long = record(0, "Hi-Lo", "pair of 8s vs 6: no split, hard 16 vs 6 -> stand (chart says double, but "
                                  "can't double this hand) and a lot more words to make it far too long")
        width = dl.PANEL.width - 2 * dl.PADDING
        lines = dl.entry_lines(long, width)
        self.assertEqual(len(lines), dl.MAX_LINES_PER_ENTRY)
        self.assertTrue(lines[-1].endswith("…"))
        font = pygame.font.Font(None, dl.LINE_SIZE)
        self.assertTrue(all(font.size(line)[0] <= width for line in lines))
        self.assertEqual(dl.entry_lines(record(16), width), ["Basic: hard 16 vs 10 -> hit"])

    def test_draws_empty_and_full(self):
        surface = pygame.Surface(WINDOW_SIZE)
        log = dl.DecisionLog()
        dl.draw_decision_log(surface, log)
        long = "pair of 8s vs 6: no split, hard 16 vs 6 -> stand (chart says double, but can't double this hand)"
        for i in range(6):
            log.add(record(i, reason=long))
        dl.draw_decision_log(surface, log)              # 6 two-line entries: newest ones that fit, no crash


class TestDecisionLogInTheApp(unittest.TestCase):

    def test_bot_decisions_show_up_as_they_happen(self):
        random.seed(4)
        app = App(fullscreen=False)
        try:
            app.screens[SETUP].name_box.text = "You"
            for _ in range(2):
                app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode=""))
            app.update(REVEAL_DELAY)
            assert app.table is not None
            seen_bot_turn = False
            for _ in range(300):
                if app.state == RESULTS:
                    break
                if app.state == PLAYER_TURN:
                    app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_s, mod=0, unicode=""))
                if app.state == BOT_TURNS:
                    seen_bot_turn = True
                app.update(1.0)
                app.draw(app.screen)
                self.assertEqual(app.decision_log.entries, app.table.decision_log[-DECISION_LOG_SIZE:])
            self.assertTrue(seen_bot_turn)
            self.assertTrue(app.decision_log.entries)
        finally:
            pygame.quit()


if __name__ == "__main__":
    unittest.main()
