# CS-2110-blackjack-project

Blackjack with card-counting bots. Terminal version for now, pygame screens coming.

## Run it

From the repo root (needs Python 3.8+):

```bash
python main.py
```

Type a bet, then `h` hit, `s` stand, `p` split. `q` at the bet prompt quits and shows the session summary.

## Run the tests

```bash
python -m unittest            # all tests
python -m unittest -v         # with each test's name
python -m unittest tests.test_cards   # one file
```

Uses the built-in `unittest`, nothing to install. Add tests in `tests/test_*.py` instead of commented-out
blocks at the bottom of a file.

## Where things are

```
main.py                 starts the game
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
  players/
    player.py           Player: bankroll, hands, stats and history
    bot.py              Bot base class: choose_bet / choose_action + decision records
    mimic_bot.py        MimicBot: min bet, hits below 17 like the dealer, never splits
    strategy_chart.py   basic strategy charts (hard / soft / pairs dicts) + lookup()
    basic_strategy_bot.py  BasicStrategyBot: min bet, plays the chart
    hilo_bot.py         HiLoBot: same chart, bets 1-8 units from the true count
  counting/
    counter.py          Hi-Lo Counter shared by the table
  ui/
    terminal.py         terminal game (the pygame screens go in ui/ too)
tests/                  unittest tests, one file per area
```

Imports always start from the package: `from blackjack.cards.card import Card`. Run things from the repo root
(`python main.py`, `python -m unittest`), not from inside a folder.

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


## Merge conflicts

Open the file, keep the code you want, and delete the `<<<<<<<`, `=======` and `>>>>>>>` lines. Then add, commit and push.

Never use `git push --force` on main.
