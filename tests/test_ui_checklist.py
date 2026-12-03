import os
import random
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.cards.card import Card                   # noqa: E402
from blackjack.constants import (CARDS_PER_DECK, HI_LO_VALUES, MAX_BET, MIN_DECKS_LEFT,  # noqa: E402
                                 STARTING_BANKROLL)
from blackjack.game import scores                       # noqa: E402
from blackjack.ui.app import App                        # noqa: E402
from blackjack.ui.count_panel import count_stats        # noqa: E402
from blackjack.ui.settings import BOT_DELAY, DEAL_DELAY, DEALER_DELAY, REVEAL_DELAY, WINDOW_SIZE  # noqa: E402
from blackjack.ui.states import (BETTING, BOT_TURNS, DEALER_TURN, DEALING, INSURANCE, PLAYER_TURN, RESULTS,  # noqa: E402
                                 SETUP, SUMMARY, TRANSITIONS)

# BJ-37: the pygame UI, driven like a player would (keys and clicks through App.handle_event, time through
# App.update), one test class per line of the BJ-37 checklist. Notes for the report: docs/ui-tests.md

STEP = max(DEAL_DELAY, BOT_DELAY, DEALER_DELAY, REVEAL_DELAY)     # one update = at least one automatic move
AUTOMATIC = (DEALING, BOT_TURNS, DEALER_TURN)


class CheckedApp(App):
    # An App that fails the test on any state change the round flow doesn't allow, and draws every
    # state it enters (so drawing is exercised everywhere)
    def __init__(self):
        super().__init__(fullscreen=False)
        self.path = [self.state]

    def change_state(self, new_state):
        if new_state != self.state:
            assert new_state in TRANSITIONS[self.state], f"{self.state} -> {new_state}"
        super().change_state(new_state)
        if self.state != self.path[-1]:
            self.path.append(self.state)
        self.draw(self.screen)


def key(app, k, unicode=""):
    app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=unicode))


def click(app, pos):
    app.click_guard = 0                                 # a deliberate click, not the end of a double-click
    app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))


def type_text(app, text):
    for ch in text:
        key(app, 0, ch)


def stack(table, sequence):
    # The shoe deals `sequence` next, in that order (deal order: each seat, dealer up, each seat, hole card)
    shoe = table.shoe
    shoe.cards = shoe.cards[:-len(sequence)] + [Card(rank, "Clubs") for rank in reversed(sequence)]
    shoe.cut_position = max(shoe.cut_position, shoe.dealt + len(sequence) + 1)


def start(app, name="You", bots=True, decks=6):
    # Setup screen: name, bots on / off, decks, Start -> BETTING
    setup = app.screens[SETUP]
    setup.name_box.text = name
    for toggle in setup.toggles.values():
        toggle.on = bots
    setup.decks = decks
    key(app, pygame.K_RETURN)
    assert app.state == BETTING and app.table is not None
    return app.table


def play_round(app, rng, on_step=None):
    # From BETTING: lock in the bet in the box, then play to RESULTS with random legal-looking keys.
    # on_step(app) runs after every key and update
    key(app, pygame.K_RETURN)
    for _ in range(400):
        if app.state == RESULTS:
            return
        if app.state == PLAYER_TURN:
            key(app, rng.choice((pygame.K_h, pygame.K_s, pygame.K_s, pygame.K_d, pygame.K_p, pygame.K_r)))
        elif app.state == INSURANCE and app.table.insurance_waiting:
            key(app, rng.choice((pygame.K_i, pygame.K_n)))      # dealer Ace: insure or not (BJ-68)
        else:
            app.update(STEP)
        if on_step:
            on_step(app)
    raise AssertionError(f"round stuck in {app.state}")


def snapshot(app):
    # Everything a click could change: state, money, cards, the bet box, panel / speed toggles
    table = app.table
    seats = [] if table is None else [(p.bankroll, [(len(h.cards), h.bet, h.status) for h in p.hands])
                                      for p in table.seats]
    betting = app.screens[BETTING]
    return (app.state, seats, betting.bet_box.text, betting.locked, app.show_count, app.fast,
            None if table is None else (table.phase, table.shoe.dealt))


