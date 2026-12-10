# VWAP Charts and Trade Grading

Reference. What a year of live fills measures, how the volume-weighted average
price is drawn from it, and what the platform's own grading and gate logs add
to a fill.

The fill record is the operator's own venue export. It is not committed to this
repository and no row of it is reproduced anywhere in this manual. Every figure
below is an aggregate over that record.

## The record behind the charts

The export holds 5,709 physical rows and 5,705 body rows. 5,661 of the body
rows are fills.

Body rows by transaction type: Advanced Trade Buy 3,189; Advanced Trade Sell
2,472; Reward Income 16; Deposit 15; Buy 8; Sell 4; Withdrawal 1.

44 body rows carry no fill, and each one is accounted for by name: 16 Reward
Income, 15 Deposit, 12 USDC cash legs of a trade priced elsewhere, and 1
Withdrawal. Nothing is dropped without a reason that says what it was.

40 distinct assets appear in the record. USD and USDC are quote currencies,
which leaves 38 charted bases, one for each bot in the fleet, and each of the
38 has fills of its own.

Fills per asset, most to fewest: A01 900, A02 495, A03 459, A04 322, A05
261, A06 230, A07 226, A08 220, A09 196, A10 191, A11 178, A12 159, A13
147, A14 141, A15 124, A16 124, A17 119, A18 119, A19 113, A20 87, A21 83,
A22 80, A23 77, A24 75, A25 74, A26 73, A27 73, A28 66, A29 63, A30 58,
A31 25, A32 24, A33 23, A34 23, A35 16, A36 6, A37 6, A38 5. Those 38
counts sum to 5,661, the fill total above.

## Subtotal is the price

A row carries both a Subtotal and a Total, and only one of them belongs in a
VWAP. On every row the absolute quantity times the price equals the absolute
Subtotal to within 5e-6. Total is that same figure plus the fee.

A fee is a transaction cost, not a price. Fee drag measures between 0.92 and
1.20 percent per asset, so a VWAP built on Total would sit roughly that far
above the price the venue actually filled at, on every buy in the record.

## How a VWAP is computed here

The running figure is a streaming sum of price times quantity over a streaming
sum of quantity, both carried as floats. The price is the export's Price at
Transaction column. The generator never reads Subtotal, and it does not need
to. The section above measures quantity times price against Subtotal and finds
the two equal to within 5e-6.

Run against the same rows with Python's exact `Fraction`, the two paths agree
to 3.63e-15 across 26 assets, so the float path loses nothing a chart can show.

One control separates a weighted mean from an unweighted one. One unit bought
at $10 and three at $20 give 17.50 by hand, and both the float path and the
`Fraction` path return 17.50. An unweighted mean of the two prices returns
15.00. An implementation that forgot to weight by quantity would open a gap of
2.50 on that case rather than pass unnoticed.

## What the combined chart plots

Each asset has a chart of its running buy VWAP against time. The line is the
trajectory of the average as accumulation proceeds, and the shape of that
trajectory is the reading.

Two metrics run through this part and they answer different questions. The
trajectory answers what the units now held cost on average, and it keeps moving
while the position is open. The sell-over-buy ratio answers whether the trades
already closed sold above what they cost, and it is one settled figure per asset
across the whole record. One reads the position, the other reads the realised
trades. This part carries both, and neither stands in for the other.

The combined chart indexes every asset to its own first buy VWAP and plots the
running buy VWAP divided by that first value, so an asset priced in cents and
an asset priced in thousands share one axis and one scale.

Of the eight assets with the most fills, six trend down to between 0.4 and 0.6.
A05 and A04 trend up.

Read the line as what it is. A falling running buy VWAP says the average cost
of the base units now held fell as more were bought. It is not profit. It does
not become profit until units are sold, and the index carries no sale in it at
all.

![The running buy VWAP of the eight assets with the most fills, each divided by its own first buy VWAP.](figures/vwap_combined.png)

The eight lines are the eight assets with the most fills. Each one is that
asset's running buy VWAP divided by its own first buy VWAP, which puts A10 at
5.71e-06 and A05 at 359.67 on one axis and one scale. The rule at 1.0 marks the
first value. The legend names the asset and its fill count in three columns.
The note under the axis reads:

```
38 charted bases. USD and USDC are excluded as quote currencies.
```

Now: the legend sits below the plot, in four columns, and covers no line (`tools/build_product_manual.py, in _draw_combined`).

Five pens carry the eight lines. The chart takes the series palette from
`tools/design_system.py` and keeps only the colours reaching a contrast ratio of
3.0 against the page background. Five of the eight qualify. The five run solid
for the first five assets and dashed for the last three.

| Series colour | Contrast on the page background | In the chart |
| --- | ---: | --- |
| #000000 | 21.00 | yes |
| #0072B2 | 5.19 | yes |
| #D55E00 | 3.87 | yes |
| #009E73 | 3.42 | yes |
| #CC79A7 | 3.06 | yes |
| #56B4E9 | 2.31 | no |
| #E69F00 | 2.25 | no |
| #F0E442 | 1.32 | no |

Measured over the same 5,661 fills, the eight lines end here:

| Asset | Fills | First buy VWAP | Final buy VWAP | Final index |
| --- | ---: | ---: | ---: | ---: |
| A01 | 900 | 1.5915 | 0.672605 | 0.423 |
| A02 | 495 | 0.10842 | 0.044733 | 0.413 |
| A03 | 459 | 0.11868 | 0.035741 | 0.301 |
| A04 | 322 | 0.2478 | 0.298528 | 1.205 |
| A05 | 261 | 359.67 | 485.048 | 1.349 |
| A06 | 230 | 0.01581 | 0.006453 | 0.408 |
| A07 | 226 | 0.05537 | 0.032580 | 0.588 |
| A08 | 220 | 0.0508 | 0.022611 | 0.445 |

Six of the eight end below 1.0 and two end above it. Of the six, five land
between 0.408 and 0.588, and A03 lands at 0.301.

## The buy and sell ratio

The second metric is one figure per asset: the sell VWAP divided by the buy
VWAP, across every fill in the record. Above 1.000 the average sale price beat
the average buy price. Below it the average sale came in under the average cost.
The figure reads how the closed trades performed, and nothing else.

No chart needs redrawing for it. Every per-asset chart already carries both
lines, and the ratio is where the two of them finish: the sell line's last value
over the buy line's last value. Both averages come from the same two columns as
the charts, the export's Price at Transaction and its Quantity Transacted. Each
side keeps its own pair of sums, so neither average pulls on the other.

Of the 38 charted bases, 35 have enough fills on both sides for the figure to
mean anything. 23 of those finish above 1.000 and 12 below, and none lands
exactly on it. A29 is the highest at 1.351 and A20 the lowest at 0.879.

| Asset | Buys | Sells | Buy VWAP | Sell VWAP | Ratio |
| --- | ---: | ---: | ---: | ---: | ---: |
| A01 | 538 | 362 | 0.672605 | 0.610801 | 0.908 |
| A02 | 265 | 230 | 0.044733 | 0.0453964 | 1.015 |
| A03 | 275 | 184 | 0.0357413 | 0.040867 | 1.143 |
| A04 | 143 | 179 | 0.298528 | 0.328486 | 1.100 |
| A05 | 140 | 121 | 485.048 | 536.675 | 1.106 |
| A06 | 138 | 92 | 0.00645325 | 0.00627872 | 0.973 |
| A07 | 155 | 71 | 0.0325805 | 0.0317443 | 0.974 |
| A08 | 140 | 80 | 0.0226113 | 0.0212018 | 0.938 |
| A09 | 113 | 83 | 1.38181 | 1.34298 | 0.972 |
| A10 | 104 | 87 | 5.98261e-06 | 6.10717e-06 | 1.021 |
| A11 | 75 | 103 | 0.0297901 | 0.036577 | 1.228 |
| A12 | 98 | 61 | 0.00762374 | 0.00758363 | 0.995 |
| A13 | 69 | 78 | 14.6904 | 15.4413 | 1.051 |
| A14 | 95 | 46 | 1996.6 | 2047.62 | 1.026 |
| A15 | 95 | 29 | 68918 | 68393.6 | 0.992 |
| A16 | 69 | 55 | 242.103 | 238.855 | 0.987 |
| A17 | 66 | 53 | 0.36133 | 0.38167 | 1.056 |
| A18 | 82 | 37 | 1.39501 | 1.40129 | 1.005 |
| A19 | 57 | 56 | 0.00276124 | 0.00283892 | 1.028 |
| A20 | 32 | 55 | 0.0336835 | 0.0296231 | 0.879 |
| A21 | 43 | 40 | 9.06192 | 9.27909 | 1.024 |
| A22 | 43 | 37 | 0.0881513 | 0.0882367 | 1.001 |
| A23 | 43 | 34 | 82.9528 | 83.4024 | 1.005 |
| A24 | 47 | 28 | 0.0116845 | 0.0116532 | 0.997 |
| A25 | 41 | 33 | 0.857863 | 0.824958 | 0.962 |
| A26 | 41 | 32 | 0.475448 | 0.497449 | 1.046 |
| A27 | 45 | 28 | 0.198142 | 0.21519 | 1.086 |
| A28 | 29 | 37 | 61.99 | 66.8959 | 1.079 |
| A29 | 23 | 40 | 0.00205112 | 0.00277049 | 1.351 |
| A30 | 27 | 31 | 2.03969 | 2.09155 | 1.025 |
| A31 | 16 | 9 | 0.0828047 | 0.0787786 | 0.951 |
| A32 | 8 | 16 | 0.431039 | 0.480832 | 1.116 |
| A33 | 8 | 15 | 0.145768 | 0.164984 | 1.132 |
| A34 | 10 | 13 | 0.174843 | 0.202243 | 1.157 |
| A35 | 9 | 7 | 0.160515 | 0.164726 | 1.026 |
| A36 | 3 | 3 | 46.4508 | 51.1833 | not read |
| A37 | 3 | 3 | 0.0589505 | 0.0591535 | not read |
| A38 | 1 | 4 | 2148.63 | 2576.19 | not read |

Three rows carry no ratio and the reason is the fill counts beside them. A38
has one buy, so its buy figure is a single price and not an average of anything.
A36 and A37 have three buys and three sells each. A mean over three fills moves
with any one of them, so a ratio built on it says more about which trade landed
last than about how the asset performed. The table keeps both averages, since
the export supports each one, and leaves the division out, since a number there
would read as a result.

Every other row rests on at least seven fills a side, and 30 of the 38 rest on
at least 23 a side.

The two metrics leave out different things and both gaps matter. The ratio
counts only what completed on both sides, so it says nothing about units still
held — and on most of these assets the held position is the larger part of the
story. The trajectory counts every buy and no sale at all, so it says nothing
about whether a sale ever cleared its cost. A cycle needs both readings. Either
one alone overstates what it knows.

## Traps in the export

Three shapes in the record break a reader that takes every row the same way.

A plain `Sell` row carries a negative quantity against a positive Subtotal. An
`Advanced Trade Sell` row pairs those signs the other way round. Taking the
sign from one column and the magnitude from the other turns four trades
backwards.

One row carries a negative fee.

Three A27 rows carry a Subtotal too small to show at two decimal places against
a quantity that is real. A filter that drops zero-value rows drops those base units with them.

## Where the figures live

The charts are generated output, so they are not tracked. They belong beside
the manual's other images in `artifacts/manual-figures/` under the repository
root, a path `.gitignore` excludes. [FIGURES.md](FIGURES.md) inventories the
images the manual itself embeds. No chart image is committed to this
repository.

The 39 charts of this part live one level down, in a directory of their own
beside the manual figures and under the same ignore rule. Keeping the two sets
apart keeps the manual's own 38 images and this part's 39 charts from mixing.
The combined view above sits in the first file below, and each charted base has
one chart of its own.

```
docs/manual/figures/
    p<page>-i<index>.png        the manual's own 38 images
    vwap_combined.png           the eight-line combined chart
    vwap_a<NN>.png              one page per charted base, 40 of them
```

Now: the folder holds one page per base, `vwap_a<NN>.png`, and no weekly chart, cycle view or price trace (`tools/build_product_manual.py, in write_evidence_figures`).

## The charts are tracked, and they name no asset

Three sentences above are overtaken. They are quoted whole, and the sentence
that replaces each one follows it.

> The charts are generated output, so they are not tracked.

The 39 charts are tracked, under `docs/manual/figures/`, so a clone can rebuild
the manual without the venue export.

> They belong beside the manual's other images in `artifacts/manual-figures/`
> under the repository root, a path `.gitignore` excludes.

Both sets sit together in `docs/manual/figures/`, which `.gitignore` does not
exclude.

> No chart image is committed to this repository.

Every chart is committed, and every one of them has the asset name painted out
of its title, out of its price-axis label, and out of the combined view's
legend. The file name carries the label this part uses, `vwap_a01.png` through
`vwap_a38.png`, and never the asset.

The repository carries one manual, and that manual names no traded asset. The
build that names them runs only from a checkout holding the unobscured charts,
which this repository does not carry.

## How to read a per-asset chart

Every chart carries two panels over one time axis.

Now: every chart is one page. Its price panel, pair-gain panel and net-units panel share one time axis, and no cycle panel sits under them (`tools/build_product_manual.py, in _draw_vwap`).

