import pygame

from blackjack.constants import MAX_BET, MIN_BET
from blackjack.game.betting import bet_problem, is_valid_bet
from blackjack.ui.count_panel import draw_count_panel
from blackjack.ui.draw import draw_text
from blackjack.ui.decision_view import draw_bet_view
from blackjack.ui.edge_panel import draw_edge_panel, edge_color, ev_text, seat_ev
from blackjack.ui.screens.base import Screen
from blackjack.ui.settings import (GOLD, GRAY, RED, REVEAL_DELAY, SMALL_SIZE, TEXT_SIZE, WHITE,
                                   WINDOW_WIDTH)
from blackjack.ui.states import SUMMARY
from blackjack.ui.widgets import Button, TextBox

CENTER = WINDOW_WIDTH // 2
CHIPS = (10, 25, 50)            # chip buttons add this much to the bet (the max bet is $100)

# Layout (1280x720 canvas)
TABLE_Y = 106                   # seat table: header row, then one row per seat
ROW_HEIGHT = 34                 # 5 seats (you + every bot) fit above the bet box
NAME_X, BANKROLL_X, BET_X, EXPECTED_X = 410, 620, 730, 830     # Expected only while the edge is on
NO_EXPECTED_SHIFT = 50          # without the Expected column the others move right, to stay centered
BOX_Y = 372                     # well below the 5th seat row (you + every bot)
CHIPS_Y = 450
DEAL_Y = 520
CASH_OUT_Y = 588
HINT_Y = 662                    # above the toolbar
CHIP_WIDTH, CHIP_GAP = 130, 16


