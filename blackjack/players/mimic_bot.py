from blackjack.constants import MIN_BET, BOT_STANDS_ON, HIT, STAND
from blackjack.players.bot import Bot


class MimicBot(Bot):
    # The no-skill baseline: plays exactly like the dealer.
    #   - always bets the table minimum (Bot.choose_bet)
    #   - hits below 17, stands on 17+ (soft 17 included, like the dealer)
    #   - never splits, ignores the dealer's up card and the count

    strategy = "Mimic"

    def choose_action(self, hand, dealer_up_card, counter, shoe):
        total = hand.get_value()
        if total < BOT_STANDS_ON:
            action, reason = HIT, f"{total} is under {BOT_STANDS_ON}, hit like the dealer"
        else:
            action, reason = STAND, f"{total} is {BOT_STANDS_ON}+, stand like the dealer"
        if hand.can_split():
            reason += " (never splits)"
        return self.make_record(action, reason, true_count=counter.trueCount(shoe),
                                bet_units=hand.bet / MIN_BET)
