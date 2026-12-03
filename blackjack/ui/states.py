from blackjack import constants as table    # table phases: table.BETTING == "betting", etc.

# Game states for the pygame version. App.state holds exactly one of these at a time, and each
# has its own screen (blackjack/ui/screens/) with its own input and draw functions.

SETUP = "SETUP"                 # pick bots and decks (input)
BETTING = "BETTING"             # pick a bet (input)
DEALING = "DEALING"             # cards go out one at a time (automatic)
INSURANCE = "INSURANCE"         # dealer shows an Ace: take insurance or not (input), bots decide (BJ-68)
PLAYER_TURN = "PLAYER_TURN"     # hit / stand / double / split (input)
BOT_TURNS = "BOT_TURNS"         # bots decide one move at a time (automatic)
DEALER_TURN = "DEALER_TURN"     # dealer reveals and draws, then hands are paid (automatic)
RESULTS = "RESULTS"             # round results: next round or cash out (input)
SUMMARY = "SUMMARY"             # session summary: new game (input)
BOT_INFO = "BOT_INFO"           # how each bot plays, counts and what its edge is (from setup)
SETTINGS = "SETTINGS"           # window size and windowed / fullscreen (from setup, BJ-81)
SIMULATION = "SIMULATION"       # bots-only rounds, no drawing: each bot's result per 100 hands (from setup, BJ-48)

STATES = (SETUP, BETTING, DEALING, INSURANCE, PLAYER_TURN, BOT_TURNS, DEALER_TURN, RESULTS, SUMMARY, BOT_INFO, SETTINGS,
          SIMULATION)

# During a round the table's phase decides the state (round flow, BJ-13)
STATE_FOR_PHASE = {
    table.BETTING: BETTING,
    table.DEALING: DEALING,
    table.INSURANCE: INSURANCE,
    table.DEALER_CHECK: DEALING,
    table.PLAYER_TURN: PLAYER_TURN,
    table.BOT_TURN: BOT_TURNS,
    table.DEALER_TURN: DEALER_TURN,
    table.SETTLE: DEALER_TURN,
    table.ROUND_OVER: RESULTS,
}

# Every move the state machine is allowed to make (tests check against this)
TRANSITIONS = {
    SETUP: {BETTING, BOT_INFO, SETTINGS, SIMULATION},           # start, read about the bots, settings, simulate
    BOT_INFO: {SETUP},                                          # back
    SETTINGS: {SETUP},                                          # back
    SIMULATION: {SETUP},                                        # back
    BETTING: {DEALING, SUMMARY},                                # deal, or cash out
    DEALING: {INSURANCE, PLAYER_TURN, BOT_TURNS, DEALER_TURN, RESULTS},    # blackjacks can skip turns
    INSURANCE: {DEALING, PLAYER_TURN, BOT_TURNS, DEALER_TURN, RESULTS},  # then the blackjack check (DEALING)
    PLAYER_TURN: {BOT_TURNS, DEALER_TURN, RESULTS},
    BOT_TURNS: {DEALER_TURN, RESULTS},
    DEALER_TURN: {RESULTS},
    RESULTS: {BETTING, SUMMARY},                                # next round, or cash out / broke
    SUMMARY: {SETUP},                                           # new game
}


def state_for_phase(phase):
    # The game state that shows a table phase (e.g. table.DEALER_CHECK -> DEALING)
    return STATE_FOR_PHASE[phase]
