import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no real window during tests
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame                                           # noqa: E402

from blackjack.game import scores                       # noqa: E402
from blackjack.game.seating import create_table         # noqa: E402
from blackjack.ui import draw                           # noqa: E402
from blackjack.ui.app import App                        # noqa: E402
from blackjack.ui.states import BETTING, SETUP, SUMMARY  # noqa: E402


def record(bankroll, name="You"):
    return {"date": "2026-12-01T12:00:00", "decks": 6, "rounds": 3,
            "seats": [{"name": name, "is_you": True, "bankroll": bankroll, "net": bankroll - 1000,
                       "wins": 2, "losses": 1, "pushes": 0, "hands_played": 3}]}


class FolderTestCase(unittest.TestCase):
    # Each test gets its own empty folder for scores files

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="blackjack-scores-"))
        self.path = self.folder / "scores.json"

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)


class TestLoad(FolderTestCase):
    # BJ-34: load with try/except (FileNotFoundError, json.JSONDecodeError), start fresh if it fails

    def test_missing_file_starts_fresh(self):
        self.assertEqual(scores.load_scores(self.path), [])

    def test_broken_json_starts_fresh(self):
        self.path.write_text('[{"date": "2026-12-01", "seats": [', encoding="utf-8")
        self.assertEqual(scores.load_scores(self.path), [])

    def test_not_a_list_starts_fresh(self):
        self.path.write_text('{"best": 1500}', encoding="utf-8")
        self.assertEqual(scores.load_scores(self.path), [])
        self.path.write_text('[{"rounds": 1}, 42, "junk"]', encoding="utf-8")
        self.assertEqual(scores.load_scores(self.path), [{"rounds": 1}])    # keeps only real sessions

    def test_unreadable_file_starts_fresh(self):
        self.path.write_bytes(b"\xff\xfe\x00junk")                        # not text at all
        self.assertEqual(scores.load_scores(self.path), [])
        self.assertEqual(scores.load_scores(self.folder), [])               # a folder, not a file


class TestSave(FolderTestCase):
    # BJ-34: save session results to scores.json with try/except OSError

    def test_save_and_load_back(self):
        self.assertEqual(scores.save_session(record(1200), self.path), "")
        self.assertEqual(scores.save_session(record(900), self.path), "")
        loaded = scores.load_scores(self.path)
        self.assertEqual([s["seats"][0]["bankroll"] for s in loaded], [1200, 900])
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), loaded)
        self.assertFalse((self.folder / "scores.json.tmp").exists())

    def test_saving_over_a_broken_file_starts_fresh(self):
        self.path.write_text("not json", encoding="utf-8")
        self.assertEqual(scores.save_session(record(1100), self.path), "")
        self.assertEqual(len(scores.load_scores(self.path)), 1)

    def test_keeps_only_the_newest_sessions(self):
        for i in range(scores.MAX_SESSIONS + 5):
            scores.save_session(record(1000 + i), self.path)
        loaded = scores.load_scores(self.path)
        self.assertEqual(len(loaded), scores.MAX_SESSIONS)
        self.assertEqual(loaded[-1]["seats"][0]["bankroll"], 1000 + scores.MAX_SESSIONS + 4)

    def test_failed_save_reports_and_doesnt_crash(self):
        problem = scores.save_session(record(1000), self.folder / "no such folder" / "scores.json")
        self.assertTrue(problem.startswith("Couldn't save scores"), problem)
        (self.folder / "taken").mkdir()                                     # a folder where the file goes
        self.assertTrue(scores.save_session(record(1000), self.folder / "taken").startswith("Couldn't save"))
        self.assertFalse((self.folder / "taken.tmp").exists())

    def test_record_and_best(self):
        table = create_table(["basic"], num_decks=2, player_name="Jordan")
        rec = scores.session_record(table)
        self.assertEqual(rec["decks"], 2)
        self.assertEqual(rec["rounds"], 0)
        self.assertEqual([(s["name"], s["is_you"]) for s in rec["seats"]], [("Jordan", True), ("Basic", False)])
        json.dumps(rec)                                                     # plain JSON data
        self.assertEqual(scores.your_best([record(1200), record(1500), {"seats": "junk"}]), (1500, 3))
        self.assertEqual(scores.your_best([]), (None, 0))

    def test_path_comes_from_the_environment(self):
        with patch.dict(os.environ, {"BLACKJACK_SCORES_FILE": str(self.path)}):
            self.assertEqual(scores.scores_path(), self.path)
        with patch.dict(os.environ, {"BLACKJACK_SCORES_FILE": ""}):
            self.assertEqual(scores.scores_path(), scores.DEFAULT_PATH)


