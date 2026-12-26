# TA Report

This page holds the newest TA report. It reads every indicator against its published formula and through the TA Archetype, and it measures how each change to the indicators, their weights or the gate settings would move the automatic trades against the Bollinger bands, across all bots. The ten Department Leads, the TA Archetype's simulated reviewers, then read it in their own voices. It covers the venue export from 12 April to 17 December 2026, the bots' own gate and voting records, and the five-minute candles. Every asset carries a label and is named nowhere. Each new report replaces this page and the TA Report PDF beside the manual PDF.

A distance in band widths is the gap to the band divided by the gap between the two bands. 0 is the band itself, a positive distance is inside the band, and a negative distance is past it. A sale is measured against the upper band and a buy against the lower band, so the two sides read as mirrors.

## What to change

Each figure here comes from replaying the shipped scrum and fold chains over the five-minute candles of all 40 bot markets, one setting changed at a time. The replay takes one read per candle, at its close, from 18 November to 2 December. Two measures are given. "Where the chain fires" is the mean distance over every read at which a chain would release an order. "Anchored" starts at each of the 497 automatic trades the bots' records hold from 18 November to 2 December, 214 sales and 283 buys, and reads the replay's first firing read from there.

1. BB Tolerance set to a quarter of the band width, in place of 1.0% of price, moves the reads where the chains fire 81% closer to the upper band and 69% closer to the lower band. Anchored, the mean sale goes 0.020 band widths further past its band and the mean buy comes 38% closer. In the replay, 4 of 214 sale orders and 8 of 283 buy orders find no firing read.
2. BB Tolerance at 0.5% brings the anchored buy 60% closer and the sale 0.033 band widths further past the band, but in the replay 19 sale orders and 50 buy orders find no firing read.
3. In the replay, no single voter's weight, set to 0 or doubled, moves the mean distance where the chain fires by more than 0.0033 band widths, under 1%, and none moves more than 5 of the 497 anchored orders. The vote deadband changes no decision anywhere from 0.05 to 0.20.

