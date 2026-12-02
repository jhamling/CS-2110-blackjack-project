import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.players.roster import BOTS               # noqa: E402
from blackjack.ui import draw                           # noqa: E402
from blackjack.ui.app import App                        # noqa: E402
from blackjack.ui.screens.bot_info import BOT_PAGES     # noqa: E402
from blackjack.ui.settings import CLICK_GUARD            # noqa: E402
from blackjack.ui.states import BETTING, BOT_INFO, SETUP, TRANSITIONS   # noqa: E402
from blackjack.ui.widgets import Button, TextBox, Toggle    # noqa: E402


def click(pos, button=1):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=button)


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")


def type_text(target, text):
    # Types text into whatever is listening (an App or a widget), one key at a time
    for ch in text:
        target.handle_event(pygame.event.Event(pygame.KEYDOWN, key=0, mod=0, unicode=ch))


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


class TestToggle(unittest.TestCase):
    # BJ-26: on/off button for each bot

    def setUp(self):
        pygame.init()
        draw.reset_caches()
        self.toggle = Toggle((100, 100, 200, 50), "Mimic", on=True)

    def tearDown(self):
        pygame.quit()

    def test_click_flips(self):
        self.assertTrue(self.toggle.handle_event(click((150, 120))))
        self.assertFalse(self.toggle.on)
        self.assertFalse(self.toggle.handle_event(click((10, 10))))           # outside: no change
        self.assertFalse(self.toggle.on)
        self.toggle.handle_event(click((150, 120)))
        self.assertTrue(self.toggle.on)

    def test_on_and_off_look_different(self):
        on, off = pygame.Surface((400, 200)), pygame.Surface((400, 200))
        self.toggle.draw(on)
        self.toggle.on = False
        self.toggle.draw(off)
        self.assertNotEqual(on.get_at((110, 110)), off.get_at((110, 110)))


class TestSetupScreen(unittest.TestCase):
    # BJ-26: name box, decks with - / +, a toggle per bot, Start disabled until the name is valid

    def setUp(self):
        self.app = App(fullscreen=False)
        self.setup = self.app.screens[SETUP]

    def tearDown(self):
        pygame.quit()

    def test_start_disabled_until_name_is_valid(self):
        self.assertFalse(self.setup.start_button.enabled)
        self.app.handle_event(click(self.setup.start_button.rect.center))
        self.app.handle_event(key(pygame.K_RETURN))
        self.assertEqual(self.app.state, SETUP)                                 # blank: can't start
        type_text(self.app, "   ")
        self.assertFalse(self.setup.start_button.enabled)                       # spaces only: still blank
        type_text(self.app, "Jake")
        self.assertTrue(self.setup.start_button.enabled)
        self.app.handle_event(click(self.setup.start_button.rect.center))
        self.assertEqual(self.app.state, BETTING)
        assert self.app.table is not None
        self.assertEqual(self.app.table.players[0].name, "Jake")               # spaces trimmed

    def test_name_max_12_characters(self):
        type_text(self.app, "Abcdefghijklmnop")
        self.assertEqual(self.setup.name_box.text, "Abcdefghijkl")
        self.assertTrue(self.setup.start_button.enabled)

    def test_backspace_to_blank_disables_start(self):
        type_text(self.app, "J")
        self.assertTrue(self.setup.start_button.enabled)
        self.app.handle_event(key(pygame.K_BACKSPACE))
        self.assertFalse(self.setup.start_button.enabled)

    def test_deck_buttons_stay_in_range(self):
        self.assertEqual(self.setup.decks, 6)
        for _ in range(5):
            self.app.handle_event(click(self.setup.plus.rect.center))
        self.assertEqual(self.setup.decks, 8)
        self.assertFalse(self.setup.plus.enabled)
        for _ in range(10):
            self.app.handle_event(click(self.setup.minus.rect.center))
        self.assertEqual(self.setup.decks, 1)
        self.assertFalse(self.setup.minus.enabled)
        self.assertTrue(self.setup.plus.enabled)

    def test_bot_toggles_choose_who_sits(self):
        self.assertEqual(set(self.setup.toggles), set(BOTS))
        self.assertEqual(self.setup.chosen_bots(), ["mimic", "basic", "hilo", "ko"])  # all on by default
        for bot in ("mimic", "hilo"):
            self.app.handle_event(click(self.setup.toggles[bot].rect.center))
        self.app.handle_event(click(self.setup.minus.rect.center))
        type_text(self.app, "Jake")
        self.app.handle_event(key(pygame.K_RETURN))
        assert self.app.table is not None
        self.assertEqual([p.name for p in self.app.table.players], ["Jake", "Basic", "KO"])
        self.assertEqual(self.app.table.shoe.num_decks, 5)

    def test_no_bots_is_allowed(self):
        for toggle in self.setup.toggles.values():
            self.app.handle_event(click(toggle.rect.center))
        type_text(self.app, "Jake")
        self.app.handle_event(key(pygame.K_RETURN))
        assert self.app.table is not None
        self.assertEqual(len(self.app.table.players), 1)

    def test_draws(self):
        self.app.draw(self.app.screen)
        type_text(self.app, "Jake")
        self.app.draw(self.app.screen)


