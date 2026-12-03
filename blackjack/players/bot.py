from blackjack.constants import MIN_BET, MAX_BET, BET, NO_INSURANCE
from blackjack.players import strategy_chart
from blackjack.players.player import Player


class Bot(Player):
    # Base class for computer seats. Table asks the bot for every decision instead of hard-coding them:
    #   choose_bet(...)    before the deal
    #   choose_action(...) once per hit / stand / split
    #   choose_insurance(...) when the dealer shows an Ace (BJ-68)
    # Both return a decision record (dict, see make_record) that the decision log / UI draws.
    #
    # Bots only see what a real player sees: their own hand, the dealer's up card, the shared
    # counter, and a ShoeView (how much is left, not which cards). Never the hole card or the shoe.
    #
    # Each strategy is a subclass (MimicBot, ...) that defines choose_action, and choose_bet
    # if it doesn't flat-bet the minimum.

    is_bot = True
    strategy = "Bot"            # subclasses name their strategy; shows up in every decision record

    # Decisions

    def choose_bet(self, counter, shoe, min_bet=MIN_BET, max_bet=MAX_BET):
        # Returns a bet record; record["amount"] is the bet. Default: flat bet, always the minimum.
        # max_bet = the table maximum; every bot stays at or under it
        amount = self.clamp_bet(min_bet, min_bet, max_bet)
        return self.make_record(BET, f"Flat bet: always the table minimum (${amount})",
                                true_count=counter.true_count(shoe),
                                amount=amount, bet_units=amount / min_bet)

    def choose_insurance(self, counter, shoe):
        # Returns an insurance record; record["action"] is INSURE or NO_INSURANCE. Default: never insures
        # (Mimic, Basic, KO: K-O Rookie has no insurance play)
        return self.make_record(NO_INSURANCE, "Never takes insurance", true_count=counter.true_count(shoe),
                                amount=self.insurance_cost())

    def choose_action(self, hand, dealer_up_card, counter, shoe):
        # Returns an action record; record["action"] is HIT, STAND or SPLIT. Every strategy defines this
        raise NotImplementedError(f"{type(self).__name__} must define choose_action")

    # Helpers for subclasses

    def chart_key(self, hand, dealer_up_card):
        # Which strategy table to check first and the key to look up, e.g. ("hard", 16, 10).
        # Pairs (if this bot can split them) first, then soft totals, then hard. Aces count as 11
        return strategy_chart.chart_key(hand, dealer_up_card, self.can_split(hand))

    def clamp_bet(self, amount, min_bet=MIN_BET, max_bet=MAX_BET):
        # Keeps a wanted bet inside the table limits and the bankroll
        return max(min_bet, min(amount, max_bet, self.bankroll))

    def make_record(self, action, reason, chart_key=None, tables_checked=None, true_count=None,
                    amount=None, bet_units=None, chart_action=None, deviation=False, running_count=None,
                    total=None):
        # One decision for the log. The UI only draws these (BJ-31, BJ-56)
        return {
            "bot": self.name,
            "strategy": self.strategy,
            "action": action,                                   # BET / HIT / STAND / SPLIT
            "reason": reason,                                   # short sentence for the log
            "chart_key": chart_key,                             # e.g. ("hard", 16, 10); None if no chart
            "table": chart_key[0] if chart_key else None,       # table the action came from
            "tables_checked": tables_checked or ([chart_key[0]] if chart_key else []),  # e.g. ["pairs", "hard"]
            "chart_action": chart_action or (action if chart_key else None),   # what the chart says
            "deviation": deviation,                             # True when the count overrode the chart
            "true_count": true_count,
            "running_count": running_count,                     # the bot's own running count (KO, BJ-47)
            "amount": amount,                                   # bet size (BET records), insurance stake (insurance)
            "bet_units": bet_units,                             # bet / table minimum
            "total": total,                                     # the hand's total when it decided (plays only)
        }

    def __repr__(self):
        # e.g. HiLoBot('Hi-Lo', 1000) in test failures
        return f"{type(self).__name__}({self.name!r}, {self.bankroll!r})"
