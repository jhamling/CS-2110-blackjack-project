import pygame

import sys

from blackjack.cards.card import Card
from blackjack.constants import RANK_VALUES, SUITS
from blackjack.ui.settings import (CARD_BACK, CARD_BACK_IMAGE, CARD_BACK_TRIM, CARD_BLACK, CARD_EDGE, CARD_FACE,
                                   CARD_FAN, CARD_HEIGHT, CARD_IMAGE_DIR, CARD_RADIUS, CARD_RED, CARD_WIDTH,
                                   FALLBACK_FONTS, FONT_NAME, GRAY, HIGHLIGHT, SMALL_SIZE, WHITE)

# Drawing helpers shared by every screen: text, single cards, and fanned hands.
# Cards use the images in assets/cards/ (BJ-79); any card whose image is missing is drawn as a shape.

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

_fonts = {}             # size -> pygame Font, so each size is only loaded once
_suit_fonts = {}        # size -> Font that really draws ♠♥♦♣, or None (use S/H/D/C)
_card_images = {}       # file name (or BACK) -> image scaled to the card size; filled by load_card_images()


def get_font(size):
    # FONT_NAME at this size. If that font file is missing or broken, falls back to a system font
    # (SysFont), and if even that fails, to pygame's built-in font, so text always draws (BJ-34)
    if size not in _fonts:
        try:
            _fonts[size] = pygame.font.Font(FONT_NAME, size)
        except (pygame.error, FileNotFoundError, OSError):
            try:
                _fonts[size] = pygame.font.SysFont(FALLBACK_FONTS, size)
            except (pygame.error, OSError):
                _fonts[size] = pygame.font.Font(None, size)
    return _fonts[size]


def reset_caches():
    # Forget loaded fonts and card images; call after pygame.init(), since they don't survive pygame.quit()
    _fonts.clear()
    _suit_fonts.clear()
    _card_images.clear()


def card_image_name(card):
    # Card("K", "Hearts") -> "card_heart_13.png", Card("A", "Clubs") -> "card_clubs_1.png"
    number = RANK_FILE_NUMBERS.get(card.rank, card.rank)
    return f"card_{SUIT_FILE_NAMES[card.suit]}_{number}.png"


def load_card_images(folder=CARD_IMAGE_DIR):
    # Loads all 52 card faces + the back once, scaled to the card size. A missing or broken file is
    # skipped (that card is drawn as a shape instead); returns how many images loaded
    _card_images.clear()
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
        _card_images[key] = pygame.transform.smoothscale(image, (CARD_WIDTH, CARD_HEIGHT))
    if missing:
        print(f"Card images: {len(missing)} of {len(wanted)} missing or unreadable in {folder}; "
              f"drawing those cards instead (e.g. {missing[0]})", file=sys.stderr)
    return len(_card_images)


def card_image(card, face_up=True):
    # The loaded image for this card (or the back), or None if it isn't loaded
    return _card_images.get(card_image_name(card) if face_up else BACK)


def draw_text(surface, text, pos, size, color, center=False, font=None):
    # Draws one line of text; pos is its top-left corner, or its middle if center=True. Returns its rect.
    # font: a specific Font to use instead of the default one at this size
    image = (font or get_font(size)).render(text, True, color)
    rect = image.get_rect(center=pos) if center else image.get_rect(topleft=pos)
    surface.blit(image, rect)
    return rect


def wrap_text(text, size, width):
    # Splits text into lines that each fit in width pixels at this font size
    font = get_font(size)
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and font.size(candidate)[0] > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines


def draw_paragraph(surface, text, pos, size, color, width, center=False):
    # Draws wrapped text starting at pos (top-left, or top-middle if center=True); returns the y below it
    x, y = pos
    line_height = get_font(size).get_linesize()
    for line in wrap_text(text, size, width):
        if center:
            draw_text(surface, line, (x, y + line_height // 2), size, color, center=True)
        else:
            draw_text(surface, line, (x, y), size, color)
        y += line_height
    return y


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
                    candidates.append(pygame.font.Font(path, size))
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
    rect = pygame.Rect(pos, (CARD_WIDTH, CARD_HEIGHT))
    image = card_image(card, face_up)
    if image is not None:
        surface.blit(image, rect)
        return rect
    if not face_up:
        pygame.draw.rect(surface, CARD_BACK, rect, border_radius=CARD_RADIUS)
        inner = rect.inflate(-12, -12)
        pygame.draw.rect(surface, CARD_BACK_TRIM, inner, width=2, border_radius=CARD_RADIUS - 2)
        for x in range(inner.left + 8, inner.right, 12):           # simple stripe pattern
            pygame.draw.line(surface, CARD_BACK_TRIM, (x, inner.top + 6), (x, inner.bottom - 6), 1)
        pygame.draw.rect(surface, CARD_EDGE, rect, width=1, border_radius=CARD_RADIUS)
        return rect

    pygame.draw.rect(surface, CARD_FACE, rect, border_radius=CARD_RADIUS)
    pygame.draw.rect(surface, CARD_EDGE, rect, width=1, border_radius=CARD_RADIUS)
    color = suit_color(card.suit)
    draw_text(surface, card.rank, (rect.left + 7, rect.top + 5), RANK_SIZE, color)
    corner_suit, corner_font = suit_symbol(card.suit, CORNER_SUIT_SIZE)
    draw_text(surface, corner_suit, (rect.left + 8, rect.top + 30), CORNER_SUIT_SIZE, color, font=corner_font)
    big_suit, big_font = suit_symbol(card.suit, CENTER_SUIT_SIZE)
    draw_text(surface, big_suit, (rect.centerx + 4, rect.centery + 14), CENTER_SUIT_SIZE, color, center=True,
              font=big_font)
    return rect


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
        pygame.draw.rect(surface, HIGHLIGHT, cards_rect.inflate(10, 10), width=3, border_radius=CARD_RADIUS + 4)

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
