import pygame

from blackjack.ui.draw import draw_text, line as draw_line, rect as draw_rect
from blackjack.ui.settings import (FELT_DARK, GOLD, GRAY, RED, SHOE_DEALT, SHOE_LEFT, SMALL_SIZE, TEXT_SIZE,
                                   WHITE)

# Count panel (BJ-30): the Hi-Lo running count, true count and decks left, plus a shoe bar showing how
# close the cut card is. Drawn top left on the betting and table screens. It reads the table's shared
# Counter every frame, and the table counts each card as it turns face up, so the numbers change card by
# card (the dealer's hole card only when it flips). C shows / hides it (App.show_count): hidden, you
# practice keeping the count yourself.

PANEL = pygame.Rect(16, 8, 370, 196)            # left of the dealer panel (table_view.DEALER_PANEL)
HIDDEN_PANEL = pygame.Rect(PANEL.left, PANEL.top, PANEL.width, 64)
PANEL_RADIUS = 12
PADDING = 16
BAR_HEIGHT = 16
CUT_MARK_OVERHANG = 5           # the cut card line sticks out this far above and below the bar
VALUE_SIZE = 40


def count_stats(table):
    # Everything the panel shows, as plain numbers:
    #   running, true_count, decks_left  the count, as the bots see it
    #   dealt, total                     cards dealt since the shuffle / cards in the shoe at the shuffle
    #   cut                              where the cut card sits (cards dealt when it comes out)
    #   to_cut                           cards left before the cut card (0 once it's out)
    shoe = table.shoe
    return {
        "running": table.counter.running_count,
        "true_count": table.counter.trueCount(shoe),
        "decks_left": shoe.decks_left(),
        "dealt": shoe.dealt,
        "total": shoe.cards_left() + shoe.dealt,
        "cut": shoe.cut_position,
        "to_cut": max(shoe.cut_position - shoe.dealt, 0),
    }


def cut_text(stats):
    # How close the cut card is, e.g. '40 cards to the cut card'
    if stats["to_cut"] == 0:
        return "Cut card is out: reshuffle after this round"
    return f"{stats['to_cut']} card{'s' if stats['to_cut'] != 1 else ''} to the cut card"


def bar_rect(panel=PANEL):
    # Where the shoe bar goes inside the panel
    return pygame.Rect(panel.left + PADDING, panel.top + 132, panel.width - 2 * PADDING, BAR_HEIGHT)


def draw_shoe_bar(surface, rect, stats):
    # Dealt part on the left, what's left on the right, and a red line where the cut card is
    total = max(stats["total"], 1)
    draw_rect(surface, SHOE_LEFT, rect, border_radius=BAR_HEIGHT // 2)
    dealt = rect.copy()
    dealt.width = round(rect.width * min(stats["dealt"] / total, 1))
    if dealt.width > 0:
        draw_rect(surface, SHOE_DEALT, dealt, border_radius=BAR_HEIGHT // 2)
    cut_x = rect.left + round(rect.width * min(stats["cut"] / total, 1))
    draw_line(surface, RED, (cut_x, rect.top - CUT_MARK_OVERHANG), (cut_x, rect.bottom + CUT_MARK_OVERHANG),
                     3)


def draw_count_panel(surface, table, visible=True, quiz=False):
    # The full panel, or the small 'Count hidden' panel when visible is False. quiz=True is a count quiz
    # round (BJ-46): the count is hidden whatever `visible` says, and C can't bring it back
    if quiz:
        draw_rect(surface, FELT_DARK, HIDDEN_PANEL, border_radius=PANEL_RADIUS)
        draw_text(surface, "Count quiz round", (HIDDEN_PANEL.left + PADDING, HIDDEN_PANEL.top + 10), TEXT_SIZE, GOLD)
        draw_text(surface, "Keep the count: you'll be asked for it",
                  (HIDDEN_PANEL.left + PADDING, HIDDEN_PANEL.top + 38), SMALL_SIZE, GRAY)
        return
    if not visible:
        draw_rect(surface, FELT_DARK, HIDDEN_PANEL, border_radius=PANEL_RADIUS)
        draw_text(surface, "Count hidden", (HIDDEN_PANEL.left + PADDING, HIDDEN_PANEL.top + 10), TEXT_SIZE, GOLD)
        draw_text(surface, "C: show · practice counting yourself",
                  (HIDDEN_PANEL.left + PADDING, HIDDEN_PANEL.top + 38), SMALL_SIZE, GRAY)
        return

    stats = count_stats(table)
    draw_rect(surface, FELT_DARK, PANEL, border_radius=PANEL_RADIUS)
    draw_text(surface, "Hi-Lo count", (PANEL.left + PADDING, PANEL.top + 12), TEXT_SIZE, GOLD)
    draw_text(surface, "C: hide", (PANEL.right - PADDING - 60, PANEL.top + 16), SMALL_SIZE, GRAY)

    columns = (("Running", f"{stats['running']:+}"), ("True", f"{stats['true_count']:+.1f}"),
               ("Decks left", f"{stats['decks_left']:.1f}"))
    column_width = (PANEL.width - 2 * PADDING) // len(columns)
    for i, (label, value) in enumerate(columns):
        x = PANEL.left + PADDING + i * column_width + column_width // 2
        draw_text(surface, label, (x, PANEL.top + 62), SMALL_SIZE, GRAY, center=True)
        draw_text(surface, value, (x, PANEL.top + 94), VALUE_SIZE, WHITE, center=True)

    draw_shoe_bar(surface, bar_rect(), stats)
    draw_text(surface, cut_text(stats), (PANEL.centerx, PANEL.top + 174), SMALL_SIZE,
              RED if stats["to_cut"] == 0 else GRAY, center=True)
