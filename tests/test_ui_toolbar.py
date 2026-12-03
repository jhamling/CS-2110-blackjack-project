import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.ui import toolbar                        # noqa: E402
from blackjack.ui.settings import REVEAL_DELAY, WINDOW_WIDTH  # noqa: E402
from blackjack.ui.states import BETTING, DEALING, SETUP  # noqa: E402
from tests.test_ui_checklist import CheckedApp, key     # noqa: E402

# The toolbar and panel toggles: every info panel can be turned on and off with its key or its chip, the
# chips say what's on, and panels that would give the count away can't be shown while it's hidden


def chip(app, name):
    # The chip with this name on the current screen (the test fails if it isn't there)
    found = next((c for c in app.toolbar_chips() if c["name"] == name), None)
    assert found is not None, f"no {name!r} chip on {app.state}"
    return found


def click_chip(app, name):
    # Clicks the middle of a chip
    center = toolbar.layout(app.toolbar_chips())[name].center
    app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=center))


class TestToolbar(unittest.TestCase):

    def setUp(self):
        random.seed(3)
        self.app = CheckedApp()
        self.app.screens[SETUP].name_box.text = "You"
        key(self.app, pygame.K_RETURN)
        self.assertEqual(self.app.state, BETTING)

    def tearDown(self):
        pygame.quit()

    def test_starts_simple(self):
        # A first look: the count and the bot view; the edge, bot log, step mode and fast speed are off
        on = {c["name"]: c["on"] for c in self.app.toolbar_chips()}
        self.assertEqual(on, {"count": True, "edge": False, "bots": True, "step": False, "speed": False})

    def test_each_screen_shows_its_own_chips(self):
        self.assertEqual([c["name"] for c in self.app.toolbar_chips()], ["count", "edge", "bots", "step", "speed"])
        key(self.app, pygame.K_RETURN)
        self.app.update(REVEAL_DELAY)
        self.assertEqual(self.app.state, DEALING)
        self.assertEqual([c["name"] for c in self.app.toolbar_chips()], ["count", "bots", "log", "step", "speed"])
        self.app.state = SETUP
        self.assertEqual(self.app.toolbar_chips(), [])         # setup: names are typed, no toolbar

    def test_keys_and_chips_do_the_same(self):
        for name, k in (("count", pygame.K_c), ("edge", pygame.K_e), ("bots", pygame.K_v), ("step", pygame.K_F3),
                        ("speed", pygame.K_F2)):
            before = chip(self.app, name)["on"]
            key(self.app, k)
            self.assertNotEqual(chip(self.app, name)["on"], before, name)
            if name == "count":
                key(self.app, k)                                # back on, so the edge can be used
                continue
            click_chip(self.app, name)
            self.assertEqual(chip(self.app, name)["on"], before, name)

    def test_bot_view_and_log_share_a_spot(self):
        key(self.app, pygame.K_RETURN)
        self.app.update(REVEAL_DELAY)
        key(self.app, pygame.K_l)
        self.assertTrue(self.app.show_log)
        self.assertFalse(self.app.show_decisions)
        key(self.app, pygame.K_v)
        self.assertTrue(self.app.show_decisions)
        self.assertFalse(self.app.show_log)
        key(self.app, pygame.K_v)                               # both off: the spot is empty
        self.assertFalse(self.app.show_decisions or self.app.show_log)
        self.app.draw(self.app.screen)

    def test_count_hidden_locks_what_would_give_it_away(self):
        key(self.app, pygame.K_c)
        for name in ("edge", "bots"):
            self.assertFalse(chip(self.app, name)["available"], name)
            self.assertEqual(chip(self.app, name)["note"], "needs the count")
        self.assertIn("needs the count", toolbar.chip_text(chip(self.app, "edge")))
        key(self.app, pygame.K_e)                               # ignored while locked
        self.assertFalse(self.app.show_edge)
        click_chip(self.app, "edge")
        self.assertFalse(self.app.show_edge)
        self.app.draw(self.app.screen)

    def test_chips_fit_and_never_overlap(self):
        key(self.app, pygame.K_c)                               # the longest labels ('needs the count')
        for _ in range(2):
            rects = sorted(toolbar.layout(self.app.toolbar_chips()).values(), key=lambda r: r.left)
            for left, right in zip(rects, rects[1:]):
                self.assertLessEqual(left.right, right.left)
            self.assertGreaterEqual(rects[0].left, 0)
            self.assertLessEqual(rects[-1].right, WINDOW_WIDTH)
            key(self.app, pygame.K_c)

    def test_clicks_off_the_chips_do_nothing(self):
        before = [c["on"] for c in self.app.toolbar_chips()]
        self.app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(640, 700)))
        self.assertEqual([c["on"] for c in self.app.toolbar_chips()], before)


if __name__ == "__main__":
    unittest.main()
