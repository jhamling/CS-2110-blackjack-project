import os
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.ui.app import App                        # noqa: E402
from blackjack.ui.screens.settings import available_sizes  # noqa: E402
from blackjack.ui.settings import RESOLUTIONS           # noqa: E402
from blackjack.ui.states import BETTING, BOT_INFO, SETTINGS, SETUP, STATES, TRANSITIONS  # noqa: E402

DESKTOP = "blackjack.ui.screens.settings.pygame.display.get_desktop_sizes"


def key(app, k):
    app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=""))


def click(app, button):
    app.click_guard = 0                                 # a deliberate click, not the end of a double-click
    app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=button.rect.center))


class TestAvailableSizes(unittest.TestCase):
    # BJ-81: only sizes that fit the monitor and are at least MIN_WINDOW_SIZE

    def test_fits_the_monitor(self):
        self.assertEqual(available_sizes([(1920, 1080)]),
                         [(1280, 720), (1280, 800), (1600, 900), (1680, 1050), (1920, 1080)])
        self.assertEqual(available_sizes([(3840, 2400)]), sorted(RESOLUTIONS))   # e.g. a 4K 16:10 laptop
        self.assertEqual(available_sizes([(1920, 1080), (3840, 2160)]), available_sizes([(1920, 1080)]))

    def test_the_screens_own_resolution_is_always_offered(self):
        self.assertIn((1920, 1200), available_sizes([(1920, 1200)]))
        self.assertEqual(available_sizes([(1366, 768)]), [(1280, 720), (1366, 768)])     # not a preset
        self.assertEqual(available_sizes([(1024, 768)]), [(1024, 768)])  # smaller than every preset

    def test_minimum_and_unknown_monitor(self):
        self.assertEqual(available_sizes([(1920, 1080)], minimum=(1600, 900)), [(1600, 900), (1680, 1050),
                                                                               (1920, 1080)])
        self.assertEqual(available_sizes([(600, 300)]), [])            # the screen itself is below the minimum
        self.assertEqual(available_sizes([]), sorted(RESOLUTIONS))    # monitor size unknown: all of them

    def test_presets_are_16_by_9_or_16_by_10(self):
        for width, height in RESOLUTIONS:
            self.assertIn(width * 9 == height * 16 or width * 10 == height * 16, (True,), (width, height))


class AppTestCase(unittest.TestCase):
    # A windowed App on a pretend 1920x1080 monitor. The dummy display has no real monitor, so every
    # set_mode call is recorded: in fullscreen the dummy always gives 1024x768 whatever was asked for,
    # so fullscreen tests check what the game asked for (self.last_mode()) instead of the window it got

    def setUp(self):
        patcher = patch(DESKTOP, return_value=[(1920, 1080)])
        self.desktop = patcher.start()
        self.addCleanup(patcher.stop)
        real_set_mode = pygame.display.set_mode
        self.modes = []

        def record(size=(0, 0), flags=0, *args, **kwargs):
            self.modes.append((tuple(size), flags))
            return real_set_mode(size, flags, *args, **kwargs)
        mode_patcher = patch("blackjack.ui.app.pygame.display.set_mode", side_effect=record)
        mode_patcher.start()
        self.addCleanup(mode_patcher.stop)
        self.app = App(fullscreen=False)

    def last_mode(self):
        # (size, fullscreen?) of the last set_mode call
        size, flags = self.modes[-1]
        return size, bool(flags & pygame.FULLSCREEN)

    def tearDown(self):
        pygame.quit()

    def open_settings(self, desktop=(1920, 1080)):
        # Clicks Settings on the setup screen, with a pretend monitor of `desktop`
        self.desktop.return_value = [desktop]
        click(self.app, self.app.screens[SETUP].settings_button)
        self.assertEqual(self.app.state, SETTINGS)
        return self.app.screens[SETTINGS]