class TestSummarySaves(FolderTestCase):

    def run_to_summary(self):
        app = App(fullscreen=False)
        app.screens[SETUP].name_box.text = "Jordan"
        app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode=""))
        self.assertEqual(app.state, BETTING)
        app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_x, mod=0, unicode=""))
        self.assertEqual(app.state, SUMMARY)
        app.draw(app.screen)
        return app.screens[SUMMARY]

    def tearDown(self):
        pygame.quit()
        super().tearDown()

    def test_summary_saves_the_session(self):
        scores.save_session(record(1500), self.path)
        with patch.dict(os.environ, {"BLACKJACK_SCORES_FILE": str(self.path)}):
            summary = self.run_to_summary()
        saved = scores.load_scores(self.path)
        self.assertEqual(len(saved), 2)
        self.assertEqual(saved[-1]["seats"][0]["name"], "Jordan")
        self.assertFalse(summary.save_failed)
        self.assertEqual(summary.save_note, "Saved to scores.json · your best finish: $1,500 over 2 games")

    def test_summary_still_works_when_saving_fails(self):
        with patch.dict(os.environ, {"BLACKJACK_SCORES_FILE": str(self.folder / "missing" / "scores.json")}):
            summary = self.run_to_summary()
        self.assertTrue(summary.save_failed)
        self.assertTrue(summary.save_note.startswith("Couldn't save scores"))


class TestBetParsing(unittest.TestCase):
    # BJ-34: int() for the bet inside try/except ValueError

    def tearDown(self):
        pygame.quit()

    def test_betting_screen_bet_never_crashes(self):
        app = App(fullscreen=False)
        app.screens[SETUP].name_box.text = "You"
        app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode=""))
        betting = app.screens[BETTING]
        for text, amount in (("abc", 0), ("", 0), ("1.5", 0), ("40", 40)):
            betting.bet_box.text = text
            self.assertEqual(betting.bet, amount, text)
            app.update(0)
            app.draw(app.screen)

    def test_terminal_rejects_non_numbers(self):
        from blackjack.ui import terminal
        answers = iter(["", "6", "ten", "5", "q"])           # no bots, 6 decks, two bad bets, quit
        out = io.StringIO()
        with patch("builtins.input", lambda prompt="": next(answers)), redirect_stdout(out):
            terminal.play()
        self.assertIn("Bets are whole dollars, not 'ten'", out.getvalue())
        self.assertIn("Minimum bet is $10", out.getvalue())


class TestFontFallback(unittest.TestCase):
    # BJ-34: fonts in try/except (pygame.error, FileNotFoundError) with a SysFont fallback

    def setUp(self):
        pygame.init()
        draw.reset_caches()

    def tearDown(self):
        draw.reset_caches()
        pygame.quit()

    def test_missing_font_uses_a_system_font(self):
        system_font = pygame.font.Font(None, 30)
        with patch("blackjack.ui.draw.pygame.font.Font", side_effect=FileNotFoundError("gone")), \
                patch("blackjack.ui.draw.pygame.font.SysFont", return_value=system_font) as sysfont:
            self.assertIs(draw.get_font(30), system_font)
        sysfont.assert_called_once()

    def test_no_system_font_either_uses_the_builtin_one(self):
        real_font = pygame.font.Font
        calls = []

        def font(name, size):
            calls.append(name)
            if len(calls) == 1:
                raise pygame.error("broken font file")
            return real_font(None, size)
        with patch("blackjack.ui.draw.pygame.font.Font", side_effect=font), \
                patch("blackjack.ui.draw.pygame.font.SysFont", side_effect=pygame.error("no fonts")):
            surface = pygame.Surface((200, 50))
            draw.draw_text(surface, "still draws", (0, 0), 24, (255, 255, 255))
        self.assertEqual(len(calls), 2)                     # the broken font, then pygame's built-in one
        self.assertIsNone(calls[-1])


if __name__ == "__main__":
    unittest.main()
