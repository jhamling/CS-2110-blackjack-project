import pygame

from blackjack.ui.draw import draw_text
from blackjack.ui.screens.base import Screen
from blackjack.ui.settings import GOLD, GRAY, MIN_WINDOW_SIZE, RESOLUTIONS, SMALL_SIZE, TEXT_SIZE, WHITE, WINDOW_WIDTH
from blackjack.ui.states import SETUP
from blackjack.ui.widgets import Button, Toggle

CENTER = WINDOW_WIDTH // 2

# Layout (1280x720 canvas), top to bottom
SIZE_LABEL_Y = 125
SIZES_Y = 150                   # resolution buttons, up to PER_ROW per row
ROW_STEP = 58
PER_ROW = 5
MODE_LABEL_Y = 380
MODES_Y = 405                   # Windowed / Fullscreen
NOW_Y = 490                     # "Now: ..."
APPLY_Y = 525
MESSAGE_Y = 605
BACK_BUTTON = (40, 650, 160, 50)
CHOICE_WIDTH, CHOICE_HEIGHT, GAP = 200, 48, 16


def available_sizes(desktop_sizes, presets=RESOLUTIONS, minimum=MIN_WINDOW_SIZE):
    # The presets that fit the screen (the first monitor in desktop_sizes) and aren't below the minimum
    # window size, plus the screen's own resolution, smallest first. No desktop size known: every preset
    # that's big enough
    screen = tuple(desktop_sizes[0]) if desktop_sizes else None
    sizes = {tuple(size) for size in presets
             if size[0] >= minimum[0] and size[1] >= minimum[1]
             and (screen is None or (size[0] <= screen[0] and size[1] <= screen[1]))}
    if screen is not None and screen[0] >= minimum[0] and screen[1] >= minimum[1]:
        sizes.add(screen)
    return sorted(sizes)


def size_text(size):
    # (1600, 900) -> "1600 x 900"
    return f"{size[0]} x {size[1]}"


def row(count, y):
    # `count` button rects side by side, centered on the canvas
    left = CENTER - (count * CHOICE_WIDTH + (count - 1) * GAP) // 2
    return [(left + i * (CHOICE_WIDTH + GAP), y, CHOICE_WIDTH, CHOICE_HEIGHT) for i in range(count)]


