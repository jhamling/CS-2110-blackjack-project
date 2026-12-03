# Logic tests (BJ-36): notes for the report

The game rules are tested in `tests/test_logic.py` without pygame. The test file imports only the
game code, and one of its tests checks that importing it never loads pygame. Run them with:

```
python -m unittest tests.test_logic -v
```

## How the cases are forced: a stacked shoe

Random shuffles can't be trusted to produce "player blackjack vs dealer 3-card 21" on demand, so the
round tests don't rely on `random.seed()`. `stacked_table()` replaces the top of the shoe with the
exact cards a case needs, in deal order, then plays a real round through `Table`: bets, the deal,
the dealer blackjack check, hits and stands, the dealer's turn and settling. That means the tests
exercise the same code the game runs.

Deal order with two seats A and B: A, B, dealer up card, A, B, dealer hole card. After that, each card
goes to whoever asks for one: hits, the two new cards after a split, then the dealer's hits.

Example: player blackjack vs dealer 3-card 21 stacks `A, 10, 6, K, 8, 5, 10`:

| Card | Goes to | Result |
| --- | --- | --- |
| A | P1 | |
| 10 | P2 | |
| 6 | dealer (up) | |
| K | P1 | P1 has blackjack, paid at the dealer check |
| 8 | P2 | P2 has 18 and stands, so the dealer has to play |
| 5 | dealer (hole) | dealer 11 |
| 10 | dealer hit | dealer 21 in 3 cards: not a blackjack |

## Checklist and results

| # | Case | How it's set up | Expected | Result |
| --- | --- | --- | --- | --- |
| 1 | Ace math | hands A+K, A+A, A+A+9, A+6+10 | 21 (blackjack), 12, 21, hard 17 | pass |
| 2 | Payouts | `payout()`, plus real rounds: 19 vs 18, A+K vs 17, 18 vs 18 | $10 win +$10, $10 blackjack +$15, push $0; bankroll matches | pass |
| 3 | Blackjack vs dealer 3-card 21 | stacked round above | player +$15 (3:2); the other seat's 18 loses to the dealer's 21 | pass |
| 4 | Bust loses even if the dealer busts | P1 10,6 hits a 10; P2 stands; dealer 10,6 hits a 10 | P1 −$10 (bankroll $990), P2 wins; `get_outcome(bust, bust)` = loss | pass |
| 5 | Dealer hits 16, stands on soft 17 | dealer 10,6, then dealer A,6 | 10,6 draws a card; A,6 stays at 2 cards | pass |
| 6 | Hi-Lo running count | 2,3,4,5,6,7,8,9,10,J,Q,K,A,5,5 | +1 … +5, flat through 7-9, back to 0 after A, ends +2 | pass |
| 7 | Hole card not counted until flipped | face up 5,5,5 (+3), hole K | +3 after the deal; −1 only when the dealer flips it | pass |
| 8 | True count | 6-deck shoe with 3 decks dealt, running +6 | 6 / 3 = +2 | pass |
| 9 | Bet ramp | `ramp_units`, Hi-Lo bot at TC +12 | TC 0 → 1 unit, 3.7 → 5, 12 → 12 (the ramp's cap; 5 under the $50 table max); bot at TC +12 bets $50 at the $50 max and $120 at a $1,000 max; $35 bankroll bets $30 (BJ-65 steeper ramp: 2 × (TC − 1) units, max 12) | pass |
| 10 | Chart spot checks | Basic bot with each hand | 16 v 10 hit, 12 v 4 stand, soft 18 v 9 hit, A,A split, 10,10 stand, 9,9 v 7 stand | pass |
| 11 | Reshuffle at the cut card resets the count | round played, cut card marked as out | `end_round()` reshuffles: count 0, 52 cards back; before the cut card the count carries over | pass |
| 12 | Split: two bets, two results, bankroll | 8,8 vs 6 (hole 10); hands get a 3 and a K; dealer hits a 2 | bankroll 990 → 980 after the split; 11 loses −$10, 18 pushes $0; final $990; 2 hands played | pass |

## Checking that the tests can fail

A test that passes no matter what proves nothing. To check, each rule was broken on purpose in a
throwaway copy of the code, and `tests/test_logic.py` was run against it:

| Bug put in | Caught by |
| --- | --- |
| Dealer hits soft 17 | dealer rules |
| Blackjack pays 1:1 instead of 3:2 | payouts, blackjack vs 3-card 21 |
| A player bust pushes when the dealer also busts | bust loses (see note below) |
| Hole card counted as soon as it's dealt | hole card not counted |
| Reshuffle doesn't reset the count | reshuffle |
| Split doesn't take a second bet | split |
| Bet ramp has no 8-unit cap | bet ramp |
| Aces never drop from 11 to 1 | ace math |
| Any 21 counts as a dealer blackjack | blackjack vs 3-card 21 |

All 9 were caught. The first version of the tests missed the bust case. In a real round, a busted
hand is settled the moment it busts, before the dealer plays, so the round can't show what
`get_outcome()` would say about a bust against a dealer bust. A direct `get_outcome()` check was added
so the rule itself is covered as well.

## Where else these rules are tested

`tests/test_cards.py` (hands, shoe), `tests/test_players.py` (bots, charts, bet ramp, deviations) and
`tests/test_table.py` (round flow, doubling, mid-round reshuffle) cover the same rules from other
angles, mostly with random rounds. `tests/test_logic.py` is the one that follows the BJ-36 checklist
and forces every case.
