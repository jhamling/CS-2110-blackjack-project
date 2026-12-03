# Simulation results

Measured bot results for the report (BJ-40). The README's bot table has each bot's current edge; this
page keeps how each change got there.

All runs use `simulate.py`: each bot plays alone on the same shoes (the same seed gives the same
cards), with an unlimited bankroll unless stated. **Edge** = money won or lost ÷ money bet. Each result
has a 95% range (±): if two results' ranges overlap, the difference may be luck. $ per 100 rounds is
often the fairer comparison, since a bigger bet spread or insurance changes the money bet.

## Changes, before and after

### Steeper Hi-Lo ramp (BJ-65)

The old ramp bet 1 unit per point of true count (TC +3 → 3 units, the
$50 max at TC +5); the new one bets 2 × (TC − 1) units (TC +3 → 4 units, $50 from TC +3.5, 12 units at
TC +7 when the max allows). The ramp's numbers are `RAMP_START_TC`, `RAMP_UNITS_PER_TC` and
`RAMP_MAX_UNITS` in `blackjack/constants.py`. Most of the edge is at the rare high counts, so betting more
there earns more, but the swings grow with it: compare the ± and the $ per 100 rounds, not just the edge.
Hi-Lo only, 1,000,000 rounds, seed 1, unlimited bankroll (`python simulate.py --rounds 1000000 --bots hilo`,
plus `--decks 1` and `--max-bet 120`):

| Decks · table max | Old ramp: edge | $ per 100 rounds | Avg bet | New ramp: edge | $ per 100 rounds | Avg bet |
| --- | --- | --- | --- | --- | --- | --- |
| 6 · $50 (the game's) | +0.41% ± 0.24% | +$5.99 ± $3.41 | $14.48 | **+0.49% ± 0.25%** | **+$7.60 ± $3.88** | $15.58 |
| 1 · $50 | +1.31% ± 0.25% | +$23.49 ± $4.52 | $17.97 | **+1.35% ± 0.26%** | **+$25.97 ± $4.96** | $19.29 |
| 6 · $120 (12 units) | +0.47% ± 0.25% | +$7.02 ± $3.67 | $14.81 | **+0.71% ± 0.30%** | **+$12.29 ± $5.11** | $17.31 |
| 1 · $120 (12 units) | +1.62% ± 0.29% | +$32.88 ± $5.85 | $20.25 | **+1.92% ± 0.32%** | **+$49.06 ± $8.17** | $25.61 |

At the game's $50 max the ramp can only reach 5 units, just sooner, so the gain is small (+0.08% on 6
decks, inside the ± range). With room for the full 12 units it is +0.24% on 6 decks and +0.30% on 1 deck,
and the $ won per 100 rounds goes up 75% and 49%. The ± on $ per 100 rounds widens by 39% on both: the
bigger bets at high counts make the results swing more. Mimic (−5.67%) and Basic (−0.11% at the time) don't change.

### More deviations (BJ-66)

Going from the 4 BJ-45 deviations to the 17 in the README, with the BJ-65 ramp
(Hi-Lo only, 1,000,000 rounds, seed 1, unlimited bankroll):

| Decks · table max | 4 deviations: edge | $ per 100 rounds | 17 deviations: edge | $ per 100 rounds |
| --- | --- | --- | --- | --- |
| 6 · $50 (the game's) | +0.49% ± 0.25% | +$7.60 ± $3.88 | **+0.50% ± 0.25%** | **+$7.78 ± $3.94** |
| 1 · $50 | +1.35% ± 0.26% | +$25.97 ± $4.96 | **+1.48% ± 0.26%** | **+$28.87 ± $5.06** |
| 6 · $120 (12 units) | +0.71% ± 0.30% | +$12.29 ± $5.11 | **+0.72% ± 0.30%** | **+$12.63 ± $5.20** |
| 1 · $120 (12 units) | +1.92% ± 0.32% | +$49.06 ± $8.17 | **+2.09% ± 0.32%** | **+$54.37 ± $8.35** |

The gain is +0.13% to +0.17% on 1 deck but only +0.01% on 6 decks, far inside the ± range. On 6 decks
the true count rarely gets far enough from 0 to reach most of the new indexes. The four BJ-45 plays
were already the ones that come up most (16 vs 10 at 0 above all).

### Soft doubles (BJ-67)

The chart used to hit or stand every soft hand; now it doubles A,2–A,7 (see the chart in the README).
Every bot that plays the chart gains (1,000,000 rounds, seed 1, unlimited bankroll, $50 max):

| Bot · decks | No soft doubles: edge | $ per 100 rounds | Soft doubles: edge | $ per 100 rounds |
| --- | --- | --- | --- | --- |
| Basic · 6 | −0.11% ± 0.20% | −$1.18 | **+0.04% ± 0.20%** | **+$0.44 ± $2.27** |
| Basic · 1 | +0.12% ± 0.20% | +$1.34 ± $2.20 | **+0.25% ± 0.20%** | **+$2.80 ± $2.25** |
| Hi-Lo · 6 | +0.50% ± 0.25% | +$7.78 ± $3.94 | **+0.66% ± 0.25%** | **+$10.54 ± $4.02** |
| Hi-Lo · 1 | +1.48% ± 0.26% | +$28.87 ± $5.06 | **+1.63% ± 0.26%** | **+$32.29 ± $5.16** |
| KO · 6 | +0.48% ± 0.26% | +$10.14 | **+0.67% ± 0.26%** | **+$14.52 ± $5.69** |

That is +0.13% to +0.19%, the size the issue expected. Each change is under the ± range by itself, but every
row moves the same way. The average bet rises a little (Basic $11.34 on 6 decks) because the bots double
more often. Mimic never doubles, so it doesn't change.

### Insurance (BJ-68)

Hi-Lo insures at true count +3 or more; Mimic, Basic and KO never do, so their
results don't change. Hi-Lo only, 1,000,000 rounds, seed 1, unlimited bankroll. The edge now counts the
insurance stake as money bet, so $ per 100 rounds is the fairer comparison:

| Decks · table max | No insurance: edge | $ per 100 rounds | Insurance: edge | $ per 100 rounds |
| --- | --- | --- | --- | --- |
| 6 · $50 (the game's) | +0.66% ± 0.25% | +$10.54 ± $4.02 | **+0.68% ± 0.25%** | **+$10.90 ± $4.01** |
| 1 · $50 | +1.63% ± 0.26% | +$32.29 ± $5.16 | **+1.77% ± 0.26%** | **+$35.47 ± $5.15** |
| 6 · $120 (12 units) | +0.89% ± 0.30% | +$15.79 ± $5.31 | **+0.93% ± 0.29%** | **+$16.62 ± $5.29** |

On 6 decks the true count rarely reaches +3 when the dealer shows an Ace, so the gain is small (+$0.36 to
+$0.83 per 100 rounds); on 1 deck it is +$3.18. Both are inside the ± range.

## Table max

With a $10,000 bankroll ($100 unit), a $50 or $100 max means everyone flat-bets $100, so KO plays
exactly like Basic and Hi-Lo keeps only its play changes. 100,000 rounds, 6 decks, unlimited bankroll,
seed 1: Basic +0.22%, Hi-Lo +0.42%, KO +0.22%. With a $1,000 max, Hi-Lo reaches +0.80% and KO +0.81%.

## Number of decks

Hi-Lo's edge by number of decks (300,000 rounds each, $50 max): **+1.19%** on 1 deck, +0.90% on 2,
+0.80% on 6, +0.30% on 8. Counting works best with fewer decks, because each card moves the true
count more. Mimic and Basic ignore the count, so the number of decks doesn't change their edge.
