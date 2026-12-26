# TA Report

This page holds the newest TA report. It reads each of the twelve voters against its published formula and through the TA Archetype. It reads where the bots' automatic Scrums and Folds filled against the Bollinger bands, and which holds stopped a trade inside the band zone. The ten Department Leads, the TA Archetype's simulated reviewers, then read it in their own voices. It reads the venue export from 12 April to 17 December 2026, the bots' own gate and voting records, and the five-minute candles. Its HODL section reads his trade record and the gate log from 12 April to 25 December. Two more sections read his trade record, the gate log and the five-minute candles over the same days. They give each asset's deepest fall of held value, and the cause on each asset where the bot holds fewer units than HODL. Every asset carries a label and is named nowhere. Each new report replaces this page and the TA Report PDF beside the manual PDF.

No figure on this page measures what a change to the indicators, their weights or the gate settings would do. Only a back test he runs in the Simulator measures how such a change moves the units each bot holds. The Simulator's own logs carry that reading.

A distance in band widths is the gap to the band divided by the gap between the two bands. 0 is the band itself, a positive distance is inside the band, and a negative distance is past it. A Scrum, the sale, is measured against the upper band. A Fold, the buy, is measured against the lower band, so the two sides read as mirrors.

## Where the automatic trades filled against the band

Each row reads the bots' records of their automatic trades from 26 November to 17 December. It sets the band the bot recorded when it fired against the price the trade filled at. Trades before 26 November carry no recorded band. Set in order of distance, half the trades filled on each side of the middle trade.

| Side | Trades | Middle trade, band widths | Middle trade, share of price | At or past the band |
| --- | ---: | ---: | ---: | ---: |
| Scrum, the sale | 373 | -0.082 | -0.33% | 72% |
| Fold, the buy | 455 | -0.037 | -0.11% | 59% |

## The export's fills against the five-minute band

Each row reads one month of the fills in the venue export, April to November 2026. It reads each fill against the five-minute Bollinger band the VWAP charts draw, at the fill's candle (`tools/build_product_manual.py, in candle_band`). The middle sale and the middle buy are the month's middle fills, set in order of distance.

| Month | Middle sale | Sales at or past the band | Middle buy | Buys at or past the band |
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

Each row reads the bots' gate records of 6 to 17 December. It counts the reads inside the BB Tolerance zone where one hold alone stopped a trade.

| The hold | Scrum reads | Fold reads |
| --- | ---: | ---: |
| Minimum Opposing Trade Distance | 681 | 4,670 |
| Scrumming interval not reached | 1,152 | 2,770 |
| New Trading Rule 1, candle colour | 35 | 1,635 |
| Band pace | none on this side | 997 |
| Zone timing, the vote | 16 | 206 |
| Continuing trend | 24 | 159 |

The same gate records hold 67,476 chain reads. In them, six gates never decided a trade. They are the TA direction gate, the TA confidence floor, ADX trend suppression, the Efficiency Ratio regime, the Z-Score extremity and the trend hold. Each of their refusals came on a read the band proximity gate also refused. Inside the zone the vote reaches a trade only through zone timing, which holds while the vote points further in at or above its bar. A band touch passes zone timing outright.

Zone timing's bar sits just above the vote the two heaviest voters give when they agree fully and the rest read nothing. The side's zone boost raises it.

Code: `src/trading/ta_engine.py, in three_indicator_floor`; `src/trading/vote_boost.py, in zone_timing`

`src/trading/gate_chain.py, in ZoneTimingGate`

```python
in_zone = ctx.bb_upper_zone if self.side == "scrum" else ctx.bb_lower_zone
if not (ctx.zone_deeper and in_zone):
    return GateResult(passed=True)
```

## The twelve voters when a trade fired

Each share counts the automatic trades in the bots' voting records of 14 June to 17 December. Turn means the voter pointed back out of the band. Further means it pointed deeper into the move.

| Voter | Default weight | Turn, sales | Turn, buys | Further, sales | Further, buys |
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

Code: `src/trading/ta_engine.py, in DEFAULT_WEIGHTS`

## Trades against the trend

The four trend indicators are Vortex, Ichimoku, ADX and Supertrend, each read by its own published rule. The bots' voting records of 14 June to 17 December show where each voter pointed at each automatic sale and buy. Each of the four pointed further into the move at 82% to 90% of those trades. A Scrum sells into a rise and a Fold buys into a fall, so most trades go against what these four read.

Live's higher-timeframe defer holds a Scrum while the 15-minute trend points up, and a Fold while it points down. The defer reads that trend from each bot's Phantom Bot. The console logs of 23 and 24 December show each of the 45 bots starting with its Phantom Bot off, so the defer holds nothing.

Code: `src/trading/gate_chain.py, in HTFDeferGate`; `src/trading/phantom_balance.py, in TimeframeCoordinator.get_higher_tf_bias`

