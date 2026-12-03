import pygame

from blackjack.constants import BETTING as TABLE_BETTING
from blackjack.game.count_quiz import CountQuiz
from blackjack.game.table import Table
from blackjack.ui.decision_log import DecisionLog
from blackjack.ui.draw import load_card_images, reset_caches, set_scale
from blackjack.ui.screens import SCREEN_FOR_STATE
from blackjack.ui.settings import (CLICK_GUARD, FAST_SPEED, FPS, LETTERBOX, MIN_WINDOW_SIZE, START_FULLSCREEN, WINDOW_HEIGHT,
                                   WINDOW_SIZE, WINDOW_TITLE, WINDOW_WIDTH)
from blackjack.ui.states import (BETTING, BOT_INFO, BOT_TURNS, DEALER_TURN, DEALING, INSURANCE, PLAYER_TURN, RESULTS,
                                 SETTINGS, SETUP, SIMULATION, TRANSITIONS, state_for_phase)
from blackjack.ui.toolbar import clicked_chip, draw_toolbar

MOUSE_EVENTS = (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION)
TABLE_STATES = (DEALING, INSURANCE, PLAYER_TURN, BOT_TURNS, DEALER_TURN, RESULTS)    # states that show the table
COUNT_STATES = (BETTING, *TABLE_STATES)         # screens with the panels and toolbar (not setup: keys are typed there)
NEXT_STEP_KEY = pygame.K_SPACE                  # in step mode: the next bot move (BJ-56)
SPEED_KEY = pygame.K_F2                         # fast / normal speed (BJ-29); works on every screen
# Everything you can turn on and off on the betting / table screens, by name: (key, keycap text, label).
# Each one is a chip on the toolbar too (toolbar.py); clicking the chip does the same as the key
TOGGLES = {
    "count": (pygame.K_c, "C", "Count"),        # the count panel (BJ-30)
    "edge": (pygame.K_e, "E", "Edge"),          # the shoe edge and each seat's expected $ (BJ-62), betting only
    "bots": (pygame.K_v, "V", "Bot view"),      # how each bot decides / bets (BJ-56)
    "log": (pygame.K_l, "L", "Bot log"),        # the last few bot decisions as text (BJ-31), table screens
    "step": (pygame.K_F3, "F3", "Step mode"),   # bot moves wait for Space (BJ-56), table screens
    "speed": (SPEED_KEY, "F2", "Fast"),         # fast speed (BJ-29)
}
CHIPS_ON = {BETTING: ("count", "edge", "bots", "step", "speed")}     # which chips each screen shows
TABLE_CHIPS = ("count", "bots", "log", "step", "speed")


