import random
import unittest

import pygame

from blackjack.constants import QUIZ_EVERY
from blackjack.ui.states import BETTING, PLAYER_TURN, RESULTS, SETUP, SUMMARY
from tests.test_ui_checklist import CheckedApp, click, key, play_round, start, type_text

# BJ-46: Count trainer mode in the pygame UI (a toggle on the setup screen, off by default). In that mode every
# QUIZ_EVERY-th round the count is hidden (C can't show it), the results screen asks for the running count
# before you can move on, and the summary shows accuracy. Most tests set every=2 so the quiz comes up on round 2.


class QuizTestCase(unittest.TestCase):

    def setUp(self):
        random.seed(46)
        self.rng = random.Random(46)
        self.app = CheckedApp()
        self.app.screens[SETUP].trainer.on = True                   # Count trainer mode
        self.table = start(self.app, decks=6)
        self.assertEqual(self.app.count_quiz.every, QUIZ_EVERY)
        self.table.players[0].bankroll = 100_000                    # never goes broke here
        self.app.count_quiz.every = 2                               # sooner than QUIZ_EVERY, to keep tests short
        self.results = self.app.screens[RESULTS]

    def tearDown(self):
        pygame.quit()

    def play_to_quiz(self):
        # Round 1 normally, then round 2 up to its results screen, without answering the quiz
        play_round(self.app, self.rng)                              # round 1: no quiz, nothing to answer
        key(self.app, pygame.K_RETURN)
        self.assertEqual(self.app.state, BETTING)
        self.assertTrue(self.app.quiz_hides_count())                # hidden from round 2's betting screen on
        self.play_to_results(check_hidden=True)
        self.assertEqual(self.table.round_number, 2)

    def play_to_results(self, check_hidden=False):
        # From BETTING: lock in, stand, and stop on RESULTS without answering any quiz.
        # check_hidden: fail if the count shows at any point on the way
        key(self.app, pygame.K_RETURN)
        for _ in range(400):
            if check_hidden and not self.app.quiz_hides_count():
                self.fail(f"count showed during the quiz round ({self.app.state})")
            if self.app.state == RESULTS:
                return
            if self.app.state == PLAYER_TURN:
                key(self.app, pygame.K_s)
            else:
                self.app.update(1.0)
        self.fail(f"stuck in {self.app.state}")

    def answer(self, text):
        type_text(self.app, text)
        key(self.app, pygame.K_RETURN)


class TestCountHidden(QuizTestCase):

    def test_round_one_shows_the_count(self):
        self.assertFalse(self.app.quiz_hides_count())               # betting for round 1
        key(self.app, pygame.K_c)
        self.assertFalse(self.app.show_count)                       # C works as usual outside quiz rounds
        key(self.app, pygame.K_c)
        self.assertTrue(self.app.show_count)

    def test_c_cant_show_the_count_in_a_quiz_round(self):
        play_round(self.app, self.rng)
        key(self.app, pygame.K_RETURN)
        self.assertTrue(self.app.quiz_hides_count())
        key(self.app, pygame.K_c)
        self.assertTrue(self.app.show_count)                        # unchanged: no peeking
        self.app.draw(self.app.screen)                              # the 'Count quiz round' panel draws

    def test_hidden_through_the_round_and_back_after(self):
        self.play_to_quiz()
        self.assertTrue(self.app.quiz_hides_count())
        self.answer(str(self.table.counter.running_count))
        self.assertFalse(self.app.quiz_hides_count())
        key(self.app, pygame.K_RETURN)                              # round 3: no quiz
        self.assertEqual(self.app.state, BETTING)
        self.assertFalse(self.app.quiz_hides_count())


