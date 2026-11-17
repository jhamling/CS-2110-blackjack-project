from constants import MIN_BET, MAX_BET, BOT_STANDS_ON, HIT, STAND, SPLIT, BET
from player import Player


class Bot(Player):
    # Base class for computer seats. Table asks the bot for every decision instead of hard-coding them:
    #   choose_bet(...)    before the deal
    #   choose_action(...) once per hit / stand / split
    # Both return a decision record (dict, see make_record) that the decision log / UI draws.
    #
    # Bots only see what a real player sees: their own hand, the dealer's up card, the shared
    # counter, and a ShoeView (how much is left, not which cards). Never the hole card or the shoe.
    #
    # This base class plays the Mimic rule: flat minimum bet, hit below 17 like the dealer.
    # Strategy bots subclass it and override choose_bet / choose_action.

    is_bot = True
    strategy = "Mimic"

    # Decisions

    def choose_bet(self, counter, shoe, min_bet=MIN_BET):
        # Returns a bet record; record["amount"] is the bet. Mimic always bets the minimum
        amount = self.clamp_bet(min_bet, min_bet)
        return self.make_record(BET, "Flat bet: always the table minimum",
                                true_count=counter.trueCount(shoe),
                                amount=amount, bet_units=amount / min_bet)

    def choose_action(self, hand, dealer_up_card, counter, shoe):
        # Returns an action record; record["action"] is HIT, STAND or SPLIT.
        # Mimic ignores the up card and the count and plays like the dealer
        total = hand.get_value()
        if total < BOT_STANDS_ON:
            action, reason = HIT, f"{total} is under {BOT_STANDS_ON}, hit like the dealer"
        else:
            action, reason = STAND, f"{total} is {BOT_STANDS_ON}+, stand like the dealer"
        return self.make_record(action, reason, true_count=counter.trueCount(shoe),
                                bet_units=hand.bet / MIN_BET)

    # Helpers for subclasses

    def can_split(self, hand):
        # Split is only legal on a pair the bankroll can cover a second bet for
        return hand.can_split() and hand.bet <= self.bankroll

    def chart_key(self, hand, dealer_up_card):
        # Which strategy table to check and the key to look up, e.g. ("hard", 16, 10).
        # Pairs (if splittable) first, then soft totals, then hard. Aces count as 11 (pairs, up card)
        up = dealer_up_card.get_value()
        if self.can_split(hand):
            return ("pairs", hand.cards[0].get_value(), up)
        if hand.is_soft():
            return ("soft", hand.get_value(), up)
        return ("hard", hand.get_value(), up)

    def clamp_bet(self, amount, min_bet=MIN_BET):
        # Keeps a wanted bet inside the table limits and the bankroll
        return max(min_bet, min(amount, MAX_BET, self.bankroll))

    def make_record(self, action, reason, chart_key=None, true_count=None, amount=None, bet_units=None):
        # One decision for the log. The UI only draws these (BJ-31, BJ-56)
        return {
            "bot": self.name,
            "strategy": self.strategy,
            "action": action,                                   # BET / HIT / STAND / SPLIT
            "reason": reason,                                   # short sentence for the log
            "chart_key": chart_key,                             # e.g. ("hard", 16, 10); None if no chart
            "table": chart_key[0] if chart_key else None,       # "pairs" / "soft" / "hard"
            "true_count": true_count,
            "amount": amount,                                   # bet size (BET records only)
            "bet_units": bet_units,                             # bet / table minimum
        }

    def __repr__(self):
        return f"{type(self).__name__}({self.name!r}, {self.bankroll!r})"


# test

if __name__ == "__main__":
    from card import Card
    from counter import Counter
    from hand import Hand
    from shoe import Shoe, ShoeView

    bot = Bot("Bot 1", 100)
    counter = Counter()
    shoe = ShoeView(Shoe(6))
    print(bot.choose_bet(counter, shoe, MIN_BET))           # action bet, amount 10, bet_units 1.0

    hand = Hand(bet=10)
    hand.add_card(Card("10", "Spades"))
    hand.add_card(Card("6", "Hearts"))
    print(bot.choose_action(hand, Card("10", "Clubs"), counter, shoe)["reason"])   # 16 is under 17, hit
    print(bot.chart_key(hand, Card("10", "Clubs")))         # ('hard', 16, 10)

    soft = Hand(bet=10)
    soft.add_card(Card("A", "Spades"))
    soft.add_card(Card("7", "Hearts"))
    print(bot.chart_key(soft, Card("6", "Clubs")))          # ('soft', 18, 6)

    pair = Hand(bet=10)
    pair.add_card(Card("8", "Spades"))
    pair.add_card(Card("8", "Hearts"))
    print(bot.chart_key(pair, Card("A", "Clubs")))          # ('pairs', 8, 11)
