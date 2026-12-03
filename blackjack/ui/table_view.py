import pygame

from blackjack.constants import BLACKJACK, LOSSES, PLAYING, PUSHES, SURRENDERED, WINS
from blackjack.ui.draw import blit, draw_hand, draw_text, new_surface, px, rect as draw_rect, text_size
from blackjack.ui.settings import (CARD_HEIGHT, CARD_WIDTH, FELT_DARK, GOLD, GRAY, RED, RESULT_COLORS, SMALL_SIZE,
                                   TEXT_SIZE, WHITE, WINDOW_HEIGHT, WINDOW_WIDTH)

# The table during a round (BJ-28), shared by DEALING, PLAYER_TURN, BOT_TURNS, DEALER_TURN and RESULTS:
#
#   [count panel]  +---- dealer panel: cards + total ----+  [bot decisions]
#                  (count_panel.py, BJ-30)                    (decision_log.py, BJ-31)
#   +-- seat --+  +-- seat --+  +-- seat --+  +-- seat --+
#   | name     |  | name     |      ...        one panel per seat, left to right,
#   | $ · bet  |  | $ · bet  |                  the active seat outlined in gold
#   | [hand]   |  | [h1][h2] |                  split hands side by side, the hand
#   | WIN +$20 |  | PUSH|BUST|                  being played outlined, a result
#   +----------+  +----------+                  label under each hand once settled
#                      prompt / message

CENTER = WINDOW_WIDTH // 2

# Dealer area
DEALER_PANEL = pygame.Rect(CENTER - 230, 8, 460, 196)
DEALER_LABEL_Y = 26
DEALER_CARDS_Y = 48

# Seats along the bottom
SEATS_TOP = 268
SEATS_BOTTOM = 532              # PLAYER_TURN's buttons start at y = 575
SEAT_MARGIN = 16                # space at the left / right edge of the canvas
SEAT_GAP = 12                   # space between seat panels
SEAT_PADDING = 8                # space inside a seat panel, around its hands
SEAT_NAME_Y = SEATS_TOP + 22
SEAT_MONEY_Y = SEAT_NAME_Y + 28
SEAT_CARDS_Y = SEAT_MONEY_Y + 22
RESULT_Y = SEAT_CARDS_Y + CARD_HEIGHT + 54
RESULT_HEIGHT = 26
PANEL_RADIUS = 12

PROMPT_Y = WINDOW_HEIGHT - 77         # prompt and message sit between the buttons and the toolbar
MESSAGE_Y = WINDOW_HEIGHT - 52

RESULT_WORDS = {WINS: "WIN", LOSSES: "LOSS", PUSHES: "PUSH", BLACKJACK: "BLACKJACK", SURRENDERED: "SURRENDER"}


def result_word(hand):
    # "WIN" / "LOSS" / "PUSH" / "BLACKJACK", or "BUST" for a busted hand
    return "BUST" if hand.is_bust() else RESULT_WORDS[hand.outcome]


def result_text(hand):
    # e.g. "WIN +$20", "BLACKJACK +$15", "BUST -$10", "LOSS -$30", "PUSH"
    word = result_word(hand)
    if hand.net == 0:
        return word
    return f"{word} {'+' if hand.net > 0 else '-'}${abs(hand.net):,.0f}"


def seat_rects(count):
    # One panel per seat, equal widths, left to right along the bottom of the canvas
    count = max(count, 1)
    width = (WINDOW_WIDTH - 2 * SEAT_MARGIN - (count - 1) * SEAT_GAP) // count
    return [pygame.Rect(SEAT_MARGIN + i * (width + SEAT_GAP), SEATS_TOP, width, SEATS_BOTTOM - SEATS_TOP)
            for i in range(count)]


def hand_slots(seat, count):
    # Splits a seat panel into `count` equal side-by-side columns, one per hand
    inner = seat.inflate(-2 * SEAT_PADDING, 0)
    width = inner.width // max(count, 1)
    return [pygame.Rect(inner.left + i * width, seat.top, width, seat.height) for i in range(count)]


def total_bet(player):
    # Everything the player has on the table this round (splits and doubles included)
    return sum(hand.bet for hand in player.hands)