Whether a wait on the four trend indicators, or on the 15-minute trend, would leave the bots holding more units is not measured. A back test he runs in the Simulator measures it.

## The gate twins

Band pace holds a Fold while the lower band races, and it holds no Scrum. The operator ruled that a Scrum at or past the upper band fires at once, however fast the band moves.

Code: `src/trading/gate_chain.py, in build_scrumming_fold_chain`

ADX trend suppression and the Efficiency Ratio regime stand in both chains. ADX holds at 30, and the ratio at 0.05 and 0.70, on each side. Neither reading has a direction, so each level is its own reflection. Inside the zone, the band zone release lets a Fold through both, as it lets a Scrum through them.

Code: `src/trading/gate_chain.py, in ZONE_RELEASED_GATES`

Whether these two gates change any Fold is not measured. A back test he runs in the Simulator measures it.

## The reversal detectors

The code held three reversal detectors: a W-bottom, an M-top and a spring. They are kept outside the program, and no gate chain or voter reads them.

Code: `unreached/trading/indicators/w_bottom.py, in detect_w_bottom`; `unreached/trading/indicators/m_top.py, in detect_m_top`

Code: `unreached/trading/indicators/spring.py, in detect_volume_confirmed_spring`

Whether Bollinger's W-bottom and M-top, or Wyckoff's spring and its mirror, the upthrust, would leave the bots holding more units is not measured. A back test he runs in the Simulator measures it.

## The maths against the published formulas

Each voter's own lines were computed beside its published formula on a sub-cent series and a four-figure series. Eleven agree to the last digit. Supertrend agrees from bar 20 on and differs only in the ten bars after its seed, which the published formula does not fix. The TA Archetype and the Coding Archetype pass on all twelve voter modules with no high finding. The same holds for the helpers, the band zone, the engine, the zone timing and the gate chain.

The two findings this reading made against the canon are corrected, and the Vortex's side reading with them.

The volume score scores the buying climax beside the capitulation, and the weak decline beside the weak rally. Each term then has its twin on the other side of the market.

Code: `src/trading/indicators/volume.py, in VolumeAnalysis.compute`

Stochastic RSI votes at Chande and Kroll's levels, 20 and 80, with 50 the centerline.

Code: `src/trading/indicators/stochastic_rsi.py, in StochasticRSI.compute`

Vortex reads the side the upward line stands on at a gap of any size, as Botes and Siepman do. Either line at 1.30 caps its confidence.

Code: `src/trading/indicators/vortex.py, in VortexIndicator.compute`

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

## The deepest fall of held value

Each row reads his trade record and the recorded five-minute candles from 12 April to 25 December, in the build of 26 December. Units held are the buys less the sales in his trade record, in order, from the asset's first trade from 12 April. Held value is units held times a candle close. The running peak is the highest held value up to a close. Each row reads every recorded close from the asset's first trade to its last recorded close up to 25 December. It gives the first and the last day. It gives the deepest fall below a running peak: the day of the peak and the day of the low. It also gives how far the held value, the close and the units held moved from that peak to that low.

Code: `tools/build_product_manual.py, in deepest_fall`; `tools/build_product_manual.py, in fall_lines`

