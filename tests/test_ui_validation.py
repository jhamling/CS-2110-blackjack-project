import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.cards.card import Card                   # noqa: E402
from blackjack.cards.hand import Hand                   # noqa: E402
from blackjack.constants import MAX_BET, MAX_NAME_LENGTH, MIN_BET  # noqa: E402
from blackjack.constants import PLAYER_TURN as TABLE_PLAYER_TURN  # noqa: E402
from blackjack.game.betting import bet_problem, is_valid_bet  # noqa: E402
from blackjack.ui.app import App                        # noqa: E402
from blackjack.ui.settings import CLICK_GUARD, REVEAL_DELAY  # noqa: E402
from blackjack.ui.states import (BETTING, BOT_TURNS, DEALER_TURN, DEALING, PLAYER_TURN, RESULTS,  # noqa: E402
                                 SETUP, SUMMARY)


def key(app, k, unicode=""):
    app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=unicode))


def click(app, pos):
    app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))


def type_text(app, text):
    for ch in text:
        key(app, 0, ch)


def hand(*ranks, bet=10):
    h = Hand(bet=bet)
    for rank in ranks:
        h.add_card(Card(rank, "Hearts"))
    return h


class TestBetRules(unittest.TestCase):
    # BJ-33: min <= bet <= min(max bet, bankroll), and the message says what's wrong

    def test_messages(self):
        self.assertEqual(bet_problem(0, 1000), f"Minimum bet is ${MIN_BET}")       # a 0 typed in (BJ-37)
        self.assertEqual(bet_problem(None, 1000), "Enter a bet")
        self.assertEqual(bet_problem(5, 1000), f"Minimum bet is ${MIN_BET}")
        self.assertEqual(bet_problem(600, 1000), f"Table maximum is ${MAX_BET}")
        self.assertEqual(bet_problem(90, 75), "Over your bankroll: you can bet up to $75")
        self.assertEqual(bet_problem(600, 300), "Over your bankroll: you can bet up to $300")
        self.assertEqual(bet_problem(50, 1000), "")

    def test_same_rule_as_is_valid_bet(self):
        for bankroll in (0, 9, 10, 75, 499.5, 500, 1000):
            for amount in range(0, 1000, 5):
                self.assertEqual(bet_problem(amount, bankroll) == "", is_valid_bet(amount, bankroll),
                                 (amount, bankroll))


class AppTestCase(unittest.TestCase):

    def setUp(self):
        random.seed(2)
        self.app = App(fullscreen=False)

    def tearDown(self):
        pygame.quit()

    def start(self, name="You"):
        self.app.screens[SETUP].name_box.text = name
        key(self.app, pygame.K_RETURN)
        self.assertEqual(self.app.state, BETTING)
        assert self.app.table is not None
        return self.app.table


class TestNameAndBetScreens(AppTestCase):

    def test_blank_name_cant_start(self):
        setup = self.app.screens[SETUP]
        for name in ("", "   "):
            setup.name_box.text = name
            self.app.update(0)
            self.assertFalse(setup.start_button.enabled)
            click(self.app, setup.start_button.rect.center)         # disabled button: nothing
            key(self.app, pygame.K_RETURN)                          # Enter follows the same rule
            self.assertEqual(self.app.state, SETUP)
            self.assertEqual(setup.name_box.error, "Enter your name to start")

    def test_name_max_length(self):
        setup = self.app.screens[SETUP]
        type_text(self.app, "x" * (MAX_NAME_LENGTH + 3))
        self.assertEqual(len(setup.name_box.text), MAX_NAME_LENGTH)
        self.assertIn(str(MAX_NAME_LENGTH), setup.name_box.error)

    def test_bet_box_digits_only(self):
        self.start()
        betting = self.app.screens[BETTING]
        betting.bet = 0
        type_text(self.app, "2x")
        self.assertEqual(betting.bet_box.error, "Numbers only")
        type_text(self.app, "5")
        self.assertEqual(betting.bet_box.text, "25")

    def test_rejected_bet_says_why(self):
        table = self.start()
        betting = self.app.screens[BETTING]
        betting.bet = 0
        type_text(self.app, "5")
        key(self.app, pygame.K_RETURN)
        self.assertEqual(betting.bet_box.error, "Minimum bet is $10")
        table.players[0].bankroll = 75
        betting.bet = 90
        click(self.app, betting.deal_button.rect.center)            # disabled: nothing happens
        key(self.app, pygame.K_RETURN)                              # Enter: refused with the reason
        self.assertFalse(betting.locked)
        self.assertEqual(betting.bet_box.error, "Over your bankroll: you can bet up to $75")
        self.app.draw(self.app.screen)


