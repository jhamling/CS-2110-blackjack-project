import pygame

from blackjack.ui.draw import draw_text, line as draw_line, rect as draw_rect, text_size
from blackjack.ui.settings import (FELT_DARK, GOLD, GRAY, RED, RESULT_COLORS, SHOE_LEFT, SMALL_SIZE, TEXT_SIZE,
                                   WHITE, WINDOW_WIDTH)

# Edge / EV panel (BJ-62): skill apart from luck. Drawn top right on the betting screen, between rounds.
#   Shoe edge    a meter for the estimated edge on the next round from the true count (Table.shoe_edge):
#                left of center = house favored, right = player favored
#   One bar per seat: this round's bet x edge, the dollars it expects to win (+) or lose (-) on the bet.
#                Flat bettors barely move; Hi-Lo and KO jump when the count is high because they bet more.
#                Before you lock in, yours previews the bet in the box and each bot's what it would bet
#                at this count (Table.preview_bet); after, what was actually placed
# The edge comes from the true count, so the panel hides whenever the count does (C, or a count quiz round).

PANEL = pygame.Rect(WINDOW_WIDTH - 16 - 320, 8, 320, 330)
HIDDEN_PANEL = pygame.Rect(PANEL.left, PANEL.top, PANEL.width, 64)
PANEL_RADIUS = 12
PADDING = 16
METER = pygame.Rect(PANEL.left + PADDING, PANEL.top + 84, PANEL.width - 2 * PADDING, 14)
METER_MAX_EDGE = 0.02           # the meter (and each seat's bar) runs from -2% to +2%
SEATS_TOP = PANEL.top + 172     # one row per seat under the meter
SEAT_ROW = 30
NAME_WIDTH = 92                 # seat name column; the bar starts after it
SEAT_BAR_WIDTH = 120
BAR_HEIGHT = 12
ZERO_MARK = 4                   # the zero line sticks out this far above and below a bar


def percent(edge):
    # +0.45% / -0.30%
    return f"{edge * 100:+.2f}%"


def ev_text(ev):
    # +$0.12 / -$0.05 / $0.00
    sign = "+" if ev > 0.005 else "-" if ev < -0.005 else ""
    return f"{sign}${abs(ev):,.2f}"


def edge_color(value):
    # Green when the player is favored, red when the house is, gray at zero
    return RESULT_COLORS["WIN"] if value > 0 else RED if value < 0 else GRAY


def bar_fill(rect, value, scale):
    # The filled part of a centered bar: from the middle toward the value, value / scale of a half,
    # clamped to the bar. None when there's nothing to fill
    half = rect.width / 2
    width = round(min(abs(value) / scale, 1) * half) if scale > 0 else 0
    if width == 0:
        return None
    left = rect.centerx if value > 0 else rect.centerx - width
    return pygame.Rect(left, rect.top, width, rect.height)


def draw_centered_bar(surface, rect, value, scale):
    # Background, the fill from the middle, and a white zero line
    draw_rect(surface, SHOE_LEFT, rect, border_radius=rect.height // 2)
    fill = bar_fill(rect, value, scale)
    if fill is not None:
        draw_rect(surface, edge_color(value), fill, border_radius=rect.height // 2)
    draw_line(surface, WHITE, (rect.centerx, rect.top - ZERO_MARK), (rect.centerx, rect.bottom + ZERO_MARK), 2)


def seat_ev(table, player, preview_bet=None):
    # This round's bet x edge for a seat: what it placed (Player.round_ev) once bets are in. Before that,
    # the bet it would place x the edge it would get: a bot's from Table.preview_bet, yours from
    # preview_bet (the bet box). None if there's nothing to show yet (no valid bet in your box)
    if player.hands:
        return player.round_ev
    if player.is_bot:
        preview_bet = table.preview_bet(player)
    if preview_bet:
        return preview_bet * (table.shoe_edge() + player.play_edge)
    return None


def draw_edge_panel(surface, table, visible=True, preview_bet=None):
    # The panel (or a small 'hidden' one when the count is hidden). preview_bet = the amount in your bet box
    if not visible:
        draw_rect(surface, FELT_DARK, HIDDEN_PANEL, border_radius=PANEL_RADIUS)
        draw_text(surface, "Edge hidden", (HIDDEN_PANEL.left + PADDING, HIDDEN_PANEL.top + 10), TEXT_SIZE, GOLD)
        draw_text(surface, "It would give the count away",
                  (HIDDEN_PANEL.left + PADDING, HIDDEN_PANEL.top + 38), SMALL_SIZE, GRAY)
        return

    edge = table.shoe_edge()
    true_count = table.counter.trueCount(table.shoe)
    draw_rect(surface, FELT_DARK, PANEL, border_radius=PANEL_RADIUS)
    draw_text(surface, "Shoe edge", (PANEL.left + PADDING, PANEL.top + 12), TEXT_SIZE, GOLD)
    value = percent(edge)
    draw_text(surface, value, (PANEL.right - PADDING - text_size(value, TEXT_SIZE)[0], PANEL.top + 12), TEXT_SIZE,
              edge_color(edge))
    draw_text(surface, f"from true count {true_count:+.1f}", (PANEL.left + PADDING, PANEL.top + 46), SMALL_SIZE, GRAY)
    draw_centered_bar(surface, METER, edge, METER_MAX_EDGE)
    draw_text(surface, "house", (METER.left, METER.bottom + 6), SMALL_SIZE, GRAY)
    draw_text(surface, "you", (METER.right - text_size("you", SMALL_SIZE)[0], METER.bottom + 6), SMALL_SIZE, GRAY)

    # Each seat's bet x edge; the bars' ends are the table max bet at a 2% edge, so a flat minimum bet
    # barely moves its bar and a counter's big bet on a high count fills it
    scale = table.max_bet * METER_MAX_EDGE
    draw_text(surface, "Bet × edge this round", (PANEL.left + PADDING, SEATS_TOP - 30), SMALL_SIZE, GOLD)
    for row, player in enumerate(table.players):
        y = SEATS_TOP + row * SEAT_ROW
        draw_text(surface, player.name[:9], (PANEL.left + PADDING, y), SMALL_SIZE, GOLD if row == 0 else WHITE)
        bar = pygame.Rect(PANEL.left + PADDING + NAME_WIDTH, y + 4, SEAT_BAR_WIDTH, BAR_HEIGHT)
        ev = seat_ev(table, player, preview_bet if row == 0 else None)
        draw_centered_bar(surface, bar, ev or 0, scale)
        text, color = (ev_text(ev), edge_color(ev)) if ev is not None else ("?", GRAY)
        draw_text(surface, text, (PANEL.right - PADDING - text_size(text, SMALL_SIZE)[0], y), SMALL_SIZE, color)
