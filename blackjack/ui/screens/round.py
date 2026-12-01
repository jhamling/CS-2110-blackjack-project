import pygame

from blackjack.ui.count_panel import draw_count_panel
from blackjack.ui.draw import draw_text
from blackjack.ui.screens.base import Screen, TimedScreen
from blackjack.ui.table_view import draw_table as draw_round_table
from blackjack.ui.widgets import Button
from blackjack.ui.settings import BOT_DELAY, DEAL_DELAY, DEALER_DELAY, GRAY, SMALL_SIZE, WINDOW_WIDTH


def draw_table(screen, surface, prompt=""):
    # The round view (blackjack/ui/table_view.py) on the felt, with the screen's message under the prompt,
    # the count panel top left (C shows / hides it), and the speed button top right (F2 does the same;
    # the app handles both keys)
    Screen.draw(screen, surface)
    draw_round_table(surface, screen.app.table, prompt, screen.message)
    draw_count_panel(surface, screen.app.table, screen.app.show_count)
    button = screen.app.speed_button
    button.draw(surface, screen.app.mouse_pos())
    draw_text(surface, "F2", (button.rect.centerx, button.rect.bottom + 14), SMALL_SIZE, GRAY, center=True)


class DealingScreen(TimedScreen):
    # DEALING: cards go out one at a time, then the dealer blackjack check (automatic)
    def __init__(self, app):
        super().__init__(app, DEAL_DELAY)

    def draw(self, surface):
        draw_table(self, surface, "Dealing...")


class BotTurnsScreen(TimedScreen):
    # BOT_TURNS: each bot decides one move at a time (automatic)
    def __init__(self, app):
        super().__init__(app, BOT_DELAY)

    def draw(self, surface):
        draw_table(self, surface, "Bots are playing...")


class DealerTurnScreen(TimedScreen):
    # DEALER_TURN: dealer reveals the hole card and hits to 17, then every hand is paid (automatic)
    def __init__(self, app):
        super().__init__(app, DEALER_DELAY)

    def draw(self, surface):
        draw_table(self, surface, "Dealer's turn...")


# PLAYER_TURN buttons: (action, label key, keyboard key), left to right
ACTIONS = (("hit", "H", pygame.K_h), ("stand", "S", pygame.K_s), ("double", "D", pygame.K_d),
           ("split", "P", pygame.K_p))
NOT_ALLOWED = {
    "double": "Can't double: only on your first 2 cards, with bankroll to match the bet",
    "split": "Can't split: needs a pair and bankroll to match the bet",
}
BUTTON_WIDTH, BUTTON_HEIGHT, BUTTON_GAP, BUTTON_Y = 170, 52, 20, 575


class PlayerTurnScreen(Screen):
    # PLAYER_TURN: Hit / Stand / Double / Split buttons, or the keys H / S / D / P (BJ-24).
    # Buttons and keys go through act(), so they follow the same rules: Double and Split are grayed
    # out unless the player can afford them (Player.can_double / can_split), checked every frame.

    def __init__(self, app):
        super().__init__(app)
        left = (WINDOW_WIDTH - len(ACTIONS) * BUTTON_WIDTH - (len(ACTIONS) - 1) * BUTTON_GAP) // 2
        self.buttons = {
            action: Button((left + i * (BUTTON_WIDTH + BUTTON_GAP), BUTTON_Y, BUTTON_WIDTH, BUTTON_HEIGHT),
                           f"{action.capitalize()} ({label})")
            for i, (action, label, _) in enumerate(ACTIONS)
        }
        self.keys = {key: action for action, _, key in ACTIONS}

    def current(self):
        # (player whose turn it is, the hand they're playing), or (None, None) between turns
        table = self.app.table
        you = table.active
        hand = table.current_hand(you) if you is not None else None
        return you, hand

    def update_buttons(self):
        you, hand = self.current()
        if you is None or hand is None:                 # between turns: nothing to press
            for button in self.buttons.values():
                button.enabled = False
            return
        self.buttons["hit"].enabled = self.buttons["stand"].enabled = True
        self.buttons["double"].enabled = you.can_double(hand)
        self.buttons["split"].enabled = you.can_split(hand)

    def enter(self):
        super().enter()
        self.update_buttons()

    def update(self, dt):
        self.update_buttons()

    def handle_event(self, event):
        action = next((name for name, button in self.buttons.items() if button.is_clicked(event)), None)
        if action is None and event.type == pygame.KEYDOWN:
            action = self.keys.get(event.key)
        if action is not None:
            self.act(action)

    def act(self, action):
        # Plays one action for the current hand; a key for a grayed-out action explains why instead
        self.update_buttons()
        you, hand = self.current()
        if hand is None:
            return
        if not self.buttons[action].enabled:
            self.message = NOT_ALLOWED.get(action, "")
            return
        self.message = ""
        table = self.app.table
        if action == "hit":
            table.hit(you, hand)
        elif action == "stand":
            table.stand(hand)
        elif action == "double":
            table.double(you, hand)
        else:
            table.split(you, hand)
        self.app.follow_table()
        self.update_buttons()                   # e.g. after a split, the next hand's options

    def draw(self, surface):
        draw_table(self, surface)
        mouse = self.app.mouse_pos()
        for button in self.buttons.values():
            button.draw(surface, mouse)
