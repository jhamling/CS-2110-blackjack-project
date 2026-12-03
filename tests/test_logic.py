import subprocess
import sys
import unittest
from pathlib import Path

from blackjack.cards.card import Card
from blackjack.cards.hand import Hand
from blackjack.cards.shoe import Shoe, ShoeView
from blackjack.constants import (BLACKJACK, CARDS_PER_DECK, DEALER_TURN, DOUBLE, HIT, INSURANCE, LOSSES, PLAYER_TURN,
                                 PUSHES, ROUND_OVER, SPLIT, STAND, SURRENDER, WINS)
from blackjack.counting.counter import Counter
from blackjack.game.betting import get_outcome, payout
from blackjack.game.table import Table
from blackjack.players.basic_strategy_bot import BasicStrategyBot
from blackjack.players.hilo_bot import HiLoBot, ramp_units
from blackjack.players.player import Player

# BJ-36: the game logic, tested without pygame. Each test is one line of the BJ-36 checklist (same order).
# Rounds use a stacked shoe: the exact cards are put on top in deal order, so every case is forced, never
# left to random.seed() luck. Notes for the report: docs/logic-tests.md
#
# Deal order with seats A and B: A, B, dealer up card, A, B, dealer hole card. After that, every card goes
# to whoever asks for one (hits, splits, then the dealer).

FILLER = "2"        # cards under the stacked ones (never reached in these tests)


def cards(*ranks):
    # Cards of these ranks (the suit never matters here)
    return [Card(rank, "Spades") for rank in ranks]


def hand(*ranks, bet=10):
    # A hand holding these ranks
    h = Hand(bet=bet)
    for card in cards(*ranks):
        h.add_card(card)
    return h


def stacked_table(sequence, seats=1, bankroll=1000, bet=10):
    # A table of `seats` human players (no bots) whose shoe deals `sequence` first, in that order.
    # Bets are placed, the cards dealt and the dealer blackjack check done
    players = [Player(f"P{i + 1}", bankroll) for i in range(seats)]
    table = Table(players, num_decks=1)
    shoe = table.shoe
    shoe.cards = cards(*[FILLER] * 30) + cards(*reversed(sequence))    # dealt from the end of the list
    shoe.cut_position = len(shoe.cards)                                 # no reshuffle unless a test wants one
    table.take_bets({player: bet for player in players})
    table.deal()
    skip_insurance(table)
    table.step()                                                        # dealer blackjack check
    return table, players


def skip_insurance(table):
    # Dealer Ace (BJ-68): every human seat declines insurance, then the bots answer (one step)
    for player in list(table.insurance_waiting):
        table.insure(player, False)
    if table.phase == INSURANCE:
        table.step()


def finish(table):
    # Every remaining automatic step (dealer turn, settling)
    while table.phase != ROUND_OVER:
        assert table.step(), f"waiting on input in {table.phase}"


class TestAceMath(unittest.TestCase):

    def test_ace_totals(self):
        self.assertEqual(hand("A", "K").get_value(), 21)
        self.assertTrue(hand("A", "K").is_blackjack())
        self.assertEqual(hand("A", "A").get_value(), 12)            # one ace drops to 1
        self.assertEqual(hand("A", "A", "9").get_value(), 21)
        self.assertEqual(hand("A", "6", "10").get_value(), 17)      # the ace has to count as 1
        self.assertFalse(hand("A", "6", "10").is_soft())


class TestPayouts(unittest.TestCase):

    def test_payout_amounts(self):
        # payout() is what goes back to the bankroll; the bet already left it, so net = payout - bet
        self.assertEqual(payout(10, WINS) - 10, 10)
        self.assertEqual(payout(10, BLACKJACK) - 10, 15)
        self.assertEqual(payout(10, PUSHES) - 10, 0)
        self.assertEqual(payout(10, LOSSES) - 10, -10)

    def test_win_blackjack_push_in_real_rounds(self):
        cases = (
            (["10", "10", "9", "8"], WINS, 10),         # you 19, dealer 18
            (["A", "10", "K", "7"], BLACKJACK, 15),     # you blackjack, dealer 17
            (["10", "10", "8", "8"], PUSHES, 0),        # 18 vs 18
        )
        for sequence, outcome, net in cases:
            table, (you,) = stacked_table(sequence)
            if table.phase == PLAYER_TURN:
                table.stand(you.hands[0])
            finish(table)
            self.assertEqual((you.hands[0].outcome, you.hands[0].net), (outcome, net), sequence)
            self.assertEqual(you.bankroll, 1000 + net, sequence)