```python
PRICE_PANEL = (0.08, 0.42, 0.77, 0.46)
PAIRS_PANEL = (0.08, 0.25, 0.77, 0.12)
UNITS_PANEL = (0.08, 0.08, 0.77, 0.13)
```

Now: the three panels sit higher, and the legend sits below them in four columns, so it covers no plot (`tools/build_product_manual.py, in _draw_vwap`).

```python
PRICE_PANEL = (0.08, 0.48, 0.77, 0.42)
PAIRS_PANEL = (0.08, 0.32, 0.77, 0.11)
UNITS_PANEL = (0.08, 0.15, 0.77, 0.13)
VWAP_LEGEND_AT = (0.465, 0.0)
```

Now: the page stands upright and is sized so its heading, the chart and its caption fill one page of the manual. The three panels sit at the top, and their legend under them (`tools/build_product_manual.py, in _draw_vwap`).

```python
ASSET_PAGE_SIZE = (8.5, 10.2)
PRICE_PANEL = (0.1, 0.715, 0.85, 0.225)
PAIRS_PANEL = (0.1, 0.617, 0.85, 0.068)
UNITS_PANEL = (0.1, 0.519, 0.85, 0.068)
VWAP_LEGEND_AT = (0.525, 0.452)
```

Now: with no cycle panel under them, the three panels fill the page. The price panel takes almost half its height, the pair legend sits under the pair panel, and the chart legend sits at the foot of the page (`tools/build_product_manual.py, in _draw_vwap`).

```python
ASSET_PAGE_SIZE = (8.5, 10.2)
PRICE_PANEL = (0.1, 0.485, 0.85, 0.455)
PAIRS_PANEL = (0.1, 0.29, 0.85, 0.135)
UNITS_PANEL = (0.1, 0.1, 0.85, 0.095)
PAIRS_LEGEND_AT = (0.525, 0.233)
PAIRS_LEGEND_COLUMNS = 2
VWAP_LEGEND_AT = (0.525, 0.0)
VWAP_LEGEND_COLUMNS = 3
```

The upper panel draws every fill as a dot at its price, buys in
`COLORS["series"][0]` and sells in `COLORS["series"][5]`. Two lines cross it:
the running buy VWAP and the running sell VWAP, in those same two colours. Each
line steps at a fill of its own side and holds flat across a fill of the other
side. The price axis turns logarithmic when the highest fill price exceeds the
lowest more than eightfold, which covers A01 at 10.30 and A03 at 13.25 and no
other asset. A chart of 30 fills or fewer marks each step with a dot: A31,
A32, A33, A34, A35, A36, A37 and A38.

Now: the upper panel also draws each five-minute candle as a grey line from its low to its high. No line joins a pair's two orders. Each pair, set out under "Pairs by order time and MOTD", marks its gain in the panel under the upper panel (`tools/build_product_manual.py, in _draw_candles` and `_draw_pairs`).

Now: the upper panel marks each Fold, a buy order, as an up triangle and each Scrum, a sell order, as a down triangle, each on its own candle at its price. A triangle is 18 points across, the page's second heading size, with a thin edge in the page colour. Step dots and pair gain dots are as tall as a lowercase letter of the 9 point caption type (`tools/build_product_manual.py, in _draw_orders`).

```python
DOT_PT = size("cap") * SANS_X_HEIGHT_EM
ORDER_MARKER_PT = size("h2")
ORDER_EDGE_PT = 0.8

axis.plot(
    np.asarray([bar_time(order.when) for order in own]),
    [order.price for order in own],
    linestyle="none",
    marker=marker,
    markersize=ORDER_MARKER_PT,
    markeredgewidth=ORDER_EDGE_PT,
    markeredgecolor=ink("bg"),
    color=pens[side],
    zorder=2,
    label=f"{name} ({len(own):,})",
)
```

The lower panel draws net units accumulated — every bought quantity minus every
sold quantity, running — in `COLORS["accent"]`, filled down to zero. It answers
what the price panel cannot: whether the base position grew.

Every chart in this part draws its colours, its type sizes and its page size
from `tools/design_system.py`, which holds them under five names.

```python
COLORS = {"bg": ..., "ink": ..., "accent": ..., "series": [...]}
TYPE = {"h1": ..., "body": ..., "cap": ...}
GRID = {"unit": 8, "page_w_in": 11.0, "page_h_in": 8.5}


def apply_rcparams(): ...


def contrast_ratio(fg: str, bg: str) -> float: ...
```

Read the buy line as a trajectory of average cost. A falling line says the
average cost of the units bought so far fell. That fall is not profit, for the
same reason the combined chart above carries none: no sale enters that line.

## The Bollinger band behind the price

A grey channel sits behind the fills on the upper panel. It is a Bollinger
band, and it is there so a trade at a volatility extreme can be seen rather
than asserted. A scrum sells into the top of the channel and a fold buys into
the bottom, and the channel puts both on the picture.

The band is the published one. A middle line is a simple moving average over a
fixed number of bars, and the outer lines sit a fixed number of population
standard deviations above and below it, taken over the same bars.

```
Middle = SMA(period)
Upper  = Middle + std_dev * sigma(period)
Lower  = Middle - std_dev * sigma(period)
```

The setting is the conventional one: period 20, width 2 standard deviations.

### Where the band maths comes from

The platform already computes this band for its own trading decisions, and the
charts read the same code rather than a second copy of the formula. The method
returns one upper, middle and lower value per bar, and nothing before the
twentieth bar, because no window has closed yet.

```python
# src/trading/indicators/bollinger.py
BollingerBands(period=20, std_dev=2.0).bands(candles)
```

The deviation is the population one, divided by the window length, which is
what Bollinger publishes. It is computed in `src/trading/indicators/helpers.py`
and shared by every indicator that needs a rolling deviation.

### What a fill at a band edge means

The upper line is two standard deviations above the recent average price, so a
sell dot sitting on it or above it is a sale made while the price was at the
top of its own recent range. The lower line is the mirror of that, so a buy dot
on it or below it is a purchase made into the bottom of that range. Those two
readings are the whole reason the band is drawn.

A dot inside the channel is an ordinary trade. Nothing about a fill at an edge
says it was profitable. It says where in the recent price distribution the
trade landed.

### Which bar length the band uses

The export carries a timestamp and a price per fill and no candles, so the bars
are built from the fills: the last fill in a bar closes it, and a bar with no
fill closes where the one before it closed. That construction decides whether a
short bar can carry a band at all. Twenty consecutive bars with no trade have
no spread between them, so the deviation is zero and the band collapses onto
the price line.

Now: the bars are the venue's own five-minute candles. The Stone Tablets hold them up to the day each tablet ends, and the candle cache holds them after it, so the builder builds no bar from fills (`tools/build_product_manual.py, in read_evidence`).

Measured over all 38 charted bases, counting every band the method returned and
how many of them had zero width:

| Bar length | Bands drawn | Zero width | Share | At or above upper | At or below lower | Fills in a banded bar |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 minutes | 1,288,981 | 1,064,990 | 82.6% | 2,921 | 3,134 | 6,868 |
| 15 minutes | 429,202 | 315,054 | 73.4% | 2,578 | 2,609 | 6,842 |
| 1 hour | 106,790 | 52,205 | 48.9% | 1,972 | 1,854 | 6,702 |
| 4 hours | 26,182 | 4,994 | 19.1% | 1,167 | 939 | 6,272 |
| 1 day | 3,792 | 35 | 0.9% | 605 | 460 | 4,955 |

At five minutes, 82.6 percent of the channel has no width. The band traces the
price line as a hairline and shows no extreme at all. At one day, 0.9 percent
has no width and the channel is wide enough to read across the whole window.
The charts use one-day bars.

Now: the charts use five-minute candles. On those candles, 10 of the 1,598,134 bands the 40 charts draw have no width (`tools/build_product_manual.py, in band_tally`).

Now: the tracked Stone Tablets of the 40 charted bases reach 2 December 2026, and the 40 charts take their candles from them. On those candles, 12,190 of the 1,866,699 bands the 40 charts draw have no width (`tools/build_product_manual.py, in band_tally`).

The cost of the coarse bar is the warm-up. Twenty one-day bars must close
before the first band appears, so the first twenty days of each asset carry no
channel, and 4,955 of the 6,997 fills land in a bar that has one.

Now: `window_candles` leads each chart with the 19 candles before its first fill, so the channel starts at the first fill. 9,353 of the 9,630 fills sit on a candle that carries a band (`tools/build_product_manual.py, in band_tally`).

Now: with the tablets caught up, 9,622 of the 9,630 fills sit on a candle that carries a band (`tools/build_product_manual.py, in band_tally`).

### The band edges, counted over every base

One row per charted base, in fill-count order. The two edge columns count fills
against the band of the bar holding them, on one-day bars at period 20 and
width 2.

| Asset | Fills | Buy | Sell | At or above upper | At or below lower | In a banded bar | First buy VWAP | Final buy VWAP | Index | Window |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| A01 | 925 | 551 | 374 | 20 | 56 | 400 | 1.5915 | 0.652338 | 0.410 | 21 Apr to 25 Sep |
| A02 | 589 | 314 | 275 | 57 | 10 | 454 | 0.10842 | 0.0449093 | 0.414 | 22 Apr to 26 Sep |
| A03 | 537 | 315 | 222 | 13 | 28 | 409 | 0.11868 | 0.0257786 | 0.217 | 9 May to 27 Sep |
| A04 | 378 | 170 | 208 | 21 | 13 | 225 | 0.2478 | 0.277471 | 1.120 | 29 May to 27 Sep |
| A05 | 323 | 172 | 151 | 35 | 28 | 283 | 359.67 | 534.024 | 1.485 | 24 Apr to 26 Sep |
| A06 | 292 | 165 | 127 | 21 | 11 | 218 | 0.01581 | 0.00614089 | 0.388 | 24 Apr to 26 Sep |
| A08 | 274 | 165 | 109 | 20 | 19 | 209 | 0.0508 | 0.0223169 | 0.439 | 23 Apr to 27 Sep |
| A07 | 261 | 171 | 90 | 10 | 14 | 198 | 0.05537 | 0.0320055 | 0.578 | 3 May to 27 Sep |
| A10 | 237 | 122 | 115 | 25 | 24 | 167 | 5.71e-06 | 5.84811e-06 | 1.024 | 12 Apr to 27 Sep |
| A11 | 220 | 95 | 125 | 49 | 7 | 166 | 0.01722 | 0.033729 | 1.959 | 13 Jul to 25 Sep |
| A09 | 215 | 118 | 97 | 18 | 9 | 138 | 1.4622 | 1.38509 | 0.947 | 27 Apr to 27 Sep |
| A12 | 210 | 118 | 92 | 26 | 20 | 181 | 0.009814 | 0.00778479 | 0.793 | 27 Apr to 27 Sep |
| A13 | 205 | 93 | 112 | 21 | 7 | 170 | 15.7253 | 16.3105 | 1.037 | 9 May to 27 Sep |
| A14 | 169 | 108 | 61 | 18 | 31 | 149 | 2308.68 | 2037.61 | 0.883 | 23 Apr to 24 Sep |
| A16 | 157 | 80 | 77 | 13 | 20 | 141 | 273.4 | 243.486 | 0.891 | 2 May to 27 Sep |
| A17 | 155 | 82 | 73 | 10 | 4 | 132 | 0.35136 | 0.364156 | 1.036 | 7 May to 27 Sep |
| A15 | 152 | 107 | 45 | 11 | 39 | 143 | 77782.1 | 70016.9 | 0.900 | 23 Apr to 24 Sep |
| A18 | 148 | 97 | 51 | 18 | 22 | 123 | 1.4278 | 1.39586 | 0.978 | 23 Apr to 26 Sep |
| A19 | 147 | 79 | 68 | 2 | 3 | 40 | 0.00395 | 0.0024861 | 0.629 | 9 Aug to 27 Sep |
| A25 | 121 | 55 | 66 | 19 | 5 | 101 | 1.0673 | 0.850641 | 0.797 | 9 May to 27 Sep |
| A20 | 116 | 44 | 72 | 0 | 1 | 42 | 0.0697757 | 0.0309713 | 0.444 | 9 Aug to 27 Sep |
| A22 | 112 | 56 | 56 | 15 | 22 | 103 | 0.09814 | 0.0884351 | 0.901 | 25 Apr to 26 Sep |
| A24 | 108 | 62 | 46 | 4 | 3 | 73 | 0.02809 | 0.0104166 | 0.371 | 8 Jul to 27 Sep |
| A21 | 107 | 53 | 54 | 10 | 18 | 102 | 9.296 | 9.38981 | 1.010 | 24 Apr to 25 Sep |
| A23 | 101 | 52 | 49 | 11 | 24 | 88 | 85.32 | 84.0803 | 0.985 | 23 Apr to 25 Sep |
| A29 | 98 | 40 | 58 | 15 | 5 | 85 | 0.001603 | 0.00239143 | 1.492 | 7 Jul to 27 Sep |
| A30 | 98 | 40 | 58 | 21 | 2 | 69 | 2.411 | 2.2074 | 0.916 | 29 May to 27 Sep |
| A27 | 87 | 51 | 36 | 9 | 4 | 44 | 0.205737 | 0.197296 | 0.959 | 29 May to 25 Sep |
| A33 | 86 | 36 | 50 | 20 | 0 | 60 | 0.14222 | 0.155404 | 1.093 | 22 Aug to 26 Sep |
| A26 | 85 | 46 | 39 | 6 | 1 | 42 | 0.5153 | 0.471505 | 0.915 | 13 Jul to 27 Sep |
| A28 | 81 | 35 | 46 | 9 | 0 | 46 | 64.42 | 63.7886 | 0.990 | 29 May to 27 Sep |
| A32 | 49 | 15 | 34 | 15 | 0 | 37 | 0.42307 | 0.465448 | 1.100 | 23 Jul to 26 Sep |
| A31 | 42 | 21 | 21 | 9 | 4 | 28 | 0.09457 | 0.0825252 | 0.873 | 29 May to 24 Sep |
| A34 | 36 | 15 | 21 | 7 | 0 | 26 | 0.1696 | 0.179876 | 1.061 | 23 Jul to 26 Sep |
| A35 | 35 | 15 | 20 | 13 | 0 | 27 | 0.1695 | 0.166708 | 0.984 | 13 Jul to 25 Sep |
| A36 | 18 | 6 | 12 | 8 | 0 | 17 | 46.33 | 47.883 | 1.034 | 23 Jul to 25 Sep |
| A37 | 15 | 7 | 8 | 1 | 5 | 12 | 0.05997 | 0.057538 | 0.959 | 23 Jul to 25 Sep |
| A38 | 8 | 2 | 6 | 5 | 1 | 7 | 2148.63 | 2168.26 | 1.009 | 23 Jul to 21 Sep |

