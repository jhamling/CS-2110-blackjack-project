import pygame

from blackjack.constants import (BOT_STANDS_ON, DOUBLE, HI_LO_VALUES, HIT, KO_BIG_BET_UNITS, KO_VALUES, MAX_BET,
                                 MIN_BET, RAMP_MAX_UNITS, RAMP_START_TC, SPLIT, STAND, SURRENDER)
from blackjack.counting.ko import initial_running_count, key_count
from blackjack.players.hilo_bot import ramp_start
from blackjack.players.strategy_chart import CHARTS, HI_LO_DEVIATIONS, HI_LO_INSURANCE, HI_LO_SURRENDER
from blackjack.ui.decision_view import ACTION_COLORS, ACTION_LETTERS, cell, row_label, up_label
from blackjack.ui.draw import draw_paragraph, draw_text, rect as draw_rect, text_size
from blackjack.ui.panel import draw_panel
from blackjack.ui.settings import (BODY_SIZE, CAPTION_SIZE, CHART_NO_SPLIT, CHART_TEXT, COUNT_MINUS, COUNT_PLUS,
                                   COUNT_ZERO, GOLD, GRAY, RAMP_ON, RED, WHITE, WINDOW_WIDTH)

# The bot info pages (BOT_INFO screen): drawing for one bot's "More info" page.
#
#   Top row     its strategy chart, all three tables (hard, soft, pairs) in full. Hi-Lo's count deviations are
#               outlined; Mimic's chart is its one rule, with every cell where basic strategy plays
#               differently outlined (why it loses)
#   Bottom row  Counting (each rank's count value), Betting (one box per bet size), Results (simulated edge)
#
# Everything here is drawn from the same tables the bots play from (strategy_chart, constants), so the
# pages can't drift from what the bots really do.

DECKS = 6                       # the shoe the pages describe (the game's default)

CHART_TOP = 96                  # top row: the three chart panels
CHART_HEIGHT = 372
INFO_TOP = 480                  # bottom row: counting / betting / results
INFO_HEIGHT = 160
MARGIN = 16
GAP = 16
ROW_STEP = 17                   # grid rows
CELL_WIDTH, CELL_HEIGHT = 33, 15
LABEL_WIDTH = 40                # row labels left of the grid
HEADER_HEIGHT = 18              # dealer up cards over the grid
RANKS = ("2", "3", "4", "5", "6", "7", "8", "9", "10", "A")     # one column per value (J / Q / K count like 10)
TABLES = ("hard", "soft", "pairs")
TABLE_TITLES = {"hard": "Hard totals", "soft": "Soft totals (Ace as 11)", "pairs": "Pairs: split or not"}
BOX_HEIGHT = 30                 # betting boxes
BOX_GAP = 6


def panel_rects(top, height, count=3):
    # `count` equal panels across the canvas, MARGIN in from each side
    width = (WINDOW_WIDTH - 2 * MARGIN - (count - 1) * GAP) // count
    return [pygame.Rect(MARGIN + i * (width + GAP), top, width, height) for i in range(count)]


# What goes on a page (pure, tested)

def mimic_cell(table, total, up):
    # Mimic's 'chart': hit below 17, stand on 17+, whatever the dealer shows; never splits or doubles
    if table == "pairs":
        return "-", CHART_NO_SPLIT
    action = STAND if total >= BOT_STANDS_ON else HIT
    return ACTION_LETTERS[action], ACTION_COLORS[action]


def mimic_differs(table, total, up):
    # True where basic strategy plays a hand differently from Mimic (any split, double, or other hit / stand)
    return mimic_cell(table, total, up)[0] != cell(table, total, up)[0]


def deviation_lines():
    # The Hi-Lo deviations grouped by play, each hand with its index (lowest first for ≥, highest first for <):
    # 'Stand at TC ≥: 16 vs T 0, 12 vs 3 +2, ...', ..., 'Hit at TC <: 12 vs 4 0, 12 vs 6 -1, ...'
    groups = {}
    for (table, total, up), rule in HI_LO_DEVIATIONS.items():
        groups.setdefault((rule.play, rule.below), []).append((rule.index, f"{row_label(table, total)} vs {up_label(up)}"))
    lines = []
    for play in (STAND, SPLIT, DOUBLE, HIT):
        for below in (False, True):
            hands = sorted(groups.get((play, below), []), reverse=below)
            if hands:
                items = ", ".join(f"{hand} {index:+d}".replace("+0", "0") for index, hand in hands)
                lines.append(f"{play.capitalize()} at TC {'<' if below else '≥'}: {items}")
    return lines


def surrender_line():
    # The Fab 4 (BJ-70) on one line, lowest index first: 'Surrender at TC ≥: 15 vs T 0, 15 vs A +1, ...'
    hands = sorted((rule.index, f"{row_label(table, total)} vs {up_label(up)}")
                   for (table, total, up), rule in HI_LO_SURRENDER.items())
    return "Surrender at TC ≥: " + ", ".join(f"{hand} {index:+d}".replace("+0", "0") for index, hand in hands)