class TestBlackjackBeatsThreeCard21(unittest.TestCase):

    def test_player_blackjack_vs_dealer_three_card_21(self):
        # P1 A,K (blackjack). P2 stands on 18 so the dealer has to play: 6,5, then hits a 10 = 21 in 3 cards
        table, (you, other) = stacked_table(["A", "10", "6", "K", "8", "5", "10"], seats=2)
        self.assertEqual(table.active, other)                       # your blackjack was paid at the check
        table.stand(other.hands[0])
        finish(table)
        self.assertEqual([c.rank for c in table.dealer.hand.cards], ["6", "5", "10"])
        self.assertEqual(table.dealer.hand.get_value(), 21)
        self.assertFalse(table.dealer.hand.is_blackjack())         # 21, but not a natural
        self.assertEqual((you.hands[0].outcome, you.hands[0].net), (BLACKJACK, 15))   # paid 3:2
        self.assertEqual(other.hands[0].outcome, LOSSES)
        self.assertEqual(get_outcome(hand("A", "K"), hand("6", "5", "10")), BLACKJACK)


class TestBustLoses(unittest.TestCase):

    def test_bust_loses_even_when_dealer_busts(self):
        # P1 10,6 hits a 10 (26, bust). P2 stands on 19. Dealer 10,6 hits a 10 (26, bust too)
        table, (you, other) = stacked_table(["10", "10", "10", "6", "9", "6", "10", "10"], seats=2)
        table.hit(you, you.hands[0])
        self.assertTrue(you.hands[0].is_bust())
        table.stand(other.hands[0])
        finish(table)
        self.assertTrue(table.dealer.hand.is_bust())
        self.assertEqual((you.hands[0].outcome, you.hands[0].net), (LOSSES, -10))
        self.assertEqual(other.hands[0].outcome, WINS)              # standing hands win when the dealer busts
        self.assertEqual(you.bankroll, 990)
        # In a round your bust is settled the moment it happens, before the dealer plays; the rule itself
        # says the same when both hands are bust
        self.assertEqual(get_outcome(hand("10", "6", "10"), hand("10", "6", "10")), LOSSES)


class TestDealerRules(unittest.TestCase):

    def test_hits_16_stands_on_soft_17(self):
        table, (you,) = stacked_table(["10", "10", "9", "6", "5"])  # dealer 10,6
        table.stand(you.hands[0])
        self.assertEqual(table.phase, DEALER_TURN)
        finish(table)
        self.assertEqual(len(table.dealer.hand.cards), 3)           # hit 16
        self.assertEqual(table.dealer.hand.get_value(), 21)

        table, (you,) = stacked_table(["10", "A", "9", "6", "5"])   # dealer A,6 = soft 17
        table.stand(you.hands[0])
        finish(table)
        self.assertEqual(len(table.dealer.hand.cards), 2)           # stood on soft 17
        self.assertTrue(table.dealer.hand.is_soft())
        self.assertEqual(you.hands[0].outcome, WINS)                # 19 beats 17


class TestHiLo(unittest.TestCase):

    def test_known_sequence(self):
        # 2-6 are +1, 7-9 are 0, 10/J/Q/K/A are -1
        counter = Counter()
        running = []
        for card in cards("2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A", "5", "5"):
            counter.see_card(card)
            running.append(counter.running_count)
        self.assertEqual(running, [1, 2, 3, 4, 5, 5, 5, 5, 4, 3, 2, 1, 0, 1, 2])

    def test_hole_card_not_counted_until_flipped(self):
        # Face up: 5, 5, 5 (+3). Hole card: K (-1), only once the dealer flips it
        table, (you,) = stacked_table(["5", "5", "5", "K", "10"])
        self.assertEqual(table.counter.running_count, 3)
        table.hit(you, you.hands[0])                                # your 10: -1
        table.stand(you.hands[0])
        self.assertEqual(table.counter.running_count, 2)
        self.assertFalse(table.dealer.hole_revealed)
        table.step()                                                # dealer turn: flip the hole card
        self.assertTrue(table.dealer.hole_revealed)
        self.assertEqual(table.counter.running_count, 1)

    def test_true_count(self):
        shoe = Shoe(6)
        for _ in range(3 * CARDS_PER_DECK):                         # deal 3 of the 6 decks
            shoe.deal_out()
        self.assertEqual(shoe.decks_left(), 3)
        counter = Counter()
        counter.running_count = 6
        self.assertEqual(counter.true_count(shoe), 2)


