import os
import tempfile

# Saved scores go to a throwaway file during tests, never the real scores.json (BJ-34).
# Each test module that reaches the summary screen writes here; tests that check saving use their own files.
os.environ.setdefault("BLACKJACK_SCORES_FILE", os.path.join(tempfile.mkdtemp(prefix="blackjack-tests-"),
                                                            "scores.json"))