Across the 38, 605 fills sit at or above the upper band and 460 at or below the
lower one. A02 and A11 sell into the top most often, at 57 and 49. A01 buys
into the bottom most often, at 56.

Now: on five-minute candles across the 40 charts, 1,604 fills sit at or above the upper band and 1,608 at or below the lower one. A01 and A02 sell into the top most often, at 141 and 124, and buy into the bottom most often, at 140 and 94 (`tools/build_product_manual.py, in band_tally`).

Now: with the tablets caught up, 1,653 fills sit at or above the upper band and 1,667 at or below the lower one. A01 and A02 sell into the top most often, at 143 and 128, and buy into the bottom most often, at 142 and 98 (`tools/build_product_manual.py, in band_tally`).

## The newest export, beside the one the figures above measure

The figures and tables above were measured on an earlier export. A later one
covers the same account over a longer window. Both sets of numbers are below,
so a reader holding either can tell which is which.

The following sentence is overtaken:

> The export holds 5,709 physical rows and 5,705 body rows. 5,661 of the body
> rows are fills.

The later export holds 7,049 physical rows and 7,045 body rows, and 6,997 of
the body rows are fills on a charted base.

The following sentence is overtaken:

> Of the eight assets with the most fills, six trend down to between 0.4 and
> 0.6. A05 and A04 trend up.

On the later export, five of the eight trend down to between 0.388 and 0.578,
A03 falls further to 0.217, and A05 and A04 still trend up, to 1.485 and
1.120.

Side by side:

| Reading | Earlier export | Later export |
| --- | ---: | ---: |
| Physical rows | 5,709 | 7,049 |
| Body rows | 5,705 | 7,045 |
| Fills on a charted base | 5,661 | 6,997 |
| Charted bases | 38 | 38 |
| First fill | 12 Apr | 12 Apr |
| Last fill | 3 Sep | 27 Sep |
| Rows carrying no fill | 44 | 48 |

The charted bases are the same 38 assets in both. The later export adds 1,336
fills and 24 days, and its extra rows carrying no fill are three more reward
payments and one more cash leg.

One check separates a longer record from a different calculation. Of the 38
first buy VWAP values the table above publishes, 37 come out of the later
export identical to the digit, and the one that differs is A20, published
rounded to 0.069776 against a computed 0.0697757. A different price column or a
different weighting would have moved all 38.

## The October export, and the base that makes 39

A third export covers the same account to 19 October. The two readings above
stand, and this one sits beside them. Every figure in this section is the
output of `tools/build_product_manual.py`, in `measurement_lines`, which reads
the exports `export_files` finds under `artifacts/evidence-input/transactions/`.
That directory is excluded from the repository, so the record stays out of it
and the figures drawn from it ship.

The following sentence is overtaken:

> 40 distinct assets appear in the record. USD and USDC are quote currencies,
> which leaves 38 charted bases, one for each bot in the fleet, and each of the
> 38 has fills of its own.

41 distinct assets appear in the October export. USD and USDC are still the
quote currencies, which leaves 39 charted bases, and each of the 39 has fills
of its own. The 39th base opened on 4 October.

The following sentence is overtaken:

> The later export holds 7,049 physical rows and 7,045 body rows, and 6,997 of
> the body rows are fills on a charted base.

The October export holds 8,365 physical rows and 8,361 body rows, and 8,310 of
the body rows are fills on a charted base.

The following sentence is overtaken:

> Of the 38 charted bases, 35 have enough fills on both sides for the figure to
> mean anything. 23 of those finish above 1.000 and 12 below, and none lands
> exactly on it. A29 is the highest at 1.351 and A20 the lowest at 0.879.

All 39 charted bases now carry fills on both sides. 32 finish above 1.000 and 7
below, and none lands exactly on it. A29 is the highest at 1.228 and A20 the
lowest at 0.911.

The following sentence is overtaken:

> Of the eight assets with the most fills, six trend down to between 0.4 and
> 0.6. A05 and A04 trend up.

The eight assets with the most fills are no longer the same eight. A11 has more
fills than A07 and takes its place. Five of the eight trend down, A03 as far as
0.137, and A04, A05 and A11 trend up, to 1.100, 1.639 and 2.403.

Three readings side by side:

| Reading | Earlier export | Later export | October export |
| --- | ---: | ---: | ---: |
| Physical rows | 5,709 | 7,049 | 8,365 |
| Body rows | 5,705 | 7,045 | 8,361 |
| Fills on a charted base | 5,661 | 6,997 | 8,310 |
| Charted bases | 38 | 38 | 39 |
| First fill | 12 Apr | 12 Apr | 12 Apr |
| Last fill | 3 Sep | 27 Sep | 19 Oct |
| Rows carrying no fill | 44 | 48 | 51 |

The October export adds 1,313 fills and 22 days over the later one. Its three
extra rows carrying no fill are all reward payments.

One check separates a longer record from a different calculation. The producer
rebuilt the later export's table from that same export, and every cell it
shares with the published one came back identical:

```
python -m tools.build_product_manual --measure
    rows compared                        38
    cells compared                      266
    cells differing                       0
control, the same table against the earlier export's
    cells differing                     229 of 266
```

The 38 first buy VWAP values the table above publishes are unchanged across the
October export, every one of them. A first buy VWAP is the first buy's price,
and no later fill can move it.

### Every base, measured on the October export

One row per charted base, most fills first. The columns are the ones the export
alone fixes.

| Asset | Fills | Buy | Sell | First buy VWAP | Final buy VWAP | Index | Window |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| A01 | 950 | 567 | 383 | 1.5915 | 0.632117 | 0.397 | 21 Apr to 18 Oct |
| A02 | 657 | 351 | 306 | 0.10842 | 0.0452924 | 0.418 | 22 Apr to 19 Oct |
| A03 | 609 | 366 | 243 | 0.11868 | 0.0162426 | 0.137 | 9 May to 18 Oct |
| A04 | 404 | 190 | 214 | 0.2478 | 0.272606 | 1.100 | 29 May to 18 Oct |
| A05 | 371 | 204 | 167 | 359.67 | 589.423 | 1.639 | 24 Apr to 19 Oct |
| A11 | 336 | 151 | 185 | 0.01722 | 0.0413817 | 2.403 | 13 Jul to 19 Oct |
| A06 | 327 | 186 | 141 | 0.01581 | 0.00589118 | 0.373 | 24 Apr to 19 Oct |
| A08 | 313 | 190 | 123 | 0.0508 | 0.0223261 | 0.439 | 23 Apr to 18 Oct |
| A07 | 300 | 197 | 103 | 0.05537 | 0.0313047 | 0.565 | 3 May to 18 Oct |
| A10 | 269 | 142 | 127 | 5.71e-06 | 5.75974e-06 | 1.009 | 12 Apr to 18 Oct |
| A09 | 263 | 143 | 120 | 1.4622 | 1.43666 | 0.983 | 27 Apr to 18 Oct |
| A13 | 248 | 119 | 129 | 15.7253 | 17.411 | 1.107 | 9 May to 19 Oct |
| A12 | 242 | 139 | 103 | 0.009814 | 0.00790726 | 0.806 | 27 Apr to 19 Oct |
| A19 | 226 | 148 | 78 | 0.00395 | 0.0023844 | 0.604 | 9 Aug to 15 Oct |
| A17 | 191 | 104 | 87 | 0.35136 | 0.384832 | 1.095 | 7 May to 18 Oct |
| A14 | 190 | 121 | 69 | 2308.68 | 2075.55 | 0.899 | 23 Apr to 18 Oct |
| A16 | 186 | 97 | 89 | 273.4 | 248.764 | 0.910 | 2 May to 19 Oct |
| A15 | 181 | 123 | 58 | 77782.1 | 71198.7 | 0.915 | 23 Apr to 18 Oct |
| A18 | 172 | 114 | 58 | 1.4278 | 1.39522 | 0.977 | 23 Apr to 18 Oct |
| A25 | 160 | 81 | 79 | 1.0673 | 0.890555 | 0.834 | 9 May to 19 Oct |
| A29 | 155 | 74 | 81 | 0.001603 | 0.00293077 | 1.828 | 7 Jul to 19 Oct |
| A20 | 146 | 65 | 81 | 0.0697757 | 0.0281437 | 0.403 | 9 Aug to 19 Oct |
| A30 | 141 | 63 | 78 | 2.411 | 2.59862 | 1.078 | 29 May to 18 Oct |
| A24 | 140 | 85 | 55 | 0.02809 | 0.00931148 | 0.331 | 8 Jul to 17 Oct |
| A33 | 138 | 72 | 66 | 0.14222 | 0.171733 | 1.208 | 22 Aug to 18 Oct |
| A21 | 137 | 73 | 64 | 9.296 | 9.88602 | 1.063 | 24 Apr to 18 Oct |
| A22 | 132 | 70 | 62 | 0.09814 | 0.0881565 | 0.898 | 25 Apr to 18 Oct |
| A23 | 115 | 62 | 53 | 85.32 | 85.572 | 1.003 | 23 Apr to 17 Oct |
| A27 | 113 | 69 | 44 | 0.205737 | 0.198163 | 0.963 | 29 May to 18 Oct |
| A26 | 108 | 61 | 47 | 0.5153 | 0.466622 | 0.906 | 13 Jul to 18 Oct |
| A28 | 95 | 44 | 51 | 64.42 | 65.9488 | 1.024 | 29 May to 18 Oct |
| A32 | 69 | 26 | 43 | 0.42307 | 0.520594 | 1.231 | 23 Jul to 18 Oct |
| A31 | 62 | 33 | 29 | 0.09457 | 0.0856605 | 0.906 | 29 May to 18 Oct |
| A35 | 49 | 25 | 24 | 0.1695 | 0.171694 | 1.013 | 13 Jul to 18 Oct |
| A34 | 45 | 21 | 24 | 0.1696 | 0.187527 | 1.106 | 23 Jul to 18 Oct |
| A36 | 25 | 11 | 14 | 46.33 | 50.3828 | 1.087 | 23 Jul to 14 Oct |
| A37 | 18 | 9 | 9 | 0.05997 | 0.0572927 | 0.955 | 23 Jul to 19 Oct |
| A38 | 17 | 8 | 9 | 2148.63 | 2294.25 | 1.068 | 23 Jul to 14 Oct |
| A39 | 10 | 7 | 3 | 2.0423 | 1.96971 | 0.964 | 4 Oct to 18 Oct |

### The buy and sell ratio on the October export

The sell VWAP over the buy VWAP, across every fill in the October export.

