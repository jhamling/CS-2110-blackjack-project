import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests

import pygame                                           # noqa: E402

from blackjack.cards.card import Card                   # noqa: E402
from blackjack.cards.hand import Hand                   # noqa: E402
from blackjack.constants import BLACKJACK, LOSSES, PLAYER_TURN, PUSHES, WINS  # noqa: E402
from blackjack.players.roster import BOTS               # noqa: E402
from blackjack.game.table import Table                  # noqa: E402
from blackjack.players.player import Player             # noqa: E402
from blackjack.ui import draw, table_view               # noqa: E402
from blackjack.ui.settings import (CARD_WIDTH, FELT_GREEN, GOLD, HIGHLIGHT, RESULT_COLORS, WINDOW_SIZE,  # noqa: E402
                                   WINDOW_WIDTH)


def setUpModule():
    pygame.init()
    draw.reset_caches()


def tearDownModule():
    pygame.quit()


def make_hand(*ranks, bet=10):
    hand = Hand(bet=bet)
    for rank in ranks:
        hand.add_card(Card(rank, "Spades"))
    return hand


def count_pixels(surface, rect, color, tolerance=30):
    total = 0
    rect = rect.clip(surface.get_rect())
    for x in range(rect.left, rect.right):
        for y in range(rect.top, rect.bottom):
            pixel = surface.get_at((x, y))
            if all(abs(pixel[i] - color[i]) <= tolerance for i in range(3)):
                total += 1
    return total


class TestLayout(unittest.TestCase):
    # BJ-28: seats along the bottom, split hands side by side, everything on the canvas

    def test_seats_fill_the_bottom_left_to_right(self):
        for count in range(1, len(BOTS) + 2):
            seats = table_view.seat_rects(count)
            self.assertEqual(len(seats), count)
            for left, right in zip(seats, seats[1:]):
                self.assertLess(left.right, right.left)             # no overlap, in seat order
            for seat in seats:
                self.assertTrue(pygame.Rect((0, 0), WINDOW_SIZE).contains(seat))
                self.assertGreater(seat.top, table_view.DEALER_PANEL.bottom)   # dealer on top

    def test_split_hands_side_by_side_inside_the_seat(self):
        seat = table_view.seat_rects(len(BOTS) + 1)[0]
        for count in range(1, 5):
            slots = table_view.hand_slots(seat, count)
            self.assertEqual(len(slots), count)
            for left, right in zip(slots, slots[1:]):
                self.assertEqual(left.right, right.left)
            self.assertGreaterEqual(slots[0].left, seat.left)
            self.assertLessEqual(slots[-1].right, seat.right)

    def test_result_text_and_colors(self):
        cases = [(("10", "9"), WINS, 20, "WIN +$20", "WIN"),
                 (("A", "K"), BLACKJACK, 15, "BLACKJACK +$15", "BLACKJACK"),
                 (("10", "8"), PUSHES, 0, "PUSH", "PUSH"),
                 (("10", "8"), LOSSES, -10, "LOSS -$10", "LOSS"),
                 (("10", "Q", "5"), LOSSES, -10, "BUST -$10", "BUST")]
        for ranks, outcome, net, text, word in cases:
            hand = make_hand(*ranks)
            hand.settle(outcome, net)
            self.assertEqual(table_view.result_text(hand), text)
            self.assertIn(table_view.result_word(hand), RESULT_COLORS)
            self.assertEqual(table_view.result_word(hand), word)

    def test_total_bet_counts_every_hand(self):
        player = Player("You", 1000)
        player.hands = [make_hand("8", "3", bet=20), make_hand("8", "K", bet=10)]
        self.assertEqual(table_view.total_bet(player), 30)


class TestDrawTable(unittest.TestCase):

    def setUp(self):
        self.surface = pygame.Surface(WINDOW_SIZE)
        self.surface.fill(FELT_GREEN)
        self.players = [Player(name, 1000) for name in ("You", "Bot A", "Bot B", "Bot C")]
        self.table = Table(self.players, num_decks=1)
        self.table.dealer.hand = make_hand("10", "7")

    def draw(self):
        table_view.draw_table(self.surface, self.table, "prompt", "message")

    def test_active_hand_is_highlighted(self):
        you = self.players[0]
        you.hands = [make_hand("8", "3"), make_hand("8", "5")]
        self.table.active, self.table.phase = you, PLAYER_TURN
        self.draw()
        seat = table_view.seat_rects(len(self.players))[0]
        first, second = table_view.hand_slots(seat, 2)
        self.assertGreater(count_pixels(self.surface, first, HIGHLIGHT, tolerance=6), 50)
        self.assertLess(count_pixels(self.surface, second, HIGHLIGHT, tolerance=6),
                        count_pixels(self.surface, first, HIGHLIGHT, tolerance=6) // 4)
        self.assertGreater(count_pixels(self.surface, seat, GOLD, tolerance=6), 100)   # active seat outline

    def test_results_drawn_under_each_settled_hand(self):
        win, bust = make_hand("10", "9"), make_hand("10", "Q", "5")
        win.settle(WINS, 10)
        bust.settle(LOSSES, -10)
        self.players[1].hands = [win, bust]
        self.draw()
        seat = table_view.seat_rects(len(self.players))[1]
        left, right = table_view.hand_slots(seat, 2)
        band = pygame.Rect(0, table_view.RESULT_Y - 13, WINDOW_WIDTH, 26)
        self.assertGreater(count_pixels(self.surface, left.clip(band), RESULT_COLORS["WIN"], 12), 20)
        self.assertGreater(count_pixels(self.surface, right.clip(band), RESULT_COLORS["BUST"], 12), 20)

    def test_many_split_hands_stay_inside_their_seat(self):
        # 4 hands in the narrowest seat: slots are narrower than a card, so hands are shrunk to fit
        you = self.players[0]
        you.hands = [make_hand("8", "3", "2", "A") for _ in range(4)]
        seat = table_view.seat_rects(len(self.players))[0]
        self.assertLess(table_view.hand_slots(seat, 4)[0].width - 8, CARD_WIDTH)
        self.draw()
        neighbor_gap = pygame.Rect(seat.right, seat.top, table_view.SEAT_GAP, seat.height)
        self.assertEqual(count_pixels(self.surface, neighbor_gap, FELT_GREEN, tolerance=0),
                         neighbor_gap.width * neighbor_gap.height)

    def test_seat_without_a_bet_and_empty_dealer(self):
        self.table.dealer.hand = Hand()
        self.players[2].hands = []
        self.draw()                         # must not crash


if __name__ == "__main__":
    unittest.main()
