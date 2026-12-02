import pygame

from blackjack.constants import PLAYER_TURN as TABLE_PLAYER_TURN
from blackjack.ui.count_panel import draw_count_panel
from blackjack.ui.decision_log import draw_decision_log
from blackjack.ui.screens.base import Screen, TimedScreen
from blackjack.ui.table_view import draw_table as draw_round_table
from blackjack.ui.widgets import Button
from blackjack.ui.settings import BOT_DELAY, DEAL_DELAY, DEALER_DELAY, WINDOW_WIDTH


def draw_table(screen, surface, prompt=""):
    # The round view (blackjack/ui/table_view.py) on the felt, with the screen's message under the prompt,
    # the count panel top left (C shows / hides it), the bot decision log top right, and the speed
    # button bottom right (F2 does the same; the app handles both keys)
    Screen.draw(screen, surface)
    draw_round_table(surface, screen.app.table, prompt, screen.message)
    draw_count_panel(surface, screen.app.table, screen.app.show_count, quiz=screen.app.quiz_hides_count())
    draw_decision_log(surface, screen.app.decision_log)
    screen.app.speed_button.draw(surface, screen.app.mouse_pos())


# PLAYER_TURN buttons: (action, label key, keyboard key), left to right
ACTIONS = (("hit", "H", pygame.K_h), ("stand", "S", pygame.K_s), ("double", "D", pygame.K_d),
           ("split", "P", pygame.K_p))
NOT_ALLOWED = {
    "double": "Can't double: only on your first 2 cards, with bankroll to match the bet",
    "split": "Can't split: needs a pair and bankroll to match the bet",
}
BUTTON_WIDTH, BUTTON_HEIGHT, BUTTON_GAP, BUTTON_Y = 170, 52, 20, 575


def action_buttons():
    # Hit / Stand / Double / Split, centered in one row; {action: Button}
    left = (WINDOW_WIDTH - len(ACTIONS) * BUTTON_WIDTH - (len(ACTIONS) - 1) * BUTTON_GAP) // 2
    return {action: Button((left + i * (BUTTON_WIDTH + BUTTON_GAP), BUTTON_Y, BUTTON_WIDTH, BUTTON_HEIGHT),
                           f"{action.capitalize()} ({label})")
            for i, (action, label, _) in enumerate(ACTIONS)}


class RoundScreen(TimedScreen):
    # The automatic round states. The action buttons stay on screen but disabled: it isn't your turn
    # (BJ-33), and these screens ignore clicks and keys (only the app's F2 / C / speed button work)
    prompt = ""

    def __init__(self, app, delay):
        # Same buttons as your turn, all disabled
        super().__init__(app, delay)
        self.buttons = action_buttons()
        for button in self.buttons.values():
            button.enabled = False

    def draw(self, surface):
        # The table, the prompt (e.g. 'Dealing...') and the disabled buttons
        draw_table(self, surface, self.prompt)
        for button in self.buttons.values():
            button.draw(surface)


class DealingScreen(RoundScreen):
    # DEALING: cards go out one at a time, then the dealer blackjack check (automatic)
    prompt = "Dealing..."

    def __init__(self, app):
        # One card every DEAL_DELAY seconds
        super().__init__(app, DEAL_DELAY)


class BotTurnsScreen(RoundScreen):
    # BOT_TURNS: each bot decides one move at a time (automatic)
    prompt = "Bots are playing..."

    def __init__(self, app):
        # One bot decision every BOT_DELAY seconds
        super().__init__(app, BOT_DELAY)


class DealerTurnScreen(RoundScreen):
    # DEALER_TURN: dealer reveals the hole card and hits to 17, then every hand is paid (automatic)
    prompt = "Dealer's turn..."

    def __init__(self, app):
        # One dealer move every DEALER_DELAY seconds
        super().__init__(app, DEALER_DELAY)


class PlayerTurnScreen(Screen):
    # PLAYER_TURN: Hit / Stand / Double / Split buttons, or the keys H / S / D / P (BJ-24).
    # Buttons and keys go through act(), so they follow the same rules: Double and Split are grayed
    # out unless the player can afford them (Player.can_double / can_split), checked every frame.

    def __init__(self, app):
        # Hit / Stand / Double / Split buttons and their keys
        super().__init__(app)
        self.buttons = action_buttons()
        self.keys = {key: action for action, _, key in ACTIONS}

    def current(self):
        # (you, the hand you're playing), or (None, None) when it isn't your turn: no active seat,
        # a bot's turn, or the table has moved past PLAYER_TURN (BJ-33)
        table = self.app.table
        you = table.active
        if you is None or you.is_bot or table.phase != TABLE_PLAYER_TURN:
            return None, None
        return you, table.current_hand(you)

    def update_buttons(self):
        # Enables only what's allowed for your current hand right now
        you, hand = self.current()
        if you is None or hand is None:                 # between turns: nothing to press
            for button in self.buttons.values():
                button.enabled = False
            return
        self.buttons["hit"].enabled = self.buttons["stand"].enabled = True
        self.buttons["double"].enabled = you.can_double(hand)
        self.buttons["split"].enabled = you.can_split(hand)

    def enter(self):
        # Your turn starts: buttons for your first hand
        super().enter()
        self.update_buttons()

    def update(self, dt):
        # Re-checks the buttons every frame (bankroll and hand can change)
        self.update_buttons()

    def handle_event(self, event):
        # A button click or its key (H / S / D / P) plays that action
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
        # The table and the action buttons
        draw_table(self, surface)
        mouse = self.app.mouse_pos()
        for button in self.buttons.values():
            button.draw(surface, mouse)
