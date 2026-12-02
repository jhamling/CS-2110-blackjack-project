from blackjack.constants import QUIZ_EVERY

# Count trainer quiz (BJ-46). Every QUIZ_EVERY-th round the UI hides the count for the whole round, then asks
# you for the Hi-Lo running count once the round is over. CountQuiz decides which rounds are quiz rounds and
# keeps every answer, so the summary can show how accurate you were. No pygame here: the UI asks, this checks.


def parse_count(text):
    # A typed running count -> int, or None if it isn't one. Takes '3', '+3', '-2', '0' (spaces around are fine)
    text = text.strip()
    digits = text[1:] if text[:1] in ("+", "-") else text
    if not digits.isdigit():
        return None
    return int(text)


def count_text(count):
    # A running count the way the count panel shows it: +3, -2, +0
    return f"{count:+}"


class CountQuiz:
    # The quiz for one session: which rounds ask for the count, and how each answer went

    def __init__(self, every=QUIZ_EVERY):
        # every = quiz every this many rounds (3 -> rounds 3, 6, 9, ...); 0 turns the quiz off
        self.every = every
        self.answers = {}           # {round number: (your guess, the real running count)}

    def reset(self):
        # Forgets every answer (a new session); keeps how often it asks
        self.answers = {}

    def is_quiz_round(self, round_number):
        # True if this round asks for the count
        return self.every > 0 and round_number > 0 and round_number % self.every == 0

    def is_waiting(self, round_number):
        # True if this is a quiz round that hasn't been answered yet (the count stays hidden until then)
        return self.is_quiz_round(round_number) and round_number not in self.answers

    def answer(self, round_number, guess, actual):
        # Records your guess for this round; returns True if it matched the real count
        self.answers[round_number] = (guess, actual)
        return guess == actual

    def result(self, round_number):
        # (your guess, the real count) for an answered round, or None
        return self.answers.get(round_number)

    @property
    def asked(self):
        # How many quiz questions you've answered this session
        return len(self.answers)

    @property
    def correct(self):
        # How many of them were exactly right
        return sum(guess == actual for guess, actual in self.answers.values())

    def accuracy(self):
        # Fraction answered right (0.0 to 1.0), or None before the first quiz
        return self.correct / self.asked if self.asked else None

    def summary_text(self):
        # One line for the summary screen, e.g. 'Count quiz: 3 / 4 right (75%)'
        if not self.asked:
            if self.every <= 0:
                return "Count quiz: off"
            return f"Count quiz: none yet (every {self.every} rounds)"
        return f"Count quiz: {self.correct} / {self.asked} right ({self.accuracy():.0%})"
