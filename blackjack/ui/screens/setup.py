import random

import pygame

from blackjack.constants import MAX_DECKS, MAX_NAME_LENGTH, MIN_DECKS, QUIZ_EVERY
from blackjack.game.count_quiz import CountQuiz
from blackjack.game.seating import create_table
from blackjack.players.roster import BOTS
from blackjack.ui.draw import draw_paragraph, draw_text
from blackjack.ui.screens.base import Screen
from blackjack.ui.settings import GOLD, GRAY, RED, SMALL_SIZE, TEXT_SIZE, TITLE_SIZE, WHITE, WINDOW_WIDTH
from blackjack.ui.states import BETTING, BOT_INFO, SETTINGS, SIMULATION
from blackjack.ui.widgets import Button, TextBox, Toggle

DESCRIPTION = (
    "Blackjack against the dealer, with card-counting bots at your table. You and any of the bots each "
    "play your own hand against the dealer, dealt from the same shoe. You never play against the bots "
    "directly: everyone starts with $100 and you compare bankrolls when you cash out. Can you beat "
    "the Hi-Lo bot, which counts every card?"
)

DEFAULT_DECKS = 6
CENTER = WINDOW_WIDTH // 2

# Layout (1280x720 canvas), top to bottom
NAME_Y = 245                    # name box
DECKS_Y = 360                   # - / count / + row
BOTS_Y = 470                    # bot toggles
START_Y = 560                   # Start button
INFO_Y = 625                    # "How the bots work" and "Simulation mode", side by side
MESSAGE_Y = 698
SETTINGS_BUTTON = (WINDOW_WIDTH - 196, 20, 176, 46)    # top right (BJ-81)
TRAINER_TOGGLE = (20, 20, 220, 46)                      # top left: Count trainer mode (BJ-46)
TOGGLE_WIDTH, GAP = 200, 20