| Asset | Buys | Sells | Buy VWAP | Sell VWAP | Ratio |
| --- | ---: | ---: | ---: | ---: | ---: |
| A01 | 567 | 383 | 0.632117 | 0.587099 | 0.929 |
| A02 | 351 | 306 | 0.0452924 | 0.0463992 | 1.024 |
| A03 | 366 | 243 | 0.0162426 | 0.0198769 | 1.224 |
| A04 | 190 | 214 | 0.272606 | 0.300622 | 1.103 |
| A05 | 204 | 167 | 589.423 | 660.061 | 1.120 |
| A11 | 151 | 185 | 0.0413817 | 0.0490044 | 1.184 |
| A06 | 186 | 141 | 0.00589118 | 0.00576189 | 0.978 |
| A08 | 190 | 123 | 0.0223261 | 0.0216727 | 0.971 |
| A07 | 197 | 103 | 0.0313047 | 0.031177 | 0.996 |
| A10 | 142 | 127 | 5.75974e-06 | 5.89461e-06 | 1.023 |
| A09 | 143 | 120 | 1.43666 | 1.42274 | 0.990 |
| A13 | 119 | 129 | 17.411 | 18.9641 | 1.089 |
| A12 | 139 | 103 | 0.00790726 | 0.00806262 | 1.020 |
| A19 | 148 | 78 | 0.0023844 | 0.00254737 | 1.068 |
| A17 | 104 | 87 | 0.384832 | 0.412881 | 1.073 |
| A14 | 121 | 69 | 2075.55 | 2155.22 | 1.038 |
| A16 | 97 | 89 | 248.764 | 252.5 | 1.015 |
| A15 | 123 | 58 | 71198.7 | 73581.2 | 1.033 |
| A18 | 114 | 58 | 1.39522 | 1.40659 | 1.008 |
| A25 | 81 | 79 | 0.890555 | 0.910984 | 1.023 |
| A29 | 74 | 81 | 0.00293077 | 0.00359865 | 1.228 |
| A20 | 65 | 81 | 0.0281437 | 0.0256386 | 0.911 |
| A30 | 63 | 78 | 2.59862 | 3.01716 | 1.161 |
| A24 | 85 | 55 | 0.00931148 | 0.00962266 | 1.033 |
| A33 | 72 | 66 | 0.171733 | 0.194725 | 1.134 |
| A21 | 73 | 64 | 9.88602 | 10.4953 | 1.062 |
| A22 | 70 | 62 | 0.0881565 | 0.0901305 | 1.022 |
| A23 | 62 | 53 | 85.572 | 87.5001 | 1.023 |
| A27 | 69 | 44 | 0.198163 | 0.21289 | 1.074 |
| A26 | 61 | 47 | 0.466622 | 0.49167 | 1.054 |
| A28 | 44 | 51 | 65.9488 | 72.1458 | 1.094 |
| A32 | 26 | 43 | 0.520594 | 0.629924 | 1.210 |
| A31 | 33 | 29 | 0.0856605 | 0.0897963 | 1.048 |
| A35 | 25 | 24 | 0.171694 | 0.188452 | 1.098 |
| A34 | 21 | 24 | 0.187527 | 0.218207 | 1.164 |
| A36 | 11 | 14 | 50.3828 | 60.2623 | 1.196 |
| A37 | 9 | 9 | 0.0572927 | 0.0574807 | 1.003 |
| A38 | 8 | 9 | 2294.25 | 2724.79 | 1.188 |
| A39 | 7 | 3 | 1.96971 | 1.89008 | 0.960 |

### Three columns are not carried forward

The band table above counts fills against the band of the bar holding them, and
those bars are built from the fills rather than from candles. No committed file
builds them. The closest reconstruction returns 3,797 bands against the 3,792
that table counts, and 653 fills at or above the upper band against its 605. A
figure that cannot be reproduced is not republished here, so this section
carries the columns the export alone fixes and leaves the three band columns to
the reading above.

Now: the builder builds no bar from fills, and `candle_band` reads the venue's five-minute candles. The totals on those candles sit under "The band edges, counted over every base" (`tools/build_product_manual.py, in candle_band`).

The combined chart near the top of this part draws the eight assets with the
most fills of the earlier export. Those are no longer the eight with the most
fills, and nothing in this repository redraws that chart.

### A39, the base the October export adds

A39 has 10 fills, seven buys and three sells, between 4 October and 18 October.
Net units rise from 12.128 to 14.895. The buy line runs from 2.0423 down to
1.96971 and the sell line ends at 1.89008, which puts the ratio at 0.960.

A39 has no VWAP chart. The 39 charts above arrived with the record, and no
committed file draws a fortieth, so the weekly chart and the price trace carry
this base. `tools/build_product_manual.py`, in `labels_across`, numbers a base
that arrives late after the labels already published, so A01 through A38 keep
the bases they have carried throughout and a new base takes the next number.

The following two sentences are overtaken:

> A39 has no VWAP chart. The 39 charts above arrived with the record, and no
> committed file draws a fortieth, so the weekly chart and the price trace carry
> this base.

A39 has a VWAP chart. `_write_asset_vwap` in `tools/build_product_manual.py`
draws one for every label the newest export carries, and that export carries
A39.

![A39, 10 fills with every step dotted, and no band: its 15 one-day bars are fewer than the 20 the band needs.](figures/vwap_a39.png)

Now: the A39 chart draws 38 fills, 28 buys and 10 sells, from 4 October to 15 November. Its band runs on five-minute candles across the whole window, it carries 9 Scrum-Fold and 9 Fold-Scrum pairs at a 5% MOTD, and at 38 fills it no longer dots every step (`tools/build_product_manual.py, in _draw_vwap`).

### A40

![A40, 21 fills with every step dotted, and no band: its 4 one-day bars are fewer than the 20 the band needs.](figures/vwap_a40.png)

A40 has 21 fills, 15 buys and 6 sells, between 27 October and 30 October. Its Stone Tablet rows end on 1 August, so its weekly chart and price trace stop before its first fill (`tools/build_product_manual.py, in tablet_candles`).

Now: the A40 chart draws 63 fills, 40 buys and 23 sells, from 27 October to 20 November. Its band runs on five-minute candles from the candle cache across the whole window, it carries 15 Scrum-Fold and 17 Fold-Scrum pairs at a 5% MOTD, and at 63 fills it does not dot every step (`tools/build_product_manual.py, in _draw_vwap`).

Now: A40 has no weekly chart. Its page draws the candle cache's five-minute candles across its window (`tools/build_product_manual.py, in _draw_candles`).


## What this repository holds for these charts

The rows behind the charts take the shape `fetch_all_history_chunked` in
`src/exchange/history_helpers.py` returns for the History tab, one dict per
fill.

The closest committed figure to the buy line is the average entry price
`compute_position_health` derives in `src/exchange/position_health.py` from the
records a venue returns for its own trade history. The two differ, and the
difference matters to a reader holding a chart beside the platform. The average
entry follows the open position only: a buy re-weights it, a sell leaves it
alone, and a full close resets it to zero. The buy line here counts every buy
in the record and never resets.

```python
if t.side == OrderSide.BUY:     # t is one get_my_trades record
    new_qty = qty + t.amount
    if new_qty > 0:
        avg_entry = (qty * avg_entry + t.amount * t.price) / new_qty
    qty = new_qty
elif t.side == OrderSide.SELL:
    qty -= t.amount
    if qty < 1e-12:
        qty = 0.0
        avg_entry = 0.0
```

No committed module computes an average sell price, and none computes a ratio
of one average over the other. Five names were searched across the source, the
harness and the tools, ignoring case, and every one of them returns no file. The
control returns files for both of its terms and none for a coined one.

```
searched in src/, dev_harness/ and tools/, ignoring case
    avg_sell             0 files
    average_sell         0 files
    sell_vwap            0 files
    avg_sell_price       0 files
    sb_ratio             0 files
control
    avg_entry           13 files
    vwap                 6 files
    a coined term        0 files
```

The chart module computes no ratio either. It draws the two lines and stops
there. The ratio table above comes from the export directly, on the same two
columns the charts read.

No committed file produces these charts. A walk of every path any commit ever
added, renamed or deleted reaches 1,626 distinct paths, and exactly one of them
carries the letters vwap: a Simulator test for the price band. A pickaxe over
every Python file in every commit returns nothing for the three names a chart
builder would carry. The charts and the record behind them belong to the
operator. This repository cannot regenerate either.

```
git log --all --diff-filter=ADR --name-only
    1,626 distinct paths
    test_vwap_band_scales_to_price             the one vwap name
                                                deleted; not in the tree

git log -S<name> -- '*.py'
    draw_combined         0 commits
    vwap_combined         0 commits
    buy_vwap              0 commits
control
    avg_entry            16 commits
    sync_ytd_trade_count  7 commits
    a coined term         0 commits
```

## The builder draws every VWAP chart

`tools/build_product_manual.py` draws all 40 VWAP charts this part embeds: one
for each of the 39 labelled bases, and the combined view. Below, each overtaken
sentence appears whole, and what the code does today follows it.

Now: the builder draws 41 VWAP charts, one for each of the 40 labelled bases in the newest export and the combined view (`tools/build_product_manual.py, in _write_asset_vwap`).

> No committed file produces these charts.

`write_evidence_figures` draws them first among the evidence figures, before
the build lays out a page.

```python
out = _write_asset_vwap(figures_dir, labels, fills)
out += _write_asset_weekly(figures_dir, labels, candles)
```

Now: the builder draws the combined chart and one page per base from that base's pairs, and no weekly chart (`tools/build_product_manual.py, in write_evidence_figures`).

```python
pairs = {label: base.pairs for label, base in evidence.pairs}
out = _write_asset_vwap(figures_dir, labels, fills, evidence.filled_candles, pairs)
```

> The charts and the record behind them belong to the operator. This repository
> cannot regenerate either.

The record still belongs to the operator and stays out of the repository. A
checkout holding it under `artifacts/evidence-input/transactions/` regenerates
every chart. The `--evidence-dir` flag points the builder at a copy held in any
other folder.

```
python -m tools.build_product_manual --evidence-dir <a folder holding transactions/>
```

> The 39 charts of this part, the combined view above included, come from one
> module, `vwap_charts`. It reads the export once, groups the fills by asset, and
> writes one PNG per charted base.

> The module is not committed to this repository. Neither is the export it
> reads.

`_write_asset_vwap` takes the newest export's fills and groups them by label,
never by asset.

Each group goes to `_draw_vwap`, and the whole set goes to `_draw_combined`.
Every string a drawing function writes comes from the label, a count or a fixed
word, so no title, axis label or legend carries an asset name. The repository
holds the drawing. It does not hold the export.

```python
groups: dict[str, list[Fill]] = {}
for fill in fills:
    groups.setdefault(labels[fill.asset], []).append(fill)
```

> Every chart is committed, and every one of them has the asset name painted out
> of its title, out of its price-axis label, and out of the combined view's
> legend.

The repository holds every chart, and no chart has anything painted out. The
label sits in the title and the price-axis label of each per-asset chart, and in
the legend of the combined view.

```python
price.set_ylabel(f"{label} price, USD")
price.set_title(f"{label} — {len(fills)} fills, {note}")
```

> The file name carries the label this part uses, `vwap_a01.png` through
> `vwap_a38.png`, and never the asset.

The file names run from `vwap_a01.png` to `vwap_a39.png`, and none names the
asset.

Now: the file names run to `vwap_a40.png`, one for each label (`tools/build_product_manual.py, in asset_figure_name`).

> The combined chart near the top of this part draws the eight assets with the
> most fills of the earlier export. Those are no longer the eight with the most
> fills, and nothing in this repository redraws that chart.

`_draw_combined` redraws it from the newest export. Its eight lines are the
eight bases with the most fills there: A01 to A06, A08 and A11. The note under
its axis counts the bases that export carries:

```
39 charted bases. USD and USDC are excluded as quote currencies.
```

Now: the eight lines are A01 to A06, A11 and A19, and the note counts 40 charted bases (`tools/build_product_manual.py, in _draw_combined`).

> No committed module computes an average sell price, and none computes a ratio
> of one average over the other.

`trajectory` in `tools/build_product_manual.py` computes the running sell VWAP
each chart draws.

`measurement_lines` divides the final sell VWAP by the final buy VWAP for the
ratio table on the October export.

```python
ratio = row.sell_vwap / row.final_buy_vwap if row.final_buy_vwap else 0.0
```

> The price axis turns logarithmic when the highest fill price exceeds the
> lowest more than eightfold, which covers A01 at 10.30 and A03 at 13.25 and no
> other asset. A chart of 30 fills or fewer marks each step with a dot: A31,
> A32, A33, A34, A35, A36, A37 and A38.

On the newest export the axis turns logarithmic for A01 at 14.82 and A03 at
38.35, and for no other base. Four charts have 30 fills or fewer, and each marks
every step with a dot: A36, A37, A38 and A39.

```python
marker = "o" if len(fills) <= STEP_DOT_MAX_FILLS else "None"
```

Now: the axis turns logarithmic for A01 at 16.72 and A03 at 43.35, and the four charts that dot every step are A37, A38, A39 and A40 (`tools/build_product_manual.py, in _draw_vwap`).

Now: on the 20 November export the axis turns logarithmic for A01 at 20.71, A03 at 57.57 and A06 at 9.30, and the two charts that dot every step are A37 and A38 (`tools/build_product_manual.py, in _draw_vwap`).

### What a redrawn chart reads

Every chart reads the newest export in the input folder: 8,310 fills on 39
bases, the last on 19 October. The fill count in each chart's title matches the
table under "Every base, measured on the October export".

Now: every chart reads 9,052 fills on 40 bases, the last on 31 October, and each title's fill count matches the table `python -m tools.build_product_manual --measure` prints (`tools/build_product_manual.py, in measurement_lines`).

Now: every chart reads 9,630 fills on 40 bases, the last on 20 November, and each title's fill count matches the table `python -m tools.build_product_manual --measure` prints (`tools/build_product_manual.py, in measurement_lines`).

The band table, the table under "The 38 per-asset charts" and the description
under each base's heading take their numbers from the earlier exports. They
stand as published.

### Where a one-day bar opens

The builder builds no one-day bar now. The code has overtaken each passage in this section, and a "Now:" line under it gives what the code does today.

> No committed file builds them.

`fill_bars` builds the one-day bars the band reads. Every bar opens at 00:00
UTC. The last fill in a bar closes it, and a bar with no fill closes where the
bar before it closed.

Now: the builder builds no bar from fills, and `window_candles` reads the five-minute candles that the Stone Tablets and the candle cache hold (`tools/build_product_manual.py, in window_candles`).

`fill_band` hands those bars to the platform's own band, at period 20 and width
2.

Now: `candle_band` hands those candles to the platform's own band, at period 20 and width 2 (`tools/build_product_manual.py, in candle_band`).

```python
CHART_BAND = BollingerBands(period=20, std_dev=2.0)
BAND_BAR_MS = DAY_MS
```