| Asset | Closes read | From | To | Peak | Low | Held value, low against peak | Close, low against peak | Units held, low against peak |
| --- | ---: | --- | --- | --- | --- | ---: | ---: | ---: |
| A01 | 69,647 | 21 Apr | 22 Dec | 23 Apr | 27 Jun | 100.0% lower | 79.5% lower | 100.0% fewer |
| A02 | 68,085 | 22 Apr | 25 Dec | 22 Apr | 23 Apr | 100.0% lower | 3.9% higher | 100.0% fewer |
| A03 | 62,970 | 9 May | 22 Dec | 14 Jul | 17 Jul | 30.2% lower | 54.6% lower | 53.9% more |
| A04 | 52,923 | 29 May | 24 Dec | 1 Dec | 4 Dec | 25.4% lower | 23.3% lower | 2.8% fewer |
| A05 | 70,291 | 24 Apr | 25 Dec | 5 Jun | 16 Jul | 96.0% lower | 52.8% higher | 97.4% fewer |
| A06 | 68,634 | 24 Apr | 22 Dec | 9 Dec | 9 Dec | 47.8% lower | 17.0% lower | 37.1% fewer |
| A07 | 59,489 | 3 May | 23 Dec | 7 May | 7 May | 19.7% lower | 11.2% lower | 9.5% fewer |
| A08 | 68,904 | 23 Apr | 20 Dec | 23 Apr | 24 Apr | 55.8% lower | 7.8% lower | 52.1% fewer |
| A09 | 67,834 | 27 Apr | 22 Dec | 23 May | 29 Jun | 84.0% lower | 12.7% lower | 81.6% fewer |
| A10 | 70,375 | 12 Apr | 21 Dec | 22 Apr | 29 Apr | 92.9% lower | 5.4% lower | 92.5% fewer |
| A11 | 47,028 | 13 Jul | 25 Dec | 14 Sep | 28 Oct | 45.4% lower | 3.5% higher | 47.3% fewer |
| A12 | 68,973 | 27 Apr | 24 Dec | 15 Oct | 14 Nov | 24.7% lower | 38.0% lower | 21.4% more |
| A13 | 65,784 | 9 May | 24 Dec | 15 Nov | 3 Dec | 22.5% lower | 15.9% higher | 33.1% fewer |
| A14 | 70,743 | 23 Apr | 25 Dec | 26 Apr | 28 Apr | 53.7% lower | 3.3% lower | 52.2% fewer |
| A15 | 70,020 | 23 Apr | 22 Dec | 26 Nov | 3 Dec | 16.5% lower | 16.3% lower | 0.2% fewer |
| A16 | 68,073 | 2 May | 24 Dec | 4 Jun | 25 Jun | 20.1% lower | 4.6% lower | 16.3% fewer |
| A17 | 66,162 | 7 May | 23 Dec | 8 May | 12 May | 22.5% lower | 1.0% lower | 21.7% fewer |
| A18 | 65,562 | 23 Apr | 7 Dec | 24 Apr | 7 May | 76.1% lower | 2.6% lower | 75.5% fewer |
| A19 | 35,492 | 9 Aug | 25 Dec | 2 Dec | 3 Dec | 44.3% lower | 18.5% lower | 31.6% fewer |
| A20 | 30,496 | 9 Aug | 20 Dec | 9 Aug | 9 Aug | 47.8% lower | 47.8% lower | the same |
| A21 | 68,764 | 24 Apr | 19 Dec | 30 Oct | 15 Nov | 18.2% lower | 22.2% lower | 5.2% more |
| A22 | 69,843 | 25 Apr | 23 Dec | 22 Aug | 15 Nov | 16.7% lower | 41.0% lower | 41.1% more |
| A23 | 70,741 | 23 Apr | 25 Dec | 24 Apr | 14 May | 52.9% lower | 4.9% higher | 55.1% fewer |
| A24 | 48,064 | 8 Jul | 25 Dec | 27 Oct | 28 Oct | 39.5% lower | 30.3% higher | 53.5% fewer |
| A25 | 65,374 | 9 May | 22 Dec | 31 Oct | 14 Nov | 24.7% lower | 25.0% lower | 0.5% more |
| A26 | 44,917 | 13 Jul | 24 Dec | 30 Nov | 30 Nov | 44.4% lower | 21.4% lower | 29.3% fewer |
| A27 | 60,180 | 29 May | 24 Dec | 29 May | 30 May | 17.5% lower | 13.1% higher | 27.0% fewer |
| A28 | 60,227 | 29 May | 25 Dec | 4 Dec | 11 Dec | 17.2% lower | 7.2% lower | 10.8% fewer |
| A29 | 48,774 | 7 Jul | 24 Dec | 23 Nov | 3 Dec | 28.2% lower | 10.0% lower | 20.2% fewer |
| A30 | 59,585 | 29 May | 22 Dec | 5 Jun | 5 Jun | 17.8% lower | 14.4% lower | 3.9% fewer |
| A31 | 60,073 | 29 May | 24 Dec | 1 Dec | 5 Dec | 20.5% lower | 21.2% lower | 1.0% more |
| A32 | 44,429 | 23 Jul | 25 Dec | 7 Nov | 12 Nov | 19.3% lower | 19.8% lower | 0.7% more |
| A33 | 36,008 | 22 Aug | 25 Dec | 5 Dec | 9 Dec | 18.5% lower | 16.3% higher | 30.0% fewer |
| A34 | 44,552 | 23 Jul | 25 Dec | 22 Aug | 30 Aug | 18.3% lower | 18.3% lower | the same |
| A35 | 35,498 | 13 Jul | 24 Dec | 4 Dec | 4 Dec | 20.4% lower | 20.4% lower | the same |
| A36 | 42,734 | 23 Jul | 19 Dec | 21 Aug | 30 Aug | 15.6% lower | 10.2% lower | 6.0% fewer |
| A37 | 43,861 | 23 Jul | 23 Dec | 28 Nov | 30 Nov | 37.9% lower | 51.6% lower | 28.3% more |
| A38 | 38,627 | 23 Jul | 21 Dec | 17 Dec | 20 Dec | 23.0% lower | 4.5% higher | 26.3% fewer |
| A39 | 22,509 | 4 Oct | 21 Dec | 5 Nov | 12 Nov | 18.1% lower | 11.3% lower | 7.7% fewer |
| A40 | 16,637 | 27 Oct | 25 Dec | 29 Nov | 29 Nov | 76.3% lower | 1.5% higher | 76.6% fewer |
| A41 | 1 | 19 Dec | 19 Dec | none | none | no fall | no fall | no fall |
| A42 | 1 | 20 Dec | 20 Dec | none | none | no fall | no fall | no fall |
| A43 | 1 | 20 Dec | 20 Dec | none | none | no fall | no fall | no fall |
| A44 | 1,321 | 20 Dec | 24 Dec | 22 Dec | 24 Dec | 25.3% lower | 7.2% lower | 19.5% fewer |
| A45 | 765 | 20 Dec | 22 Dec | 20 Dec | 22 Dec | 62.9% lower | 62.9% lower | the same |

