from blackjack.constants import KO_KEY_COUNTS, KO_VALUES

# Knock-Out count (BJ-47): Vancura & Fuchs, "Knock-Out Blackjack" (Huntington Press, 1998). The card values,
# key counts and where each number comes from are in constants.py (KO_VALUES, KO_KEY_COUNTS).
# The table's shared Counter tallies every rank shown since the shuffle; the KO count is worked out from
# that tally, so the KO bot counts exactly the cards everyone else saw, with no extra table code.


def initial_running_count(num_decks):
    # The KO count right after a shuffle: 4 - 4 x decks (p. 63). 1 deck -> 0, 2 -> -4, 6 -> -20, 8 -> -28.
    # A full deck adds up to +4, so the count ends at +4 once every card has been seen
    return 4 - 4 * num_decks


def key_count(num_decks):
    # The running count at which the player has the advantage (the K-O Rookie bet trigger) for this shoe
    if num_decks not in KO_KEY_COUNTS:
        raise ValueError(f"No KO key count for {num_decks} decks (1-8 supported)")
    return KO_KEY_COUNTS[num_decks]


def ko_running_count(counter, num_decks):
    # The KO running count over every card the counter has seen since the shuffle. Used directly: there's
    # no true count in KO, which is the point of an unbalanced count
    return counter.running_count_for(KO_VALUES, initial_running_count(num_decks))
