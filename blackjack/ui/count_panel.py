import pygame

from blackjack.ui.draw import draw_text, line as draw_line, rect as draw_rect
from blackjack.ui.panel import draw_panel
from blackjack.ui.settings import GRAY, RED, SHOE_DEALT, SHOE_LEFT, SMALL_SIZE, WHITE

# Count panel (BJ-30): the Hi-Lo running count, true count and decks left, plus a shoe bar showing how
# close the cut card is. Drawn top left on the betting and table screens. It reads the table's shared
# Counter every frame, and the table counts each card as it turns face up, so the numbers change card by
# card (the dealer's hole card only when it flips). C (or its toolbar chip) shows / hides it: hidden, you
# practice keeping the count yourself.

# Left of the dealer panel (table_view.DEALER_PANEL); the same size as the bot view on the right
# (decision_log.PANEL), so the two top corners match
PANEL = pygame.Rect(16, 8, 370, 248)
HIDDEN_PANEL = pygame.Rect(PANEL.left, PANEL.top, PANEL.width, 64)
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
        "true_count": table.counter.true_count(shoe),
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
    return pygame.Rect(panel.left + PADDING, panel.top + 162, panel.width - 2 * PADDING, BAR_HEIGHT)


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
    # The panel, or nothing when visible is False (the toolbar shows it's off). quiz=True is a count quiz
    # round (BJ-46): the count is hidden whatever `visible` says, and a small panel says why
    if quiz:
        draw_panel(surface, HIDDEN_PANEL, "Count quiz round")
        draw_text(surface, "Keep the count: you'll be asked for it",
                  (HIDDEN_PANEL.left + PADDING, HIDDEN_PANEL.top + 38), SMALL_SIZE, GRAY)
        return
    if not visible:
        return

    stats = count_stats(table)
    draw_panel(surface, PANEL, "Hi-Lo count", "C")

    columns = (("Running", f"{stats['running']:+}"), ("True", f"{stats['true_count']:+.1f}"),
               ("Decks left", f"{stats['decks_left']:.1f}"))
    column_width = (PANEL.width - 2 * PADDING) // len(columns)
    for i, (label, value) in enumerate(columns):
        x = PANEL.left + PADDING + i * column_width + column_width // 2
        draw_text(surface, label, (x, PANEL.top + 72), SMALL_SIZE, GRAY, center=True)
        draw_text(surface, value, (x, PANEL.top + 108), VALUE_SIZE, WHITE, center=True)

    draw_shoe_bar(surface, bar_rect(), stats)
    draw_text(surface, cut_text(stats), (PANEL.centerx, PANEL.top + 208), SMALL_SIZE,
              RED if stats["to_cut"] == 0 else GRAY, center=True)