A Scrum sells the held value above the Target Balance, so a sale lowers the held value as a falling price does. A Fold raises it. The held value moves as the close and the units held move together. Fewer units held at the low show that the bot's sales made part of the fall. More units held show that its buys added units as the price fell.

In his trade record and candles of 12 April to 25 December, the held value falls below a running peak on 42 of 45 assets. The other 3 hold one recorded close each in the same records, so no fall shows. In those records, at the low, the units held read fewer than at the peak on 30 assets, more on 8, the same on 4. On A01 and A02, the sales in his trade record sold every unit, so the held value falls to nothing. In the same candles, the close falls most from a peak to its low on A01.

## Where the bot holds fewer units than HODL

Each row reads an asset where HODL holds more units than the bot in the section "HODL against the bots". HODL leads at both ends of its range, or at one end. It reads his trade record, the gate log and the recorded candles from 12 April to 25 December. HODL's units over the bot's units are two parts multiplied. The first part is the last close over the mean price HODL paid a unit, fee included. The second part is HODL's money in over the bot's held value at that close. A part above 1 puts HODL ahead. The last close is the asset's last recorded candle close up to 25 December. HODL's money in follows the first buy in his trade record and the Target Balance readings in the gate log. The row gives its first and last day. The bot's last buy, and the sales after it, come from his trade record.

Code: `tools/build_product_manual.py, in fewer_causes`; `tools/build_product_manual.py, in cause_lines`

| Asset | HODL's units against the bot's | HODL's money in | Last close against HODL's mean buy price | Bot's held value against HODL's money in | Bot's last buy | Sales after it | Cause |
| --- | --- | --- | ---: | ---: | --- | ---: | --- |
| A05 | more | 24 Apr to 4 Aug | 54.1% higher to 191.3% higher | 23.7% higher | 23 Dec | 3, to 25 Dec | the price rose |
| A11 | more | 13 Jul to 3 Aug | 159.9% higher to 564.6% higher | 26.9% higher | 24 Dec | 3, to 25 Dec | the price rose |
| A13 | more | 9 May to 5 Aug | 74.4% higher to 197.7% higher | 25.6% higher | 21 Dec | 3, to 24 Dec | the price rose |
| A28 | fewer to more | 29 May to 4 Aug | 0.2% lower to 22.9% higher | 9.0% higher | 11 Dec | 3, to 25 Dec | undated money in; the price rose |
| A29 | more | 7 Jul to 3 Aug | 63.0% higher to 108.7% higher | 26.3% higher | 23 Dec | 4, to 24 Dec | the price rose |
| A42 | more | 20 Dec | 0.9% lower | 1.7% lower | 20 Dec | 0 | one buy, below the opening Target Balance |
| A43 | more | 20 Dec | 0.7% lower | 0.9% lower | 20 Dec | 0 | one buy, below the opening Target Balance |
| A44 | more | 20 Dec | 50.5% higher | 0.1% lower | 20 Dec | 3, to 24 Dec | the price rose; one buy, below the opening Target Balance |

Each cause names a part that puts HODL ahead at every end of its range where it leads.

- **The price rose.** The last close stands above the mean price HODL paid a unit. A Scrum sells the held value above the Target Balance, so after a rise the bot holds its Target Balance in fewer units. HODL keeps the units it bought lower.
- **One buy, below the opening Target Balance.** The bot made one buy, which with its fee came to less than the opening reading. HODL buys that reading in full.
- **Less held value than the money in.** The bot's held value at the last close stands below HODL's money in.
- **Undated money in.** The gate log cannot date part of HODL's money in. HODL then holds more units only at the end of its range that buys that part at the lowest recorded price.

In his trade record, gate log and candles of 12 April to 25 December, the price rose on 6 of these 8 assets. On 5 of them, it rose at both ends of HODL's range. On A28, it rose only at the end that buys the undated money in at the lowest recorded price. On A42 and A43, the bot made one buy, on 20 December, below the opening Target Balance in the gate log. On both, the last close in the candles stands below the mean price HODL paid. A44 carries both causes. No change to a setting, a gate or a voter follows from these readings. A back test he runs in the Simulator measures any such change.

## The Department Leads' reading

The ten Department Leads are aspects of the TA Archetype. Each is a fictional reviewer with one domain of the published trading canon. Each reads this report and the current code in its own simulated voice. The voice and the verdict are simulated. The figures and the code citations are not. Each last reading quotes Part 6, the legacy manual's Department Leads Review, with its status. Each figure names its source in parentheses: a reading of this report, or of the full report. The full report names markets and stays private. A push-back that no record measures reads not measured, and names a back test he runs in the Simulator as the reading that measures it.

