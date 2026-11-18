import pygame

from blackjack.constants import BLACKJACK, LOSSES, PLAYING, PUSHES, WINS
from blackjack.ui.draw import draw_text, hand_label
from blackjack.ui.screens.base import Screen, TimedScreen
from blackjack.ui.settings import GOLD, GRAY, RED, STEP_DELAY, WHITE, WINDOW_HEIGHT, WINDOW_WIDTH


RESULT_WORDS = {WINS: "WIN", LOSSES: "LOSS", PUSHES: "PUSH", BLACKJACK: "BLACKJACK"}


def result_text(hand):
    # e.g. "WIN +$20", "BLACKJACK +$15", "BUST -$10", "LOSS -$30", "PUSH"
    word = "BUST" if hand.is_bust() else RESULT_WORDS[hand.outcome]
    if hand.net == 0:
        return word
    return f"{word} {'+' if hand.net > 0 else '-'}${abs(hand.net):,.0f}"


def draw_table(screen, surface, prompt=""):
    # The round view shared by DEALING, PLAYER_TURN, BOT_TURNS, DEALER_TURN and RESULTS:
    # dealer on top, one column per seat along the bottom, count + last bot move in between.
    # Text only; BJ-28 lays out the real table with drawn cards (BJ-23).
    app, table = screen.app, screen.app.table
    font, small = app.text_font, app.small_font
    Screen.draw(screen, surface)
    center = WINDOW_WIDTH // 2

    dealer_text = hand_label(table.dealer.hand, hide_second=not table.dealer.hole_revealed)
    draw_text(surface, font, "Dealer", (center, 40), GOLD, center=True)
    draw_text(surface, font, dealer_text or "-", (center, 80), WHITE, center=True)

    count = app.table.counter
    draw_text(surface, small, f"Running count {count.running_count:+} · True count {count.trueCount(table.shoe):+.1f} · "
              f"{table.shoe.decks_left():.1f} decks left", (center, 150), GRAY, center=True)
    if table.decision_log:
        last = table.decision_log[-1]
        draw_text(surface, small, f"{last['bot']}: {last['reason']}", (center, 185), GRAY, center=True)

    seats = table.players
    width = WINDOW_WIDTH // max(len(seats), 1)
    for column, player in enumerate(seats):
        x = column * width + width // 2
        y = 380
        is_active = player is table.active
        color = GOLD if is_active else WHITE
        draw_text(surface, font, f"{'> ' if is_active else ''}{player.name}", (x, y), color, center=True)
        draw_text(surface, small, f"${player.bankroll:,.0f}", (x, y + 34), GRAY, center=True)
        for row, hand in enumerate(player.hands):
            line = f"{hand_label(hand)}  (${hand.bet})"
            hand_color = GOLD if is_active and hand.status == PLAYING and hand is table.current_hand(player) else WHITE
            draw_text(surface, small, line, (x, y + 74 + row * 56), hand_color, center=True)
            if hand.outcome is not None:
                draw_text(surface, small, result_text(hand), (x, y + 100 + row * 56), GOLD, center=True)

    if prompt:
        draw_text(surface, font, prompt, (center, WINDOW_HEIGHT - 70), GOLD, center=True)
    if screen.message:
        draw_text(surface, font, screen.message, (center, WINDOW_HEIGHT - 35), RED, center=True)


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
