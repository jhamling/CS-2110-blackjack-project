import random
import unittest

from blackjack.cards.card import Card
from blackjack.cards.shoe import Shoe, ShoeView
from blackjack.constants import (BET, BETTING, BOT_TURN, DEALER_CHECK, DEALER_TURN, DEALING,
                                 HI_LO_VALUES, HIT, LOSSES, MIN_BET, PLAYER_TURN, PUSHES,
                                 ROUND_OVER, SETTLE, SETTLED, SPLIT, STAND, WINS)
from blackjack.counting.counter import Counter
from blackjack.game.table import Table
from blackjack.players.mimic_bot import MimicBot
from blackjack.players.player import Player

PHASE_ORDER = [BETTING, DEALING, DEALER_CHECK, PLAYER_TURN, BOT_TURN, DEALER_TURN, SETTLE, ROUND_OVER]


class SpyBot(MimicBot):
    # Checks it only ever sees what a real player sees, and splits sometimes to exercise that path
    strategy = "Spy"
    table: Table        # set by the test right after the Table is built

    def choose_action(self, hand, dealer_up_card, counter, shoe):
        assert isinstance(shoe, ShoeView)
        assert dealer_up_card is self.table.dealer.hand.cards[0] and not self.table.dealer.hole_revealed
        if self.can_split(hand) and random.random() < 0.7:
            return self.make_record(SPLIT, "spy split", chart_key=self.chart_key(hand, dealer_up_card))
        return super().choose_action(hand, dealer_up_card, counter, shoe)


class TestCounter(unittest.TestCase):

    def test_running_and_true_count(self):
        counter = Counter()
        for rank in ("2", "5", "K", "A", "9", "3"):
            counter.seeCard(Card(rank, "Spades"))
        self.assertEqual(counter.running_count, 1)
        shoe = Shoe(6)
        self.assertAlmostEqual(counter.trueCount(shoe), 1 / 6)
        while shoe.cards_left() > 10:
            shoe.deal_out()
        self.assertEqual(counter.trueCount(shoe), 2.0)      # under half a deck divides by 0.5
        counter.reset()
        self.assertEqual(counter.running_count, 0)


class TestRoundFlow(unittest.TestCase):
    # Plays a lot of random rounds and checks the rules hold after every single step

    def play_games(self, games=150, rounds=30):
        random.seed(7)
        for _ in range(games):
            you = Player("You", 500)
            spy = SpyBot("Spy", 300)
            table = spy.table = Table([you, MimicBot("Mimic", 300), spy], num_decks=random.choice([1, 2, 6, 8]))
            for _ in range(rounds):
                if you not in table.players:
                    break
                yield table, you

    def finish_round(self, table, check_step=None):
        last = table.phase
        while table.phase != ROUND_OVER:
            if table.phase == PLAYER_TURN:
                hand = table.current_hand(table.active)
                random.choice([lambda: table.hit(table.active, hand), lambda: table.stand(hand),
                               lambda: table.split(table.active, hand)])()
            else:
                self.assertTrue(table.step())
            self.assertGreaterEqual(PHASE_ORDER.index(table.phase), PHASE_ORDER.index(last))
            last = table.phase
            if check_step:
                check_step(table)
        self.assertFalse(table.step())

    def test_deal_order_phases_and_settling(self):
        for table, you in self.play_games():
            table.take_bets({you: random.choice([10, 25, 50])})
            seated = table.seated()
            order = []
            while table.phase == DEALING:
                before = [len(p.hands[0].cards) for p in seated] + [len(table.dealer.hand.cards)]
                table.deal_step()
                after = [len(p.hands[0].cards) for p in seated] + [len(table.dealer.hand.cards)]
                order.append(next(i for i in range(len(after)) if after[i] != before[i]))
            # 1 card each seat, dealer up card, 2nd card each seat, dealer hole card
            self.assertEqual(order, list(range(len(seated) + 1)) * 2)

            self.finish_round(table, lambda t: t.phase in (PLAYER_TURN, BOT_TURN)
                              and self.assertIsNotNone(t.current_hand(t.active)))
            for player, hand, result, net in table.round_results():
                self.assertEqual(hand.status, SETTLED)
                self.assertIn(result, (WINS, LOSSES, PUSHES))
                self.assertEqual(net > 0, result == WINS)
                if hand.is_bust():
                    self.assertEqual(result, LOSSES)
            table.end_round()
            self.assertEqual(table.phase, BETTING)

    def test_count_matches_face_up_cards(self):
        def check(table):
            # Hi-Lo is balanced, so cards dealt = -(cards left); the face-down hole card isn't counted yet
            dealer = table.dealer
            hole = (HI_LO_VALUES[dealer.hand.cards[1].rank]
                    if len(dealer.hand.cards) >= 2 and not dealer.hole_revealed else 0)
            expected = -sum(HI_LO_VALUES[c.rank] for c in table.shoe.cards) - hole
            self.assertEqual(table.counter.running_count, expected)

        for table, you in self.play_games():
            table.take_bets({you: 25})
            self.finish_round(table, check)
            if table.end_round():
                self.assertEqual(table.counter.running_count, 0)

    def test_stats_add_up(self):
        for table, you in self.play_games(games=50):
            table.take_bets({you: 25})
            self.finish_round(table)
            table.end_round()
            for player in table.seats:
                s = player.stats()
                self.assertEqual(s["hands_played"], s[WINS] + s[LOSSES] + s[PUSHES])
                self.assertAlmostEqual(s["net"], player.bankroll - player.bankroll_history[0])
                self.assertEqual(len(s["bankroll_history"]), len(s["ev_history"]))

    def test_decision_log(self):
        log = []
        for table, you in self.play_games(games=30):
            table.take_bets({you: 25})
            self.finish_round(table)
            table.end_round()
            log = table.decision_log
        self.assertTrue(log)
        for record in log:
            self.assertIn(record["action"], (BET, HIT, STAND, SPLIT))
            self.assertTrue(record["reason"])
            if record["action"] == BET:
                self.assertEqual(record["bet_units"], record["amount"] / MIN_BET)


if __name__ == "__main__":
    unittest.main()