### L1, Market Structure Lead

Accumulation phases, composite demand, structural reads.

*"The footprint still votes as one cell, it reads both sides alike now, and the spring I was closed with has no caller."*

- **Last reading, Part 6.** Pushed back: “volume signals were not composed into a volume-confirmed spring test”. Status: “CLOSED”. It closed with “a spring composite detector (OBV divergence, Landing Strip, band position under 0.2, and a test of swing-low support with a snapback)”.
- **Satisfied now.** The bots' records of 26 November to 17 December hold 455 automatic buys (this report: where the automatic trades filled). Of those buys, 59% filled at or past the lower band.
- **Improved since.** New Trading Rule 1 reads each candle's own colour before a trade, `src/trading/gate_chain.py, in CandleColourGate`. It was added on 3 December. In the gate records of 6 to 17 December, it alone held 35 scrum reads and 1,635 fold reads inside the zone (this report: what held a trade).
- **Pushes back.** No gate or voter reads a spring, `src/trading/gate_chain.py, in build_scrumming_fold_chain`. The spring detector the code held is kept outside the program (this report: the reversal detectors). Whether Wyckoff's spring, with the upthrust as its mirror, would leave the bots holding more units is not measured. A back test he runs in the Simulator measures it.
- **Improved since.** The volume score scores each one-sided term's twin, `src/trading/indicators/volume.py, in VolumeAnalysis.compute`: the buying climax beside the capitulation, and the weak decline beside the weak rally.

### L2, Volatility Bands Lead

Envelopes, bandwidth, percent-position, confirmation discipline.

*"At last you sell at my upper band and buy at my lower one. Now measure the zone in band widths, not in percent of price."*

- **Last reading, Part 6.** Pushed back: “no W-bottom or M-top detector”. Status: “CLOSED”. It closed with “double-bottom and double-top detectors with a neckline-break confirmation”.
- **Satisfied now.** The bots' records of 26 November to 17 December hold 373 automatic sales and 455 automatic buys (this report: where the automatic trades filled). Of those sales, 72% filled at or past the upper band. Of those buys, 59% filled at or past the lower band. The middle sale filled 0.082 band widths past the upper band, and the middle buy 0.037 past the lower band.
- **Improved since.** The export's fills moved onto the band month by month (this report: the export's fills by month). In the venue export, the middle sale went from 0.147 band widths inside the upper band in April to 0.065 past it in November. The middle buy went from 0.237 inside to 0.002 past.
- **Improved since.** Band pace holds a band touch while the band races, `src/trading/gate_chain.py, in BandPaceGate`. It was added on 30 November. Alone, in the gate records of 6 to 17 December, it held 997 fold reads (this report: what held a trade).
- **Pushes back.** BB Tolerance is a share of the price, not of the band width, `src/trading/container/config.py, in BotConfig`. Whether a tolerance in band widths would bring the fills closer to the bands is not measured. A back test he runs in the Simulator measures it.
- **Pushes back.** Band pace has no scrum twin: it holds no scrum read (this report: what held a trade). The operator's ruling keeps it so: a scrum at or past the upper band fires at once, however fast the band moves (this report: the gate twins).
- **Pushes back.** No gate in either chain reads a W-bottom or an M-top: `src/trading/gate_chain.py, in build_scrumming_scrum_chain` and `build_scrumming_fold_chain`. The detectors the code held are kept outside the program (this report: the reversal detectors). Whether Bollinger's W-bottom and M-top would leave the bots holding more units is not measured. A back test he runs in the Simulator measures it.

### L3, Mean Reversion Lead

Regime-conditional mean reversion, precondition filters, context gates.

*"Your regime gates are built, and not one of them decided a trade. The band decides, and my preconditions stand behind it."*

- **Last reading, Part 6.** Pushed back: “no named detector for an "Anti" reversal after a fresh trend leg”. Status: “closed by construction”, by “the Efficiency Ratio regime gate”.
- **Satisfied now.** Zone timing holds a trade inside the zone while the vote reads the price going deeper, `src/trading/gate_chain.py, in ZoneTimingGate`. It was added on 27 November.
- **Improved since.** The continuing trend gate holds a band touch while the band walks, `src/trading/gate_chain.py, in ContinuingTrendGate`. A walk is two newest closed candles that touch the band, the newer with the larger body. The gate was added on 9 December. A fresh trend leg along the band now waits for a touching candle that loses momentum. In the gate records of 6 to 17 December, the gate alone held 24 scrum reads and 159 fold reads (this report: what held a trade).
- **Pushes back.** The gate records of 6 to 17 December hold 67,476 chain reads (this report: what held a trade). In them, every refusal by ADX trend suppression came on a read the band proximity gate also refused. The same holds for every refusal by the Efficiency Ratio regime. In those records that is 9,634 and 8,086 refusals, and none of them decided a trade (full report: the gates that never decided).
- **Pushes back.** Both regime gates now stand in both chains, at the same levels on each side, `src/trading/gate_chain.py, in ZONE_RELEASED_GATES`. Part 6 placed the Efficiency Ratio on the fold side. Inside the zone, the band zone release lets a Fold through both, as it lets a Scrum through them (this report: the gate twins). Whether the two on the fold side change any Fold is not measured. A back test he runs in the Simulator measures it.

