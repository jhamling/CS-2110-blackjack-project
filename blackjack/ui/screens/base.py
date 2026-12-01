from blackjack.ui.settings import FELT_GREEN, GOLD, TITLE_SIZE, WINDOW_WIDTH
from blackjack.ui.draw import draw_text


class Screen:
    # One screen per game state. App calls these for the current state only:
    #   enter()            once, when the state starts
    #   handle_event(e)    input (mouse positions are already in 1280x720 canvas coordinates)
    #   update(dt)         per-frame logic; dt = seconds since the last frame
    #   draw(surface)      draws the whole screen on the 1280x720 canvas
    # To move on, a screen calls self.app.change_state(...) or self.app.follow_table().

    title = ""

    def __init__(self, app):
        # Every screen knows the app, so it can reach the table and change state
        self.app = app
        self.message = ""           # feedback line, e.g. "Can't split that hand"

    def enter(self):
        # Called when the state starts: clears the last message
        self.message = ""

    def handle_event(self, event):
        # Input for this screen; does nothing unless a screen overrides it
        pass

    def update(self, dt):
        # Per-frame logic; does nothing unless a screen overrides it
        pass

    def draw(self, surface):
        # Felt background and the screen's title, if it has one
        surface.fill(FELT_GREEN)
        if self.title:
            draw_text(surface, self.title, (WINDOW_WIDTH // 2, 60), TITLE_SIZE, GOLD, center=True)


class TimedScreen(Screen):
    # A state that plays itself: one table step every `delay` seconds (shorter at fast speed, see
    # App.delay), then follows the table to whatever state comes next. Uses the frame time measured
    # with pygame.time.get_ticks(), never time.sleep(), so the window keeps handling events meanwhile.

    def __init__(self, app, delay):
        # delay = seconds between steps at normal speed
        super().__init__(app)
        self.delay = delay
        self.timer = 0.0

    def enter(self):
        # Starts the wait for the first step from zero
        super().enter()
        self.timer = 0.0

    def update(self, dt):
        # One table step each time `delay` seconds have passed (less at fast speed)
        self.timer += dt
        if self.timer >= self.app.delay(self.delay):
            self.timer = 0.0
            self.app.table.step()
            self.app.follow_table()
