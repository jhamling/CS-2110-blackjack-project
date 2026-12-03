import unittest

from blackjack.constants import BET, BOT_TURN, DEALER_TURN, PLAYER_TURN, ROUND_OVER, SETTLE, STARTING_BANKROLL
from blackjack.game.seating import create_table
from blackjack.players.basic_strategy_bot import BasicStrategyBot
from blackjack.players.hilo_bot import HiLoBot
from blackjack.players.mimic_bot import MimicBot
from tests.test_logic import skip_insurance


class TestSeating(unittest.TestCase):
    # BJ-20: setup picks which bots sit down (0-3)

    def test_zero_to_three_bots(self):
        for keys in ([], ["mimic"], ["basic", "hilo"], ["mimic", "basic", "hilo"]):
            table = create_table(keys)
            self.assertEqual(len(table.players), 1 + len(keys))
            self.assertFalse(table.players[0].is_bot)
            self.assertTrue(all(p.is_bot for p in table.players[1:]))

    def test_seating_order_and_types(self):
        table = create_table(["HILO", "mimic", " basic "])         # any order, any case, extra spaces
        self.assertEqual([type(p) for p in table.players[1:]], [MimicBot, BasicStrategyBot, HiLoBot])
        self.assertEqual([p.name for p in table.players], ["You", "Mimic", "Basic", "Hi-Lo"])

    def test_starting_bankroll_and_decks(self):
        table = create_table(["basic"], num_decks=2, player_name="Jake")
        self.assertEqual([p.bankroll for p in table.players], [STARTING_BANKROLL] * 2)
        self.assertEqual((table.players[0].name, table.shoe.num_decks), ("Jake", 2))

    def test_bad_choices_rejected(self):
        for keys, decks, name, message in ((["mimic", "mimic"], 6, "You", "only sit down once"),
                                           (["kobot"], 6, "You", "Unknown bot"),
                                           (["basic"], 0, "You", "between 1 and 8"),
                                           (["basic"], 9, "You", "between 1 and 8"),
                                           ([], 6, "   ", "blank"),
                                           ([], 6, "Thirteen Char", "at most 12")):
            with self.assertRaises(ValueError) as caught:
                create_table(keys, num_decks=decks, player_name=name)
            self.assertIn(message, str(caught.exception))


class TestBotsAtTheTable(unittest.TestCase):

    def test_bots_bet_when_player_locks_in(self):
        table = create_table(["mimic", "basic", "hilo"])
        you, bots = table.players[0], table.players[1:]
        self.assertTrue(all(not p.hands for p in table.players))      # nobody has bet yet
        table.take_bets({you: 25})                                    # the player locks in
        self.assertEqual(you.hands[0].bet, 25)
        for bot in bots:
            self.assertEqual(len(bot.hands), 1)
            self.assertGreaterEqual(bot.hands[0].bet, 10)
        bet_records = [r for r in table.decision_log if r["action"] == BET]
        self.assertEqual([r["bot"] for r in bet_records], ["Mimic", "Basic", "Hi-Lo"])

    def test_bot_turns_run_after_player(self):
        for _ in range(200):                                           # many deals, so every case shows up
            table = create_table(["mimic", "basic", "hilo"])
            you = table.players[0]
            table.take_bets({you: 25})
            table.deal()
            skip_insurance(table)
            table.step()                                               # dealer blackjack check
            while table.phase == PLAYER_TURN:                          # the only input: the player stands
                self.assertIs(table.active, you)
                table.stand(table.current_hand(you))
            while table.phase != ROUND_OVER:                           # everything after runs on its own
                self.assertFalse(table.waiting_for_input())
                self.assertNotEqual(table.phase, PLAYER_TURN)
                if table.phase == BOT_TURN:
                    assert table.active is not None
                    self.assertTrue(table.active.is_bot)
                table.step()

    def test_no_bots(self):
        table = create_table([])
        you = table.players[0]
        table.take_bets({you: 25})
        table.deal()
        skip_insurance(table)
        table.step()
        if table.phase == PLAYER_TURN:
            table.stand(table.current_hand(you))
        self.assertIn(table.phase, (DEALER_TURN, SETTLE))              # straight to the dealer
        while table.phase != ROUND_OVER:
            table.step()
        self.assertEqual(table.decision_log, [])


if __name__ == "__main__":
    unittest.main()
