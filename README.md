# CS-2110 Blackjack

Blackjack against a dealer, with as many computer players at the table as you like: a dealer copycat, a
basic-strategy player, a Hi-Lo card counter and a Knock-Out (KO) card counter. A count panel shows the running and true count as
the cards come out, so you can learn to count alongside them (or hide it and practice on your own).
Turn on **Count trainer** mode (top left of the setup screen) to be quizzed: every 3rd round the count
stays hidden all round, and before the next round you type the running count (e.g. `+3` or `-2`). The
summary screen shows how many you got right. It's off by default.

## Install and run

Needs **Python 3.10 or newer** (tested on 3.12) and pygame. From the project folder:

```bash
pip install pygame          # or: pip install -r requirements.txt  (pygame 2.6.1)
python main.py              # the game (opens fullscreen; F11 for a window, Esc to quit)
python main.py --terminal   # text-only version in the terminal
python main.py --seed 7     # the same shoes every game (any number)
python main.py --demo       # the live demo: seed 2155, 2 decks (script: docs/demo.md)
```

Run everything from the project folder, not from inside `blackjack/`.

## How to play

1. **Setup:** type your name, pick the number of decks (1–8), and choose which bots sit at the table.
   **How the bots work** sums each one up on a card; click it (**More info**) for its page: its whole
   strategy chart (Hi-Lo's count deviations outlined, and for Mimic every cell where basic strategy plays
   differently), each card's count value, its bet sizes and its simulated edge. **Simulation mode**
   runs the bots on their own (see [Simulate the bots](#simulate-the-bots)). **Settings** (top right) picks the resolution and
   windowed or fullscreen.
2. **Betting:** type a bet or use the chip buttons, then **Deal**. The bots place their bets when you
   lock in yours; until then their bets show in gray as previews (what each would bet at this count).
   Turn on **Edge** (`E`) to see the shoe's estimated edge (right side) and an **Expected** column: what
   each bet is expected to win or lose (see [Edge and EV](#edge-and-ev)).
3. **Your turn:** hit, stand, double down or split. Dealing, the bots' moves and the dealer play out
   one card at a time. The **bot decision view** (top right) shows how each bot made its latest move
   (see [Watching the bots decide](#watching-the-bots-decide)).
4. **Results:** every hand shows WIN / LOSS / PUSH / BUST and the amount. **Next round** or **Cash out**.
5. **Summary:** every seat ranked by final bankroll, with wins / losses / pushes, net $ and a chart of
   each bankroll over the rounds: solid is what happened, dashed is what the bets were expected to
   make. Each session is saved to `scores.json`, and the summary shows your
   best finish so far.

If you can't cover the $10 minimum bet, the game is over and goes to the summary.

## Controls

Every button can be clicked. These keys do the same things:

| Screen | Keys |
| --- | --- |
| Setup | type your name · `↑` `↓` decks · `Enter` start |
| How the bots work | click a bot or `1`-`4` its page · `Left` / `Right` other bots · `Backspace` / `Esc` back |
| Simulation mode | `←` `→` rounds per bot · click − / + for bankroll and table max · `Enter` run · `G` chart / table · `Esc` or `Backspace` back |
| Settings | click a resolution and Windowed / Fullscreen · `Enter` apply · `Esc` or `Backspace` back |
| Betting | type the bet · `↑` `↓` ±$10 · `Enter` deal · `X` cash out |
| Your turn | `H` hit · `S` stand · `D` double down · `P` split |
| Results | `Enter` next round · `X` cash out (Count trainer quiz rounds: type the running count, `Enter` to answer first) |
| Summary | `Enter` new game · `Esc` quit |

### Panels and the toolbar

The betting and table screens start simple: the **count** (top left) and the **bot view** (how the
bots decide and bet). Everything else is off until you want it. The **toolbar** along the bottom lists
what you can turn on and off, each with its key and whether it's on; click a chip or press its key.
Every panel looks the same: a title top left and its key top right.

| Key | Toggles | Where |
| --- | --- | --- |
| `C` | **Count**: running / true count, decks left, the cut card (hidden = practice counting yourself) | top left |
| `E` | **Edge**: the shoe's edge and each seat's expected $ (betting screen; off to start) | right |
| `V` | **Bot view**: how each bot made its last move, and between rounds why it bets what it does | top right |
| `L` | **Bot log**: the last few bot decisions as text (shares the top right with the bot view) | top right |
| `F3` | **Step mode**: each bot move waits for `Space`, so you can read it | |
| `F2` | **Fast** speed | |

The edge and the bots' bet math would give the count away, so their chips read "needs the count" and
can't be turned on while the count is hidden (or during a count quiz round).

Anywhere: `F11` fullscreen / window (each at the resolution picked for it in Settings) · `Esc` quit (on
the Settings and Simulation screens: back).

Buttons that can't be used right now are grayed out, and their keys are ignored too.

**Settings:** pick a resolution (1280 x 720, 1600 x 900, 1920 x 1080 or 2560 x 1440; only the ones that
fit your screen are shown) and **Windowed** or **Fullscreen**, then **Apply**. Any resolution works in
either mode: windowed gives a window of that size, fullscreen switches the screen to that resolution.
Windowed and fullscreen each keep their own resolution, so `F11` flips between your two choices
(fullscreen starts at your screen's own resolution). Apply is grayed out while your choice is already in
use. The game always draws at 1280 x 720 and scales to fit, so every resolution shows the same layout.
You can still drag the window to any size; Settings shows the real size. Choices last until you close
the game.

## Table rules

| Rule | |
| --- | --- |
| Starting bankroll | $100 for every seat |
| Bets | $10 minimum, $50 maximum, never more than your bankroll |
| Decks | 1–8 (default 6); reshuffled after the round in which the cut card comes out |
| Blackjack | pays 3:2 ($10 wins $15); blackjack vs dealer blackjack is a push |
| Dealer | checks for blackjack first; hits 16 or less, stands on all 17s (soft 17 too) |
| Double down | on your first 2 cards, split hands included; one more card, then you stand |
| Split | any pair, with a second bet equal to the first; split hands can't make blackjack |
| Busts | a bust loses, even if the dealer busts too |
| Insurance | when the dealer shows an Ace, before the blackjack check: costs half your bet, pays 2:1 if the dealer has blackjack (Insurance `I` / No insurance `N`; grayed out if your bankroll can't cover it) |
| Surrender | late surrender: on your first 2 cards (not after a split), once the dealer has checked for blackjack, give up the hand for half your bet back (Surrender `R`; grayed out otherwise) |

## The bots

| Bot | Plays | Bets | Edge* |
| --- | --- | --- | --- |
| **Mimic** | like the dealer: hits below 17, stands on 17+, never splits or doubles | always $10 | −5.7% |
| **Basic** | the basic strategy chart (below) | always $10 | +0.04% |
| **Hi-Lo** | the same chart, plus the Illustrious 18 (listed below the chart): 17 count-based plays, e.g. stands on 16 vs 10 at true count ≥ 0, doubles 10 vs 10 at ≥ +4, hits 12 vs 4 below 0, and takes insurance at ≥ +3 | 1 unit ($10) at true count +1 or less, then 2 units per point of true count over +1 (2 at TC +2, 4 at +3, 6 at +4), up to 12 units or the table max (5 units, $50, from TC +3.5) | +0.68% |
| **KO** | the same chart, no count-based changes (K-O Rookie) | 1 unit ($10) below the key count, 5 units ($50) at or above it | +0.67% |

\*Edge = money won or lost ÷ money bet, from 1,000,000 simulated rounds per bot on 6 decks
(`python simulate.py --rounds 1000000`). Positive means the bot beats the house. Short games are
mostly luck: +0.68% is about 11 cents a round at Hi-Lo's $16.08 average bet.

**Basic strategy chart** (dealer's up card in brackets):

- **Hard totals:** 17+ stand · 16 surrender [9, 10, A] · 15 surrender [10] · 13–16 otherwise stand [2–6],
  hit [7–A] · 12 stand [4–6], otherwise hit · 11 double [2–10] · 10 double [2–9] · 9 double [3–6] · 8 or less hit
- **Soft totals:** 19+ stand · soft 18 (A,7) double [3–6], stand [2, 7, 8], hit [9, 10, A] ·
  soft 17 (A,6) double [3–6] · soft 15–16 (A,4–A,5) double [4–6] · soft 13–14 (A,2–A,3) double [5–6] ·
  otherwise hit
- **Pairs:** always split A,A and 8,8 · never split 10,10 or 5,5 · 2,2 / 3,3 / 7,7 split [2–7] ·
  6,6 split [2–6] · 9,9 split [2–6, 8, 9] · 4,4 split [5, 6]
- If a double, split or surrender isn't allowed (more than 2 cards, a split hand, or not enough bankroll),
  the bot hits (soft 18 stands) or plays the hand's total instead.

**Hi-Lo deviations** (BJ-45, BJ-66): the "Illustrious 18" index plays from Don Schlesinger, *Blackjack
Attack: Playing the Pros' Way*, 3rd ed. (RGE Publishing, 2005), ch. 5, for multiple decks with the dealer
standing on soft 17. "TC" is the true count:

| Play | Hands (index) |
| --- | --- |
| Stand at TC ≥ index (chart: hit) | 16 vs 10 (0), 12 vs 3 (+2), 12 vs 2 (+3), 15 vs 10 (+4), 16 vs 9 (+5) |
| Split 10,10 at TC ≥ index (chart: stand) | vs 6 (+4), vs 5 (+5) |
| Double at TC ≥ index (chart: hit) | 11 vs A (+1), 9 vs 2 (+1), 9 vs 7 (+3), 10 vs 10 (+4), 10 vs A (+4) |
| Hit at TC < index (chart: stand) | 12 vs 4 (0), 12 vs 6 (−1), 13 vs 2 (−1), 12 vs 5 (−2), 13 vs 3 (−2) |
| Insurance at TC ≥ index (BJ-68; basic strategy: never) | dealer Ace (+3) |

A double it can't make (3+ cards, or no bankroll for it) stays a hit, and a split it can't afford stays
a stand. The table is `HI_LO_DEVIATIONS` in `blackjack/players/strategy_chart.py`.

**Hi-Lo surrender deviations** (BJ-70): the "Fab 4", from the same book (ch. 5, multiple decks, dealer
stands on soft 17, late surrender). Hi-Lo checks these first on a hand that can surrender, and a surrender
beats the plays above (16 vs 10 surrenders rather than standing at TC ≥ 0):

| Hand | Surrender at TC ≥ | Chart |
| --- | --- | --- |
| 14 vs 10 | +3 | hit |
| 15 vs 10 | 0 (plays on, a hit, below 0) | surrender |
| 15 vs 9 | +2 | hit |
| 15 vs A | +1 | hit |

The table is `HI_LO_SURRENDER` in `blackjack/players/strategy_chart.py`.

**Hi-Lo counting:** 2–6 count +1, 7–9 count 0, 10s and aces count −1. The running count adds these
up for every card shown since the last shuffle; the dealer's face-down card only counts once it's
flipped. The **true count** is the running count ÷ decks left in the shoe. A high true count means
the shoe has lots of 10s and aces left, which favors the player, so Hi-Lo bets more.

**KO counting** (Knock-Out, from Olaf Vancura and Ken Fuchs, *Knock-Out Blackjack*, Huntington Press,
1998): 2–7 count +1, 8–9 count 0, 10s and aces count −1. Only the 7 differs from Hi-Lo, which makes
the count *unbalanced*: a full deck adds up to +4, not 0. So there's no true count. The running count
starts at **4 − 4 × decks** (0 for 1 deck, −4 for 2, −20 for 6, −28 for 8; p. 63) and is used as is.
The KO bot plays *K-O Rookie*: basic strategy, and it jumps its bet once the running count reaches the
**key count**, the point where the player first has the edge (pp. 76–78):

| Decks | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Starting count | 0 | −4 | −8 | −12 | −16 | −20 | −24 | −28 |
| Key count (bet trigger) | +2 | **+1** | 0† | −1 | −2† | −4 | −5† | −6 |

The 2-deck key count is stated in the book itself (p. 77, from the publisher's free sample). The 1, 4, 6
and 8-deck values are the book's Rookie table (pp. 73–75, not in the sample) as published by
[BonusInsider](https://www.bonusinsider.com/blackjack/the-knock-out-card-counting-system/),
[blackjackcounter.app](https://blackjackcounter.app/systems/ko) and the
[blackjackinfo.com forum](https://www.blackjackinfo.com/community/threads/ko-system-question.10826/).
†The book gives no value for 3, 5 or 7 decks: these are halfway between their neighbors, rounded toward
the higher count. The jump to 5 units follows the book's "1-5 in shoe games" spread (p. 76).

How each of these changes moved the bots' results (the steeper ramp, the extra deviations, soft doubles,
insurance) is in [docs/simulation-results.md](docs/simulation-results.md).

## Simulate the bots

Bots-only rounds with no drawing, to measure each bot's edge.

**In the game:** click **Simulation mode** on the setup screen, pick 10,000 to 100,000 rounds per
bot, and press **Run**. Every bot plays alone on the same shoes, with the decks picked on setup,
and the table shows each bot's **$ per 100 hands** (green if it wins money, red if it loses) with
its edge, average bet, rounds, hands (a split makes one round two hands, so bots that split show a few
hundred more hands than rounds) and W / L / P. 10,000 rounds per bot takes a few seconds; the window
keeps responding while it runs. At 10,000 rounds the ± ranges are wide (around ±$20 to ±$55 per
100 hands), so Hi-Lo and KO can land below Basic on a given run; 100,000 rounds shows the counting
edge much more reliably.

Two more pickers set the stakes:

- **Starting bankroll:** $100, $1,000, $10,000 or Unlimited (the default). The **bet unit** (the table
  minimum) is 1% of the bankroll: $1, $10 or $100, so every bankroll is 100 units and the bots bet
  in proportion (Unlimited keeps the game's $10). A bot that can't cover the unit stops there, and
  the **Bankroll** column shows what it ended with or "Broke" (its other numbers
  cover only the rounds it played). Unlimited is the one that measures the edge, since nobody goes
  broke partway through; the column then reads **Net won** and shows what each bot would have made
  (green) or lost (red).
- **Table max:** $50 (the game's), $100, $1,000 or $10,000. The line under the pickers shows the
  spread it allows, e.g. "Bets $100 to $1,000: 1 to 10 units". The max matters when it squeezes
  the spread: with a $10,000 bankroll ($100 unit) a $50 or $100 max means everyone flat-bets $100,
  so KO plays exactly like Basic and Hi-Lo keeps only its play changes (measured in
  [docs/simulation-results.md](docs/simulation-results.md#table-max)). Hi-Lo's ramp stops at 12 units (a true count of +7),
  and KO's jump is 5 units, so any max of 12+ units plays the same. A 100-unit bankroll is
  thin for those jumps: a counter can still go broke on a bad run.

After a run, **Chart** (or `G`) swaps the table for the expected vs actual chart: each bot's net $
round by round (solid) against its expected net $ (dashed, the running total of bet × edge). Over
more rounds the solid lines close in on the dashed ones. Mimic gets there fastest because its
expected loss is large; the counters' small edge needs 100,000 rounds to stand out from the swings.
**Table** (or `G`) goes back.

## Watching the bots decide

The bot view (`V`, on to start; `L` shows the plain bot log in its place) is drawn only from the
bots' decision records, so it shows exactly what each bot looked at:

- **Mimic:** its one rule, "total < 17 -> hit", and this hand's total against it (`15 < 17 -> HIT`).
- **Basic, Hi-Lo, KO:** seven rows of the strategy chart around the hand, every dealer up card across,
  the cell it looked up outlined. Above the grid, `pairs -> soft -> hard` shows which tables it
  checked: the one it used in gold, a pair it didn't split crossed out.
- **Hi-Lo deviations:** when the count overrides the chart, the chart's cell is crossed out and the
  line reads e.g. `chart says HIT, TC +3.0 -> STAND`. On other hands the note says whether this hand
  has a deviation and at what count.
- **Between rounds** (betting screen, top right): Mimic and Basic `flat bet $10`; Hi-Lo
  `RC +18 ÷ 6.0 decks = TC +3.0` and `-> 4 units = $40` over its bet ramp (one box per unit up to the
  table max: 5 at $50, labeled with the true count that starts it: ≤1, 2, 2.5, 3, 3.5+), with a marker at
  the true count; KO `KO RC -2 ≥ key -4: big bet`. These show
  before you lock in, like the edge panel, and hide with the count since they'd give it away.

**Step mode** (`F3`) is for reading along, e.g. in a demo: the bots' turn waits for `Space` before each
move. Dealing and the dealer still play on their own. `F3` again lets the bots play on.

## Edge and EV

The edge panel and the dashed chart lines keep skill apart from luck. The **shoe edge** is a
basic-strategy player's estimated edge on the next round:

    edge = -0.3% + 0.5% × true count

measured on this game's rules (4,000,000 flat-bet rounds, 6 decks: -0.29% ± 0.22 at true count 0,
about +0.5% for each +1 of true count, the usual Hi-Lo rule of thumb). Each seat's **expected value**
for a round is its bet × (shoe edge + its play edge). The play edge is 0 for basic strategy (Basic,
Hi-Lo, KO, and you: you're measured against perfect basic play) and -5.5% for Mimic, whose
dealer-style play loses 5.67% to basic strategy's 0.18% over 1,000,000 rounds.

Flat bettors' expected $ barely moves. Hi-Lo and KO bet more when the count is high, so theirs jumps
exactly when the edge is on their side. That is the whole of card counting. On the summary chart the
gap between a seat's solid and dashed line is luck; where the dashed line heads is skill. Turn the edge
on with `E`; it hides with the count (`C`, or a count quiz round), since it would give the count away.

**From the command line:**

```bash
python simulate.py                              # 100,000 rounds per bot, 6 decks, seed 1
python simulate.py --rounds 1000000             # the run the edges above come from (~1.5 min per bot)
python simulate.py --bots basic hilo --decks 1  # pick bots (mimic, basic, hilo, ko) and decks (1-8)
python simulate.py --bankroll 10000 --max-bet 1000  # a real bankroll ($100 unit) and table max
```

Each bot plays alone, with an unlimited bankroll unless `--bankroll` is given; the same seed gives the same shoes. The table shows
$ per 100 hands and $ per 100 rounds (a round can be more than one hand after a split). Results show
a 95% range: if two bots' ranges overlap, run more rounds before calling one better.

Counting works best with fewer decks, because each card moves the true count more; Hi-Lo's edge by
number of decks is in [docs/simulation-results.md](docs/simulation-results.md#number-of-decks).

## Tests

```bash
python -m unittest          # every test
python -m unittest -v       # with each test's name
```

No extra install: the tests use Python's built-in `unittest`, and the pygame tests run without
opening a window.

- `tests/test_logic.py`: the game rules without pygame (ace math, payouts, dealer rules, the
  count, the bet ramp, the chart, reshuffles, splits). Notes: `docs/logic-tests.md`
- `tests/test_ui_checklist.py`: the screens, driven like a player (bad bets, spam-clicking,
  disabled buttons, the count panel vs counting by hand, 60 rounds, going broke, a missing or
  broken `scores.json`). Notes: `docs/ui-tests.md`
- `tests/test_count_quiz.py` and `tests/test_ui_count_quiz.py`: the count trainer quiz (which rounds
  ask, reading `+3` / `-2`, accuracy), and the mode on screen (off by default, count hidden, no moving on until you
  answer, accuracy on the summary)

## Project layout

```
main.py                 starts the game (--terminal for the text version)
simulate.py             bots-only simulation: each bot's edge
assets/cards/           card images (52 faces + 1 back)
docs/                   test notes, simulation results and the demo script
blackjack/
  constants.py          table rules and shared names (bet limits, payouts, count values, ...)
  cards/                Card, Hand (totals, soft aces, blackjack, split), Shoe (cut card, reshuffle)
  counting/counter.py   Hi-Lo running and true count, shared by the table
  game/                 Table (one round, one step at a time), Dealer, betting and payouts,
                        seating, simulation, scores.json, the count quiz
  players/              Player, the Bot base class, the four bots, the strategy chart
  ui/                   everything pygame
    app.py              the App and main loop: hands events / update / draw to the current screen
    states.py           the game states, which screen each table phase shows, allowed moves
    screens/            one file per screen (BJ-71), so screens can be worked on separately:
      base.py           Screen (enter / handle_event / update / draw; app.change_state to move on)
                        and TimedScreen (automatic states, one table step per delay)
      setup.py, betting.py, round.py (dealing, insurance, your turn, bots, dealer), results.py,
      summary.py, bot_info.py, settings.py, simulation.py
    widgets.py          Button, TextBox
    draw.py             drawing helpers (text, shapes, cards)
    table_view.py       the table during a round; count_panel.py, edge_panel.py, ev_chart.py,
                        decision_log.py, decision_view.py, bot_pages.py, toolbar.py, panel.py
    settings.py         sizes, colors, delays
    terminal.py         the text version
tests/                  unittest tests, one file per area
```
``` mermaid
%% Generated by https://gitdiagram.com/jhamling/cs-2110-blackjack-project
flowchart TD

subgraph group_experience["Game experience"]
  node_app["Game app<br/>[app.py]"]
  node_terminal["Terminal mode<br/>[terminal.py]"]
  node_screens["Game screens"]
end

subgraph group_tableplay["Table gameplay"]
  node_table["Round table<br/>[table.py]"]
  node_shoe["Card shoe<br/>[shoe.py]"]
  node_hand["Player hands<br/>[hand.py]"]
  node_dealer["Dealer play<br/>[dealer.py]"]
  node_betting["Betting and settlement<br/>[betting.py]"]
  node_scores[("Session scores<br/>[scores.py]")]
end

subgraph group_players["Players and strategy"]
  node_roster["Bot roster<br/>[roster.py]"]
  node_mimic["Mimic bot<br/>[mimic_bot.py]"]
  node_basic["Basic strategy bot"]
  node_hilo["Hi-Lo bot<br/>[hilo_bot.py]"]
  node_ko_bot["KO bot<br/>[ko_bot.py]"]
  node_chart["Strategy charts<br/>[strategy_chart.py]"]
end

subgraph group_training["Training and analysis"]
  node_counter["Hi-Lo counter<br/>[counter.py]"]
  node_ko_count["KO count rules<br/>[ko.py]"]
  node_quiz["Count trainer<br/>[count_quiz.py]"]
  node_simulation["Bot simulation<br/>[simulation.py]"]
  node_bot_info["Bot information<br/>[bot_info.py]"]
  node_edge_panel["Edge display<br/>[edge_panel.py]"]
  node_ev_chart["EV chart<br/>[ev_chart.py]"]
end

subgraph group_presentation["Interface presentation"]
  node_count_panel["Count panel<br/>[count_panel.py]"]
  node_decision_view["Bot decision view<br/>[decision_view.py]"]
  node_decision_log["Bot decision log<br/>[decision_log.py]"]
  node_table_view["Table rendering<br/>[table_view.py]"]
  node_draw["Drawing utilities<br/>[draw.py]"]
  node_settings["Display settings<br/>[settings.py]"]
end

node_player(("Player"))

node_player -->|"plays through"| node_app
node_player -->|"plays through"| node_terminal
node_app -->|"uses"| node_table
node_app -->|"uses"| node_quiz
node_app -->|"selects"| node_screens
node_table -->|"deals from"| node_shoe
node_table -->|"updates"| node_counter
node_table -->|"delegates play"| node_dealer
node_table -->|"uses rules"| node_betting
node_table -->|"deals cards"| node_hand
node_table -.->|"seats bots"| node_roster
node_roster -->|"registers"| node_mimic
node_roster -->|"registers"| node_basic
node_roster -->|"registers"| node_hilo
node_roster -->|"registers"| node_ko_bot
node_basic -->|"looks up"| node_chart
node_hilo -->|"extends"| node_basic
node_hilo -->|"uses deviations"| node_chart
node_ko_bot -->|"uses strategy"| node_basic
node_ko_bot -->|"uses count"| node_ko_count
node_counter -->|"supplies tally"| node_ko_count
node_app -.->|"shows count"| node_count_panel
node_app -.->|"shows decisions"| node_decision_view
node_app -.->|"shows log"| node_decision_log
node_app -.->|"shows edge"| node_edge_panel
node_app -.->|"opens"| node_bot_info
node_app -.->|"starts"| node_simulation
node_simulation -->|"runs rounds"| node_table
node_simulation -->|"uses bots"| node_roster
node_app -.->|"offers chart"| node_ev_chart
node_app -.->|"shows saved scores"| node_scores
node_app -.->|"renders table"| node_table_view
node_table_view -->|"draws with"| node_draw
node_count_panel -->|"draws with"| node_draw
node_decision_view -->|"draws with"| node_draw
node_decision_log -->|"draws with"| node_draw
node_edge_panel -->|"draws with"| node_draw
node_ev_chart -->|"draws with"| node_draw
node_draw -->|"reads layout"| node_settings

click node_app "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/ui/app.py"
click node_terminal "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/ui/terminal.py"
click node_screens "https://github.com/jhamling/cs-2110-blackjack-project/tree/main/blackjack/ui/screens"
click node_table "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/game/table.py"
click node_shoe "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/cards/shoe.py"
click node_hand "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/cards/hand.py"
click node_dealer "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/game/dealer.py"
click node_betting "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/game/betting.py"
click node_scores "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/game/scores.py"
click node_roster "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/players/roster.py"
click node_mimic "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/players/mimic_bot.py"
click node_basic "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/players/basic_strategy_bot.py"
click node_hilo "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/players/hilo_bot.py"
click node_ko_bot "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/players/ko_bot.py"
click node_chart "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/players/strategy_chart.py"
click node_counter "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/counting/counter.py"
click node_ko_count "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/counting/ko.py"
click node_quiz "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/game/count_quiz.py"
click node_simulation "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/game/simulation.py"
click node_bot_info "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/ui/screens/bot_info.py"
click node_edge_panel "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/ui/edge_panel.py"
click node_ev_chart "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/ui/ev_chart.py"
click node_count_panel "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/ui/count_panel.py"
click node_decision_view "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/ui/decision_view.py"
click node_decision_log "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/ui/decision_log.py"
click node_table_view "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/ui/table_view.py"
click node_draw "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/ui/draw.py"
click node_settings "https://github.com/jhamling/cs-2110-blackjack-project/blob/main/blackjack/ui/settings.py"

classDef toneNeutral fill:#f8fafc,stroke:#334155,stroke-width:1.5px,color:#0f172a
classDef toneBlue fill:#dbeafe,stroke:#2563eb,stroke-width:1.5px,color:#172554
classDef toneAmber fill:#fef3c7,stroke:#d97706,stroke-width:1.5px,color:#78350f
classDef toneMint fill:#dcfce7,stroke:#16a34a,stroke-width:1.5px,color:#14532d
classDef toneRose fill:#ffe4e6,stroke:#e11d48,stroke-width:1.5px,color:#881337
classDef toneIndigo fill:#e0e7ff,stroke:#4f46e5,stroke-width:1.5px,color:#312e81
classDef toneTeal fill:#ccfbf1,stroke:#0f766e,stroke-width:1.5px,color:#134e4a
class node_app,node_terminal,node_screens toneBlue
class node_table,node_shoe,node_hand,node_dealer,node_betting,node_scores toneAmber
class node_roster,node_mimic,node_basic,node_hilo,node_ko_bot,node_chart toneMint
class node_counter,node_ko_count,node_quiz,node_simulation,node_bot_info,node_edge_panel,node_ev_chart toneRose
class node_count_panel,node_decision_view,node_decision_log,node_table_view,node_draw,node_settings,node_player toneIndigo

The game logic (`cards`, `counting`, `game`, `players`) never imports pygame, so it can be tested and
simulated on its own.
```

## Authors

- Jacob Hamling
- Caden Bouwkamp

## Credits

https://store.godotengine.org/asset/chequered-ink/card-games-graphics-pack/
