import pygame

from blackjack.constants import LOSSES, PUSHES, STARTING_BANKROLL, WINS
from blackjack.game import scores
from blackjack.ui.draw import draw_text, line as draw_line, lines as draw_lines, rect as draw_rect, text_size
from blackjack.ui.screens.base import Screen
from blackjack.ui.settings import (FELT_DARK, GOLD, GRAY, RED, RESULT_COLORS, SERIES_COLORS, SMALL_SIZE, TEXT_SIZE,
                                   WHITE, WINDOW_WIDTH)
from blackjack.ui.states import SETUP
from blackjack.ui.widgets import Button

CENTER = WINDOW_WIDTH // 2

SAVE_NOTE_Y = 90                # "Saved to scores.json · ..." under the title

# Ranking table: header row, then one row per seat
TABLE_TOP = 112
ROW_HEIGHT = 30                 # 5 seats (you + every bot) fit above the chart
COLUMNS = (("#", 300), ("Seat", 370), ("Bankroll", 640), ("W / L / P", 790), ("Net", 930))   # (header, x)

# Bankroll chart (pygame.draw.lines): x = round, y = bankroll
CHART = pygame.Rect(150, 340, 980, 250)
CHART_PANEL = pygame.Rect(40, 300, WINDOW_WIDTH - 80, 330)

BUTTON_WIDTH, BUTTON_HEIGHT, BUTTON_GAP, BUTTON_Y = 220, 50, 24, 652


def ranked(table):
    # Every seat that played this session (broke ones too), best final bankroll first. Each entry is
    # Player.stats() plus "player" (the Player), "is_you" and "color" (its line on the chart, by seat)
    rows = []
    for seat, player in enumerate(table.seats):
        rows.append(dict(player.stats(), player=player, is_you=seat == 0,
                         color=SERIES_COLORS[seat % len(SERIES_COLORS)]))
    return sorted(rows, key=lambda row: row["bankroll"], reverse=True)


def net_text(net):
    # +$120 / -$40 / $0
    sign = "+" if net > 0 else "-" if net < 0 else ""
    return f"{sign}${abs(net):,.0f}"


