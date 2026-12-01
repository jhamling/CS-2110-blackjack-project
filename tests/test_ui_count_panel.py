import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.constants import HI_LO_VALUES           # noqa: E402
from blackjack.ui import count_panel                    # noqa: E402
from blackjack.ui.app import App                        # noqa: E402
from blackjack.ui.settings import DEAL_DELAY, RED, REVEAL_DELAY, SHOE_DEALT  # noqa: E402
from blackjack.ui.states import DEALING, PLAYER_TURN, RESULTS, SETUP, SUMMARY  # noqa: E402


def key(app, k, unicode=""):
    app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=unicode))


def count_pixels(surface, rect, color, tolerance=8):
    total = 0
    for x in range(rect.left, rect.right):
        for y in range(rect.top, rect.bottom):
            pixel = surface.get_at((x, y))
            if all(abs(pixel[i] - color[i]) <= tolerance for i in range(3)):
                total += 1
    return total


class TestCountPanel(unittest.TestCase):
    # BJ-30: running count, true count, decks left, shoe bar with the cut card, C shows / hides,
    # updates card by card

    def setUp(self):
        random.seed(5)
        self.app = App(fullscreen=False)
        self.app.screens[SETUP].name_box.text = "You"
        key(self.app, pygame.K_RETURN)                  # setup -> betting
        assert self.app.table is not None
        self.table = self.app.table

    def tearDown(self):
        pygame.quit()

    def start_dealing(self):
        key(self.app, pygame.K_RETURN)                  # lock in the bet
        self.app.update(REVEAL_DELAY)
        self.assertEqual(self.app.state, DEALING)

    def visible_cards(self):
        cards = [c for p in self.table.players for h in p.hands for c in h.cards]
        dealer = self.table.dealer
        return cards + (dealer.hand.cards if dealer.hole_revealed else dealer.hand.cards[:1])

    def test_stats_match_the_shoe_and_counter(self):
        stats = count_panel.count_stats(self.table)
        shoe = self.table.shoe
        self.assertEqual(stats["running"], 0)
        self.assertEqual(stats["total"], shoe.num_decks * 52)
        self.assertEqual(stats["dealt"], 0)
        self.assertEqual(stats["cut"], shoe.cut_position)
        self.assertEqual(stats["to_cut"], shoe.cut_position)
        self.assertAlmostEqual(stats["decks_left"], shoe.num_decks)

    def test_updates_as_each_card_is_shown(self):
        # After every single deal step the panel's count matches the face-up cards (hole card excluded)
        self.start_dealing()
        steps = 0
        while self.app.state == DEALING and steps < 20:
            self.app.update(DEAL_DELAY)                 # one card
            steps += 1
            stats = count_panel.count_stats(self.table)
            self.assertEqual(stats["running"], sum(HI_LO_VALUES[c.rank] for c in self.visible_cards()))
            on_table = sum(len(h.cards) for p in self.table.players for h in p.hands)
            self.assertEqual(stats["dealt"], on_table + len(self.table.dealer.hand.cards))

    def test_cut_text(self):
        self.assertEqual(count_panel.cut_text({"to_cut": 40}), "40 cards to the cut card")
        self.assertEqual(count_panel.cut_text({"to_cut": 1}), "1 card to the cut card")
        self.assertIn("reshuffle", count_panel.cut_text({"to_cut": 0}))

    def test_shoe_bar_fills_with_dealt_cards_and_marks_the_cut(self):
        surface = pygame.Surface((400, 60))
        rect = pygame.Rect(10, 20, 300, count_panel.BAR_HEIGHT)
        count_panel.draw_shoe_bar(surface, rect, {"dealt": 150, "total": 300, "cut": 225})
        dealt_part = pygame.Rect(rect.left + 10, rect.top + 4, 130, 8)
        left_part = pygame.Rect(rect.left + 160, rect.top + 4, 50, 8)
        self.assertEqual(count_pixels(surface, dealt_part, SHOE_DEALT), 130 * 8)
        self.assertEqual(count_pixels(surface, left_part, SHOE_DEALT), 0)
        cut_x = rect.left + 225                         # 3/4 of the way: the cut card line
        self.assertGreater(count_pixels(surface, pygame.Rect(cut_x - 1, rect.top - 4, 3, 4), RED), 0)

    def test_c_shows_and_hides_on_betting_and_table_screens(self):
        self.assertTrue(self.app.show_count)
        key(self.app, pygame.K_c, "c")
        self.assertFalse(self.app.show_count)
        self.app.draw(self.app.screen)                  # hidden panel draws
        self.start_dealing()
        key(self.app, pygame.K_c, "c")
        self.assertTrue(self.app.show_count)
        self.app.draw(self.app.screen)

    def test_c_is_typed_on_setup_not_a_toggle(self):
        self.app.change_state(SUMMARY)
        key(self.app, pygame.K_RETURN)                  # new game
        self.assertEqual(self.app.state, SETUP)
        key(self.app, pygame.K_c, "c")
        self.assertTrue(self.app.show_count)

    def test_c_toggles_and_x_cashes_out_on_results(self):
        self.start_dealing()
        for _ in range(300):
            if self.app.state == RESULTS:
                break
            if self.app.state == PLAYER_TURN:
                key(self.app, pygame.K_s)               # stand on your turn
            self.app.update(1.0)
        self.assertEqual(self.app.state, RESULTS)
        key(self.app, pygame.K_c, "c")                  # count toggle, not cash out
        self.assertEqual(self.app.state, RESULTS)
        self.assertFalse(self.app.show_count)
        key(self.app, pygame.K_x, "x")
        self.assertEqual(self.app.state, SUMMARY)


if __name__ == "__main__":
    unittest.main()
