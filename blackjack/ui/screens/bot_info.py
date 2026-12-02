import pygame

from blackjack.players.roster import BOTS
from blackjack.ui.draw import draw_paragraph, draw_text
from blackjack.ui.screens.base import Screen
from blackjack.ui.settings import GOLD, GRAY, RED, TEXT_SIZE, WHITE, WINDOW_WIDTH
from blackjack.ui.states import SETUP
from blackjack.ui.widgets import Button

# What each bot does, one entry per roster key. Edges are from simulate.py (README, "The bots"):
# 1,000,000 rounds per bot, 6 decks, seed 1, with double down and Hi-Lo deviations.
BOT_PAGES = {
    "mimic": {
        "plays": "Copies the dealer: hits below 17 and stands on 17 or more. Never doubles or splits.",
        "bets": "Always the table minimum ($10).",
        "counting": "None. It ignores every card that's already been played.",
        "edge": -5.67, "edge_range": 0.19, "per_100": -56.73,
    },
    "basic": {
        "plays": "Follows the basic strategy chart: looks up its hand (pairs, then soft, then hard totals) "
                 "against the dealer's up card. Doubles 9-11 and splits pairs like A,A and 8,8.",
        "bets": "Always the table minimum ($10).",
        "counting": "None. It plays every shoe exactly the same way.",
        "edge": -0.11, "edge_range": 0.20, "per_100": -1.18,
    },
    "hilo": {
        "plays": "The same chart as Basic, but changes 4 plays when the count says to, e.g. stands on "
                 "16 vs 10 at a true count of 0 or more.",
        "bets": "1 unit ($10) at a true count of +1 or less, then one unit per point of true count, "
                "up to 5 units ($50, the table max).",
        "counting": "Hi-Lo: every card it sees adds +1 (2-6), 0 (7-9) or -1 (10, face cards, Ace) to the "
                    "running count. Running count / decks left = true count. High counts mean lots of "
                    "10s and Aces are left, which favors the player.",
        "edge": 0.41, "edge_range": 0.24, "per_100": 5.99,
    },
    "ko": {
        "plays": "The same chart as Basic, with no count-based changes (K-O Rookie, from the book "
                 "Knock-Out Blackjack).",
        "bets": "1 unit ($10) below the key count, 5 units ($50) at or above it. The key count depends on "
                "the decks, e.g. -4 for 6 decks, +1 for 2.",
        "counting": "Knock-Out: like Hi-Lo, but 7s count +1. It starts at 4 - 4 x decks (-20 for 6) and uses "
                    "the running count as is, with no true count.",
        "edge": 0.48, "edge_range": 0.26, "per_100": 10.14,
    },
}

COLUMN_WIDTH = 296              # 4 columns of 320 on the 1280 canvas, with a gap between
TEXT = 21                       # paragraph text size on this page
# Layout (y positions on the 1280x720 canvas)
NAME_Y = 125                    # each bot's name
SECTIONS_Y = 155                # Plays / Bets / Counting paragraphs start here
EDGE_Y = 590                    # simulated edge
PER_100_Y = 622                 # $ per 100 rounds
FOOTNOTE_Y = 675
BACK_BUTTON = (40, 650, 160, 50)


class BotInfoScreen(Screen):
    # BOT_INFO: how each bot plays, bets and counts, and its edge from the simulation.
    #   Back button / Backspace   back to setup
    title = "How the bots play"

    def __init__(self, app):
        # Just the Back button; the pages come from BOT_PAGES
        super().__init__(app)
        self.back = Button(BACK_BUTTON, "Back")

    def handle_event(self, event):
        # Back button or Backspace returns to setup
        if self.back.is_clicked(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_BACKSPACE):
            self.app.change_state(SETUP)

    def draw(self, surface):
        # One column per bot: how it plays, bets and counts, and its simulated edge
        super().draw(surface)
        width = WINDOW_WIDTH // len(BOT_PAGES)
        for column, (key, page) in enumerate(BOT_PAGES.items()):
            center = column * width + width // 2
            left = center - COLUMN_WIDTH // 2
            draw_text(surface, BOTS[key].strategy, (center, NAME_Y), TEXT_SIZE + 6, GOLD, center=True)
            y = SECTIONS_Y
            for heading in ("plays", "bets", "counting"):
                draw_text(surface, f"{heading.capitalize()}:", (left, y), TEXT, GOLD)
                y = draw_paragraph(surface, page[heading], (left, y + 24), TEXT, WHITE, COLUMN_WIDTH) + 10
            edge_color = GOLD if page["edge"] > 0 else RED
            draw_text(surface, f"Edge {page['edge']:+.2f}%  (± {page['edge_range']:.2f}%)",
                      (center, EDGE_Y), TEXT_SIZE + 4, edge_color, center=True)
            draw_text(surface, f"of each bet · about {'+' if page['per_100'] > 0 else '-'}"
                      f"${abs(page['per_100']):.0f} per 100 rounds at $10", (center, PER_100_Y), TEXT - 3, GRAY,
                      center=True)
        draw_text(surface, "Edges from simulate.py: 1,000,000 rounds per bot, 6 decks. Short games are mostly luck.",
                  (WINDOW_WIDTH // 2 + 90, FOOTNOTE_Y), TEXT, GRAY, center=True)
        self.back.draw(surface, self.app.mouse_pos())
