import pygame

from blackjack.constants import MAX_BET, MIN_BET
from blackjack.game.betting import is_valid_bet
from blackjack.ui.draw import draw_text
from blackjack.ui.screens.base import Screen
from blackjack.ui.settings import GOLD, RED, TEXT_SIZE, TITLE_SIZE, WHITE, WINDOW_WIDTH
from blackjack.ui.states import SUMMARY


class BettingScreen(Screen):
    # BETTING: pick a bet, then deal. BJ-27 replaces the keys with a bet box and chip buttons
    #   Up / Down   bet +/- $10      Enter   deal      C   cash out

    title = "Place your bet"

    def __init__(self, app):
        super().__init__(app)
        self.bet = MIN_BET

    def you(self):
        return self.app.table.players[0]

    def enter(self):
        super().enter()
        self.bet = max(MIN_BET, min(self.bet, MAX_BET, self.you().bankroll))   # keep last bet if still valid

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        top = min(MAX_BET, self.you().bankroll)
        if event.key == pygame.K_UP:
            self.bet = min(self.bet + MIN_BET, top)
        elif event.key == pygame.K_DOWN:
            self.bet = max(self.bet - MIN_BET, MIN_BET)
        elif event.key == pygame.K_c:
            self.app.change_state(SUMMARY)
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if not is_valid_bet(self.bet, self.you().bankroll):
                self.message = f"Bet must be ${MIN_BET}-${top}"
                return
            self.app.table.take_bets({self.you(): self.bet})    # bots bet at the same time
            self.app.follow_table()

    def draw(self, surface):
        super().draw(surface)
        x = WINDOW_WIDTH // 2
        for row, player in enumerate(self.app.table.players):
            draw_text(surface, f"{player.name}: ${player.bankroll:,.0f}", (x, 160 + row * 36), TEXT_SIZE, WHITE,
                      center=True)
        draw_text(surface, f"${self.bet}", (x, 380), TITLE_SIZE, GOLD, center=True)
        draw_text(surface, "Up / Down to change · Enter to deal · C to cash out", (x, 450), TEXT_SIZE, WHITE,
                  center=True)
        if self.message:
            draw_text(surface, self.message, (x, 500), TEXT_SIZE, RED, center=True)
