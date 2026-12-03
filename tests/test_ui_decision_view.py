import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.cards.card import Card                   # noqa: E402
from blackjack.cards.hand import Hand                   # noqa: E402
from blackjack.constants import BET, HIT, STAND         # noqa: E402
from blackjack.game.table import Table                  # noqa: E402
from blackjack.players.basic_strategy_bot import BasicStrategyBot  # noqa: E402
from blackjack.players.hilo_bot import HiLoBot          # noqa: E402
from blackjack.players.ko_bot import KOBot              # noqa: E402
from blackjack.players.mimic_bot import MimicBot        # noqa: E402
from blackjack.ui import decision_view as dv            # noqa: E402
from blackjack.ui.settings import CHART_NO_SPLIT, CHART_SPLIT, CHART_STAND, REVEAL_DELAY  # noqa: E402
from blackjack.ui.states import BETTING, BOT_TURNS, PLAYER_TURN, RESULTS, SETUP  # noqa: E402
from tests.test_ui_checklist import CheckedApp, key     # noqa: E402

# BJ-56: the bot decision view (round: Mimic's rule / the chart slice / Hi-Lo deviations; betting: each
# bot's bet math), V to show / hide, and step mode (F3, Space per bot move)


def hand(*ranks, bet=10):
    # A hand of these ranks
    new = Hand(bet=bet)
    for rank in ranks:
        new.add_card(Card(rank, "Spades"))
    return new


class TestWords(unittest.TestCase):

    def test_labels(self):
        self.assertEqual([dv.up_label(up) for up in (2, 9, 10, 11)], ["2", "9", "T", "A"])
        self.assertEqual(dv.row_label("hard", 16), "16")
        self.assertEqual(dv.row_label("soft", 18), "S18")
        self.assertEqual(dv.row_label("pairs", 11), "As")

    def test_chart_rows_center_on_the_total_and_stay_in_the_chart(self):
        self.assertEqual(dv.chart_rows("hard", 16), [13, 14, 15, 16, 17, 18, 19])
        self.assertEqual(dv.chart_rows("hard", 4), [4, 5, 6, 7, 8, 9, 10])         # top of the chart
        self.assertEqual(dv.chart_rows("soft", 21), [15, 16, 17, 18, 19, 20, 21])  # bottom
        self.assertEqual(dv.chart_rows("pairs", 8), [5, 6, 7, 8, 9, 10, 11])

    def test_cells(self):
        self.assertEqual(dv.cell("hard", 16, 6), ("S", CHART_STAND))
        self.assertEqual(dv.cell("hard", 11, 6)[0], "D")
        self.assertEqual(dv.cell("pairs", 8, 10), ("P", CHART_SPLIT))
        self.assertEqual(dv.cell("pairs", 10, 6), ("-", CHART_NO_SPLIT))

    def test_mimic_and_bet_math(self):
        self.assertEqual(dv.mimic_text(15), "15 < 17 -> HIT")
        self.assertEqual(dv.mimic_text(17), "17 ≥ 17 -> STAND")
        self.assertEqual(dv.hilo_math(9, 3.0), "RC +9 ÷ 3.0 decks = TC +3.0")
        self.assertEqual(dv.hilo_math(2, 0.1), "RC +2 ÷ 0.5 decks = TC +4.0")       # never under half a deck
        self.assertEqual(dv.units_text(3, 30), "-> 3 units = $30")
        self.assertEqual(dv.units_text(1, 10), "-> 1 unit = $10")
        self.assertEqual(dv.ko_math(2, -4), "KO RC +2 ≥ key -4: big bet")
        self.assertEqual(dv.ko_math(-6, -4), "KO RC -6 < key -4: minimum")

    def test_ramp_marker_sits_over_the_box_being_bet(self):
        self.assertEqual(dv.ramp_marker(-3, 5), 0)              # far below: left edge
        self.assertEqual(dv.ramp_marker(1.75, 5), 0.5)          # middle of box 1
        self.assertEqual(dv.ramp_marker(2.0, 5), 1.0)           # start of box 2: bets 2 units
        self.assertEqual(dv.ramp_marker(3.0, 5), 3.0)           # start of box 4: bets 4 units
        self.assertEqual(dv.ramp_marker(12, 5), 5)              # past the max: right edge

    def test_deviation_note(self):
        record = {"chart_key": ("hard", 15, 10), "true_count": 1.24}
        # 15 vs 10 has a Fab 4 surrender (BJ-70) and an I18 stand
        self.assertEqual(dv.deviation_note(record), "Surrender at TC ≥ 0 · stand at TC ≥ +4 (TC now +1.2)")
        self.assertEqual(dv.deviation_note({"chart_key": ("hard", 14, 10), "true_count": 1}),
                         "Deviation at TC ≥ +3: surrender (TC now +1.0)")
        self.assertEqual(dv.deviation_note({"chart_key": ("hard", 9, 4), "true_count": 0}),
                         "No count deviation for this hand")
        self.assertEqual(dv.deviation_note({"chart_key": ("hard", 12, 5), "true_count": 0.5}),
                         "Deviation at TC < -2: hit (TC now +0.5)")
        # 10,10 the chart didn't split: its split rule, not hard 20's (none)
        self.assertEqual(dv.deviation_note({"chart_key": ("hard", 20, 6), "tables_checked": ["pairs", "hard"],
                                            "true_count": 2}), "Deviation at TC ≥ +4: split (TC now +2.0)")


