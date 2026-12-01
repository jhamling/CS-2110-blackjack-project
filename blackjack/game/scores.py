import json
import os
from datetime import datetime
from pathlib import Path

from blackjack.constants import LOSSES, PUSHES, WINS

# Saved session results (BJ-34): every finished session is added to scores.json in the repo root, so the
# summary screen can show your best finish across games. A missing or broken file never stops the game:
# loading starts fresh, saving reports what went wrong.

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "scores.json"     # <repo>/scores.json
MAX_SESSIONS = 200              # oldest sessions are dropped past this, so the file can't grow forever


def scores_path():
    # Where scores are saved: the BLACKJACK_SCORES_FILE environment variable if it's set (tests/__init__.py
    # points it at a temp file), otherwise DEFAULT_PATH. Looked up on every call, not at import
    return Path(os.environ.get("BLACKJACK_SCORES_FILE") or DEFAULT_PATH)


def load_scores(path=None):
    # Every saved session, oldest first. Starts fresh ([]) when the file is missing, isn't valid JSON,
    # or holds something other than a list of sessions
    path = Path(path or scores_path())
    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return []                                   # first game, or a damaged file: start fresh
    except (OSError, UnicodeDecodeError):
        return []                                   # can't read it (permissions, binary junk): start fresh
    if not isinstance(data, list):
        return []
    return [session for session in data if isinstance(session, dict)]


def session_record(table):
    # One finished session as plain JSON data: when, how many decks and rounds, and every seat's result
    you = table.seats[0]
    return {
        "date": datetime.now().isoformat(timespec="seconds"),
        "decks": table.shoe.num_decks,
        "rounds": len(you.bankroll_history) - 1,
        "seats": [{
            "name": s["name"],
            "is_you": seat == 0,
            "bankroll": s["bankroll"],
            "net": s["net"],
            "wins": s[WINS],
            "losses": s[LOSSES],
            "pushes": s[PUSHES],
            "hands_played": s["hands_played"],
        } for seat, s in enumerate(player.stats() for player in table.seats)],
    }


def save_session(record, path=None):
    # Adds one session to the file. Returns "" on success, or what went wrong (the game carries on either way).
    # Writes to a temp file first and then swaps it in, so a failed write can't leave half a file behind
    path = Path(path or scores_path())
    sessions = (load_scores(path) + [record])[-MAX_SESSIONS:]
    temp = path.with_name(path.name + ".tmp")
    try:
        with open(temp, "w", encoding="utf-8") as file:
            json.dump(sessions, file, indent=2)
        os.replace(temp, path)
    except OSError as error:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass                                    # couldn't even clean up; nothing more to do
        return f"Couldn't save scores: {error.strerror or error}"
    return ""


def your_best(sessions):
    # (best final bankroll of yours, how many sessions are saved), or (None, count) if none have you in them
    yours = [seat["bankroll"] for session in sessions for seat in session.get("seats", [])
             if isinstance(seat, dict) and seat.get("is_you") and isinstance(seat.get("bankroll"), (int, float))]
    return (max(yours) if yours else None), len(sessions)