class UITestCase(unittest.TestCase):

    def setUp(self):
        self.app = CheckedApp()
        self.rng = random.Random(37)
        random.seed(37)

    def tearDown(self):
        pygame.quit()


class TestBadBets(UITestCase):
    # Bad bets (blank, letters, 0, over bankroll, over max) rejected with a message

    def try_bet(self, typed):
        # Empties the box, types `typed`, presses Enter
        betting = self.app.screens[BETTING]
        betting.bet = 0
        type_text(self.app, typed)
        key(self.app, pygame.K_RETURN)
        return betting

    def assert_rejected(self, typed, message):
        # Types the bet, presses Enter, and checks it was refused with `message` and nothing changed
        assert self.app.table is not None
        you = self.app.table.players[0]
        bankroll = you.bankroll
        betting = self.try_bet(typed)
        self.assertEqual(self.app.state, BETTING, typed)
        self.assertFalse(betting.locked, typed)
        self.assertEqual(you.hands, [], typed)                      # nothing was bet
        self.assertEqual(you.bankroll, bankroll, typed)
        self.assertEqual(betting.bet_box.error, message, typed)
        return betting

    def test_bad_bets(self):
        table = start(self.app)
        you = table.players[0]
        self.assert_rejected("", "Enter a bet")
        betting = self.assert_rejected("ab", "Enter a bet")          # letters never get into the box
        self.assertEqual(betting.bet_box.text, "")
        self.assert_rejected("0", "Minimum bet is $10")
        self.assert_rejected("9", "Minimum bet is $10")
        self.assert_rejected("600", f"Table maximum is ${MAX_BET}")
        you.bankroll = 35
        self.assert_rejected("40", "Over your bankroll: you can bet up to $35")
        self.app.draw(self.app.screen)

    def test_typing_letters_shows_why(self):
        start(self.app)
        betting = self.app.screens[BETTING]
        betting.bet = 0
        type_text(self.app, "x")
        self.assertEqual(betting.bet_box.error, "Numbers only")

    def test_a_good_bet_still_goes_through(self):
        table = start(self.app)
        self.try_bet("45")
        self.assertTrue(self.app.screens[BETTING].locked)
        self.assertEqual(table.players[0].hands[0].bet, 45)


class TestSpamClicking(UITestCase):
    # Spam-clicking during animations doesn't break anything

    def spam(self, app):
        # 15 random clicks and keys anywhere, but only while the game is animating / showing bets
        locked = app.state == BETTING and app.screens[BETTING].locked
        if app.state not in AUTOMATIC and not locked:
            return
        for _ in range(15):
            pos = (self.rng.randrange(WINDOW_SIZE[0]), self.rng.randrange(WINDOW_SIZE[1]))
            app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=self.rng.choice((1, 3)), pos=pos))
            app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=pos))
            k = self.rng.choice((pygame.K_h, pygame.K_s, pygame.K_d, pygame.K_p, pygame.K_x, pygame.K_c,
                                 pygame.K_SPACE, pygame.K_BACKSPACE, pygame.K_1))
            key(app, k, "")

    def test_spam_during_ten_rounds(self):
        table = start(self.app, decks=1)
        for _ in range(10):
            before = {p: p.bankroll for p in table.players}

            def on_step(app):
                self.spam(app)
                app.draw(app.screen)

            play_round(self.app, self.rng, on_step)
            # Money adds up: every seat ends at its old bankroll plus what its hands won or lost
            for player, bankroll in before.items():
                net = sum(h.net for h in player.hands)
                self.assertAlmostEqual(player.bankroll, bankroll + net, msg=player.name)
            self.assertTrue(all(h.status == "settled" for p in table.players for h in p.hands))
            key(self.app, pygame.K_RETURN)                          # next round
            if self.app.state == SUMMARY:
                break
        self.assertIn(RESULTS, self.app.path)