Now: the bar is five minutes long. The block below is the setting in the builder today.

```python
CHART_BAND = BollingerBands(period=20, std_dev=2.0)
BAND_BAR_MS = 300_000
BAND_BAR_NAME = "five-minute"
```

The band table above counts one-day bars that open at 17:00 UTC. A recount of
the same 6,997 fills at that boundary returns every row of that table exactly.
At 00:00 UTC the recount returns the reconstruction the section on the three
band columns quotes:

```
the 27 September export, period 20, width 2, one-day bars
                   bands   zero width   at or above upper   at or below lower   in a banded bar
bars at 17:00 UTC  3,792       35             605                 460              4,955
bars at 00:00 UTC  3,797       36             653                 455              4,975
```

The channel on a redrawn chart sits on bars that open seven hours later than
the bars that table counts. The builder opens every bar at 00:00 UTC, the
boundary `week_start_ms` also uses, on any machine that runs it.

Now: the channel sits on the venue's five-minute candles. On all 40 charts no band candle opens off the five-minute grid, and the closest two open 300 seconds apart (`tools/build_product_manual.py, in candle_band`).

### The band on five-minute candles

Each per-base chart draws its Bollinger band on the venue's five-minute candles. The Stone Tablets hold those candles up to the day each tablet ends. The candle cache holds the venue's candles after that, and a cache candle only fills a slot the tablet lacks.

```python
filled_candles={
    asset: fill_slots(rows, cache_candles(asset, cache_dir))
    for asset, rows in candles.items()
},
```

Now: the candle fetch first brings the tracked Stone Tablet of each charted base to the newest closed five-minute candle the venue holds, and only then fills the candle cache, for the slots the tablets still lack. Every other tracked tablet keeps the candles it holds. A failed request ends the fetch before the cache asks the venue for anything (`tools/build_product_manual.py, in catch_up_charted`).

```python
def catch_up_charted(evidence_dir: Path) -> int:
    from src.trading.stone_tablets.catch_up import run_catch_up

    _, labels = labelled_exports(evidence_dir)
    return run_catch_up(TABLETS_DIR, frozenset(labels))


if args.fetch_candles:
    if catch_up_charted(args.evidence_dir):
        return 1
    for line in fill_candle_cache(args.evidence_dir):
        print(console_safe(line), flush=True)
    return 0
```

`window_candles` takes a chart's candles from its first fill to its last, led by the 19 candles before the first. Then `candle_band` hands them to the platform's own band and returns one entry for each candle the band covers.

```python
def window_candles(
    rows: Sequence[Sequence[float]],
    fills: Sequence[Fill],
) -> list[Candle]:
    start_ms, end_ms = chart_window(fills)
    stamps = [row[0] for row in rows]
    first = max(bisect_left(stamps, start_ms) - (CHART_BAND.period - 1), 0)
    return candles_from_raw(rows[first : bisect_right(stamps, end_ms)])
```

The 40 charts draw 1,598,134 band entries, and 10 of them have no width. Each chart's title ends "Bollinger 20 / 2 on five-minute candles". The grey lines behind the band are the candles themselves, each drawn from its low to its high.

Now: with the tablets caught up, the 40 charts draw 1,866,699 band entries, and 12,190 of them have no width (`tools/build_product_manual.py, in candle_band`).

### Each Scrum-Fold pair and its percent change

A Scrum is a sale and a Fold is the buy back. The function `scrum_fold_pairs` walks one base's fills in time order and pairs each buy with the sell directly before it. A buy after another buy has no pair, a sell followed by another sell has no pair, and a Fold must come later than its Scrum.

```python
def scrum_fold_pairs(fills: Sequence[Fill]) -> list[tuple[Fill, Fill]]:
    pairs: list[tuple[Fill, Fill]] = []
    previous: dict[str, Fill] = {}
    for fill in sorted(fills, key=lambda f: f.when):
        before = previous.get(fill.asset)
        previous[fill.asset] = fill
        if before is None or (before.side, fill.side) != ("sell", "buy"):
            continue
        if before.when < fill.when:
            pairs.append((before, fill))
    return pairs


def pair_change_pct(scrum: Fill, fold: Fill) -> float:
    return (fold.price / scrum.price - 1.0) * 100.0
```

A thin line on the price panel joins each Scrum to its Fold. The panel under it marks each pair's percent change against a zero line. The function `_draw_pairs` gives a pair the win colour when the Fold lands below its Scrum and the loss colour when it does not, and titles the panel with the pair count and the median change.

```python
shifts = [pair_change_pct(*pair) for pair in pairs]
pens = [ink("win") if shift < 0.0 else ink("loss") for shift in shifts]
```

Across the 40 charts the builder draws 1,743 pairs. 1,712 Folds land below their Scrum, 29 above and 2 level, and the median change is minus 5.56 percent. Each of those 1,712 Folds bought back below the price its Scrum sold at.

Now: the pairs come from order time and the MOTD, set out under "Pairs by order time and MOTD". No line joins a pair's two orders on the price panel, and the panel under it marks each pair's gain after fees as a percent of the sale (`tools/build_product_manual.py, in _draw_pairs`).

### Pairs from the tranche replay

The engine pays a sale back through a fold tranche. The builder replays that rule over the export, one base at a time. Each Fold is paired with the Scrums whose units it bought back.

- An order is the fills of one base and one side stamped in the same second. The export gives each fill an ID of its own and names no order.
- A sell takes its highest-cost lots first and opens one tranche at its fill price, as `TickPhaseMixin._book_scrum_fill` does. Two tranches within 0.1 percent of each other combine.
- A buy pays tranches back highest sale price first, units for units, as `ExecutionEngineMixin._pay_queue_by_units` does. It skips a tranche whose buy-back level sits under the buy's price.
- One pair is the units of one Scrum that one Fold bought back. A Fold that restores several tranches makes several pairs, and so does a Scrum that several Folds restore.

`tools/build_product_manual.py, in TrancheBook.buy`

```python
for tranche in sorted(
    self.tranches, key=lambda one: float(one["ref"]), reverse=True
):
    level = tranche_rebuy_price(tranche, self.distance)
    take = min(float(tranche["units"]), remaining)
    if order.price > level or take <= UNITS_DUST:
        continue
    taken.extend(self._split(tranche, take, level))
```

The replay applies today's rule and each bot's saved settings to every fill since 12 April. It does not see a rule or a setting that changed since then, a tranche cleared by hand, or a tranche retired when a bot loads. So the replay can hold a tranche open after the engine has settled it.

Now: no tranche is replayed. The pairs come from the orders' times and each base's MOTD, set out under "Pairs by order time and MOTD" (`src/trading/order_pairing.py, in motd_pairs`).

### Pairs by order time and MOTD

The builder pairs each base's orders by their time and by the Minimum Opposing Trade Distance, the MOTD ([the novel concepts](05-novel-concepts.md)). The operator set the MOTD across the fleet:

> MOTD has been set to 10% or, more recently, 5% across most of the fleet. Reading the bot state will only show you the current, global 5% that I am now using.

Every pair is verified against a 5% MOTD, the fleet's current global setting. The build reads no saved bot setting, and `--motd` sets another figure for one build (`tools/build_product_manual.py, in read_evidence`).

- The builder splits one base's orders, in time order, into runs of one side: a run of Scrums, then a run of Folds, then a run of Scrums, and so on.
- A Scrum-Fold pair joins a Scrum of one run to a Fold of the run straight after it. The Fold's price sits at least the MOTD below the Scrum's.
- A Fold-Scrum pair joins a Fold of one run to a Scrum of the run straight after it. The Scrum's price sits at least the MOTD above the Fold's.
- Each order of the later run, in time order, takes the latest unpaired order of the earlier run that clears the MOTD with it. An order left over stays unpaired.
- Each order closes at most one pair and opens at most one.
- A pair's units are the smaller of its two orders' quantities. Its extra units are the Fold's units past the Scrum's.
- No pair passes over an order of its own side, so each pair spans only the gap between two neighbouring runs.

