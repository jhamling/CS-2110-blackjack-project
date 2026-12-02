# UI tests (BJ-37): notes for the report

The pygame screens are tested in `tests/test_ui_checklist.py`, one test class per line of the BJ-37
checklist. The tests drive the real `App` the way a player does: key presses and mouse clicks go through
`App.handle_event`, and time passes through `App.update`. pygame runs with its "dummy" video driver, so
no window opens and the tests run in CI. Run them with:

```
python -m unittest tests.test_ui_checklist -v
```

Every test uses `CheckedApp`, an `App` that fails the test if the game ever moves between states in a way
the round flow doesn't allow (e.g. RESULTS -> DEALING), and that draws each state it enters. Cases that
need particular cards use a stacked shoe, as in the logic tests (`docs/logic-tests.md`).

## Checklist and results

| # | Case | How it's tested | Expected | Result |
| --- | --- | --- | --- | --- |
| 1 | Bad bets rejected with a message | type each bet in the bet box, press Enter | blank → "Enter a bet"; letters never get in ("Numbers only"); 0 and 9 → "Minimum bet is $10"; 600 → "Table maximum is $50"; 40 with $35 → "Over your bankroll: you can bet up to $35". Nothing is bet, the bankroll doesn't change, and a valid bet still goes through | pass |
| 2 | Spam-clicking during animations | 10 rounds; on every step of dealing, bot turns, the dealer's turn and the bet reveal, 15 random clicks (left and right) anywhere on the screen plus random keys | no crash, no illegal state change, every hand settled, and every seat's bankroll = its old bankroll + what its hands won or lost | pass |
| 3 | Disabled buttons do nothing | click each disabled button and compare everything a click could change before and after: state, every seat's money and cards, the bet box, panel and speed settings, the table phase and shoe | nothing changes: Start with no name, − at 1 deck, chips at $50, Deal with no bet, Clear when empty, chips / Clear / Cash out while bets show, Hit/Stand/Double/Split while dealing, Split without a pair, Double after 3 cards, Cash out when broke; their keys (Enter, P, D, X) are refused too | pass |
| 4 | Count panel matches counting by hand | 25 rounds on 1 deck with every bot; after every key and every step, the test counts by hand every card that has been face up since the last shuffle (the hole card only once it's flipped) | the panel's running count, true count and decks left equal the hand count at all 300+ checks, through 3+ reshuffles | pass |
| 5 | 50+ rounds through several reshuffles | 60 rounds on 1 deck with every bot and random actions, drawing every step, then cash out | no crash, back on BETTING after every round, 5+ reshuffles, 61 bankroll-history entries, and the summary draws all 60 rounds | pass |
| 6 | Broke → summary | $10 left, stacked shoe: you 16 vs dealer 19, you stand | bankroll $0; results button reads "See summary"; summary titled "Game over"; New game starts a fresh $100 game | pass |
| 7 | Missing or corrupt scores.json | point the game at a missing file, then corrupt ones (bad JSON, a dict instead of a list, an empty file), then a folder that doesn't exist; play a round, cash out, start a new game | the game starts and plays every time; it saves fresh ("Saved to scores.json") over missing or corrupt files; an unwritable location shows "Couldn't save scores …" and the game carries on | pass |
| 8 | Simulation mode (BJ-48) | from setup, press Run at 10,000 rounds per bot and step frames until done; also Back mid-run, - / + while running, and 2 decks picked on setup | every bot finishes exactly 10,000 rounds, no frame plays more than 300 rounds, $ per 100 hands = net / hands × 100, Basic and KO get the same hands (same shoes), the controls are locked while it runs, the run uses the setup's decks, and Back stops it. Bankroll / table max: defaults are Unlimited and $50; clicking − / + picks $100 and $1,000; the unit is 1% of the bankroll ($10,000 → $100) and the line under the pickers shows the spread ("Bets $100 to $1,000: 1 to 10 units"; a $50 max is raised to the unit, so no spread); with a 10-unit bankroll the bots that go broke stop on that round with under one unit left and show "Broke", with the round it happened in the Rounds column; the run uses the picked max, unit and bankroll; the pickers are locked mid-run | pass |

## Bug found while writing these tests

Typing `0` and pressing Enter said **"Enter a bet"**, as if the box were empty, because the bet check
treated 0 the same as nothing typed. Fixed: an empty box says "Enter a bet", and 0 says "Minimum bet is
$10". The terminal game had the same mix-up the other way: a blank bet said "Bets are whole dollars,
not ''" and now says "Enter a bet".

## Checking that the tests can fail

As with the logic tests, each rule was broken on purpose in a throwaway copy of the code, and
`tests/test_ui_checklist.py` was run against it:

| Bug put in | Caught by |
| --- | --- |
| Bad bets are accepted | bad bets |
| Disabled buttons still work when clicked | disabled buttons (results when broke) |
| Clicks still work while the bots' bets are showing | disabled buttons (betting) |
| X cashes out even when Cash out is disabled | disabled buttons (results when broke) |
| Hole card counted as soon as it's dealt | count panel by hand |
| Reshuffle doesn't reset the count | count panel by hand |
| A broke player goes on to the next round | broke → summary |
| A corrupt scores.json crashes the game | scores file |

All 8 were caught. The first version missed the X key case, because it only clicked the disabled
button. Pressing X was added to that test.
