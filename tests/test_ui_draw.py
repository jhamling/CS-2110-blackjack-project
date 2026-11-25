import os
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests

import pygame                                           # noqa: E402

from blackjack.cards.card import Card                   # noqa: E402
from blackjack.cards.hand import Hand                   # noqa: E402
from blackjack.ui import draw                           # noqa: E402
from blackjack.ui.settings import (CARD_BACK, CARD_BLACK, CARD_FAN, CARD_HEIGHT, CARD_RED,   # noqa: E402
                                   CARD_WIDTH, HIGHLIGHT)


def setUpModule():
    pygame.init()
    draw.reset_fonts()


def tearDownModule():
    pygame.quit()


def make_hand(*cards, bet=10):
    hand = Hand(bet=bet)
    for rank, suit in cards:
        hand.add_card(Card(rank, suit))
    return hand


def count_pixels(surface, rect, color, tolerance=40):
    # How many pixels in rect are close to color (antialiased text is never exactly the color)
    total = 0
    for x in range(rect.left, rect.right):
        for y in range(rect.top, rect.bottom):
            pixel = surface.get_at((x, y))
            if all(abs(pixel[i] - color[i]) <= tolerance for i in range(3)):
                total += 1
    return total


class TestText(unittest.TestCase):
    # BJ-23: drawText(surface, text, pos, size, color)

    def test_draw_text_positions(self):
        surface = pygame.Surface((400, 200))
        corner = draw.draw_text(surface, "Hello", (10, 20), 28, (255, 255, 255))
        self.assertEqual(corner.topleft, (10, 20))
        middle = draw.draw_text(surface, "Hello", (200, 100), 28, (255, 255, 255), center=True)
        self.assertEqual(middle.center, (200, 100))
        self.assertGreater(draw.draw_text(surface, "Hello", (0, 0), 48, (255, 255, 255)).height, corner.height)

    def test_fonts_are_loaded_once_per_size(self):
        self.assertIs(draw.get_font(30), draw.get_font(30))
        draw.reset_fonts()
        self.assertEqual(draw._fonts, {})


class TestSuits(unittest.TestCase):
    # BJ-23: red for hearts/diamonds, black for spades/clubs; fall back to S/H/D/C when symbols are boxes

    def test_suit_colors(self):
        self.assertEqual([draw.suit_color(s) for s in ("Hearts", "Diamonds")], [CARD_RED, CARD_RED])
        self.assertEqual([draw.suit_color(s) for s in ("Spades", "Clubs")], [CARD_BLACK, CARD_BLACK])

    def test_missing_glyphs_are_detected(self):
        font = draw.get_font(40)
        self.assertTrue(draw.draws_glyph(font, "A"))
        self.assertFalse(draw.draws_glyph(font, ""))           # another character no font has

    def test_falls_back_to_letters(self):
        with patch.object(draw, "suit_font", return_value=None):     # no font can draw the symbols
            text, font = draw.suit_symbol("Spades", 22)
        self.assertEqual(text, "S")
        self.assertIs(font, draw.get_font(22))

    def test_symbols_when_a_font_has_them(self):
        font = draw.suit_font(30)
        if font is None:
            self.skipTest("no font on this computer draws the suit symbols")
        self.assertEqual(draw.suit_symbol("Hearts", 30), ("♥", font))
        self.assertTrue(all(draw.draws_glyph(font, s) for s in "♠♥♦♣"))


class TestCards(unittest.TestCase):
    # BJ-23: drawCard(surface, card, pos, faceUp): rounded rect + rank/suit, card back when face down

    def setUp(self):
        self.surface = pygame.Surface((300, 200))
        self.surface.fill((0, 100, 0))

    def test_card_size_and_position(self):
        rect = draw.draw_card(self.surface, Card("K", "Hearts"), (20, 30))
        self.assertEqual((rect.topleft, rect.size), ((20, 30), (CARD_WIDTH, CARD_HEIGHT)))

    def test_red_and_black_ink(self):
        red = draw.draw_card(self.surface, Card("K", "Hearts"), (10, 10))
        black = draw.draw_card(self.surface, Card("K", "Spades"), (150, 10))
        self.assertGreater(count_pixels(self.surface, red, CARD_RED), 50)
        self.assertEqual(count_pixels(self.surface, red, CARD_BLACK, tolerance=20), 0)
        self.assertGreater(count_pixels(self.surface, black, CARD_BLACK, tolerance=20), 50)
        self.assertEqual(count_pixels(self.surface, black, CARD_RED), 0)

    def test_face_down_shows_the_back(self):
        rect = draw.draw_card(self.surface, Card("A", "Hearts"), (10, 10), face_up=False)
        self.assertGreater(count_pixels(self.surface, rect, CARD_BACK, tolerance=10), rect.width * rect.height // 3)
        self.assertEqual(count_pixels(self.surface, rect, CARD_RED), 0)     # the card's face isn't shown

    def test_rounded_corners(self):
        rect = draw.draw_card(self.surface, Card("2", "Clubs"), (10, 10))
        self.assertEqual(self.surface.get_at(rect.topleft)[:3], (0, 100, 0))    # corner pixel is still felt


class TestHands(unittest.TestCase):
    # BJ-23: drawHand(surface, hand, pos): fanned cards + total + bet

    def setUp(self):
        self.surface = pygame.Surface((600, 260))
        self.surface.fill((0, 100, 0))

    def test_fanned_width_and_centering(self):
        hand = make_hand(("10", "Clubs"), ("2", "Diamonds"), ("4", "Hearts"))
        rect = draw.draw_hand(self.surface, hand, (300, 20))
        cards_width = CARD_WIDTH + 2 * CARD_FAN
        self.assertEqual(rect.centerx, 300)
        self.assertGreaterEqual(rect.width, cards_width)
        self.assertGreater(rect.bottom, 20 + CARD_HEIGHT)                       # total + bet text underneath

    def test_squeezes_to_fit(self):
        hand = make_hand(*[(r, "Spades") for r in ("2", "3", "A", "2", "4", "3", "2")])
        self.assertLessEqual(draw.draw_hand(self.surface, hand, (300, 20), max_width=200).width, 200)

    def test_hidden_hole_card(self):
        hand = make_hand(("K", "Hearts"), ("7", "Hearts"), bet=0)
        rect = draw.draw_hand(self.surface, hand, (300, 20), hide_second=True)
        second_card = pygame.Rect(rect.left + CARD_FAN, 20, CARD_WIDTH, CARD_HEIGHT)
        self.assertGreater(count_pixels(self.surface, second_card, CARD_BACK, tolerance=10), 1000)

    def test_highlight(self):
        hand = make_hand(("9", "Clubs"), ("7", "Diamonds"))
        draw.draw_hand(self.surface, hand, (300, 40), highlight=True)
        self.assertGreater(count_pixels(self.surface, self.surface.get_rect(), HIGHLIGHT, tolerance=10), 100)


if __name__ == "__main__":
    unittest.main()
