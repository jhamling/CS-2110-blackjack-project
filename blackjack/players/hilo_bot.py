import math

from blackjack.constants import BET, MIN_BET, MAX_BET, RAMP_START_TC, RAMP_MAX_UNITS
from blackjack.players.basic_strategy_bot import BasicStrategyBot
from blackjack.players.strategy_chart import HI_LO_DEVIATIONS, describe


def ramp_units(true_count, max_units=RAMP_MAX_UNITS):
    # Hi-Lo bet ramp: 1 unit at TC <= 1, otherwise floor(TC) units, capped at max_units (the table max in
    # units: 5 at the game's $50 max; a bigger Simulation-mode max lets the ramp go higher, BJ-48).
    # e.g. TC 0 -> 1, TC 3.7 -> 3, TC 12 -> 5
    if true_count <= RAMP_START_TC:
        return 1
    return min(math.floor(true_count), max_units)


class HiLoBot(BasicStrategyBot):
    # Card counter: plays the same chart as BasicStrategyBot (reuses its choose_action and
    # strategy_chart.lookup), with two counting changes:
    #   - bet = ramp_units(TC) x table minimum, never over the bankroll (or the table max)
    #   - play deviations (HI_LO_DEVIATIONS): at certain true counts it overrides the chart

    strategy = "Hi-Lo"

    def choose_action(self, hand, dealer_up_card, counter, shoe):
        # Basic strategy, except at the true counts in HI_LO_DEVIATIONS, where the count overrides the chart
        record = super().choose_action(hand, dealer_up_card, counter, shoe)    # the chart play
        deviation = HI_LO_DEVIATIONS.get(record["chart_key"])
        if deviation is None:
            return record
        index, play = deviation
        true_count = record["true_count"]
        if true_count >= index and record["action"] != play:
            record["reason"] = (f"{describe(record['chart_key'])}: chart says {record['action']}, "
                                f"TC {true_count:+.1f} >= {index:+d} -> {play} (deviation)")
            record["action"] = play
            record["deviation"] = True
        return record

    def choose_bet(self, counter, shoe, min_bet=MIN_BET, max_bet=MAX_BET):
        # Bets more when the true count is high: ramp_units(true count) units of the minimum bet,
        # up to as many units as the table max allows
        true_count = counter.trueCount(shoe)
        wanted = ramp_units(true_count, max_bet // min_bet)
        # Whole units only; can't bet more units than the bankroll covers
        units = max(1, min(wanted, int(self.bankroll // min_bet)))
        amount = units * min_bet
        reason = f"TC {true_count:+.1f} -> bet ${amount}"
        if units < wanted:
            reason += f" (wanted {wanted} units, bankroll only covers {units})"
        return self.make_record(BET, reason, true_count=true_count, amount=amount, bet_units=units)