### L4, Oscillators Lead

Momentum oscillators, ATR, trend-strength indices.

*"Twelve voices, and the levels follow the canon now. What each weight is worth is not measured yet."*

- **Last reading, Part 6.** Status: “FULLY CLOSED”, with “three voters added (MACD histogram, Keltner band position, Stochastic RSI extreme)”. Still open: “MACD weight 1.2 unjustified for a lagging confirmer; RSI and Stochastic RSI overlap unmeasured; Vortex exhaustion thresholds hard-coded; the Kaufman ER voter abstains in its most useful regime; eight voters have no direct gate; the volume voter folds its sub-indicators into one cell”.
- **Satisfied now.** Eleven voters compute their published formula to the last digit (this report: the maths). Supertrend differs only in the ten bars after its seed. `src/trading/scrumming_bot.py, in ScrummingBot.tick` hands ADX, Kaufman ER and Z-Score each to a gate of its own.
- **Improved since.** The bar zone timing waits at comes from the voters' own weights, `src/trading/vote_boost.py, in zone_timing`. It sits just above the two heaviest voters' share of the voted weight, times one plus the zone boost. It was added on 27 November.
- **Pushes back.** MACD still weighs 1.2, `src/trading/ta_engine.py, in DEFAULT_WEIGHTS`. Whether any voter's weight moves where the bots fill is not measured. A back test he runs in the Simulator measures it.
- **Pushes back.** The overlap of RSI and Stochastic RSI is still not measured. The reading is the share of fired trades at which the two voted the same way. Its source is the voting records of 14 June to 17 December.
- **Improved since.** Stochastic RSI votes at the published levels, 20 and 80, with 50 the centerline, `src/trading/indicators/stochastic_rsi.py, in StochasticRSI.compute`.
- **Pushes back.** Vortex reads the side VI+ stands on at a gap of any size, `src/trading/indicators/vortex.py, in VortexIndicator.compute`, and caps either line at 1.30 alike. The 1.30 ceiling, the 0.70 floor and the 0.05 rise in the gap that grades its confidence are still the code's own numbers.
- **Pushes back.** The bots' voting records of 14 June to 17 December hold Kaufman ER's votes at fired trades (this report: the twelve voters). It pointed neither way at 57% of fired sales and 55% of fired buys. That is the remainder after its turn and further shares.
- **Pushes back.** Eight voters still have no gate of their own: Vortex, MACD, Stochastic RSI, Ichimoku, Volume, Slingshot, Supertrend and RSI. Volume still folds its signals into one vote. No Keltner band position voter is among the twelve in `DEFAULT_WEIGHTS`. The one Part 6 printed was never built: no commit adds or removes one. The initial upload names the three voters that phase added as Kaufman ER, Supertrend and Z-Score.

### L5, Tail Risk Lead

Fat-tail discipline, anti-fragility, asymmetric payoff design.

*"In his trade record and gate log of 12 April to 25 December, HODL holds fewer units than the bot on 36 of 45 assets, and on each of those the bot's buys less its sales come to more than HODL's money in. Eight months cannot show a fall that comes once in several years."*

- **Last reading, Part 6.** Pushed back: “one-year windows cannot show multi-year tails”. Status: “CLOSED”. It closed with “a rolling three-year report across three markets”.
- **Satisfied now.** HODL buys each first buy and each Target Balance increase on its date, from his trade record and gate log of 12 April to 25 December. At each asset's last recorded candle close, HODL holds less value than the bots at both ends of its range, and the bots' buys less their sales come to more than HODL's money in (this report: HODL against the bots). It holds fewer units than the bot on 36 of the 45 assets, and on each of those the bot's buys less its sales come to more than HODL's money in. The circuit breaker stands in both chains, `src/trading/gate_chain.py, in CircuitBreakerGate`.
- **Improved since.** The HODL comparison reads 45 assets, not three markets, from his trade record and gate log of 12 April to 25 December. It counts every Target Balance change as money in except a return from an Extractor Tranche, and each later HODL buy pays the bot's own buy fee rate (this report: HODL against the bots).
- **Improved since.** The deepest fall of each asset's held value below its running peak is now measured (this report: the deepest fall of held value). It reads his trade record and the five-minute candles of 12 April to 25 December. In those records, the held value falls below a running peak on 42 of the 45 assets. At the low, the units held read fewer than at the peak on 30 of them. On those 30, the bot's sales made part of the fall.
- **Improved since.** Each asset where HODL holds more units than the bot now carries its cause (this report: fewer units than HODL). The cause reads his trade record, gate log and candles of 12 April to 25 December. In those records the price rose on 6 of the 8. On A42 and A43, the bot's one buy came to less than the opening Target Balance.
- **Pushes back.** The gate log cannot date 45 of the 66 Target Balance changes from 12 April to 25 December (this report: HODL against the bots). For each, HODL is a range between the highest and the lowest recorded price where the log is silent. The diagnostics logs of 13 to 25 December hold no Extractor Tranche return line, so 13 changes not in whole cents stay in the money in. On 2 assets, the first buy sits above the first Target Balance reading, so the records cannot settle their money in. On 7 assets, HODL holds more units than the bot at both ends of its range, and on each of them the bot's buys less its sales come to less than HODL's money in.
- **Pushes back.** The export runs from 12 April to 17 December. Eight months is shorter than the one-year window Part 6 objected to. The deepest falls read the same eight months of his trade record and candles. A fall that comes once in several years is not in them. A Scrum's sale lowers the held value as a falling price does, so a deepest fall is not a loss.

