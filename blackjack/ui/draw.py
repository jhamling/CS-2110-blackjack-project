import pygame

import sys

from blackjack.cards.card import Card
from blackjack.constants import RANK_VALUES, SUITS
from blackjack.ui.settings import (CARD_BACK, CARD_BACK_IMAGE, CARD_BACK_TRIM, CARD_BLACK, CARD_EDGE, CARD_FACE,
                                   CARD_FAN, CARD_HEIGHT, CARD_IMAGE_DIR, CARD_RADIUS, CARD_RED, CARD_WIDTH,
                                   FALLBACK_FONTS, FONT_NAME, GRAY, HIGHLIGHT, SMALL_SIZE, WHITE)

# Drawing helpers shared by every screen: text, single cards, fanned hands, and shapes.
# Cards use the images in assets/cards/ (BJ-79); any card whose image is missing is drawn as a shape.
#
# Sharp at any resolution (BJ-81): every screen lays itself out in 1280x720 "canvas units", but the canvas
# is really as big as the window. set_scale() says how many pixels one unit is, and everything here
# (text, cards, rect / line / lines / blit) multiplies positions and sizes by it. Fonts are opened and card
# images resized at the real pixel size, so nothing is stretched afterwards. Screens never use
# pygame.draw directly: they call rect() / line() / lines() here, with canvas units.

SUIT_SYMBOLS = {"Spades": "♠", "Hearts": "♥", "Diamonds": "♦", "Clubs": "♣"}
SUIT_LETTERS = {"Spades": "S", "Hearts": "H", "Diamonds": "D", "Clubs": "C"}
RED_SUITS = ("Hearts", "Diamonds")
# Fonts that usually have the suit symbols: Linux, Windows, Linux (Noto), Mac, older Windows/Office
SYMBOL_FONT_NAMES = ("dejavusans", "segoeuisymbol", "notosanssymbols2", "applesymbols", "arialunicodems")
MISSING_CHAR = ""         # private-use character: no font has a real glyph for it

# Card image files: card_<suit>_<1-13>.png (1 = Ace, 11/12/13 = J/Q/K). The pack spells clubs plural
SUIT_FILE_NAMES = {"Spades": "spade", "Hearts": "heart", "Diamonds": "diamond", "Clubs": "clubs"}
RANK_FILE_NUMBERS = {"A": 1, "J": 11, "Q": 12, "K": 13}
BACK = "back"           # key for the card back in the loaded images

# Drawn cards (when an image is missing): font sizes for the corner rank, corner suit and big middle suit
RANK_SIZE = 26
CORNER_SUIT_SIZE = 22
CENTER_SUIT_SIZE = 42
GLYPH_TEST_COLOR = (0, 0, 0)    # any color works: draws_glyph only compares two renders

_fonts = {}             # pixel size -> pygame Font, so each size is only loaded once
_suit_fonts = {}        # size -> Font that really draws ♠♥♦♣, or None (use S/H/D/C)
_card_sources = {}      # file name (or BACK) -> the image as loaded, full size
_card_images = {}       # file name (or BACK) -> image resized to the card size at the current scale
_scale = 1.0            # pixels per canvas unit (1.0 = a 1280x720 canvas)


def set_scale(scale):
    # Pixels per canvas unit; changing it re-makes the fonts and card images at the new size
    global _scale
    if scale != _scale:
        _scale = scale
        _fonts.clear()
        _suit_fonts.clear()
        _resize_card_images()


def get_scale():
    # Pixels per canvas unit right now
    return _scale


def px(value):
    # Canvas units -> pixels (rounded)
    return round(value * _scale)


def px_point(point):
    # (x, y) in canvas units -> pixels
    return (px(point[0]), px(point[1]))


def px_rect(rect):
    # A rect in canvas units -> pixels. Edges are rounded (not the size), so touching rects stay touching
    rect = pygame.Rect(rect)
    left, top = px(rect.left), px(rect.top)
    return pygame.Rect(left, top, px(rect.right) - left, px(rect.bottom) - top)


def unit_rect(rect):
    # A rect in pixels -> canvas units (what draw_text / draw_hand return)
    s = _scale
    return pygame.Rect(round(rect.left / s), round(rect.top / s), round(rect.width / s), round(rect.height / s))


def thickness(width):
    # A line width in canvas units -> pixels, never thinner than 1
    return max(1, px(width)) if width else 0


def rect(surface, color, area, width=0, border_radius=0):
    # pygame.draw.rect in canvas units (width 0 = filled)
    pygame.draw.rect(surface, color, px_rect(area), thickness(width), px(border_radius) if border_radius else -1)


def line(surface, color, start, end, width=1):
    # pygame.draw.line in canvas units
    pygame.draw.line(surface, color, px_point(start), px_point(end), thickness(width))


def lines(surface, color, closed, points, width=1):
    # pygame.draw.lines in canvas units
    pygame.draw.lines(surface, color, closed, [px_point(p) for p in points], thickness(width))