class TestAskingForTheCount(QuizTestCase):

    def test_must_answer_before_moving_on(self):
        self.play_to_quiz()
        self.assertFalse(self.results.next_button.enabled)
        self.assertFalse(self.results.cash_out.enabled)
        key(self.app, pygame.K_RETURN)                              # empty box: not an answer
        self.assertEqual(self.app.state, RESULTS)
        self.assertTrue(self.results.quiz_box.error)
        key(self.app, pygame.K_x)                                   # X types nothing and doesn't cash out
        click(self.app, self.results.next_button.rect.center)
        click(self.app, self.results.cash_out.rect.center)
        self.assertEqual(self.app.state, RESULTS)
        self.assertEqual(self.app.count_quiz.asked, 0)
        self.app.draw(self.app.screen)                              # the question panel draws

    def test_right_answer(self):
        self.play_to_quiz()
        count = self.table.counter.running_count
        self.answer(f"{count:+}")                                   # with its sign, e.g. +3 or -2
        self.assertEqual(self.app.count_quiz.result(2), (count, count))
        self.assertEqual(self.app.count_quiz.correct, 1)
        self.assertTrue(self.results.next_button.enabled)
        self.app.draw(self.app.screen)                              # the 'Right!' panel draws
        key(self.app, pygame.K_RETURN)
        self.assertEqual(self.app.state, BETTING)

    def test_wrong_answer(self):
        self.play_to_quiz()
        count = self.table.counter.running_count
        self.answer(str(count + 2))
        self.assertEqual(self.app.count_quiz.result(2), (count + 2, count))
        self.assertEqual((self.app.count_quiz.asked, self.app.count_quiz.correct), (1, 0))
        self.app.draw(self.app.screen)                              # the 'Off by 2' panel draws
        key(self.app, pygame.K_x)                                   # answered: cash out works again
        self.assertEqual(self.app.state, SUMMARY)

    def test_box_takes_a_sign_only_first(self):
        self.play_to_quiz()
        type_text(self.app, "-3-a")
        self.assertEqual(self.results.quiz_box.text, "-3")
        self.assertTrue(self.results.quiz_box.error)


class TestSummaryAccuracy(QuizTestCase):

    def test_summary_shows_accuracy_and_new_game_resets_it(self):
        self.play_to_quiz()
        self.answer(str(self.table.counter.running_count))
        key(self.app, pygame.K_RETURN)
        for _ in range(2):                                          # rounds 3 (no quiz) and 4 (quiz, wrong)
            self.play_to_results()
            if self.app.count_quiz.is_waiting(self.table.round_number):
                self.answer(str(self.table.counter.running_count + 1))
            key(self.app, pygame.K_RETURN)
        key(self.app, pygame.K_x)
        self.assertEqual(self.app.state, SUMMARY)
        self.assertEqual(self.app.count_quiz.summary_text(), "Count quiz: 1 / 2 right (50%)")
        self.app.draw(self.app.screen)

        key(self.app, pygame.K_RETURN)                              # new game: still in trainer mode
        self.assertEqual(self.app.state, SETUP)
        self.assertTrue(self.app.screens[SETUP].trainer.on)
        start(self.app)
        self.assertEqual(self.app.count_quiz.asked, 0)
        self.assertEqual(self.app.count_quiz.every, QUIZ_EVERY)


class TestNormalMode(unittest.TestCase):
    # Without Count trainer mode there's no quiz at all

    def setUp(self):
        random.seed(46)
        self.rng = random.Random(46)
        self.app = CheckedApp()

    def tearDown(self):
        pygame.quit()

    def test_off_by_default(self):
        self.assertFalse(self.app.screens[SETUP].trainer.on)
        start(self.app)
        self.assertEqual(self.app.count_quiz.every, 0)

    def test_no_quiz_in_normal_rounds(self):
        table = start(self.app)
        table.players[0].bankroll = 100_000
        for _ in range(QUIZ_EVERY * 2):
            key(self.app, pygame.K_c)                               # C works every round
            key(self.app, pygame.K_c)
            self.assertFalse(self.app.quiz_hides_count())
            play_round(self.app, self.rng)
            self.assertTrue(self.app.screens[RESULTS].next_button.enabled)
            key(self.app, pygame.K_RETURN)
            self.assertEqual(self.app.state, BETTING)
        key(self.app, pygame.K_x)
        self.assertEqual(self.app.state, SUMMARY)
        self.assertEqual(self.app.count_quiz.asked, 0)
        self.app.draw(self.app.screen)                              # no quiz line on the summary

    def test_toggle_on_the_setup_screen(self):
        setup = self.app.screens[SETUP]
        click(self.app, setup.trainer.rect.center)
        self.assertTrue(setup.trainer.on)
        self.app.draw(self.app.screen)
        click(self.app, setup.trainer.rect.center)
        self.assertFalse(setup.trainer.on)


if __name__ == "__main__":
    unittest.main()
