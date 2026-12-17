# TA Report

This page holds the newest TA report. It reads every indicator against its published formula and through the TA Archetype, and it measures how each change to the indicators, their weights or the gate settings would move the automatic trades against the Bollinger bands, across all bots. It covers the venue export from 12 April to 17 December 2026, the bots' own gate and voting records, and the five-minute candles. Every asset carries a label and is named nowhere. Each new report replaces this page and the TA Report PDF beside the manual PDF.

A distance in band widths is the gap to the band divided by the gap between the two bands. 0 is the band itself, a positive distance is inside the band, and a negative distance is past it. A sale is measured against the upper band and a buy against the lower band, so the two sides read as mirrors.

## What to change

Each figure here comes from replaying the shipped scrum and fold chains over the five-minute candles of all 40 bot markets, one setting changed at a time. The replay takes one read per candle, at its close, from 18 November to 2 December. Two measures are given. "Where the chain fires" is the mean distance over every read at which a chain would release an order. "Anchored" starts at each of the 497 automatic trades recorded in that window, 214 sales and 283 buys, and reads the first firing read from there.

1. BB Tolerance set to a quarter of the band width, in place of 1.0% of price, moves the reads where the chains fire 81% closer to the upper band and 69% closer to the lower band. Anchored, the mean sale goes 0.020 band widths further past its band and the mean buy comes 38% closer. 4 of 214 sale orders and 8 of 283 buy orders find no firing read.
2. BB Tolerance at 0.5% brings the anchored buy 60% closer and the sale 0.033 band widths further past the band, but 19 sale orders and 50 buy orders find no firing read.
3. No single voter's weight, set to 0 or doubled, moves the mean distance where the chain fires by more than 0.0033 band widths, under 1%, and none moves more than 5 of the 497 anchored orders. The vote deadband changes no decision anywhere from 0.05 to 0.20.

The Minimum Opposing Trade Distance and the interval were not replayed, because both need a holding the replay does not carry.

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

Two findings stand against the canon. `src/trading/indicators/volume.py, in VolumeAnalysis.compute` scores a capitulation and a weak rally with no mirrored twin on the other side of the market. `src/trading/indicators/stochastic_rsi.py, in StochasticRSI.compute` votes at levels 30, 50 and 70, where the published Stochastic RSI levels are 0.20 and 0.80.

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

## Holding against just holding

The method is the one behind the manual's holding figures (`tools/build_product_manual.py, in hodl_rows`). For each asset, the units held now are set against the units its net cash would buy on 12 April, or on its first candle when later, and hold untouched, both at one final price. A ratio above 1.00 holds more units, and so more value at that price.

| Asset | Ratio | Asset | Ratio | Asset | Ratio |
| --- | ---: | --- | ---: | --- | ---: |
| A01 | 4.07 | A15 | 1.22 | A28 | 0.80 |
| A02 | 2.18 | A16 | 1.28 | A29 | 1.75 |
| A03 | 4.22 | A17 | 0.92 | A30 | 0.83 |
| A04 | 0.62 | A18 | 1.17 | A31 | 1.28 |
| A05 | 1.43 | A19 | 2.12 | A32 | 1.07 |
| A06 | 2.35 | A20 | 1.23 | A33 | 0.87 |
| A07 | 0.76 | A21 | 1.10 | A34 | 1.67 |
| A08 | 1.02 | A22 | 1.29 | A35 | 1.87 |
| A09 | 0.66 | A23 | 1.15 | A36 | 1.29 |
| A10 | 1.95 | A24 | 3.93 | A37 | 4.22 |
| A12 | 1.24 | A25 | 1.25 | A38 | 1.30 |
| A13 | 2.83 | A26 | 1.62 | A39 | 1.98 |
| A14 | 1.32 | A27 | 0.95 | A40 | 0.48 |

Across the portfolio, the units held now are worth 1.39 times what the same money would hold from 12 April. 30 of 39 assets hold more units than holding would. A11 took out more than it put in and still holds units.

## What this page does not claim

The replay reads one price per five-minute candle and stands down the holds that need a holding, so its distances compare one change with the same baseline and are not the distances the bots filled at. The baseline replay fired within one candle of 195 of 214 recorded automatic sales and 196 of 283 recorded automatic buys. The band readings for 2 to 17 December come from the bands the bots recorded, and the charts now carry the fetched candles for those dates. A holding ratio reads units at one price per asset; it is not profit and reads no fee.
