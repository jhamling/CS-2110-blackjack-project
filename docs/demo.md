# Demo script (BJ-60)

A 2-minute walkthrough: **Hi-Lo bets big when the count is high → loses this session anyway → thousands
of rounds show it's still the best player at the table.** Short games are luck; the edge only shows up
over many rounds.

## Setup

```bash
python main.py --demo       # seed 2155, 2 decks: the same cards every time
```

The same cards come out only if you make the same moves. Every round: **`Enter`** to deal (the bet box
stays at $10), **`S`** on your hand, **`N`** when insurance is offered. Don't change the bet, hit, or open
Simulation mode before the game. `tests/test_demo.py` plays this exact script, so if the game changes
and a beat below stops happening, that test fails (pick a new `DEMO_SEED` in `blackjack/constants.py`).

Keep **Normal** speed for rounds 1–2 so people can follow; `F2` (Fast) from round 3 on saves time.

## Script

| Time | Do | Show / say |
| --- | --- | --- |
| 0:00 | Setup: type a name; decks already say 2, every bot is on. `Enter` | "Four bots: Mimic plays like the dealer, Basic plays the chart, Hi-Lo and KO count cards." |
| 0:10 | `E` (edge panel). Round 1: `Enter`, `S` | Count panel top left. "Everyone bets $10 at a neutral count; the house has the edge." |
| 0:25 | Round 2, betting screen: **stop before `Enter`** | Bot view (top right): Hi-Lo's ramp, **TC +3.6 → 5 units = $50**. KO's line: its running count passed the key count, so it bets $50 too. Edge panel: the shoe edge is now **+1.49%**, and the counters' Expected $ is 5× Basic's. "The deck is rich in 10s and aces, so the counters bet the max. Basic and Mimic can't tell." |
| 0:40 | `Enter`. Dealer shows an Ace: `N` | Hi-Lo's seat: **insured $25** (it insures at TC +3 or more). The dealer has blackjack: Hi-Lo loses $50 on the hand, wins $50 on insurance, and is still at $110 (its seat reads `insurance +$50`). KO's blackjack pushes; everyone else just loses. |
| 0:55 | `F2`. Rounds 3–4: `Enter`, `S` (and `N` in round 4) | KO's big bets lose twice. **KO goes broke** in round 4. "Right bets, bad cards." |
| 1:10 | Round 5: `Enter`, `S` | Hi-Lo bets $50 at **TC +6**, gets 12 vs 9, hits (the right play) and busts. |
| 1:20 | Round 6: `Enter`, `S`, then `X` (cash out) | Summary: Hi-Lo $45, Basic $65. **Solid line = what happened, dashed = what the bets were expected to make.** Hi-Lo's dashed line goes up while its solid line goes down: the gap is luck, the dashed line is skill. |
| 1:35 | `Enter` (new game) → **Simulation mode**, `→` once (25,000 rounds), `Enter` | About 10 seconds. Every bot plays the same shoes alone. |
| 1:45 | Point at the $ per 100 hands | **Hi-Lo +$57 ± $30, KO +$58 ± $39, Basic +$8 ± $14, Mimic −$54 ± $12.** "The ranges barely touch: over many rounds the counters win." `G` shows the chart: the solid lines follow the dashed ones. |
| 2:00 | Done | Backup: the README's 1,000,000-round edges (Hi-Lo +0.68%, KO +0.67%, Basic +0.04%, Mimic −5.7%). |

## Visuals used, and the ones left out

- **Used:** the count panel, the **bot view** (Hi-Lo's bet ramp between rounds), the **edge panel** (`E`,
  BJ-55/62: the shoe edge and each seat's expected $), the **summary chart** (actual vs expected), and
  **Simulation mode** with its table and chart.
- **Left out** (they slow the story down): the bot log (`L`), step mode (`F3`), the count trainer, the
  bot info pages, Settings, and the terminal version. Mention them in one line if asked.
- The bot view's strategy-chart grid during the bots' turns is worth a pause only if there's time:
  in round 5 it shows Hi-Lo looking up hard 12 vs 9 → hit.

## What each round deals (seed 2155, 2 decks)

| Round | Hi-Lo bet (TC) | What happens | Hi-Lo | Basic | KO |
| --- | --- | --- | --- | --- | --- |
| 1 | $10 (0) | hard 6 → soft 20, wins | $110 | $90 | $90 |
| 2 | $50 (+3.6) | insures $25; dealer blackjack: −$50 hand, +$50 insurance (KO bets $50, blackjack pushes) | $110 | $80 | $90 |
| 3 | $30 (+2.8) | 19 vs dealer 20; KO loses $50 | $80 | $80 | $40 |
| 4 | $40 (+3.5) | insures $20 (dealer has no blackjack), 20 wins; KO loses its last $40 | $100 | $70 | broke |
| 5 | $50 (+6.0) | 12 vs 9, hits and busts | $50 | $70 | |
| 6 | $10 (0) | Hi-Lo and Basic both surrender against a 10 | $45 | $65 | |
