from blackjack.players.basic_strategy_bot import BasicStrategyBot
from blackjack.players.hilo_bot import HiLoBot
from blackjack.players.ko_bot import KOBot
from blackjack.players.mimic_bot import MimicBot

# Every bot type a seat can hold, by short key (setup screen, terminal setup, simulate.py --bots).
# In seating order: the order they sit down when more than one is picked. Any number of them can sit at once
BOTS = {"mimic": MimicBot, "basic": BasicStrategyBot, "hilo": HiLoBot, "ko": KOBot}
