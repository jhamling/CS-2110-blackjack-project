# Pygame window and drawing constants (sizes, timing, colors) in one place.
# Game rules live in blackjack/constants.py; this file is only about how things look.

# Every screen draws on a fixed WINDOW_SIZE canvas; the app scales it to whatever size the
# window is dragged to (keeping the shape, with letterbox bars), so layouts never change.
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
WINDOW_SIZE = (WINDOW_WIDTH, WINDOW_HEIGHT)
MIN_WINDOW_SIZE = (640, 360)    # the window can't be dragged smaller than this
START_FULLSCREEN = True         # open fullscreen; F11 switches to a WINDOW_SIZE window and back
WINDOW_TITLE = "Blackjack: Card-Counting Bots"
FPS = 60                        # frames per second the main loop is capped at
STEP_DELAY = 0.5                # seconds between automatic moves (deals, bot moves, dealer hits)

# Colors (R, G, B)
FELT_GREEN = (21, 101, 52)
FELT_DARK = (14, 70, 36)
WHITE = (245, 245, 240)
GOLD = (222, 184, 85)
GRAY = (170, 180, 170)
RED = (230, 90, 80)
LETTERBOX = (0, 0, 0)           # bars around the table when the window's shape doesn't match

# Fonts (None = pygame's default font, always available)
FONT_NAME = None
TITLE_SIZE = 64
TEXT_SIZE = 28
SMALL_SIZE = 22
