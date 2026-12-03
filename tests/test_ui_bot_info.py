import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.constants import DOUBLE, HI_LO_VALUES, KO_VALUES, STAND    # noqa: E402
from blackjack.players.strategy_chart import CHARTS, HI_LO_DEVIATIONS, HI_LO_SURRENDER  # noqa: E402
from blackjack.ui import bot_pages                      # noqa: E402
from blackjack.ui.screens.bot_info import KEYS, card_rect   # noqa: E402
from blackjack.ui.settings import CLICK_GUARD           # noqa: E402
from blackjack.ui.states import BOT_INFO, SETUP         # noqa: E402
from tests.test_ui_checklist import CheckedApp, click, key  # noqa: E402

# How the bots work: an overview card per bot, each opening a "More info" page with the bot's full chart,
# count values, bet sizes and results


class TestPageData(unittest.TestCase):
    # What the pages show comes from the bots' own tables

    def test_mimic_chart_is_its_one_rule(self):
        for up in range(2, 12):
            self.assertEqual(bot_pages.mimic_cell("hard", 16, up)[0], "H")
            self.assertEqual(bot_pages.mimic_cell("hard", 17, up)[0], "S")
            self.assertEqual(bot_pages.mimic_cell("soft", 18, up)[0], "S")
            self.assertEqual(bot_pages.mimic_cell("pairs", 8, up)[0], "-")       # never splits

    def test_mimic_differences_are_where_basic_plays_otherwise(self):
        self.assertTrue(bot_pages.mimic_differs("hard", 11, 6))                 # basic doubles
        self.assertTrue(bot_pages.mimic_differs("hard", 13, 2))                 # basic stands
        self.assertTrue(bot_pages.mimic_differs("pairs", 8, 10))                # basic splits
        self.assertFalse(bot_pages.mimic_differs("hard", 16, 8))                # both hit
        self.assertTrue(bot_pages.mimic_differs("hard", 16, 10))                # basic surrenders (BJ-70)
        self.assertFalse(bot_pages.mimic_differs("hard", 18, 6))                # both stand
        outlined = bot_pages.outlined_cells("mimic")
        for table in ("hard", "soft"):
            for (total, up), play in CHARTS[table].items():
                if play == DOUBLE:                                              # Mimic never doubles
                    self.assertIn((table, total, up), outlined)
        for (value, up), splits in CHARTS["pairs"].items():
            self.assertEqual((("pairs", value, up) in outlined), bool(splits))  # nor splits

    def test_hilo_outlines_and_lists_its_deviations(self):
        self.assertEqual(bot_pages.outlined_cells("hilo"), set(HI_LO_DEVIATIONS) | set(HI_LO_SURRENDER))
        self.assertEqual(bot_pages.surrender_line(), "Surrender at TC ≥: 15 vs T 0, 15 vs A +1, 15 vs 9 +2, 14 vs T +3")
        self.assertEqual(bot_pages.outlined_cells("basic"), set())
        self.assertEqual(bot_pages.outlined_cells("ko"), set())
        lines = bot_pages.deviation_lines()                                     # one line per play
        self.assertEqual(lines, ["Stand at TC ≥: 16 vs T 0, 12 vs 3 +2, 12 vs 2 +3, 15 vs T +4, 16 vs 9 +5",
                                 "Split at TC ≥: Ts vs 6 +4, Ts vs 5 +5",
                                 "Double at TC ≥: 11 vs A +1, 9 vs 2 +1, 9 vs 7 +3, 10 vs A +4, 10 vs T +4",
                                 "Hit at TC <: 12 vs 4 0, 13 vs 2 -1, 12 vs 6 -1, 13 vs 3 -2, 12 vs 5 -2"])
        self.assertEqual(sum(line.count(" vs ") for line in lines), len(HI_LO_DEVIATIONS))

    def test_bet_boxes(self):
        self.assertEqual(bot_pages.hilo_bet_boxes(),
                         [("$10", "TC ≤ 1"), ("$20", "TC 2"), ("$30", "TC 2.5"), ("$40", "TC 3"), ("$50", "TC 3.5+")])
        self.assertEqual(bot_pages.ko_bet_boxes(6), [("$10", "RC < -4"), ("$50", "RC ≥ -4")])

    def test_count_values(self):
        hilo = dict(bot_pages.count_values(HI_LO_VALUES))
        ko = dict(bot_pages.count_values(KO_VALUES))
        self.assertEqual((hilo["2"], hilo["7"], hilo["T"], hilo["A"]), (1, 0, -1, -1))
        self.assertEqual(ko["7"], 1)                                            # KO's one difference
        self.assertEqual({r: v for r, v in hilo.items() if r != "7"}, {r: v for r, v in ko.items() if r != "7"})