class TestTransitions(AppTestCase):
    # BJ-81: SETUP <-> SETTINGS allowed, everything else refused

    def test_setup_and_settings_only(self):
        self.assertIn(SETTINGS, TRANSITIONS[SETUP])
        self.assertEqual(TRANSITIONS[SETTINGS], {SETUP})
        for state in STATES:
            if state != SETUP:
                self.assertNotIn(SETTINGS, TRANSITIONS[state], state)

    def test_refused_moves(self):
        self.open_settings()
        with self.assertRaises(ValueError):
            self.app.change_state(BETTING)                          # straight from settings to betting
        self.app.change_state(SETUP)
        self.app.change_state(BOT_INFO)
        with self.assertRaises(ValueError):
            self.app.change_state(SETTINGS)                         # bot info -> settings

    def test_back_button_esc_and_backspace(self):
        screen = self.open_settings()
        click(self.app, screen.back)
        self.assertEqual(self.app.state, SETUP)
        self.open_settings()
        key(self.app, pygame.K_ESCAPE)                              # Esc on Settings is Back, not quit
        self.assertEqual(self.app.state, SETUP)
        self.open_settings()
        key(self.app, pygame.K_BACKSPACE)
        self.assertEqual(self.app.state, SETUP)
        self.app.running = True
        key(self.app, pygame.K_ESCAPE)                              # on setup, Esc still quits
        self.assertFalse(self.app.running)

    def test_esc_on_settings_doesnt_quit(self):
        self.open_settings()
        self.app.running = True
        key(self.app, pygame.K_ESCAPE)
        self.assertTrue(self.app.running)


