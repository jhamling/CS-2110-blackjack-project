import pygame

from blackjack.ui.draw import draw_text, line as draw_line, rect as draw_rect, text_size
from blackjack.ui.settings import (BUTTON_COLOR, BUTTON_DISABLED, BUTTON_HOVER, BUTTON_TEXT, GRAY, RED,
                                   SMALL_SIZE, TEXT_SIZE, WHITE)


class Button:
    # A clickable button (BJ-24). rect is in 1280x720 canvas coordinates; the app already converts mouse
    # positions to the canvas, so this works at any window size.
    #   draw(surface, mouse_pos)   lighter while the mouse is over it, grayed out when disabled
    #   is_clicked(event)          True for a left click inside it, only while enabled

    def __init__(self, rect, label, enabled=True):
        # rect is (x, y, width, height) on the 1280x720 canvas
        self.rect = pygame.Rect(rect)
        self.label = label
        self.enabled = enabled

    def is_hovered(self, mouse_pos):
        # True while the mouse is over an enabled button
        return self.enabled and self.rect.collidepoint(mouse_pos)

    def is_clicked(self, event):
        # True for a left click on an enabled button
        return (self.enabled and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and self.rect.collidepoint(event.pos))

    def draw(self, surface, mouse_pos=(-1, -1)):
        # Rounded box with the label; lighter on hover, gray when disabled
        if not self.enabled:
            color, text_color = BUTTON_DISABLED, GRAY
        else:
            color, text_color = (BUTTON_HOVER if self.is_hovered(mouse_pos) else BUTTON_COLOR), BUTTON_TEXT
        draw_rect(surface, color, self.rect, border_radius=10)
        draw_rect(surface, text_color, self.rect, width=2, border_radius=10)
        draw_text(surface, self.label, self.rect.center, TEXT_SIZE, text_color, center=True)


class Toggle(Button):
    # An on/off button (BJ-26), e.g. whether a bot sits down. Filled gold while on, outlined while off.
    #   handle_event(event)   flips `on` when clicked; returns True if it flipped

    def __init__(self, rect, label, on=False, enabled=True):
        # A button that remembers on / off
        super().__init__(rect, label, enabled)
        self.on = on

    def handle_event(self, event):
        # Flips on / off when clicked; True if it flipped
        if self.is_clicked(event):
            self.on = not self.on
            return True
        return False

    def draw(self, surface, mouse_pos=(-1, -1)):
        # Filled gold while on, like a normal button while off
        if not (self.on and self.enabled):
            super().draw(surface, mouse_pos)
            return
        border = WHITE if self.is_hovered(mouse_pos) else BUTTON_TEXT
        draw_rect(surface, BUTTON_TEXT, self.rect, border_radius=10)
        draw_rect(surface, border, self.rect, width=2, border_radius=10)
        draw_text(surface, self.label, self.rect.center, TEXT_SIZE, BUTTON_COLOR, center=True)


class TextBox:
    # A one-line text box for name and bet entry (BJ-25). rect is in canvas coordinates.
    #   handle_event(event)   click inside to focus (outside to unfocus); type, Backspace, Enter.
    #                         Returns the text when Enter is pressed, otherwise None
    #   show_error(message)   a screen's own rejection (e.g. bet over bankroll), shown under the box
    # Typed characters that aren't allowed (letters in a digits-only box, past max_length) are
    # refused with an error message instead of being added.

    def __init__(self, rect, max_length=12, digits_only=False, placeholder="", signed=False):
        # max_length = most characters it takes; digits_only for the bet box; signed also lets a digits-only
        # box start with + or - (the count quiz's running count, BJ-46)
        self.rect = pygame.Rect(rect)
        self.max_length = max_length
        self.digits_only = digits_only
        self.signed = signed
        self.placeholder = placeholder
        self.text = ""
        self.focused = False
        self.error = ""

    def show_error(self, message):
        # Shows a message in red under the box (cleared by the next good key)
        self.error = message

    def handle_event(self, event):
        # Click to focus; typing, Backspace and Enter while focused
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.focused = self.rect.collidepoint(event.pos)
            return None
        if event.type != pygame.KEYDOWN or not self.focused:
            return None
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            return self.text
        if event.key == pygame.K_BACKSPACE:
            self.text = self.text[:-1]
            self.error = ""
            return None
        char = event.unicode
        if not char or not char.isprintable():
            return None                         # Shift, arrows, etc.
        sign_ok = self.signed and not self.text and char in "+-"
        if self.digits_only and not char.isdigit() and not sign_ok:
            self.error = "Numbers only" + (" (+ or - first)" if self.signed else "")
        elif len(self.text) >= self.max_length:
            self.error = f"Max {self.max_length} characters"
        else:
            self.text += char
            self.error = ""
        return None

    def draw(self, surface):
        # The box, its text (or the gray placeholder), a blinking cursor, and any error
        border = BUTTON_TEXT if self.focused else GRAY
        draw_rect(surface, BUTTON_COLOR, self.rect, border_radius=8)
        draw_rect(surface, border, self.rect, width=2, border_radius=8)
        shown, color = (self.text, WHITE) if self.text else (self.placeholder, GRAY)
        top = self.rect.centery - text_size(shown or " ", TEXT_SIZE)[1] / 2    # text vertically centered
        text_rect = draw_text(surface, shown, (self.rect.left + 12, top), TEXT_SIZE, color)
        if self.focused and pygame.time.get_ticks() // 500 % 2 == 0:        # blinking cursor
            x = self.rect.left + 12 + (text_rect.width if self.text else 0) + 2
            draw_line(surface, WHITE, (x, self.rect.top + 10), (x, self.rect.bottom - 10), 2)
        if self.error:
            draw_text(surface, self.error, (self.rect.left, self.rect.bottom + 6), SMALL_SIZE, RED)
