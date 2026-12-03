import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.game.table import Table                  # noqa: E402
from blackjack.ui.app import App                        # noqa: E402
from blackjack.ui.screens import SCREEN_FOR_STATE       # noqa: E402
from blackjack.ui.settings import BOT_DELAY, DEAL_DELAY, DEALER_DELAY, REVEAL_DELAY  # noqa: E402
from blackjack.ui.states import (BETTING, BOT_TURNS, DEALER_TURN, DEALING, INSURANCE, PLAYER_TURN,   # noqa: E402
                                 RESULTS, SETUP, STATES, SUMMARY, TRANSITIONS)

AUTOMATIC = (DEALING, BOT_TURNS, DEALER_TURN)
LONGEST_DELAY = max(DEAL_DELAY, BOT_DELAY, DEALER_DELAY, REVEAL_DELAY)


def key(app, k):
    app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=""))


class TrackingApp(App):
    # Records every state the app passes through, and draws every frame it's in
    def __init__(self):
        super().__init__(fullscreen=False)
        self.path = [self.state]

    def change_state(self, new_state):
        super().change_state(new_state)
        if self.state != self.path[-1]:
            self.path.append(self.state)
        self.draw(self.screen)                  # every state must draw without crashing


class TestStateMachine(unittest.TestCase):
    # BJ-22: one variable holds the current state; each state has its own input and draw functions;
    # transitions follow the round flow

    def setUp(self):
        random.seed(3)
        self.app = TrackingApp()
        self.app.screens[SETUP].name_box.text = "You"     # Start needs a name (BJ-26)

    def tearDown(self):
        pygame.quit()

    @property
    def table(self) -> Table:
        # The app's table, once setup has made one
        assert self.app.table is not None
        return self.app.table

    def finish_automatic(self, max_steps=200):
        # Lets the automatic states play out, one step per update (no input), including the pause
        # after locking in a bet while the bots' bets show (BJ-27)
        for _ in range(max_steps):
            locked_in = self.app.state == BETTING and self.app.screens[BETTING].locked
            waiting = self.app.state == INSURANCE and self.app.table is not None and self.app.table.insurance_waiting
            if (self.app.state not in AUTOMATIC + (INSURANCE,) or waiting) and not locked_in:
                return
            self.app.update(LONGEST_DELAY)
        self.fail(f"stuck in {self.app.state}")

    def play_round(self, action_keys=(pygame.K_s,)):
        # From BETTING: deal, press one of action_keys on every decision, play to RESULTS
        key(self.app, pygame.K_RETURN)
        self.finish_automatic()
        while self.app.state in (PLAYER_TURN, INSURANCE):
            key(self.app, pygame.K_n if self.app.state == INSURANCE else random.choice(action_keys))
            self.finish_automatic()
        self.assertEqual(self.app.state, RESULTS)

    def test_all_states_have_a_screen(self):
        self.assertEqual(set(SCREEN_FOR_STATE), set(STATES))
        self.assertEqual(len(STATES), 12)                   # + SIMULATION (BJ-48), INSURANCE (BJ-68)
        for state, screen in self.app.screens.items():
            self.assertTrue(callable(screen.handle_event) and callable(screen.draw), state)

    def test_starts_in_setup(self):
        self.assertEqual(self.app.state, SETUP)
        self.assertIsNone(self.app.table)

    def test_setup_choices(self):
        self.app.screens[SETUP].toggles["basic"].on = False
        key(self.app, pygame.K_DOWN)            # 5 decks
        key(self.app, pygame.K_RETURN)
        self.assertEqual(self.app.state, BETTING)
        self.assertEqual([p.name for p in self.table.players], ["You", "Mimic", "Hi-Lo", "KO"])
        self.assertEqual(self.table.shoe.num_decks, 5)

    def test_automatic_states_wait_for_the_timer(self):
        key(self.app, pygame.K_RETURN)          # setup -> betting
        key(self.app, pygame.K_RETURN)          # lock in: the bots' bets show first
        self.assertEqual(self.app.state, BETTING)
        self.app.update(REVEAL_DELAY)
        self.assertEqual(self.app.state, DEALING)
        cards = lambda: sum(len(h.cards) for p in self.table.players for h in p.hands)
        self.app.update(DEAL_DELAY / 2)
        self.assertEqual(cards(), 0)            # not yet
        self.app.update(DEAL_DELAY / 2)
        self.assertEqual(cards(), 1)            # one card per DEAL_DELAY

    def test_many_rounds_follow_the_round_flow(self):
        key(self.app, pygame.K_RETURN)          # setup: all bots, 6 decks
        actions = (pygame.K_h, pygame.K_s, pygame.K_d, pygame.K_p, pygame.K_s)
        for _ in range(60):
            self.play_round(actions)
            key(self.app, pygame.K_RETURN)      # next round
            if self.app.state == SUMMARY:       # went broke
                break
        for before, after in zip(self.app.path, self.app.path[1:]):
            self.assertIn(after, TRANSITIONS[before], f"{before} -> {after}")
        visited = set(self.app.path)
        self.assertTrue({SETUP, BETTING, DEALING, PLAYER_TURN, BOT_TURNS, DEALER_TURN, RESULTS} <= visited, visited)

    def test_player_turn_only_reacts_to_action_keys(self):
        key(self.app, pygame.K_RETURN)
        for _ in range(20):                     # deal until a round needs the player
            key(self.app, pygame.K_RETURN)
            self.finish_automatic()
            if self.app.state == PLAYER_TURN:
                break
            key(self.app, pygame.K_RETURN)      # results -> next round
        self.assertEqual(self.app.state, PLAYER_TURN)
        self.assertIs(self.table.active, self.table.players[0])
        key(self.app, pygame.K_x)               # not an action: nothing happens
        self.assertEqual(self.app.state, PLAYER_TURN)

    def test_illegal_split_shows_a_message(self):
        key(self.app, pygame.K_RETURN)
        for _ in range(40):
            key(self.app, pygame.K_RETURN)
            self.finish_automatic()
            hand = self.table.current_hand(self.table.players[0])
            if self.app.state == PLAYER_TURN and hand is not None and not hand.can_split():
                key(self.app, pygame.K_p)
                self.assertIn("Can't split", self.app.screens[PLAYER_TURN].message)
                self.assertEqual(self.app.state, PLAYER_TURN)
                return
            while self.app.state == PLAYER_TURN:
                key(self.app, pygame.K_s)
                self.finish_automatic()
            key(self.app, pygame.K_RETURN)
        self.fail("never got a non-pair hand to try splitting")

    def test_cash_out_and_new_game(self):
        key(self.app, pygame.K_RETURN)
        self.play_round()
        key(self.app, pygame.K_x)               # cash out after the round
        self.assertEqual(self.app.state, SUMMARY)
        key(self.app, pygame.K_RETURN)          # new game
        self.assertEqual(self.app.state, SETUP)
        self.assertIsNone(self.app.table)

    def test_cash_out_from_betting(self):
        key(self.app, pygame.K_RETURN)
        key(self.app, pygame.K_x)
        self.assertEqual(self.app.state, SUMMARY)

    def test_going_broke_ends_in_summary(self):
        key(self.app, pygame.K_RETURN)
        you = self.table.players[0]
        you.bankroll = 10                       # one minimum bet left
        for _ in range(50):
            self.play_round((pygame.K_h,))      # keep hitting until it's gone
            key(self.app, pygame.K_RETURN)
            if self.app.state == SUMMARY:
                break
        self.assertEqual(self.app.state, SUMMARY)
        self.assertNotIn(you, self.table.players)

    def test_bet_changes_and_limits(self):
        key(self.app, pygame.K_RETURN)
        betting = self.app.screens[BETTING]
        for _ in range(3):
            key(self.app, pygame.K_UP)
        self.assertEqual(betting.bet, 40)
        for _ in range(10):
            key(self.app, pygame.K_DOWN)
        self.assertEqual(betting.bet, 10)       # never under the minimum
        key(self.app, pygame.K_RETURN)
        self.assertEqual(self.table.players[0].hands[0].bet, 10)

    def test_result_labels(self):
        from blackjack.cards.card import Card
        from blackjack.cards.hand import Hand
        from blackjack.constants import BLACKJACK, LOSSES, PUSHES, WINS
        from blackjack.ui.table_view import result_text

        def settled(ranks, outcome, net):
            hand = Hand(bet=10)
            for rank in ranks:
                hand.add_card(Card(rank, "Spades"))
            hand.settle(outcome, net)
            return result_text(hand)
        self.assertEqual(settled(["10", "9"], WINS, 20), "WIN +$20")
        self.assertEqual(settled(["A", "K"], BLACKJACK, 15), "BLACKJACK +$15")
        self.assertEqual(settled(["10", "8"], LOSSES, -30), "LOSS -$30")
        self.assertEqual(settled(["10", "Q", "5"], LOSSES, -10), "BUST -$10")
        self.assertEqual(settled(["10", "8"], PUSHES, 0), "PUSH")

    def test_refuses_moves_outside_the_round_flow(self):
        with self.assertRaises(ValueError):
            self.app.change_state(RESULTS)      # SETUP can't jump to RESULTS