The replay behind these three stands down the Minimum Opposing Trade Distance and the interval. [The replay with a holding](#the-replay-with-a-holding) runs both. In the replay of 3 to 17 December, no change brings the fills of both sides closer to their bands ([the replay of 3 to 17 December](#the-replay-of-3-to-17-december)).

## The replay with a holding

A second replay carries each bot's holding (`src/simulator/holding_replay.py, in replay_bot`). At its first read the holding is worth the bot's Target Balance, one reading per bot from its gate log. The bot's last recorded trade before that read sets the side and the pivot price the Minimum Opposing Trade Distance reads. Each read runs the chain the Target Delta points to, so the interval and the opposing distance hold as they hold live. The replay reads each window in three passes. Stood down reads it as the first replay does. Following the record re-zeroes the holding at each recorded fill. On its own fills re-zeroes it at each fill the replay makes.

Each read judges the vote against the floor a live bot reads on each side, eased by that side's position boost.

Code: `src/simulator/back_test.py, in ta_direction`; `src/trading/vote_floor.py, in side_floors`

Each cell counts the recorded automatic trades the pass fired within one candle of.

| The pass | Sales, 18 November to 2 December | Buys, 18 November to 2 December | Sales, 3 to 17 December | Buys, 3 to 17 December |
| --- | ---: | ---: | ---: | ---: |
| Stood down | 194 of 214 | 194 of 283 | 296 of 316 | 255 of 383 |
| Following the record | 119 of 214 | 96 of 283 | 193 of 316 | 117 of 383 |
| On its own fills | 54 of 214 | 25 of 283 | 90 of 316 | 58 of 383 |

From 18 November to 2 December, the replay on its own fills sold 236 times and bought 275 times. The record holds 214 and 283 automatic trades. Its sales filled a mean 0.147 band widths past the upper band and its buys 0.038 inside the lower band.

Each miss of the stood-down pass has one cause. The replay runs today's chains. The bots ran without zone timing until 27 November and without band pace until 30 November. They ran without New Trading Rule 1 until 3 December and without the continuing trend gate until 9 December.

| Cause of a stood-down miss, 18 November to 2 December | Sales | Buys |
| --- | ---: | ---: |
| A gate added to the code after the trade | 13 | 81 |
| The candle's close outside the band zone | 3 | 5 |
| No candle at the trade's time | 3 | 1 |
| The trade's price in the band zone, the close outside it | 1 | none |
| Zone timing or band pace, which the bots ran | none | 2 |

Following the record, the holds that need a holding cause most misses.

| Cause of a miss following the record, 18 November to 2 December | Sales | Buys |
| --- | ---: | ---: |
| A gate added to the code after the trade | 23 | 67 |
| The recorded trade was smaller than the interval | 23 | 29 |
| The Target Delta under the interval | 15 | 28 |
| Minimum Opposing Trade Distance | 22 | 8 |
| The same side fired earlier | 8 | 29 |
| The Target Delta the other way | 1 | 18 |
| A Fold Tranche buy-back | none | 6 |
| No candle at the trade's time | 3 | 1 |
| Band pace, which the bots ran | none | 1 |

Following the record, these holds stood alone on a read.

| The hold | Scrum, 18 November to 2 December | Fold, 18 November to 2 December | Scrum, 3 to 17 December | Fold, 3 to 17 December |
| --- | ---: | ---: | ---: | ---: |
| Scrumming interval not reached | 12,891 | 17,992 | 10,936 | 17,295 |
| Minimum Opposing Trade Distance | 3,732 | 3,347 | 1,171 | 1,672 |
| New Trading Rule 1, candle colour | 638 | 894 | 624 | 1,030 |
| Band pace | none on this side | 305 | none on this side | 489 |
| Continuing trend | 82 | 33 | 91 | 47 |
| Zone timing, the vote | 58 | 74 | 51 | 116 |
| Band proximity | none | 3 | none | 3 |

ADX trend suppression and the Efficiency Ratio regime held no read alone in any pass of either window. The windows hold 170,570 and 164,272 reads. Following the record, on the scrum side, they refused 7,833 and 3,004 reads from 18 November to 2 December, each on a read another gate also refused.

## The gate twins

Band pace holds a fold while the lower band races, and it holds no scrum. The operator ruled that a scrum at or past the upper band fires at once, however fast the band moves.

Code: `src/trading/gate_chain.py, in build_scrumming_fold_chain`

ADX trend suppression and the Efficiency Ratio regime now stand in both chains, at 30 for ADX and at 0.05 and 0.70 for the ratio on each side. Neither reading has a direction, so each level is its own reflection. Inside the zone the band_zone rule passes both on a fold, as it passes them on a scrum.

Code: `src/trading/gate_chain.py, in ZONE_RELEASED_GATES`

The replay ran each window with the two fold gates and without them, over the same reads. Each cell counts the reads whose decision changed, sales then buys.

| The change | Stood down, 18 November to 2 December | On its own fills, 18 November to 2 December | Stood down, 3 to 17 December | On its own fills, 3 to 17 December |
| --- | ---: | ---: | ---: | ---: |
| Without the two fold gates | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Every gate in reverse order, the null change | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| The two fold gates, no release rule passing them | 0 / 28,945 | 232 / 390 | 0 / 26,970 | 300 / 582 |
| Band pace on the scrum side | 3,502 / 0 | 282 / 158 | 3,613 / 0 | 364 / 184 |

In the replay, with the two fold gates and without them, each of the 41 bots ends both windows holding the same units, and no other gate's holds move on any read. Stood down, the two fold gates refused 24,796 and 8,449 reads from 18 November to 2 December, and 27,030 and 9,979 from 3 to 17 December, none of them alone.

The last two rows show that the replay sees a change on each side. On its own fills, a changed fill moves the holding, so later reads on both sides change too.

Code: `src/simulator/holding_replay.py, in TWIN_CHANGES`

## The replay of 3 to 17 December

The replay on its own fills ran the seven changes and a null change over 3 to 17 December. That window lies outside the one that chose them. Each change runs over the same reads as its baseline. Figures are sales, then buys. A sale's distance below 0 is past the upper band, and a buy's distance near 0 is at the lower band.

| The change | Decisions changed | Fills | Mean distance of the fills, band widths | Recorded trades fired within one candle |
| --- | --- | --- | --- | --- |
| Baseline | none | 296 / 382 | -0.128 / +0.048 | 90 / 58 |
| The same weights in a new mapping, the null change | 0 / 0 | 296 / 382 | -0.128 / +0.048 | 90 / 58 |
| BB Tolerance a quarter of the band width | 171 / 271 | 307 / 401 | -0.106 / +0.053 | 87 / 58 |
| BB Tolerance a tenth of the band width | 153 / 286 | 303 / 380 | -0.119 / +0.013 | 88 / 57 |
| BB Tolerance 0.5% | 210 / 313 | 294 / 371 | -0.125 / +0.037 | 86 / 43 |
| BB Tolerance 1.5% | 77 / 183 | 291 / 387 | -0.126 / +0.057 | 84 / 59 |
| All twelve weights at 0 | 31 / 53 | 295 / 381 | -0.127 / +0.050 | 93 / 55 |
| BB Proximity boost 100% | 29 / 49 | 295 / 381 | -0.127 / +0.050 | 93 / 55 |
| Vote deadband 0.20 | 0 / 0 | 296 / 382 | -0.128 / +0.048 | 90 / 58 |

No change brings both sides closer to their bands. Change 1 above, a quarter of the band width, sells 0.022 band widths less far past the upper band. It buys 0.005 band widths further inside the lower band. A tenth of the band width buys 0.034 closer to the lower band and sells 0.009 less far past the upper band. The null change moves nothing, and the vote deadband changes no decision, as in the replay of 18 November to 2 December.

## The reversal detectors

Bollinger's W-bottom and M-top, and Wyckoff's spring and its mirror, the upthrust, were built in their published forms from candles alone. Each pair ran as one change on its own fills, the W-bottom and the spring on the buy side, the M-top and the upthrust on the sale side. While a side's pattern stood, it passed the gates a band touch passes on that side. Each cell counts the reads whose decision changed, sales then buys.

| The change | 18 November to 2 December | 3 to 17 December |
| --- | ---: | ---: |
| The W-bottom releases a buy and the M-top a sale | 0 / 0 | 0 / 0 |
| The spring releases a buy and the upthrust a sale | 2 / 4 | 0 / 2 |

Neither pair left any bot holding other units than the shipped chains leave it, in either window. In the replay of 3 to 17 December, each pair fires within one candle of 90 of 316 recorded sales and 58 of 383 recorded buys, the baseline's own counts. Neither pair reaches a chain, and the three detector modules the code held are kept outside the program.

Code: `unreached/trading/indicators/w_bottom.py, in detect_w_bottom`; `unreached/trading/indicators/m_top.py, in detect_m_top`

Code: `unreached/trading/indicators/spring.py, in detect_volume_confirmed_spring`

## Trades against the trend

The four trend indicators are Vortex, Ichimoku, ADX and Supertrend, each read by its own published rule. The bots' records at real fills, 26 November to 17 December, show three or more trend indicators pointing up at 398 of 409 automatic Scrums. The same records show three or more pointing down at 445 of 468 automatic Folds. A Scrum sells into a rise and a Fold buys into a fall, so the trend indicators point the other way at nearly every trade.

| The bots' records at each real fill, 26 November to 17 December | Scrums | Folds |
| --- | ---: | ---: |
| Automatic trades | 409 | 468 |
| Three or more trend indicators pointing into the move | 398 | 445 |
| Of those, the price kept going one more band width within the hour | 47 of 383 | 46 of 442 |
| Three or more trend indicators already turned the other way | 3 | 7 |
| Of those, the price kept going one more band width within the hour | none | none |

In the same records, the price rose one more Bollinger band width within the hour after about 1 in 8 of those Scrums. The same records show the price falling one more band width within the hour after about 1 in 10 of those Folds. A few trades have no full hour of candles or no recorded band, so the counts leave them out. Only 3 Scrums and 7 Folds in the bots' records of 26 November to 17 December went with the trend, too few to compare.

Code: `src/simulator/holding_replay.py, in trade_readings`; `src/simulator/holding_replay.py, in readings_summary`

Live's higher-timeframe defer holds a Scrum while the 15-minute trend points up, and a Fold while it points down. The bots' own gate records hold no 15-minute trend at any of their 163 fills from 12 to 17 December. The defer reads that trend from each bot's Phantom Bot. The console logs of 23 and 24 December show each of the 45 bots starting with its Phantom Bot off, so the defer holds nothing.

Code: `src/trading/gate_chain.py, in HTFDeferGate`; `src/trading/phantom_balance.py, in TimeframeCoordinator.get_higher_tf_bias`

A replay of the bots' own gate code built that trend from the recorded five-minute candles, weighed the way Live weighs a Phantom Bot's. In that replay, the 15-minute trend was flat at 871 of the bots' 876 fills from 26 November to 17 December.

Code: `src/simulator/holding_replay.py, in tape_reads`; `src/trading/phantom_balance.py, in weigh_higher_tf_bias`

The same replay then tried two waits. The trend-indicator wait held a Scrum while three or more of the four pointed up, and a Fold while three or more pointed down. The 15-minute wait did the same with the 15-minute trend. Each cell gives the bots that ended with more units and with fewer than the bots' own gate code leaves them. A replay trade within one five-minute candle of a real trade counts as near it.

| Replay of the bots' own gate code over the recorded five-minute candles | 18 November to 2 December | 3 to 17 December | Real Scrums and Folds it traded near, 3 to 17 December |
| --- | --- | --- | --- |
| The bots' own gate code | the reference | the reference | 93 of 316 and 61 of 383 |
| Waiting while the trend indicators point into the move | 20 more, 19 fewer | 23 more, 17 fewer | 0 and 1 |
| Waiting while the 15-minute trend points into the move | none changed | none changed | 90 and 64 |

In the replay of 18 November to 2 December, the trend-indicator wait left 20 bots with more units and 19 with fewer. In the replay of 3 to 17 December, the same wait left 23 bots with more units and 17 with fewer. About as many bots gained units as lost them, so the wait gives no gain. With the wait, the replay of 3 to 17 December traded near only 1 of the bots' 699 real Scrums and Folds. In both replays, the 15-minute wait left every bot with the same units. Neither wait reaches the gate chains. The replay read the five-minute candles as they stood on 25 December. For 3 to 17 December, the replay's reference row traded near 93 real Scrums and 61 real Folds, not the 90 and 58 above.

Code: `src/simulator/holding_replay.py, in ReadingHold`; `src/simulator/holding_replay.py, in CHANGES`

## Where the automatic trades filled against the band

Each row reads the band the bot recorded at the moment it fired, against the price the trade filled at. Only trades from 26 November on carry the recorded band.

| Side | Trades | Median distance, band widths | Median distance, share of price | At or past the band |
| --- | ---: | ---: | ---: | ---: |
| Scrum, the sale | 373 | -0.082 | -0.33% | 72% |
| Fold, the buy | 455 | -0.037 | -0.11% | 59% |

## The export's fills against the five-minute band

The same band the VWAP charts draw, read at each fill's candle (`tools/build_product_manual.py, in candle_band`).

| Month | Sales, median | Sales at or past | Buys, median | Buys at or past |
| --- | ---: | ---: | ---: | ---: |
| April | +0.147 | 25% | +0.237 | 15% |
| May | +0.050 | 38% | +0.141 | 26% |
| June | +0.076 | 36% | +0.068 | 35% |
| July | +0.105 | 28% | +0.131 | 22% |
| August | +0.051 | 39% | +0.094 | 34% |
| September | +0.068 | 36% | +0.140 | 24% |
| October | -0.002 | 51% | +0.054 | 35% |
| November | -0.065 | 60% | -0.002 | 51% |

## What held a trade inside the zone

From the gate records of 6 to 17 December, these are the holds that stood alone on a read inside the BB Tolerance zone.

| The hold | Scrum reads | Fold reads |
| --- | ---: | ---: |
| Minimum Opposing Trade Distance | 681 | 4,670 |
| Scrumming interval not reached | 1,152 | 2,770 |
| New Trading Rule 1, candle colour | 35 | 1,635 |
| Band pace | none on this side | 997 |
| Zone timing, the vote | 16 | 206 |
| Continuing trend | 24 | 159 |

Over 67,476 chain reads, every refusal by the TA direction gate, the TA confidence floor, ADX trend suppression, the Efficiency Ratio regime, the Z-Score extremity and the trend hold came on a read the band proximity gate also refused, so none of those gates decided a trade. Inside the zone the vote reaches a trade only through zone timing, which holds while the vote points further in at or above its bar, and a band touch passes it outright.

`src/trading/gate_chain.py, in ZoneTimingGate`

```python
in_zone = ctx.bb_upper_zone if self.side == "scrum" else ctx.bb_lower_zone
if not (ctx.zone_deeper and in_zone):
    return GateResult(passed=True)
```

## The twelve voters when a trade fired

Each share is of the automatic trades from 14 June to 17 December. "Turn" points back out of the band; "Further" points deeper into the move.

| Voter | Weight | Turn, sales | Turn, buys | Further, sales | Further, buys |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bollinger Bands | 1.0 | 85% | 81% | 7% | 9% |
| Vortex | 0.9 | 10% | 14% | 86% | 82% |
| MACD | 1.2 | 31% | 35% | 69% | 65% |
| Stochastic RSI | 1.0 | 57% | 55% | 24% | 26% |
| Ichimoku | 1.1 | 13% | 13% | 82% | 82% |
| Volume | 0.8 | 26% | 64% | 53% | 15% |
| Slingshot | 1.0 | 15% | 15% | 13% | 16% |
| ADX | 1.0 | 10% | 14% | 90% | 86% |
| Kaufman ER | 1.0 | 2% | 2% | 41% | 43% |
| Supertrend | 1.0 | 14% | 14% | 86% | 86% |
| Z-Score | 0.9 | 58% | 56% | 2% | 3% |
| RSI | 0.8 | 35% | 36% | 0% | 1% |

## The maths against the published formulas

Each voter's own lines were computed beside its published formula on a sub-cent series and a four-figure series. Eleven agree to the last digit. Supertrend agrees from bar 20 on and differs only in the ten bars after its seed, which the published formula does not fix. The TA Archetype and the Coding Archetype pass on all twelve voter modules and on the helpers, the band zone, the engine, the zone timing and the gate chain, with no high finding.

The two findings this reading made against the canon are corrected, and the Vortex's side reading with them. In the replay, over the same reads, the corrections change 469 sale and 490 buy decisions stood down from 18 November to 2 December, and 420 and 531 from 3 to 17 December. On its own fills they change 5 and 17 from 18 November to 2 December, and 10 and 24 from 3 to 17 December. The nine voters they do not touch read the same on every read.

The volume score scores the buying climax beside the capitulation and the weak decline beside the weak rally, so each term has its twin on the other side of the market.

Code: `src/trading/indicators/volume.py, in VolumeAnalysis.compute`

Stochastic RSI votes at Chande and Kroll's levels, 20 and 80, with 50 the centerline.

Code: `src/trading/indicators/stochastic_rsi.py, in StochasticRSI.compute`

Vortex reads the side the upward line stands on at a gap of any size, as Botes and Siepman do, and either line at 1.30 caps its confidence.

Code: `src/trading/indicators/vortex.py, in VortexIndicator.compute`

## One change at a time

Distances in band widths, sales then buys. "Lost" counts anchored orders that found no firing read; a negative count is orders gained.

| The change | Decisions changed | Mean distance where the chain fires | Anchored orders moved | Lost |
| --- | --- | --- | --- | --- |
| BB Tolerance a quarter of the band width | 45,568 / 43,293 | -0.286 / -0.237 | 18 / 43 | +4 / +8 |
| BB Tolerance a tenth of the band width | 57,798 / 59,328 | -0.378 / -0.321 | 27 / 82 | +27 / +72 |
| BB Tolerance 0.5% | 27,201 / 24,516 | -0.125 / -0.100 | 19 / 50 | +19 / +50 |
| BB Tolerance 1.5% | 13,524 / 10,993 | +0.052 / +0.042 | 10 / 25 | -10 / -24 |
| All twelve weights at 0 | 1,869 / 1,022 | -0.002 / -0.001 | 3 / 5 | -1 / -2 |
| BB Proximity boost 100% | 1,744 / 960 | -0.002 / -0.001 | 3 / 5 | -1 / -2 |
| Vote deadband 0.20 | 0 / 0 | 0.000 / 0.000 | 0 / 0 | 0 / 0 |

The bar zone timing waits at is the two heaviest voters' share of the voted weight (`src/trading/ta_engine.py, in two_indicator_ceiling`). Doubling any voter raises that bar, so it releases reads; removing Bollinger Bands, Z-Score or RSI holds more reads, because the tally then points further in more often.

## HODL against the bots

Each entry sets the units HODL holds on 25 December against the units the bot holds. HODL starts from the asset's first buy in his trade record from 12 April, fee included, and makes no Scrum or Fold. It puts in the same money on the same dates as the bot's Target Balance readings in the gate log. A raise buys its dollars at the reading where it changes, and a cut sells them. Each later buy pays the bot's own buy fee rate in his trade record. The build values both sides at each asset's last recorded candle close up to 25 December. This section reads his trade record and the gate log from 12 April to 25 December, in the build of 26 December.

Code: `tools/build_product_manual.py, in hodl_money_in`; `tools/build_product_manual.py, in buy_fee_rate`

Any part of the opening Target Balance reading that the first buy and its fee leave unspent, counted in whole cents, is money in. Where the first reading comes after the first buy, the gate log cannot date that part. Nor can it date a change across its rotation gap, from 9 October to 12 December. For each such change, HODL is a range between the highest and the lowest recorded price in the span the log cannot date.

Code: `tools/build_product_manual.py, in hodl_sum`; `tools/build_product_manual.py, in window_extremes`

A return from an Extractor Tranche lifts the Target Balance, and it is accumulation, not money in. The build ties a change to the return lines in the diagnostics logs and leaves a tied change out of the money in. The diagnostics logs this build reads run from 13 to 25 December and hold no return line. So the 13 changes not in whole cents, 12 on A02 and 1 on A09, stay in the money in.

Code: `tools/build_product_manual.py, in extractor_returns`; `src/trading/scrumming_bot.py, in ScrummingBot.apply_extractor_tranche_return`

| Asset | Target Balance changes | Without a date | Not in whole cents, kept | Extractor returns left out | Money in settled | HODL's units against the bot's | Bot's buys less sales against HODL's money in |
| --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| A01 | 0 | 0 | 0 | 0 | no | fewer | more |
| A02 | 13 | 2 | 12 | 0 | yes | fewer | more |
| A03 | 5 | 2 | 0 | 0 | yes | fewer | more |
| A04 | 2 | 1 | 0 | 0 | yes | fewer | more |
| A05 | 1 | 1 | 0 | 0 | yes | more | less |
| A06 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A07 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A08 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A09 | 2 | 1 | 1 | 0 | yes | fewer | more |
| A10 | 0 | 0 | 0 | 0 | no | fewer | more |
| A11 | 1 | 1 | 0 | 0 | yes | more | less |
| A12 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A13 | 1 | 1 | 0 | 0 | yes | more | less |
| A14 | 2 | 2 | 0 | 0 | yes | fewer | more |
| A15 | 3 | 2 | 0 | 0 | yes | fewer | more |
| A16 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A17 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A18 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A19 | 3 | 1 | 0 | 0 | yes | fewer | more |
| A20 | 2 | 1 | 0 | 0 | yes | fewer | more |
| A21 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A22 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A23 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A24 | 2 | 1 | 0 | 0 | yes | fewer | more |
| A25 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A26 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A27 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A28 | 1 | 1 | 0 | 0 | yes | fewer to more | less |
| A29 | 1 | 1 | 0 | 0 | yes | more | less |
| A30 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A31 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A32 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A33 | 0 | 0 | 0 | 0 | yes | fewer | more |
| A34 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A35 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A36 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A37 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A38 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A39 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A40 | 1 | 1 | 0 | 0 | yes | fewer | more |
| A41 | 0 | 0 | 0 | 0 | yes | the same | the same |
| A42 | 1 | 1 | 0 | 0 | yes | more | less |
| A43 | 1 | 1 | 0 | 0 | yes | more | less |
| A44 | 1 | 1 | 0 | 0 | yes | more | less |
| A45 | 1 | 1 | 0 | 0 | yes | fewer | more |

Across the 45 assets, from each first buy in his trade record, HODL, buying each first buy and each Target Balance increase on its date, holds less value than the bots on 25 December, at each asset's last recorded candle close. Its money in is 45 first buys and 66 Target Balance changes the gate log shows, 45 of them where the log holds no Target Balance reading, so HODL is a range. The bots' buys less their sales, in his trade record over the same dates, come to more than that money in. 13 small Target Balance changes carry fractions of a cent, the shape an Extractor Tranche return leaves; no log reaches back far enough to tell, so they count as money in. The records cannot settle the money in for 2 assets, whose first buy is above the first Target Balance reading.

## The Department Leads' reading

The ten Department Leads are aspects of the TA Archetype. Each is a fictional reviewer with one domain of the published trading canon. Each reads this report and the current code in its own simulated voice. The voice and the verdict are simulated. The figures and the code citations are not. Part 6 is the legacy manual's Department Leads Review. Comment 7825301005 quotes it, with each Lead's last status. Each figure names its source in parentheses: a reading of this report, or of the full report. The full report names markets and stays private.

### L1, Market Structure Lead

Accumulation phases, composite demand, structural reads.

*"The footprint still votes as one cell, it reads both sides alike now, and the spring I was closed with has no caller."*

- **Last reading, Part 6.** Pushed back: “volume signals were not composed into a volume-confirmed spring test”. Status: “CLOSED”. It closed with “a spring composite detector (OBV divergence, Landing Strip, band position under 0.2, and a test of swing-low support with a snapback)”.
- **Satisfied now.** In the bots' records since 26 November, 59% of the 455 automatic buys filled at or past the lower band (this report: where the automatic trades filled).
- **Improved since.** New Trading Rule 1 reads each candle's own colour before a trade, `src/trading/gate_chain.py, in CandleColourGate`. It was added on 3 December. In the gate records of 6 to 17 December, it alone held 35 scrum reads and 1,635 fold reads inside the zone (this report: what held a trade).
- **Pushes back.** No gate or voter reads a spring, `src/trading/gate_chain.py, in build_scrumming_fold_chain`. In the replay of 3 to 17 December, Wyckoff's spring, with the upthrust as its mirror, changed 2 buys and no sale and left every bot holding the same units, so it reaches no buy (this report: the reversal detectors). The composite the code called a spring is kept outside the program.
- **Improved since.** The volume score scores each one-sided term's twin, `src/trading/indicators/volume.py, in VolumeAnalysis.compute`: the buying climax beside the capitulation, and the weak decline beside the weak rally.

### L2, Volatility Bands Lead

Envelopes, bandwidth, percent-position, confirmation discipline.

*"At last you sell at my upper band and buy at my lower one. Now measure the zone in band widths, not in percent of price."*

- **Last reading, Part 6.** Pushed back: “no W-bottom or M-top detector”. Status: “CLOSED”. It closed with “double-bottom and double-top detectors with a neckline-break confirmation”.
- **Satisfied now.** The median automatic sale filled 0.082 band widths past the upper band. The median buy filled 0.037 past the lower band. In the bots' records since 26 November, 72% of 373 sales and 59% of 455 buys filled at or past their band (this report: where the automatic trades filled).
- **Improved since.** The export's fills moved onto the band month by month (this report: the export's fills by month). The median sale went from 0.147 band widths inside the upper band in April to 0.065 past it in November. The median buy went from 0.237 inside to 0.002 past.
- **Improved since.** Band pace holds a band touch while the band races, `src/trading/gate_chain.py, in BandPaceGate`. It was added on 30 November. Alone, in the gate records of 6 to 17 December, it held 997 fold reads (this report: what held a trade).
- **Pushes back.** BB Tolerance is a share of the price, not of the band. A quarter of the band width moves the firing reads 81% closer to the upper band (this report: what to change). It moves them 69% closer to the lower band. In the replay of 18 November to 2 December, the cost is 4 of 214 sale orders and 8 of 283 buy orders.
- **Pushes back.** Band pace has no scrum twin: it holds no scrum read (this report: what held a trade). The operator's ruling keeps it so: a scrum at or past the upper band fires at once, however fast the band moves (this report: the gate twins).
- **Pushes back.** No gate in either chain reads a W-bottom or an M-top: `src/trading/gate_chain.py, in build_scrumming_scrum_chain` and `build_scrumming_fold_chain`. Bollinger's W-bottom and M-top, each releasing its own side, changed no decision in either window (this report: the reversal detectors). The detectors the code held are kept outside the program.

