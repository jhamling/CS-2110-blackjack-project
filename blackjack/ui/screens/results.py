import pygame

from blackjack.constants import MIN_BET
from blackjack.game.count_quiz import count_text, parse_count
from blackjack.ui.count_panel import PANEL, PANEL_RADIUS, PADDING, VALUE_SIZE
from blackjack.ui.draw import draw_text, rect as draw_rect, text_size
from blackjack.ui.screens.base import Screen
from blackjack.ui.screens.round import draw_table
from blackjack.ui.settings import FELT_DARK, GOLD, GRAY, RED, RESULT_COLORS, SMALL_SIZE, TEXT_SIZE, WINDOW_WIDTH
from blackjack.ui.states import BETTING, SUMMARY
from blackjack.ui.widgets import Button, TextBox

CENTER = WINDOW_WIDTH // 2
BANNER = pygame.Rect(CENTER - 230, 212, 460, 48)     # between the dealer panel and the seats
BUTTON_WIDTH, BUTTON_HEIGHT, BUTTON_GAP, BUTTON_Y = 260, 52, 24, 575    # same row as PLAYER_TURN's buttons
QUIZ_PANEL = PANEL                                  # the count quiz (BJ-46) takes the count panel's spot
QUIZ_BOX = pygame.Rect(QUIZ_PANEL.left + PADDING, QUIZ_PANEL.top + 76, 130, 50)
QUIZ_MAX_LENGTH = 4                                 # '+123': far more than a real running count needs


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


def quiz_feedback(guess, actual):
    # (headline, detail, color) once a quiz is answered, e.g. ('Right!', 'The count is +3', green)
    if guess == actual:
        return "Right!", f"The running count is {count_text(actual)}", RESULT_COLORS["WIN"]
    off = abs(guess - actual)
    return (f"Off by {off}", f"You said {count_text(guess)} · it's {count_text(actual)}", RED)


class ResultsScreen(Screen):
    # RESULTS (BJ-32): every hand shows its result (drawn by draw_table), a banner sums up your round.
    #   Next round   button or Enter      Cash out   button or X: ends the session -> summary
    # If you went broke it's game over: the banner says so and the first button (or Enter) goes to the
    # summary instead. C still shows / hides the count (BJ-30)
    # Count quiz rounds (BJ-46, every QUIZ_EVERY rounds): the count was hidden all round, and the count panel's
    # spot asks for the running count. Type it (+3, -2, 0) and press Enter; both buttons stay disabled until
    # you've answered, then the panel says whether you were right

    def __init__(self, app):
        # Next round and Cash out buttons, side by side, and the quiz's answer box
        super().__init__(app)
        left = CENTER - BUTTON_WIDTH - BUTTON_GAP // 2
        self.next_button = Button((left, BUTTON_Y, BUTTON_WIDTH, BUTTON_HEIGHT), "Next round (Enter)")
        self.cash_out = Button((left + BUTTON_WIDTH + BUTTON_GAP, BUTTON_Y, BUTTON_WIDTH, BUTTON_HEIGHT),
                               "Cash out (X)")
        self.quiz_box = TextBox(QUIZ_BOX, max_length=QUIZ_MAX_LENGTH, digits_only=True, signed=True,
                                placeholder="+0")

    def you_are_broke(self):
        # True if you can't cover the minimum bet any more
        return self.app.table.players[0].is_broke()

    # Count quiz (BJ-46)

    def is_quiz_round(self):
        # True if this round asks for the count (answered or not)
        return self.app.count_quiz.is_quiz_round(self.app.table.round_number)

    def quiz_waiting(self):
        # True until you've answered this round's quiz
        return self.app.count_quiz.is_waiting(self.app.table.round_number)

    def answer_quiz(self):
        # Checks the typed count against the table's real running count; says what's wrong if it isn't a number
        guess = parse_count(self.quiz_box.text)
        if guess is None:
            self.quiz_box.show_error("Type a count, e.g. +3 or -2")
            return
        self.app.count_quiz.answer(self.app.table.round_number, guess, self.app.table.counter.running_count)
        self.quiz_box.focused = False
        self.update_buttons()

    # Frame hooks

    def enter(self):
        # Buttons match whether you went broke; an empty, focused answer box for a quiz round
        super().enter()
        self.quiz_box.text = ""
        self.quiz_box.error = ""
        self.quiz_box.focused = self.quiz_waiting()
        self.update_buttons()

    def update(self, dt):
        # Keeps the buttons current
        self.update_buttons()

    def update_buttons(self):
        # Broke: the first button goes to the summary and Cash out is disabled. Both wait for a quiz answer
        broke = self.you_are_broke()
        waiting = self.quiz_waiting()
        self.next_button.label = "See summary (Enter)" if broke else "Next round (Enter)"
        self.next_button.enabled = not waiting
        self.cash_out.enabled = not broke and not waiting   # nothing left to cash out: the first button ends it

    def finish(self, cash_out):
        # Clears the round (drops broke seats, reshuffles at the cut card), then the next round or the summary
        broke = self.you_are_broke()
        self.app.table.end_round()
        self.app.change_state(SUMMARY if broke or cash_out else BETTING)

    def handle_event(self, event):
        # A quiz waiting: typing and Enter go to the answer box. Otherwise Next round / Enter, or Cash out / X
        # (only while Cash out is enabled)
        self.update_buttons()
        if self.quiz_waiting():
            if self.quiz_box.handle_event(event) is not None:   # Enter
                self.answer_quiz()
            self.quiz_box.focused = True                        # the only text box: clicks mustn't unfocus it
            return
        is_key = event.type == pygame.KEYDOWN
        if self.next_button.is_clicked(event) or (is_key and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)):
            self.finish(cash_out=False)
        elif self.cash_out.is_clicked(event) or (is_key and event.key == pygame.K_x and self.cash_out.enabled):
            self.finish(cash_out=True)              # X follows the button: ignored while it's disabled

    def draw(self, surface):
        # The settled table, the results banner, the two buttons, and the quiz panel in a quiz round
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
        if self.is_quiz_round():
            self.draw_quiz(surface)

    def draw_quiz(self, surface):
        # Over the count panel's spot: the question and answer box, or how your answer went
        quiz = self.app.count_quiz
        left = QUIZ_PANEL.left + PADDING
        draw_rect(surface, FELT_DARK, QUIZ_PANEL, border_radius=PANEL_RADIUS)
        draw_text(surface, "Count quiz", (left, QUIZ_PANEL.top + 12), TEXT_SIZE, GOLD)
        result = quiz.result(self.app.table.round_number)
        if result is None:
            draw_text(surface, "What's the running count?", (left, QUIZ_PANEL.top + 46), SMALL_SIZE, GRAY)
            self.quiz_box.draw(surface)
            draw_text(surface, "Enter to answer", (QUIZ_BOX.right + 14, QUIZ_BOX.centery - SMALL_SIZE // 3),
                      SMALL_SIZE, GRAY)
            return
        headline, detail, color = quiz_feedback(*result)
        draw_text(surface, headline, (left, QUIZ_PANEL.top + 50), VALUE_SIZE, color)
        draw_text(surface, detail, (left, QUIZ_PANEL.top + 100), SMALL_SIZE, color)
        draw_text(surface, f"{quiz.correct} / {quiz.asked} right this session",
                  (left, QUIZ_PANEL.top + 150), SMALL_SIZE, GRAY)
