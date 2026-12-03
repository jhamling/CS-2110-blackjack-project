import math

from blackjack.constants import (BET, DOUBLE, INSURE, NO_INSURANCE, SURRENDER, MIN_BET, MAX_BET, RAMP_START_TC,
                                 RAMP_MAX_UNITS, RAMP_UNITS_PER_TC)
from blackjack.players.basic_strategy_bot import BasicStrategyBot
from blackjack.players.strategy_chart import (HI_LO_DEVIATIONS, HI_LO_INSURANCE, HI_LO_SURRENDER, describe,
                                              fallback)


def ramp_units(true_count, max_units=RAMP_MAX_UNITS):
    # Hi-Lo bet ramp (BJ-65): 1 unit at TC <= 1, otherwise floor(2 x (TC - 1)) units, capped at
    # RAMP_MAX_UNITS and at max_units (the table max in units: 5 at the game's $50 max; a bigger
    # Simulation-mode max lets the ramp go higher, BJ-48).
    # e.g. TC 0 -> 1, TC 2 -> 2, TC 3.7 -> 5, TC 5 -> 8, TC 12 -> 12
    if true_count <= RAMP_START_TC:
        return 1
    wanted = math.floor(RAMP_UNITS_PER_TC * (true_count - RAMP_START_TC))
    return max(1, min(wanted, max_units, RAMP_MAX_UNITS))


def ramp_start(units):
    # The lowest true count that bets this many units (the inverse of ramp_units): 1 unit at any count,
    # n units from TC 1 + n / 2 (e.g. 2 -> TC 2, 5 -> TC 3.5, 12 -> TC 7)
    if units <= 1:
        return float("-inf")
    return RAMP_START_TC + units / RAMP_UNITS_PER_TC


class HiLoBot(BasicStrategyBot):
    # Card counter: plays the same chart as BasicStrategyBot (reuses its choose_action and
    # strategy_chart.lookup), with two counting changes:
    #   - bet = ramp_units(TC) x table minimum, never over the bankroll (or the table max)
    #   - play deviations (HI_LO_DEVIATIONS): at certain true counts it overrides the chart
    #   - insurance (HI_LO_INSURANCE, BJ-68): takes it at TC >= +3, when the bankroll covers it
    #   - surrender deviations (HI_LO_SURRENDER, the Fab 4, BJ-70): checked before the play deviations

    strategy = "Hi-Lo"

    def choose_action(self, hand, dealer_up_card, counter, shoe):
        # Basic strategy, except at the true counts in HI_LO_SURRENDER (first, BJ-70) and HI_LO_DEVIATIONS,
        # where the count overrides the chart
        record = super().choose_action(hand, dealer_up_card, counter, shoe)    # the chart play
        if self.surrender_deviation(record, hand) or record["action"] == SURRENDER:
            return record                   # a surrender beats the play deviations (16 vs 10 surrenders, not stands)
        key = record["chart_key"]
        if "pairs" in record["tables_checked"] and key[0] != "pairs":
            # A pair the chart doesn't split (e.g. 10,10 -> hard 20): its split deviation comes first
            pair_key = ("pairs", hand.cards[0].get_value(), key[2])
            if pair_key in HI_LO_DEVIATIONS and HI_LO_DEVIATIONS[pair_key].applies(record["true_count"]):
                key = pair_key
        deviation = HI_LO_DEVIATIONS.get(key)
        if deviation is None or not deviation.applies(record["true_count"]) or record["action"] == deviation.play:
            return record
        if deviation.play == DOUBLE and not self.can_double(hand):
            return record                               # can't double (3+ cards or bankroll): the chart's hit stands
        if key != record["chart_key"]:
            record.update(chart_key=key, table=key[0], tables_checked=["pairs"])
        sign = "<" if deviation.below else ">="
        record["reason"] = (f"{describe(key)}: chart says {record['action']}, "
                            f"TC {record['true_count']:+.1f} {sign} {deviation.index:+d} -> {deviation.play} (deviation)")
        record["action"] = deviation.play
        record["deviation"] = True
        return record

    def surrender_deviation(self, record, hand):
        # The Fab 4 (HI_LO_SURRENDER): on a hand that can surrender, surrenders at or above the index, and
        # plays on (hits) a chart surrender below it (15 vs 10 under TC 0). Updates the record and returns True
        # when the count decided the play; False leaves it to HI_LO_DEVIATIONS
        rule = HI_LO_SURRENDER.get(record["chart_key"])
        if rule is None or not self.can_surrender(hand):
            return False
        true_count, chart = record["true_count"], record["action"]
        if rule.applies(true_count):
            if chart == SURRENDER:
                return True                             # the chart surrenders anyway
            play, sign = SURRENDER, ">="
        elif chart == SURRENDER:
            play, sign = fallback(SURRENDER, *record["chart_key"][:2]), "<"
        else:
            return False
        record["reason"] = (f"{describe(record['chart_key'])}: chart says {chart}, "
                            f"TC {true_count:+.1f} {sign} {rule.index:+d} -> {play} (deviation)")
        record["action"] = play
        record["deviation"] = True
        return True

    def choose_insurance(self, counter, shoe):
        # Insures at TC >= +3: enough 10s left that the dealer's Ace has blackjack over 1 time in 3
        true_count = counter.trueCount(shoe)
        rule = HI_LO_INSURANCE
        if not rule.applies(true_count):
            return self.make_record(NO_INSURANCE, f"TC {true_count:+.1f} < {rule.index:+d} -> no insurance",
                                    true_count=true_count, amount=self.insurance_cost())
        if not self.can_insure():
            return self.make_record(NO_INSURANCE, f"TC {true_count:+.1f} >= {rule.index:+d}, but bankroll can't "
                                    f"cover ${self.insurance_cost():,.2f}", true_count=true_count,
                                    amount=self.insurance_cost())
        return self.make_record(INSURE, f"TC {true_count:+.1f} >= {rule.index:+d} -> insure "
                                f"(${self.insurance_cost():g})", true_count=true_count, amount=self.insurance_cost(),
                                deviation=True)

    def choose_bet(self, counter, shoe, min_bet=MIN_BET, max_bet=MAX_BET):
        # Bets more when the true count is high: ramp_units(true count) units of the minimum bet,
        # up to RAMP_MAX_UNITS or as many units as the table max allows
        true_count = counter.trueCount(shoe)
        wanted = ramp_units(true_count, max_bet // min_bet)
        # Whole units only; can't bet more units than the bankroll covers
        units = max(1, min(wanted, int(self.bankroll // min_bet)))
        amount = units * min_bet
        reason = f"TC {true_count:+.1f} -> bet ${amount}"
        if units < wanted:
            reason += f" (wanted {wanted} units, bankroll only covers {units})"
        return self.make_record(BET, reason, true_count=true_count, amount=amount, bet_units=units)
