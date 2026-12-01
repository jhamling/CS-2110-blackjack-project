# CS-2110-blackjack-project

Blackjack with card-counting bots. Terminal version for now, pygame screens coming.

## Run it

From the repo root (needs Python 3.10+):

```bash
pip install -r requirements.txt   # pygame 2.6.1
python main.py              # pygame, opens fullscreen: F11 for a resizable window, Esc to quit
python main.py --terminal   # terminal version
```

Everyone starts with $1,000. Pygame controls (keyboard for now; buttons come with BJ-24 to BJ-27):

| Screen | Keys |
| --- | --- |
| Setup | `1` `2` `3` toggle Mimic / Basic / Hi-Lo · `↑` `↓` decks (1–8) · `Enter` start · **How the bots work** button or `I` |
| How the bots work | each bot's play, betting, card counting and simulated edge · **Back** button or `Backspace` |
| Betting | `↑` `↓` bet ±$10 · `Enter` deal · `X` cash out |
| Your turn | `H` hit · `S` stand · `D` double down · `P` split |
| Results | **Next round** button or `Enter` · **Cash out** button or `X` (broke: game over → summary) |
| Summary | seats ranked by final bankroll, W/L/P, net $, bankroll chart · **New game** or `Enter` · **Quit** or `Esc` |

Deals, bot moves and the dealer play themselves, one step at a time (0.5–0.8 s each); `F2` or the
**Speed** button (bottom right) switches between normal and fast. The last 6 bot decisions and
their reasons show top right, e.g. "Basic: hard 16 vs 10 -> hit". The count panel (top left, betting and table
screens) shows the running count, true count, decks left and how close the cut card is, updating
card by card; `C` hides it to practice counting yourself, and shows it again. `F11` switches
between fullscreen and a window, `Esc` quits.

Every finished session is saved to `scores.json` (repo root, not committed), and the summary shows
your best finish across saved games. A missing or damaged file is ignored and the game starts fresh;
if saving fails, the summary says so and the game carries on.

Terminal version: pick the bots (`mimic`, `basic`, `hilo`, any 0–3, or `all`) and decks, then type a
bet and `h` / `s` / `d` / `p`; `q` at the bet prompt quits and shows the session summary.

## Simulate the bots

Bots-only rounds, no drawing, to measure each bot's edge:

```bash
python simulate.py                              # 100,000 rounds per bot, 6 decks, seed 1
python simulate.py --rounds 500000 --seed 7     # longer run, different shoes
python simulate.py --bots basic hilo --decks 1  # pick bots (mimic, basic, hilo) and decks (1-8)
```

Each bot plays alone with unlimited bankroll on a shoe seeded the same way. Edge is net ÷ money
wagered, shown with a 95% confidence range; if two bots' ranges overlap, run more rounds.

### Results so far (Nov 18, seed 1, no double down)

| Rounds per bot | Decks | Mimic | Basic | Hi-Lo |
| --- | --- | --- | --- | --- |
| 5,000 | 1 | not run | −4.05% ± 2.73% | −4.75% ± 3.86% |
| 20,000 | 6 | −5.84% ± 1.36% | −1.89% ± 1.37% | −2.01% ± 1.71% |
| 100,000 | 6 | −5.56% ± 0.61% | −1.50% ± 0.61% | −1.16% ± 0.76% |

Edge is % of money wagered. Short runs swing a lot: the ranges shrink as rounds go up, and only
the 100,000-round run separates Mimic (about −5.5%) from the chart bots (about −1.5%).

Hi-Lo isn't clearly ahead of Basic yet. The two play identical hands (same chart, same seed), so
the gap comes only from bet size, and their ranges still overlap at 100,000 rounds. Measured by
true count, the game only favors the player at TC +2 and up (about 15% of rounds); everything
below that loses about 2% of each 1-unit bet. Ideas to try later: double down (BJ-44), a steeper
bet ramp, sitting out negative counts, and play deviations (BJ-45).

### With double down (BJ-44, Nov 18)

