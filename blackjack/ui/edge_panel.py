import pygame

from blackjack.ui.draw import draw_text, line as draw_line, rect as draw_rect, text_size
from blackjack.ui.panel import draw_panel
from blackjack.ui.settings import (BODY_SIZE, CAPTION_SIZE, GRAY, RED, RESULT_COLORS, SHOE_LEFT, WHITE,
                                   WINDOW_WIDTH)

# Edge / EV (BJ-62): skill apart from luck, on the betting screen between rounds. E (or its toolbar chip)
# turns it on; it's off to start, and hides whenever the count does (C, or a count quiz round), since the
# edge comes from the true count and would give it away. Two parts:
#   Shoe edge panel (right)       the estimated edge on the next round from the true count (Table.shoe_edge),
#                                 as a meter: left of center = house favored, right = player favored
#   Expected column (seat table)  each seat's bet x edge (seat_ev): the dollars it expects to win (+) or
#                                 lose (-) on this bet. Flat bettors barely move; Hi-Lo and KO jump when the
#                                 count is high because they bet more. Before you lock in, yours previews the
#                                 bet in the box and each bot's what it would bet now (Table.preview_bet)

PANEL = pygame.Rect(WINDOW_WIDTH - 16 - 370, 266, 370, 128)     # right side, under the bots' bets
METER = pygame.Rect(PANEL.left + 14, PANEL.top + 80, PANEL.width - 28, 14)
METER_MAX_EDGE = 0.02           # the meter runs from -2% to +2%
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


def draw_edge_panel(surface, table):
    # The shoe edge panel: the edge in big numbers, the true count it comes from, and the meter
    edge = table.shoe_edge()
    area = draw_panel(surface, PANEL, "Shoe edge", "E")
    value = percent(edge)
    draw_text(surface, value, (area.left, area.top), BODY_SIZE + 6, edge_color(edge))
    note = f"from true count {table.counter.true_count(table.shoe):+.1f}"
    draw_text(surface, note, (area.right - text_size(note, CAPTION_SIZE)[0], area.top + 6), CAPTION_SIZE, GRAY)
    draw_centered_bar(surface, METER, edge, METER_MAX_EDGE)
    draw_text(surface, "house", (METER.left, METER.bottom + 6), CAPTION_SIZE, GRAY)
    draw_text(surface, "you", (METER.right - text_size("you", CAPTION_SIZE)[0], METER.bottom + 6), CAPTION_SIZE,
              GRAY)
