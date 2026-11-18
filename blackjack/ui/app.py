import pygame

from blackjack.ui.settings import (FELT_DARK, FELT_GREEN, FONT_NAME, FPS, GOLD, LETTERBOX, MIN_WINDOW_SIZE,
                                   START_FULLSCREEN, TEXT_SIZE, TITLE_SIZE, WHITE, WINDOW_HEIGHT, WINDOW_SIZE,
                                   WINDOW_TITLE, WINDOW_WIDTH)

MOUSE_EVENTS = (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION)


class App:
    # The pygame window and main loop. Every frame:
    #   handle events -> update -> draw -> present (scale + flip) -> clock.tick(FPS)
    # Never call input() or time.sleep() in here: both freeze the window. Anything timed
    # (deals, bot moves) uses the elapsed time passed to update() instead (BJ-29).
    # BJ-22 routes handle_event / update / draw to the current game screen.
    #
    # Resizable window: everything draws on self.screen, a fixed 1280x720 canvas. present() scales it
    # to fit the window (same shape, letterbox bars if needed), and mouse positions are converted back
    # to canvas coordinates before handle_event sees them, so screens never think about window size.
    # Opens fullscreen by default (START_FULLSCREEN); F11 toggles fullscreen.

    def __init__(self, fullscreen=START_FULLSCREEN):
        pygame.init()
        pygame.display.set_caption(WINDOW_TITLE)
        self.window = pygame.display.set_mode(WINDOW_SIZE, pygame.RESIZABLE)
        self.screen = pygame.Surface(WINDOW_SIZE)      # the canvas every screen draws on
        self.windowed_size = WINDOW_SIZE                # size to go back to when leaving fullscreen
        self.fullscreen = False
        if fullscreen:
            self.toggle_fullscreen()
        self.clock = pygame.time.Clock()
        self.running = False
        self.title_font = pygame.font.Font(FONT_NAME, TITLE_SIZE)
        self.text_font = pygame.font.Font(FONT_NAME, TEXT_SIZE)

    def run(self, max_frames=None):
        # Runs until the window is closed (or for max_frames frames, for tests), then shuts pygame down
        self.running = True
        frames = 0
        try:
            while self.running and (max_frames is None or frames < max_frames):
                for event in pygame.event.get():
                    self.handle_event(self.to_canvas_event(event))
                dt = self.clock.get_time() / 1000       # seconds since the last frame
                self.update(dt)
                self.draw(self.screen)
                self.present()
                self.clock.tick(FPS)
                frames += 1
        finally:
            pygame.quit()                               # clean exit, even if something crashed
        return frames

    # Window size

    def resize(self, size):
        # Called when the window is dragged to a new size; never smaller than MIN_WINDOW_SIZE
        width = max(size[0], MIN_WINDOW_SIZE[0])
        height = max(size[1], MIN_WINDOW_SIZE[1])
        self.window = pygame.display.set_mode((width, height), pygame.RESIZABLE)
        if not self.fullscreen:
            self.windowed_size = (width, height)

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.window = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)

    def scaled_rect(self):
        # Where the canvas goes in the window: as big as fits, same shape, centered
        window_w, window_h = self.window.get_size()
        scale = min(window_w / WINDOW_WIDTH, window_h / WINDOW_HEIGHT)
        width, height = round(WINDOW_WIDTH * scale), round(WINDOW_HEIGHT * scale)
        return pygame.Rect((window_w - width) // 2, (window_h - height) // 2, width, height)

    def present(self):
        # Scales the canvas into the window and shows it
        area = self.scaled_rect()
        self.window.fill(LETTERBOX)
        if area.size == WINDOW_SIZE:
            self.window.blit(self.screen, area)
        else:
            self.window.blit(pygame.transform.smoothscale(self.screen, area.size), area)
        pygame.display.flip()

    def to_canvas(self, pos):
        # Window pixel -> canvas pixel (can land outside the canvas when clicking a letterbox bar)
        area = self.scaled_rect()
        scale = area.width / WINDOW_WIDTH
        return (round((pos[0] - area.x) / scale), round((pos[1] - area.y) / scale))

    def to_canvas_event(self, event):
        # Mouse events get canvas coordinates, so screens can use fixed 1280x720 positions
        if event.type not in MOUSE_EVENTS:
            return event
        data = dict(event.dict, pos=self.to_canvas(event.pos))
        if event.type == pygame.MOUSEMOTION:
            scale = self.scaled_rect().width / WINDOW_WIDTH
            data["rel"] = (round(event.rel[0] / scale), round(event.rel[1] / scale))
        return pygame.event.Event(event.type, data)

    # Per-frame hooks

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
            self.resize(event.size)
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            self.toggle_fullscreen()

    def update(self, dt):
        # Game logic for this frame; dt = seconds since the last frame. Nothing to update yet
        pass

    def draw(self, surface):
        surface.fill(FELT_GREEN)
        pygame.draw.ellipse(surface, FELT_DARK, (80, 60, WINDOW_WIDTH - 160, WINDOW_HEIGHT - 120), width=6)
        title = self.title_font.render("Blackjack", True, GOLD)
        hint = self.text_font.render("F11: window / fullscreen · Esc to quit", True, WHITE)
        surface.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 30)))
        surface.blit(hint, hint.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 30)))


def run():
    App().run()
