import random

import pygame

from blackjack.constants import LOSSES, MAX_BET, PUSHES, WINS
from blackjack.game.simulation import BOTS, MIN_SIM_ROUNDS, Simulation, bet_unit, chart_every
from blackjack.ui.draw import draw_text, line as draw_line, rect as draw_rect, text_size
from blackjack.ui.ev_chart import draw_ev_chart, nice_step
from blackjack.ui.screens.base import Screen
from blackjack.ui.settings import (FELT_DARK, GOLD, GRAY, RED, RESULT_COLORS, SERIES_COLORS, SHOE_DEALT, SHOE_LEFT,
                                   SMALL_SIZE, TEXT_SIZE, WHITE, WINDOW_WIDTH)
from blackjack.ui.states import SETUP
from blackjack.ui.widgets import Button

ROUND_CHOICES = (MIN_SIM_ROUNDS, 25_000, 50_000, 100_000)     # rounds per bot, picked with - / +
BANKROLL_CHOICES = (100, 1_000, 10_000, None)                  # each bot's starting bankroll; None = unlimited
MAX_BET_CHOICES = (MAX_BET, 100, 1_000, 10_000)                # the table maximum (the game's is MAX_BET)
DEFAULT_BANKROLL = BANKROLL_CHOICES.index(None)                # unlimited: measures the edge, nobody goes broke
ROUNDS_PER_FRAME = 300          # rounds simulated each frame (~20 ms), so the window keeps responding

CENTER = WINDOW_WIDTH // 2
# Layout (1280x720 canvas), top to bottom
SUBTITLE_Y = 108
PICKERS_Y = 150                 # the three pickers' labels; - / value / + row under them
PICKER_X = (CENTER - 400, CENTER, CENTER + 400)     # rounds, bankroll, table max (centers)
LIMITS_Y = 236                  # 'Bets $100 to $1,000 (1 to 10 units of 1% of the bankroll)' under the pickers
RUN_BUTTON = (CENTER - 170, 266, 340, 50)
PROGRESS = pygame.Rect(CENTER - 300, 330, 600, 16)
TABLE_Y = 372                   # results: header row, then one row per bot
ROW_HEIGHT = 40
COLUMNS = (("Bot", 110), ("$ per 100 hands", 300), ("Edge (95% range)", 505), ("Avg bet", 660), ("Rounds", 770),
           ("Hands", 870), ("W / L / P", 1010), ("Bankroll", 1160))     # (header, center x)
# Rounds vs hands: a split turns one round into two hands, so bots that split show more hands than rounds
NOTE_Y = 586
FOOTNOTE_Y = 614
BACK_BUTTON = (40, 650, 160, 50)
CHART_BUTTON = (WINDOW_WIDTH - 40 - 220, 650, 220, 50)
# Expected vs actual chart (BJ-62), in place of the results table: net $ per bot, actual and expected
CHART_PANEL = pygame.Rect(40, 350, WINDOW_WIDTH - 80, 290)
CHART = pygame.Rect(150, 400, WINDOW_WIDTH - 230, 200)
LEGEND_GAP = 22                 # between bot names in the chart's color key
KEY_LINE = 18                   # color swatch before each bot name


def money(amount):
    # +$4.21 / -$56.73
    return f"{'+' if amount >= 0 else '-'}${abs(amount):,.2f}"


def dollars(amount):
    # $100 / $10,000 / 'Unlimited' (None)
    return "Unlimited" if amount is None else f"${amount:,}"


def bankroll_cell(result):
    # How the bot's money ended up: '$1,780', 'Broke' (the Rounds column shows when), or with an unlimited
    # bankroll what it would have made: '+$2,340' / '-$1,120'
    if result["broke_round"] is not None:
        return "Broke"
    if result["final_bankroll"] is None:
        sign = "+" if result["net"] >= 0 else "-"
        return f"{sign}${abs(result['net']):,.0f}"
    return f"${result['final_bankroll']:,.0f}"


def bankroll_color(result):
    # Red when broke or (unlimited) down money, green when (unlimited) up, white for a final bankroll
    if result["broke_round"] is not None:
        return RED
    if result["final_bankroll"] is None:
        return RESULT_COLORS["WIN"] if result["net"] >= 0 else RED
    return WHITE


