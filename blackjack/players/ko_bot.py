from blackjack.constants import BET, KO_BIG_BET_UNITS, MAX_BET, MIN_BET
from blackjack.counting.ko import key_count, ko_running_count
from blackjack.players.basic_strategy_bot import BasicStrategyBot


class KOBot(BasicStrategyBot):
    # Knock-Out counter (BJ-47), playing "K-O Rookie" from Vancura & Fuchs, "Knock-Out Blackjack":
    #   - plays the basic strategy chart, no count-based play changes (Rookie has none, p. 76)
    #   - counts KO (2-7 +1, 8-9 0, 10-A -1) from 4 - 4 x decks, and uses that running count as is
    #   - bets 1 unit below the key count for its deck count, KO_BIG_BET_UNITS at or above it (pp. 76-78)
    # Its decision records carry the KO running count (running_count); true_count is left empty

    strategy = "KO"

    def ko_count(self, counter, shoe):
        # (KO running count, key count) for this shoe
        decks = shoe.num_decks()
        return ko_running_count(counter, decks), key_count(decks)

    def choose_bet(self, counter, shoe, min_bet=MIN_BET, max_bet=MAX_BET):
        # The K-O Rookie jump: the minimum below the key count, KO_BIG_BET_UNITS units at or above it.
        # The book's 1-5 spread stays the same at any table max (only a max under 5 units cuts it)
        running, key = self.ko_count(counter, shoe)
        wanted = min(KO_BIG_BET_UNITS if running >= key else 1, max_bet // min_bet)
        # Whole units only; can't bet more units than the bankroll covers
        units = max(1, min(wanted, int(self.bankroll // min_bet)))
        amount = units * min_bet
        side = ">=" if running >= key else "<"
        reason = f"KO RC {running:+d} {side} key {key:+d} -> bet ${amount}"
        if units < wanted:
            reason += f" (wanted {wanted} units, bankroll only covers {units})"
        return self.make_record(BET, reason, amount=amount, bet_units=units, running_count=running)

    def choose_action(self, hand, dealer_up_card, counter, shoe):
        # Basic strategy (the same chart lookup as BasicStrategyBot); the record carries the KO count
        record = super().choose_action(hand, dealer_up_card, counter, shoe)
        record["running_count"] = self.ko_count(counter, shoe)[0]
        record["true_count"] = None             # KO never uses a true count
        return record
