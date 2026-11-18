---

kanban-plugin: board

---

## Reference

- [ ] **Project info** #ref
	CS 2110 Final Project · groups of 2 · 100 pts · Blackjack in pygame with card-counting bots
	Part 1 due **Mon Nov 30** (graded, no AI for code) · Part 2 + demo day **Mon Dec 7** (demo is mandatory)
	Submit one ZIP per group on ICON
	Flowchart: [[blackjack-data-web.excalidraw]]
	**Feature freeze Mon Nov 23:** anything in Stretch that isn't working by then moves to Part 2
	Dates on cards are suggestions, Thanksgiving week kept light
	**Ticket IDs:** branch `bj-09-hand-class`, commits start with `BJ-09: …`, PR title `BJ-09 Hand class`
- [ ] **Rubric: where each category is earned** #ref
	- Variables & control structures (15): main loop, game states, turn loops, bot decisions, dealer hit-to-17
	- Functions (15): drawing helpers, strategy lookup, payout math, count math, with clear parameters and return values
	- Containers (10): shoe list, seats list, Hi-Lo value dict, strategy chart dicts, bankroll history, decision log
	- Classes & objects (15): Card, Shoe, Hand, Player, Bot + subclasses, Dealer, Counter, Button, TextBox
	- Input validation & exceptions (15): bet and name boxes, disabled illegal buttons, try/except on int(), fonts, images, save file
	- Code organization & docs (10): game logic separate from drawing code, clear names, comments
	- Functionality & usability (10): full session start to finish, readable table, clear feedback
	- Report & recorded demo (10)
	Code that's never used doesn't count toward a requirement.
- [ ] **Table rules** #ref
	- Shoe: 6 decks (setup can pick 1–8), cut card at 75%, reshuffle at the end of the round once it's passed
	- Card values: 2–10 = number, J/Q/K = 10, Ace = 11 or 1 if 11 would bust
	- Dealer hits on 16 or less, stands on all 17s (including soft 17)
	- Starting bankroll $1,000 · min bet $10 · max bet $500
	- Payouts: win 1:1, blackjack 3:2, push returns the bet
	- Dealer blackjack: round over, player blackjack = push, everyone else loses
	- Player blackjack: paid 3:2, skips its turn
	- Split: first decision only, same rank, needs enough bankroll to match the bet, no re-splitting
	- Ace + 10 after a split = 21, not blackjack
	- Bust loses even if the dealer busts
	- No insurance or surrender; double down is a stretch ticket
- [ ] **Counting cheat sheet** #ref #counting
	Hi-Lo values: 2–6 = +1 · 7–9 = 0 · 10, J, Q, K, A = −1
	- Running count: add each card's value as it's shown face up; back to 0 after every shuffle
	- Dealer hole card only counts once it's flipped
	- Decks left = cards left ÷ 52
	- True count = running count ÷ decks left
	- Bet ramp: 1 unit (min bet) at true count ≤ 1, otherwise floor(true count) units, max 8 units
	Counting helps through bet size, not by winning more hands. Short sessions are mostly luck, so the counter won't win every demo.
- [ ] **Simplified basic strategy chart** #ref #bots
	Dealer Ace = 11 for lookups. Check pairs first, then soft totals, then hard totals.
	Hard totals
	- 17+: stand
	- 13–16: stand vs 2–6, hit vs 7–A
	- 12: stand vs 4–6, hit otherwise
	- 11 or less: hit
	Soft totals (an ace counted as 11)
	- Soft 19+: stand
	- Soft 18: stand vs 2–8, hit vs 9, 10, A
	- Soft 17 or less: hit
	Pairs
	- A,A and 8,8: always split
	- 10,10 and 5,5: never split (play 5,5 as hard 10)
	- 2,2 / 3,3 / 7,7: split vs 2–7
	- 6,6: split vs 2–6
	- 9,9: split vs 2–6 and 8–9, stand vs 7, 10, A
	- 4,4: split vs 5–6, otherwise hit


## In Progress

- [ ] BJ-17 Dealer Mimic bot #code #bots @{2026-11-19}
	The no-skill baseline.
	- [ ] Always bets the minimum
	- [ ] Hits below 17, stands on 17+, never splits
- [ ] BJ-18 Basic Strategy bot #code #bots @{2026-11-20}
	- [ ] Always bets the minimum
	- [ ] Chart stored as dicts (hard, soft, pairs) keyed by (total, dealer up value)
	- [ ] Lookup function checks pairs, then soft, then hard
	- [ ] Splits only when canSplit and bankroll allows, otherwise plays the hard total