def draw_seat_hand(surface, hand, slot, highlight):
    # One hand centered in its slot. Fits by squeezing the fan; if the slot is narrower than a single
    # card (many re-splits at a full table), the hand is drawn full size off-screen and shrunk to fit
    room = slot.width - 8
    if room >= CARD_WIDTH:
        draw_hand(surface, hand, (slot.centerx, SEAT_CARDS_Y), max_width=room, highlight=highlight)
        return
    pad = 8                                         # room for the highlight outline
    full_size = (CARD_WIDTH + 2 * pad + 60, CARD_HEIGHT + 2 * pad + 40)            # canvas units
    full = new_surface(full_size)
    draw_hand(full, hand, (full_size[0] // 2, pad), max_width=CARD_WIDTH + 60, highlight=highlight)
    room = max(room, 1)
    shrink = room / full_size[0]
    small = pygame.transform.smoothscale(full, (max(px(room), 1), max(px(full_size[1] * shrink), 1)))
    blit(surface, small, (slot.centerx - room / 2, SEAT_CARDS_Y - pad * shrink))


def draw_result(surface, hand, slot):
    # The result label as a dark pill under the hand, colored by outcome; shrinks the text to fit
    text = result_text(hand)
    color = RESULT_COLORS[result_word(hand)]
    size = SMALL_SIZE
    while size > 12 and text_size(text, size)[0] > slot.width - 14:
        size -= 2
    width = min(round(text_size(text, size)[0]) + 14, slot.width - 2)
    pill = pygame.Rect(0, 0, width, RESULT_HEIGHT)
    pill.center = (slot.centerx, RESULT_Y)
    draw_rect(surface, FELT_DARK, pill, border_radius=RESULT_HEIGHT // 2)
    draw_rect(surface, color, pill, width=2, border_radius=RESULT_HEIGHT // 2)
    draw_text(surface, text, pill.center, size, color, center=True)


def insurance_text(player):
    # After the seat's money line (BJ-68): ' · insured $5', then the result once the dealer checks:
    # ' · insurance +$10' / ' · insurance -$5'; '' without insurance
    if not player.insurance:
        return ""
    if not player.insurance_net:
        return f" · insured ${player.insurance:g}"
    return f" · insurance {'+' if player.insurance_net > 0 else '-'}${abs(player.insurance_net):g}"


def draw_seat(surface, table, player, seat):
    # Name, bankroll · bet, then the hand(s) with totals, and each hand's result once it's settled
    is_active = player is table.active
    draw_rect(surface, FELT_DARK, seat, border_radius=PANEL_RADIUS)
    if is_active:
        draw_rect(surface, GOLD, seat, width=3, border_radius=PANEL_RADIUS)

    draw_text(surface, f"{'> ' if is_active else ''}{player.name}", (seat.centerx, SEAT_NAME_Y), TEXT_SIZE,
              GOLD if is_active else WHITE, center=True)
    money = f"${player.bankroll:,.0f}"
    if player.hands:
        money += f" · bet ${total_bet(player):,.0f}"
    money += insurance_text(player)
    draw_text(surface, money, (seat.centerx, SEAT_MONEY_Y), SMALL_SIZE, GRAY, center=True)

    if not player.hands:
        draw_text(surface, "sits out", (seat.centerx, SEAT_CARDS_Y + CARD_HEIGHT // 2), SMALL_SIZE, GRAY,
                  center=True)
        return
    current = table.current_hand(player) if is_active else None
    for hand, slot in zip(player.hands, hand_slots(seat, len(player.hands))):
        draw_seat_hand(surface, hand, slot, highlight=hand is current and hand.status == PLAYING)
        if hand.outcome is not None:
            draw_result(surface, hand, slot)


def draw_dealer(surface, dealer):
    # The dealer panel: label, cards (hole card face down until revealed) and total
    draw_rect(surface, FELT_DARK, DEALER_PANEL, border_radius=PANEL_RADIUS)
    draw_text(surface, "Dealer", (CENTER, DEALER_LABEL_Y), TEXT_SIZE, GOLD, center=True)
    if dealer.hand.cards:
        draw_hand(surface, dealer.hand, (CENTER, DEALER_CARDS_Y), hide_second=not dealer.hole_revealed,
                  max_width=DEALER_PANEL.width - 20)


def draw_table(surface, table, prompt="", message=""):
    # Draws the whole round view on top of whatever is already on surface (the screen fills the felt)
    draw_dealer(surface, table.dealer)


    for player, seat in zip(table.players, seat_rects(len(table.players))):
        draw_seat(surface, table, player, seat)

    if prompt:
        draw_text(surface, prompt, (CENTER, PROMPT_Y), TEXT_SIZE, GOLD, center=True)
    if message:
        draw_text(surface, message, (CENTER, MESSAGE_Y), TEXT_SIZE, RED, center=True)
