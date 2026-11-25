import pygame

from blackjack.game.seating import create_table
from blackjack.players.roster import BOTS
from blackjack.ui.draw import draw_paragraph, draw_text
from blackjack.ui.screens.base import Screen
from blackjack.ui.settings import GOLD, GRAY, RED, SMALL_SIZE, TEXT_SIZE, WHITE, WINDOW_WIDTH
from blackjack.ui.states import BETTING, BOT_INFO
from blackjack.ui.widgets import Button

BOT_KEYS = {pygame.K_1: "mimic", pygame.K_2: "basic", pygame.K_3: "hilo"}

DESCRIPTION = (
    "Blackjack against the dealer, with card-counting bots at your table. You and up to three bots each "
    "play your own hand against the dealer, dealt from the same shoe. You never play against the bots "
    "directly: everyone starts with $1,000 and you compare bankrolls when you cash out. Can you beat "
    "the Hi-Lo bot, which counts every card?"
)


class SetupScreen(Screen):
    # SETUP: what the game is, which bots sit down, how many decks. BJ-26 replaces the keys with buttons
    #   1 / 2 / 3   toggle Mimic / Basic / Hi-Lo      Up / Down   decks (1-8)      Enter   start
    #   "How the bots work" button or I   bot info page

    title = "Blackjack"

    def __init__(self, app):
        super().__init__(app)
        self.chosen = set(BOTS)         # all bots by default
        self.decks = 6
        self.info_button = Button((WINDOW_WIDTH // 2 - 170, 525, 340, 50), "How the bots work")

    def handle_event(self, event):
        if self.info_button.is_clicked(event):
            self.app.change_state(BOT_INFO)
            return
        if event.type != pygame.KEYDOWN:
            return
        if event.key in BOT_KEYS:
            self.chosen ^= {BOT_KEYS[event.key]}
        elif event.key == pygame.K_UP:
            self.decks = min(self.decks + 1, 8)
        elif event.key == pygame.K_DOWN:
            self.decks = max(self.decks - 1, 1)
        elif event.key == pygame.K_i:
            self.app.change_state(BOT_INFO)
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            try:
                self.app.table = create_table([key for key in BOTS if key in self.chosen], num_decks=self.decks)
            except ValueError as error:
                self.message = str(error)
                return
            self.app.change_state(BETTING)

    def draw(self, surface):
        super().draw(surface)
        x = WINDOW_WIDTH // 2
        draw_paragraph(surface, DESCRIPTION, (x, 108), SMALL_SIZE + 3, WHITE, 960, center=True)
        draw_text(surface, "Who sits at the table?", (x, 260), TEXT_SIZE, GOLD, center=True)
        for row, (key, bot_class) in enumerate(BOTS.items()):
            mark = "[x]" if key in self.chosen else "[  ]"
            color = WHITE if key in self.chosen else GRAY
            draw_text(surface, f"{row + 1}   {mark}  {bot_class.strategy}", (x, 300 + row * 34), TEXT_SIZE, color,
                      center=True)
        draw_text(surface, f"Decks: {self.decks}   (Up / Down)", (x, 420), TEXT_SIZE, WHITE, center=True)
        draw_text(surface, "Press Enter to start", (x, 470), TEXT_SIZE, GOLD, center=True)
        self.info_button.draw(surface, self.app.mouse_pos())
        draw_text(surface, "or press I", (x, 595), SMALL_SIZE, GRAY, center=True)
        if self.message:
            draw_text(surface, self.message, (x, 640), TEXT_SIZE, RED, center=True)
