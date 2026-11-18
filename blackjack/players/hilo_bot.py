import math

from blackjack.constants import BET, MIN_BET, MAX_BET, RAMP_START_TC, RAMP_MAX_UNITS
from blackjack.players.basic_strategy_bot import BasicStrategyBot


def ramp_units(true_count):
    # Hi-Lo bet ramp: 1 unit at TC <= 1, otherwise floor(TC) units, capped at RAMP_MAX_UNITS.
    # e.g. TC 0 -> 1, TC 3.7 -> 3, TC 12 -> 8
    if true_count <= RAMP_START_TC:
        return 1
    return min(math.floor(true_count), RAMP_MAX_UNITS)


class HiLoBot(BasicStrategyBot):
    # Card counter: plays the same chart as BasicStrategyBot (inherits choose_action, so it reuses
    # strategy_chart.lookup) and only differs in how much it bets. Counting helps through bet size.
    #   - true count from the table's shared Hi-Lo counter
    #   - bet = ramp_units(TC) x table minimum, never over the bankroll (or the table max)

    strategy = "Hi-Lo"

    def choose_bet(self, counter, shoe, min_bet=MIN_BET):
        true_count = counter.trueCount(shoe)
        wanted = ramp_units(true_count)
        # Whole units only; can't bet more units than the bankroll (or the table max) covers
        units = max(1, min(wanted, int(self.bankroll // min_bet), int(MAX_BET // min_bet)))
        amount = units * min_bet
        reason = f"TC {true_count:+.1f} -> bet ${amount}"
        if units < wanted:
            reason += f" (wanted {wanted} units, bankroll only covers {units})"
        return self.make_record(BET, reason, true_count=true_count, amount=amount, bet_units=units)