def polygon(surface, color, points, width=0):
    # pygame.draw.polygon in canvas units (width 0 = filled)
    pygame.draw.polygon(surface, color, [px_point(p) for p in points], thickness(width))


def blit(surface, image, topleft):
    # Draws an image (already at pixel size) with its top-left corner at topleft, in canvas units
    surface.blit(image, px_point(topleft))


def new_surface(size):
    # A see-through surface for size (canvas units) at the current scale, to draw on with these helpers
    return pygame.Surface(px_point(size), pygame.SRCALPHA)


def get_font(size):
    # FONT_NAME at this size (canvas units), opened at the real pixel size for the current scale.
    # If that font file is missing or broken, falls back to a system font (SysFont), and if even that
    # fails, to pygame's built-in font, so text always draws (BJ-34)
    pixels = max(1, px(size))
    if pixels not in _fonts:
        try:
            _fonts[pixels] = pygame.font.Font(FONT_NAME, pixels)
        except (pygame.error, FileNotFoundError, OSError):
            try:
                _fonts[pixels] = pygame.font.SysFont(FALLBACK_FONTS, pixels)
            except (pygame.error, OSError):
                _fonts[pixels] = pygame.font.Font(None, pixels)
    return _fonts[pixels]


def text_size(text, size, font=None):
    # (width, height) of text at this size, in canvas units
    width, height = (font or get_font(size)).size(text)
    return width / _scale, height / _scale


def line_height(size):
    # Distance between lines of text at this size, in canvas units
    return get_font(size).get_linesize() / _scale


def reset_caches():
    # Forget loaded fonts and card images and go back to scale 1; call after pygame.init(), since they
    # don't survive pygame.quit()
    global _scale
    _scale = 1.0
    _fonts.clear()
    _suit_fonts.clear()
    _card_sources.clear()
    _card_images.clear()


def card_image_name(card):
    # Card("K", "Hearts") -> "card_heart_13.png", Card("A", "Clubs") -> "card_clubs_1.png"
    number = RANK_FILE_NUMBERS.get(card.rank, card.rank)
    return f"card_{SUIT_FILE_NAMES[card.suit]}_{number}.png"


def _resize_card_images():
    # Every loaded card image at the card size for the current scale
    size = (px(CARD_WIDTH), px(CARD_HEIGHT))
    _card_images.clear()
    for key, image in _card_sources.items():
        _card_images[key] = pygame.transform.smoothscale(image, size)


def load_card_images(folder=CARD_IMAGE_DIR):
    # Loads all 52 card faces + the back once, resized to the card size. A missing or broken file is
    # skipped (that card is drawn as a shape instead); returns how many images loaded
    _card_sources.clear()
    wanted = {card_image_name(Card(rank, suit)): card_image_name(Card(rank, suit))
              for suit in SUITS for rank in RANK_VALUES}
    wanted[BACK] = CARD_BACK_IMAGE
    missing = []
    for key, file_name in wanted.items():
        try:
            image = pygame.image.load(str(folder / file_name))
        except (pygame.error, FileNotFoundError):
            missing.append(file_name)
            continue
        if pygame.display.get_surface() is not None:
            image = image.convert_alpha()                   # faster to draw once the window exists
        _card_sources[key] = image
    _resize_card_images()
    if missing:
        print(f"Card images: {len(missing)} of {len(wanted)} missing or unreadable in {folder}; "
              f"drawing those cards instead (e.g. {missing[0]})", file=sys.stderr)
    return len(_card_images)


def card_image(card, face_up=True):
    # The loaded image for this card (or the back), or None if it isn't loaded
    return _card_images.get(card_image_name(card) if face_up else BACK)


def draw_text(surface, text, pos, size, color, center=False, font=None):
    # Draws one line of text; pos is its top-left corner, or its middle if center=True (canvas units).
    # Returns its rect in canvas units. font: a specific Font (at pixel size) instead of the default one
    image = (font or get_font(size)).render(text, True, color)
    placed = image.get_rect(center=px_point(pos)) if center else image.get_rect(topleft=px_point(pos))
    surface.blit(image, placed)
    return unit_rect(placed)


def wrap_text(text, size, width):
    # Splits text into lines that each fit in width (canvas units) at this font size
    result, current = [], ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if current and text_size(candidate, size)[0] > width:
            result.append(current)
            current = word
        else:
            current = candidate
    if current:
        result.append(current)
    return result


def draw_paragraph(surface, text, pos, size, color, width, center=False):
    # Draws wrapped text starting at pos (top-left, or top-middle if center=True); returns the y below it
    x, y = pos
    step = line_height(size)
    for text_line in wrap_text(text, size, width):
        if center:
            draw_text(surface, text_line, (x, y + step / 2), size, color, center=True)
        else:
            draw_text(surface, text_line, (x, y), size, color)
        y += step
    return round(y)


def draws_glyph(font, char):
    # True if the font really draws char. A missing glyph renders as the same "box" as a character
    # no font has, so compare the pixels (asking the font's metrics isn't reliable: it said yes for boxes)
    real, missing = font.render(char, True, GLYPH_TEST_COLOR), font.render(MISSING_CHAR, True, GLYPH_TEST_COLOR)
    return real.get_size() != missing.get_size() or \
        pygame.image.tobytes(real, "RGBA") != pygame.image.tobytes(missing, "RGBA")