Double on the first 2 cards (split hands too): 11 vs 2–10, 10 vs 2–9, 9 vs 3–6.

| Rounds per bot | Decks | Seed | Mimic | Basic | Hi-Lo |
| --- | --- | --- | --- | --- | --- |
| 100,000 | 6 | 1 | −5.56% ± 0.61% | +0.22% ± 0.63% | +0.45% ± 0.78% |
| 300,000 | 6 | 2 | not run | −0.31% ± 0.36% | not run |
| 300,000 | 6 | 3 | not run | −0.18% ± 0.36% | not run |

Double down moved both chart bots up by about 1.2–1.3% (Mimic never doubles, so it didn't change).
Basic is now about −0.2% to −0.3%, close to the usual figure for these rules. The +0.22% at
seed 1 is a lucky 100,000 rounds: the longer runs on other seeds land just below zero. Hi-Lo
still plays the same hands as Basic and only bets more on high counts, so it should now sit just
above break-even, but the ranges still overlap; next up are a steeper ramp and sitting out
negative counts.

### Full comparison (Nov 18, seed 1, with double down)

**1,000,000 rounds per bot, 6 decks**

| Bot | Edge (% of wagered) | $ per 100 rounds | Avg bet |
| --- | --- | --- | --- |
| Mimic | −5.67% ± 0.19% | −$56.73 ± 1.92 | $10.00 |
| Basic | −0.11% ± 0.20% | −$1.18 ± 2.22 | $11.15 |
| Hi-Lo | +0.39% ± 0.25% | +$5.82 ± 3.61 | $14.75 |

At a million rounds the ranges finally separate: Basic tops out at +0.09% and Hi-Lo's lowest is
+0.14%, so counting measurably beats Basic Strategy, and Hi-Lo's whole range is above zero.
Basic and Hi-Lo played the exact same 1,028,513 hands with identical wins, losses and pushes, so
the whole gain comes from Hi-Lo betting more on high counts. Basic is about break-even; Mimic
loses about 5.7%.

**300,000 rounds per bot, by number of decks**

| Decks | Mimic | Basic | Hi-Lo | Hi-Lo avg bet |
| --- | --- | --- | --- | --- |
| 1 | −5.75% ± 0.35% | −0.01% ± 0.36% | +0.79% ± 0.50% | $19.55 |
| 2 | −5.61% ± 0.35% | −0.02% ± 0.36% | +0.70% ± 0.48% | $17.39 |
| 6 | −5.53% ± 0.35% | +0.10% ± 0.36% | +0.59% ± 0.45% | $14.78 |
| 8 | −5.70% ± 0.35% | −0.03% ± 0.36% | +0.24% ± 0.43% | $13.92 |

Counting is strongest with fewer decks: each card moves the true count more in a small shoe, so
high counts come up more often and Hi-Lo bets bigger on them. Within one deck count the ranges
still overlap, but the trend runs the same way across all four. Mimic and Basic never look at
the count, so their edges don't change with the number of decks.

For a demo: +$5.82 per 100 rounds at a $10 minimum is about 6 cents a round, so Hi-Lo still loses
plenty of short sessions. A 1-deck table roughly doubles its edge, which makes counting easiest
to see.

To repeat these runs:

```bash
python simulate.py --rounds 1000000 --seed 1                          # main comparison (~1.5 min per bot)
python simulate.py --rounds 300000 --seed 1 --decks 1                 # repeat with --decks 2, 6, 8
```

### With Hi-Lo play deviations (BJ-45, Nov 18, seed 1)

Hi-Lo now overrides the chart at four true counts: 16 vs 10 stands at TC ≥ 0, 15 vs 10 at TC ≥ +4,
12 vs 3 at TC ≥ +2, 12 vs 2 at TC ≥ +3. They fire on about 1.6% of its play decisions, mostly
16 vs 10.

| Run | Before (bet ramp only) | With deviations |
| --- | --- | --- |
| 1,000,000 rounds, 6 decks | +0.39% ± 0.25% | +0.46% ± 0.25% |
| 300,000 rounds, 1 deck | +0.79% ± 0.50% | +1.18% ± 0.50% |
| 300,000 rounds, 8 decks | +0.24% ± 0.43% | +0.32% ± 0.43% |

All three moved up, about +0.07% on 6 and 8 decks, which is typical for four deviations; the
bigger 1-deck jump is likely partly luck. Each gain is smaller than its ± range, so no single run
proves it; the evidence is that all three point the same way. Because deviations change some
plays, Hi-Lo and Basic no longer play identical hands.

### Full comparison, current bots (Nov 18, seed 1, double down + Hi-Lo deviations)

**1,000,000 rounds per bot, 6 decks**

| Bot | Edge (% of wagered) | $ per 100 rounds | Avg bet |
| --- | --- | --- | --- |
| Mimic | −5.67% ± 0.19% | −$56.73 ± 1.92 | $10.00 |
| Basic | −0.11% ± 0.20% | −$1.18 ± 2.22 | $11.15 |
| Hi-Lo | +0.46% ± 0.25% | +$6.86 ± 3.63 | $14.76 |

**300,000 rounds per bot, by number of decks**

| Decks | Mimic | Basic | Hi-Lo | Hi-Lo avg bet |
| --- | --- | --- | --- | --- |
| 1 | −5.75% ± 0.35% | −0.01% ± 0.36% | +1.18% ± 0.50% | $19.61 |
| 2 | −5.61% ± 0.35% | −0.02% ± 0.36% | +0.94% ± 0.48% | $17.43 |
| 6 | −5.53% ± 0.35% | +0.10% ± 0.36% | +0.62% ± 0.45% | $14.80 |
| 8 | −5.70% ± 0.35% | −0.03% ± 0.36% | +0.32% ± 0.43% | $13.95 |

Mimic and Basic match the previous full run exactly (same seed, and BJ-45 only changed Hi-Lo).
Over a million rounds, Hi-Lo's range (+0.21% to +0.71%) sits well clear of Basic's (−0.31% to
+0.09%), and it has the best edge in every deck count. On 1 and 2 decks its whole range
is above Basic's too; on 6 and 8 decks the 300,000-round ranges still overlap a little. Its edge
still falls steadily as decks go up, from +1.18% on 1 deck to +0.32% on 8.

## Run the tests

```bash
python -m unittest            # all tests
python -m unittest -v         # with each test's name
python -m unittest tests.test_cards   # one file
```

Uses the built-in `unittest`, nothing to install. Add tests in `tests/test_*.py` instead of commented-out
blocks at the bottom of a file.

`tests/test_logic.py` checks the game rules without pygame (ace math, payouts, dealer rules, Hi-Lo
count, bet ramp, chart, reshuffle, splits), forcing each case with a stacked shoe. The case list, results,
and how the tests were checked against deliberate bugs are in `docs/logic-tests.md` (notes for the report).
`tests/test_ui_checklist.py` drives the pygame screens like a player (bad bets, spam-clicking, disabled
buttons, the count panel vs counting by hand, 60 rounds, going broke, a missing or corrupt scores.json);
notes in `docs/ui-tests.md`.

## Where things are

```
main.py                 starts the game (pygame window; --terminal for the terminal version)
simulate.py             bots-only simulation: each bot's edge over many rounds
assets/cards/           card art: 52 faces (card_<suit>_<1-13>.png) + 1 back, from the Card_Game_GFX pack
blackjack/
  constants.py          every shared number and name (ranks, bet limits, phases, ...)
  cards/
    card.py             Card
    hand.py             Hand: value, soft aces, blackjack/bust, split
    shoe.py             Shoe (deck penetration, reshuffle) and ShoeView (what bots may see)
  game/
    table.py            Table: runs a round one step at a time (table.phase / table.step())
    dealer.py           Dealer: hole card, hits to 17
    betting.py          bet limits, win/loss/push, payouts
    simulation.py       simulate(): runs bot-only rounds and measures the edge
    seating.py          create_table(): seats the player + 0-3 chosen bots (setup screen calls this)
    scores.py           save / load scores.json (session results); starts fresh if the file is missing or broken
  players/
    player.py           Player: bankroll, hands, stats and history
    bot.py              Bot base class: choose_bet / choose_action + decision records
    mimic_bot.py        MimicBot: min bet, hits below 17 like the dealer, never splits
    strategy_chart.py   basic strategy charts (hard / soft / pairs dicts) + lookup()
    basic_strategy_bot.py  BasicStrategyBot: min bet, plays the chart
    hilo_bot.py         HiLoBot: same chart, bets 1-8 units from the true count
    roster.py           BOTS: every bot type by key (mimic, basic, hilo)
  counting/
    counter.py          Hi-Lo Counter shared by the table
  ui/
    terminal.py         terminal game
    app.py              App: resizable window + main loop (events -> update -> draw -> present -> tick);
                        screens draw on a fixed 1280x720 canvas that's scaled to fit the window
    settings.py         canvas size, min window size, title, FPS, step delay, colors, fonts
    states.py           the 9 game states, table phase -> state, allowed transitions
    draw.py             draw_text, draw_card (face up / back), draw_hand (fanned, total + bet);
                        suit symbols ♠♥♦♣ from a font that has them, else S/H/D/C
    widgets.py          Button: click / hover / disabled (more widgets come with BJ-24, BJ-25)
    table_view.py       the round table: dealer panel, seat panels, split hands, result labels
    count_panel.py      running / true count, decks left, shoe bar with the cut card (C hides it)
    decision_log.py     DecisionLog: the last 6 bot decisions (oldest drops off) + its panel
    screens/            one screen per state, each with its own handle_event / update / draw
      base.py           Screen (and TimedScreen for the automatic states)
      setup.py          SETUP: bots + decks
      betting.py        BETTING: pick a bet
      round.py          DEALING, PLAYER_TURN, BOT_TURNS, DEALER_TURN
      results.py        RESULTS: round banner, Next round / Cash out, game over when broke
      summary.py        SUMMARY: seats ranked by bankroll, W/L/P, net $, bankroll-by-round chart;
                        saves the session to scores.json
      bot_info.py       BOT_INFO: how each bot plays and counts, and its edge from simulate.py
tests/                  unittest tests, one file per area
```

Imports always start from the package: `from blackjack.cards.card import Card`. Run things from the repo root
(`python main.py`, `python -m unittest`), not from inside a folder.

## Credits

- Card art (`assets/cards/`): the "Card_Game_GFX" pack (52 faces + `blue_back_intricate`).
  **TODO: add the author, source link and license** before submitting. If any image is missing,
  the game draws that card itself instead.

# Git Crash Course

Run these in Terminal from inside the project folder.

```Bash
cd Documents/repos/CS-2110-blackjack-project
```

Makes sure you always check to see what branch you are in 

## Every time you work

1. `git pull` to get the latest changes
2. `git add .` to add your edits
3. `git commit -m "what you changed"` to save them
4. `git push` to upload

`git status` shows what's changed at any point.

## Branches (copies)

| Command | What it does |
| --- | --- |
| `git checkout -b name` | Create a branch and move to it |
| `git switch main` | Go back to main |
| `git branch` | To see current branches |
| `git switch name` | Switch to desired branch |

Name each branch after its ticket, e.g. `git checkout -b BJ-22`. When you open the PR, a GitHub Action
(`.github/workflows/link-ticket.yml`) finds the "BJ-22 ..." issue and adds `Closes #<issue>` to the
description, so the PR shows up on the ticket and the Project board, and merging it closes the ticket.
If it can't tell which ticket you mean, it leaves a comment on the PR instead.

Every PR (and every push to `main`) also runs all the tests and pyright on GitHub
(`.github/workflows/tests.yml`, Python 3.12). Wait for the green **Tests** check before merging;
a red X links to the failing test.


## Merge conflicts

Open the file, keep the code you want, and delete the `<<<<<<<`, `=======` and `>>>>>>>` lines. Then add, commit and push.

Never use `git push --force` on main.