### L3, Mean Reversion Lead

Regime-conditional mean reversion, precondition filters, context gates.

*"Your regime gates are built, and not one of them decided a trade. The band decides, and my preconditions stand behind it."*

- **Last reading, Part 6.** Pushed back: “no named detector for an "Anti" reversal after a fresh trend leg”. Status: “closed by construction”, by “the Efficiency Ratio regime gate”.
- **Satisfied now.** Zone timing holds a trade inside the zone while the vote reads the price going deeper, `src/trading/gate_chain.py, in ZoneTimingGate`. It was added on 27 November.
- **Improved since.** The continuing trend gate holds a band touch while the band walks, `src/trading/gate_chain.py, in ContinuingTrendGate`. A walk is two newest closed candles that touch the band, the newer with the larger body. The gate was added on 9 December. A fresh trend leg along the band now waits for a touching candle that loses momentum. In the gate records of 6 to 17 December, the gate alone held 24 scrum reads and 159 fold reads (this report: what held a trade).
- **Pushes back.** Over 67,476 chain reads, every refusal by ADX trend suppression came on a read the band proximity gate also refused (this report: what held a trade). The same holds for every refusal by the Efficiency Ratio regime. That is 9,634 and 8,086 refusals, and none of them decided a trade (full report: the gates that never decided). With the holding, neither gate held a read alone in any pass of either window (this report: the replay with a holding).
- **Pushes back.** Both regime gates now stand in both chains, at the same levels on each side. Part 6 placed the Efficiency Ratio on the fold side. Added to the fold chain, the two changed no decision in either window, because the zone release lifts their refusals wherever the band proximity gate lets a read through (this report: the gate twins).