def suit_font(size):
    # The first font that draws all four suit symbols: the default font, then common system fonts.
    # None if none of them can (then cards use S / H / D / C)
    if size not in _suit_fonts:
        candidates = [get_font(size)]
        for name in SYMBOL_FONT_NAMES:
            path = pygame.font.match_font(name)
            if path:
                try:
                    candidates.append(pygame.font.Font(path, max(1, px(size))))
                except (pygame.error, OSError):         # unreadable font file: skip it
                    continue
        _suit_fonts[size] = next((f for f in candidates if all(draws_glyph(f, s) for s in SUIT_SYMBOLS.values())),
                                 None)
    return _suit_fonts[size]


def suit_symbol(suit, size):
    # (text, font) for drawing a suit: ("♠", a font that has it), or ("S", default font) as the fallback
    font = suit_font(size)
    if font is None:
        return SUIT_LETTERS[suit], get_font(size)
    return SUIT_SYMBOLS[suit], font


def suit_color(suit):
    # Red for hearts and diamonds, black for spades and clubs
    return CARD_RED if suit in RED_SUITS else CARD_BLACK


def draw_card(surface, card, pos, face_up=True):
    # One card with its top-left corner at pos, or the card back when face down (the dealer's hole card).
    # Uses the card's image when it's loaded; otherwise draws it: rank + suit in the corner and a big
    # suit in the middle. Returns the card's rect
    card_rect = pygame.Rect(pos, (CARD_WIDTH, CARD_HEIGHT))
    image = card_image(card, face_up)
    if image is not None:
        blit(surface, image, card_rect.topleft)
        return card_rect
    if not face_up:
        rect(surface, CARD_BACK, card_rect, border_radius=CARD_RADIUS)
        inner = card_rect.inflate(-12, -12)
        rect(surface, CARD_BACK_TRIM, inner, width=2, border_radius=CARD_RADIUS - 2)
        for x in range(inner.left + 8, inner.right, 12):           # simple stripe pattern
            line(surface, CARD_BACK_TRIM, (x, inner.top + 6), (x, inner.bottom - 6), 1)
        rect(surface, CARD_EDGE, card_rect, width=1, border_radius=CARD_RADIUS)
        return card_rect

    rect(surface, CARD_FACE, card_rect, border_radius=CARD_RADIUS)
    rect(surface, CARD_EDGE, card_rect, width=1, border_radius=CARD_RADIUS)
    color = suit_color(card.suit)
    draw_text(surface, card.rank, (card_rect.left + 7, card_rect.top + 5), RANK_SIZE, color)
    corner_suit, corner_font = suit_symbol(card.suit, CORNER_SUIT_SIZE)
    draw_text(surface, corner_suit, (card_rect.left + 8, card_rect.top + 30), CORNER_SUIT_SIZE, color,
              font=corner_font)
    big_suit, big_font = suit_symbol(card.suit, CENTER_SUIT_SIZE)
    draw_text(surface, big_suit, (card_rect.centerx + 4, card_rect.centery + 14), CENTER_SUIT_SIZE, color,
              center=True, font=big_font)
    return card_rect


def hand_width(count, fan=CARD_FAN):
    # Width of `count` fanned cards, each `fan` pixels right of the one before
    return CARD_WIDTH + max(count - 1, 0) * fan


def draw_hand(surface, hand, pos, hide_second=False, max_width=None, highlight=False):
    # A hand as fanned cards, centered on pos = (middle x, top y), with "total · $bet" underneath.
    #   hide_second: dealer's hole card stays face down and the total shows "?"
    #   max_width:   squeeze the fan so the hand fits (split hands side by side)
    #   highlight:   outline the hand being played
    # Returns the rect around the cards and the text
    count = len(hand.cards)
    fan = CARD_FAN
    if max_width is not None and count > 1 and hand_width(count) > max_width:
        fan = max((max_width - CARD_WIDTH) // (count - 1), 10)
    width = hand_width(count, fan)
    left, top = pos[0] - width // 2, pos[1]

    for i, card in enumerate(hand.cards):
        draw_card(surface, card, (left + i * fan, top), face_up=not (hide_second and i == 1))
    cards_rect = pygame.Rect(left, top, width, CARD_HEIGHT)
    if highlight:
        rect(surface, HIGHLIGHT, cards_rect.inflate(10, 10), width=3, border_radius=CARD_RADIUS + 4)

    if count == 0:
        total = ""
    elif hide_second and count >= 2:
        total = "?"
    else:
        total = f"{'soft ' if hand.is_soft() else ''}{hand.get_value()}"
    label = f"{total} · ${hand.bet:,}" if hand.bet else total
    text_rect = draw_text(surface, label, (pos[0], cards_rect.bottom + 16), SMALL_SIZE,
                          WHITE if not hide_second else GRAY, center=True)
    return cards_rect.union(text_rect)