class BettingScreen(Screen):
    # BETTING (BJ-27): type a bet or build it with chips, then Deal.
    #   Bet box       digits only; always focused (the only text box). Up / Down: +/- $10
    #   Chips         +$10 / +$25 / +$50 (never past the most you can bet), Clear empties the box
    #   Deal          disabled until the bet is valid ($10 to the smaller of $100 and your bankroll);
    #                 Enter does the same. Locks your bet in: the bots choose theirs, every bet shows
    #                 for REVEAL_DELAY seconds, then the deal starts (Enter / Deal again to skip the wait)
    #   Cash out      ends the session (or X)
    # Panels, each turned on and off with its key or its chip on the toolbar along the bottom (the app
    # handles both):
    #   C  Count      top left (BJ-30)
    #   V  Bot view   top right, like in a round: why each bot bets what it does (BJ-56); its math shows
    #                 the count, so it hides with it
    #   E  Edge       right, under the bot view: the shoe edge, plus an Expected column (bet x edge) in the seat table
    #                 (BJ-62); off to start, and hides with the count

    title = "Place your bet"

    def __init__(self, app):
        # The bet box, chip buttons, Clear, Deal and Cash out
        super().__init__(app)
        self.bet_box = TextBox((CENTER - 100, BOX_Y, 200, 56), max_length=len(str(MAX_BET)), digits_only=True,
                               placeholder="Amount")
        left = CENTER - (len(CHIPS) + 1) * (CHIP_WIDTH + CHIP_GAP) // 2 + CHIP_GAP // 2
        self.chips = [Button((left + i * (CHIP_WIDTH + CHIP_GAP), CHIPS_Y, CHIP_WIDTH, 50), f"+${amount}")
                      for i, amount in enumerate(CHIPS)]
        self.clear = Button((left + len(CHIPS) * (CHIP_WIDTH + CHIP_GAP), CHIPS_Y, CHIP_WIDTH, 50), "Clear")
        self.deal_button = Button((CENTER - 170, DEAL_Y, 340, 55), "Deal")
        self.cash_out = Button((CENTER - 170, CASH_OUT_Y, 340, 50), "Cash out")
        self.last_bet = MIN_BET
        self.locked = False             # True once you've locked in, while the bots' bets show
        self.timer = 0.0

    def you(self):
        # The human player (always seat 0)
        return self.app.table.players[0]

    def enter(self):
        # A new round: unlocked, the bet box starts at your last bet if you can still afford it
        super().enter()
        self.locked = False
        self.timer = 0.0
        self.bet_box.text = str(max(MIN_BET, min(self.last_bet, self.top())))   # last bet, if still allowed
        self.bet_box.error = ""
        self.bet_box.focused = True
        self.update_buttons()

    # The bet

    @property
    def bet(self):
        # The amount in the box; 0 when it's empty or somehow not a number (the box only takes digits,
        # but int() is guarded anyway, so the screen can't crash on bad text, BJ-34)
        try:
            return int(self.bet_box.text)
        except ValueError:
            return 0

    @bet.setter
    def bet(self, amount):
        # Puts an amount in the box (0 empties it) and clears any error
        self.bet_box.text = str(amount) if amount > 0 else ""
        self.bet_box.error = ""

    def top(self):
        # Most you can bet right now (whole dollars)
        return int(min(MAX_BET, self.you().bankroll))

    def bet_is_valid(self):
        # True if the bet in the box can be placed
        return is_valid_bet(self.bet, self.you().bankroll)

    def problem(self):
        # What's wrong with the bet in the box, or "" (BJ-33). An empty box is "Enter a bet", a 0 is too small
        return bet_problem(self.bet if self.bet_box.text else None, self.you().bankroll)

    def add(self, amount):
        # A chip or Up: never past the most you can bet; says why when it stops there
        if self.bet + amount > self.top():
            problem = bet_problem(self.bet + amount, self.you().bankroll)
            self.bet = self.top()
            self.bet_box.show_error(problem)
        else:
            self.bet = self.bet + amount

    def update_buttons(self):
        # Grays out what can't be used right now (everything but Deal once you've locked in)
        editing = not self.locked
        for chip in self.chips:
            chip.enabled = editing and self.bet < self.top()
        self.clear.enabled = editing and self.bet > 0
        self.deal_button.enabled = self.locked or self.bet_is_valid()
        self.cash_out.enabled = editing

    def lock_in(self):
        # Places your bet (if valid); the bots choose theirs and every bet shows for a moment
        if not self.bet_is_valid():
            self.bet_box.show_error(self.problem())
            return
        self.last_bet = self.bet
        self.app.table.take_bets({self.you(): self.bet})    # the bots choose their bets now
        self.locked = True
        self.timer = 0.0
        self.update_buttons()

    def start_deal(self):
        # Done showing the bets: on to dealing
        self.locked = False
        self.app.follow_table()

    # Frame hooks

    def handle_event(self, event):
        # Chips, Clear, Deal / Enter, Up / Down, typing in the bet box, Cash out / X
        is_enter = event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
        if self.locked:
            if is_enter or self.deal_button.is_clicked(event):
                self.start_deal()                           # skip the wait
            return
        if self.cash_out.is_clicked(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_x):
            self.app.change_state(SUMMARY)
            return
        self.bet_box.handle_event(event)
        self.bet_box.focused = True                         # the only text box: buttons mustn't unfocus it
        for chip, amount in zip(self.chips, CHIPS):
            if chip.is_clicked(event):
                self.add(amount)
        if self.clear.is_clicked(event):
            self.bet = 0
        elif self.deal_button.is_clicked(event) or is_enter:
            self.lock_in()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_UP:
            self.add(MIN_BET)
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_DOWN:
            self.bet = max(self.bet - MIN_BET, MIN_BET)
        self.update_buttons()

    def update(self, dt):
        # Keeps the buttons current, and starts the deal once the bets have shown long enough
        self.update_buttons()
        if self.locked:
            self.timer += dt
            if self.timer >= self.app.delay(REVEAL_DELAY):
                self.start_deal()

    def draw(self, surface):
        # Count panel, every seat's bankroll and bet, the bet box, buttons and a hint line
        super().draw(surface)
        mouse = self.app.mouse_pos()
        draw_count_panel(surface, self.app.table, self.app.show_count, quiz=self.app.quiz_hides_count())
        if self.app.edge_visible():
            draw_edge_panel(surface, self.app.table)
        if self.app.show_decisions and self.app.count_visible():    # its math shows the count
            draw_bet_view(surface, self.app.table)
        self.draw_seats(surface)
        self.app.draw_toolbar(surface)

        draw_text(surface, f"Your bet (${MIN_BET}-${self.top()})", (CENTER, BOX_Y - 20), TEXT_SIZE, GOLD,
                  center=True)
        self.bet_box.draw(surface)
        for button in (*self.chips, self.clear, self.deal_button, self.cash_out):
            button.draw(surface, mouse)

        if self.locked:
            hint, color = "Bets are in. Dealing... (Enter to skip)", GOLD
        elif self.message:
            hint, color = self.message, RED
        elif not self.bet_is_valid() and self.bet_box.text and not self.bet_box.error:
            hint, color = self.problem(), RED                   # says what's wrong while you type (BJ-33)
        elif not self.bet_is_valid():
            hint, color = f"Enter a bet from ${MIN_BET} to ${self.top()} to deal", GRAY
        else:
            hint, color = "Enter or Deal to lock in your bet · X to cash out", GRAY
        draw_text(surface, hint, (CENTER, HINT_Y), SMALL_SIZE, color, center=True)

    def draw_seats(self, surface):
        # Name / bankroll / bet for every seat, and with the edge on what each bet expects to win or lose.
        # Before you lock in, the bots' bets are previews (gray)
        show_expected = self.app.edge_visible()
        shift = 0 if show_expected else NO_EXPECTED_SHIFT
        name_x, bankroll_x, bet_x = NAME_X + shift, BANKROLL_X + shift, BET_X + shift
        draw_text(surface, "Bankroll", (bankroll_x, TABLE_Y), SMALL_SIZE, GRAY, center=True)
        draw_text(surface, "Bet", (bet_x, TABLE_Y), SMALL_SIZE, GRAY, center=True)
        if show_expected:
            draw_text(surface, "Expected", (EXPECTED_X, TABLE_Y), SMALL_SIZE, GRAY, center=True)
        for row, player in enumerate(self.app.table.players):
            y = TABLE_Y + (row + 1) * ROW_HEIGHT
            color = GOLD if row == 0 else WHITE
            top = y - TEXT_SIZE // 3
            draw_text(surface, player.name, (name_x, top), TEXT_SIZE, color)
            draw_text(surface, f"${player.bankroll:,.0f}", (bankroll_x, y), TEXT_SIZE, WHITE, center=True)
            if self.locked:
                bet, bet_color = (f"${player.hands[0].bet:,.0f}", GOLD) if player.hands else ("sits out", GRAY)
            elif row == 0:
                bet, bet_color = (f"${self.bet:,}" if self.bet else "-"), WHITE
            else:
                # What the bot would bet at this count (BJ-62), in gray until it's placed when you lock in
                bet, bet_color = f"${self.app.table.preview_bet(player):,.0f}", GRAY
            draw_text(surface, bet, (bet_x, y), TEXT_SIZE, bet_color, center=True)
            if show_expected:
                ev = seat_ev(self.app.table, player, self.bet if row == 0 and self.bet_is_valid() else None)
                text, ev_color = (ev_text(ev), edge_color(ev)) if ev is not None else ("-", GRAY)
                draw_text(surface, text, (EXPECTED_X, y), SMALL_SIZE + 2, ev_color, center=True)