class App:
    # The pygame window and main loop. Every frame:
    #   handle events -> update -> draw -> present (scale + flip) -> clock.tick(FPS)
    # Never call input() or time.sleep() in here: both freeze the window. Anything timed
    # (deals, bot moves) uses the elapsed time passed to update() instead, measured each frame
    # with pygame.time.get_ticks() (BJ-29), and app.delay() for how long to wait at the current speed.
    #
    # Game state machine (BJ-22): self.state holds the current state (blackjack/ui/states.py) and
    # each state has its own screen (blackjack/ui/screens/). The loop only runs the current screen's
    # handle_event / update / draw. Screens move on with change_state(), or follow_table() during a
    # round so the state always matches the table's phase (round flow, BJ-13).
    #
    # Resizable window: screens lay out in fixed 1280x720 canvas units. self.screen, the canvas they draw on,
    # is as big as the window's 16:9 area (letterbox bars if the window's shape differs), and draw.set_scale()
    # turns units into pixels, so text and cards are drawn sharp at the window's real resolution instead of
    # being stretched (BJ-81). Mouse positions are converted back to canvas units before handle_event sees
    # them, so screens never think about window size.
    # Opens fullscreen by default (START_FULLSCREEN); F11 toggles fullscreen (the Settings screen also picks
    # a window size, BJ-81), F2 fast / normal speed,
    # On the betting and table screens every panel can be turned on and off (TOGGLES): C count, E edge,
    # V bot view, L bot log (V and L share a spot: turning one on turns the other off), F3 step mode (each
    # bot move waits for Space; dealing and the dealer still play on their own), F2 speed. The toolbar
    # along the bottom shows each one's key and whether it's on, and clicking a chip works like the key.
    # The count stays hidden all through a count quiz round (BJ-46), and the edge hides with the count.

    def __init__(self, fullscreen=START_FULLSCREEN, seed=None, decks=None):
        # Opens the window (fullscreen unless told otherwise), loads fonts and card images,
        # makes one screen per state, and starts on setup. seed: every game (and Simulation mode run)
        # uses these shoes, e.g. for a demo (BJ-60); None = new shoes each time. decks: setup's starting choice
        self.seed = seed
        pygame.init()
        pygame.display.set_caption(WINDOW_TITLE)
        self.window = pygame.display.set_mode(WINDOW_SIZE, pygame.RESIZABLE)
        self.screen = pygame.Surface(WINDOW_SIZE)      # the canvas every screen draws on
        self.windowed_size = WINDOW_SIZE                # size to go back to when leaving fullscreen
        self.fullscreen_size = None                     # fullscreen resolution; None = the monitor's own (BJ-81)
        self.fullscreen = False
        if fullscreen:
            self.toggle_fullscreen()
        self.clock = pygame.time.Clock()
        self.running = False
        reset_caches()                                  # fonts/images from an earlier pygame.init() can't be reused
        load_card_images()                              # all 52 cards + the back, once (drawn cards if missing)
        self.fit_canvas()

        self.fast = False                               # fast speed: automatic moves wait FAST_SPEED as long
        self.show_count = True                          # count panel shown; hidden = practice counting yourself
        self.show_edge = False                          # edge panel and Expected column (BJ-62); off to start
        self.show_log = False                           # bot log instead of the bot view, top right (BJ-31)
        self.count_quiz = CountQuiz(every=0)            # off; Count trainer mode on setup turns it on (BJ-46)
        self.decision_log = DecisionLog()               # the last few bot decisions, for the panel (BJ-31)
        self.show_decisions = True                      # bot view: decisions in a round, bets between (BJ-56)
        self.step_mode = False                          # bot moves wait for Space (BJ-56)
        self.step_pending = False                       # Space was pressed: play the next bot move
        self.click_guard = 0.0                          # seconds left during which clicks are ignored

        self.table: Table | None = None                 # the game session, made on the setup screen
        self.screens = {state: screen_class(self) for state, screen_class in SCREEN_FOR_STATE.items()}
        self.state = SETUP
        if decks is not None:
            self.screens[SETUP].decks = decks
        self.screens[SETUP].enter()

    # Game state machine

    def change_state(self, new_state):
        # The only place self.state changes; refuses moves the round flow doesn't allow
        if new_state != self.state and new_state not in TRANSITIONS[self.state]:
            raise ValueError(f"Can't go from {self.state} to {new_state}")
        if new_state != self.state:
            self.state = new_state
            self.screens[new_state].enter()

    # Speed of the automatic moves (BJ-29)

    def toggle_speed(self):
        # Switches between normal and fast speed (F2 or the toolbar)
        self.fast = not self.fast

    # Panels and the toolbar

    def count_visible(self):
        # True when the count panel is showing its numbers (on, and not a quiz round)
        return self.show_count and not self.quiz_hides_count()

    def edge_visible(self):
        # The edge would give the count away, so it only shows while the count does
        return self.show_edge and self.count_visible()

    def toolbar_chips(self):
        # The chips for the current screen (toolbar.py): each toggle's key, label, whether it's on, and
        # whether it can be used right now (with a note why not)
        names = CHIPS_ON.get(self.state, TABLE_CHIPS if self.state in TABLE_STATES else ())
        states = {"count": self.show_count, "edge": self.show_edge, "bots": self.show_decisions,
                  "log": self.show_log, "step": self.step_mode, "speed": self.fast}
        chips = []
        for name in names:
            _, cap, label = TOGGLES[name]
            available, note = True, ""
            if name == "count" and self.quiz_hides_count():
                available, note = False, "quiz round"
            elif name == "edge" and not self.count_visible():
                available, note = False, "needs the count"
            elif name == "bots" and self.state == BETTING and not self.count_visible():
                available, note = False, "needs the count"      # the bots' bet math shows the count
            chips.append({"name": name, "key": cap, "label": label, "on": states[name], "available": available,
                          "note": note})
        return chips

    def toggle(self, name):
        # Turns one panel / mode on or off (its key or its chip); does nothing if it can't be used right now
        chip = next((c for c in self.toolbar_chips() if c["name"] == name), None)
        if chip is None or not chip["available"]:
            return
        if name == "count":
            self.show_count = not self.show_count
        elif name == "edge":
            self.show_edge = not self.show_edge
        elif name == "bots":
            self.show_decisions = not self.show_decisions
            self.show_log = self.show_log and not self.show_decisions      # they share a spot
        elif name == "log":
            self.show_log = not self.show_log
            self.show_decisions = self.show_decisions and not self.show_log
        elif name == "step":
            self.toggle_step_mode()
        else:
            self.toggle_speed()

    def draw_toolbar(self, surface):
        # The toolbar for the current screen (the betting and table screens call this)
        draw_toolbar(surface, self.toolbar_chips())

    def toggle_step_mode(self):
        # Step mode on / off (F3); turning it off lets the bots play on their own again
        self.step_mode = not self.step_mode
        self.step_pending = False

    def take_step(self):
        # In step mode: True once per Space press (the bot turn screen plays one move for it)
        pending, self.step_pending = self.step_pending, False
        return pending

    def delay(self, seconds):
        # How long a wait of `seconds` (at normal speed) lasts at the current speed
        return seconds * FAST_SPEED if self.fast else seconds

    def mouse_pos(self):
        # The mouse position in 1280x720 canvas coordinates (for hover effects)
        return self.to_canvas(pygame.mouse.get_pos())

    # Count trainer quiz (BJ-46)

    def quiz_round(self):
        # The round the betting / table screens are showing: while the table waits on bets that's the next one
        # (take_bets numbers it), otherwise the one being played
        if self.table is None:
            raise RuntimeError("No table yet: the setup screen creates it")
        return self.table.round_number + (1 if self.table.phase == TABLE_BETTING else 0)

    def quiz_hides_count(self):
        # True from the betting screen of a quiz round until you've answered: the count stays hidden and
        # C can't show it
        if self.table is None or self.state not in COUNT_STATES:
            return False
        return self.count_quiz.is_waiting(self.quiz_round())

    def follow_table(self):
        # During a round: switch to the state for the table's current phase
        if self.table is None:
            raise RuntimeError("No table yet: the setup screen creates it")
        self.change_state(state_for_phase(self.table.phase))

    def run(self, max_frames=None):
        # Runs until the window is closed (or for max_frames frames, for tests), then shuts pygame down
        self.running = True
        frames = 0
        last_ticks = pygame.time.get_ticks()
        try:
            while self.running and (max_frames is None or frames < max_frames):
                for event in pygame.event.get():
                    self.handle_event(self.to_canvas_event(event))
                self.fit_canvas()                       # the window may have changed size
                now = pygame.time.get_ticks()           # ms since pygame.init()
                dt = (now - last_ticks) / 1000          # seconds since the last frame
                last_ticks = now
                self.update(dt)
                self.draw(self.screen)
                self.present()
                self.clock.tick(FPS)
                frames += 1
        finally:
            pygame.quit()                               # clean exit, even if something crashed
        return frames

    # Window size

    def fit_canvas(self):
        # Makes the canvas exactly as big as the window's 16:9 area, and tells draw.py the new scale, so
        # every screen is drawn at the window's real resolution (sharp, not stretched)
        area = self.scaled_rect()
        if self.screen.get_size() != area.size:
            self.screen = pygame.Surface(area.size)
        set_scale(area.width / WINDOW_WIDTH)

    def resize(self, size):
        # Called when the window is dragged to a new size; never smaller than MIN_WINDOW_SIZE
        width = max(size[0], MIN_WINDOW_SIZE[0])
        height = max(size[1], MIN_WINDOW_SIZE[1])
        self.window = pygame.display.set_mode((width, height), pygame.RESIZABLE)
        if not self.fullscreen:
            self.windowed_size = (width, height)
        self.fit_canvas()

    def toggle_fullscreen(self):
        # Switches between fullscreen (at fullscreen_size, or the monitor's own resolution) and a resizable
        # window of windowed_size (F11)
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.window = pygame.display.set_mode(self.fullscreen_size or (0, 0), pygame.FULLSCREEN)
        else:
            # Called twice on purpose: with SDL 2.28 (pip's pygame 2.6.1) the first call only leaves
            # fullscreen and keeps the fullscreen size; the second sets the window size
            pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
            self.window = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
        self.fit_canvas()

    def size_for(self, fullscreen):
        # The size this mode uses: windowed_size, or the fullscreen resolution (the monitor's own if none was picked)
        if not fullscreen:
            return self.windowed_size
        if self.fullscreen_size:
            return self.fullscreen_size
        desktop = pygame.display.get_desktop_sizes()
        return tuple(desktop[0]) if desktop else self.window.get_size()

    def display_matches(self, size, fullscreen):
        # True if the display already is `size` in this mode
        if fullscreen != self.fullscreen or tuple(size) != self.size_for(fullscreen):
            return False
        return fullscreen or self.window.get_size() == tuple(size)

    def apply_display(self, size, fullscreen):
        # Settings screen (BJ-81): fullscreen at `size`, or a window of `size`. The size is kept for that mode,
        # so F11 switches between the two choices. Returns False (and changes nothing) if that's already the display
        if self.display_matches(size, fullscreen):
            return False
        size = tuple(size)
        if fullscreen:
            self.fullscreen_size = size
            if self.fullscreen:                         # already fullscreen: just change the resolution
                self.window = pygame.display.set_mode(size, pygame.FULLSCREEN)
                self.fit_canvas()
            else:
                self.toggle_fullscreen()                # the same code as F11
        else:
            self.windowed_size = size
            if self.fullscreen:
                self.toggle_fullscreen()                # leaves fullscreen into a window of windowed_size
            else:
                self.window = pygame.display.set_mode(size, pygame.RESIZABLE)
        self.fit_canvas()
        return True

    def scaled_rect(self):
        # Where the canvas goes in the window: as big as fits, same shape, centered
        window_w, window_h = self.window.get_size()
        scale = min(window_w / WINDOW_WIDTH, window_h / WINDOW_HEIGHT)
        width, height = round(WINDOW_WIDTH * scale), round(WINDOW_HEIGHT * scale)
        return pygame.Rect((window_w - width) // 2, (window_h - height) // 2, width, height)

    def present(self):
        # Puts the canvas in the window (already the right size, see fit_canvas) and shows it
        area = self.scaled_rect()
        self.window.fill(LETTERBOX)
        if self.screen.get_size() == area.size:
            self.window.blit(self.screen, area)
        else:                                           # only until fit_canvas catches up with a resize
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
        # Window-wide keys first (quit, resize, fullscreen); everything else goes to the current screen
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
            self.resize(event.size)
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.state in (SETTINGS, SIMULATION):
                self.change_state(SETUP)                # Esc on Settings / Simulation means Back, not quit
            elif self.state == BOT_INFO:
                self.screens[BOT_INFO].go_back()        # a bot's page -> the overview -> setup
            else:
                self.running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            self.toggle_fullscreen()
        elif event.type == pygame.KEYDOWN and event.key == SPEED_KEY and self.state not in COUNT_STATES:
            self.toggle_speed()                         # F2 works everywhere; on these screens via toggle()
        elif event.type == pygame.KEYDOWN and self.state in COUNT_STATES and \
                any(event.key == k for k, _, _ in TOGGLES.values()):
            self.toggle(next(name for name, (k, _, _) in TOGGLES.items() if k == event.key))
        elif self.state in COUNT_STATES and self.click_guard == 0 and clicked_chip(self.toolbar_chips(), event):
            self.toggle(clicked_chip(self.toolbar_chips(), event))
        elif (event.type == pygame.KEYDOWN and event.key == NEXT_STEP_KEY and self.step_mode
              and self.state == BOT_TURNS):
            self.step_pending = True
        elif event.type == pygame.MOUSEBUTTONDOWN and self.click_guard > 0:
            return                                      # the rest of a double-click that changed screens
        else:
            before = self.state
            self.screens[self.state].handle_event(event)
            if event.type == pygame.MOUSEBUTTONDOWN and self.state != before:
                self.click_guard = CLICK_GUARD

    def update(self, dt):
        # dt = seconds since the last frame; automatic states (dealing, bots, dealer) use it to pace moves
        self.click_guard = max(0.0, self.click_guard - dt)
        self.screens[self.state].update(dt)
        if self.table is not None:
            self.decision_log.sync(self.table)          # picks up the bots' new decisions, if any

    def draw(self, surface):
        # The current screen draws the whole canvas
        self.screens[self.state].draw(surface)


def run(seed=None, decks=None):
    # Starts the pygame version (main.py calls this; --seed / --demo pass a seed and deck count)
    App(seed=seed, decks=decks).run()
