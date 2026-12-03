from pathlib import Path

# Pygame window and drawing constants (sizes, timing, colors) in one place.
# Game rules live in blackjack/constants.py; this file is only about how things look.

# Every screen draws on a fixed WINDOW_SIZE canvas; the app scales it to whatever size the
# window is dragged to (keeping the shape, with letterbox bars), so layouts never change.
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
WINDOW_SIZE = (WINDOW_WIDTH, WINDOW_HEIGHT)
MIN_WINDOW_SIZE = (640, 360)    # the window can't be dragged smaller than this
# Resolutions on the Settings screen (BJ-81): 16:9 and 16:10. The screen also always offers the monitor's own
# resolution. The game is 16:9, so 16:10 sizes get thin bars above and below
RESOLUTIONS = ((1280, 720), (1280, 800), (1600, 900), (1680, 1050), (1920, 1080), (1920, 1200),
               (2560, 1440), (2560, 1600), (3840, 2160), (3840, 2400))
START_FULLSCREEN = True         # open fullscreen; F11 switches to a WINDOW_SIZE window and back
WINDOW_TITLE = "Blackjack: Card-Counting Bots"
FPS = 60                        # frames per second the main loop is capped at
# Automatic moves (BJ-29) happen one at a time, timed with pygame.time.get_ticks() (never time.sleep(),
# so the window keeps responding). Seconds between moves at normal speed:
DEAL_DELAY = 0.5                # each card dealt (and the dealer blackjack check)
BOT_DELAY = 0.8                 # each bot decision
DEALER_DELAY = 0.7              # revealing the hole card, each dealer hit, paying out
CLICK_GUARD = 0.3               # after a click changes screens, clicks are ignored this long (BJ-33):
                                # a double-click can't press a button on the next screen
FAST_SPEED = 0.35               # fast speed multiplies every delay by this (F2 or the Speed button)
REVEAL_DELAY = 1.5              # seconds the bots' bets show after you lock in, before the deal starts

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
FALLBACK_FONTS = "dejavusans,arial,helvetica"   # system fonts to try if FONT_NAME can't load (BJ-34)
TITLE_SIZE = 64
TEXT_SIZE = 28
SMALL_SIZE = 22
# Info panels (count, edge, bot view, log) all use one style (blackjack/ui/panel.py) and three sizes:
HEADING_SIZE = 24               # panel titles
BODY_SIZE = 20                  # panel text
CAPTION_SIZE = 16               # labels, notes, keycaps

# Cards: images from assets/cards/ (BJ-79), or drawn shapes if the images can't be loaded
CARD_IMAGE_DIR = Path(__file__).resolve().parents[2] / "assets" / "cards"     # <repo>/assets/cards
CARD_BACK_IMAGE = "blue_back_intricate.png"     # the pack has 48 backs; only this one is copied in
CARD_WIDTH = 80
CARD_HEIGHT = 108               # same shape as the 800x1080 card images
CARD_RADIUS = 8                 # rounded corners
CARD_FAN = 28                   # how far each card in a hand sits to the right of the one before
CARD_FACE = (250, 250, 244)
CARD_EDGE = (70, 70, 70)
CARD_BLACK = (25, 25, 25)       # spades, clubs
CARD_RED = (200, 35, 45)        # hearts, diamonds
CARD_BACK = (36, 66, 140)
CARD_BACK_TRIM = (205, 215, 240)
HIGHLIGHT = (240, 200, 90)      # outline around the hand being played

# Summary chart lines, by seat (you first, then the bots in seat order)
SERIES_COLORS = ((240, 200, 90), (110, 180, 240), (235, 130, 190), (130, 225, 140), (190, 150, 240))

# Decision log panel (blackjack/ui/decision_log.py)
DECISION_LOG_SIZE = 6           # bot decisions kept; the oldest drops off when a new one comes in

# Bot decision view (blackjack/ui/decision_view.py, BJ-56): strategy chart cells by play
CHART_HIT = (205, 95, 85)
CHART_STAND = (215, 185, 90)
CHART_DOUBLE = (95, 160, 215)
CHART_SPLIT = (175, 130, 215)
CHART_SURRENDER = (235, 235, 230)   # late surrender (BJ-70)
CHART_NO_SPLIT = (60, 85, 66)   # a pair the chart doesn't split: plays as its total
CHART_TEXT = (20, 30, 22)       # the letter inside a cell
CHART_OFF = (90, 110, 95)       # a strategy table that wasn't checked
RAMP_ON = (215, 185, 90)        # Hi-Lo bet ramp: units being bet
RAMP_OFF = (30, 50, 36)         # units not bet

# Bot info pages (blackjack/ui/bot_pages.py): a card's value to the count
COUNT_PLUS = (130, 225, 140)
COUNT_ZERO = (170, 180, 170)
COUNT_MINUS = (230, 90, 80)
CARD_HOVER = (20, 88, 46)       # bot info overview: a bot card under the mouse

# Count panel shoe bar (blackjack/ui/count_panel.py)
SHOE_DEALT = (120, 135, 120)    # cards already dealt
SHOE_LEFT = (30, 50, 36)        # cards still in the shoe

# Panels and the toolbar (blackjack/ui/panel.py, blackjack/ui/toolbar.py)
PANEL_RADIUS = 12
PANEL_PADDING = 14
PANEL_TITLE_HEIGHT = 38         # title row; the panel's content starts under it
KEYCAP = (55, 85, 62)           # the key a panel / chip toggles with, drawn like a key on a keyboard
CHIP_OFF = (90, 110, 95)        # toolbar chip outline when its panel is off

# Buttons (blackjack/ui/widgets.py)
BUTTON_COLOR = (14, 70, 36)
BUTTON_HOVER = (30, 120, 64)
BUTTON_DISABLED = (40, 60, 45)
BUTTON_TEXT = (240, 200, 90)

# Result labels on the table (blackjack/ui/table_view.py), by result word
RESULT_COLORS = {
    "WIN": (130, 225, 140),
    "BLACKJACK": (240, 200, 90),
    "PUSH": (170, 180, 170),
    "LOSS": (230, 90, 80),
    "BUST": (230, 90, 80),
    "SURRENDER": (230, 150, 90),
}