- [ ] BJ-19 Hi-Lo Counter bot #code #bots #counting @{2026-11-21}
	- [ ] Plays the same chart as Basic Strategy (reuse the lookup, don't copy it)
	- [ ] Bets with the ramp: 1 unit at TC ≤ 1, otherwise floor(TC) units, max 8, never over bankroll
	- [ ] Reason shows the count, e.g. "TC +3.1 → bet $30"


## Done

**Complete**
- [x] BJ-55 Repo Restructure #code
- [x] BJ-16 Bot base class #code #bots #classes @{2026-11-19}
	Bot inherits from Player (inheritance isn't required, but it fits here).
	- [x] chooseBet(counter, shoe, minBet): returns a bet
	- [x] chooseAction(hand, dealerUpCard, counter): returns "hit", "stand", or "split"
	- [x] Every decision also returns a short reason for the decision log
	- [x] Bots only see what a real player sees: no hole card, no peeking at the shoe
	- [x] Refactor Table: take_bets (bots hard-coded to MIN_BET) and bot_step (hard-coded Mimic rule via BOT_STANDS_ON) ask the bot instead
	- [x] Naming: code is snake_case (place_bet), the board uses camelCase (chooseBet); go with snake_case everywhere
	- [x] Each decision returns a decision record (dict): action, reason, chart key looked up (e.g. ("hard", 16, 10)), which table was checked (pairs / soft / hard), true count, bet units. The UI only draws it (BJ-31, BJ-56)
- [x] BJ-15 Counter class #code #counting #classes @{2026-11-18}
	- [x] Hi-Lo value dict {rank: value}
	- [x] seeCard(card): updates the running count; called for every face-up card, and the hole card when flipped
	- [x] trueCount(shoe): running count ÷ decks left (use at least 0.5 decks so it can't divide by zero)
	- [x] reset() on every reshuffle
	- [x] One shared counter for the table: bots read it, the UI shows it
	- [x] Hook it into Table: one place where every face-up card gets counted. Dealer cards currently come from dealer.take_card(), which skips deal_to(); count the hole card in reveal_hole_card()
- [x] BJ-14 Results + session stats #code #containers @{2026-11-19}
	- [x] Result per hand: win / loss / push + amount
	- [x] Per seat: hands played, W/L/P, net $
	- [x] Bankroll history per seat for the summary screen
	- [x] Expected-value history per seat (ev_history): running total of bet × estimated edge each round, stored next to bankroll_history (uses BJ-54)
- [x] BJ-13 Round flow (logic only) #code #flow @{2026-11-18}
	Get a full round working with print statements before any drawing. The pygame screens just call these steps.
	- [x] Order: bets → deal → dealer blackjack check → player turn → bot turns → dealer turn → settle → reshuffle check
	- [x] Deal order: 1 card to each seat, dealer up card, 2nd card to each seat, dealer hole card
	- [x] Blackjack and bust hands marked settled so they aren't compared again
	- [x] Dealer skips playing if every hand is settled
	- [x] Auto-stand at 21
	- [x] Each step is its own function the UI can call one at a time
- [x] BJ-12 Betting + payouts #code #flow @{2026-11-17}
	- [x] Valid bet: min ≤ bet ≤ min(max bet, bankroll)
	- [x] Bet comes out of bankroll when placed
	- [x] Payout function: win 1:1, blackjack 3:2, push returns the bet, loss pays nothing
	- [x] Split takes a second equal bet; not allowed if bankroll can't cover it
	- [x] Seats that go broke leave the table
- [x] BJ-11 Dealer class #code #classes @{2026-11-16}
	- [x] Holds one hand; getUpCard()
	- [x] Hole card hidden until revealed
	- [x] shouldHit(): 16 or less
	- [x] Takes one card per step, so the UI can show each hit
- [x] BJ-10 Player class #code #classes #containers @{2026-11-16}
	- [x] Instance attributes: name, bankroll, list of hands, results dict (wins / losses / pushes)
	- [x] placeBet(amount): returns True/False, can't go over bankroll
	- [x] bankrollHistory list: bankroll after every round
	- [x] isBroke()
	- [x] Clear hands between rounds (bankroll and stats stay)
- [x] BJ-09 Hand class #code #classes @{2026-11-15}
	- [x] Holds a list of cards; addCard(card)
	- [x] getValue(): aces count as 11, switch to 1 as needed
	- [x] isSoft(): an ace is currently counted as 11 (the strategy chart needs this)
	- [x] isBust(), isBlackjack() (2 cards, 21, NOT a split hand), canSplit(), split()
	- [x] Each hand holds its own bet (split hands have one each)
	- [x] Status: playing, stood, bust, blackjack, settled
- [x] BJ-08 Shoe class (replaces Deck) #code #classes #containers @{2026-11-15}
	- [x] __init__(numDecks) builds numDecks × 52 cards into a list
	- [x] shuffle() uses random.shuffle and sets the cut card position at 75%
	- [x] dealOut() removes and returns one card
	- [x] cardsLeft() and decksLeft()
	- [x] needsShuffle(): true once the cut card has been passed
	- [x] Empty shoe handled safely, never crashes
- [x] BJ-07 Card class #code #classes @{2026-11-14}
	- [x] Instance attributes: rank, suit
	- [x] getValue(): 2–10 = number, J/Q/K = 10, Ace = 11 (Hand handles 1 vs 11)
	- [x] Short label for drawing, e.g. "K♠" or "KS"
	- [x] Rank and suit lists defined once as constants


## Game Logic



## Bots & Counting

- [ ] BJ-20 Seat the bots #code #bots @{2026-11-21}
	- [ ] Setup screen picks which bots sit down (0–3)
	- [ ] Bots bet when the player locks in a bet
	- [ ] Bot turns run automatically after the player's turn
- [ ] BJ-54 Edge estimate function #code #bots #counting @{2026-11-21}
	The shoe's edge is the same for every seat. The bots differ in how much they bet when it's good.
	- [ ] estimated_edge(true_count, bot): baseline edge for that bot's strategy + about 0.5% per +1 true count
	- [ ] Baselines as constants (Mimic ≈ −5%, Basic / Hi-Lo ≈ −2% without double down); cite where the numbers come from
	- [ ] Expected value for a round = bet × estimated edge
	- [ ] Lives in bots.py / game_logic.py, no pygame
	- [ ] Check the baselines against BJ-48 simulation results; if Hi-Lo is still negative, promote BJ-44 double down or widen the bet spread


## Pygame UI

- [ ] BJ-21 Window + main loop #ui @{2026-11-15}
	- [ ] pygame.init(), fixed window (e.g. 1280×720), window title
	- [ ] Loop: handle events → update → draw → flip → clock.tick(60)
	- [ ] Closing the window exits cleanly
	- [ ] No input() or time.sleep() in the pygame version; both freeze the window
- [ ] BJ-22 Game state machine #ui #flow @{2026-11-17}
	One variable holds the current state; the loop handles input and draws for that state.
	- [ ] States: SETUP, BETTING, DEALING, PLAYER_TURN, BOT_TURNS, DEALER_TURN, RESULTS, SUMMARY
	- [ ] Each state has its own input and draw function
	- [ ] Transitions follow the round flow ticket
- [ ] BJ-23 Drawing helpers #ui @{2026-11-18}
	- [ ] drawText(surface, text, pos, size, color)
	- [ ] drawCard(surface, card, pos, faceUp): rounded rect + rank/suit, card back when face down
	- [ ] drawHand(surface, hand, pos): fanned cards + total + bet
	- [ ] Red for hearts/diamonds, black for spades/clubs
	- [ ] Check that suit symbols render in your font; fall back to S/H/D/C if they show as boxes
- [ ] BJ-24 Button class #ui #classes @{2026-11-18}
	- [ ] Instance attributes: rect, label, enabled
	- [ ] draw(surface): grayed out when disabled, highlight on hover
	- [ ] isClicked(event): only true when enabled
	- [ ] Hit / Stand / Split buttons + keyboard shortcuts H / S / P
- [ ] BJ-25 TextBox class #ui #classes #validation @{2026-11-19}
	For name and bet entry.
	- [ ] Click to focus, type, Backspace, Enter to submit
	- [ ] Max length; bet box only accepts digits
	- [ ] Shows an error message under the box when input is rejected
- [ ] BJ-26 Setup screen #ui @{2026-11-19}
	- [ ] Name box (not blank, max ~12 characters)
	- [ ] Number of decks (1–8) with +/− buttons
	- [ ] Toggles for each bot: Mimic, Basic, Hi-Lo
	- [ ] Start button disabled until the name is valid
- [ ] BJ-27 Betting screen #ui @{2026-11-20}
	- [ ] Bet box + chip buttons (+$10, +$50, +$100, Clear)
	- [ ] Deal button disabled until the bet is valid
	- [ ] Bots' bets appear once the player locks in
- [ ] BJ-28 Table screen #ui @{2026-11-20}
	- [ ] Dealer area on top, seats along the bottom: name, bankroll, bet, hand(s), total
	- [ ] Active hand highlighted
	- [ ] Split hands shown side by side
	- [ ] Result label on each hand after settling (WIN +$20, PUSH, BUST)
- [ ] BJ-29 Timed actions #ui @{2026-11-22}
	- [ ] Deals, bot moves, and dealer hits happen one at a time with a short delay (~0.5–0.8s) using pygame.time.get_ticks()
	- [ ] Window stays responsive during delays
	- [ ] Optional: fast / normal speed toggle
- [ ] BJ-30 Count panel #ui #counting @{2026-11-22}
	- [ ] Running count, true count, decks left
	- [ ] Shoe bar showing how close the cut card is
	- [ ] Press C to show/hide (hidden = practice counting yourself)
	- [ ] Updates as each card is shown, not at the end of the round
- [ ] BJ-31 Decision log panel #ui #bots @{2026-11-22}
	- [ ] Last ~6 bot decisions with reasons, e.g. "Basic: 16 vs 10 → hit"
	- [ ] Stored in a list; oldest drops off when it's full
- [ ] BJ-32 Results + summary screens #ui @{2026-11-22}
	- [ ] Round results banner + Next Round button
	- [ ] Cash Out button ends the session anytime
	- [ ] Player goes broke → game over → summary
	- [ ] Summary: every seat ranked by final bankroll, with W/L/P and net $
	- [ ] Optional: bankroll-over-rounds line chart with pygame.draw.lines


## Validation & Quality

- [ ] BJ-33 Input validation #code #validation @{2026-11-21}
	- [ ] Bet: digits only, min ≤ bet ≤ min(max bet, bankroll), message says what's wrong
	- [ ] Name: not blank, max length
	- [ ] Illegal buttons disabled (Split without a pair or enough bankroll; any action when it isn't your turn)
	- [ ] Keyboard shortcuts follow the same rules as the buttons
	- [ ] Clicks during animations or another seat's turn are ignored
- [ ] BJ-34 Meaningful try/except #code #validation @{2026-11-21}
	- [ ] Bet: int() in try/except ValueError
	- [ ] Fonts/images: try/except (pygame.error, FileNotFoundError) with a fallback (SysFont, drawn cards)
	- [ ] Save session results to scores.json with try/except OSError
	- [ ] Load scores.json with try/except (FileNotFoundError, json.JSONDecodeError), start fresh if it fails
- [ ] BJ-35 Code organization + comments #code #docs @{2026-11-23}
	- [ ] game_logic.py and bots.py don't import pygame (easier to test and explain)
	- [ ] Docstring or comment for every class and function
	- [ ] Constants at the top: colors, sizes, delays, table limits
	- [ ] No unused code, no debug prints


## Testing

- [ ] BJ-36 Logic tests (no pygame) #test @{2026-11-22}
	Use random.seed() or a stacked shoe to force cases. Keep notes for the report.
	- [ ] Ace math: A+K = 21 blackjack, A+A = 12, A+A+9 = 21, A+6+10 = 17
	- [ ] Payouts: $10 win → +$10, $10 blackjack → +$15, push → $0
	- [ ] Player blackjack vs dealer 3-card 21: player wins 3:2
	- [ ] Bust loses even when the dealer busts
	- [ ] Dealer hits 16, stands on soft 17
	- [ ] Hi-Lo: a known card sequence gives the expected running count
	- [ ] Hole card not counted until it's flipped
	- [ ] True count: running +6 with 3 decks left = +2
	- [ ] Bet ramp: TC 0 → 1 unit, TC 3.7 → 3 units, TC 12 → 8 units, never over bankroll
	- [ ] Chart spot checks: 16 vs 10 hit, 12 vs 4 stand, soft 18 vs 9 hit, A,A split, 10,10 stand, 9,9 vs 7 stand
	- [ ] Reshuffle at the cut card resets the count
	- [ ] Split: two bets, two results, bankroll correct
- [ ] BJ-37 UI tests #test @{2026-11-23}
	- [ ] Bad bets (blank, letters, 0, over bankroll, over max) rejected with a message
	- [ ] Spam-clicking during animations doesn't break anything
	- [ ] Disabled buttons do nothing
	- [ ] Count panel matches counting the table by hand
	- [ ] 50+ rounds through several reshuffles without crashing
	- [ ] Player goes broke → summary works
	- [ ] Missing or corrupt scores.json → game still starts
- [ ] BJ-38 Partner walkthrough #test @{2026-11-23}
	- [ ] Each of you can explain every class, the counting math, and the bot logic
	- [ ] Fresh install from the ZIP on the other laptop (pip install pygame, run main.py)


## Submission (Part 1)

- [ ] BJ-39 README / instructions #docs @{2026-11-23}
	- [ ] Python version, `pip install pygame`, `python main.py`
	- [ ] Controls: buttons, H / S / P keys, C toggles the count
	- [ ] Table rules and what each bot does
	- [ ] Both group members' names
- [ ] BJ-40 Project report #report @{2026-11-24}
	- [ ] Overview: what it does and who it's for
	- [ ] Main features completed
	- [ ] Functions, containers, classes, exception handling, naming specific code
	- [ ] How the bots and Hi-Lo counting work, in plain words
	- [ ] Testing, known limitations (e.g. the counting edge is small and needs lots of hands), hardest part
	- [ ] Each member's contributions
	- [ ] Resources: pygame docs, where the strategy chart and Hi-Lo values came from, any card art, AI planning help (if approved)
	- [ ] AI planning help includes the tickets Claude drafted (BJ-54–61 and the subtasks added to BJ-14, BJ-15, BJ-16); confirm the course allows it
- [ ] BJ-41 Record demo video #submit @{2026-11-25}
	- [ ] Setup → bet → full round → results
	- [ ] Count panel and decision log updating
	- [ ] Hi-Lo bot raising its bet on a high true count
	- [ ] Invalid bet rejected with a message
	- [ ] Cash out → summary screen
- [ ] BJ-42 Build + test the ZIP #submit @{2026-11-28}
	- [ ] Video, source files, scores.json if needed, README, report
	- [ ] Unzip into a new folder, install pygame, run it, confirm it works
	- [ ] All group members' names included
- [ ] BJ-43 Submit on ICON #submit @{2026-11-29}
	One ZIP per group, due Mon Nov 30. Aim for a day early.
	- [ ] Save a separate backup of the Part 1 version before any Part 2 changes


## Stretch (only after core works)

- [ ] **Read first** #stretch
	Only start these once a full session works start to finish. Anything not working by Mon Nov 23 moves to Part 2.
- [ ] BJ-44 Double down #stretch
	- [ ] Only on the first 2 cards; doubles the bet, takes exactly one card, then stands
	- [ ] Bots double per the chart: 11 vs 2–10, 10 vs 2–9, 9 vs 3–6
- [ ] BJ-45 Hi-Lo play deviations #stretch #counting
	The counter changes plays at certain true counts. Log shows "deviation".
	- [ ] 16 vs 10: stand at TC ≥ 0
	- [ ] 15 vs 10: stand at TC ≥ +4
	- [ ] 12 vs 3: stand at TC ≥ +2
	- [ ] 12 vs 2: stand at TC ≥ +3
- [ ] BJ-46 Count trainer quiz #stretch #counting
	- [ ] Every few rounds, hide the count and ask the player for the running count
	- [ ] Track accuracy and show it on the summary screen
- [ ] BJ-47 KO counter bot #stretch #counting
	- [ ] Values: 2–7 = +1, 8–9 = 0, 10–A = −1
	- [ ] Uses the running count directly (no true count); starting count = 4 − 4 × decks
	- [ ] Look up the bet trigger for your deck count and cite it
- [ ] BJ-48 Simulation mode #stretch
	- [ ] Bots only, 10,000+ rounds, no drawing
	- [ ] Show each bot's average result per 100 hands to show the counting edge
- [ ] BJ-49 Card images + sounds #stretch
	- [ ] Free card art and sound effects; cite the source
	- [ ] Falls back to drawn cards if files are missing
- [ ] BJ-55 Edge / EV panel #stretch #ui #counting
	Shows skill separately from luck. Not working by Nov 23 → Part 2 / demo day.
	- [ ] Shoe edge meter: current estimated edge from the true count, updates between rounds
	- [ ] Per-bot bar: this round's bet × edge (flat bettors barely move, Hi-Lo jumps on high counts)
	- [ ] Summary chart: expected (ev_history) vs actual (bankroll_history) line per bot with pygame.draw.lines
	- [ ] After a BJ-48 simulation run, show the same chart so the actual lines converge on the expected ones
- [ ] BJ-56 Bot decision view #stretch #ui #bots
	Shows how each bot decides, drawn from the BJ-16 decision records. Not working by Nov 23 → Part 2 / demo day.
	- [ ] Mimic: its one rule ("total < 17 → hit") with the current total
	- [ ] Basic / Hi-Lo: mini strategy chart grid with the looked-up cell highlighted, plus which table was checked (pairs → soft → hard)
	- [ ] Hi-Lo deviations (BJ-45): chart play crossed out, deviation shown, e.g. "chart says HIT, TC +1 → STAND"
	- [ ] Between rounds: Mimic/Basic show "flat bet $10"; Hi-Lo shows a 1–8 unit bet-ramp bar with a TC marker and the math ("RC +9 ÷ 3.0 decks = TC +3 → 3 units = $30")
	- [ ] Only the active bot's grid on screen (fits 1280×720); toggle key to show/hide
	- [ ] Step mode (Space to advance) so decisions can be read during the demo; depends on BJ-29 timing


## Part 2 + Demo (after Nov 30)

- [ ] BJ-50 Copy Part 1 into a separate folder #part2 @{2026-12-01}
	Never edit the submitted version.
- [ ] BJ-51 Pick improvements (optional, ungraded) #part2
	Ideas: anything left in Stretch, insurance/surrender, more counting systems, smoother animations, charts
	- [ ] Test every change yourself
- [ ] BJ-57 Seeded, fair simulation runs #part2 #stats @{2026-12-02}
	Makes bot comparisons fair and repeatable. Builds on BJ-48.
	- [ ] --seed option so tests, the demo and simulations can be replayed exactly
	- [ ] Same cards for every bot: run each bot alone on an identically seeded shoe
	- [ ] Simulated bots get unlimited bankroll (or results in bet units) so going broke doesn't skew totals
- [ ] BJ-58 Simulation statistics #part2 #stats @{2026-12-03}
	10k rounds only pins each edge to about ±2.3%; not enough to show Hi-Lo beating Basic.
	- [ ] Run 100k–1M rounds per bot (no drawing)
	- [ ] Headline metric: $ per 100 rounds; also % of money wagered, both defined in the change summary
	- [ ] Error bars / confidence range per bot; a difference only counts if the ranges don't overlap
	- [ ] Check BJ-54's baseline edges against these results
- [ ] BJ-59 Measured edge by true count #part2 #stats #counting @{2026-12-04}
	Replaces the assumed "0.5% per +1 TC" with the project's own data.
	- [ ] Group every simulated hand by true count bucket (≤ −2, −1, 0, +1, … ≥ +5)
	- [ ] Chart the actual win rate per bucket, with error bars
	- [ ] estimated_edge (BJ-54) reads the measured values instead of the guess
- [ ] BJ-60 Demo story #part2 #demo @{2026-12-05}
	- [ ] Script a 2-minute walkthrough, e.g. "Hi-Lo raises its bet → lost this session anyway → 500k rounds show it's still the best"
	- [ ] Pick which visuals serve it (BJ-55 edge panel, BJ-56 decision view, BJ-59 chart) and cut the rest
	- [ ] Use a fixed --seed so the live demo goes the same way every time
- [ ] BJ-61 Coach mode for the human player (optional) #part2 #bots
	- [ ] Flag when the player's move differs from basic strategy
	- [ ] Track the player's expected value next to the bots' (fits the "beat the Hi-Lo bot" demo idea)
- [ ] BJ-52 Part 2 change summary #part2 @{2026-12-06}
	- [ ] What changed
	- [ ] How AI was used
	- [ ] How you checked the result
- [ ] BJ-53 Demo day #demo @{2026-12-07}
	Mandatory. Show Part 1 or the improved version.
	- [ ] If showing the AI version, explain what Part 1 was and what changed after
	- [ ] Demo idea: hide the count and challenge classmates to beat the Hi-Lo bot
	- [ ] Laptop charged, pygame installed, game runs without internet




%% kanban:settings
```
{"kanban-plugin":"board","list-collapse":[null,null,null,null]}
```
%%