class TestDisabledButtons(UITestCase):
    # Disabled buttons do nothing (and the same goes for their keys)

    def assert_does_nothing(self, button):
        self.assertFalse(button.enabled, button.label)
        before = snapshot(self.app)
        click(self.app, button.rect.center)
        self.assertEqual(snapshot(self.app), before, button.label)

    def test_setup(self):
        setup = self.app.screens[SETUP]
        setup.name_box.text = ""
        setup.decks = 1
        setup.update_buttons()
        self.assert_does_nothing(setup.start_button)                # no name
        self.assert_does_nothing(setup.minus)                       # already at 1 deck
        key(self.app, pygame.K_RETURN)
        self.assertEqual(self.app.state, SETUP)

    def test_betting(self):
        table = start(self.app)
        betting = self.app.screens[BETTING]
        betting.bet = MAX_BET
        betting.update_buttons()
        for chip in betting.chips:
            self.assert_does_nothing(chip)                          # already at the max
        betting.bet = 0
        betting.update_buttons()
        self.assert_does_nothing(betting.deal_button)               # no bet
        self.assert_does_nothing(betting.clear)                     # nothing to clear
        betting.bet = 10
        key(self.app, pygame.K_RETURN)                              # lock in
        self.assertTrue(betting.locked)
        for button in (*betting.chips, betting.clear, betting.cash_out):
            self.assert_does_nothing(button)
        key(self.app, pygame.K_x)                                   # X follows the disabled Cash out
        self.assertEqual(self.app.state, BETTING)
        self.assertEqual(table.players[0].hands[0].bet, 10)

    def test_round_screens_and_your_turn(self):
        table = start(self.app, bots=False)
        stack(table, ["10", "10", "6", "7", "3"])                   # you 10,6 vs dealer 10 (hole 7)
        key(self.app, pygame.K_RETURN)
        self.app.update(REVEAL_DELAY)
        self.assertEqual(self.app.state, DEALING)
        for button in self.app.screens[DEALING].buttons.values():
            self.assert_does_nothing(button)
        while self.app.state == DEALING:
            self.app.update(STEP)
        self.assertEqual(self.app.state, PLAYER_TURN)
        turn = self.app.screens[PLAYER_TURN]
        turn.update(0)
        self.assert_does_nothing(turn.buttons["split"])             # 10,6 isn't a pair
        key(self.app, pygame.K_p)
        self.assertEqual(len(table.players[0].hands), 1)
        key(self.app, pygame.K_h)                                   # a 3: 19, three cards
        turn.update(0)
        self.assert_does_nothing(turn.buttons["double"])            # only on the first 2 cards
        key(self.app, pygame.K_d)
        self.assertEqual(table.players[0].hands[0].bet, 10)

    def test_results_when_broke(self):
        table = start(self.app, bots=False)
        play_round(self.app, self.rng)
        table.players[0].bankroll = 0
        results = self.app.screens[RESULTS]
        results.update(0)
        self.assert_does_nothing(results.cash_out)
        key(self.app, pygame.K_x)                                   # its key follows the button
        self.assertEqual(self.app.state, RESULTS)


class TestCountPanelByHand(UITestCase):
    # The count panel matches counting the table by hand, card by card, through reshuffles

    def test_count_matches_every_step(self):
        table = start(self.app, decks=1)
        table.players[0].bankroll = 100_000                         # never goes broke here
        seen = {}                                                   # id -> every card seen since the shuffle
        last_dealt = [table.shoe.dealt]
        checks = [0]

        def check(_app):
            # Counts every card seen since the last shuffle by hand and compares with the panel's numbers
            if table.shoe.dealt < last_dealt[0]:                    # reshuffled (end of round or mid-round)
                seen.clear()
            last_dealt[0] = table.shoe.dealt
            dealer = table.dealer.hand.cards
            visible = [c for p in table.players for h in p.hands for c in h.cards]
            visible += dealer if table.dealer.hole_revealed else dealer[:1]
            for card in visible:
                seen[id(card)] = card
            by_hand = sum(HI_LO_VALUES[card.rank] for card in seen.values())
            stats = count_stats(table)
            self.assertEqual(stats["running"], by_hand)
            self.assertAlmostEqual(stats["decks_left"], table.shoe.cards_left() / CARDS_PER_DECK)
            self.assertAlmostEqual(stats["true_count"], by_hand / max(stats["decks_left"], MIN_DECKS_LEFT))
            checks[0] += 1

        reshuffles = 0
        for _ in range(25):
            play_round(self.app, self.rng, check)
            key(self.app, pygame.K_RETURN)
            check(self.app)
            if table.shoe.dealt == 0:
                reshuffles += 1
        self.assertGreater(checks[0], 300)
        self.assertGreaterEqual(reshuffles, 3)