class TestBettingScreen(unittest.TestCase):
    # BJ-27: bet box + chips (+$10, +$50, +$100, Clear); Deal disabled until the bet is valid;
    # the bots' bets only show once you lock in

    def setUp(self):
        self.app = App(fullscreen=False)
        type_text(self.app, "Jake")
        self.app.handle_event(key(pygame.K_RETURN))                             # setup -> betting
        self.betting = self.app.screens[BETTING]
        assert self.app.table is not None
        self.table = self.app.table

    def tearDown(self):
        pygame.quit()

    def press(self, button):
        self.app.handle_event(click(button.rect.center))

    def test_starts_at_the_minimum(self):
        self.assertEqual(self.app.state, BETTING)
        self.assertEqual(self.betting.bet, 10)
        self.assertTrue(self.betting.deal_button.enabled)

    def test_chips_add_and_clear_empties(self):
        plus_10, plus_25, plus_50 = self.betting.chips
        self.press(plus_25)
        self.press(plus_10)
        self.assertEqual(self.betting.bet, 45)                                  # $10 to start + $25 + $10
        self.press(self.betting.clear)
        self.assertEqual(self.betting.bet_box.text, "")
        self.assertFalse(self.betting.deal_button.enabled)                      # no bet: can't deal
        self.assertFalse(self.betting.clear.enabled)

    def test_chips_stop_at_the_max(self):
        for _ in range(3):
            self.press(self.betting.chips[2])                                   # +$50 three times
        self.assertEqual(self.betting.bet, 50)
        self.assertEqual(self.betting.bet_box.error, "Table maximum is $50")     # says what's wrong (BJ-33)
        self.assertFalse(any(chip.enabled for chip in self.betting.chips))

    def test_max_is_the_bankroll_when_its_smaller(self):
        self.table.players[0].bankroll = 35
        self.betting.enter()
        for _ in range(2):
            self.press(self.betting.chips[1])                                   # +$25 twice
        self.assertEqual(self.betting.bet, 35)

    def test_deal_disabled_until_the_bet_is_valid(self):
        self.press(self.betting.clear)
        for typed, valid in (("5", False), ("25", True), ("60", False), ("50", True)):
            self.betting.bet_box.text = ""
            type_text(self.app, typed)
            self.assertEqual(self.betting.deal_button.enabled, valid, typed)
        for _ in range(3):
            self.app.handle_event(key(pygame.K_BACKSPACE))
        self.assertFalse(self.betting.deal_button.enabled)                      # erased: blank
        self.betting.bet_box.text = "600"
        self.app.handle_event(key(pygame.K_RETURN))
        self.assertFalse(self.betting.locked)                                   # Enter refused too
        self.assertEqual(self.betting.bet_box.error, "Table maximum is $50")
        self.assertEqual(self.table.players[0].hands, [])

    def test_typing_letters_is_refused(self):
        self.press(self.betting.clear)
        type_text(self.app, "2x5")
        self.assertEqual(self.betting.bet, 25)

    def test_bots_bets_show_after_locking_in(self):
        surface = self.app.screen
        self.app.draw(surface)
        bots = self.table.players[1:]
        self.assertTrue(all(not bot.hands for bot in bots))                    # bots haven't bet yet
        self.press(self.betting.chips[1])                                       # $10 + $25 = $35
        self.press(self.betting.deal_button)
        self.assertTrue(self.betting.locked)
        self.assertEqual(self.app.state, BETTING)                               # still showing the bets
        self.assertEqual(self.table.players[0].hands[0].bet, 35)
        self.assertTrue(all(bot.hands and bot.hands[0].bet >= 10 for bot in bots))
        self.app.draw(surface)                                                  # draws the revealed bets
        self.press(self.betting.chips[0])
        self.assertEqual(self.table.players[0].hands[0].bet, 35)               # locked: chips do nothing

    def test_deal_starts_after_the_reveal_or_on_skip(self):
        from blackjack.ui.settings import REVEAL_DELAY
        from blackjack.ui.states import DEALING
        self.press(self.betting.deal_button)
        self.app.update(REVEAL_DELAY / 2)
        self.assertEqual(self.app.state, BETTING)
        self.app.update(REVEAL_DELAY / 2)
        self.assertEqual(self.app.state, DEALING)

        skip = App(fullscreen=False)
        type_text(skip, "Jake")
        skip.handle_event(key(pygame.K_RETURN))
        skip.handle_event(key(pygame.K_RETURN))                                 # lock in
        skip.handle_event(key(pygame.K_RETURN))                                 # skip the wait
        self.assertEqual(skip.state, DEALING)

    def test_cash_out_button(self):
        from blackjack.ui.states import SUMMARY
        self.press(self.betting.cash_out)
        self.assertEqual(self.app.state, SUMMARY)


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
        self.app.update(CLICK_GUARD)                                            # not part of a double-click
        self.app.handle_event(click(self.app.screens[BOT_INFO].back.rect.center))
        self.assertEqual(self.app.state, SETUP)

    def test_backspace_goes_back(self):
        setup = self.app.screens[SETUP]
        self.app.handle_event(click(setup.info_button.rect.center))
        self.app.handle_event(key(pygame.K_BACKSPACE))
        self.assertEqual(self.app.state, SETUP)

    def test_setup_choices_survive_a_visit(self):
        setup = self.app.screens[SETUP]
        type_text(self.app, "Jake")
        self.app.handle_event(click(setup.toggles["basic"].rect.center))       # Basic off
        self.app.handle_event(click(setup.info_button.rect.center))
        self.app.handle_event(key(pygame.K_BACKSPACE))
        self.app.handle_event(key(pygame.K_RETURN))
        self.assertEqual(self.app.state, BETTING)
        assert self.app.table is not None
        self.assertEqual([p.name for p in self.app.table.players], ["Jake", "Mimic", "Hi-Lo", "KO"])

    def test_only_reachable_from_setup(self):
        self.assertEqual({s for s, targets in TRANSITIONS.items() if BOT_INFO in targets}, {SETUP})
        self.assertEqual(TRANSITIONS[BOT_INFO], {SETUP})


