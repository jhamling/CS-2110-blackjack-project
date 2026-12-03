import pygame

from blackjack.constants import PLAYER_TURN as TABLE_PLAYER_TURN
from blackjack.ui.count_panel import draw_count_panel
from blackjack.ui.decision_log import draw_decision_log
from blackjack.ui.decision_view import draw_decision_view
from blackjack.ui.screens.base import Screen, TimedScreen
from blackjack.ui.table_view import draw_table as draw_round_table
from blackjack.ui.widgets import Button
from blackjack.ui.settings import BOT_DELAY, DEAL_DELAY, DEALER_DELAY, WINDOW_WIDTH


def draw_table(screen, surface, prompt=""):
    # The round view (blackjack/ui/table_view.py) on the felt, with the screen's message under the prompt,
    # the panels that are on (count top left; top right the bot view, BJ-56, or the bot log, BJ-31) and the
    # toolbar along the bottom that turns them on and off (the app handles its keys and clicks)
    app = screen.app
    Screen.draw(screen, surface)
    draw_round_table(surface, app.table, prompt, screen.message)
    draw_count_panel(surface, app.table, app.show_count, quiz=app.quiz_hides_count())
    if app.show_decisions:
        draw_decision_view(surface, app.table, app.step_mode)
    elif app.show_log:
        draw_decision_log(surface, app.decision_log)
    app.draw_toolbar(surface)


# PLAYER_TURN buttons: (action, label key, keyboard key), left to right
ACTIONS = (("hit", "H", pygame.K_h), ("stand", "S", pygame.K_s), ("double", "D", pygame.K_d),
           ("split", "P", pygame.K_p), ("surrender", "R", pygame.K_r))
NOT_ALLOWED = {
    "double": "Can't double: only on your first 2 cards, with bankroll to match the bet",
    "split": "Can't split: needs a pair and bankroll to match the bet",
    "surrender": "Can't surrender: only on your first 2 cards, not after a split",
}
BUTTON_WIDTH, BUTTON_HEIGHT, BUTTON_GAP, BUTTON_Y = 200, 52, 20, 575


def action_buttons():
    # Hit / Stand / Double / Split / Surrender, centered in one row; {action: Button}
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


INSURANCE_KEYS = {pygame.K_i: True, pygame.K_n: False}


def insurance_buttons():
    # Insurance (I) / No insurance (N), centered in the action row; {True: take it, False: decline}
    width, gap = 260, 24
    left = (WINDOW_WIDTH - 2 * width - gap) // 2
    return {True: Button((left, BUTTON_Y, width, BUTTON_HEIGHT), "Insurance (I)"),
            False: Button((left + width + gap, BUTTON_Y, width, BUTTON_HEIGHT), "No insurance (N)")}


class InsuranceScreen(TimedScreen):
    # INSURANCE (BJ-68): the dealer shows an Ace. You answer first: Insurance (I) puts up half your bet,
    # paid 2:1 if the dealer has blackjack; grayed out when your bankroll can't cover it. Then the bots decide
    # (one table step) and the dealer checks for blackjack. With no human seat waiting it plays itself

    def __init__(self, app):
        # Steps at the dealing pace once nobody is waiting on you
        super().__init__(app, DEAL_DELAY)
        self.buttons = insurance_buttons()

    def you(self):
        # The human seat still deciding, or None
        waiting = self.app.table.insurance_waiting
        return waiting[0] if waiting else None

    @property
    def prompt(self):
        # The offer, or what's happening once you've answered
        you = self.you()
        if you is None:
            return "Dealer shows an Ace: bots decide on insurance..."
        return (f"Dealer shows an Ace. Insurance costs ${you.insurance_cost():g}, pays 2:1 if the dealer "
                "has blackjack")

    def update(self, dt):
        # Waits for your answer; after that, timed steps like the other automatic screens
        you = self.you()
        self.buttons[True].enabled = you is not None and you.can_insure()
        self.buttons[False].enabled = you is not None
        if you is None:
            super().update(dt)

    def handle_event(self, event):
        # A button click or its key (I / N) answers the offer
        take = next((choice for choice, button in self.buttons.items() if button.is_clicked(event)), None)
        if take is None and event.type == pygame.KEYDOWN:
            take = INSURANCE_KEYS.get(event.key)
        if take is not None:
            self.answer(take)

    def answer(self, take):
        # Your answer; insurance you can't afford explains why instead
        you = self.you()
        if you is None:
            return
        if take and not you.can_insure():
            self.message = f"Can't insure: needs ${you.insurance_cost():g}, half your bet"
            return
        self.message = ""
        self.app.table.insure(you, take)
        self.timer = 0.0

    def draw(self, surface):
        # The table, the offer and its two buttons
        draw_table(self, surface, self.prompt)
        mouse = self.app.mouse_pos()
        for button in self.buttons.values():
            button.draw(surface, mouse)


class BotTurnsScreen(RoundScreen):
    # BOT_TURNS: each bot decides one move at a time (automatic). In step mode (F3, BJ-56) each move waits
    # for Space instead of the timer, so the decision view can be read

    def __init__(self, app):
        # One bot decision every BOT_DELAY seconds
        super().__init__(app, BOT_DELAY)

    @property
    def prompt(self):
        # What's happening, and in step mode how to move on
        if self.app.step_mode:
            return "Step mode: Space for the next bot move · F3 to play on"
        return "Bots are playing..."

    def update(self, dt):
        # Timed like the other automatic screens, except in step mode: one move per Space
        if not self.app.step_mode:
            super().update(dt)
        elif self.app.take_step():
            self.app.table.step()
            self.app.follow_table()


class DealerTurnScreen(RoundScreen):
    # DEALER_TURN: dealer reveals the hole card and hits to 17, then every hand is paid (automatic)
    prompt = "Dealer's turn..."

    def __init__(self, app):
        # One dealer move every DEALER_DELAY seconds
        super().__init__(app, DEALER_DELAY)


class PlayerTurnScreen(Screen):
    # PLAYER_TURN: Hit / Stand / Double / Split / Surrender buttons, or the keys H / S / D / P / R (BJ-24, BJ-70).
    # Buttons and keys go through act(), so they follow the same rules: Double and Split are grayed
    # out unless the player can afford them (Player.can_double / can_split), Surrender after the first 2
    # cards or a split (Player.can_surrender); checked every frame.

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
        self.buttons["surrender"].enabled = you.can_surrender(hand)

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
        elif action == "surrender":
            table.surrender(you, hand)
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