class TestManyRounds(UITestCase):
    # 50+ rounds through several reshuffles without crashing

    def test_sixty_rounds(self):
        table = start(self.app, decks=1)
        table.players[0].bankroll = 100_000
        reshuffles = rounds = 0
        while rounds < 60:
            play_round(self.app, self.rng, lambda app: app.draw(app.screen))
            rounds += 1
            key(self.app, pygame.K_RETURN)
            if table.shoe.dealt == 0:
                reshuffles += 1
            self.assertEqual(self.app.state, BETTING)
        self.assertGreaterEqual(reshuffles, 5)
        self.assertEqual(len(table.players[0].bankroll_history), 61)
        key(self.app, pygame.K_x)                                   # cash out: the summary draws 60 rounds
        self.assertEqual(self.app.state, SUMMARY)


class TestGoingBroke(UITestCase):
    # Player goes broke -> game over -> summary works

    def test_broke_to_summary_and_a_new_game(self):
        table = start(self.app, name="Jordan", bots=False)
        you = table.players[0]
        you.bankroll = 10                                           # one minimum bet left
        self.app.screens[BETTING].enter()
        stack(table, ["10", "10", "6", "9"])                        # you 16, dealer 19
        key(self.app, pygame.K_RETURN)                              # bet $10
        while self.app.state != PLAYER_TURN:
            self.app.update(STEP)
        key(self.app, pygame.K_s)                                   # stand on 16
        while self.app.state != RESULTS:
            self.app.update(STEP)
        self.assertEqual(you.bankroll, 0)
        results = self.app.screens[RESULTS]
        results.update(0)
        self.assertEqual(results.next_button.label, "See summary (Enter)")
        click(self.app, results.next_button.rect.center)
        self.assertEqual(self.app.state, SUMMARY)
        summary = self.app.screens[SUMMARY]
        self.assertEqual(summary.title, "Game over")
        self.app.draw(self.app.screen)
        click(self.app, summary.new_game.rect.center)
        self.assertEqual(self.app.state, SETUP)
        fresh = start(self.app, name="Jordan")                      # a fresh game starts fine
        self.assertEqual(fresh.players[0].bankroll, STARTING_BANKROLL)


class TestScoresFile(UITestCase):
    # Missing or corrupt scores.json -> the game still starts (and saves)

    def setUp(self):
        super().setUp()
        self.folder = Path(tempfile.mkdtemp(prefix="blackjack-ui-scores-"))

    def tearDown(self):
        super().tearDown()
        shutil.rmtree(self.folder, ignore_errors=True)

    def play_to_summary(self, path):
        with patch.dict(os.environ, {"BLACKJACK_SCORES_FILE": str(path)}):
            app = CheckedApp()
            start(app)
            play_round(app, self.rng)
            key(app, pygame.K_x)
            self.assertEqual(app.state, SUMMARY)
            app.draw(app.screen)
            note = app.screens[SUMMARY].save_note
            key(app, pygame.K_RETURN)                               # new game
            self.assertEqual(app.state, SETUP)
            return note

    def test_missing_file(self):
        path = self.folder / "scores.json"
        self.assertTrue(self.play_to_summary(path).startswith("Saved to scores.json"))
        self.assertEqual(len(scores.load_scores(path)), 1)

    def test_corrupt_file(self):
        path = self.folder / "scores.json"
        for junk in ("{{{ not json", '{"not": "a list"}', ""):
            path.write_text(junk, encoding="utf-8")
            self.assertTrue(self.play_to_summary(path).startswith("Saved to scores.json"), junk)
            self.assertEqual(len(scores.load_scores(path)), 1)     # started fresh, then saved this game

    def test_unwritable_location(self):
        note = self.play_to_summary(self.folder / "no such folder" / "scores.json")
        self.assertTrue(note.startswith("Couldn't save scores"))


if __name__ == "__main__":
    unittest.main()
