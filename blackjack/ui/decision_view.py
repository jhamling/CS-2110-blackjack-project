import pygame

from blackjack.constants import (BOT_STANDS_ON, DOUBLE, HIT, MIN_DECKS_LEFT, RAMP_MAX_UNITS, RAMP_START_TC,
                                 RAMP_UNITS_PER_TC, SPLIT, STAND, SURRENDER)
from blackjack.counting.ko import key_count
from blackjack.players.hilo_bot import HiLoBot, ramp_start
from blackjack.players.ko_bot import KOBot
from blackjack.players.strategy_chart import CHARTS, HI_LO_DEVIATIONS, HI_LO_SURRENDER, describe
from blackjack.ui.decision_log import PANEL as LOG_PANEL
from blackjack.ui.panel import draw_panel
from blackjack.ui.draw import draw_text, line as draw_line, polygon as draw_polygon, rect as draw_rect, text_size
from blackjack.ui.settings import (CHART_DOUBLE, CHART_HIT, CHART_NO_SPLIT, CHART_OFF, CHART_SPLIT, CHART_STAND,
                                   CHART_SURRENDER, CHART_TEXT, GOLD, GRAY, RAMP_OFF, RAMP_ON, RED, SMALL_SIZE,
                                   TEXT_SIZE, WHITE)

# Bot decision view (BJ-56): how each bot decides, drawn only from its decision records (BJ-16).
#
# During a round (top right, the same spot as the bot log; V / L pick which one shows), the newest bot
# move this round:
#   Mimic          its one rule, "total < 17 -> hit", with the hand's total
#   Basic / Hi-Lo / KO   a slice of the strategy chart around the hand, the looked-up cell outlined, and
#                  which tables were checked (pairs -> soft -> hard). A Hi-Lo deviation (BJ-45) crosses
#                  the chart's play out: "chart says HIT, TC +1.0 -> STAND"
# Between rounds (betting screen, top right like the round view), every bot's bet and why:
#   Mimic / Basic  "flat bet $10"
#   Hi-Lo          "RC +9 / 3.0 decks = TC +3.0 -> 3 units = $30" over its bet ramp, a marker at the TC
#   KO             "KO RC +2 >= key -4 -> 5 units = $50"

PANEL = LOG_PANEL               # same spot as the decision log
PADDING = 12
TITLE_Y = PANEL.top + 8
TABS_Y = PANEL.top + 36
HEADER_Y = PANEL.top + 60       # the dealer up cards over the grid
GRID_TOP = PANEL.top + 78
ROWS_SHOWN = 7                  # chart rows around the hand's total
ROW_STEP = 17
CELL_WIDTH, CELL_HEIGHT = 30, 16
LABEL_WIDTH = 44                # the row labels (16, S18, 8s) left of the grid
ACTION_Y = PANEL.top + 202
NOTE_Y = PANEL.top + 226
GRID_SIZE = 16                  # text sizes
NOTE_SIZE = 18
ACTION_SIZE = 20
TINY_SIZE = 14

ACTION_LETTERS = {HIT: "H", STAND: "S", DOUBLE: "D", SPLIT: "P", SURRENDER: "R"}
ACTION_COLORS = {HIT: CHART_HIT, STAND: CHART_STAND, DOUBLE: CHART_DOUBLE, SPLIT: CHART_SPLIT,
                 SURRENDER: CHART_SURRENDER}
TABLE_ORDER = ("pairs", "soft", "hard")     # the order a bot checks the tables

# Betting screen: one block per bot under the count panel
# Top right, the same spot and size as the bot view in a round (PANEL)
BET_PANEL_LEFT, BET_PANEL_TOP, BET_PANEL_WIDTH = PANEL.left, PANEL.top, PANEL.width
BET_LINE = 22                   # with every bot seated the blocks just fit the panel
RAMP_HEIGHT = 18
RAMP_GAP = 4
MARKER = 6                      # size of the TC marker over the ramp


# Words and numbers (pure, tested on their own)

def up_label(up):
    # Dealer up card for a column header: 2-9, T, A
    return {10: "T", 11: "A"}.get(up, str(up))


def row_label(table, total):
    # Row label: hard '16', soft 'S18', pairs '8s' / 'As'
    if table == "pairs":
        return f"{up_label(total)}s"
    return f"S{total}" if table == "soft" else str(total)


