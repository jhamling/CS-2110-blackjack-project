import pygame

from blackjack.ui.draw import draw_text, rect as draw_rect, text_size
from blackjack.ui.panel import draw_keycap, keycap_width
from blackjack.ui.settings import (CAPTION_SIZE, CHIP_OFF, FELT_DARK, GOLD, GRAY, WHITE, WINDOW_HEIGHT,
                                   WINDOW_WIDTH)

# The toolbar along the bottom of the betting and table screens: one chip per thing you can turn on and
# off, each showing its key and whether it's on. Clicking a chip does the same as its key. Panels on the
# left ("Show:  [C] Count  [E] Edge  ..."), how the round plays on the right ([F3] Step, [F2] Fast).
#
# A chip is a dict: {"name", "key" (keycap text), "label", "on", "available", "note"}; the app builds the
# list for each screen (App.toolbar_chips). An unavailable chip (e.g. Edge while the count is hidden) is
# drawn dimmed with its note instead of on / off, and clicking it does nothing.

TOOLBAR_TOP = WINDOW_HEIGHT - 38
CHIP_HEIGHT = 30
CHIP_GAP = 10
MARGIN = 16
SHOW_LABEL = "Show:"
RIGHT_GROUP = ("step", "speed")         # chips that sit at the right end


def chip_text(chip):
    # The words after the keycap: 'Count: on', 'Edge: needs the count'
    if not chip["available"]:
        return f"{chip['label']}: {chip['note']}"
    return f"{chip['label']}: {'on' if chip['on'] else 'off'}"


def chip_width(chip):
    # Keycap, a space, the words, and padding both sides
    return 8 + keycap_width(chip["key"]) + 6 + text_size(chip_text(chip), CAPTION_SIZE)[0] + 10


def layout(chips):
    # {name: Rect}: the left group after 'Show:', the right group (RIGHT_GROUP) ending at the right margin
    rects = {}
    x = MARGIN + text_size(SHOW_LABEL, CAPTION_SIZE)[0] + CHIP_GAP
    for chip in chips:
        if chip["name"] not in RIGHT_GROUP:
            width = round(chip_width(chip))
            rects[chip["name"]] = pygame.Rect(x, TOOLBAR_TOP, width, CHIP_HEIGHT)
            x += width + CHIP_GAP
    x = WINDOW_WIDTH - MARGIN
    for chip in reversed(chips):
        if chip["name"] in RIGHT_GROUP:
            width = round(chip_width(chip))
            x -= width
            rects[chip["name"]] = pygame.Rect(x, TOOLBAR_TOP, width, CHIP_HEIGHT)
            x -= CHIP_GAP
    return rects


def clicked_chip(chips, event):
    # The name of the available chip a left click landed on, or None
    if event.type != pygame.MOUSEBUTTONDOWN or getattr(event, "button", 1) != 1:
        return None
    for name, rect in layout(chips).items():
        chip = next(c for c in chips if c["name"] == name)
        if chip["available"] and rect.collidepoint(event.pos):
            return name
    return None


def draw_toolbar(surface, chips):
    # 'Show:' then every chip: on = gold outline and white words, off = gray, unavailable = dimmed
    draw_text(surface, SHOW_LABEL, (MARGIN, TOOLBAR_TOP + 7), CAPTION_SIZE, GRAY)
    rects = layout(chips)
    for chip in chips:
        rect = rects[chip["name"]]
        on = chip["on"] and chip["available"]
        if on:
            draw_rect(surface, FELT_DARK, rect, border_radius=CHIP_HEIGHT // 2)
        draw_rect(surface, GOLD if on else CHIP_OFF, rect, width=2, border_radius=CHIP_HEIGHT // 2)
        draw_keycap(surface, chip["key"], rect.left + 8, rect.top + 4)
        words_left = rect.left + 8 + keycap_width(chip["key"]) + 6
        draw_text(surface, chip_text(chip), (words_left, rect.top + 7), CAPTION_SIZE,
                  WHITE if on else (GRAY if chip["available"] else CHIP_OFF))