def chart_range(histories):
    # (lowest, highest) bankroll the y axis covers: every value plus the starting bankroll, rounded out
    # to the nearest $100, never a zero-height range
    values = [value for history in histories for value in history] + [STARTING_BANKROLL]
    low = max(0, (min(values) // 100) * 100)
    high = -(-max(values) // 100) * 100
    return low, max(high, low + 100)


def chart_points(history, rect, rounds, low, high):
    # Bankroll after each round -> pixel points in rect. Round 0 (the start) is the left edge and round
    # `rounds` the right edge; low is the bottom edge and high the top
    step = rect.width / max(rounds, 1)
    return [(round(rect.left + i * step), round(rect.bottom - (value - low) / (high - low) * rect.height))
            for i, value in enumerate(history)]


def draw_right_aligned(surface, text, right, top, size, color):
    # Text whose right edge is at x = right
    width = text_size(text, size)[0]
    draw_text(surface, text, (right - width, top), size, color)


def draw_chart(surface, rows):
    # Each seat's bankroll after every round as a line (pygame.draw.lines), with axes and labels
    draw_rect(surface, FELT_DARK, CHART_PANEL, border_radius=12)
    draw_text(surface, "Bankroll by round", (CHART_PANEL.left + 16, CHART_PANEL.top + 10), SMALL_SIZE, GOLD)
    histories = [row["bankroll_history"] for row in rows]
    rounds = max(len(history) for history in histories) - 1
    if rounds < 1:
        draw_text(surface, "Play a round to see the chart", CHART.center, TEXT_SIZE, GRAY, center=True)
        return
    low, high = chart_range(histories)

    # Axes, a dashed line at the starting bankroll, and labels for the top / bottom / start
    draw_line(surface, GRAY, CHART.bottomleft, CHART.bottomright, 1)
    draw_line(surface, GRAY, CHART.bottomleft, CHART.topleft, 1)
    start_y = chart_points([STARTING_BANKROLL], CHART, rounds, low, high)[0][1]
    for x in range(CHART.left, CHART.right, 12):
        draw_line(surface, GRAY, (x, start_y), (min(x + 6, CHART.right), start_y), 1)
    line_height = text_size("$", SMALL_SIZE)[1]
    labels = {high: CHART.top, low: CHART.bottom}
    if min(abs(start_y - CHART.top), abs(start_y - CHART.bottom)) >= line_height:   # only if it won't overlap
        labels[STARTING_BANKROLL] = start_y
    for value, y in labels.items():
        draw_right_aligned(surface, f"${value:,.0f}", CHART.left - 8, y - line_height / 2, SMALL_SIZE, GRAY)
    draw_text(surface, "round 0", (CHART.left, CHART.bottom + 6), SMALL_SIZE, GRAY)
    draw_right_aligned(surface, f"round {rounds}", CHART.right, CHART.bottom + 6, SMALL_SIZE, GRAY)

    # One line per seat in the seat's color; yours is thicker. A seat that went broke stops where it left
    for row in sorted(rows, key=lambda r: r["is_you"]):          # yours drawn last, on top
        points = chart_points(row["bankroll_history"], CHART, rounds, low, high)
        if len(points) >= 2:
            draw_lines(surface, row["color"], False, points, 4 if row["is_you"] else 2)


class SummaryScreen(Screen):
    # SUMMARY (BJ-32): every seat (including ones that went broke) ranked by final bankroll, with
    # W / L / P and net $, and each seat's bankroll over the rounds as a line chart. In Count trainer mode
    # your quiz accuracy (BJ-46) sits top right of the chart panel.
    #   New game   button or Enter      Quit   button or Esc
    # Each session is saved to scores.json when the summary opens (BJ-34); the note under the title says
    # whether that worked and shows your best finish across saved sessions

    def __init__(self, app):
        # New game and Quit buttons; the save note is filled in by enter()
        super().__init__(app)
        self.save_note = ""
        self.save_failed = False
        left = CENTER - BUTTON_WIDTH - BUTTON_GAP // 2
        self.new_game = Button((left, BUTTON_Y, BUTTON_WIDTH, BUTTON_HEIGHT), "New game (Enter)")
        self.quit = Button((left + BUTTON_WIDTH + BUTTON_GAP, BUTTON_Y, BUTTON_WIDTH, BUTTON_HEIGHT), "Quit (Esc)")

    @property
    def title(self):
        # 'Game over' if you went broke, otherwise 'Session summary'
        table = self.app.table
        return "Game over" if table is not None and table.seats[0].is_broke() else "Session summary"

    def enter(self):
        # Saves this session to scores.json and notes whether that worked
        super().enter()
        path = scores.scores_path()
        problem = scores.save_session(scores.session_record(self.app.table), path)
        self.save_failed = bool(problem)
        best, count = scores.your_best(scores.load_scores(path))
        if problem:
            self.save_note = problem
        elif best is None:
            self.save_note = f"Saved to {path.name}"
        else:
            self.save_note = (f"Saved to {path.name} · your best finish: ${best:,.0f} "
                              f"over {count} game{'s' if count != 1 else ''}")

    def handle_event(self, event):
        # New game / Enter starts over at setup; Quit closes the game
        is_enter = event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
        if self.new_game.is_clicked(event) or is_enter:
            self.app.table = None
            self.app.change_state(SETUP)
        elif self.quit.is_clicked(event):
            self.app.running = False

    def draw(self, surface):
        # The save note, the ranking table, the bankroll chart and the buttons
        super().draw(surface)
        draw_text(surface, self.save_note, (CENTER, SAVE_NOTE_Y), SMALL_SIZE, RED if self.save_failed else GRAY,
                  center=True)
        rows = ranked(self.app.table)

        for header, x in COLUMNS:
            draw_text(surface, header, (x, TABLE_TOP), SMALL_SIZE, GRAY)
        for rank, row in enumerate(rows, start=1):
            y = TABLE_TOP + rank * ROW_HEIGHT
            name_color = GOLD if row["is_you"] else WHITE
            net_color = RESULT_COLORS["WIN"] if row["net"] > 0 else RED if row["net"] < 0 else GRAY
            cells = (f"{rank}.", row["name"] + ("  (broke)" if row["player"].is_broke() else ""),
                     f"${row['bankroll']:,.0f}", f"{row[WINS]} / {row[LOSSES]} / {row[PUSHES]}", net_text(row["net"]))
            colors = (name_color, name_color, WHITE, WHITE, net_color)
            for text, color, (_, x) in zip(cells, colors, COLUMNS):
                draw_text(surface, text, (x, y), TEXT_SIZE, color)
            key_y = y + TEXT_SIZE // 3                                  # chart color key, left of the name
            draw_line(surface, row["color"], (COLUMNS[1][1] - 26, key_y), (COLUMNS[1][1] - 8, key_y), 4)

        draw_chart(surface, rows)
        if self.app.count_quiz.every > 0:                               # Count trainer mode only (BJ-46)
            draw_right_aligned(surface, self.app.count_quiz.summary_text(), CHART_PANEL.right - 16,
                               CHART_PANEL.top + 10, SMALL_SIZE, GOLD)
        mouse = self.app.mouse_pos()
        self.new_game.draw(surface, mouse)
        self.quit.draw(surface, mouse)