def chart_rows(table, total, count=ROWS_SHOWN):
    # The `count` rows of a chart around `total` (fewer at the ends of the chart)
    totals = sorted({key[0] for key in CHARTS[table]})
    middle = min(range(len(totals)), key=lambda i: abs(totals[i] - total))
    start = max(0, min(middle - count // 2, len(totals) - count))
    return totals[start:start + count]


def cell(table, total, up):
    # (letter, color) for one chart cell. Pairs: P = split, '-' = no split (plays as its total)
    value = CHARTS[table][(total, up)]
    if table == "pairs":
        return ("P", CHART_SPLIT) if value else ("-", CHART_NO_SPLIT)
    return ACTION_LETTERS[value], ACTION_COLORS[value]


def mimic_text(total):
    # '15 < 17 -> HIT' / '18 ≥ 17 -> STAND'
    if total < BOT_STANDS_ON:
        return f"{total} < {BOT_STANDS_ON} -> HIT"
    return f"{total} ≥ {BOT_STANDS_ON} -> STAND"


def deviation_rule(record):
    # The Hi-Lo deviation for this play's hand, or None. A pair the chart didn't split (10,10 -> hard 20)
    # has its split rule under the pairs key
    table, total, up = record["chart_key"]
    if table == "hard" and "pairs" in record.get("tables_checked", ()):
        rule = HI_LO_DEVIATIONS.get(("pairs", total // 2, up))
        if rule is not None:
            return rule
    return HI_LO_DEVIATIONS.get(record["chart_key"])


def deviation_note(record):
    # Under a Hi-Lo play: the count rules for this hand, if it has any, e.g.
    # 'Deviation at TC ≥ +4: stand (TC now +1.2)' / 'Deviation at TC < -2: hit (TC now +0.5)', or with a Fab 4
    # surrender too (BJ-70) 'Surrender at TC ≥ 0 · stand at TC ≥ +4 (TC now +1.2)'
    rules = [rule for rule in (HI_LO_SURRENDER.get(record["chart_key"]), deviation_rule(record)) if rule]
    now = f"(TC now {record['true_count']:+.1f})"
    if not rules:
        return "No count deviation for this hand"
    if len(rules) == 1:
        return f"Deviation at {rules[0].condition()}: {rules[0].play} {now}"
    text = " · ".join(f"{rule.play} at {rule.condition()}" for rule in rules)
    return f"{text[0].upper()}{text[1:]} {now}"


def units_text(units, amount):
    # '-> 3 units = $30'
    return f"-> {units:g} unit{'s' if units != 1 else ''} = ${amount:,.0f}"


def hilo_math(running, decks_left):
    # 'RC +9 ÷ 3.0 decks = TC +3.0' (the true count divides by at least MIN_DECKS_LEFT, like Counter)
    decks = max(decks_left, MIN_DECKS_LEFT)
    return f"RC {running:+d} ÷ {decks:.1f} decks = TC {running / decks:+.1f}"


def ko_math(running, key):
    # 'KO RC +2 ≥ key -4: big bet' / 'KO RC -6 < key -4: minimum'
    if running >= key:
        return f"KO RC {running:+d} ≥ key {key:+d}: big bet"
    return f"KO RC {running:+d} < key {key:+d}: minimum"


def ramp_marker(true_count, max_units):
    # Where the TC sits along the ramp, in boxes from the left edge (0 to max_units): box k covers the
    # true counts that bet k units (half a point each: box 2 is TC 2 to 2.5, box 3 2.5 to 3, ...) and box 1
    # everything below TC 2, so the marker sits over the box the bot is betting
    position = RAMP_UNITS_PER_TC * (true_count - RAMP_START_TC) - 1
    return max(0.0, min(position, float(max_units)))


# Drawing

def draw_pieces(surface, pieces, left, top, size):
    # Text pieces side by side: (text, color, crossed_out). A crossed-out piece gets a red line through it
    x = left
    for text, color, crossed in pieces:
        width, height = text_size(text, size)
        draw_text(surface, text, (x, top), size, color)
        if crossed:
            draw_line(surface, RED, (x - 1, top + height / 2), (x + width + 1, top + height / 2), 2)
        x += width


def draw_right(surface, text, right, top, size, color):
    # Text whose right edge is at x = right
    draw_text(surface, text, (right - text_size(text, size)[0], top), size, color)


def draw_tabs(surface, record):
    # 'pairs -> soft -> hard': the table used in gold, ones checked first (and passed) crossed out, ones
    # not needed dimmed
    used = record["chart_key"][0]
    checked = record["tables_checked"]
    pieces = []
    for i, table in enumerate(TABLE_ORDER):
        if i:
            pieces.append(("  ->  ", GRAY, False))
        if table == used:
            pieces.append((table, GOLD, False))
        elif table in checked:
            pieces.append((table, WHITE, True))
        else:
            pieces.append((table, CHART_OFF, False))
    draw_pieces(surface, pieces, PANEL.left + PADDING, TABS_Y, NOTE_SIZE)


def draw_grid(surface, record):
    # The chart rows around the hand, every dealer up card across, the looked-up cell outlined in white.
    # A deviation crosses the chart's cell out in red
    table, total, up = record["chart_key"]
    left = PANEL.left + PADDING + LABEL_WIDTH
    ups = sorted({key[1] for key in CHARTS[table]})
    for column, dealer_up in enumerate(ups):
        x = left + column * CELL_WIDTH + CELL_WIDTH // 2
        draw_text(surface, up_label(dealer_up), (x, HEADER_Y + GRID_SIZE // 2), GRID_SIZE,
                  GOLD if dealer_up == up else GRAY, center=True)
    for row, row_total in enumerate(chart_rows(table, total)):
        y = GRID_TOP + row * ROW_STEP
        is_row = row_total == total
        draw_text(surface, row_label(table, row_total), (PANEL.left + PADDING, y), GRID_SIZE,
                  GOLD if is_row else GRAY)
        for column, dealer_up in enumerate(ups):
            letter, color = cell(table, row_total, dealer_up)
            box = pygame.Rect(left + column * CELL_WIDTH + 1, y, CELL_WIDTH - 2, CELL_HEIGHT)
            draw_rect(surface, color, box, border_radius=3)
            draw_text(surface, letter, box.center, GRID_SIZE, CHART_TEXT, center=True)
    # The looked-up cell last, so its outline sits on top of its neighbors
    row = chart_rows(table, total).index(total)
    column = ups.index(up)
    box = pygame.Rect(left + column * CELL_WIDTH + 1, GRID_TOP + row * ROW_STEP, CELL_WIDTH - 2, CELL_HEIGHT)
    draw_rect(surface, WHITE, box.inflate(4, 4), width=2, border_radius=4)
    if record["deviation"]:
        draw_line(surface, RED, box.bottomleft, box.topright, 2)


def draw_chart_view(surface, record):
    # Basic, Hi-Lo and KO: the chart slice and the play, or the deviation over the chart's play
    draw_panel(surface, PANEL, f"{record['bot']}: {describe(record['chart_key'])}", "V")
    draw_tabs(surface, record)
    draw_grid(surface, record)
    action = record["action"].upper()
    if record["deviation"]:
        pieces = [("chart says ", WHITE, False), (record["chart_action"].upper(), WHITE, True),
                  (f", TC {record['true_count']:+.1f} -> ", WHITE, False), (action, GOLD, False)]
    else:
        pieces = [(f"{describe(record['chart_key'])} -> ", WHITE, False), (action, GOLD, False)]
    draw_pieces(surface, pieces, PANEL.left + PADDING, ACTION_Y, ACTION_SIZE)
    if record["strategy"] == HiLoBot.strategy:
        note = "Count overrode the chart (Hi-Lo deviation)" if record["deviation"] else deviation_note(record)
    elif record["strategy"] == KOBot.strategy:
        note = f"Plays the chart; KO RC {record['running_count']:+d} only sets its bet"
    else:
        note = "Plays the chart; ignores the count"
    draw_text(surface, note, (PANEL.left + PADDING, NOTE_Y), NOTE_SIZE, GRAY)


def draw_rule_view(surface, record):
    # Mimic: its one rule and this hand's total against it
    draw_panel(surface, PANEL, f"{record['bot']}: one rule, like the dealer", "V")
    draw_text(surface, f"total < {BOT_STANDS_ON} -> hit", (PANEL.centerx, PANEL.top + 82), TEXT_SIZE + 4, WHITE,
              center=True)
    draw_text(surface, "This hand", (PANEL.centerx, PANEL.top + 130), NOTE_SIZE, GRAY, center=True)
    draw_text(surface, mimic_text(record["total"]), (PANEL.centerx, PANEL.top + 162), TEXT_SIZE + 4, GOLD,
              center=True)
    draw_text(surface, "Ignores the dealer's card and the count", (PANEL.centerx, NOTE_Y + 4), NOTE_SIZE, GRAY,
              center=True)


def draw_decision_view(surface, table, step_mode=False):
    # The round view: the newest bot move this round (Table.last_play), or a note until there is one
    record = table.last_play()
    if record is None:
        draw_panel(surface, PANEL, "Bot view", "V")
        draw_text(surface, "No bot moves yet this round", (PANEL.centerx, PANEL.centery - 14), SMALL_SIZE, GRAY,
                  center=True)
        hint = "Step mode: Space for each bot move" if step_mode else "F3: step mode (Space per bot move)"
        draw_text(surface, hint, (PANEL.centerx, PANEL.centery + 16), NOTE_SIZE, GRAY, center=True)
    elif record["chart_key"] is None:
        draw_rule_view(surface, record)
    else:
        draw_chart_view(surface, record)


def bet_block_height(bot):
    # Room one bot needs in the betting screen's bet view
    if isinstance(bot, HiLoBot):
        return 2 * BET_LINE + MARKER + RAMP_HEIGHT + 22
    if isinstance(bot, KOBot):
        return 2 * BET_LINE + 4
    return BET_LINE + 6


def draw_ramp(surface, top, units, true_count, max_units):
    # Hi-Lo's bet ramp: one box per unit up to the table max, the ones it bets filled, a marker at the TC,
    # and under each box the TC that first bets it (≤1, 2, 2.5, 3, ...)
    left = BET_PANEL_LEFT + PADDING
    width = BET_PANEL_WIDTH - 2 * PADDING
    box_width = (width - (max_units - 1) * RAMP_GAP) / max_units
    bar_top = top + MARKER + 2
    for unit in range(1, max_units + 1):
        box = pygame.Rect(round(left + (unit - 1) * (box_width + RAMP_GAP)), bar_top, round(box_width), RAMP_HEIGHT)
        draw_rect(surface, RAMP_ON if unit <= units else RAMP_OFF, box, border_radius=4)
        draw_text(surface, str(unit), box.center, GRID_SIZE, CHART_TEXT if unit <= units else GRAY, center=True)
        if unit == 1:
            label = f"TC ≤{RAMP_START_TC}"
        else:
            label = f"{ramp_start(unit):g}" + ("+" if unit == max_units else "")
        draw_text(surface, label, (box.centerx, box.bottom + 9), TINY_SIZE, GRAY, center=True)
    position = ramp_marker(true_count, max_units)
    box = min(int(position), max_units - 1)             # the box it falls in (the last one at the right end)
    x = left + box * (box_width + RAMP_GAP) + (position - box) * box_width
    draw_polygon(surface, WHITE, [(x - MARKER, top), (x + MARKER, top), (x, top + MARKER + 2)])


def draw_bet_view(surface, table):
    # Betting screen: why each bot bets what it does this round. Before you lock in these are the bets each
    # bot would place (Table.preview_bet_record); after, the ones it placed (the same: nothing changes)
    bots = [player for player in table.players if player.is_bot]
    if not bots:
        return
    height = max(PANEL.height, 40 + sum(bet_block_height(bot) for bot in bots))
    panel = pygame.Rect(BET_PANEL_LEFT, BET_PANEL_TOP, BET_PANEL_WIDTH, height)
    draw_panel(surface, panel, "How the bots bet", "V")
    y = panel.top + 40
    max_units = max(1, min(table.max_bet // table.min_bet, RAMP_MAX_UNITS))
    for bot in bots:
        record = table.preview_bet_record(bot)
        amount, units = record["amount"], record["bet_units"]
        draw_text(surface, bot.name, (panel.left + PADDING, y), SMALL_SIZE, WHITE)
        if isinstance(bot, HiLoBot):
            draw_right(surface, units_text(units, amount), panel.right - PADDING, y, SMALL_SIZE, GOLD)
            draw_text(surface, hilo_math(table.counter.running_count, table.shoe.decks_left()),
                      (panel.left + PADDING, y + BET_LINE), NOTE_SIZE, GRAY)
            draw_ramp(surface, y + 2 * BET_LINE, units, record["true_count"], max_units)
        elif isinstance(bot, KOBot):
            draw_right(surface, units_text(units, amount), panel.right - PADDING, y, SMALL_SIZE, GOLD)
            draw_text(surface, ko_math(record["running_count"], key_count(table.shoe.num_decks)),
                      (panel.left + PADDING, y + BET_LINE), NOTE_SIZE, GRAY)
        else:
            draw_right(surface, f"flat bet ${amount:,.0f}", panel.right - PADDING, y, SMALL_SIZE, GOLD)
        y += bet_block_height(bot)