class TestRecords(unittest.TestCase):
    # The view only reads decision records: they carry what it needs

    def setUp(self):
        self.table = Table([MimicBot("Mimic", 100), BasicStrategyBot("Basic", 100), HiLoBot("Hi-Lo", 100),
                            KOBot("KO", 100)], num_decks=6)
        self.up = Card("10", "Hearts")

    def test_plays_carry_the_total(self):
        for bot in self.table.players:
            record = bot.choose_action(hand("10", "6"), self.up, self.table.counter, self.table.shoe_view)
            self.assertEqual(record["total"], 16, bot.strategy)

    def test_hilo_deviation_record(self):
        for _ in range(6):
            self.table.counter.see_card(Card("3", "Clubs"))      # TC above 0: stand 16 vs 10
        bot = self.table.players[2]                             # 3 cards: can't surrender (BJ-70)
        record = bot.choose_action(hand("10", "4", "2"), self.up, self.table.counter, self.table.shoe_view)
        self.assertTrue(record["deviation"])
        self.assertEqual((record["chart_action"], record["action"]), (HIT, STAND))

    def test_last_play_is_this_rounds_newest_move(self):
        table = self.table
        self.assertIsNone(table.last_play())
        table.take_bets({})                                     # bets are logged, but aren't plays
        self.assertTrue(all(record["action"] == BET for record in table.decision_log))
        self.assertIsNone(table.last_play())
        while table.step():
            pass
        plays = [r for r in table.decision_log if r["action"] != BET]
        self.assertEqual(table.last_play(), plays[-1] if plays else None)
        table.end_round()
        table.take_bets({})
        self.assertIsNone(table.last_play())                    # a new round starts empty

    def test_preview_bet_record_matches_the_bet(self):
        for _ in range(18):
            self.table.counter.see_card(Card("4", "Clubs"))
        records = {bot: self.table.preview_bet_record(bot) for bot in self.table.players}
        self.table.take_bets({})
        for bot, record in records.items():
            self.assertEqual(bot.hands[0].bet, record["amount"])
            self.assertEqual(record["action"], BET)


class AppTestCase(unittest.TestCase):
    # A game with every bot seated, waiting on your bet

    def setUp(self):
        random.seed(11)
        self.app = CheckedApp()
        self.app.screens[SETUP].name_box.text = "You"
        key(self.app, pygame.K_RETURN)
        self.assertEqual(self.app.state, BETTING)

    def tearDown(self):
        pygame.quit()

    def to_bot_turns(self):
        # Lock in and play (standing) until the bots' turn; rounds where nobody gets one are played out
        for _ in range(20):
            key(self.app, pygame.K_RETURN)                      # lock in (or next round from results)
            self.app.update(REVEAL_DELAY)
            for _ in range(200):
                if self.app.state in (BOT_TURNS, RESULTS):
                    break
                if self.app.state == PLAYER_TURN:
                    key(self.app, pygame.K_s)
                else:
                    self.app.update(1.0)
            if self.app.state == BOT_TURNS:
                return
        self.fail("never reached the bots' turn")


class TestViewOnScreen(AppTestCase):

    def test_v_toggles_and_every_screen_draws(self):
        self.assertTrue(self.app.show_decisions)                # on by default
        self.app.draw(self.app.screen)                          # betting: the bet view
        key(self.app, pygame.K_v)
        self.assertFalse(self.app.show_decisions)
        self.app.draw(self.app.screen)
        key(self.app, pygame.K_v)
        self.to_bot_turns()
        self.app.draw(self.app.screen)                          # no bot move yet
        key(self.app, pygame.K_v)
        self.app.draw(self.app.screen)                          # back to the decision log

    def test_v_is_typed_on_setup_not_a_toggle(self):
        key(self.app, pygame.K_x)                               # cash out -> summary
        key(self.app, pygame.K_RETURN)                          # summary -> setup, where names are typed
        self.assertEqual(self.app.state, SETUP)
        key(self.app, pygame.K_v)
        self.assertTrue(self.app.show_decisions)


class TestStepMode(AppTestCase):

    def test_space_plays_one_bot_move_at_a_time(self):
        key(self.app, pygame.K_F3)
        self.assertTrue(self.app.step_mode)
        self.to_bot_turns()
        table = self.app.table
        assert table is not None
        moves = len(table.decision_log)
        self.app.update(30.0)                                   # the timer alone does nothing now
        self.assertEqual(len(table.decision_log), moves)
        self.assertEqual(self.app.state, BOT_TURNS)
        self.assertIn("Space", self.app.screens[BOT_TURNS].prompt)
        while self.app.state == BOT_TURNS:
            key(self.app, pygame.K_SPACE)
            self.app.update(1 / 60)
            self.assertEqual(len(table.decision_log), moves + 1)        # exactly one move per Space
            moves += 1
            self.assertEqual(table.last_play(), table.decision_log[-1])
            self.app.draw(self.app.screen)                              # the view shows that move

    def test_f3_again_plays_on(self):
        key(self.app, pygame.K_F3)
        self.to_bot_turns()
        key(self.app, pygame.K_F3)
        self.assertFalse(self.app.step_mode)
        for _ in range(100):
            if self.app.state != BOT_TURNS:
                break
            self.app.update(1.0)
        self.assertNotEqual(self.app.state, BOT_TURNS)

    def test_space_outside_step_mode_is_ignored(self):
        self.to_bot_turns()
        table = self.app.table
        assert table is not None
        moves = len(table.decision_log)
        key(self.app, pygame.K_SPACE)
        self.app.update(1 / 60)
        self.assertEqual(len(table.decision_log), moves)


if __name__ == "__main__":
    unittest.main()