class TestNavigation(unittest.TestCase):

    def setUp(self):
        self.app = CheckedApp()
        click(self.app, self.app.screens[SETUP].info_button.rect.center)
        self.assertEqual(self.app.state, BOT_INFO)
        self.screen = self.app.screens[BOT_INFO]

    def tearDown(self):
        pygame.quit()

    def test_opens_on_the_overview(self):
        self.assertIsNone(self.screen.selected)
        self.app.draw(self.app.screen)

    def test_clicking_a_card_or_its_button_opens_that_bot(self):
        for index in range(len(KEYS)):
            click(self.app, card_rect(index).midtop)
            self.assertEqual(self.screen.selected, index)
            self.app.draw(self.app.screen)                                      # every page draws
            key(self.app, pygame.K_BACKSPACE)
            self.assertIsNone(self.screen.selected)
            click(self.app, self.screen.more[index].rect.center)
            self.assertEqual(self.screen.selected, index)
            key(self.app, pygame.K_BACKSPACE)

    def test_number_keys_and_arrows(self):
        key(self.app, pygame.K_3)
        self.assertEqual(KEYS[self.screen.selected], "hilo")
        key(self.app, pygame.K_RIGHT)
        self.assertEqual(KEYS[self.screen.selected], "ko")
        key(self.app, pygame.K_RIGHT)
        self.assertEqual(KEYS[self.screen.selected], "mimic")                   # wraps around
        key(self.app, pygame.K_LEFT)
        self.assertEqual(KEYS[self.screen.selected], "ko")
        self.assertEqual(self.screen.next.label, "Mimic >")
        self.assertEqual(self.screen.prev.label, "< Hi-Lo")
        click(self.app, self.screen.prev.rect.center)
        self.assertEqual(KEYS[self.screen.selected], "hilo")

    def test_back_goes_up_one_level_at_a_time(self):
        key(self.app, pygame.K_2)
        click(self.app, self.screen.back.rect.center)
        self.assertEqual(self.app.state, BOT_INFO)
        self.assertIsNone(self.screen.selected)
        click(self.app, self.screen.back.rect.center)
        self.assertEqual(self.app.state, SETUP)

    def test_escape_goes_back_instead_of_quitting(self):
        self.app.running = True                         # as in App.run()
        key(self.app, pygame.K_1)
        key(self.app, pygame.K_ESCAPE)
        self.assertIsNone(self.screen.selected)
        self.assertTrue(self.app.running)
        key(self.app, pygame.K_ESCAPE)
        self.assertEqual(self.app.state, SETUP)
        self.assertTrue(self.app.running)

    def test_comes_back_to_the_overview(self):
        key(self.app, pygame.K_4)
        self.app.change_state(SETUP)
        self.app.update(CLICK_GUARD)
        click(self.app, self.app.screens[SETUP].info_button.rect.center)
        self.assertIsNone(self.screen.selected)

    def test_overview_clicks_between_cards_do_nothing(self):
        click(self.app, (card_rect(0).right + 4, card_rect(0).centery))
        self.assertIsNone(self.screen.selected)


if __name__ == "__main__":
    unittest.main()