def grid(count, y):
    # `count` button rects in centered rows of up to PER_ROW, starting at y
    rects = []
    for start in range(0, count, PER_ROW):
        rects += row(min(PER_ROW, count - start), y + (start // PER_ROW) * ROW_STEP)
    return rects


class SettingsScreen(Screen):
    # SETTINGS (BJ-81): resolution and display mode, picked separately, so any size works both windowed and
    # fullscreen. Every screen still draws on the fixed 1280x720 canvas and App.present() scales it to the
    # window, so only the window changes.
    #   Size buttons        16:9 presets that fit the monitor (the chosen one is highlighted)
    #   Windowed / Fullscreen   switching shows the size that mode uses now, until a size is picked
    #   Apply / Enter       App.apply_display(): fullscreen at that resolution, or a window of that size.
    #                       Disabled while the choice is what's already in use. F11 then switches between
    #                       the windowed and fullscreen choices
    #   Back / Esc / Backspace   back to setup (Esc here doesn't quit the game)
    # Until something is picked, the choices follow the real window, so a drag-resize or F11 shows up here.

    title = "Settings"

    def __init__(self, app):
        # Size buttons are built in enter(), once the monitor size is known
        super().__init__(app)
        self.sizes = []
        self.size_buttons = []
        self.mode_buttons = [Toggle(rect, label) for rect, label in zip(row(2, MODES_Y), ("Windowed", "Fullscreen"))]
        self.apply_button = Button((CENTER - 170, APPLY_Y, 340, 55), "Apply")
        self.back = Button(BACK_BUTTON, "Back")
        self.size_choice = None         # the chosen preset (None: the mode's size isn't a preset)
        self.fullscreen_choice = False
        self.picked = False             # True once the player picks something that isn't applied yet
        self.size_picked = False        # True once a size button was clicked (switching mode then keeps it)

    def enter(self):
        # Offers the sizes that fit this monitor and starts from the current window
        super().enter()
        self.sizes = available_sizes(pygame.display.get_desktop_sizes())
        self.size_buttons = [Toggle(rect, size_text(size))
                             for rect, size in zip(grid(len(self.sizes), SIZES_Y), self.sizes)]
        self.picked = self.size_picked = False
        self.follow_window()
        self.update_buttons()

    def mode_size(self, fullscreen):
        # The preset this mode uses now, or None if its size isn't one of the presets shown
        size = self.app.size_for(fullscreen)
        return size if size in self.sizes else None

    def follow_window(self):
        # The choices match the display as it is now (after a drag-resize, F11, or Apply)
        self.fullscreen_choice = self.app.fullscreen
        self.size_choice = self.mode_size(self.fullscreen_choice)

    def chosen_size(self):
        # The picked preset, or the chosen mode's current size when none is picked
        return self.size_choice or self.app.size_for(self.fullscreen_choice)

    def update_buttons(self):
        # Highlights the choices; Apply only when the choice differs from what's in use
        for button, size in zip(self.size_buttons, self.sizes):
            button.on = size == self.size_choice
        self.mode_buttons[0].on = not self.fullscreen_choice
        self.mode_buttons[1].on = self.fullscreen_choice
        self.apply_button.enabled = not self.app.display_matches(self.chosen_size(), self.fullscreen_choice)

    def apply(self):
        # Sets the window to the choice; picking what's already in use does nothing
        self.update_buttons()
        if not self.apply_button.enabled:
            return
        size = self.chosen_size()
        self.app.apply_display(size, self.fullscreen_choice)
        self.picked = self.size_picked = False
        self.follow_window()
        self.update_buttons()
        self.message = f"Applied: {size_text(size)}, {'fullscreen' if self.app.fullscreen else 'windowed'}"

    def update(self, dt):
        # Follows the real window until something is picked
        if not self.picked:
            self.follow_window()
        self.update_buttons()

    def handle_event(self, event):
        # Size / mode buttons pick, Apply or Enter applies, Back or Backspace returns to setup
        is_key = event.type == pygame.KEYDOWN
        for button, size in zip(self.size_buttons, self.sizes):
            if button.is_clicked(event):
                self.size_choice, self.picked, self.size_picked, self.message = size, True, True, ""
        for button, fullscreen in zip(self.mode_buttons, (False, True)):
            if button.is_clicked(event):
                self.fullscreen_choice, self.picked, self.message = fullscreen, True, ""
                if not self.size_picked:                # no size picked yet: show the size this mode uses
                    self.size_choice = self.mode_size(fullscreen)
        self.update_buttons()
        if self.apply_button.is_clicked(event) or (is_key and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)):
            self.apply()
        elif self.back.is_clicked(event) or (is_key and event.key == pygame.K_BACKSPACE):
            self.app.change_state(SETUP)

    def draw(self, surface):
        # Size buttons, mode buttons, the real window size, Apply, any message, and Back
        super().draw(surface)
        mouse = self.app.mouse_pos()
        draw_text(surface, "Resolution", (CENTER, SIZE_LABEL_Y), TEXT_SIZE, GOLD, center=True)
        if self.size_buttons:
            for button in self.size_buttons:
                button.draw(surface, mouse)
            desktop = pygame.display.get_desktop_sizes()
            note = (f"Your screen is {size_text(desktop[0])}. 16:10 sizes get thin bars above and below"
                    if desktop else "16:9 and 16:10 sizes")
        else:
            note = (f"Your screen is smaller than {size_text(RESOLUTIONS[0])}: "
                    f"use Fullscreen or drag the window to resize it")
        rows = max(1, -(-len(self.size_buttons) // PER_ROW))
        draw_text(surface, note, (CENTER, SIZES_Y + rows * ROW_STEP + 10), SMALL_SIZE, GRAY, center=True)

        draw_text(surface, "Display", (CENTER, MODE_LABEL_Y), TEXT_SIZE, GOLD, center=True)
        for button in self.mode_buttons:
            button.draw(surface, mouse)

        window = self.app.window.get_size()
        now = f"Now: {size_text(window)}, {'fullscreen' if self.app.fullscreen else 'windowed'}"
        draw_text(surface, now, (CENTER, NOW_Y), SMALL_SIZE, WHITE, center=True)
        self.apply_button.draw(surface, mouse)
        if self.message:
            draw_text(surface, self.message, (CENTER, MESSAGE_Y), SMALL_SIZE, GOLD, center=True)
        elif self.size_choice is None and self.size_buttons:
            draw_text(surface, "The current size isn't one of these: pick one to apply", (CENTER, MESSAGE_Y),
                      SMALL_SIZE, GRAY, center=True)
        self.back.draw(surface, mouse)
