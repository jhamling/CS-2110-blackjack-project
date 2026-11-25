import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.players.roster import BOTS               # noqa: E402
from blackjack.ui import draw                           # noqa: E402
from blackjack.ui.app import App                        # noqa: E402
from blackjack.ui.screens.bot_info import BOT_PAGES     # noqa: E402
from blackjack.ui.states import BETTING, BOT_INFO, SETUP, TRANSITIONS   # noqa: E402
from blackjack.ui.widgets import Button                 # noqa: E402


def click(pos, button=1):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=button)


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")


class TestButton(unittest.TestCase):

    def setUp(self):
        pygame.init()
        draw.reset_caches()
        self.button = Button((100, 100, 200, 50), "Go")

    def tearDown(self):
        pygame.quit()

    def test_clicks_inside_only(self):
        self.assertTrue(self.button.is_clicked(click((150, 120))))
        self.assertFalse(self.button.is_clicked(click((50, 50))))              # outside
        self.assertFalse(self.button.is_clicked(click((150, 120), button=3)))  # right click
        self.assertFalse(self.button.is_clicked(key(pygame.K_RETURN)))         # not a click

    def test_disabled_does_nothing(self):
        self.button.enabled = False
        self.assertFalse(self.button.is_clicked(click((150, 120))))
        self.assertFalse(self.button.is_hovered((150, 120)))

    def test_hover_changes_color(self):
        normal, hovered = pygame.Surface((400, 200)), pygame.Surface((400, 200))
        self.button.draw(normal, (0, 0))
        self.button.draw(hovered, (150, 120))
        self.assertNotEqual(normal.get_at((110, 110)), hovered.get_at((110, 110)))


class TestTextWrapping(unittest.TestCase):

    def setUp(self):
        pygame.init()
        draw.reset_caches()

    def tearDown(self):
        pygame.quit()

    def test_lines_fit_the_width(self):
        text = "Every card it sees adds plus one, zero or minus one to the running count " * 4
        lines = draw.wrap_text(text, 22, 300)
        self.assertGreater(len(lines), 3)
        self.assertTrue(all(draw.get_font(22).size(line)[0] <= 300 for line in lines))
        self.assertEqual(" ".join(lines).split(), text.split())                # no words lost

    def test_paragraph_returns_the_y_below_it(self):
        surface = pygame.Surface((600, 400))
        bottom = draw.draw_paragraph(surface, "one two three " * 20, (10, 50), 22, (255, 255, 255), 200)
        lines = len(draw.wrap_text("one two three " * 20, 22, 200))
        self.assertEqual(bottom, 50 + lines * draw.get_font(22).get_linesize())


class TestBotInfoPage(unittest.TestCase):
    # Setup describes the game; "How the bots work" opens a page with each bot's play, counting and edge

    def setUp(self):
        self.app = App(fullscreen=False)

    def tearDown(self):
        pygame.quit()

    def test_every_bot_has_a_page_with_an_edge(self):
        self.assertEqual(set(BOT_PAGES), set(BOTS))
        for key_name, page in BOT_PAGES.items():
            for field in ("plays", "bets", "counting"):
                self.assertTrue(page[field], (key_name, field))
            self.assertIsInstance(page["edge"], float)
        self.assertGreater(BOT_PAGES["hilo"]["edge"], BOT_PAGES["basic"]["edge"])
        self.assertGreater(BOT_PAGES["basic"]["edge"], BOT_PAGES["mimic"]["edge"])

    def test_button_opens_the_page_and_back_returns(self):
        setup = self.app.screens[SETUP]
        self.app.handle_event(click(setup.info_button.rect.center))
        self.assertEqual(self.app.state, BOT_INFO)
        self.app.draw(self.app.screen)                                          # draws without crashing
        self.app.handle_event(click(self.app.screens[BOT_INFO].back.rect.center))
        self.assertEqual(self.app.state, SETUP)

    def test_keyboard_shortcuts(self):
        self.app.handle_event(key(pygame.K_i))
        self.assertEqual(self.app.state, BOT_INFO)
        self.app.handle_event(key(pygame.K_BACKSPACE))
        self.assertEqual(self.app.state, SETUP)

    def test_setup_choices_survive_a_visit(self):
        self.app.handle_event(key(pygame.K_2))                                  # Basic off
        self.app.handle_event(key(pygame.K_i))
        self.app.handle_event(key(pygame.K_BACKSPACE))
        self.app.handle_event(key(pygame.K_RETURN))
        self.assertEqual(self.app.state, BETTING)
        assert self.app.table is not None
        self.assertEqual([p.name for p in self.app.table.players], ["You", "Mimic", "Hi-Lo"])

    def test_only_reachable_from_setup(self):
        self.assertEqual({s for s, targets in TRANSITIONS.items() if BOT_INFO in targets}, {SETUP})
        self.assertEqual(TRANSITIONS[BOT_INFO], {SETUP})


if __name__ == "__main__":
    unittest.main()