def count_values(values):
    # [(rank label, value)] for the ten columns: 2-9, T (10 / J / Q / K), A
    return [("T" if rank == "10" else rank, values[rank]) for rank in RANKS]


def hilo_bet_boxes():
    # One box per unit of the Hi-Lo ramp at the game's table max, with the true count that first bets it:
    # ('$10', 'TC ≤ 1'), ('$20', 'TC 2'), ('$30', 'TC 2.5'), ('$40', 'TC 3'), ('$50', 'TC 3.5+')
    top = min(RAMP_MAX_UNITS, MAX_BET // MIN_BET)
    boxes = []
    for units in range(1, top + 1):
        if units == 1:
            when = f"TC ≤ {RAMP_START_TC}"
        else:
            when = f"TC {ramp_start(units):g}" + ("+" if units == top else "")
        boxes.append((f"${units * MIN_BET}", when))
    return boxes


def ko_bet_boxes(decks=DECKS):
    # Below the key count: 1 unit; at or above it: the big bet
    key = key_count(decks)
    return [(f"${MIN_BET}", f"RC < {key:+d}"), (f"${KO_BIG_BET_UNITS * MIN_BET}", f"RC ≥ {key:+d}")]


def play_note_lines(key):
    # Under the pairs chart: how the bot uses the chart (first line is the heading)
    if key == "mimic":
        return ["Ignores the dealer's card", "Every column is the same: hits below "
                f"{BOT_STANDS_ON}, stands on {BOT_STANDS_ON}+. Never doubles or splits."]
    if key == "hilo":
        return ["Count deviations (else plays like Basic)"] + deviation_lines() + [surrender_line(),
            f"Insurance at TC ≥ {HI_LO_INSURANCE.index:+d} (dealer Ace)"]
    if key == "ko":
        return ["Plays exactly like Basic", "No count deviations: only its bets follow the count."]
    return ["How it reads the chart", "Checks pairs first, then soft, then hard. A double it can't make is "
            "played as a hit (soft 18: a stand)."]


def outlined_cells(key):
    # The cells this bot's page outlines: Hi-Lo's deviations, or where Mimic and basic strategy differ
    if key == "mimic":
        return {(t, total, up) for t in TABLES for (total, up) in CHARTS[t] if mimic_differs(t, total, up)}
    if key == "hilo":
        return set(HI_LO_DEVIATIONS) | set(HI_LO_SURRENDER)
    return set()


# Drawing

def draw_grid(surface, panel, table, cell_of, outlined):
    # One whole chart table: dealer up cards across, every row down; cells in `outlined` get an outline.
    # Returns the y under the grid
    content_left = panel.left + 14
    top = panel.top + 38
    ups = sorted({key[1] for key in CHARTS[table]})
    totals = sorted({key[0] for key in CHARTS[table]})
    grid_left = content_left + LABEL_WIDTH
    for column, up in enumerate(ups):
        draw_text(surface, up_label(up), (grid_left + column * CELL_WIDTH + CELL_WIDTH // 2, top + HEADER_HEIGHT // 2),
                  CAPTION_SIZE, GRAY, center=True)
    boxes = []
    for row, total in enumerate(totals):
        y = top + HEADER_HEIGHT + row * ROW_STEP
        draw_text(surface, row_label(table, total), (content_left, y), CAPTION_SIZE, GRAY)
        for column, up in enumerate(ups):
            letter, color = cell_of(table, total, up)
            box = pygame.Rect(grid_left + column * CELL_WIDTH + 1, y, CELL_WIDTH - 2, CELL_HEIGHT)
            draw_rect(surface, color, box, border_radius=3)
            draw_text(surface, letter, box.center, CAPTION_SIZE, CHART_TEXT, center=True)
            if (table, total, up) in outlined:
                boxes.append(box)
    for box in boxes:                   # outlines last, just inside the gaps so neighbors don't merge
        draw_rect(surface, WHITE, box.inflate(2, 2), width=2, border_radius=4)
    return top + HEADER_HEIGHT + len(totals) * ROW_STEP


def draw_legend(surface, key, left, top, width):
    # What the letters and (if this page has them) the outlines mean
    x = left
    for action, word in ((HIT, "hit"), (STAND, "stand"), (DOUBLE, "double"), (SPLIT, "split"), (SURRENDER, "surr.")):
        box = pygame.Rect(x, top, 22, CELL_HEIGHT)
        draw_rect(surface, ACTION_COLORS[action], box, border_radius=3)
        draw_text(surface, ACTION_LETTERS[action], box.center, CAPTION_SIZE, CHART_TEXT, center=True)
        draw_text(surface, word, (box.right + 5, top), CAPTION_SIZE, GRAY)
        x = box.right + 5 + text_size(word, CAPTION_SIZE)[0] + 14
    meaning = {"mimic": "Basic strategy plays these differently: that costs Mimic about 5.5%",
               "hilo": "Count deviations: Hi-Lo changes the play at high (or low) true counts"}.get(key)
    if meaning:
        box = pygame.Rect(left, top + 30, 22, CELL_HEIGHT)
        draw_rect(surface, WHITE, box.inflate(2, 2), width=2, border_radius=4)
        draw_paragraph(surface, meaning, (box.right + 10, top + 29), CAPTION_SIZE, GRAY, width - 32)


def draw_charts(surface, key):
    # The top row: hard, soft and pairs as this bot plays them; the legend under soft, a note under pairs
    cell_of = mimic_cell if key == "mimic" else cell
    outlined = outlined_cells(key)
    for panel, table in zip(panel_rects(CHART_TOP, CHART_HEIGHT), TABLES):
        draw_panel(surface, panel, TABLE_TITLES[table])
        bottom = draw_grid(surface, panel, table, cell_of, outlined)
        if table == "soft":
            draw_legend(surface, key, panel.left + 14, bottom + 16, panel.width - 28)
        elif table == "pairs":
            draw_play_note(surface, key, panel.left + 14, bottom + 14, panel.width - 28)


def draw_play_note(surface, key, left, top, width):
    # The play note, its heading in gold
    for i, text in enumerate(play_note_lines(key)):
        top = draw_paragraph(surface, text, (left, top), CAPTION_SIZE, GOLD if i == 0 else WHITE, width) + 2


def draw_counting(surface, panel, key):
    # Each rank's value to the count, or 'Doesn't count'
    content = draw_panel(surface, panel, "Counting")
    values = {"hilo": HI_LO_VALUES, "ko": KO_VALUES}.get(key)
    if values is None:
        draw_text(surface, "Doesn't count", (panel.centerx, content.top + 30), BODY_SIZE + 4, GRAY, center=True)
        draw_text(surface, "Plays every shoe exactly the same way", (panel.centerx, content.top + 66), CAPTION_SIZE,
                  GRAY, center=True)
        return
    column = content.width / len(RANKS)
    for i, (rank, value) in enumerate(count_values(values)):
        x = content.left + column * i + column / 2
        draw_text(surface, rank, (x, content.top + 8), BODY_SIZE, WHITE, center=True)
        color = COUNT_PLUS if value > 0 else (COUNT_MINUS if value < 0 else COUNT_ZERO)
        draw_text(surface, f"{value:+d}" if value else "0", (x, content.top + 34), BODY_SIZE, color, center=True)
    if key == "hilo":
        lines = ["Running count ÷ decks left = true count (TC)", "High TC = many 10s and Aces left: good for you"]
    else:
        lines = [f"Like Hi-Lo, but 7s count +1. Starts at {initial_running_count(DECKS):+d} ({DECKS} decks)",
                 "No true count: the running count is used as is"]
    for i, text in enumerate(lines):
        draw_text(surface, text, (content.left, content.top + 60 + i * 22), CAPTION_SIZE, GRAY)


def draw_betting(surface, panel, key):
    # One box per bet size, what decides it, and a one-line summary
    content = draw_panel(surface, panel, "Betting")
    if key == "hilo":
        boxes, note = hilo_bet_boxes(), "2 units per point of true count over +1, up to the table max"
    elif key == "ko":
        boxes, note = ko_bet_boxes(), f"Jumps to the max at the key count ({key_count(DECKS):+d} for {DECKS} decks)"
    else:
        boxes, note = [(f"${MIN_BET}", "every hand")], "Flat bet: always the table minimum"
    width = (content.width - (len(boxes) - 1) * BOX_GAP) / len(boxes)
    for i, (amount, when) in enumerate(boxes):
        box = pygame.Rect(round(content.left + i * (width + BOX_GAP)), content.top + 6, round(width), BOX_HEIGHT)
        draw_rect(surface, RAMP_ON, box, border_radius=5)
        draw_text(surface, amount, box.center, BODY_SIZE, CHART_TEXT, center=True)
        draw_text(surface, when, (box.centerx, box.bottom + 12), CAPTION_SIZE, GRAY, center=True)
    draw_paragraph(surface, note, (content.left, content.top + 66), CAPTION_SIZE, WHITE, content.width)


def draw_results(surface, panel, page):
    # The simulated edge, big, and what it means per 100 rounds
    content = draw_panel(surface, panel, "Results")
    color = GOLD if page["edge"] > 0 else RED
    draw_text(surface, f"{page['edge']:+.2f}% edge", (panel.centerx, content.top + 18), BODY_SIZE + 10, color,
              center=True)
    sign = "+" if page["per_100"] > 0 else "-"
    draw_text(surface, f"about {sign}${abs(page['per_100']):.0f} per 100 rounds at $10 (± {page['edge_range']:.2f}%)",
              (panel.centerx, content.top + 50), CAPTION_SIZE, WHITE, center=True)
    draw_text(surface, f"1,000,000 simulated rounds, {DECKS} decks", (panel.centerx, content.top + 74), CAPTION_SIZE,
              GRAY, center=True)


def draw_bot_page(surface, key, page):
    # A bot's whole 'More info' page under its title
    draw_charts(surface, key)
    counting, betting, results = panel_rects(INFO_TOP, INFO_HEIGHT)
    draw_counting(surface, counting, key)
    draw_betting(surface, betting, key)
    draw_results(surface, results, page)
