import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during the UI tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.constants import LOSSES, ROUND_OVER, SURRENDERED, WINS  # noqa: E402
from blackjack.game.betting import payout, result_label  # noqa: E402
from blackjack.players.player import Player             # noqa: E402
from blackjack.ui.states import PLAYER_TURN, RESULTS    # noqa: E402
from blackjack.ui.table_view import result_text         # noqa: E402
from tests.test_insurance import dealt_table            # noqa: E402
from tests.test_logic import skip_insurance             # noqa: E402
from tests.test_ui_checklist import CheckedApp, key, stack, start   # noqa: E402
from tests.test_ui_states import LONGEST_DELAY          # noqa: E402

# BJ-70: late surrender. On the first 2 cards of an unsplit hand, after the dealer has checked for blackjack,
# give up the hand for half the bet back


def to_your_turn(sequence, bankroll=1000):
    # A one-seat table dealt from `sequence`, past insurance and the blackjack check
    you = Player("You", bankroll)
    table = dealt_table(sequence, [you])
    skip_insurance(table)
    table.step()
    return table, you


class TestPayout(unittest.TestCase):

    def test_half_the_bet_back(self):
        self.assertEqual(payout(10, SURRENDERED), 5)
        self.assertEqual(payout(15, SURRENDERED), 7.5)
        self.assertEqual(result_label(SURRENDERED), LOSSES)         # a loss in W/L/P


class TestTable(unittest.TestCase):

    def test_surrender_settles_the_hand(self):
        table, you = to_your_turn(["10", "10", "6", "7"])          # 16 vs dealer 10 (17)
        hand = you.hands[0]
        self.assertTrue(table.surrender(you, hand))
        self.assertEqual((hand.outcome, hand.net, you.bankroll), (SURRENDERED, -5, 995))
        self.assertEqual((you.results[LOSSES], you.hands_played, you.net), (1, 1, -5))
        while table.phase != ROUND_OVER:
            table.step()
        self.assertEqual(table.dealer.hand.get_value(), 17)        # the dealer never needed to play
        self.assertEqual(you.bankroll, 995)
        self.assertEqual(result_text(hand), "SURRENDER -$5")

    def test_first_two_cards_only(self):
        table, you = to_your_turn(["10", "10", "2", "7", "4"])
        hand = you.hands[0]
        table.hit(you, hand)                                       # 16 in 3 cards
        self.assertFalse(you.can_surrender(hand))
        self.assertFalse(table.surrender(you, hand))
        self.assertIsNone(hand.outcome)

    def test_not_after_a_split(self):
        table, you = to_your_turn(["8", "10", "8", "7", "3", "4"])
        table.split(you, you.hands[0])
        self.assertFalse(any(you.can_surrender(hand) for hand in you.hands))

    def test_not_against_dealer_blackjack(self):
        # Late surrender: the dealer checks first, and a blackjack settles the hand before you can act
        you = Player("You", 1000)
        table = dealt_table(["10", "A", "6", "K"], [you])
        skip_insurance(table)
        table.step()
        self.assertEqual(table.phase, "settle")
        self.assertEqual(you.hands[0].outcome, LOSSES)
        self.assertFalse(table.surrender(you, you.hands[0]))

    def test_other_hands_still_win(self):
        table, you = to_your_turn(["10", "10", "9", "7"])
        table.stand(you.hands[0])
        while table.phase != ROUND_OVER:
            table.step()
        self.assertEqual(you.hands[0].outcome, WINS)


class TestSurrenderButton(unittest.TestCase):

    def setUp(self):
        self.app = CheckedApp()

    def to_turn(self, sequence):
        table = start(self.app, bots=False)
        stack(table, sequence)
        key(self.app, pygame.K_RETURN)
        for _ in range(50):
            if self.app.state == PLAYER_TURN:
                return table
            self.app.update(LONGEST_DELAY)
        self.fail(f"stuck in {self.app.state}")

    def test_r_surrenders(self):
        table = self.to_turn(["10", "10", "6", "7"])
        self.assertTrue(self.app.screens[PLAYER_TURN].buttons["surrender"].enabled)
        key(self.app, pygame.K_r)
        for _ in range(50):
            if self.app.state == RESULTS:
                break
            self.app.update(LONGEST_DELAY)
        self.assertEqual(self.app.state, RESULTS)
        self.assertEqual(table.players[0].hands[0].outcome, SURRENDERED)

    def test_grayed_out_after_a_hit(self):
        table = self.to_turn(["10", "10", "2", "7", "4"])
        screen = self.app.screens[PLAYER_TURN]
        key(self.app, pygame.K_h)                                  # 16 in 3 cards
        self.assertFalse(screen.buttons["surrender"].enabled)
        key(self.app, pygame.K_r)
        self.assertEqual(screen.message, "Can't surrender: only on your first 2 cards, not after a split")
        self.assertIsNone(table.players[0].hands[0].outcome)


if __name__ == "__main__":
    unittest.main()