### L4, Oscillators Lead

Momentum oscillators, ATR, trend-strength indices.

*"Twelve voices, and the tally hardly moves where a trade fires. The levels follow the canon now, so weigh them."*

- **Last reading, Part 6.** Status: “FULLY CLOSED”, with “three voters added (MACD histogram, Keltner band position, Stochastic RSI extreme)”. Still open: “MACD weight 1.2 unjustified for a lagging confirmer; RSI and Stochastic RSI overlap unmeasured; Vortex exhaustion thresholds hard-coded; the Kaufman ER voter abstains in its most useful regime; eight voters have no direct gate; the volume voter folds its sub-indicators into one cell”.
- **Satisfied now.** Eleven voters compute their published formula to the last digit (this report: the maths). Supertrend differs only in the ten bars after its seed. `src/trading/scrumming_bot.py, in ScrummingBot.tick` hands ADX, Kaufman ER and Z-Score each to a gate of its own.
- **Improved since.** The bar zone timing waits at comes from the voters' own weights, `src/trading/vote_boost.py, in zone_timing`. It is the two heaviest voters' share of the voted weight, times one plus the boost. It was added on 27 November.
- **Pushes back.** MACD still weighs 1.2, `src/trading/ta_engine.py, in DEFAULT_WEIGHTS`. No single voter's weight, set to 0 or doubled, moves the mean firing distance by more than 0.0033 band widths (this report: what to change). In the replay of 18 November to 2 December, none moves more than 5 of the 497 anchored orders.
- **Pushes back.** The overlap of RSI and Stochastic RSI is still not measured. The reading is the share of fired trades at which the two voted the same way. Its source is the voting records of 14 June to 17 December.
- **Improved since.** Stochastic RSI votes at the published levels, 20 and 80, with 50 the centerline, `src/trading/indicators/stochastic_rsi.py, in StochasticRSI.compute`. With the volume twins and the Vortex's side reading, the replay changes 469 sale and 490 buy decisions stood down from 18 November to 2 December, and 420 and 531 from 3 to 17 December (this report: the maths).
- **Pushes back.** Vortex reads the side VI+ stands on at a gap of any size, `src/trading/indicators/vortex.py, in VortexIndicator.compute`, and caps either line at 1.30 alike. The 1.30 ceiling, the 0.70 floor and the 0.05 rise in the gap that grades its confidence are still the code's own numbers.
- **Pushes back.** In the bots' voting records of 14 June to 17 December, Kaufman ER pointed neither way at 57% of fired sales and 55% of fired buys (this report: the twelve voters). That is the remainder after its turn and further shares.
- **Pushes back.** Eight voters still have no gate of their own: Vortex, MACD, Stochastic RSI, Ichimoku, Volume, Slingshot, Supertrend and RSI. Volume still folds its signals into one vote. No Keltner band position voter is among the twelve in `DEFAULT_WEIGHTS`. The one Part 6 printed was never built: no commit adds or removes one, and the initial upload names the three voters that phase added as Kaufman ER, Supertrend and Z-Score.

