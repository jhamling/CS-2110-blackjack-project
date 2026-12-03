import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during the UI tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.constants import (DEALER_CHECK, INSURANCE, INSURE, LOSSES, NO_INSURANCE, ROUND_OVER,  # noqa: E402
                                 WINS)
from blackjack.counting.counter import Counter          # noqa: E402
from blackjack.game.betting import insurance_payout     # noqa: E402
from blackjack.game.table import Table                  # noqa: E402
from blackjack.players.basic_strategy_bot import BasicStrategyBot   # noqa: E402
from blackjack.players.hilo_bot import HiLoBot          # noqa: E402
from blackjack.players.ko_bot import KOBot              # noqa: E402
from blackjack.players.mimic_bot import MimicBot        # noqa: E402
from blackjack.players.player import Player             # noqa: E402
from blackjack.ui.states import INSURANCE as INSURANCE_STATE, RESULTS   # noqa: E402
from blackjack.ui.table_view import insurance_text  # noqa: E402
from tests.test_logic import FILLER, cards              # noqa: E402
from tests.test_players import FakeShoe                 # noqa: E402
from tests.test_ui_checklist import CheckedApp, key, stack, start   # noqa: E402
from tests.test_ui_states import LONGEST_DELAY          # noqa: E402

# BJ-68: insurance. When the dealer shows an Ace, before the blackjack check, each seat may put up half its
# bet; it pays 2:1 if the dealer has blackjack. Hi-Lo takes it at TC >= +3; Mimic, Basic and KO never do


def dealt_table(sequence, players, bet=10):
    # Bets placed and the cards dealt from `sequence` (each seat, dealer up, each seat, hole card); stops
    # before the insurance offer / blackjack check
    table = Table(players, num_decks=1)
    table.shoe.cards = cards(*[FILLER] * 30) + cards(*reversed(sequence))
    table.shoe.cut_position = len(table.shoe.cards)
    table.take_bets({player: bet for player in players if not player.is_bot})
    table.deal()
    return table


def finish(table):
    # Every remaining automatic step; the seat stands on any hand it still has to play
    while table.phase != ROUND_OVER:
        if table.active is not None and not table.active.is_bot and table.current_hand(table.active):
            table.stand(table.current_hand(table.active))
        else:
            table.step()


class TestPayout(unittest.TestCase):

    def test_pays_2_to_1_on_dealer_blackjack(self):
        self.assertEqual(insurance_payout(5, True), 15)           # stake back + 2 x stake
        self.assertEqual(insurance_payout(5, False), 0)
        self.assertEqual(insurance_payout(7.5, True), 22.5)       # half of a $15 bet


class TestOffer(unittest.TestCase):

    def test_offered_only_when_the_dealer_shows_an_ace(self):
        you = Player("You", 1000)
        table = dealt_table(["10", "A", "9", "K"], [you])
        self.assertEqual((table.phase, table.insurance_waiting), (INSURANCE, [you]))
        self.assertTrue(table.waiting_for_input())
        self.assertFalse(table.step())                            # waits for your answer
        table = dealt_table(["10", "K", "9", "A"], [Player("You", 1000)])     # Ace in the hole: no offer
        self.assertEqual((table.phase, table.insurance_waiting), (DEALER_CHECK, []))

    def test_before_the_blackjack_check(self):
        you = Player("You", 1000)
        table = dealt_table(["10", "A", "9", "K"], [you])
        self.assertFalse(table.dealer.hole_revealed)              # dealer hasn't peeked yet
        self.assertIsNone(you.hands[0].outcome)


class TestSettle(unittest.TestCase):

    def test_insured_against_dealer_blackjack(self):
        # $10 bet loses to blackjack, $5 insurance wins $10: even overall
        you = Player("You", 1000)
        table = dealt_table(["10", "A", "9", "K"], [you])
        self.assertTrue(table.insure(you, True))
        self.assertEqual((you.insurance, you.bankroll), (5, 985))
        finish(table)
        self.assertEqual(you.hands[0].outcome, LOSSES)
        self.assertEqual((you.insurance_net, you.bankroll, you.net), (10, 1000, 0))

    def test_insured_dealer_has_no_blackjack(self):
        # Insurance lost, then the hand plays out: 19 beats the dealer's 17
        you = Player("You", 1000)
        table = dealt_table(["10", "A", "9", "6"], [you])
        table.insure(you, True)
        finish(table)
        self.assertEqual(you.hands[0].outcome, WINS)
        self.assertEqual((you.insurance_net, you.bankroll, you.net), (-5, 1005, 5))

    def test_declined(self):
        you = Player("You", 1000)
        table = dealt_table(["10", "A", "9", "K"], [you])
        self.assertTrue(table.insure(you, False))
        finish(table)
        self.assertEqual((you.insurance, you.insurance_net, you.bankroll), (0, 0, 990))

    def test_not_without_bankroll(self):
        you = Player("You", 14)                                   # $4 left after the bet: insurance is $5
        table = dealt_table(["10", "A", "9", "K"], [you])
        self.assertFalse(you.can_insure())
        self.assertFalse(table.insure(you, True))
        self.assertEqual((table.insurance_waiting, you.bankroll), ([you], 4))     # still deciding
        self.assertTrue(table.insure(you, False))

    def test_cleared_for_the_next_round(self):
        you = Player("You", 1000)
        table = dealt_table(["10", "A", "9", "K"], [you])
        table.insure(you, True)
        finish(table)
        table.end_round()
        self.assertEqual((you.insurance, you.insurance_net), (0, 0))
        self.assertEqual(you.bankroll_history[-1], 1000)


