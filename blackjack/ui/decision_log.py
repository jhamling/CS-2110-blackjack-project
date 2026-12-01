import pygame

from blackjack.ui.draw import draw_text, get_font, wrap_text
from blackjack.ui.settings import DECISION_LOG_SIZE, FELT_DARK, GOLD, GRAY, TEXT_SIZE, WHITE, WINDOW_WIDTH

# Decision log panel (BJ-31): the last few bot decisions with their reasons, e.g.
# "Basic: hard 16 vs 10 -> hit", newest at the bottom. Drawn top right on the table screens.

PANEL = pygame.Rect(WINDOW_WIDTH - 16 - 370, 8, 370, 248)   # right of the dealer panel, down to just above the seats
PANEL_RADIUS = 12
PADDING = 16
TITLE_HEIGHT = 44
LINE_SIZE = 20
LINE_HEIGHT = 21
MAX_LINES_PER_ENTRY = 2         # a long reason wraps once, then ends in "…"


class DecisionLog:
    # The recent decisions, stored in a plain list (oldest first). Adding to a full list drops the oldest.
    # sync(table) copies in whatever the table logged since the last call; a new table (new game) or a
    # cleared table log starts the list over.

    def __init__(self, size=DECISION_LOG_SIZE):
        # An empty log that keeps the last `size` decisions
        self.size = size
        self.entries = []
        self._table = None
        self._seen = 0              # how many of the table's records have been copied in

    def add(self, record):
        # Adds one decision record; when the log is full, the oldest drops off
        self.entries.append(record)
        if len(self.entries) > self.size:
            self.entries.pop(0)     # full: the oldest drops off

    def clear(self):
        # Empties the log (a new game)
        self.entries = []

    def sync(self, table):
        # Copies in the decisions the table logged since the last call
        log = table.decision_log
        if table is not self._table or len(log) < self._seen:
            self.clear()
            self._table = table
            self._seen = 0
        for record in log[self._seen:]:
            self.add(record)
        self._seen = len(log)


def entry_text(record):
    # "Basic: hard 16 vs 10 -> hit"
    return f"{record['bot']}: {record['reason']}"


def entry_lines(record, width, size=LINE_SIZE, max_lines=MAX_LINES_PER_ENTRY):
    # The entry wrapped to width; anything past max_lines is cut and the last line ends in "…"
    lines = wrap_text(entry_text(record), size, width)
    if len(lines) <= max_lines:
        return lines
    font = get_font(size)
    last = " ".join([lines[max_lines - 1], *lines[max_lines:]])
    while last and font.size(last + "…")[0] > width:
        last = last[:-1]
    return lines[:max_lines - 1] + [last.rstrip() + "…"]


def draw_decision_log(surface, log):
    # The 'Bot decisions' panel, newest decision at the bottom
    pygame.draw.rect(surface, FELT_DARK, PANEL, border_radius=PANEL_RADIUS)
    draw_text(surface, "Bot decisions", (PANEL.left + PADDING, PANEL.top + 12), TEXT_SIZE, GOLD)
    width = PANEL.width - 2 * PADDING
    top = PANEL.top + TITLE_HEIGHT
    if not log.entries:
        draw_text(surface, "No bot moves yet", (PANEL.left + PADDING, top), LINE_SIZE, GRAY)
        return

    # Newest at the bottom, in white. Fill from the newest up; an old entry that doesn't fit is left out
    room = (PANEL.bottom - PADDING // 2 - top) // LINE_HEIGHT
    blocks = []
    for i, record in enumerate(reversed(log.entries)):
        lines = entry_lines(record, width)
        if len(lines) > room:
            break
        room -= len(lines)
        blocks.append((lines, WHITE if i == 0 else GRAY))
    y = top
    for lines, color in reversed(blocks):
        for line in lines:
            draw_text(surface, line, (PANEL.left + PADDING, y), LINE_SIZE, color)
            y += LINE_HEIGHT
