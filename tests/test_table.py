import random
import unittest

from blackjack.cards.card import Card
from blackjack.cards.shoe import Shoe, ShoeView
from blackjack.constants import (BET, BETTING, BOT_TURN, DEALER_CHECK, DEALER_TURN, DEALING, INSURANCE, INSURE,
                                 NO_INSURANCE, SURRENDER,
                                 HI_LO_VALUES, HIT, LOSSES, MIN_BET, PLAYER_TURN, PUSHES,
                                 ROUND_OVER, SETTLE, SETTLED, SPLIT, STAND, WINS, DOUBLE)
from blackjack.counting.counter import Counter
from blackjack.game.table import Table
from blackjack.players.basic_strategy_bot import BasicStrategyBot
from blackjack.players.hilo_bot import HiLoBot
from blackjack.players.mimic_bot import MimicBot
from blackjack.players.player import Player

PHASE_ORDER = [BETTING, DEALING, INSURANCE, DEALER_CHECK, PLAYER_TURN, BOT_TURN, DEALER_TURN, SETTLE, ROUND_OVER]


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
            counter.see_card(Card(rank, "Spades"))
        self.assertEqual(counter.running_count, 1)
        shoe = Shoe(6)
        self.assertAlmostEqual(counter.true_count(shoe), 1 / 6)
        while shoe.cards_left() > 10:
            shoe.deal_out()
        self.assertEqual(counter.true_count(shoe), 2.0)      # under half a deck divides by 0.5
        counter.reset()
        self.assertEqual(counter.running_count, 0)


class TestMidRoundReshuffle(unittest.TestCase):
    # A shoe that runs out mid-round shuffles the discards back in, keeping table cards out

    def test_keep_out(self):
        shoe = Shoe(1)
        kept = [Card("A", "Spades"), Card("K", "Hearts")]
        shoe.shuffle(keep_out=kept)
        self.assertEqual(shoe.cards_left(), 50)
        self.assertFalse(any((c.rank, c.suit) in {("A", "Spades"), ("K", "Hearts")} for c in shoe.cards))

    def test_empty_shoe_mid_round(self):
        you = Player("You", 500)
        table = Table([you], num_decks=1)
        table.take_bets({you: 10})
        table.deal()
        while table.shoe.cards_left():                  # drain the shoe before the player acts
            table.shoe.deal_out()
        hand = you.hands[0]
        card = table.hit(you, hand)                     # used to crash: deal_out() returned None
        self.assertIsNotNone(card)
        on_table = len(hand.cards) + len(table.dealer.hand.cards)
        self.assertEqual(table.shoe.cards_left(), 52 - on_table)
        # count = every face-up card on the table (hole card still hidden)
        hole = table.dealer.hand.cards[1]
        expected = sum(HI_LO_VALUES[c.rank] for c in hand.cards + table.dealer.hand.cards) - HI_LO_VALUES[hole.rank]
        self.assertEqual(table.counter.running_count, expected)


class TestDoubleDown(unittest.TestCase):
    # BJ-44: first 2 cards only; doubles the bet, takes exactly one card, then stands

    def stacked_table(self, ranks, bankroll=500):
        # Table whose shoe deals `ranks` in order: player card, dealer up, player card, dealer hole, then hits
        you = Player("You", bankroll)
        table = Table([you], num_decks=1)
        table.shoe.cards = [Card(rank, "Spades") for rank in reversed(ranks)]
        table.shoe.cut_position = 10 ** 6
        table.take_bets({you: 10})
        table.deal()
        table.check_dealer_blackjack()
        return table, you

    def test_double_takes_one_card_and_stands(self):
        table, you = self.stacked_table(["6", "10", "5", "7", "9", "2"])     # you: 6+5 = 11, dealer 10 + 7
        hand = you.hands[0]
        card = table.double(you, hand)
        assert card is not None
        self.assertEqual((card.rank, len(hand.cards), hand.get_value()), ("9", 3, 20))
        self.assertEqual((hand.bet, you.bankroll, hand.doubled), (20, 480, True))
        self.assertIsNone(table.current_hand(you))          # stood: turn is over
        self.assertEqual(table.phase, DEALER_TURN)
        while table.phase != ROUND_OVER:
            table.step()
        self.assertEqual((hand.outcome, hand.net, you.bankroll), (WINS, 20, 520))   # 20 beats 17, paid on $20

    def test_double_bust_loses_double(self):
        table, you = self.stacked_table(["10", "10", "2", "7", "K"])         # 12, doubles into a K = 22
        hand = you.hands[0]
        table.double(you, hand)
        self.assertEqual((hand.status, hand.net), (SETTLED, -20))
        self.assertEqual(you.bankroll, 480)

    def test_only_first_two_cards(self):
        table, you = self.stacked_table(["2", "10", "3", "7", "4", "5"])
        hand = you.hands[0]
        table.hit(you, hand)                                # 3 cards now
        self.assertFalse(hand.can_double())
        self.assertIsNone(table.double(you, hand))
        self.assertEqual((hand.bet, you.bankroll), (10, 490))

    def test_needs_bankroll(self):
        table, you = self.stacked_table(["6", "10", "5", "7", "9"], bankroll=15)   # $5 left after the bet
        self.assertIsNone(table.double(you, you.hands[0]))
        self.assertEqual(you.hands[0].bet, 10)


class TestRoundFlow(unittest.TestCase):
    # Plays a lot of random rounds and checks the rules hold after every single step

    def play_games(self, games=150, rounds=30):
        random.seed(7)
        for _ in range(games):
            you = Player("You", 500)
            spy = SpyBot("Spy", 300)
            table = spy.table = Table([you, MimicBot("Mimic", 300), BasicStrategyBot("Basic", 300), HiLoBot("Hi-Lo", 300), spy], num_decks=random.choice([1, 2, 6, 8]))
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
                               lambda: table.split(table.active, hand),
                               lambda: table.double(table.active, hand)])()
            elif table.phase == INSURANCE and table.insurance_waiting:
                table.insure(table.insurance_waiting[0], random.choice([True, False]))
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
            for _player, hand, result, net in table.round_results():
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
            self.assertIn(record["action"], (BET, HIT, STAND, SPLIT, DOUBLE, SURRENDER, INSURE, NO_INSURANCE))
            self.assertTrue(record["reason"])
            if record["action"] == BET:
                self.assertEqual(record["bet_units"], record["amount"] / MIN_BET)


if __name__ == "__main__":
    unittest.main()
