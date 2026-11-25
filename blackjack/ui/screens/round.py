import pygame

from blackjack.constants import BLACKJACK, LOSSES, PLAYING, PUSHES, WINS
from blackjack.ui.draw import draw_hand, draw_text
from blackjack.ui.screens.base import Screen, TimedScreen
from blackjack.ui.widgets import Button
from blackjack.ui.settings import (GOLD, GRAY, RED, SMALL_SIZE, STEP_DELAY, TEXT_SIZE, WHITE, WINDOW_HEIGHT,
                                   WINDOW_WIDTH)

RESULT_WORDS = {WINS: "WIN", LOSSES: "LOSS", PUSHES: "PUSH", BLACKJACK: "BLACKJACK"}

# Layout of the round view on the 1280x720 canvas (y positions)
DEALER_LABEL_Y = 24
DEALER_CARDS_Y = 50
COUNT_Y = 222
LAST_MOVE_Y = 250
SEAT_NAME_Y = 300
SEAT_CARDS_Y = 352
RESULT_Y = 512


def result_text(hand):
    # e.g. "WIN +$20", "BLACKJACK +$15", "BUST -$10", "LOSS -$30", "PUSH"
    word = "BUST" if hand.is_bust() else RESULT_WORDS[hand.outcome]
    if hand.net == 0:
        return word
    return f"{word} {'+' if hand.net > 0 else '-'}${abs(hand.net):,.0f}"


def draw_table(screen, surface, prompt=""):
    # The round view shared by DEALING, PLAYER_TURN, BOT_TURNS, DEALER_TURN and RESULTS:
    # dealer's cards on top, the count and last bot move in the middle, one column per seat along the
    # bottom (split hands side by side), and the prompt / message at the bottom edge.
    table = screen.app.table
    Screen.draw(screen, surface)
    center = WINDOW_WIDTH // 2

    draw_text(surface, "Dealer", (center, DEALER_LABEL_Y), TEXT_SIZE, GOLD, center=True)
    if table.dealer.hand.cards:
        draw_hand(surface, table.dealer.hand, (center, DEALER_CARDS_Y), hide_second=not table.dealer.hole_revealed)

    count = table.counter
    draw_text(surface, f"Running count {count.running_count:+} · True count {count.trueCount(table.shoe):+.1f} · "
              f"{table.shoe.decks_left():.1f} decks left", (center, COUNT_Y), SMALL_SIZE, GRAY, center=True)
    if table.decision_log:
        last = table.decision_log[-1]
        draw_text(surface, f"{last['bot']}: {last['reason']}", (center, LAST_MOVE_Y), SMALL_SIZE, GRAY, center=True)

    seats = table.players
    column_width = WINDOW_WIDTH // max(len(seats), 1)
    for column, player in enumerate(seats):
        left = column * column_width
        x = left + column_width // 2
        is_active = player is table.active
        draw_text(surface, f"{'> ' if is_active else ''}{player.name}", (x, SEAT_NAME_Y), TEXT_SIZE,
                  GOLD if is_active else WHITE, center=True)
        draw_text(surface, f"${player.bankroll:,.0f}", (x, SEAT_NAME_Y + 28), SMALL_SIZE, GRAY, center=True)
        if not player.hands:
            draw_text(surface, "no bet", (x, SEAT_CARDS_Y + 40), SMALL_SIZE, GRAY, center=True)
            continue
        hand_width = column_width // len(player.hands)          # split hands share the column
        current = table.current_hand(player) if is_active else None
        for i, hand in enumerate(player.hands):
            hand_x = left + i * hand_width + hand_width // 2
            draw_hand(surface, hand, (hand_x, SEAT_CARDS_Y), max_width=hand_width - 16,
                      highlight=hand is current and hand.status == PLAYING)
            if hand.outcome is not None:
                draw_text(surface, result_text(hand), (hand_x, RESULT_Y), SMALL_SIZE, GOLD, center=True)

    if prompt:
        draw_text(surface, prompt, (center, WINDOW_HEIGHT - 70), TEXT_SIZE, GOLD, center=True)
    if screen.message:
        draw_text(surface, screen.message, (center, WINDOW_HEIGHT - 35), TEXT_SIZE, RED, center=True)


class DealingScreen(TimedScreen):
    # DEALING: cards go out one at a time, then the dealer blackjack check (automatic)
    def __init__(self, app):
        super().__init__(app, STEP_DELAY)

    def draw(self, surface):
        draw_table(self, surface, "Dealing...")


class BotTurnsScreen(TimedScreen):
    # BOT_TURNS: each bot decides one move at a time (automatic)
    def __init__(self, app):
        super().__init__(app, STEP_DELAY)

    def draw(self, surface):
        draw_table(self, surface, "Bots are playing...")


class DealerTurnScreen(TimedScreen):
    # DEALER_TURN: dealer reveals the hole card and hits to 17, then every hand is paid (automatic)
    def __init__(self, app):
        super().__init__(app, STEP_DELAY)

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
