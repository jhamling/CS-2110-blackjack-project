from blackjack.constants import MIN_BET
from blackjack.players.bot import Bot
from blackjack.players.strategy_chart import describe, lookup


class BasicStrategyBot(Bot):
    # Plays the simplified basic strategy chart (strategy_chart.py).
    #   - always bets the table minimum (Bot.choose_bet)
    #   - checks pairs, then soft totals, then hard totals
    #   - only splits when the hand can split and the bankroll covers the second bet;
    #     otherwise the pair is played as its soft / hard total

    strategy = "Basic"

    def choose_action(self, hand, dealer_up_card, counter, shoe):
        action, key, checked = lookup(hand, dealer_up_card, self.can_split(hand))
        if len(checked) > 1:
            reason = f"{describe(('pairs', hand.cards[0].get_value(), key[2]))}: no split, {describe(key)} -> {action}"
        else:
            reason = f"{describe(key)} -> {action}"
        if hand.can_split() and not self.can_split(hand):
            reason += " (can't afford to split)"
        return self.make_record(action, reason, chart_key=key, tables_checked=checked,
                                true_count=counter.trueCount(shoe), bet_units=hand.bet / MIN_BET)
