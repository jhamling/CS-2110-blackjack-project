# Shared game constants

# Cards
# Face cards = 10; Ace = 11 here, Hand drops it to 1 when 11 would bust
RANK_VALUES = {
    "2": 2, "3": 3, "4": 4, "5": 5,
    "6": 6, "7": 7, "8": 8, "9": 9,
    "10": 10, "J": 10, "Q": 10, "K": 10,
    "A": 11
}
SUITS = ("Diamonds", "Hearts", "Spades", "Clubs")

# Shoe
CARDS_PER_DECK = 52
# Deck penetration (fraction dealt before reshuffle), by number of decks
PENETRATION_RANGES = {
    1: (0.50, 0.70),   # single deck
    2: (0.50, 0.75),   # double deck
    6: (0.67, 0.83),   # 6-deck shoe
    8: (0.69, 0.81),   # 8-deck shoe
}

# Hand statuses
PLAYING = "playing"
STOOD = "stood"
BUST = "bust"
BLACKJACK = "blackjack"
SETTLED = "settled"

# Player results
WINS = "wins"
LOSSES = "losses"
PUSHES = "pushes"
SURRENDERED = "surrendered"   # hand outcome: gave up half the bet (BJ-70); counts as a loss in W/L/P

# Dealer
DEALER_STANDS_ON = 17   # dealer hits on 16 or less

# Betting
MIN_BET = 10
MAX_BET = 50
STARTING_BANKROLL = 100     # every seat starts with this (table rules)
MIN_DECKS = 1               # decks in the shoe, chosen on the setup screen
MAX_DECKS = 8
MAX_NAME_LENGTH = 12        # player name on the setup screen
BLACKJACK_PAYOUT = 1.5   # 3:2
INSURANCE_PAYOUT = 2     # insurance pays 2:1 when the dealer has blackjack (BJ-68)
INSURANCE_COST = 0.5     # insurance costs half the hand's bet
SURRENDER_REFUND = 0.5   # late surrender gives back half the bet (BJ-70)
# Estimated edge (BJ-62): a basic-strategy player's edge per initial bet is about BASE_EDGE at true count 0
# and EDGE_PER_TRUE_COUNT more for each +1 of true count. Measured on this game's rules with flat bets over
# 4,000,000 rounds of 6 decks: -0.29% (± 0.22) at TC 0, rising about 0.5% per true count, the usual
# rule of thumb for Hi-Lo
BASE_EDGE = -0.003
EDGE_PER_TRUE_COUNT = 0.005

# Bots
BOT_STANDS_ON = 17   # Mimic bot: hit below 17 like the dealer

# Decision actions (bot decision records)
BET = "bet"
HIT = "hit"
STAND = "stand"
SPLIT = "split"
DOUBLE = "double"
SURRENDER = "surrender"             # late surrender (BJ-70): first 2 cards, not after a split
INSURE = "insure"                   # bot decision records for the insurance offer (BJ-68)
NO_INSURANCE = "no insurance"

# Double down: first 2 cards only, doubles the bet, takes exactly one card, then stands
DOUBLE_AFTER_SPLIT = True   # a split hand's first 2 cards can be doubled too (common 6-deck rule)

# Counting (Hi-Lo): low cards +1, neutral 0, tens and aces -1
HI_LO_VALUES = {
    "2": 1, "3": 1, "4": 1, "5": 1, "6": 1,
    "7": 0, "8": 0, "9": 0,
    "10": -1, "J": -1, "Q": -1, "K": -1, "A": -1
}
MIN_DECKS_LEFT = 0.5   # true count divides by at least this, so it can't divide by zero

# Knock-Out (KO) count (BJ-47), from Vancura & Fuchs, "Knock-Out Blackjack" (Huntington Press, 1998).
# Like Hi-Lo but 7s count +1, so a full deck adds up to +4 instead of 0 (an "unbalanced" count): there's
# no true count, the running count starts at 4 - 4 x decks and is used as is (pp. 62-64)
KO_VALUES = {
    "2": 1, "3": 1, "4": 1, "5": 1, "6": 1, "7": 1,
    "8": 0, "9": 0,
    "10": -1, "J": -1, "Q": -1, "K": -1, "A": -1
}
# Key count: the running count at which the player first has the advantage, the K-O Rookie bet trigger
# (bet small below it, jump the bet at or above it, pp. 76-78). By decks in the shoe:
#   2 decks: +1 is stated in the book's own example (p. 77: "For a double deck, the IRC is -4 and the
#            key count is +1")
#   1, 4, 6, 8 decks: the book's Rookie key count table (pp. 73-75), as published in secondary guides
#            (BonusInsider, blackjackcounter.app, blackjackinfo.com forum); not in the free sample
#   3, 5, 7 decks: no published value; halfway between the neighbors, rounded toward the higher count
#            (bets big a little less often, the safer side)
KO_KEY_COUNTS = {1: 2, 2: 1, 3: 0, 4: -1, 5: -2, 6: -4, 7: -5, 8: -6}
KO_BIG_BET_UNITS = 5   # K-O Rookie jump bet: 1 unit below the key count, 5 at or above ("1-5 in shoe games", p. 76)
# Demo (BJ-60): `python main.py --demo` = this seed and deck count, so the live demo deals the same cards
# every time (if you make the same moves: $10 bets, stand every hand, no insurance). See docs/demo.md
DEMO_SEED = 2155
DEMO_DECKS = 2
QUIZ_EVERY = 3         # Count trainer mode (BJ-46): every 3rd round hides the count and asks you for it

# Hi-Lo bet ramp (BJ-65): 1 unit (min bet) at true count <= RAMP_START_TC, then RAMP_UNITS_PER_TC units per point
# of true count above it (floored), at most RAMP_MAX_UNITS, and never over the table max or the bankroll.
# TC 1 -> 1, 2 -> 2, 3 -> 4, 4 -> 6, ... 7+ -> 12. At the game's $50 max that is 5 units from TC 3.5 up.
RAMP_START_TC = 1
RAMP_UNITS_PER_TC = 2
RAMP_MAX_UNITS = 12

# Round phases (Table.phase), in order
BETTING = "betting"             # waiting on bets (input)
DEALING = "dealing"             # one card per step
INSURANCE = "insurance"         # dealer shows an Ace: each seat takes insurance or not (human seats: input)
DEALER_CHECK = "dealer_check"   # dealer blackjack check
PLAYER_TURN = "player_turn"     # waiting on a human's hit/stand/split (input)
BOT_TURN = "bot_turn"           # one bot decision per step
DEALER_TURN = "dealer_turn"     # reveal, then one dealer hit per step
SETTLE = "settle"               # pay out every hand
ROUND_OVER = "round_over"       # showing results, waiting for end_round (input)
