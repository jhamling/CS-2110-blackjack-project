import pygame

from blackjack.constants import BLACKJACK, LOSSES, PLAYING, PUSHES, WINS
from blackjack.ui.draw import draw_hand, draw_text
from blackjack.ui.screens.base import Screen, TimedScreen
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


class PlayerTurnScreen(Screen):
    # PLAYER_TURN: H hit · S stand · D double · P split. BJ-24 adds buttons with the same rules
    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        table = self.app.table
        you = table.active
        hand = table.current_hand(you) if you is not None else None
        if hand is None:
            return
        self.message = ""
        if event.key == pygame.K_h:
            table.hit(you, hand)
        elif event.key == pygame.K_s:
            table.stand(hand)
        elif event.key == pygame.K_d:
            if table.double(you, hand) is None:
                self.message = "Can't double: only on your first 2 cards, with bankroll to match the bet"
        elif event.key == pygame.K_p:
            if not table.split(you, hand):
                self.message = "Can't split: needs a pair and bankroll to match the bet"
        else:
            return
        self.app.follow_table()

    def draw(self, surface):
        draw_table(self, surface, "H hit · S stand · D double · P split")
