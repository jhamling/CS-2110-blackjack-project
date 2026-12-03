import os
import pathlib
import time
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402  (after the SDL settings above)

from blackjack.ui.app import App                        # noqa: E402
from blackjack.ui.settings import (FELT_GREEN, FPS, LETTERBOX, MIN_WINDOW_SIZE,   # noqa: E402
                                   START_FULLSCREEN, WINDOW_SIZE, WINDOW_TITLE)

UI_DIR = pathlib.Path(__file__).resolve().parent.parent / "blackjack" / "ui"


class RecordingApp(App):
    # Logs the order of update / draw calls each frame
    def __init__(self):
        super().__init__()
        self.calls = []

    def update(self, dt):
        self.calls.append(("update", dt))

    def draw(self, surface):
        self.calls.append(("draw", None))
        super().draw(surface)


class CrashingApp(App):
    def draw(self, surface):
        raise RuntimeError("drawing failed")


class TestWindowAndLoop(unittest.TestCase):
    # BJ-21: fixed window + title; events -> update -> draw -> flip -> tick(60); clean exit

    def test_window_size_and_title(self):
        app = App()
        try:
            self.assertEqual(app.screen.get_size(), app.scaled_rect().size)   # canvas = the window's 16:9 area
            self.assertEqual(pygame.display.get_caption()[0], WINDOW_TITLE)
        finally:
            pygame.quit()

    def test_closing_window_exits_cleanly(self):
        app = App()
        pygame.event.post(pygame.event.Event(pygame.QUIT))
        frames = app.run(max_frames=600)                # would take 10 s if QUIT were ignored
        self.assertEqual(frames, 1)
        self.assertFalse(app.running)
        self.assertFalse(pygame.get_init())             # pygame.quit() ran

    def test_escape_quits(self):
        app = App()
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        self.assertEqual(app.run(max_frames=600), 1)

    def test_loop_order_and_frame_cap(self):
        app = RecordingApp()
        start = time.perf_counter()
        app.run(max_frames=30)
        took = time.perf_counter() - start
        self.assertEqual([name for name, _ in app.calls], ["update", "draw"] * 30)
        self.assertGreaterEqual(took, 29 / FPS * 0.9)   # capped at 60 FPS, not running flat out
        self.assertTrue(all(dt >= 0 for name, dt in app.calls if name == "update"))

    def test_quit_even_if_draw_crashes(self):
        app = CrashingApp()
        with self.assertRaises(RuntimeError):
            app.run(max_frames=5)
        self.assertFalse(pygame.get_init())


class ClickRecordingApp(App):
    # Logs the mouse positions handle_event receives (windowed, so it can be resized)
    def __init__(self):
        super().__init__(fullscreen=False)
        self.clicks = []

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.clicks.append(event.pos)
        super().handle_event(event)


class TestResizableWindow(unittest.TestCase):
    # The window can be dragged to any size; the 1280x720 table scales to fit with letterbox bars

    def setUp(self):
        self.app = App(fullscreen=False)

    def tearDown(self):
        pygame.quit()

    def test_opens_fullscreen_by_default(self):
        app = App()
        self.assertTrue(START_FULLSCREEN)
        self.assertTrue(app.fullscreen)
        self.assertTrue(app.window.get_flags() & pygame.FULLSCREEN)
        app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F11))   # F11: normal window
        self.assertFalse(app.fullscreen)
        self.assertEqual(app.window.get_size(), WINDOW_SIZE)
        self.assertTrue(app.window.get_flags() & pygame.RESIZABLE)

    def test_window_is_resizable(self):
        self.assertTrue(self.app.window.get_flags() & pygame.RESIZABLE)
        self.assertEqual(self.app.screen.get_size(), WINDOW_SIZE)       # a 1280x720 window: 1280x720 canvas

    def test_bigger_window_draws_more_pixels(self):
        # BJ-81: the canvas is as big as the window, so text and cards are drawn sharp, not stretched
        from blackjack.ui import draw
        small_text = draw.get_font(28).size("Blackjack")
        self.app.resize((1920, 1080))
        self.assertEqual(self.app.screen.get_size(), (1920, 1080))
        self.assertEqual(draw.px(100), 150)                              # 1.5 pixels per canvas unit
        big_text = draw.get_font(28).size("Blackjack")
        self.assertGreater(big_text[0], small_text[0] * 1.4)           # the font itself is 1.5x bigger
        self.assertAlmostEqual(draw.text_size("Blackjack", 28)[0], big_text[0] / 1.5)   # measured in canvas units
        self.app.draw(self.app.screen)
        self.app.present()
        self.assertEqual(self.app.to_canvas((960, 540)), (640, 360))

    def test_canvas_fits_any_window(self):
        for size, expected in (((1920, 1080), (0, 0, 1920, 1080)),       # same shape: fills it
                               ((1000, 1000), (0, 219, 1000, 562)),      # too tall: bars top and bottom
                               ((2000, 720), (360, 0, 1280, 720))):      # too wide: bars left and right
            self.app.resize(size)
            self.assertEqual(self.app.window.get_size(), size)
            self.assertEqual(tuple(self.app.scaled_rect()), expected)
            self.assertEqual(self.app.to_canvas(self.app.scaled_rect().center), (640, 360))

    def test_letterbox_and_table_pixels(self):
        self.app.resize((1000, 1000))
        self.app.draw(self.app.screen)
        self.app.present()
        self.assertEqual(self.app.window.get_at((500, 50))[:3], LETTERBOX)      # bar above the table
        table_pixel = self.app.window.get_at((20, 500))[:3]                   # table, scaled down
        self.assertTrue(all(abs(a - b) <= 4 for a, b in zip(table_pixel, FELT_GREEN)), table_pixel)  # smoothing blurs a bit

    def test_minimum_size(self):
        self.app.resize((300, 200))
        self.assertEqual(self.app.window.get_size(), MIN_WINDOW_SIZE)

    def test_drag_resize_event(self):
        self.app.handle_event(pygame.event.Event(pygame.VIDEORESIZE, size=(1600, 900), w=1600, h=900))
        self.assertEqual(self.app.window.get_size(), (1600, 900))

    def test_clicks_arrive_in_canvas_coordinates(self):
        app = ClickRecordingApp()
        app.resize((1920, 1080))                                         # 1.5x bigger than the canvas
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(960, 540), button=1))
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(150, 75), button=1))
        pygame.event.post(pygame.event.Event(pygame.QUIT))
        app.run(max_frames=5)
        self.assertEqual(app.clicks, [(640, 360), (100, 50)])

    def test_fullscreen_toggle_and_back(self):
        self.app.resize((1000, 700))
        self.app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F11))
        self.assertTrue(self.app.fullscreen)
        self.app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F11))
        self.assertEqual((self.app.fullscreen, self.app.window.get_size()), (False, (1000, 700)))


class TestNoBlockingCalls(unittest.TestCase):
    # BJ-21: no input() or time.sleep() in the pygame version; both freeze the window

    def test_pygame_ui_never_blocks(self):
        pygame_files = [p for p in UI_DIR.rglob("*.py") if p.name != "terminal.py"]    # screens/ too
        self.assertTrue(pygame_files)
        for path in pygame_files:
            code = "\n".join(line.split("#")[0] for line in path.read_text().splitlines())   # skip comments
            self.assertNotIn("input(", code, path.name)
            self.assertNotIn("sleep(", code, path.name)


if __name__ == "__main__":
    unittest.main()
