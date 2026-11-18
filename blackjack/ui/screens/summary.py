import pygame

from blackjack.constants import LOSSES, PUSHES, WINS
from blackjack.ui.draw import draw_text
from blackjack.ui.screens.base import Screen
from blackjack.ui.settings import GOLD, WHITE, WINDOW_WIDTH
from blackjack.ui.states import SETUP


class SummaryScreen(Screen):
    # SUMMARY: every seat (including ones that went broke) ranked by final bankroll.
    #   Enter   new game      Esc   quit. BJ-32 adds the bankroll chart
    title = "Session summary"

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.app.table = None
            self.app.change_state(SETUP)

    def draw(self, surface):
        super().draw(surface)
        font, x = self.app.text_font, WINDOW_WIDTH // 2
        stats = sorted(self.app.table.session_stats(), key=lambda s: s["bankroll"], reverse=True)
        for row, s in enumerate(stats):
            line = (f"{row + 1}. {s['name']}: ${s['bankroll']:,.0f}   net {s['net']:+,.0f}   "
                    f"W/L/P {s[WINS]}/{s[LOSSES]}/{s[PUSHES]}   "
                    f"{s['hands_played']} hand{'' if s['hands_played'] == 1 else 's'}")
            draw_text(surface, font, line, (x, 170 + row * 44), WHITE, center=True)
        draw_text(surface, font, "Enter: new game · Esc: quit", (x, 560), GOLD, center=True)