### L5, Tail Risk Lead

Fat-tail discipline, anti-fragility, asymmetric payoff design.

*"In his trade record and gate log of 12 April to 25 December, HODL holds fewer units than the bot on 36 of 45 assets, and on each of those the bot's buys less its sales come to more than HODL's money in. Eight months cannot show a fall that comes once in several years."*

- **Last reading, Part 6.** Pushed back: “one-year windows cannot show multi-year tails”. Status: “CLOSED”. It closed with “a rolling three-year report across three markets”.
- **Satisfied now.** HODL buys each first buy and each Target Balance increase on its date, from his trade record and gate log of 12 April to 25 December. At each asset's last recorded candle close, HODL holds less value than the bots at both ends of its range, and the bots' buys less their sales come to more than HODL's money in (this report: HODL against the bots). It holds fewer units than the bot on 36 of the 45 assets, and on each of those the bot's buys less its sales come to more than HODL's money in. The circuit breaker stands in both chains, `src/trading/gate_chain.py, in CircuitBreakerGate`.
- **Improved since.** The HODL comparison reads 45 assets, not three markets, from his trade record and gate log of 12 April to 25 December. It counts every Target Balance change as money in except a return from an Extractor Tranche, and each later HODL buy pays the bot's own buy fee rate (this report: HODL against the bots).
- **Pushes back.** The gate log cannot date 45 of the 66 Target Balance changes from 12 April to 25 December (this report: HODL against the bots). For each, HODL is a range between the highest and the lowest recorded price where the log is silent. The diagnostics logs of 13 to 25 December hold no Extractor Tranche return line, so 13 changes not in whole cents stay in the money in. On 2 assets, the first buy sits above the first Target Balance reading, so the records cannot settle their money in. On 7 assets, HODL holds more units than the bot at both ends of its range, and on each of them the bot's buys less its sales come to less than HODL's money in.
- **Pushes back.** The export runs from 12 April to 17 December. Eight months is shorter than the one-year window Part 6 objected to. The deepest fall of each asset's held value below its running peak is not measured. The reading is that fall, from the export and the five-minute candles.