### L6, Systematic Discipline Lead

Trend following, mechanical rules, trader-psychology regulation.

*"Fixed rules hold more trades than the vote does. That is discipline written into the equations."*

- **Last reading, Part 6.** Pushed back: “no classical trend-following primitives (MA crossover, Donchian channels, channel breakout)”. Status: “deliberately not built; it would be a second trading system inside the same engine”.
- **Satisfied now.** In the gate records of 6 to 17 December, the interval alone held 1,152 scrum and 2,770 fold reads inside the zone (this report: what held a trade). New Trading Rule 1 alone held 35 and 1,635. The vote alone held 16 and 206.
- **Improved since.** Two rules are fixed tests of the candles: `src/trading/gate_chain.py, in CandleColourGate`, added on 3 December, and `ContinuingTrendGate`, added on 9 December.
- **Pushes back.** The decision not to build trend following stands, and so does the objection. Vortex, Ichimoku and Supertrend only vote, and ADX also stands as a gate, `src/trading/gate_chain.py, in ADXTrendSuppressionGate`. The bots' voting records of 14 June to 17 December hold their votes at fired trades (this report: the twelve voters). The four pointed further into the move at 82% to 90% of those trades. Whether a wait while three or more of them point into the move would leave the bots holding more units is not measured. A back test he runs in the Simulator measures it.

### L7, Capital Allocation Lead

Position sizing, risk-first design, asymmetric reward to risk.

*"The opposing-distance rule is the strongest defence you run. Inside the zone it holds more fold reads than any other rule."*

- **Last reading, Part 6.** Pushed back: “no stop-loss orders”. Status: “deliberately not built; a hard stop would sell units the price floor is designed to carry through a drawdown”.
- **Satisfied now.** The Minimum Opposing Trade Distance is `src/trading/gate_chain.py, in HysteresisGate`. In the gate records of 6 to 17 December, it alone held 681 scrum reads and 4,670 fold reads inside the zone (this report: what held a trade). That is more than any other hold. The position ceiling holds a fold at the ceiling, `src/trading/gate_chain.py, in SmartCeilingGate`.
- **Improved since.** No code this report can date after the last reading. The evidence is new, from his trade record and gate log of 12 April to 25 December (this report: HODL against the bots). In them, HODL, buying each first buy and each Target Balance increase on its date, holds fewer units than the bot on 36 of 45 assets, and on each of those the bot's buys less its sales come to more than HODL's money in.
- **Pushes back.** The decision not to build hard stops stands, and so does the objection. What the opposing distance costs in the Scrums and Folds it holds back is not measured. A back test he runs in the Simulator measures it.

### L8, Empirical Validation Lead

Measured edge, pattern performance records, and testing a change on a later window than the one that chose it.

*"Good: nothing on this page claims a gain. A gain is what a back test shows, on a window the change never saw."*

- **Last reading, Part 6.** Pushed back: “a 94.9% battery win rate is too clean without out-of-sample periods and assets”. Status: “CLOSED”. It closed with “an out-of-sample battery split at a cut date across 11 scenarios”.
- **Satisfied now.** Each figure on this page reads his records, his logs, the venue export or the candles, and names its dates beside it.
- **Improved since.** Part 6 closed this Lead with a caveat: the battery's engine “did not yet read ADX and the Efficiency Ratio”. Both gates now stand in the bots' own scrum and fold chains: `src/trading/gate_chain.py, in build_scrumming_scrum_chain` and `build_scrumming_fold_chain`.
- **Pushes back.** No change to the indicators, their weights or the gate settings has a measured gain. A back test he runs in the Simulator measures each one, on a later window than the one that chose it. The Simulator's own logs carry that reading.

### L9, Multi-Timeframe Lead