class TestBetRamp(unittest.TestCase):

    def test_units(self):
        # BJ-65 ramp: 1 unit at TC <= 1, then 2 units per point of TC over 1, at most 12 units
        self.assertEqual(ramp_units(0), 1)
        self.assertEqual(ramp_units(3.7), 5)                        # 2 x 2.7 = 5.4 -> 5 units
        self.assertEqual(ramp_units(12), 12)                        # capped at RAMP_MAX_UNITS
        self.assertEqual(ramp_units(12, max_units=5), 5)            # and at the $50 table max (5 units)

    def test_never_over_bankroll(self):
        shoe = Shoe(1)                                              # 1 deck left: TC = running count
        counter = Counter()
        counter.running_count = 12
        bot = HiLoBot("Hi-Lo", 1000)
        self.assertEqual(bot.choose_bet(counter, ShoeView(shoe))["amount"], 50)        # 5 units: the $50 table max
        wide = bot.choose_bet(counter, ShoeView(shoe), max_bet=1000)
        self.assertEqual(wide["amount"], 120)                                          # 12 units: the ramp's max
        poor = HiLoBot("Hi-Lo", 35)
        self.assertEqual(poor.choose_bet(counter, ShoeView(shoe))["amount"], 30)       # 3 units is all it has


class TestChart(unittest.TestCase):

    def test_spot_checks(self):
        bot = BasicStrategyBot("Basic", 1000)
        view, counter = ShoeView(Shoe(6)), Counter()
        cases = (
            (("10", "6"), "10", SURRENDER),     # 16 vs 10: late surrender (BJ-70)
            (("10", "4", "2"), "10", HIT),      # 16 vs 10 in 3 cards: can't surrender, hits
            (("10", "2"), "4", STAND),          # 12 vs 4
            (("A", "7"), "9", HIT),             # soft 18 vs 9
            (("A", "7"), "5", DOUBLE),          # soft 18 vs 5 (BJ-67 soft doubles)
            (("A", "4"), "4", DOUBLE),          # soft 15 vs 4
            (("A", "A"), "6", SPLIT),           # A,A
            (("10", "10"), "6", STAND),         # 10,10: never split
            (("9", "9"), "7", STAND),           # 9,9 vs 7
        )
        for ranks, up, action in cases:
            decision = bot.choose_action(hand(*ranks), Card(up, "Hearts"), counter, view)
            self.assertEqual(decision["action"], action, (ranks, up))


class TestReshuffle(unittest.TestCase):

    def test_cut_card_reshuffles_and_resets_the_count(self):
        table, (you,) = stacked_table(["5", "10", "5", "6", "4"])
        table.stand(you.hands[0])
        finish(table)
        self.assertNotEqual(table.counter.running_count, 0)
        table.shoe.cut_position = table.shoe.dealt                  # the cut card came out this round
        self.assertTrue(table.end_round())                          # reshuffled
        self.assertEqual(table.counter.running_count, 0)
        self.assertEqual(table.shoe.cards_left(), CARDS_PER_DECK)   # every card back in
        self.assertEqual(table.shoe.dealt, 0)

    def test_no_reshuffle_before_the_cut_card(self):
        table, (you,) = stacked_table(["5", "10", "5", "6", "4"])
        table.stand(you.hands[0])
        finish(table)
        count = table.counter.running_count
        self.assertFalse(table.end_round())
        self.assertEqual(table.counter.running_count, count)        # the count carries into the next round


class TestSplit(unittest.TestCase):

    def test_two_bets_two_results_bankroll(self):
        # You 8,8 vs dealer 6 (hole 10). Split: first 8 gets a 3 (11), second 8 gets a K (18).
        # Dealer 16 hits a 2 = 18: the 11 loses, the 18 pushes
        table, (you,) = stacked_table(["8", "6", "8", "10", "3", "K", "2"])
        self.assertEqual(you.bankroll, 990)                         # first bet out
        self.assertTrue(table.split(you, you.hands[0]))
        self.assertEqual(you.bankroll, 980)                         # second, equal bet out
        self.assertEqual([h.bet for h in you.hands], [10, 10])
        self.assertEqual([[c.rank for c in h.cards] for h in you.hands], [["8", "3"], ["8", "K"]])
        for h in list(you.hands):
            table.stand(h)
        finish(table)
        self.assertEqual(table.dealer.hand.get_value(), 18)
        self.assertEqual([(h.outcome, h.net) for h in you.hands], [(LOSSES, -10), (PUSHES, 0)])
        self.assertEqual(you.bankroll, 990)                         # lost one $10, got the other back
        self.assertEqual(you.hands_played, 2)


class TestNoPygame(unittest.TestCase):

    def test_this_file_runs_without_pygame(self):
        # Importing these tests (and everything they use) never loads pygame
        root = Path(__file__).resolve().parent.parent
        code = "import sys, tests.test_logic; print('pygame' in sys.modules)"
        result = subprocess.run([sys.executable, "-c", code], cwd=root, capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.strip(), "False")


if __name__ == "__main__":
    unittest.main()