class Picker:
    # A '-  value  +' row under a label, choosing one of `choices` (shown with `show`)

    def __init__(self, label, choices, x, show, index=0):
        # Buttons either side of the value, centered on x
        self.label, self.choices, self.x, self.show, self.index = label, choices, x, show, index
        self.minus = Button((x - 150, PICKERS_Y + 24, 60, 50), "-")
        self.plus = Button((x + 90, PICKERS_Y + 24, 60, 50), "+")

    @property
    def value(self):
        # The picked choice
        return self.choices[self.index]

    def step(self, change):
        # The next smaller / bigger choice, staying in range
        self.index = max(0, min(self.index + change, len(self.choices) - 1))

    def handle_click(self, event):
        # True if - or + was clicked (and the choice changed)
        for button, change in ((self.minus, -1), (self.plus, +1)):
            if button.is_clicked(event):
                self.step(change)
                return True
        return False

    def set_enabled(self, idle):
        # - / + only while no run is going, and not past either end
        self.minus.enabled = idle and self.index > 0
        self.plus.enabled = idle and self.index < len(self.choices) - 1

    def draw(self, surface, mouse):
        # Label, value and the two buttons
        draw_text(surface, self.label, (self.x, PICKERS_Y), TEXT_SIZE, GOLD, center=True)
        draw_text(surface, self.show(self.value), (self.x, PICKERS_Y + 49), TEXT_SIZE + 6, WHITE, center=True)
        self.minus.draw(surface, mouse)
        self.plus.draw(surface, mouse)


def result_cells(result):
    # One results row as text: bot, $ per 100 hands (+/- range), edge (+/- range), avg bet, rounds played,
    # hands, W / L / P, how the bankroll ended up
    return (result["bot"],
            f"{money(result['per_100_hands'])} ± ${result['per_100_hands_range']:.2f}",
            f"{result['edge'] * 100:+.2f}% ± {result['edge_range'] * 100:.2f}%",
            f"${result['avg_bet']:.2f}",
            f"{result['rounds']:,}",
            f"{result['hands']:,}",
            f"{result[WINS]:,} / {result[LOSSES]:,} / {result[PUSHES]:,}",
            bankroll_cell(result))