### L6, Systematic Discipline Lead

Trend following, mechanical rules, trader-psychology regulation.

*"Fixed rules hold more trades than the vote does. That is discipline written into the equations."*

- **Last reading, Part 6.** Pushed back: “no classical trend-following primitives (MA crossover, Donchian channels, channel breakout)”. Status: “deliberately not built; it would be a second trading system inside the same engine”.
- **Satisfied now.** In the gate records of 6 to 17 December, the interval alone held 1,152 scrum and 2,770 fold reads inside the zone (this report: what held a trade). New Trading Rule 1 alone held 35 and 1,635. The vote alone held 16 and 206.
- **Improved since.** Two rules are fixed tests of the candles: `src/trading/gate_chain.py, in CandleColourGate`, added on 3 December, and `ContinuingTrendGate`, added on 9 December.
- **Pushes back.** The decision not to build trend following stands, and so does the objection. The four trend readers vote and hold nothing. At fired trades, Vortex, Ichimoku, ADX and Supertrend pointed further into the move at 82% to 90% (this report: the twelve voters). A replay of the bots' own gate code over the recorded candles made each Scrum wait while three or more of these four pointed up. It made each Fold wait while three or more pointed down. In the replay of 3 to 17 December, the wait left 23 bots with more units and 17 with fewer. With the wait, the same replay traded near only 1 of the bots' 699 real Scrums and Folds. The wait gives no gain and stays out of the gate chains (this report: trades against the trend).

