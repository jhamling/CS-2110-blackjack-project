import pygame

from blackjack.ui.settings import (CARD_BACK, CARD_BACK_TRIM, CARD_BLACK, CARD_EDGE, CARD_FACE, CARD_FAN,
                                   CARD_HEIGHT, CARD_RADIUS, CARD_RED, CARD_WIDTH, FONT_NAME, GRAY, HIGHLIGHT,
                                   SMALL_SIZE, WHITE)

# Drawing helpers shared by every screen: text, single cards, and fanned hands.
# Cards are drawn shapes for now; BJ-79 swaps in images inside draw_card() only.

SUIT_SYMBOLS = {"Spades": "♠", "Hearts": "♥", "Diamonds": "♦", "Clubs": "♣"}
SUIT_LETTERS = {"Spades": "S", "Hearts": "H", "Diamonds": "D", "Clubs": "C"}
RED_SUITS = ("Hearts", "Diamonds")
# Fonts that usually have the suit symbols: Linux, Windows, Linux (Noto), Mac, older Windows/Office
SYMBOL_FONT_NAMES = ("dejavusans", "segoeuisymbol", "notosanssymbols2", "applesymbols", "arialunicodems")
MISSING_CHAR = ""         # private-use character: no font has a real glyph for it

_fonts = {}             # size -> pygame Font, so each size is only loaded once
_suit_fonts = {}        # size -> Font that really draws ♠♥♦♣, or None (use S/H/D/C)


def get_font(size):
    if size not in _fonts:
        _fonts[size] = pygame.font.Font(FONT_NAME, size)
    return _fonts[size]


def reset_fonts():
    # Forget loaded fonts; call after pygame.init() since fonts don't survive pygame.quit()
    _fonts.clear()
    _suit_fonts.clear()


def draw_text(surface, text, pos, size, color, center=False, font=None):
    # Draws one line of text; pos is its top-left corner, or its middle if center=True. Returns its rect.
    # font: a specific Font to use instead of the default one at this size
    image = (font or get_font(size)).render(text, True, color)
    rect = image.get_rect(center=pos) if center else image.get_rect(topleft=pos)
    surface.blit(image, rect)
    return rect


def draws_glyph(font, char):
    # True if the font really draws char. A missing glyph renders as the same "box" as a character
    # no font has, so compare the pixels (asking the font's metrics isn't reliable: it said yes for boxes)
    real, missing = font.render(char, True, (0, 0, 0)), font.render(MISSING_CHAR, True, (0, 0, 0))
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
    return CARD_RED if suit in RED_SUITS else CARD_BLACK


def draw_card(surface, card, pos, face_up=True):
    # One card with its top-left corner at pos: rank + suit in the corner and a big suit in the middle,
    # or the card back when face down (the dealer's hole card). Returns the card's rect
    rect = pygame.Rect(pos, (CARD_WIDTH, CARD_HEIGHT))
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
    draw_text(surface, card.rank, (rect.left + 7, rect.top + 5), 26, color)
    corner_suit, corner_font = suit_symbol(card.suit, 22)
    draw_text(surface, corner_suit, (rect.left + 8, rect.top + 30), 22, color, font=corner_font)
    big_suit, big_font = suit_symbol(card.suit, 42)
    draw_text(surface, big_suit, (rect.centerx + 4, rect.centery + 14), 42, color, center=True, font=big_font)
    return rect


def hand_width(count, fan=CARD_FAN):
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
