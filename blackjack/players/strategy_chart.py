from typing import NamedTuple

from blackjack.constants import HIT, STAND, SPLIT, DOUBLE, SURRENDER, INSURE

# Basic strategy (project board, "Simplified basic strategy chart", plus soft doubles from BJ-67 and late
# surrender from BJ-70: standard multi-deck basic strategy, dealer stands on soft 17).
# Each chart is a dict keyed by (total, dealer up value). Dealer Ace = 11.
#   HARD[(16, 10)] -> HIT        SOFT[(18, 9)] -> HIT        PAIRS[(8, 10)] -> True (split)
# Shared by every chart-playing bot (Basic Strategy, Hi-Lo): import lookup, don't copy the charts.

UP_VALUES = range(2, 12)        # dealer up card: 2-10, Ace = 11


def _hard(total, up):
    # Hard total chart: what to do with this total (no usable ace) against the dealer's up card.
    # A surrender the hand can't make (3+ cards, a split hand) hits instead (fallback)
    if total >= 17:
        return STAND
    if total == 16 and up >= 9:
        return SURRENDER                        # 16 vs 9, 10, A: surrender (BJ-70)
    if total == 15 and up == 10:
        return SURRENDER                        # 15 vs 10: surrender
    if total >= 13:
        return STAND if up <= 6 else HIT        # 13-16: stand vs 2-6, hit vs 7-A
    if total == 12:
        return STAND if 4 <= up <= 6 else HIT   # 12: stand vs 4-6
    if total == 11:
        return DOUBLE if up <= 10 else HIT      # 11: double vs 2-10, hit vs A
    if total == 10:
        return DOUBLE if up <= 9 else HIT       # 10: double vs 2-9
    if total == 9:
        return DOUBLE if 3 <= up <= 6 else HIT  # 9: double vs 3-6
    return HIT                                  # 8 or less


def _soft(total, up):
    # Soft total chart: totals with an ace counted as 11. A double the hand can't make falls back to
    # fallback: stand on soft 18, hit below it
    if total >= 19:
        return STAND                            # soft 19+ (A,8 vs 6 doubles only if the dealer hits soft 17)
    if total == 18:
        if 3 <= up <= 6:
            return DOUBLE                       # A,7: double vs 3-6,
        return STAND if up <= 8 else HIT        # otherwise stand vs 2, 7, 8 and hit vs 9, 10, A
    if total == 17:
        return DOUBLE if 3 <= up <= 6 else HIT  # A,6: double vs 3-6
    if total >= 15:
        return DOUBLE if 4 <= up <= 6 else HIT  # A,4 / A,5: double vs 4-6
    if total >= 13:
        return DOUBLE if 5 <= up <= 6 else HIT  # A,2 / A,3: double vs 5-6
    return HIT                                  # soft 12 (A,A unsplit)


def fallback(action, table, total):
    # What a chart double or surrender becomes when the hand can't make it: a double needs the first 2 cards
    # and bankroll, a surrender the first 2 cards of an unsplit hand. Soft 18 stands (it's a stand everywhere
    # else it isn't a double); every other double, and every surrender (hard 15 / 16), hits
    if action == DOUBLE and table == "soft" and total >= 18:
        return STAND
    return HIT


def _split(pair_value, up):
    # pair_value = value of one card of the pair (A = 11)
    if pair_value in (11, 8):
        return True                             # A,A and 8,8: always split
    if pair_value in (10, 5):
        return False                            # 10,10 and 5,5: never (5,5 plays as hard 10)
    if pair_value in (2, 3, 7):
        return up <= 7                          # split vs 2-7
    if pair_value == 6:
        return up <= 6                          # split vs 2-6
    if pair_value == 9:
        return up <= 6 or up in (8, 9)          # split vs 2-6 and 8-9, stand vs 7, 10, A
    if pair_value == 4:
        return up in (5, 6)                     # split vs 5-6, otherwise hit
    return False


HARD = {(total, up): _hard(total, up) for total in range(4, 22) for up in UP_VALUES}
SOFT = {(total, up): _soft(total, up) for total in range(12, 22) for up in UP_VALUES}
PAIRS = {(value, up): _split(value, up) for value in range(2, 12) for up in UP_VALUES}
CHARTS = {"pairs": PAIRS, "soft": SOFT, "hard": HARD}

class Deviation(NamedTuple):
    # One Hi-Lo index play: `play` at true count >= tc (its index), or (below=True) at true count < tc.
    # Named tc, not index: a NamedTuple field can't be called index (it would hide tuple.index)
    tc: int
    play: str
    below: bool = False

    def applies(self, true_count):
        # True when the count calls for this play
        return true_count < self.tc if self.below else true_count >= self.tc

    def condition(self):
        # 'TC ≥ +4' / 'TC < 0' / 'TC < -2'
        return f"TC {'<' if self.below else '≥'} {self.tc:+d}".replace("+0", "0")


