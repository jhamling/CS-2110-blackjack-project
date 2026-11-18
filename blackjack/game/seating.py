from blackjack.constants import MAX_BOTS, STARTING_BANKROLL
from blackjack.game.table import Table
from blackjack.players.player import Player
from blackjack.players.roster import BOTS


def create_table(bot_keys, num_decks=6, player_name="You", bankroll=STARTING_BANKROLL):
    # Seats the player plus the chosen bots (0-3, each type at most once) and returns the Table.
    # The player sits first, then the bots in roster order (Mimic, Basic, Hi-Lo).
    # Raises ValueError with a message the setup screen can show if a choice isn't allowed.
    keys = [key.strip().lower() for key in bot_keys]
    unknown = [key for key in keys if key not in BOTS]
    if unknown:
        raise ValueError(f"Unknown bot: {', '.join(unknown)} (choose from {', '.join(BOTS)})")
    if len(set(keys)) != len(keys):
        raise ValueError("Each bot can only sit down once")
    if len(keys) > MAX_BOTS:
        raise ValueError(f"At most {MAX_BOTS} bots can sit down")
    if not 1 <= num_decks <= 8:
        raise ValueError("Decks must be between 1 and 8")
    if not player_name.strip():
        raise ValueError("Name can't be blank")

    bots = [bot_class(bot_class.strategy, bankroll) for key, bot_class in BOTS.items() if key in keys]
    return Table([Player(player_name.strip(), bankroll), *bots], num_decks=num_decks)