class SimulationScreen(Screen):
    # SIMULATION (BJ-48): bots only, no drawing of cards. Every bot in the roster plays alone at its own
    # table for 10,000+ rounds, on the same shoes (one seed per run) and the decks picked on setup, then the
    # table shows each bot's average result per 100 hands: the counters (Hi-Lo, KO) come out ahead, the
    # others behind. Runs ROUNDS_PER_FRAME rounds a frame with a progress bar, so the window never freezes.
    # Each bot starts with the picked bankroll (unlimited by default; a bot that goes broke stops there)
    # and bets under the picked table max.
    #   - / +, Left / Right   rounds per bot (10,000 / 25,000 / 50,000 / 100,000)
    #   - / +                 starting bankroll ($100 / $1,000 / $10,000 / unlimited), table max ($50 to $10,000)
    #   Run, Enter            start (or start over)
    #   Chart / Table, G      after a run: each bot's actual net $ against its expected net $ (bet x edge),
    #                         round by round (BJ-62), in place of the results table, and back
    #   Back, Esc, Backspace  back to setup (stops a run)

    title = "Simulation mode"

    def __init__(self, app):
        # Rounds - / +, Run and Back; results fill in as each bot finishes
        super().__init__(app)
        self.rounds_picker = Picker("Rounds per bot", ROUND_CHOICES, PICKER_X[0], lambda n: f"{n:,}")
        self.bankroll_picker = Picker("Starting bankroll", BANKROLL_CHOICES, PICKER_X[1], dollars, DEFAULT_BANKROLL)
        self.max_bet_picker = Picker("Table max", MAX_BET_CHOICES, PICKER_X[2], dollars)
        self.pickers = (self.rounds_picker, self.bankroll_picker, self.max_bet_picker)
        self.minus, self.plus = self.rounds_picker.minus, self.rounds_picker.plus     # Left / Right keys
        self.run_button = Button(RUN_BUTTON, "Run (Enter)")
        self.back = Button(BACK_BUTTON, "Back")
        self.chart_button = Button(CHART_BUTTON, "Chart (G)")
        self.show_chart = False                         # the chart instead of the results table
        self.histories = []                             # (actual, expected) per finished bot, for the chart
        self.chart_every = 1                            # the chart keeps every n-th round
        self.results = []                               # summarize() dicts, in roster order
        self.waiting = []                               # bot classes still to run
        self.current = None                             # the Simulation running now
        self.seed = None

    @property
    def rounds(self):
        # Rounds per bot for the next run
        return self.rounds_picker.value

    @property
    def bankroll(self):
        # Each bot's starting bankroll for the next run (None = unlimited)
        return self.bankroll_picker.value

    @property
    def max_bet(self):
        # The table maximum for the next run (never under the minimum: then everyone flat-bets)
        return max(self.max_bet_picker.value, self.min_bet)

    @property
    def min_bet(self):
        # The bet unit for the next run: 1% of the bankroll (the game's $10 when it's unlimited)
        return bet_unit(self.bankroll)

    def limits_text(self):
        # e.g. 'Bets $100 to $1,000: 1 to 10 units (a unit is 1% of the bankroll)'
        units = self.max_bet // self.min_bet
        text = f"Bets ${self.min_bet:,} to ${self.max_bet:,}: 1 to {units:,} unit{'s' if units != 1 else ''}"
        if units == 1:
            text += ", so the counters can't raise their bets"
        if self.bankroll is not None:
            text += " (a unit is 1% of the bankroll)"
        return text

    def decks(self):
        # Decks in the shoe: whatever the setup screen has picked
        return self.app.screens[SETUP].decks

    def running(self):
        # True while bots are still playing
        return self.current is not None or bool(self.waiting)

    def enter(self):
        # A fresh page: no results until you press Run
        super().enter()
        self.stop()
        self.results = []
        self.histories = []
        self.show_chart = False
        self.update_buttons()

    def stop(self):
        # Drops any run in progress
        self.waiting = []
        self.current = None

    def start(self):
        # Every bot from the roster, one after another, all on the same shoes
        self.results = []
        self.histories = []
        self.show_chart = False
        self.chart_every = chart_every(self.rounds)
        self.waiting = list(BOTS.values())
        self.current = None
        self.seed = self.app.seed if self.app.seed is not None else random.randrange(10 ** 9)   # --seed: same run
        self.update_buttons()

    def change_rounds(self, step):
        # Left / Right: the next smaller / bigger choice in ROUND_CHOICES
        self.rounds_picker.step(step)
        self.update_buttons()

    def update_buttons(self):
        # Can't change the settings or start again while a run is going
        idle = not self.running()
        for picker in self.pickers:
            picker.set_enabled(idle)
        self.run_button.enabled = idle
        self.run_button.label = "Run again (Enter)" if self.results and idle else "Run (Enter)"
        self.chart_button.enabled = idle and bool(self.histories)
        self.chart_button.label = "Table (G)" if self.show_chart else "Chart (G)"

    # Frame hooks

    def handle_event(self, event):
        # - / + and the arrow keys, Run / Enter, Back / Backspace (Esc is handled by the app)
        is_key = event.type == pygame.KEYDOWN
        if self.back.is_clicked(event) or (is_key and event.key == pygame.K_BACKSPACE):
            self.stop()
            self.app.change_state(SETUP)
        elif self.run_button.is_clicked(event) or (is_key and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
                                                   and self.run_button.enabled):
            self.start()
        elif self.chart_button.is_clicked(event) or (is_key and event.key == pygame.K_g
                                                     and self.chart_button.enabled):
            self.show_chart = not self.show_chart
            self.update_buttons()
        elif is_key and event.key == pygame.K_LEFT and self.minus.enabled:
            self.change_rounds(-1)
        elif is_key and event.key == pygame.K_RIGHT and self.plus.enabled:
            self.change_rounds(+1)
        elif any(picker.handle_click(event) for picker in self.pickers):
            self.update_buttons()

    def update(self, dt):
        # One slice of the run: up to ROUNDS_PER_FRAME rounds for the bot playing now, then the next bot
        if not self.running():
            return
        if self.current is None:
            self.current = Simulation(self.waiting.pop(0), num_decks=self.decks(), seed=self.seed,
                                      bankroll=self.bankroll, max_bet=self.max_bet)
        self.current.run(min(ROUNDS_PER_FRAME, self.rounds - self.current.rounds))
        if self.current.rounds >= self.rounds or self.current.is_broke():
            self.results.append(self.current.results())
            self.histories.append(self.current.history(self.chart_every))
            self.current = None
            if not self.waiting:
                random.seed()                           # done: the game's shoes go back to being unpredictable
        self.update_buttons()

    def progress(self):
        # (fraction done, e.g. 'Hi-Lo: 4,200 / 10,000 rounds') for the progress bar
        total = self.rounds * len(BOTS)
        done = len(self.results) * self.rounds + (self.current.rounds if self.current else 0)  # finished bots count in full
        name = self.current.bot.strategy if self.current else "starting"
        played = self.current.rounds if self.current else 0
        return done / total, f"{name}: {played:,} / {self.rounds:,} rounds"

    def draw(self, surface):
        # Settings line, rounds picker, Run, progress bar, the results table and its notes
        super().draw(surface)
        mouse = self.app.mouse_pos()
        draw_text(surface, f"Bots only, no cards drawn · every bot plays alone on the same shoes · "
                           f"{self.decks()} deck{'s' if self.decks() != 1 else ''} (pick on setup)",
                  (CENTER, SUBTITLE_Y), SMALL_SIZE, GRAY, center=True)

        for picker in self.pickers:
            picker.draw(surface, mouse)
        draw_text(surface, self.limits_text(), (CENTER, LIMITS_Y), SMALL_SIZE, GRAY, center=True)
        for button in (self.run_button, self.back, self.chart_button):
            button.draw(surface, mouse)

        if self.running():
            fraction, text = self.progress()
            draw_rect(surface, SHOE_LEFT, PROGRESS, border_radius=PROGRESS.height // 2)
            done = PROGRESS.copy()
            done.width = max(round(PROGRESS.width * fraction), PROGRESS.height)
            draw_rect(surface, SHOE_DEALT, done, border_radius=PROGRESS.height // 2)
            draw_text(surface, text, (CENTER, PROGRESS.bottom + 6), SMALL_SIZE, GRAY, center=True)
        elif not self.results:
            draw_text(surface, "Press Run to see how each bot does over many rounds",
                      (CENTER, TABLE_Y + 60), TEXT_SIZE, GRAY, center=True)
        if self.show_chart:
            self.draw_chart(surface)
        elif self.results:
            self.draw_results(surface)

    def draw_results(self, surface):
        # One row per finished bot; $ per 100 hands in green when it wins money, red when it loses
        top = TABLE_Y + (24 if self.running() else 0)          # room for the progress text while running
        panel = pygame.Rect(40, top - 22, WINDOW_WIDTH - 80, ROW_HEIGHT * (len(BOTS) + 1) + 8)
        draw_rect(surface, FELT_DARK, panel, border_radius=12)
        unlimited = self.results[0]["start_bankroll"] is None
        for header, x in COLUMNS:
            if header == "Bankroll" and unlimited:
                header = "Net won"                              # nothing to end with: what it would have made
            draw_text(surface, header, (x, top), SMALL_SIZE, GRAY, center=True)
        for row, result in enumerate(self.results, start=1):
            y = top + row * ROW_HEIGHT
            winning = result["per_100_hands"] > 0
            broke = result["broke_round"] is not None
            colors = (GOLD, RESULT_COLORS["WIN"] if winning else RED, WHITE, WHITE, RED if broke else WHITE,
                      WHITE, WHITE, bankroll_color(result))
            sizes = (TEXT_SIZE,) + (SMALL_SIZE + 2,) * (len(COLUMNS) - 1)   # bot names a bit bigger
            for text, color, size, (_, x) in zip(result_cells(result), colors, sizes, COLUMNS):
                draw_text(surface, text, (x, y), size, color, center=True)
        if not self.running():
            draw_text(surface, "Counting bots (Hi-Lo, KO) bet more when the count is high: that's their edge, "
                               "but it takes many rounds (and a big enough bankroll) to show.", (CENTER, NOTE_Y),
                      SMALL_SIZE, WHITE, center=True)
            footnote = "± is a 95% range: if two ranges overlap, run more rounds to tell those bots apart."
            if any(result["broke_round"] is not None for result in self.results):
                footnote = "A bot that went broke stopped there: its numbers cover only the rounds it played."
            draw_text(surface, footnote, (CENTER, FOOTNOTE_Y), SMALL_SIZE, GRAY, center=True)

    def chart_series(self):
        # One chart series per finished bot (ev_chart.py), in its seat color from the game (you are color 0)
        return [{"color": SERIES_COLORS[(row + 1) % len(SERIES_COLORS)], "actual": actual, "expected": expected}
                for row, (actual, expected) in enumerate(self.histories)]

    def draw_chart(self, surface):
        # Every bot's net $ (solid) against what its bets and the edge expected (dashed), with a color key.
        # Over a long run the solid lines close in on the dashed ones: what's left between them is luck
        series = self.chart_series()
        rounds = max(result["rounds"] for result in self.results)
        histories = [s["actual"] for s in series] + [s["expected"] for s in series]
        draw_ev_chart(surface, CHART_PANEL, CHART, series, "Net $ by round", 0, f"round {rounds:,}",
                      step=nice_step(histories), floor=None)
        right = CHART_PANEL.right - 16
        for result, s in reversed(list(zip(self.results, series))):       # color key, right to left
            name_width = text_size(result["bot"], SMALL_SIZE)[0]
            draw_text(surface, result["bot"], (right - name_width, CHART_PANEL.top + 36), SMALL_SIZE, WHITE)
            key_y = CHART_PANEL.top + 36 + SMALL_SIZE // 3
            key_right = right - name_width - 6
            draw_line(surface, s["color"], (key_right - KEY_LINE, key_y), (key_right, key_y), 4)
            right -= name_width + KEY_LINE + 6 + LEGEND_GAP