The rule lives in one module. The builder calls it, and so does the Trade Calculator on [the History tab](08-tabs/history.md#how-the-pair-is-found). Neither holds a copy.

`src/trading/order_pairing.py, in motd_pairs`

```python
runs = side_runs(orders)
return tuple(
    pair
    for earlier, later in pairwise(runs)
    for pair in run_pairs(earlier, later, motd_pct)
)
```

`src/trading/order_pairing.py, in run_pairs`

```python
for closer in later:
    for index in range(len(waiting) - 1, -1, -1):
        if can_pair(waiting[index], closer, motd_pct):
            pairs.append(cycle_pair(waiting.pop(index), closer, motd_pct))
            break
```

### What a pair captured and preserved

A Scrum is "a sale of a position's increased value over the Target Balance", and a Fold folds that value back in ([the novel concepts](05-novel-concepts.md)). A pair's gain is the sale dollars of the units its Fold bought back, after the sale fee, less what the Fold paid for those units with its fee.

- Captured is the part of the gain the Fold took as extra units: the units it bought past those it restored, at its cost per unit.
- Preserved is the part of the gain kept as dollars.
- Captured plus preserved equals the gain on every pair.

`tools/build_product_manual.py, in gain_usd`

```python
def gain_usd(pair: CyclePair) -> float:
    return sale_usd(pair) - pair.units * unit_cost_usd(pair.fold)


def captured_usd(pair: CyclePair) -> float:
    return pair.extra_units * unit_cost_usd(pair.fold)


def preserved_usd(pair: CyclePair) -> float:
    return sale_usd(pair) - (pair.units + pair.extra_units) * unit_cost_usd(pair.fold)
```

The manual, the PDF and the tracked deck give each part as a percent of the sale, and the extra units as a count. A deck the builder writes outside the repository adds each cycle's dollars.

Now: a pair's captured part counts only the Fold's extra units its own gain could pay for, and any other extra units count in no pair. Each dollar row prints preserved as its gain less its captured part, so the three printed figures sum (`tools/build_product_manual.py, in captured_usd`).

Now: each page marks every pair's gain as a dot on a stem from zero. The stem's lower part is the captured share and its upper part the preserved share, both a percent of the sale. A deck written outside the repository gives each pair's dollars (`tools/build_product_manual.py, in _draw_pairs` and `_deck_pair_dollars`).

```python
gains.vlines(
    places,
    0.0,
    captured,
    colors=ink("accent"),
    linewidth=DATA_LINE_PT,
    zorder=1.5,
    label="captured, held as the Fold's extra units",
)
gains.vlines(
    places,
    captured,
    shares,
    colors=series()[PRESERVED_PEN],
    linewidth=DATA_LINE_PT,
    zorder=1.5,
    label="preserved, kept as dollars",
)
```

### The buy-back level on each cycle

Each bot's distance comes from its saved settings, read only. It is the interval plus the fee, with the fee raised to the highest fee the venue has charged the bot, as the bot saved it. A setting changed later is not seen. The level is the Scrum's sale price less that distance: the price a Fold must reach before the engine pays the tranche back.

`tools/build_product_manual.py, in saved_distance`

```python
config = entry.get("config") or {}
venue_fee = (entry.get("scrumming_state") or {}).get("highest_venue_fee_pct") or 0.0
try:
    return distance_settings(SimpleNamespace(**config), float(venue_fee))
except (DistanceSettingUnreadable, TypeError, ValueError):
    return None
```

The replay pays a tranche only at or under its level, so every pair's Fold sits on or below the dashed line its view draws.

Now: no saved setting is read, and every base's level uses a 5% MOTD. The level is the MOTD level of the pair's first order. A Scrum-Fold pair's level is its Scrum's price less the MOTD, and a Fold-Scrum pair's level is its Fold's price plus the MOTD, so every pair's later order sits on or past its level (`src/trading/order_pairing.py, in motd_level`).

### The cycle views

Each base has one cycle view beside its VWAP chart. It draws up to three of the base's latest pairs whose Scrum and Fold sit within 48 hours of each other on covered five-minute candles. One panel spans the hours around one pair and draws:

- the five-minute candles, hollow where a candle closed up;
- the five-minute Bollinger band at period 20 and width 2;
- the Scrum's buy-back level, dashed, from the Scrum onward;
- the Scrum and the Fold as triangles on their own candles, joined by a dotted line.

A panel's title gives the two times, the hours between them, and the gain split into captured and preserved. A base with no such pair has no cycle view.

The manual PDF has a budget of 30 MB, and the cycle views a budget of 12 MB within it.

Now: no page draws a cycle panel. Each page counts its market cycles from its five-minute band, as "The market cycle count" sets out (`tools/build_product_manual.py, in market_cycle_count`).

### Every legend sits below its plot

Each chart the builder draws places its legend under its plot area, so no legend covers a candle, a fill or a line.

`tools/build_product_manual.py, in _draw_vwap`

```python
figure.legend(
    *price.get_legend_handles_labels(),
    loc="lower center",
    bbox_to_anchor=VWAP_LEGEND_AT,
    ncols=LEGEND_COLUMNS,
)
```

Now: the page legend sits in three columns: the band and the candles, the Fold and Scrum triangles, and the two VWAP lines. The pair legend sits under the pair panel in two columns (`tools/build_product_manual.py, in _draw_vwap`).

```python
figure.legend(
    *price.get_legend_handles_labels(),
    loc="lower center",
    bbox_to_anchor=VWAP_LEGEND_AT,
    ncols=VWAP_LEGEND_COLUMNS,
)
pair_handles, pair_names = changes.get_legend_handles_labels()
if pair_handles:
    figure.legend(
        pair_handles,
        pair_names,
        loc="lower center",
        bbox_to_anchor=PAIRS_LEGEND_AT,
        ncols=PAIRS_LEGEND_COLUMNS,
    )
```

### Pairs against the lower of buys and sells

`python -m tools.build_product_manual --measure` prints one row per base: its buy and sell orders, the lower of the two, its pairs, and the counted causes on the lower side. On every row, pairs less the lower count equals the extra pairs less the unpaired orders on that side.

- A sell is unpaired when its tranche is still open at the end, or when no lot covered its units.
- A buy is unpaired when nothing was queued, or when every queued level sat under its price.

`tools/build_product_manual.py, in bound_reading`

```python
if replay.sells <= replay.buys:
    paid = len({pair.scrum for pair in replay.pairs})
    return BoundReading(
        "sells",
        replay.sells,
        pairs,
        pairs - paid,
        ((OPEN_AT_END, replay.open_sells), (NO_LOT, replay.uncovered_sells)),
    )
```

Now: each row counts the base's Scrum-Fold and Fold-Scrum pairs against the lower side. In each direction, the lower count less the pairs is the shortfall. Each unpaired lower-side order counts under one cause: no run of the other side next to its run, no order of the run next to it clears the MOTD, its run is longer than the run next to it, or each order of that run that clears the MOTD paired another (`tools/build_product_manual.py, in bound_reading`).

Now: each row also carries the base's market cycles beside its pairs, and the last row their total (`tools/build_product_manual.py, in bound_lines`).

```python
out.append(
    f"| {label} | {buys} | {sells} | {lower} {readings[0].lower_side}"
    f" | {counts} | {cycles.get(label, 0)} | {causes} |"
)
```

### The market cycle count

The operator defines a market cycle:

> A 'cycle' is a touch of the BBs or consists of price action that comes within tolerance of the BB thresholds to form two sides of a triangle.  If trades were to be executed at each threshold then it would read fold-scrum-fold or scrum-fold-scrum.  The third touch or approach is the end of cycle AND the beginning of the next since they are linked in an endless chain.

Now: each base's page counts its market cycles across its window, on the five-minute candles and the band at period 20 and width 2 that its price panel draws. The pair panel's title states the count beside the Scrum-Fold and Fold-Scrum pairs (`tools/build_product_manual.py, in market_cycle_count`).

- A touch is a candle that the platform's own band reading marks at a line, at the platform's own tolerances (`src/trading/ata_gate_scan.py, in band_touch`).
- Touches on one side in a row count as one touch, so the touches alternate.
- A candle whose close reaches both lines gives no touch. Neither does a candle whose wicks reach both lines while its close reaches neither.
- A candle whose close reaches one line and whose wick reaches the other gives two touches, the wick's line first.
- A candle with no band gives no touch, and the chain runs on past it.
- Three alternating touches make one cycle, and the third touch opens the next cycle. A chain of n touches holds (n - 1) / 2 cycles, rounded down.

| Candles in time order | Touches | Cycles |
| --- | ---: | ---: |
| no candle | 0 | 0 |
| three candles at no line | 0 | 0 |
| lower, lower, lower | 1 | 0 |
| lower, upper | 2 | 0 |
| lower, upper, lower | 3 | 1 |
| upper, lower, upper | 3 | 1 |
| lower, fifty uppers, lower | 3 | 1 |
| lower, upper, lower, upper | 4 | 1 |
| lower, upper, lower, upper, lower | 5 | 2 |
| lower, two at no line, upper, one at no line, lower | 3 | 1 |
| lower, an upper candle with no band, lower | 1 | 0 |
| lower, an upper candle with no band, upper, lower | 3 | 1 |
| lower, an upper candle on a band with a line at zero, lower | 1 | 0 |
| lower, a close on both lines, lower | 1 | 0 |
| lower, wicks on both lines and a close on neither, lower | 1 | 0 |
| lower, a close on the upper line with a wick on the lower, lower | 3 | 1 |
| upper, a close on the upper line with a wick on the lower, lower | 4 | 1 |
| lower, a close on the lower line with a wick on the upper, upper | 4 | 1 |

`tools/build_product_manual.py, in touch_sides` and `chain_cycles`

```python
at_upper, at_lower = band_touch(candle.close, bar, (candle,))
if at_upper != at_lower:
    return (TOUCH_UPPER,) if at_upper else (TOUCH_LOWER,)
if not at_upper:
    return ()
close_upper, close_lower = band_touch(candle.close, bar, ())
if close_upper == close_lower:
    return ()
return (TOUCH_LOWER, TOUCH_UPPER) if close_upper else (TOUCH_UPPER, TOUCH_LOWER)


def chain_cycles(chain: Sequence[str]) -> int:
    return max(len(chain) - 1, 0) // 2
```

### Where a chart draws a hatch

A chart hatches any stretch of its window where neither the Stone Tablets nor the candle cache holds a candle, and writes the dates in the hatch. The chart draws no band there. The function `lacking_spans` finds the stretch before the first candle or after the last one, and `_draw_uncovered` hatches it.

```python
if start_ms < first_ms:
    spans.append((start_ms, min(first_ms - BAND_BAR_MS, end_ms)))
if end_ms > last_ms:
    spans.append((max(last_ms + BAND_BAR_MS, start_ms), end_ms))
```

Two charts carry a hatch on the 20 November export: A09 over 1 five-minute slot on 14 November, and A35 over 25 slots on 15 November. Each hatch covers the last slots of its chart's window, up to and including the final fill. The cache asked the venue for all 26 slots, and the venue printed no candle in them. The build names both hatches when it writes the charts:

```
figure vwap_a09.png: wrote - no five-minute candles 14 Nov to 14 Nov
figure vwap_a35.png: wrote - no five-minute candles 15 Nov to 15 Nov
```

### The evidence slides

The same run writes the evidence slide show,
[Prototyping-Trading-Evidence.pptx](../prototyping-evidence/Prototyping-Trading-Evidence.pptx),
after the charts and before the PDF. Every fill figure on a slide comes from
the newest export, each market caption counts the Stone Tablet rows its two
charts draw (`tools/build_product_manual.py, in _deck_market`), and every
chart on a slide is one this run drew.

```python
evidence = read_evidence(args.evidence_dir)
deck = write_evidence_deck(args.deck, args.figures_dir, evidence)
```

Now: each base has one slide, and it carries that base's page. With `--operator-deck` the builder writes a second deck that adds each pair's dollars, and it refuses a path inside the repository (`tools/build_product_manual.py, in write_evidence_deck`).

## The 38 per-asset charts

One chart per charted base, in fill-count order. The table gives what each
chart's two lines start and end at, and the window its axis spans.

| Asset | Fills | Buy | Sell | First buy VWAP | Final buy VWAP | Index | Window |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| A01 | 900 | 538 | 362 | 1.5915 | 0.672605 | 0.423 | 21 Apr to 2 Sep |
| A02 | 495 | 265 | 230 | 0.10842 | 0.044733 | 0.413 | 22 Apr to 3 Sep |
| A03 | 459 | 275 | 184 | 0.11868 | 0.035741 | 0.301 | 9 May to 2 Sep |
| A04 | 322 | 143 | 179 | 0.2478 | 0.298528 | 1.205 | 29 May to 31 Aug |
| A05 | 261 | 140 | 121 | 359.67 | 485.048 | 1.349 | 24 Apr to 3 Sep |
| A06 | 230 | 138 | 92 | 0.01581 | 0.006453 | 0.408 | 24 Apr to 3 Sep |
| A07 | 226 | 155 | 71 | 0.05537 | 0.032580 | 0.588 | 3 May to 3 Sep |
| A08 | 220 | 140 | 80 | 0.0508 | 0.022611 | 0.445 | 23 Apr to 3 Sep |
| A09 | 196 | 113 | 83 | 1.4622 | 1.381809 | 0.945 | 27 Apr to 3 Sep |
| A10 | 191 | 104 | 87 | 5.71e-06 | 5.98261e-06 | 1.048 | 12 Apr to 3 Sep |
| A11 | 178 | 75 | 103 | 0.01722 | 0.029790 | 1.730 | 13 Jul to 3 Sep |
| A12 | 159 | 98 | 61 | 0.009814 | 0.007624 | 0.777 | 27 Apr to 3 Sep |
| A13 | 147 | 69 | 78 | 15.7253 | 14.690407 | 0.934 | 9 May to 1 Sep |
| A14 | 141 | 95 | 46 | 2308.68 | 1996.595 | 0.865 | 23 Apr to 21 Aug |
| A15 | 124 | 95 | 29 | 77782.1 | 68917.999 | 0.886 | 23 Apr to 3 Sep |
| A16 | 124 | 69 | 55 | 273.4 | 242.103 | 0.886 | 2 May to 1 Sep |
| A17 | 119 | 66 | 53 | 0.35136 | 0.361330 | 1.028 | 7 May to 3 Sep |
| A18 | 119 | 82 | 37 | 1.4278 | 1.395015 | 0.977 | 23 Apr to 3 Sep |
| A19 | 113 | 57 | 56 | 0.00395 | 0.002761 | 0.699 | 9 Aug to 31 Aug |
| A20 | 87 | 32 | 55 | 0.069776 | 0.033684 | 0.483 | 9 Aug to 2 Sep |
| A21 | 83 | 43 | 40 | 9.296 | 9.061918 | 0.975 | 24 Apr to 3 Sep |
| A22 | 80 | 43 | 37 | 0.09814 | 0.088151 | 0.898 | 25 Apr to 3 Sep |
| A23 | 77 | 43 | 34 | 85.32 | 82.952844 | 0.972 | 23 Apr to 1 Sep |
| A24 | 75 | 47 | 28 | 0.02809 | 0.011685 | 0.416 | 8 Jul to 31 Aug |
| A25 | 74 | 41 | 33 | 1.0673 | 0.857863 | 0.804 | 9 May to 3 Sep |
| A26 | 73 | 41 | 32 | 0.5153 | 0.475448 | 0.923 | 13 Jul to 30 Aug |
| A27 | 73 | 45 | 28 | 0.205737 | 0.198142 | 0.963 | 29 May to 28 Aug |
| A28 | 66 | 29 | 37 | 64.42 | 61.990016 | 0.962 | 29 May to 30 Aug |
| A29 | 63 | 23 | 40 | 0.001603 | 0.002051 | 1.280 | 7 Jul to 30 Aug |
| A30 | 58 | 27 | 31 | 2.411 | 2.039694 | 0.846 | 29 May to 3 Sep |
| A31 | 25 | 16 | 9 | 0.09457 | 0.082805 | 0.876 | 29 May to 22 Aug |
| A32 | 24 | 8 | 16 | 0.42307 | 0.431039 | 1.019 | 23 Jul to 3 Sep |
| A33 | 23 | 8 | 15 | 0.14222 | 0.145768 | 1.025 | 22 Aug to 3 Sep |
| A34 | 23 | 10 | 13 | 0.1696 | 0.174843 | 1.031 | 23 Jul to 3 Sep |
| A35 | 16 | 9 | 7 | 0.1695 | 0.160515 | 0.947 | 13 Jul to 2 Sep |
| A36 | 6 | 3 | 3 | 46.33 | 46.450791 | 1.003 | 23 Jul to 3 Sep |
| A37 | 6 | 3 | 3 | 0.05997 | 0.058950 | 0.983 | 23 Jul to 16 Aug |
| A38 | 5 | 1 | 4 | 2148.63 | 2148.63 | 1.000 | 23 Jul to 25 Aug |

Those 38 fill counts sum to 5,661, the fill total this part opens with. Eleven
of the 38 end at or above 1.000 and 27 end below it.

The 39 charts of this part, the combined view above included, come from one
module, `vwap_charts`. It reads the export once, groups the fills by asset, and
writes one PNG per charted base.

The line each chart draws is a running mean of price weighted by quantity. The
price is the export's Price at Transaction column and the quantity is its
Quantity Transacted column. Buys and sells accumulate in two separate pairs of
sums, so a fill on one side steps that side's line and leaves the other flat.
The lower panel is the same walk of quantities, added on a buy and taken away
on a sell.

The module is not committed to this repository. Neither is the export it reads.

```python
def load_fills(src: Path):
    """Return the Fill list and a Counter keyed by drop cause."""
    ...
    price = parse_money(r[idx["Price at Transaction"]])
    qty = abs(parse_money(r[idx["Quantity Transacted"]]))
    ...
    fills.append(Fill(asset, when, side, price, qty))


def trajectory(fills):
    """Return times and the running buy VWAP, sell VWAP and net units."""
    ordered = sorted(fills, key=lambda f: f.when)
    t, buy_v, sell_v, held = [], [], [], []
    bn = bd = sn = sd = pos = 0.0
    for f in ordered:
        if f.side == "buy":
            bn += f.price * f.qty
            bd += f.qty
            pos += f.qty
        else:
            sn += f.price * f.qty
            sd += f.qty
            pos -= f.qty
        t.append(f.when)
        buy_v.append(bn / bd if bd > 0 else float("nan"))
        sell_v.append(sn / sd if sd > 0 else float("nan"))
        held.append(pos)
    return t, buy_v, sell_v, held
```

Four of the 38 charts below carry a block of their own. Each one is a chart
where the module takes a turn it does not take for the rest: a logarithmic
price axis, the minor ticks that axis needs, a tick label small enough to go
scientific, and a fill count low enough to mark every step. The other 34 are
drawn by the two functions above and nothing else.

The code has overtaken the paragraph above, and the paragraph stays word for word.

Now: the builder draws every VWAP chart, and no VWAP chart labels its price axis in scientific notation. The A01, A03 and A10 blocks below show the code that draws the price axis today (`tools/build_product_manual.py, in _label_price_axis`).

Now: no axis on a base's page carries an offset or a multiplier. Its price, gain and net-units panels label their values in plain decimals (`tools/build_product_manual.py, in _label_plain_axis`). The last A31 block below shows the code that marks every step today (`tools/build_product_manual.py, in _draw_vwap`).

Each of the 38 headings below holds three charts for one base, under one label:
its VWAP chart, its weekly chart and its price trace. The VWAP chart draws the
fills. The weekly chart and the price trace draw the market those fills ran in,
from the Stone Tablet rows the next two sections set out.

Now: each heading holds one page for its base: the VWAP chart with its pairs, its pair gains split into captured and preserved, its market cycle count beside its pair counts, and its net units. No weekly chart, cycle view or price trace is drawn (`tools/build_product_manual.py, in _draw_vwap`).

### A01

![A01, 900 fills, a logarithmic price axis, and a net-units panel that empties twice.](figures/vwap_a01.png)

The most-traded base of the 38, and one of the two charts whose price axis runs
logarithmic. Both lines step down together to about 1.00 by early May, then to
about 0.67 at the end of June, where the sell line settles below the buy line
and stays there. The net-units panel peaks at 1,037 units in late June and ends
at 209, with two near-vertical drops.

The axis is a measurement, not a choice. A01's fills run from 0.2118 to
2.1805, a span of 10.30, and the module turns the axis logarithmic above eight.
A03 is the only other chart over that line.

The code has overtaken the paragraph above, and the paragraph stays word for word.

Now: the builder turns the axis logarithmic above eight. On the 20 November export that covers A01 at 20.71, A03 at 57.57 and A06 at 9.30, and no other chart (`tools/build_product_manual.py, in _label_price_axis`).

```python
def _label_price_axis(axis: Axes, prices: Sequence[float]) -> None:
    lowest = min(prices, default=0.0)
    if lowest > 0 and max(prices) / lowest > LOG_AXIS_SPAN:
        axis.set_yscale("log")
    _label_plain_axis(axis.yaxis)
```

### A02

![A02, 495 fills, with the sell line above the buy line for the whole window.](figures/vwap_a02.png)

The sell line runs above the buy line across the whole window and the two meet
in September. Net units climb to 11,699 in mid-August and end at 4,765.

### A03

![A03, 459 fills, ending at the lowest index of the eight most-traded assets.](figures/vwap_a03.png)

The second logarithmic axis, at a span of 13.25. Both lines hold near 0.09
through June, then break down in mid-July. Net units end at the highest point
of the window, 18,510.

A logarithmic axis labels the powers of ten. A03's fills run from 0.01682 to
0.22281, a window holding one of them, and A01's window holds one as well. The
module adds five minor ticks per decade and gives them the same price formatter
as the major ones, which is what puts 0.2000 down to 0.0200 on this axis.

The code has overtaken the paragraph above, and the paragraph stays word for word.

Now: a logarithmic price axis labels 1, 2, 3, 5 and 7 times each power of ten, written as plain decimals. On the 20 November export the A03 axis reads nine prices, from 0.005 up to 0.2, where it read only two powers of ten. A01 reads seven, from 0.1 up to 2, and A06 reads six, from 0.003 up to 0.03 (`tools/build_product_manual.py, in _label_price_axis`).

```python
PRICE_LOG_SUBS = (1.0, 2.0, 3.0, 5.0, 7.0)

if axis.get_scale() == "log":
    axis.get_major_locator().set_params(subs=PRICE_LOG_SUBS)
    axis.set_major_formatter(price_label)
    axis.set_tick_params(which="minor", label1On=False)
    return
```

### A04

![A04, 322 fills, with more sells than buys and both lines rising.](figures/vwap_a04.png)

One of eleven charts with more sells than buys. Both lines dip to about 0.22 in
early June and climb after it. Net units step from about 120 to about 500
through late July.

### A05

![A05, 261 fills, the highest final index of the eight most-traded assets.](figures/vwap_a05.png)

The buy line rises from 359.67 to 485.05, the largest climb among the eight in
the combined chart. Net units fall to near zero in mid-July, then rebuild to
about 0.20.

### A06

![A06, 230 fills, with the two lines converging from mid-June.](figures/vwap_a06.png)

The sell line runs above the buy line until mid-June, then the two converge and
the sell line finishes just below. Net units grow to 47,574 and end at 44,795.

### A07

![A07, 226 fills, with a step down at the start of June.](figures/vwap_a07.png)

One step down at the start of June takes the buy line from about 0.044 to about
0.039, and a slow decline follows. The sell line crosses below the buy line at
that same step.

### A08

![A08, 220 fills, with the sell line crossing below the buy line in mid-June.](figures/vwap_a08.png)

The crossing holds for the rest of the window. Net units peak at 15,301 in
mid-August, then fall to 9,483.

### A09

![A09, 196 fills, with both lines flat from July onward.](figures/vwap_a09.png)

Both lines rise to a peak near 1 May, then fall to a flat run from July. Net
units drop from 140 to about 20 at the end of June and hold near 40 after that.

### A10

![A10, 191 fills, priced near six millionths of a dollar.](figures/vwap_a10.png)

The lowest-priced base in the record. The buy line holds near 6.3e-06 from late
April while the fill dots fall from 8.0e-06 to 2.3e-06. Net units spike to
1.02e+08 in late April and end at 3.22e+07.

A10 is the only base whose fills fall under a tenth of a cent. The next lowest
is A29 at 0.001479, so A10 alone reaches the last branch of the tick
formatter, and this is the only chart of the 38 labelled in scientific
notation.

The code has overtaken the paragraph above, and the paragraph stays word for word.

Now: no VWAP chart labels its price axis in scientific notation. The A10 axis is linear and reads 0.000002 up to 0.000008, where it read 2 up to 8 under a 1e-6 multiplier, and a logarithmic axis writes each label with `price_label` (`tools/build_product_manual.py, in _label_price_axis`).

Now: the A10 net-units panel reads 0 up to 100000000 whole units, where it read 0.0 up to 1.0 under a 1e8 multiplier. Every number axis the builder draws takes its labels from `_label_plain_axis`, so none carries an offset or a multiplier (`tools/build_product_manual.py, in _label_plain_axis`).

```python
PRICE_LABEL_DIGITS = 6


def price_label(value: float, _position: float | None = None) -> str:
    return np.format_float_positional(
        value,
        precision=PRICE_LABEL_DIGITS,
        unique=False,
        fractional=False,
        trim="-",
    )


axis.axes.ticklabel_format(axis=axis.axis_name, style="plain", useOffset=False)
```

### A11

![A11, 178 fills, and the largest rise of the 38.](figures/vwap_a11.png)

The buy line rises from 0.01722 to 0.02979, an index of 1.730 and the largest
of the 38. Both lines climb through August. Net units drop across that same
climb, 2,669 down to 1,107.

### A12

![A12, 159 fills, with the sell line dropping below the buy line at the start of June.](figures/vwap_a12.png)

The buy line holds near 0.0098 through May and the sell line near 0.0105, then
both step down at the start of June. Net units reach 17,089 in early August and
end at 11,612.

### A13

![A13, 147 fills, with the sell line above the buy line throughout.](figures/vwap_a13.png)

The sell line stays above the buy line for the whole window, ending near 15.4
against 14.7. Net units peak at 7.13 and end at 4.71.

### A14

![A14, 141 fills, ending 21 August.](figures/vwap_a14.png)

The window closes on 21 August, the earliest close of the 38 apart from A37.
The two lines run together until the start of June, then split, with the sell
line about 100 dollars above through June and July. They meet again in August.

### A15

![A15, 124 fills, with the two lines splitting at the start of June.](figures/vwap_a15.png)

The highest-priced base in the record. Both lines hold near 78,000 through May.
At the start of June the sell line drops to about 68,000 and the buy line to
about 72,000, and the gap holds until late August. Net units end at 0.0031.

### A16

![A16, 124 fills, with the sell line above the buy line until mid-June.](figures/vwap_a16.png)

The sell line peaks near 312 in mid-May, about 30 dollars above the buy line,
and crosses below it in mid-June. Net units end at 0.34.

### A17

![A17, 119 fills, with both lines nearly flat after June.](figures/vwap_a17.png)

The buy line sits near 0.362 and the sell line near 0.382 from mid-June to the
close, a gap of about 0.02 held across eleven weeks.

### A18

![A18, 119 fills, with the two lines almost touching across the window.](figures/vwap_a18.png)

The two lines run within about 0.01 of each other for the whole window. Net
units spike to 175 at the start, then hold near 55.

### A19

![A19, 113 fills across 22 days in August.](figures/vwap_a19.png)

The second-shortest window of the 38. The buy line falls from 0.00395 to about
0.0030 in the first four days, then flattens. The two lines nearly overlap
after 17 August.

### A20

![A20, 87 fills, with the sell line crossing below the buy line in mid-August.](figures/vwap_a20.png)

Buys number 32 against 55 sells. The buy line starts at 0.0698 and falls to
0.0337 across 24 days, the steepest fall of the three assets that start in
August.

### A21

![A21, 83 fills, with both lines turning up in the last two weeks.](figures/vwap_a21.png)

The sell line falls below the buy line at the start of June and stays there
until late August, when both turn up and cross again.

### A22

![A22, 80 fills, with the two lines meeting in mid-August.](figures/vwap_a22.png)

The sell line runs above the buy line from May to mid-August, then the two
converge near 0.088 and finish together. Net units end at 1,153.

### A23

![A23, 77 fills, with the two lines within about a dollar of each other.](figures/vwap_a23.png)

Both lines hold near 85 through May, step to about 83 at the start of June, and
end within a dollar of each other. Net units end below one whole unit, at 0.75.

Now: A23's page draws no cycle panel. Its pair panel splits each pair's gain into captured and preserved, beside its market cycle count (`tools/build_product_manual.py, in _draw_pairs`).

### A24

![A24, 75 fills, with both lines falling by more than half.](figures/vwap_a24.png)

A July starter. The buy line falls from 0.02809 to 0.01168 in eight weeks, and
the sell line converges onto it by the close. Net units end at 13,268.

### A25

![A25, 74 fills, with a step down at the start of June.](figures/vwap_a25.png)

The sell line falls from 1.27 to 0.87 across late May and early June, crossing
below the buy line, and the two hold about 0.04 apart afterwards.

### A26

![A26, 73 fills, with the sell line above the buy line from late July.](figures/vwap_a26.png)

The sell line jumps from 0.42 to 0.52 in the last week of July, then settles
near 0.50 against a buy line near 0.476.

### A27

![A27, 73 fills, with the sell line about 0.02 above the buy line throughout.](figures/vwap_a27.png)

The gap between the two lines holds across the whole window, and both drift
down. Net units grow to 311 and end at 285.

### A28

![A28, 66 fills, with more sells than buys.](figures/vwap_a28.png)

29 buys against 37 sells. The sell line peaks near 72.6 in early June and ends
near 67, and the buy line holds between 61 and 65 across the window.

### A29

![A29, 63 fills, with both lines rising through August.](figures/vwap_a29.png)

23 buys against 40 sells. The buy line rises from 0.001603 to 0.002051, and the
sell line rises faster, ending about 0.0007 above it. Net units drop across the
window, 29,987 down to 12,032.

### A30

![A30, 58 fills, with both lines falling steadily.](figures/vwap_a30.png)

The sell line runs about 0.1 above the buy line from June to late August, then
the two converge near 2.05. Net units end at 26.

### A31

![A31, 25 fills, thin enough for the two lines to carry a dot per step.](figures/vwap_a31.png)

The first of the eight thin charts. The sell line starts at 0.1048, steps down
through June and July, and crosses below the buy line in late July. Net units
end at 626.

25 fills is under the module's threshold of 30, so both lines carry a marker at
every step. Sixteen dots sit on the buy line and nine on the sell line. The
seven charts after this one are drawn the same way.

The code has overtaken the paragraph above, and the paragraph stays word for word.

Now: the builder marks every step only on a chart of 30 fills or fewer. On the 20 November export A31 holds 73 fills, so its chart carries no step marker, and the two charts that mark every step are A37 and A38 (`tools/build_product_manual.py, in _draw_vwap`).

```python
STEP_DOT_MAX_FILLS = 30

marker = "o" if len(fills) <= STEP_DOT_MAX_FILLS else "None"
for side, line in (("buy", buy_v), ("sell", sell_v)):
    price.plot(
        stamps,
        line,
        color=pens[side],
        lw=1.4,
        marker=marker,
        markersize=4,
        zorder=3,
        label=f"running {side} VWAP",
    )
```

Now: every step dot is `DOT_PT` across, the size of every pair gain dot on the page (`tools/build_product_manual.py, in _draw_vwap`).

```python
marker = "o" if len(fills) <= STEP_DOT_MAX_FILLS else "None"
for side, line in (("buy", buy_v), ("sell", sell_v)):
    price.plot(
        stamps,
        line,
        color=pens[side],
        lw=DATA_LINE_PT,
        marker=marker,
        markersize=DOT_PT,
        markeredgewidth=0.0,
        zorder=3,
        label=f"running {side} VWAP",
    )
```

### A32

![A32, 24 fills, with eight buys and sixteen sells.](figures/vwap_a32.png)

A thin chart. The buy line holds near 0.4225 until late August, then rises to
0.4310. The sell line jumps from 0.444 to 0.481 in the same week.

### A33

![A33, 23 fills across 12 days, the shortest window of the 38.](figures/vwap_a33.png)

A thin chart, and the shortest window here. Eight buys against fifteen sells.
Both lines step up once, on 28 August.

### A34

![A34, 23 fills, with the sell line stepping up sharply on 22 August.](figures/vwap_a34.png)

A thin chart. The sell line climbs from 0.1645 to about 0.202, while the buy
line moves from 0.1696 to 0.1748 across the same six weeks.

### A35

![A35, 16 fills, with the buy line flat from late July.](figures/vwap_a35.png)

A thin chart. The buy line settles at 0.1605 in late July and holds. The sell
line dips to 0.159 in early August, then steps back to 0.1648.

### A36

![A36, 6 fills, three buys and three sells.](figures/vwap_a36.png)

The buy line is nearly flat at 46.33, since all three buys land near one price.
The sell line runs about 5 dollars above it. Net units end at 0.49.

### A37

![A37, 6 fills, closing 16 August.](figures/vwap_a37.png)

The earliest close of the 38. Three buys and three sells, all inside four
weeks. The buy line drifts from 0.0600 to 0.0590.

### A38

![A38, 5 fills, one buy and four sells.](figures/vwap_a38.png)

The only base in the record with a single buy. One buy makes the buy line a
single horizontal line at 2,148.63 and its index exactly 1.000. The sell line
rises across the four sells, 2,307 up to 2,577. Net units drop across the
window, 0.0114 down to 0.0088.

Now: A38's page draws no cycle panel. Its pair panel splits each pair's gain into captured and preserved, beside its market cycle count (`tools/build_product_manual.py, in _draw_pairs`).

## Trade grading

One function in `src/trading/trade_grader.py` grades a completed fill, on four
axes and no more. Execution scores against a reference price at the decision,
timing across the prices after the trade, strategy across the shift in the
rolling S/B figure, and outcome against realised profit per unit. An axis whose
price inputs are absent is left out, and the overall figure is the unweighted
mean of the axes that scored — 0.5 when none of them could.

```python
def grade_trade(record: TradeRecord, ctx: PriceContext) -> TradeGrade: ...


def _score_execution(...): ...
def _score_timing(...): ...
def _score_strategic(...): ...
def _score_outcome(...): ...
```

A second function maps that mean to a letter.

```python
def _letter_from_numeric(num: float) -> str:
    if num >= 0.93:
        return "A+"
    elif num >= 0.85:
        return "A"
    elif num >= 0.70:
        return "B"
    elif num >= 0.55:
        return "C"
    elif num >= 0.40:
        return "D"
    else:
        return "F"
```

The market regime rides beside the grade rather than inside it.
`PriceContext.regime_tag` reaches `TradeGrade.regime` and the rationale text,
and it carries no sub-score of its own, which is why a rationale can read five
terms while the grade rests on four.

`grade_trades` runs the batch.

The screen these grades reach is in
[the History tab reference](08-tabs/history.md).

## Gate logs behind each trade

A fill says what happened. The gate log says which decision produced it.

`gate_light_row` in `src/trading/gate_vocabulary.py` returns nineteen lights
for one decision, the scrum bank first and the fold bank second, each entry
carrying its bank, label, state and colour. The History table and the Simulator
draw their lights from that one function, so both surfaces name the same gates
in the same order. The labels themselves, and the indicator readings behind
them, are in [the indicator reference](07-indicators.md).

**The count "nineteen lights" in the paragraph above is overtaken.** It is not edited and not removed.

Now: the function returns eighteen lights, ten scrum then eight fold (`src/trading/gate_vocabulary.py, in gate_light_row`).

`lookup_gate_entry` in `src/exchange/history_helpers.py` pairs each fill with
the nearest gate entry for the same bot. The tolerance is 60 seconds either
side of the fill, and a fill that finds an entry inside that window carries its
gate. A fill that finds none carries no gate.

```python
JOIN_TOLERANCE_SECONDS = 60.0


def gate_cell_text(entry: Optional[dict]) -> str:
    if not entry:
        return "no record"
```

A fill with no entry reads "no record" in the Gates column, and its tooltip
says no gate record joined to the trade. Nothing measures coverage over a set
of fills, and nothing names a reason a fill has no gate.

### One gate log per exchange and per sector

A decision is written to the venue it was taken on and the sector of the market
it was taken in. The path is `trade/gate/<exchange>/<sector>/gate.log` under the
log root, and the row carries its own sector in `data.asset_class`, so a row
names the file it is in.

```
~/.acervator_logs/trade/gate/coinbase/crypto/gate.log
~/.acervator_logs/trade/gate/robinhood/crypto/gate.log
~/.acervator_logs/trade/gate/robinhood/stocks/gate.log
```

`src/core/log_paths.py, in gate_log_path` composes it, and `path_segment` folds
each name to one lowercase directory, so a venue id cannot reach a parent
directory through the path. `src/core/logging_engine.py, in
LogManager._gate_writer_for` holds one writer per pair and opens it on the first
decision, so every bot on one venue trading one sector appends to a single file.

The sector reaches the writer from the bot.
`src/trading/scrumming/snapshots.py, in _emit_gate_decision_at_fire` reads
`BotContainer._asset_class` for the traded symbol, which answers the sector the
venue's market recording holds, then the sector the bot's own config declares,
then crypto. The Simulator answers the same question through
`src/simulator/sim_bus.py, in sim_asset_class`, so a sim decision is filed where
its live twin is filed.

The following sentence is overtaken:

> `src/trading/scrumming/snapshots.py, in _emit_gate_decision_at_fire` reads
> `BotContainer._asset_class` for the traded symbol, which answers the sector the
> venue's market recording holds, then the sector the bot's own config declares,
> then crypto.

Now: `BotContainer._asset_class` answers the sector the venue's market recording
holds, then the sector the bot's config names, then its venue's class: stocks on
a broker, crypto on every other venue (`src/trading/scrumming/sizing.py, in
venue_class`).

Each pair's active file rotates at 50 MB and keeps five backups, so one pair
bounds at 300 MB and each further pair adds 300 MB of its own.

#### Reading every decision, wherever it was written

`src/core/log_paths.py, in gate_log_files` lists every gate log once: the
pre-split file while it is still there, then each pair's archive members,
rotations and active file. Every reader goes through it.

| reader | what it draws |
|---|---|
| `src/trading/live_log_reader.py, in live_gate_decisions` | the entries the History tab and the parity tools join against |
| `src/exchange/history_helpers.py, in build_page_gate_index` | the per-page bot-and-minute index |
| `src/gui/history_tab.py, in read_join_indexes` | the same index, read off the GUI thread |
| `src/simulator/gate_log_source.py, in GateLogSource.files` | the Simulator's read-only `GateRow` records |
| `src/simulator/sim_bus.py, in sim_log_paths` | the paths the parity report prints |
| `tools/capture_live_baseline.py, in gate_members` | the baseline snapshot's latch distribution |

Now: the History tab reads that index in steps of about 8 ms on the GUI thread, not off it (`src/gui/history_tab.py, in read_join_indexes`).

#### What became of the records written before the split

`src/core/logging_engine.py, in migrate_legacy_gate_logs` carries them, once,
when the first `LogManager` of a build with this layout is built. It runs before
any gate writer opens, so no handle is held on a file it moves.

Each pre-split file leaves every reader's view in one rename before any bucket
file appears, under a `.consumed-` name the archive member will take. A file
whose records all belong to one pair is then renamed again into that pair's
archive, with no byte copied. A file holding more than one pair is streamed into
a `.pending-` file per pair, and each is promoted in turn. A carry cut short
leaves the `.consumed-` name in place and the next `LogManager` finishes it, so
a decision is never recorded twice.

An archive member never rotates and nothing prunes it. The records are
decisions behind real fills, not a running stream.

Measured over a full-size copy of the operator's own gate records, with no write
to his tree:

```
in     6 files   167,947 decisions   268,798,267 bytes
out    7 files   167,947 decisions   268,798,267 bytes   1.81 seconds

gate/coinbase/crypto/archive/     6 files, the five rotations and the active file
gate/fleet_sim/crypto/archive/    1 file, 136 decisions an older simulator wrote
```

The byte totals are equal because the carry copies each line as the bytes on
disk hold it. The two destinations are the two values the `exchange` field
carries across those records: `coinbase` on 167,811 of them and `fleet_sim` on
136. No record carried a sector, so every one is filed under the sector
`src/core/logging_engine.py, in default_gate_sector` answers, which is the
sector `BotContainer._asset_class` answers for a market the recording labels
none.

The following sentence is overtaken:

> No record carried a sector, so every one is filed under the sector
> `src/core/logging_engine.py, in default_gate_sector` answers, which is the
> sector `BotContainer._asset_class` answers for a market the recording labels
> none.

Now: no record carried a sector, so every one is filed under crypto, the sector
`src/core/logging_engine.py, in default_gate_sector` answers. For a market the
recording labels none, `BotContainer._asset_class` answers the sector the bot's
config names, else its venue's class.

Two controls were read on the same copy. A comparison of the line sets before
and against after reports `lost=1` when one decision is removed from the result
and `duplicated=1` when one is repeated, so the equal reading above is a
measurement. A carry interrupted after its first pair was promoted reads 3,245
of 3,381 decisions readable, 136 lost and 0 duplicated; the next `LogManager`
reads 3,381, 0 lost and 0 duplicated.

## Weekly candles behind the fills

The 38 charts above draw fills. This set draws the market those fills ran in.
Each panel is one charted base and carries the same label, ten panels to a page.

The bars are built here, not fetched. `weekly_bars` in
`tools/build_product_manual.py` groups a base's five-minute Stone Tablet rows by
the Monday 00:00 UTC that `week_start_ms` returns for each stamp. Each group
gives one bar: the first row's open, the highest high across the group, the
lowest low across the group, and the last row's close. A week the venue recorded
no trade in produces no bar.

One week of one series checks that rule against hand arithmetic. On A05, the
week opening 2026-05-18 holds 2,016 five-minute rows.

```
weekly_bars   open 535.96  high 688.52  low 515.24  close 662.04
by hand       open 535.96  high 688.52  low 515.24  close 662.04
control       a last-open rule returns 662.10 for the open
```

The control matters because three of the four figures survive a wrong grouping.
A rule taking the last open rather than the first moves only the open, and the
comparison reports it.

A panel's price axis turns logarithmic when its highest high exceeds its lowest
low more than eightfold, the same rule the per-asset charts above use.

One sentence above is overtaken. It is quoted whole, and the sentence that
replaces it follows.

> Each panel is one charted base and carries the same label, ten panels to a page.

Each charted base has a weekly chart of its own, and it sits in that base's group
above, beside that base's VWAP chart.

`_write_asset_weekly` in `tools/build_product_manual.py` writes one figure per
base, named for the base's label and titled with it.

Each weekly chart labels its price axis with `_label_price_axis`, the helper
every VWAP chart uses, on the lows and highs of its bars. Five of them run
logarithmic: A01, A03, A04, A05 and A13. Each reads its prices at 1, 2, 3, 5 and
7 times each power of ten, where it read only the powers of ten. A01 reads
twelve prices from 0.2 up to 30, and A05 reads five from 200 up to 1000. The A10
axis reads 0.000002 up to 0.000012, where it read 0.2 up to 1.2 under a 1e-5
multiplier.

```python
_label_price_axis(axis, [bar[3] for bar in bars] + [bar[2] for bar in bars])
```

Now: the builder draws no weekly chart. Each base's page counts its market cycles on its five-minute candles and draws no cycle panel (`tools/build_product_manual.py, in market_cycle_count`).

## The price at the finest resolution the record carries

Five minutes is the finest resolution the Stone Tablets hold.
`StoneTabletsRegistry` in `src/trading/stone_tablets/registry.py` stores every
tablet at that step and rolls every longer timeframe up from it, so no finer
price exists in this repository. These panels plot the close of every
five-minute candle across the recorded window, one line per charted base.

The weekly bars above and these lines read the same rows and answer different
questions. A weekly bar hides what happens inside its week, and inside the week
is where the Scrum and Fold cycle works. A week that opens and closes at the
same price can still hold the swings the engine sells into and buys back from.

Each charted base has a price trace of its own, and it sits in that base's group
above, under the same label as that base's VWAP chart and weekly chart.

`_write_asset_traces` in `tools/build_product_manual.py` writes one figure per
base, from the same five-minute rows the weekly bars are built from.

Each price trace labels its price axis with `_label_price_axis` on its
five-minute closes. The traces of A01, A03, A04, A05 and A13 run logarithmic
and read the same prices as their weekly charts. The A10 trace reads 0.000002
up to 0.000012, where it read 0.2 up to 1.2 under a 1e-5 multiplier.

```python
closes = [row[4] for row in rows]
axis.plot(stamps, closes, color=accessible_series()[0], linewidth=0.5)
_label_price_axis(axis, closes)
```

Now: no weekly bar and no price trace is drawn. Each base's page draws its five-minute candles across its whole window (`tools/build_product_manual.py, in _draw_candles`).
