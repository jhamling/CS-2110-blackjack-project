import pygame

from blackjack.ui.draw import draw_text
from blackjack.ui.settings import BUTTON_COLOR, BUTTON_DISABLED, BUTTON_HOVER, BUTTON_TEXT, GRAY, TEXT_SIZE


class Button:
    # A clickable button (BJ-24). rect is in 1280x720 canvas coordinates; the app already converts mouse
    # positions to the canvas, so this works at any window size.
    #   draw(surface, mouse_pos)   lighter while the mouse is over it, grayed out when disabled
    #   is_clicked(event)          True for a left click inside it, only while enabled

    def __init__(self, rect, label, enabled=True):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.enabled = enabled

    def is_hovered(self, mouse_pos):
        return self.enabled and self.rect.collidepoint(mouse_pos)

    def is_clicked(self, event):
        return (self.enabled and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and self.rect.collidepoint(event.pos))

    def draw(self, surface, mouse_pos=(-1, -1)):
        if not self.enabled:
            color, text_color = BUTTON_DISABLED, GRAY
        else:
            color, text_color = (BUTTON_HOVER if self.is_hovered(mouse_pos) else BUTTON_COLOR), BUTTON_TEXT
        pygame.draw.rect(surface, color, self.rect, border_radius=10)
        pygame.draw.rect(surface, text_color, self.rect, width=2, border_radius=10)
        draw_text(surface, self.label, self.rect.center, TEXT_SIZE, text_color, center=True)