### L7, Capital Allocation Lead

Position sizing, risk-first design, asymmetric reward to risk.

*"The opposing-distance rule is the strongest defence you run, and now the replay runs it."*

- **Last reading, Part 6.** Pushed back: “no stop-loss orders”. Status: “deliberately not built; a hard stop would sell units the price floor is designed to carry through a drawdown”.
- **Satisfied now.** The Minimum Opposing Trade Distance is `src/trading/gate_chain.py, in HysteresisGate`. In the gate records of 6 to 17 December, it alone held 681 scrum reads and 4,670 fold reads inside the zone, more than any other hold (this report: what held a trade). The position ceiling holds a fold at the ceiling, `src/trading/gate_chain.py, in SmartCeilingGate`.
- **Improved since.** No code this report can date after the last reading. The evidence is new, from his trade record and gate log of 12 April to 25 December (this report: HODL against the bots). In them, HODL, buying each first buy and each Target Balance increase on its date, holds fewer units than the bot on 36 of 45 assets, and on each of those the bot's buys less its sales come to more than HODL's money in.
- **Pushes back.** The decision not to build hard stops stands, and so does the objection. In the replay with a holding of 18 November to 2 December, the opposing distance alone held 3,732 scrum reads and 3,347 fold reads (this report: the replay with a holding). It caused 22 of the 95 missed sales and 8 of the 187 missed buys there. The replay takes one Target Balance per bot, so how far each bot's own Target moved in the window is not measured.

### L8, Empirical Validation Lead

Statistical edge measurement, pattern performance data, and testing a change on a later window than the one that chose it.

*"In the replay of 3 to 17 December, the band-width tolerance did not repeat its gain. Good that you looked before you shipped it."*

- **Last reading, Part 6.** Pushed back: “a 94.9% battery win rate is too clean without out-of-sample periods and assets”. Status: “CLOSED”. It closed with “an out-of-sample battery split at a cut date across 11 scenarios”.
- **Satisfied now.** Each change ran through the shipped chains, one setting at a time: `src/trading/gate_chain.py, in build_scrumming_scrum_chain` and `build_scrumming_fold_chain`. A null control changed 0 of 233,093 in-zone decisions (full report: the replay).
- **Improved since.** Part 6 closed this Lead with a caveat: the battery's engine “did not yet read ADX and the Efficiency Ratio”. The replay ran the shipped scrum chain, which holds both gates (this report: what to change).
- **Pushes back.** The recommendation rests on one window. The replay of 18 November to 2 December both chose it and measured it (this report: what to change). In that replay, the product's stood-down pass missed 20 of 214 sales and 89 of 283 buys by more than one candle. The first replay missed 19 and 87. A gate added after the trade holds 13 of those sales and 81 of those buys (this report: the replay with a holding).
- **Pushes back.** In the replay of 3 to 17 December, no change brings both sides closer to their bands (this report: the replay of 3 to 17 December). A quarter of the band width sells 0.022 band widths less far past the upper band and buys 0.005 further inside the lower band. The null change moved 0 decisions.

