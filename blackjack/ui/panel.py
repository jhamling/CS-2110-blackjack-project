import pygame

from blackjack.ui.draw import draw_text, rect as draw_rect, text_size
from blackjack.ui.settings import (CAPTION_SIZE, FELT_DARK, GOLD, HEADING_SIZE, KEYCAP, PANEL_PADDING, PANEL_RADIUS,
                                   PANEL_TITLE_HEIGHT, WHITE)

# One look for every info panel (count, edge, bot view, bot log, the bots' bets): a dark rounded box, a
# gold title top left, and top right the key that shows / hides it, drawn as a keycap. Content goes in
# content_rect(panel): under the title, inside the padding.

KEYCAP_HEIGHT = 22
KEYCAP_PADDING = 7              # space either side of the key's name inside the cap


def keycap_width(key, size=CAPTION_SIZE):
    # How wide a keycap for this key's name is
    return max(text_size(key, size)[0] + 2 * KEYCAP_PADDING, KEYCAP_HEIGHT)


def draw_keycap(surface, key, left, top, size=CAPTION_SIZE):
    # The name of a key ('C', 'F2') in a small rounded box, like a key on a keyboard; returns its width
    width = keycap_width(key, size)
    cap = pygame.Rect(left, top, round(width), KEYCAP_HEIGHT)
    draw_rect(surface, KEYCAP, cap, border_radius=5)
    draw_text(surface, key, cap.center, size, WHITE, center=True)
    return width


def content_rect(panel):
    # The part of a panel under its title and inside the padding
    return pygame.Rect(panel.left + PANEL_PADDING, panel.top + PANEL_TITLE_HEIGHT,
                       panel.width - 2 * PANEL_PADDING, panel.height - PANEL_TITLE_HEIGHT - PANEL_PADDING // 2)


def draw_panel(surface, panel, title, key=None):
    # The box, its title and (if it has one) the key that toggles it; returns the content rect
    draw_rect(surface, FELT_DARK, panel, border_radius=PANEL_RADIUS)
    draw_text(surface, title, (panel.left + PANEL_PADDING, panel.top + 9), HEADING_SIZE, GOLD)
    if key is not None:
        draw_keycap(surface, key, panel.right - PANEL_PADDING - keycap_width(key), panel.top + 10)
    return content_rect(panel)
