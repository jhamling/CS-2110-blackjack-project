import unittest

from blackjack.constants import QUIZ_EVERY
from blackjack.game.count_quiz import CountQuiz, count_text, parse_count

# BJ-46: the count trainer quiz's logic, without pygame: which rounds ask, reading a typed count, and accuracy


class TestQuizRounds(unittest.TestCase):

    def test_every_third_round_by_default(self):
        quiz = CountQuiz()
        self.assertEqual(quiz.every, QUIZ_EVERY)
        asked = [n for n in range(1, 13) if quiz.is_quiz_round(n)]
        self.assertEqual(asked, [3, 6, 9, 12])

    def test_round_zero_and_off(self):
        self.assertFalse(CountQuiz(every=3).is_quiz_round(0))       # before the first round
        off = CountQuiz(every=0)
        self.assertFalse(any(off.is_quiz_round(n) for n in range(1, 20)))
        self.assertEqual(off.summary_text(), "Count quiz: off")

    def test_waiting_until_answered(self):
        quiz = CountQuiz(every=2)
        self.assertFalse(quiz.is_waiting(1))                        # not a quiz round
        self.assertTrue(quiz.is_waiting(2))
        quiz.answer(2, 4, 4)
        self.assertFalse(quiz.is_waiting(2))
        self.assertTrue(quiz.is_waiting(4))


class TestParseCount(unittest.TestCase):

    def test_good_counts(self):
        for text, count in (("3", 3), ("+3", 3), ("-2", -2), ("0", 0), ("+0", 0), (" -12 ", -12), ("007", 7)):
            self.assertEqual(parse_count(text), count, text)

    def test_bad_counts(self):
        for text in ("", "+", "-", "abc", "3-", "+-3", "1.5", "--2", "3 4"):
            self.assertIsNone(parse_count(text), text)

    def test_count_text(self):
        self.assertEqual(count_text(3), "+3")
        self.assertEqual(count_text(-2), "-2")
        self.assertEqual(count_text(0), "+0")


class TestAccuracy(unittest.TestCase):

    def test_before_any_quiz(self):
        quiz = CountQuiz()
        self.assertEqual((quiz.asked, quiz.correct), (0, 0))
        self.assertIsNone(quiz.accuracy())
        self.assertEqual(quiz.summary_text(), f"Count quiz: none yet (every {QUIZ_EVERY} rounds)")

    def test_right_and_wrong_answers(self):
        quiz = CountQuiz()
        self.assertTrue(quiz.answer(3, 5, 5))
        self.assertFalse(quiz.answer(6, 1, -1))
        self.assertTrue(quiz.answer(9, -4, -4))
        self.assertTrue(quiz.answer(12, 0, 0))
        self.assertEqual((quiz.asked, quiz.correct), (4, 3))
        self.assertEqual(quiz.accuracy(), 0.75)                     # 3 / 4 is exact in floating point
        self.assertEqual(quiz.result(6), (1, -1))
        self.assertIsNone(quiz.result(7))
        self.assertEqual(quiz.summary_text(), "Count quiz: 3 / 4 right (75%)")

    def test_reset_keeps_frequency(self):
        quiz = CountQuiz(every=5)
        quiz.answer(5, 1, 1)
        quiz.reset()
        self.assertEqual((quiz.asked, quiz.every), (0, 5))
        self.assertTrue(quiz.is_waiting(5))


if __name__ == "__main__":
    unittest.main()