class TestTimedActions(unittest.TestCase):
    # BJ-29: deals, bot moves and dealer hits one at a time with a short delay (get_ticks-based frame
    # time, no sleeping), the window keeps handling input meanwhile, and a fast / normal speed toggle

    def setUp(self):
        random.seed(3)
        self.app = TrackingApp()
        self.app.screens[SETUP].name_box.text = "You"

    def tearDown(self):
        pygame.quit()

    def start_dealing(self):
        key(self.app, pygame.K_RETURN)          # setup -> betting
        key(self.app, pygame.K_RETURN)          # lock in
        self.app.update(REVEAL_DELAY)
        self.assertEqual(self.app.state, DEALING)

    def cards(self):
        table = self.app.table
        assert table is not None
        return sum(len(h.cards) for p in table.players for h in p.hands)

    def test_each_automatic_state_has_a_short_delay(self):
        delays = {DEALING: DEAL_DELAY, BOT_TURNS: BOT_DELAY, DEALER_TURN: DEALER_DELAY}
        for state, delay in delays.items():
            self.assertEqual(self.app.screens[state].delay, delay)
            self.assertTrue(0.5 <= delay <= 0.8, state)

    def test_fast_speed_shortens_the_wait(self):
        from blackjack.ui.settings import FAST_SPEED
        self.start_dealing()
        key(self.app, pygame.K_F2)
        self.assertTrue(self.app.fast)
        self.assertTrue(next(c for c in self.app.toolbar_chips() if c["name"] == "speed")["on"])
        self.app.update(DEAL_DELAY * FAST_SPEED)
        self.assertEqual(self.cards(), 1)
        key(self.app, pygame.K_F2)              # back to normal
        self.assertFalse(self.app.fast)
        self.app.update(DEAL_DELAY * FAST_SPEED)
        self.assertEqual(self.cards(), 1)       # normal speed: not yet

    def test_speed_chip_only_on_the_betting_and_table_screens(self):
        from blackjack.ui import toolbar
        self.start_dealing()
        center = toolbar.layout(self.app.toolbar_chips())["speed"].center
        click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=center)
        self.app.handle_event(click)            # the toolbar's Fast chip
        self.assertTrue(self.app.fast)
        self.app.handle_event(click)
        self.assertFalse(self.app.fast)
        self.app.state = SETUP                  # setup: no toolbar there
        self.app.handle_event(click)
        self.assertFalse(self.app.fast)

    def test_input_is_handled_while_waiting(self):
        # Mid-delay, events are still handled every frame: the speed toggles before the next card
        self.start_dealing()
        self.app.update(DEAL_DELAY / 2)
        key(self.app, pygame.K_F2)
        self.assertTrue(self.app.fast)
        self.assertEqual(self.cards(), 0)

    def test_frame_time_comes_from_get_ticks(self):
        from unittest.mock import patch
        seen = []

        def record(dt):
            seen.append(dt)
        self.app.update = record
        self.app.draw = lambda surface: None    # only the loop's own get_ticks() calls are mocked
        with patch("blackjack.ui.app.pygame.time.get_ticks", side_effect=[1000, 1016, 1050, 1800]):
            self.app.run(max_frames=3)
        self.assertEqual(seen, [0.016, 0.034, 0.75])


if __name__ == "__main__":
    unittest.main()
