import math
import random

from blackjack.constants import LOSSES, MAX_BET, MIN_BET, PUSHES, ROUND_OVER, WINS
from blackjack.game.table import Table
from blackjack.players.roster import BOTS      # re-exported for simulate.py: {"mimic": MimicBot, ...}

# Bots-only simulation (no drawing, no input) to measure each bot's edge.
# Each bot plays alone on a shoe seeded the same way. By default the bankroll can't run out, so going broke
# never cuts a run short or skews the totals; pass a bankroll to see how a real session goes instead (a bot
# that can't cover the minimum stops there). max_bet is the table maximum (BJ-48).
# The bet unit (table minimum) scales with the bankroll: 1% of it (bet_unit), so every bankroll is 100 units
# and the table max decides how far a counter can spread its bets above that.
# Simulation plays a few rounds at a time (the pygame Simulation mode runs a slice per frame so the window
# never freezes, BJ-48); simulate() runs one bot start to finish (simulate.py, tests).

__all__ = ["BOTS", "MIN_SIM_ROUNDS", "Simulation", "bet_unit", "chart_every", "simulate", "summarize"]
SIM_BANKROLL = 10 ** 12         # effectively unlimited
Z_95 = 1.96                     # 95% confidence range = mean +/- 1.96 standard errors
MIN_SIM_ROUNDS = 10_000         # Simulation mode runs at least this many rounds per bot (BJ-48)
UNITS_PER_BANKROLL = 100        # the bet unit is 1% of the starting bankroll
CHART_POINTS = 500              # points per line on the Simulation mode chart (BJ-62)


def bet_unit(bankroll):
    # The table minimum for a bankroll: 1% of it ($100 -> $1, $1,000 -> $10, $10,000 -> $100), at least $1.
    # Unlimited (None) keeps the game's MIN_BET
    if bankroll is None:
        return MIN_BET
    return max(1, bankroll // UNITS_PER_BANKROLL)


def chart_every(rounds, points=CHART_POINTS):
    # Keep every n-th round for a chart of `rounds` rounds, so it has at most `points` + 1 points
    # (10,000 rounds -> every 20th)
    return max(1, -(-rounds // points))


class Simulation:
    # One bot alone at a table, played `run(n)` rounds at a time; results() at any point after a round.
    # The shoe shuffles with the random module, so seeding here only gives the same shoes as another bot
    # with the same seed if nothing else draws random numbers until this bot is done

    def __init__(self, bot_class, num_decks=6, seed=None, bankroll=None, max_bet=MAX_BET, min_bet=None):
        # A fresh table with just this bot (seeded first: the shoe shuffles when the table is made).
        # bankroll None = unlimited; min_bet None = bet_unit(bankroll)
        if seed is not None:
            random.seed(seed)
        self.start_bankroll = bankroll
        self.bot = bot_class(bot_class.strategy, SIM_BANKROLL if bankroll is None else bankroll)
        self.bot_start = self.bot.bankroll     # what the bot sat down with (SIM_BANKROLL when unlimited)
        self.table = Table([self.bot], num_decks=num_decks, max_bet=max_bet,
                           min_bet=bet_unit(bankroll) if min_bet is None else min_bet)
        self.broke_round = None         # the round the bot ran out of money, if it did
        self.rounds = 0
        self.wagered = 0                # every dollar bet, split bets included
        self.net_sum = 0                # per-round net, for the mean and its spread
        self.net_sq_sum = 0

    def is_broke(self):
        # True once the bot can't cover the table minimum: it can't play any more rounds
        return self.bot.is_broke(self.table.min_bet)

    def run(self, rounds):
        # Plays up to `rounds` more rounds (fewer if the bot goes broke)
        bot, table = self.bot, self.table
        for _ in range(rounds):
            if self.is_broke():
                break
            before = bot.bankroll
            table.take_bets({})
            while table.phase != ROUND_OVER:
                table.step()
            round_wager = sum(hand.bet for hand in bot.hands) + bot.insurance    # insurance is money bet too
            table.end_round()
            net = bot.bankroll - before
            self.rounds += 1
            self.wagered += round_wager
            self.net_sum += net
            self.net_sq_sum += net * net
            table.decision_log.clear()      # a long run would otherwise keep millions of records
            if self.is_broke() and self.broke_round is None:
                self.broke_round = self.rounds

    def results(self):
        # The bot's stats so far (see summarize); needs at least one round
        if self.rounds == 0:
            raise ValueError("Run at least one round first")
        results = summarize(self.bot, self.rounds, self.wagered, self.net_sum, self.net_sq_sum)
        results.update(start_bankroll=self.start_bankroll, broke_round=self.broke_round,
                       final_bankroll=None if self.start_bankroll is None else self.bot.bankroll,
                       min_bet=self.table.min_bet, max_bet=self.table.max_bet)
        return results


    def history(self, every=1):
        # (actual, expected) net $ after every `every`-th round, starting at round 0 ($0 each), for the
        # expected vs actual chart (BJ-62). actual = bankroll change; expected = the running total of
        # bet x edge (Player.ev_history). Over many rounds the actual line closes in on the expected one
        actual = [bankroll - self.bot_start for bankroll in self.bot.bankroll_history[::every]]
        return actual, list(self.bot.ev_history[::every])


def simulate(bot_class, rounds, num_decks=6, seed=None, bankroll=None, max_bet=MAX_BET, min_bet=None):
    # Plays `rounds` rounds (fewer if a limited bankroll runs out) with one bot alone at the table and
    # returns its stats (see summarize and Simulation.results)
    simulation = Simulation(bot_class, num_decks=num_decks, seed=seed, bankroll=bankroll, max_bet=max_bet,
                            min_bet=min_bet)
    simulation.run(rounds)
    return simulation.results()


def summarize(bot, rounds, wagered, net_sum, net_sq_sum):
    # Edge = net / money wagered. The +/- ranges are 95% confidence ranges from the spread of
    # per-round results: if two bots' ranges overlap, the run can't tell them apart yet
    mean = net_sum / rounds
    variance = max(net_sq_sum / rounds - mean * mean, 0) * rounds / max(rounds - 1, 1)
    std_error = math.sqrt(variance / rounds)
    avg_wager = wagered / rounds
    hands = bot.hands_played
    hands_per_round = hands / rounds        # a bit over 1: splits add hands
    return {
        "bot": bot.strategy,
        "rounds": rounds,
        "hands": hands,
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
        "per_100_hands": net_sum / hands * 100,         # $ per 100 hands (BJ-48)
        "per_100_hands_range": Z_95 * std_error * 100 / hands_per_round,
    }