class SetupScreen(Screen):
    # SETUP (BJ-26): name, number of decks, which bots sit down, then Start.
    #   Name box      not blank, at most MAX_NAME_LENGTH characters; always focused (the only text box)
    #   - / +         decks, MIN_DECKS to MAX_DECKS (Up / Down keys too)
    #   Bot toggles   Mimic / Basic / Hi-Lo / KO, all on by default; any number can sit, from none to all
    #   Start         disabled until the name is valid; Enter does the same
    #   Settings      window size and windowed / fullscreen (BJ-81)
    #   Simulation    bots-only rounds with no drawing, each bot's result per 100 hands (BJ-48)
    #   Count trainer a separate mode, off by default (BJ-46): every QUIZ_EVERY rounds the count is hidden
    #                 and the results screen asks you for it; the summary shows how many you got right
    # Choices are kept when coming back from the bot info page or after a game ends.

    title = "Blackjack"

    def __init__(self, app):
        # Name box, deck - / + buttons, one toggle per bot, Start, How the bots work, and Settings
        super().__init__(app)
        self.decks = DEFAULT_DECKS
        self.name_box = TextBox((CENTER - 200, NAME_Y, 400, 50), max_length=MAX_NAME_LENGTH,
                                placeholder="Your name")
        self.minus = Button((CENTER - 130, DECKS_Y, 60, 50), "-")
        self.plus = Button((CENTER + 70, DECKS_Y, 60, 50), "+")
        left = CENTER - (len(BOTS) * TOGGLE_WIDTH + (len(BOTS) - 1) * GAP) // 2
        self.toggles = {key: Toggle((left + i * (TOGGLE_WIDTH + GAP), BOTS_Y, TOGGLE_WIDTH, 50),
                                    bot_class.strategy, on=True)
                        for i, (key, bot_class) in enumerate(BOTS.items())}
        self.start_button = Button((CENTER - 170, START_Y, 340, 55), "Start")
        self.info_button = Button((CENTER - 350, INFO_Y, 340, 50), "How the bots work")
        self.simulation_button = Button((CENTER + 10, INFO_Y, 340, 50), "Simulation mode")      # BJ-48
        self.settings_button = Button(SETTINGS_BUTTON, "Settings")
        self.trainer = Toggle(TRAINER_TOGGLE, "Count trainer", on=False)
        self.update_buttons()

    def enter(self):
        # Ready to type your name straight away
        super().enter()
        self.name_box.focused = True            # type straight away

    # Choices

    @property
    def name(self):
        # The typed name without spaces at the ends
        return self.name_box.text.strip()

    def name_is_valid(self):
        # Not blank and at most MAX_NAME_LENGTH characters
        return 0 < len(self.name) <= MAX_NAME_LENGTH

    def chosen_bots(self):
        # Roster keys of the bots that are on, in seating order
        return [key for key, toggle in self.toggles.items() if toggle.on]

    def change_decks(self, amount):
        # Adds / removes decks, staying within MIN_DECKS-MAX_DECKS
        self.decks = max(MIN_DECKS, min(self.decks + amount, MAX_DECKS))
        self.update_buttons()

    def update_buttons(self):
        # Buttons that can't do anything right now are grayed out
        self.minus.enabled = self.decks > MIN_DECKS
        self.plus.enabled = self.decks < MAX_DECKS
        self.start_button.enabled = self.name_is_valid()

    def start(self):
        # Seats you and the chosen bots, then betting; says what's wrong if it can't start
        if not self.name_is_valid():
            self.name_box.show_error("Enter your name to start")
            return
        if self.app.seed is not None:
            random.seed(self.app.seed)          # --seed / --demo: the same shoes every game (BJ-60)
        try:
            self.app.table = create_table(self.chosen_bots(), num_decks=self.decks, player_name=self.name)
        except ValueError as error:
            self.message = str(error)
            return
        # Count trainer mode (BJ-46): a quiz every QUIZ_EVERY rounds, or none. A new session starts its accuracy over
        self.app.count_quiz = CountQuiz(every=QUIZ_EVERY if self.trainer.on else 0)
        self.app.change_state(BETTING)

    # Frame hooks

    def handle_event(self, event):
        # Typing, the buttons and toggles, Enter to start, Up / Down for decks
        self.name_box.handle_event(event)
        self.name_box.focused = True            # the only text box here: clicking a button mustn't unfocus it
        self.update_buttons()
        if self.start_button.is_clicked(event):
            self.start()
        elif self.info_button.is_clicked(event):
            self.app.change_state(BOT_INFO)
        elif self.simulation_button.is_clicked(event):
            self.app.change_state(SIMULATION)
        elif self.settings_button.is_clicked(event):
            self.app.change_state(SETTINGS)
        elif self.minus.is_clicked(event):
            self.change_decks(-1)
        elif self.plus.is_clicked(event):
            self.change_decks(+1)
        elif self.trainer.handle_event(event):
            self.message = ""
        elif any(toggle.handle_event(event) for toggle in self.toggles.values()):
            self.message = ""
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.start()
            elif event.key == pygame.K_UP:
                self.change_decks(+1)
            elif event.key == pygame.K_DOWN:
                self.change_decks(-1)

    def draw(self, surface):
        # The description, name box, deck count, bot toggles, buttons and any message
        super().draw(surface)
        mouse = self.app.mouse_pos()
        draw_paragraph(surface, DESCRIPTION, (CENTER, 100), SMALL_SIZE + 3, WHITE, 960, center=True)

        draw_text(surface, "Your name", (CENTER, NAME_Y - 18), TEXT_SIZE, GOLD, center=True)
        self.name_box.draw(surface)

        draw_text(surface, "Decks in the shoe", (CENTER, DECKS_Y - 18), TEXT_SIZE, GOLD, center=True)
        self.minus.draw(surface, mouse)
        draw_text(surface, str(self.decks), (CENTER, DECKS_Y + 25), TITLE_SIZE // 2 + 12, WHITE, center=True)
        self.plus.draw(surface, mouse)

        draw_text(surface, "Who sits at the table?", (CENTER, BOTS_Y - 18), TEXT_SIZE, GOLD, center=True)
        for toggle in self.toggles.values():
            toggle.draw(surface, mouse)

        self.start_button.draw(surface, mouse)
        self.info_button.draw(surface, mouse)
        self.simulation_button.draw(surface, mouse)
        self.settings_button.draw(surface, mouse)
        self.trainer.draw(surface, mouse)
        trainer_note = f"Quiz every {QUIZ_EVERY} rounds" if self.trainer.on else "Off: normal game"
        draw_text(surface, trainer_note, (self.trainer.rect.centerx, self.trainer.rect.bottom + 14), SMALL_SIZE,
                  GOLD if self.trainer.on else GRAY, center=True)
        if self.message:
            draw_text(surface, self.message, (CENTER, MESSAGE_Y), SMALL_SIZE, RED, center=True)
        elif not self.start_button.enabled:
            draw_text(surface, "Enter your name to start", (CENTER, MESSAGE_Y), SMALL_SIZE, GRAY, center=True)
