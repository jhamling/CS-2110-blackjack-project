import pygame

from blackjack.ui.screens.base import Screen
from blackjack.ui.screens.round import draw_table
from blackjack.ui.states import BETTING, SUMMARY


class ResultsScreen(Screen):
    # RESULTS: every hand shows WIN / LOSS / PUSH and the $ amount (drawn by draw_table).
    #   Enter   next round      X   cash out      (C shows / hides the count, BJ-30)
    # A player who can't cover the minimum bet goes straight to the summary. BJ-32 adds buttons
    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_x):
            table = self.app.table
            you = table.players[0]
            table.end_round()                       # clears hands, drops broke seats, reshuffles at the cut card
            broke = you not in table.players
            if broke or event.key == pygame.K_x:
                self.app.change_state(SUMMARY)
            else:
                self.app.change_state(BETTING)

    def draw(self, surface):
        draw_table(self, surface, "Enter: next round · X: cash out")
