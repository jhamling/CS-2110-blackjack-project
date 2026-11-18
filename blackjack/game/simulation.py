import math
import random

from blackjack.constants import LOSSES, PUSHES, ROUND_OVER, WINS
from blackjack.game.table import Table
from blackjack.players.basic_strategy_bot import BasicStrategyBot
from blackjack.players.hilo_bot import HiLoBot
from blackjack.players.mimic_bot import MimicBot

# Bots-only simulation (no drawing, no input) to measure each bot's edge.
# Each bot plays alone on a shoe seeded the same way, with a bankroll it can't run out of,
# so going broke never cuts a run short or skews the totals.

BOTS = {"mimic": MimicBot, "basic": BasicStrategyBot, "hilo": HiLoBot}
SIM_BANKROLL = 10 ** 12         # effectively unlimited
Z_95 = 1.96                     # 95% confidence range = mean +/- 1.96 standard errors


def simulate(bot_class, rounds, num_decks=6, seed=None):
    # Plays `rounds` rounds with one bot alone at the table and returns its stats (see summarize)
    if seed is not None:
        random.seed(seed)       # the shoe shuffles with the random module
    bot = bot_class(bot_class.strategy, SIM_BANKROLL)
    table = Table([bot], num_decks=num_decks)

    wagered = 0                 # every dollar bet, split bets included
    net_sum = net_sq_sum = 0    # per-round net, for the mean and its spread
    for _ in range(rounds):
        before = bot.bankroll
        table.take_bets({})
        while table.phase != ROUND_OVER:
            table.step()
        round_wager = sum(hand.bet for hand in bot.hands)
        table.end_round()
        net = bot.bankroll - before
        wagered += round_wager
        net_sum += net
        net_sq_sum += net * net
        table.decision_log.clear()      # a long run would otherwise keep millions of records

    return summarize(bot, rounds, wagered, net_sum, net_sq_sum)


def summarize(bot, rounds, wagered, net_sum, net_sq_sum):
    # Edge = net / money wagered. The +/- ranges are 95% confidence ranges from the spread of
    # per-round results: if two bots' ranges overlap, the run can't tell them apart yet
    mean = net_sum / rounds
    variance = max(net_sq_sum / rounds - mean * mean, 0) * rounds / max(rounds - 1, 1)
    std_error = math.sqrt(variance / rounds)
    avg_wager = wagered / rounds
    return {
        "bot": bot.strategy,
        "rounds": rounds,
        "hands": bot.hands_played,
        WINS: bot.results[WINS],
        LOSSES: bot.results[LOSSES],
        PUSHES: bot.results[PUSHES],
        "wagered": wagered,
        "net": net_sum,
        "avg_bet": avg_wager,
        "edge": net_sum / wagered,                      # fraction of money wagered
        "edge_range": Z_95 * std_error / avg_wager,
        "per_100": mean * 100,                          # $ per 100 rounds
        "per_100_range": Z_95 * std_error * 100,
    }
