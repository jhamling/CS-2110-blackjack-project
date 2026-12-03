from blackjack.constants import MIN_BET, DOUBLE, SURRENDER
from blackjack.players.bot import Bot
from blackjack.players.strategy_chart import CHARTS, describe, lookup


class BasicStrategyBot(Bot):
    # Plays the simplified basic strategy chart (strategy_chart.py).
    #   - always bets the table minimum (Bot.choose_bet)
    #   - checks pairs, then soft totals, then hard totals
    #   - only splits when the hand can split and the bankroll covers the second bet;
    #     otherwise the pair is played as its soft / hard total

    strategy = "Basic"

    def choose_action(self, hand, dealer_up_card, counter, shoe):
        # The chart play for this hand (pairs, then soft, then hard), with the reason for the log
        action, key, checked = lookup(hand, dealer_up_card, self.can_split(hand), self.can_double(hand),
                                      self.can_surrender(hand))
        if len(checked) > 1:
            reason = f"{describe(('pairs', hand.cards[0].get_value(), key[2]))}: no split, {describe(key)} -> {action}"
        else:
            reason = f"{describe(key)} -> {action}"
        if hand.can_split() and not self.can_split(hand):
            reason += " (can't afford to split)"
        chart_play = CHARTS[key[0]].get(key[1:])
        if chart_play in (DOUBLE, SURRENDER) and action != chart_play:
            reason += f" (chart says {chart_play}, but can't {chart_play} this hand)"
        return self.make_record(action, reason, chart_key=key, tables_checked=checked,
                                true_count=counter.true_count(shoe), bet_units=hand.bet / MIN_BET,
                                total=hand.get_value())
