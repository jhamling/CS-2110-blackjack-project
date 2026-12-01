import pygame

from blackjack.constants import MIN_BET
from blackjack.ui.draw import draw_text, rect as draw_rect, text_size
from blackjack.ui.screens.base import Screen
from blackjack.ui.screens.round import draw_table
from blackjack.ui.settings import FELT_DARK, RED, RESULT_COLORS, TEXT_SIZE, WINDOW_WIDTH
from blackjack.ui.states import BETTING, SUMMARY
from blackjack.ui.widgets import Button

CENTER = WINDOW_WIDTH // 2
BANNER = pygame.Rect(CENTER - 230, 212, 460, 48)     # between the dealer panel and the seats
BUTTON_WIDTH, BUTTON_HEIGHT, BUTTON_GAP, BUTTON_Y = 260, 52, 24, 575    # same row as PLAYER_TURN's buttons


def dealer_text(dealer_hand):
    # e.g. 'Dealer has 19', 'Dealer busts (24)', 'Dealer has blackjack'
    if dealer_hand.is_bust():
        return f"Dealer busts ({dealer_hand.get_value()})"
    if dealer_hand.is_blackjack():
        return "Dealer has blackjack"
    return f"Dealer has {dealer_hand.get_value()}"


def round_net(player):
    # What the player won (+) or lost (-) this round, over all their hands
    return sum(hand.net for hand in player.hands)


def banner(table):
    # (text, color) for the results banner: the dealer's hand and how your round went,
    # or game over when you can't cover the minimum bet any more
    you = table.players[0]
    if you.is_broke():
        return f"Game over: you can't cover the ${MIN_BET} minimum", RED
    net = round_net(you)
    if net > 0:
        word, mine = "WIN", f"you won ${net:,.0f}"
    elif net < 0:
        word, mine = "LOSS", f"you lost ${-net:,.0f}"
    else:
        word, mine = "PUSH", "you broke even"
    return f"{dealer_text(table.dealer.hand)} · {mine}", RESULT_COLORS[word]


class ResultsScreen(Screen):
    # RESULTS (BJ-32): every hand shows its result (drawn by draw_table), a banner sums up your round.
    #   Next round   button or Enter      Cash out   button or X: ends the session -> summary
    # If you went broke it's game over: the banner says so and the first button (or Enter) goes to the
    # summary instead. C still shows / hides the count (BJ-30)

    def __init__(self, app):
        # Next round and Cash out buttons, side by side
        super().__init__(app)
        left = CENTER - BUTTON_WIDTH - BUTTON_GAP // 2
        self.next_button = Button((left, BUTTON_Y, BUTTON_WIDTH, BUTTON_HEIGHT), "Next round (Enter)")
        self.cash_out = Button((left + BUTTON_WIDTH + BUTTON_GAP, BUTTON_Y, BUTTON_WIDTH, BUTTON_HEIGHT),
                               "Cash out (X)")

    def you_are_broke(self):
        # True if you can't cover the minimum bet any more
        return self.app.table.players[0].is_broke()

    def enter(self):
        # Buttons match whether you went broke
        super().enter()
        self.update_buttons()

    def update(self, dt):
        # Keeps the buttons current
        self.update_buttons()

    def update_buttons(self):
        # Broke: the first button goes to the summary and Cash out is disabled
        broke = self.you_are_broke()
        self.next_button.label = "See summary (Enter)" if broke else "Next round (Enter)"
        self.cash_out.enabled = not broke       # nothing left to cash out: the first button ends it

    def finish(self, cash_out):
        # Clears the round (drops broke seats, reshuffles at the cut card), then the next round or the summary
        broke = self.you_are_broke()
        self.app.table.end_round()
        self.app.change_state(SUMMARY if broke or cash_out else BETTING)

    def handle_event(self, event):
        # Next round / Enter, or Cash out / X (only while Cash out is enabled)
        self.update_buttons()
        is_key = event.type == pygame.KEYDOWN
        if self.next_button.is_clicked(event) or (is_key and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)):
            self.finish(cash_out=False)
        elif self.cash_out.is_clicked(event) or (is_key and event.key == pygame.K_x and self.cash_out.enabled):
            self.finish(cash_out=True)              # X follows the button: ignored while it's disabled

    def draw(self, surface):
        # The settled table, the results banner, and the two buttons
        self.update_buttons()
        draw_table(self, surface)
        text, color = banner(self.app.table)
        draw_rect(surface, FELT_DARK, BANNER, border_radius=12)
        draw_rect(surface, color, BANNER, width=2, border_radius=12)
        size = TEXT_SIZE
        while size > 18 and text_size(text, size)[0] > BANNER.width - 24:     # long text: smaller font
            size -= 2
        draw_text(surface, text, BANNER.center, size, color, center=True)
        mouse = self.app.mouse_pos()
        self.next_button.draw(surface, mouse)
        self.cash_out.draw(surface, mouse)
