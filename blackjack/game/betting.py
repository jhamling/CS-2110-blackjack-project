from blackjack.constants import (MIN_BET, MAX_BET, BLACKJACK_PAYOUT, BASE_EDGE, EDGE_PER_TRUE_COUNT, WINS, LOSSES,
                                 PUSHES, BLACKJACK, INSURANCE_PAYOUT, SURRENDERED, SURRENDER_REFUND)


def estimated_edge(true_count):
    # A basic-strategy player's estimated edge for the next round, as a fraction of the bet (negative =
    # house favored): the edge off the top plus 0.5% per true count (BJ-62), e.g. TC 0 -> -0.3%, TC +3 -> +1.2%
    return BASE_EDGE + EDGE_PER_TRUE_COUNT * true_count


def result_label(outcome):
    # A natural blackjack counts as a win in the W/L/P stats, a surrender as a loss
    if outcome == BLACKJACK:
        return WINS
    return LOSSES if outcome == SURRENDERED else outcome


def is_valid_bet(amount, bankroll, max_bet=MAX_BET, min_bet=MIN_BET):
    # min <= bet <= min(max bet, bankroll). min_bet / max_bet are the table's limits (Simulation mode picks
    # its own, BJ-48)
    return min_bet <= amount <= min(max_bet, bankroll)


def bet_problem(amount, bankroll):
    # What's wrong with a bet, in words for the player; "" when it's valid (same rule as is_valid_bet).
    # amount is None when nothing has been entered (0 is a bet, just too small)
    if amount is None:
        return "Enter a bet"
    if amount < MIN_BET:
        return f"Minimum bet is ${MIN_BET}"
    if amount > MAX_BET and bankroll >= MAX_BET:
        return f"Table maximum is ${MAX_BET}"
    if amount > bankroll:
        return f"Over your bankroll: you can bet up to ${int(min(MAX_BET, bankroll))}"
    return ""


def get_outcome(hand, dealer_hand):
    # Returns WINS, LOSSES, PUSHES, or BLACKJACK (a natural that beats the dealer, paid 3:2)
    if hand.is_bust():
        return LOSSES                     # player busts lose even if the dealer busts too
    if hand.is_blackjack() and dealer_hand.is_blackjack():
        return PUSHES
    if hand.is_blackjack():
        return BLACKJACK
    if dealer_hand.is_blackjack():
        return LOSSES
    if dealer_hand.is_bust():
        return WINS
    if hand.get_value() > dealer_hand.get_value():
        return WINS
    if hand.get_value() < dealer_hand.get_value():
        return LOSSES
    return PUSHES


def payout(bet, outcome):
    # What goes back to the bankroll (the bet was already taken out when placed)
    if outcome == BLACKJACK:
        return bet + bet * BLACKJACK_PAYOUT   # 3:2
    if outcome == WINS:
        return bet * 2                        # 1:1
    if outcome == PUSHES:
        return bet                            # bet back
    if outcome == SURRENDERED:
        return bet * SURRENDER_REFUND         # half the bet back (BJ-70)
    return 0                                  # loss


def insurance_payout(stake, dealer_blackjack):
    # What an insurance bet returns to the bankroll (the stake was already taken out): the stake plus 2:1
    # when the dealer has blackjack, nothing otherwise. e.g. $5 -> $15 or $0
    if dealer_blackjack:
        return stake + stake * INSURANCE_PAYOUT
    return 0


def remove_broke_players(players):
    # Seats that can't cover the minimum bet leave the table
    return [player for player in players if not player.is_broke()]