class TestTurnRules(AppTestCase):
    # BJ-33: illegal actions disabled, keys follow the buttons, clicks outside your turn ignored

    def deal(self):
        table = self.start()
        key(self.app, pygame.K_RETURN)                              # lock in
        self.app.update(REVEAL_DELAY)
        self.assertEqual(self.app.state, DEALING)
        return table

    def test_buttons_disabled_and_ignored_while_dealing(self):
        table = self.deal()
        screen = self.app.screens[DEALING]
        self.assertTrue(screen.buttons and not any(b.enabled for b in screen.buttons.values()))
        cards = sum(len(h.cards) for p in table.players for h in p.hands)
        for button in screen.buttons.values():
            click(self.app, button.rect.center)
        for k in (pygame.K_h, pygame.K_s, pygame.K_d, pygame.K_p):
            key(self.app, k)
        self.assertEqual(sum(len(h.cards) for p in table.players for h in p.hands), cards)
        self.assertEqual(self.app.state, DEALING)
        self.app.draw(self.app.screen)
        for state in (BOT_TURNS, DEALER_TURN):
            self.assertFalse(any(b.enabled for b in self.app.screens[state].buttons.values()))

    def your_turn(self, *ranks):
        # Forces PLAYER_TURN with your hand set to ranks
        table = self.deal()
        you = table.players[0]
        you.hands = [hand(*ranks)]
        table.active, table.phase = you, TABLE_PLAYER_TURN
        self.app.change_state(PLAYER_TURN)
        return table, you

    def test_split_needs_a_pair_and_bankroll(self):
        _, you = self.your_turn("8", "9")
        turn = self.app.screens[PLAYER_TURN]
        turn.update(0)
        self.assertFalse(turn.buttons["split"].enabled)
        click(self.app, turn.buttons["split"].rect.center)          # disabled: ignored
        key(self.app, pygame.K_p)                                   # key: refused with the reason
        self.assertEqual(len(you.hands), 1)
        self.assertIn("Can't split", turn.message)

        you.hands = [hand("8", "8")]
        you.bankroll = 5                                            # can't match the bet
        turn.update(0)
        self.assertFalse(turn.buttons["split"].enabled)
        key(self.app, pygame.K_p)
        self.assertEqual(len(you.hands), 1)
        you.bankroll = 500
        turn.update(0)
        self.assertTrue(turn.buttons["split"].enabled)

    def test_no_actions_when_its_not_your_turn(self):
        table, you = self.your_turn("8", "3")
        turn = self.app.screens[PLAYER_TURN]
        bot = table.players[1]
        table.active = bot                                          # a bot's turn
        turn.update(0)
        self.assertEqual(turn.current(), (None, None))
        self.assertFalse(any(b.enabled for b in turn.buttons.values()))
        key(self.app, pygame.K_h)
        self.assertEqual(len(you.hands[0].cards), 2)
        table.active = you
        table.phase = "bot_turn"                                    # table has moved on
        self.assertEqual(turn.current(), (None, None))


class TestResultsAndDoubleClicks(AppTestCase):

    def play_round(self):
        key(self.app, pygame.K_RETURN)
        self.app.update(REVEAL_DELAY)
        for _ in range(300):
            if self.app.state == RESULTS:
                return
            if self.app.state == PLAYER_TURN:
                key(self.app, pygame.K_s)
            self.app.update(1.0)
        self.fail(f"stuck in {self.app.state}")

    def test_x_ignored_when_cash_out_is_disabled(self):
        table = self.start()
        self.play_round()
        table.players[0].bankroll = 0
        key(self.app, pygame.K_x)
        self.assertEqual(self.app.state, RESULTS)                   # Cash out is disabled when broke
        key(self.app, pygame.K_RETURN)                              # See summary
        self.assertEqual(self.app.state, SUMMARY)

    def test_double_click_doesnt_reach_the_next_screen(self):
        self.start()
        self.play_round()
        results = self.app.screens[RESULTS]
        betting = self.app.screens[BETTING]
        spot = results.next_button.rect.clip(betting.cash_out.rect).center   # where the two overlap
        self.assertTrue(results.next_button.rect.collidepoint(spot) and betting.cash_out.rect.collidepoint(spot))
        click(self.app, spot)                                       # Next round
        self.assertEqual(self.app.state, BETTING)
        click(self.app, spot)                                       # second click of a double-click
        self.assertEqual(self.app.state, BETTING)                   # not cashed out
        self.app.update(CLICK_GUARD)
        click(self.app, spot)                                       # a real, later click works
        self.assertEqual(self.app.state, SUMMARY)


if __name__ == "__main__":
    unittest.main()