class TestTextBox(unittest.TestCase):
    # BJ-25: click to focus, type, Backspace, Enter; max length; digits-only; error under the box

    def setUp(self):
        pygame.init()
        draw.reset_caches()
        self.box = TextBox((100, 100, 300, 50), max_length=5)

    def tearDown(self):
        pygame.quit()

    def type(self, box, text):
        for ch in text:
            box.handle_event(pygame.event.Event(pygame.KEYDOWN, key=0, mod=0, unicode=ch))

    def press(self, box, k):
        return box.handle_event(key(k))

    def test_click_to_focus(self):
        self.type(self.box, "abc")
        self.assertEqual(self.box.text, "")                                     # not focused yet
        self.box.handle_event(click((150, 120)))
        self.assertTrue(self.box.focused)
        self.box.handle_event(click((10, 10)))
        self.assertFalse(self.box.focused)                                      # click outside

    def test_type_backspace_enter(self):
        self.box.handle_event(click((150, 120)))
        self.type(self.box, "Jake")
        self.press(self.box, pygame.K_BACKSPACE)
        self.assertEqual(self.box.text, "Jak")
        self.assertEqual(self.press(self.box, pygame.K_RETURN), "Jak")          # Enter submits
        self.assertIsNone(self.press(self.box, pygame.K_LEFT))                  # other keys ignored

    def test_max_length(self):
        self.box.handle_event(click((150, 120)))
        self.type(self.box, "abcdefg")
        self.assertEqual(self.box.text, "abcde")
        self.assertEqual(self.box.error, "Max 5 characters")

    def test_digits_only(self):
        bet = TextBox((100, 100, 300, 50), digits_only=True)
        bet.handle_event(click((150, 120)))
        self.type(bet, "2x5")
        self.assertEqual((bet.text, bet.error), ("25", ""))                     # error clears on a good key
        self.type(bet, "!")
        self.assertEqual(bet.error, "Numbers only")

    def test_error_shows_under_the_box(self):
        surface = pygame.Surface((500, 250))
        self.box.draw(surface)
        before = pygame.image.tobytes(surface.subsurface((100, 152, 300, 40)), "RGB")
        self.box.show_error("Bet must be $10-$500")
        self.box.draw(surface)
        after = pygame.image.tobytes(surface.subsurface((100, 152, 300, 40)), "RGB")
        self.assertNotEqual(before, after)


if __name__ == "__main__":
    unittest.main()