# Hi-Lo play deviations (BJ-45, BJ-66): chart key -> Deviation. Only the Hi-Lo bot uses these; when a
# deviation doesn't apply it plays the chart like Basic Strategy.
# Source: the "Illustrious 18", Don Schlesinger, Blackjack Attack: Playing the Pros' Way, 3rd ed. (RGE
# Publishing, 2005), ch. 5, multi-deck, dealer stands on soft 17. Index #1 (insurance) is HI_LO_INSURANCE below.
# Pairs keys are checked before the hand falls through to its total (10,10 vs 5 is a pairs key, not hard 20)
HI_LO_DEVIATIONS = {
    # Stand at or above the index (chart says hit)
    ("hard", 16, 10): Deviation(0, STAND),      # 16 vs 10: stand at TC >= 0
    ("hard", 15, 10): Deviation(4, STAND),      # 15 vs 10: stand at TC >= +4
    ("hard", 12, 3): Deviation(2, STAND),       # 12 vs 3:  stand at TC >= +2
    ("hard", 12, 2): Deviation(3, STAND),       # 12 vs 2:  stand at TC >= +3
    ("hard", 16, 9): Deviation(5, STAND),       # 16 vs 9:  stand at TC >= +5
    # Split tens at or above the index (chart says stand on 20)
    ("pairs", 10, 5): Deviation(5, SPLIT),      # 10,10 vs 5: split at TC >= +5
    ("pairs", 10, 6): Deviation(4, SPLIT),      # 10,10 vs 6: split at TC >= +4
    # Double at or above the index (chart says hit)
    ("hard", 10, 10): Deviation(4, DOUBLE),     # 10 vs 10: double at TC >= +4
    ("hard", 10, 11): Deviation(4, DOUBLE),     # 10 vs A:  double at TC >= +4
    ("hard", 11, 11): Deviation(1, DOUBLE),     # 11 vs A:  double at TC >= +1
    ("hard", 9, 2): Deviation(1, DOUBLE),       # 9 vs 2:   double at TC >= +1
    ("hard", 9, 7): Deviation(3, DOUBLE),       # 9 vs 7:   double at TC >= +3
    # Hit below the index (chart says stand)
    ("hard", 12, 4): Deviation(0, HIT, below=True),     # 12 vs 4: hit at TC < 0
    ("hard", 12, 5): Deviation(-2, HIT, below=True),    # 12 vs 5: hit at TC < -2
    ("hard", 12, 6): Deviation(-1, HIT, below=True),    # 12 vs 6: hit at TC < -1
    ("hard", 13, 2): Deviation(-1, HIT, below=True),    # 13 vs 2: hit at TC < -1
    ("hard", 13, 3): Deviation(-2, HIT, below=True),    # 13 vs 3: hit at TC < -2
}


# Hi-Lo surrender deviations (BJ-70), the "Fab 4": chart key -> Deviation, checked before HI_LO_DEVIATIONS on
# a hand that can surrender. Source: Don Schlesinger, Blackjack Attack: Playing the Pros' Way, 3rd ed. (RGE
# Publishing, 2005), ch. 5, multi-deck, dealer stands on soft 17, late surrender.
# Surrender at TC >= index; 15 vs 10 is a chart surrender that Hi-Lo plays on below TC 0
HI_LO_SURRENDER = {
    ("hard", 14, 10): Deviation(3, SURRENDER),      # 14 vs 10: surrender at TC >= +3 (chart: hit)
    ("hard", 15, 10): Deviation(0, SURRENDER),      # 15 vs 10: surrender at TC >= 0, play on below (chart: surrender)
    ("hard", 15, 9): Deviation(2, SURRENDER),       # 15 vs 9:  surrender at TC >= +2 (chart: hit)
    ("hard", 15, 11): Deviation(1, SURRENDER),      # 15 vs A:  surrender at TC >= +1 (chart: hit)
}

# Insurance (BJ-68), Illustrious 18 #1 (same source): insure at TC >= +3. Not a chart cell, so it's kept apart
HI_LO_INSURANCE = Deviation(3, INSURE)


def chart_key(hand, dealer_up_card, can_split):
    # The first key to look up: pairs (only if the split is allowed), then soft, then hard.
    # e.g. ("hard", 16, 10), ("soft", 18, 6), ("pairs", 8, 11)
    up = dealer_up_card.get_value()
    if can_split:
        return ("pairs", hand.cards[0].get_value(), up)
    return ("soft" if hand.is_soft() else "hard", hand.get_value(), up)


def lookup(hand, dealer_up_card, can_split, can_double=False, can_surrender=False):
    # Returns (action, key, tables_checked).
    # A pair the chart doesn't split falls through to its soft / hard total (5,5 -> hard 10).
    # A double or surrender the hand can't make is played as a hit (soft 18: a stand, see fallback)
    key = chart_key(hand, dealer_up_card, can_split)
    checked = [key[0]]
    if key[0] == "pairs":
        if PAIRS[key[1:]]:
            return SPLIT, key, checked
        key = chart_key(hand, dealer_up_card, can_split=False)
        checked.append(key[0])
    table, total, up = key
    action = CHARTS[table][(total, up)]
    if (action == DOUBLE and not can_double) or (action == SURRENDER and not can_surrender):
        action = fallback(action, table, total)
    return action, key, checked


def describe(key):
    # Short label for the log, e.g. "hard 16 vs 10", "soft 18 vs A", "pair of 8s vs 6"
    table, total, up = key
    up_label = "A" if up == 11 else str(up)
    if table == "pairs":
        return f"pair of {'A' if total == 11 else total}s vs {up_label}"
    return f"{table} {total} vs {up_label}"
