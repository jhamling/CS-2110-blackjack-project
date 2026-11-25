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

# Cards (drawn by blackjack/ui/draw.py; BJ-79 swaps in card images)
CARD_WIDTH = 80
CARD_HEIGHT = 112
CARD_RADIUS = 8                 # rounded corners
CARD_FAN = 28                   # how far each card in a hand sits to the right of the one before
CARD_FACE = (250, 250, 244)
CARD_EDGE = (70, 70, 70)
CARD_BLACK = (25, 25, 25)       # spades, clubs
CARD_RED = (200, 35, 45)        # hearts, diamonds
CARD_BACK = (36, 66, 140)
CARD_BACK_TRIM = (205, 215, 240)
HIGHLIGHT = (240, 200, 90)      # outline around the hand being played