class TestBots(unittest.TestCase):

    def decision(self, bot_class, true_count, bankroll=1000):
        bot = bot_class("Bot", bankroll)
        bot.place_bet(10)
        counter = Counter()
        counter.running_count = true_count                        # 1 deck left: running count = true count
        return bot.choose_insurance(counter, FakeShoe(1.0))

    def test_hilo_insures_at_plus_3(self):
        below, at = self.decision(HiLoBot, 2.9), self.decision(HiLoBot, 3)
        self.assertEqual((below["action"], below["reason"]), (NO_INSURANCE, "TC +2.9 < +3 -> no insurance"))
        self.assertEqual((at["action"], at["reason"], at["amount"]), (INSURE, "TC +3.0 >= +3 -> insure ($5)", 5))

    def test_hilo_needs_the_bankroll(self):
        record = self.decision(HiLoBot, 10, bankroll=14)
        self.assertEqual(record["action"], NO_INSURANCE)
        self.assertIn("bankroll can't cover", record["reason"])

    def test_others_never_insure(self):
        for bot_class in (MimicBot, BasicStrategyBot, KOBot):
            self.assertEqual(self.decision(bot_class, 20)["action"], NO_INSURANCE, bot_class.__name__)

    def test_bots_answer_at_the_table(self):
        # One step: every bot decides (and is logged), then on to the blackjack check. No humans to wait on
        hilo, basic = HiLoBot("Hi-Lo", 1000), BasicStrategyBot("Basic", 1000)
        table = dealt_table(["10", "10", "A", "9", "9", "K"], [hilo, basic])
        self.assertEqual(table.phase, INSURANCE)
        self.assertFalse(table.waiting_for_input())
        table.counter.running_count = 10                          # TC well over +3
        self.assertTrue(table.step())
        self.assertEqual(table.phase, DEALER_CHECK)
        self.assertEqual((hilo.insurance, basic.insurance), (5, 0))
        records = [(r["bot"], r["action"]) for r in table.decision_log if r["action"] in (INSURE, NO_INSURANCE)]
        self.assertEqual(records, [("Hi-Lo", INSURE), ("Basic", NO_INSURANCE)])
        finish(table)
        self.assertEqual((hilo.insurance_net, hilo.bankroll), (10, 1000))       # dealer A,K: insured, even
        self.assertIsNone(table.last_play())                      # insurance isn't a hand play


class TestSeatText(unittest.TestCase):

    def test_seat_shows_insurance(self):
        you = Player("You", 1000)
        self.assertEqual(insurance_text(you), "")
        table = dealt_table(["10", "A", "9", "K"], [you])
        table.insure(you, True)
        self.assertEqual(insurance_text(you), " · insured $5")
        finish(table)
        self.assertEqual(insurance_text(you), " · insurance +$10")


class TestInsuranceScreen(unittest.TestCase):

    def setUp(self):
        self.app = CheckedApp()

    def to_offer(self, bankroll_left=None):
        # A round where the dealer shows an Ace, up to your insurance decision
        table = start(self.app, bots=False)
        stack(table, ["10", "A", "9", "K"])
        if bankroll_left is not None:
            table.players[0].bankroll = 10 + bankroll_left
        key(self.app, pygame.K_RETURN)
        for _ in range(50):
            if self.app.state == INSURANCE_STATE:
                break
            self.app.update(LONGEST_DELAY)
        self.assertEqual(self.app.state, INSURANCE_STATE)
        return table

    def play_out(self):
        for _ in range(50):
            if self.app.state == RESULTS:
                return
            self.app.update(LONGEST_DELAY)
        self.fail(f"stuck in {self.app.state}")

    def test_waits_for_you(self):
        table = self.to_offer()
        self.app.update(LONGEST_DELAY * 5)
        self.assertEqual(self.app.state, INSURANCE_STATE)          # nothing happens until you answer
        screen = self.app.screens[INSURANCE_STATE]
        self.assertIn("Insurance costs $5", screen.prompt)
        self.assertTrue(screen.buttons[True].enabled)
        self.assertEqual(table.insurance_waiting, [table.players[0]])

    def test_i_insures(self):
        table = self.to_offer()
        key(self.app, pygame.K_i)
        self.play_out()
        you = table.players[0]
        self.assertEqual((you.insurance, you.insurance_net), (5, 10))

    def test_n_declines(self):
        table = self.to_offer()
        key(self.app, pygame.K_n)
        self.play_out()
        self.assertEqual(table.players[0].insurance, 0)

    def test_grayed_out_without_bankroll(self):
        table = self.to_offer(bankroll_left=4)
        screen = self.app.screens[INSURANCE_STATE]
        self.app.update(0)
        self.assertFalse(screen.buttons[True].enabled)
        key(self.app, pygame.K_i)
        self.assertEqual(screen.message, "Can't insure: needs $5, half your bet")
        self.assertEqual(table.insurance_waiting, [table.players[0]])    # still your call
        key(self.app, pygame.K_n)
        self.play_out()


if __name__ == "__main__":
    unittest.main()