class TestApply(AppTestCase):
    # BJ-81: any resolution windowed or fullscreen; Apply sets it, F11 switches between the two choices,
    # and picking what's already in use does nothing

    def size_button(self, screen, size):
        return screen.size_buttons[screen.sizes.index(size)]

    def test_windowed_at_a_size(self):
        self.assertTrue(self.app.apply_display((1600, 900), False))
        self.assertEqual(self.app.windowed_size, (1600, 900))
        self.assertEqual(self.app.window.get_size(), (1600, 900))
        self.assertFalse(self.app.fullscreen)
        self.assertFalse(self.app.apply_display((1600, 900), False))   # already that: nothing to do

    def test_fullscreen_at_a_size(self):
        self.assertTrue(self.app.apply_display((1600, 900), True))
        self.assertTrue(self.app.fullscreen)
        self.assertEqual(self.app.fullscreen_size, (1600, 900))
        self.assertEqual(self.last_mode(), ((1600, 900), True))
        self.assertEqual(self.app.windowed_size, (1280, 720))       # the window size is kept separately
        calls = len(self.modes)
        self.assertFalse(self.app.apply_display((1600, 900), True))
        self.assertEqual(len(self.modes), calls)                    # already that: set_mode isn't called
        self.assertTrue(self.app.apply_display((1280, 720), True))  # another resolution while fullscreen
        self.assertEqual(self.last_mode(), ((1280, 720), True))

    def test_f11_switches_between_the_two_choices(self):
        self.app.apply_display((1600, 900), False)
        self.app.apply_display((1280, 720), True)
        key(self.app, pygame.K_F11)
        self.assertEqual(self.last_mode(), ((1600, 900), False))
        self.assertEqual(self.app.window.get_size(), (1600, 900))
        key(self.app, pygame.K_F11)
        self.assertEqual(self.last_mode(), ((1280, 720), True))

    def test_fullscreen_defaults_to_the_monitor_resolution(self):
        self.assertIsNone(self.app.fullscreen_size)
        self.assertEqual(self.app.size_for(True), (1920, 1080))
        self.assertEqual(self.app.size_for(False), (1280, 720))

    def test_screen_windowed_at_a_size(self):
        screen = self.open_settings()
        self.assertEqual(screen.sizes, [(1280, 720), (1280, 800), (1600, 900), (1680, 1050), (1920, 1080)])
        self.assertEqual([b.on for b in screen.size_buttons], [True, False, False, False, False])  # current one
        self.assertTrue(screen.mode_buttons[0].on and not screen.mode_buttons[1].on)  # windowed
        self.assertFalse(screen.apply_button.enabled)               # nothing changed yet
        key(self.app, pygame.K_RETURN)                              # Enter with nothing changed: nothing
        self.assertEqual(self.app.window.get_size(), (1280, 720))
        click(self.app, self.size_button(screen, (1600, 900)))
        self.assertEqual([b.on for b in screen.size_buttons], [False, False, True, False, False])
        self.assertTrue(screen.apply_button.enabled)
        click(self.app, screen.apply_button)
        self.assertEqual(self.app.window.get_size(), (1600, 900))
        self.assertEqual(screen.message, "Applied: 1600 x 900, windowed")
        self.assertFalse(screen.apply_button.enabled)
        self.app.draw(self.app.screen)

    def test_screen_fullscreen_at_a_size_starting_fullscreen(self):
        # The game opens fullscreen at the monitor's resolution; picking a size changes the fullscreen resolution
        self.app.toggle_fullscreen()
        screen = self.open_settings()
        self.assertTrue(screen.mode_buttons[1].on)
        self.assertTrue(self.size_button(screen, (1920, 1080)).on)  # the monitor's own resolution
        click(self.app, self.size_button(screen, (1600, 900)))
        self.assertTrue(screen.mode_buttons[1].on)                  # still fullscreen: the size is for fullscreen
        click(self.app, screen.apply_button)
        self.assertTrue(self.app.fullscreen)
        self.assertEqual(self.last_mode(), ((1600, 900), True))
        self.assertEqual(screen.message, "Applied: 1600 x 900, fullscreen")

    def test_screen_from_fullscreen_to_a_window(self):
        self.app.toggle_fullscreen()
        screen = self.open_settings()
        click(self.app, screen.mode_buttons[0])                     # Windowed: shows the window's size
        self.assertTrue(self.size_button(screen, (1280, 720)).on)
        click(self.app, self.size_button(screen, (1600, 900)))
        click(self.app, screen.apply_button)
        self.assertFalse(self.app.fullscreen)
        self.assertEqual(self.app.window.get_size(), (1600, 900))

    def test_screen_size_then_mode_keeps_the_size(self):
        screen = self.open_settings()
        click(self.app, self.size_button(screen, (1600, 900)))
        click(self.app, screen.mode_buttons[1])                     # picked size stays picked
        self.assertTrue(self.size_button(screen, (1600, 900)).on)
        click(self.app, screen.apply_button)
        self.assertEqual(self.last_mode(), ((1600, 900), True))

    def test_follows_the_real_window(self):
        screen = self.open_settings()
        self.app.handle_event(pygame.event.Event(pygame.VIDEORESIZE, size=(1000, 600), w=1000, h=600))
        self.app.update(0)
        self.assertIsNone(screen.size_choice)                       # dragged to a size that isn't a preset
        self.assertFalse(any(b.on for b in screen.size_buttons))
        self.assertFalse(screen.apply_button.enabled)
        self.app.draw(self.app.screen)
        self.app.handle_event(pygame.event.Event(pygame.VIDEORESIZE, size=(1600, 900), w=1600, h=900))
        self.app.update(0)
        self.assertEqual(screen.size_choice, (1600, 900))
        key(self.app, pygame.K_F11)
        self.app.update(0)
        self.assertTrue(screen.mode_buttons[1].on)                  # F11 shows up as Fullscreen
        self.assertEqual(screen.size_choice, (1920, 1080))          # at the monitor's resolution
        self.app.draw(self.app.screen)

    def test_small_monitor_offers_its_own_resolution(self):
        screen = self.open_settings(desktop=(1024, 768))
        self.assertEqual(screen.sizes, [(1024, 768)])               # no preset fits: just the screen's own
        self.app.draw(self.app.screen)
        click(self.app, screen.mode_buttons[1])
        click(self.app, screen.size_buttons[0])
        click(self.app, screen.apply_button)
        self.assertTrue(self.app.fullscreen)
        self.assertEqual(self.last_mode(), ((1024, 768), True))
        self.assertEqual(self.app.windowed_size, (1280, 720))

    def test_screen_smaller_than_the_minimum_can_still_go_fullscreen(self):
        screen = self.open_settings(desktop=(600, 300))
        self.assertEqual(screen.size_buttons, [])
        self.app.draw(self.app.screen)                              # explains why there are no sizes
        click(self.app, screen.mode_buttons[1])
        self.assertTrue(screen.apply_button.enabled)
        click(self.app, screen.apply_button)
        self.assertTrue(self.app.fullscreen)


if __name__ == "__main__":
    unittest.main()