### L9, Multi-Timeframe Lead

Multi-scale gating, alignment, trader discipline.

*"One screen again. This report reads five-minute candles, so it cannot tell me whether the tide agreed with the ripple."*

- **Last reading, Part 6.** Pushed back: “two phantom timeframes, not three”. Status: “closed”, by “a 30m phantom and a 2-of-3 agreement rule”.
- **Satisfied now.** The higher-timeframe defer stands in both gate chains. It holds a Scrum while the 15-minute trend points up, and a Fold while it points down (this report: trades against the trend).
- **Improved since.** No code this report can date after the last reading.
- **Pushes back.** The replay and the fill readings use five-minute candles only (this report: the opening). The higher-timeframe gate is not among the holds that stood alone inside the zone, 6 to 17 December (this report: what held a trade). The bots' own gate records hold no 15-minute trend at any of their 163 fills from 12 to 17 December. The console logs of 23 and 24 December show each of the 45 bots starting with its Phantom Bot off, so the defer holds nothing. A replay of the bots' own gate code built a 15-minute trend from the recorded five-minute candles of 18 November to 17 December. In that replay, waiting on the 15-minute trend left every bot with the same units (this report: trades against the trend).

### L10, Grand Advisor

The line of least resistance, pyramiding with conviction.

*"Your bots buy against the line of least resistance by design, and they hold more for it. That is patience, not conviction."*

- **Last reading, Part 6.** Pushed back: “the line is best read from tape and order-book depth, and Acervator reads candles and band positions”. Status: “deliberately not built at retail scale”.
- **Satisfied now.** From his trade record and gate log of 12 April to 25 December, HODL buys each first buy and each Target Balance increase on its date. At each asset's last recorded candle close, the bots hold more value than HODL at both ends of its range, and their buys less their sales also come to more than HODL's money in (this report: HODL against the bots).
- **Improved since.** A buy that touches the lower band now waits while the band walks, `src/trading/gate_chain.py, in ContinuingTrendGate`. It was added on 9 December.
- **Pushes back.** The decision not to read tape or order-book depth stands, and so does the objection. At fired trades, the trend readers pointed further into the move most of the time (this report: the twelve voters). In the bots' voting records of 14 June to 17 December, ADX did so at 90% of sales and 86% of buys, Vortex at 86% and 82%. The bots' records at real fills, 26 November to 17 December, hold 445 Folds bought while three or more trend indicators still pointed down. In the same records, the price fell one more band width within the hour after about 1 in 10 of those Folds. Only 7 Folds in the bots' records of 26 November to 17 December went with the trend, too few to compare (this report: trades against the trend).

### Across the ten

- **The band decides.** L2, L3, L4 and L9 meet one fact: six gates never decided a trade (this report: what held a trade). In the gate records of 6 to 17 December, the vote alone held 16 scrum and 206 fold reads inside the zone. The one lever with a measured effect is BB Tolerance as a share of the band width (this report: what to change).
- **Measured and not reached.** Replayed in their published forms, the spring with the upthrust (L1) and the W-bottom with the M-top (L2) left every bot holding the same units. None reaches a chain, and the three detectors are kept outside the program. The Keltner band position voter Part 6 printed (L4) was never built. In replays of the bots' own gate code, waiting on the trend indicators (L6, L10) or on the 15-minute trend (L9) gave no gain. Neither wait reaches the gate chains.
- **Mirrors.** One reading has no twin on the other side of the market. Band pace stands on the fold side only, by the operator's ruling (L2). The volume score now scores each term's twin (L1), and ADX and the Efficiency Ratio stand on both sides (L3).
- **Measurement.** The replay now carries each bot's holding (L7). In the replay of 3 to 17 December, no change repeats its gain on both sides (L8). The window is eight months (L5).
- **The outcome.** HODL buys each first buy and each Target Balance increase on its date, from his trade record and gate log of 12 April to 25 December. At each asset's last recorded candle close, HODL holds less value than the bots at both ends of its range, and the bots' buys less their sales come to more than HODL's money in (this report: HODL against the bots). In the same records, HODL holds fewer units than the bot on 36 of 45 assets and more on 7. It holds the same units on 1, and its range spans the bot on 1. The bot's buys less its sales come to more than HODL's money in on each of the 36, less on the 7 and on the 1 it spans, and the same on the 1 it matches. The gate log cannot date 45 of its 66 Target Balance changes.

## What this page does not claim

Both replays read one price per five-minute candle. The first stands down the holds that need a holding. Its distances compare one change with the same baseline, not the distances the bots filled at. The first replay ran outside the product and fired within one candle of 195 of 214 recorded automatic sales and 196 of 283 recorded automatic buys. Its trade-by-trade output is not kept, so the one trade a side that the product's stood-down pass reads differently is not named. The replay with a holding takes one Target Balance per bot, from the gate logs of 6 to 18 December. It runs today's gate chains, which hold gates the older trades ran without. The band readings for 2 to 17 December come from the bands the bots recorded. The charts now carry the fetched candles for those dates. HODL's figures read units at one price per asset and are not profit. HODL's first buy is the bot's own, fee included, and each later HODL buy pays the bot's own buy fee rate. The replay builds its 15-minute trend from the recorded five-minute candles, not from the venue's own 15-minute candles. A Lead's voice and verdict are simulated; its figures and code citations are not.
