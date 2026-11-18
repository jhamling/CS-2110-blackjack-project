from blackjack.constants import MIN_BET, MAX_BET, BET
from blackjack.players import strategy_chart
from blackjack.players.player import Player


class Bot(Player):
    # Base class for computer seats. Table asks the bot for every decision instead of hard-coding them:
    #   choose_bet(...)    before the deal
    #   choose_action(...) once per hit / stand / split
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

    def choose_bet(self, counter, shoe, min_bet=MIN_BET):
        # Returns a bet record; record["amount"] is the bet. Default: flat bet, always the minimum
        amount = self.clamp_bet(min_bet, min_bet)
        return self.make_record(BET, f"Flat bet: always the table minimum (${amount})",
                                true_count=counter.trueCount(shoe),
                                amount=amount, bet_units=amount / min_bet)

    def choose_action(self, hand, dealer_up_card, counter, shoe):
        # Returns an action record; record["action"] is HIT, STAND or SPLIT. Every strategy defines this
        raise NotImplementedError(f"{type(self).__name__} must define choose_action")

    # Helpers for subclasses

    def can_split(self, hand):
        # Split is only legal on a pair the bankroll can cover a second bet for
        return hand.can_split() and hand.bet <= self.bankroll

    def can_double(self, hand):
        # Double is only legal on the first 2 cards, with bankroll to match the bet
        return hand.can_double() and hand.bet <= self.bankroll

    def chart_key(self, hand, dealer_up_card):
        # Which strategy table to check first and the key to look up, e.g. ("hard", 16, 10).
        # Pairs (if this bot can split them) first, then soft totals, then hard. Aces count as 11
        return strategy_chart.chart_key(hand, dealer_up_card, self.can_split(hand))

    def clamp_bet(self, amount, min_bet=MIN_BET):
        # Keeps a wanted bet inside the table limits and the bankroll
        return max(min_bet, min(amount, MAX_BET, self.bankroll))

    def make_record(self, action, reason, chart_key=None, tables_checked=None, true_count=None,
                    amount=None, bet_units=None, chart_action=None, deviation=False):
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
            "amount": amount,                                   # bet size (BET records only)
            "bet_units": bet_units,                             # bet / table minimum
        }

    def __repr__(self):
        return f"{type(self).__name__}({self.name!r}, {self.bankroll!r})"
