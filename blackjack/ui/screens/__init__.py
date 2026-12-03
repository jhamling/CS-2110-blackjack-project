from blackjack.ui.screens.betting import BettingScreen
from blackjack.ui.screens.bot_info import BotInfoScreen
from blackjack.ui.screens.results import ResultsScreen
from blackjack.ui.screens.round import (BotTurnsScreen, DealerTurnScreen, DealingScreen, InsuranceScreen,
                                        PlayerTurnScreen)
from blackjack.ui.screens.settings import SettingsScreen
from blackjack.ui.screens.setup import SetupScreen
from blackjack.ui.screens.simulation import SimulationScreen
from blackjack.ui.screens.summary import SummaryScreen
from blackjack.ui.states import (BETTING, BOT_INFO, BOT_TURNS, DEALER_TURN, DEALING, INSURANCE, PLAYER_TURN,
                                 RESULTS, SETTINGS, SETUP, SIMULATION, SUMMARY)

# Which screen class runs each game state
SCREEN_FOR_STATE = {
    SETUP: SetupScreen,
    BETTING: BettingScreen,
    DEALING: DealingScreen,
    INSURANCE: InsuranceScreen,
    PLAYER_TURN: PlayerTurnScreen,
    BOT_TURNS: BotTurnsScreen,
    DEALER_TURN: DealerTurnScreen,
    RESULTS: ResultsScreen,
    SUMMARY: SummaryScreen,
    BOT_INFO: BotInfoScreen,
    SETTINGS: SettingsScreen,
    SIMULATION: SimulationScreen,
}