Multi-scale gating, alignment, trader discipline.

*"One screen again. This report reads five-minute candles, so it cannot tell me whether the tide agreed with the ripple."*

- **Last reading, Part 6.** Pushed back: “two phantom timeframes, not three”. Status: “closed”, by “a 30m phantom and a 2-of-3 agreement rule”.
- **Satisfied now.** The higher-timeframe defer stands in both gate chains. It holds a Scrum while the 15-minute trend points up, and a Fold while it points down (this report: trades against the trend).
- **Improved since.** No code this report can date after the last reading.
- **Pushes back.** The fill readings use five-minute candles only (this report: the opening). The higher-timeframe gate is not among the holds that stood alone inside the zone. That table reads the gate records of 6 to 17 December (this report: what held a trade). The console logs of 23 and 24 December show each of the 45 bots starting with its Phantom Bot off, so the defer holds nothing. Whether a wait on the 15-minute trend would leave the bots holding more units is not measured. A back test he runs in the Simulator measures it.

### L10, Grand Advisor

The line of least resistance, pyramiding with conviction.

*"Your bots buy against the line of least resistance by design, and they hold more for it. That is patience, not conviction."*

- **Last reading, Part 6.** Pushed back: “the line is best read from tape and order-book depth, and Acervator reads candles and band positions”. Status: “deliberately not built at retail scale”.
- **Satisfied now.** From his trade record and gate log of 12 April to 25 December, HODL buys each first buy and each Target Balance increase on its date. At each asset's last recorded candle close, the bots hold more value than HODL at both ends of its range, and their buys less their sales also come to more than HODL's money in (this report: HODL against the bots).
- **Improved since.** A buy that touches the lower band now waits while the band walks, `src/trading/gate_chain.py, in ContinuingTrendGate`. It was added on 9 December.
- **Pushes back.** The decision not to read tape or order-book depth stands, and so does the objection. The bots' voting records of 14 June to 17 December hold the votes at fired trades (this report: the twelve voters). The trend readers pointed further into the move at most of them: ADX at 90% of sales and 86% of buys, and Vortex at 86% and 82%. Whether a Fold bought while the trend readers still point down costs units is not measured. A back test he runs in the Simulator measures it.

### Across the ten

- **The band decides.** L2, L3, L4 and L9 meet one fact: six gates never decided a trade (this report: what held a trade). In the gate records of 6 to 17 December, the vote alone held 16 scrum and 206 fold reads inside the zone. No lever has a measured gain, and a back test he runs in the Simulator measures each one.
- **Built and not reached.** The spring (L1), the W-bottom and the M-top (L2) the code held are kept outside the program, and no chain reads them. The Keltner band position voter Part 6 printed (L4) was never built. No chain holds a wait on the four trend indicators (L6, L10). The defer on the 15-minute trend holds nothing while the Phantom Bots are off (L9). Whether any of them would leave the bots holding more units is not measured.
- **Mirrors.** One reading has no twin on the other side of the market. Band pace stands on the fold side only, by the operator's ruling (L2). The volume score now scores each term's twin (L1), and ADX and the Efficiency Ratio stand on both sides (L3).
- **Measurement.** Every figure on this page reads his records, his logs, the venue export or the candles (L8). A gain from any change is measured only by a back test he runs in the Simulator, read from the Simulator's own logs (L7, L8). The window is eight months, and the deepest fall of held value reads the same eight months (L5).
- **The outcome.** HODL buys each first buy and each Target Balance increase on its date, from his trade record and gate log of 12 April to 25 December. At each asset's last recorded candle close, HODL holds less value than the bots at both ends of its range, and the bots' buys less their sales come to more than HODL's money in (this report: HODL against the bots). In the same records, HODL holds fewer units than the bot on 36 of 45 assets and more on 7. It holds the same units on 1, and its range spans the bot on 1. The bot's buys less its sales come to more than HODL's money in on each of the 36, less on the 7 and on the 1 it spans, and the same on the 1 it matches. The gate log cannot date 45 of its 66 Target Balance changes. The same records name the cause on each of the 8 assets where HODL holds more units at one end or both. The price rose on 6, and on 3 the bot made one buy below the opening Target Balance (this report: fewer units than HODL).

## What this page does not claim

This page claims no gain for any change to the indicators, their weights or the gate settings. A back test he runs in the Simulator, read from the Simulator's own logs, measures each one. Each reading of the candles takes one price per five-minute candle. The fills of 26 November to 17 December read the band each bot recorded when it fired. The monthly rows read the five-minute band the VWAP charts draw. HODL's figures read units at one price per asset and are not profit. HODL's first buy is the bot's own, fee included, and each later HODL buy pays the bot's own buy fee rate. A deepest fall reads held value, units held times each close. A Scrum's sale lowers it as a falling price does, so a deepest fall is not a loss. A cause names what his records show, and it measures no change. A Lead's voice and verdict are simulated; its figures and code citations are not.
