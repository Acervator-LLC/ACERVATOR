# VWAP Charts and Trade Grading

Reference. This page sets out what the manual build draws from the operator's venue export, and the gate log behind each trade. The build draws one page for each base and a combined chart, prints a measurement table, and writes a slide deck.

The fill record is the operator's own venue export. This repository holds no copy of it, and no row of it appears in this manual. This page states no figure from the record. The charts, the measurement table and the slides print those figures each time the build runs.

## The venue export the build reads

The build reads every CSV file in the `transactions` folder of its evidence folder (`tools/build_product_manual.py, in export_files`).

The evidence folder is `artifacts/evidence-input/` under the repository root, and the ignore file excludes it. The `--evidence-dir` flag names another evidence folder.

Every chart reads the newest export, the one whose last fill is the latest (`tools/build_product_manual.py, in newest_export`). The record's first fill is on 12 April, the day `BASELINE_DAY` holds.

A row is a fill when its transaction type is a buy or a sell. Advanced Trade Buy and Buy are buys, and Advanced Trade Sell and Sell are sells. Any other row counts under its own transaction type, and a buy or a sell of USD or USDC counts as a quote cash leg. So every asset with a buy or a sell, except USD and USDC, is a charted base.

The side comes from the transaction type, and the size comes from the absolute Quantity Transacted. A plain Sell row carries a negative quantity and a positive Subtotal, and an Advanced Trade Sell row carries the opposite signs. So the reader takes both kinds of sell row the same way. A row with no positive price and quantity stops the read with an error.

The price is the Price at Transaction column. The reader never reads Subtotal or Total, so a fill whose Subtotal rounds to zero keeps its units. Total adds the fee to Subtotal, and a fee is a transaction cost, not a price. The fee column, Fees and/or Spread, enters only the gain of a pair.

`tools/build_product_manual.py, in load_fills`

```python
def load_fills(src: Path) -> tuple[list[Fill], Counter[str]]:
    """Return the fills and drop causes, refusing a non-positive price or quantity."""
    fills: list[Fill] = []
    drops: Counter[str] = Counter()
    for number, row in enumerate(export_rows(src), 1):
        kind = row[EXPORT_HEADER_CELL]
        asset = row["Asset"].strip().upper()
        if kind in BUY_KINDS:
            side = "buy"
        elif kind in SELL_KINDS:
            side = "sell"
        else:
            drops[kind] += 1
            continue
        if asset in QUOTE_ASSETS:
            drops["quote cash leg"] += 1
            continue
        price = parse_money(row["Price at Transaction"])
        qty = abs(parse_money(row["Quantity Transacted"]))
        if not (0.0 < price < math.inf and 0.0 < qty < math.inf):
            message = f"body row {number} carries no positive price and quantity"
            raise ValueError(message)
        fills.append(
            Fill(
                asset=asset,
                when=parse_stamp(row["Timestamp"]),
                side=side,
                price=price,
                qty=qty,
                fee=parse_money(row.get(FEE_CELL, "")),
            )
        )
    return fills, drops
```

## How the VWAP is drawn

`trajectory` walks one base's fills in time order. For each side it keeps a running sum of price times quantity and a running sum of quantity, and it divides one by the other after each fill. So a fill steps the line of its own side and leaves the other line flat. The same walk adds each bought quantity to the net units and takes each sold quantity away. Every sum is a float.

A worked case shows the weighting. One unit at $10 and three units at $20 average 17.50, which is (10 + 60) / 4. The unweighted mean of the two prices is 15.00. The deck's method slide draws this case from `WORKED_BUYS` (`tools/build_product_manual.py, in _deck_method`).

`tools/build_product_manual.py, in trajectory`

```python
def trajectory(
    fills: Sequence[Fill],
) -> tuple[list[datetime], list[float], list[float], list[float]]:
    """Return times and the running buy VWAP, sell VWAP and net units."""
    ordered = sorted(fills, key=lambda f: f.when)
    times: list[datetime] = []
    buy_v: list[float] = []
    sell_v: list[float] = []
    held: list[float] = []
    bn = bd = sn = sd = pos = 0.0
    for fill in ordered:
        if fill.side == "buy":
            bn += fill.price * fill.qty
            bd += fill.qty
            pos += fill.qty
        else:
            sn += fill.price * fill.qty
            sd += fill.qty
            pos -= fill.qty
        times.append(fill.when)
        buy_v.append(bn / bd if bd > 0 else float("nan"))
        sell_v.append(sn / sd if sd > 0 else float("nan"))
        held.append(pos)
    return times, buy_v, sell_v, held
```

## Labels in place of asset names

Every chart, table row and slide names a base by a label such as A01, never by its asset (`tools/build_product_manual.py, in labels_across`). The oldest export that holds at least 38 bases ranks them by fill count, A01 for the most (`label_export`). A base that only the newest export holds takes the next free number, in the order of its first fill. So a label never moves to another base.

Each title, axis label and legend writes a label, a count or a fixed word, so no chart names an asset. A page's file name carries its label too, as in vwap_a01.png (`tools/build_product_manual.py, in asset_figure_name`). The measurement table carries no ticker, no account and no export file name (`measurement_lines`).

The builder groups the newest export's fills by label, never by asset, and draws one page from each group (`tools/build_product_manual.py, in label_groups`). The repository holds one manual, and that manual names no traded asset.

The build writes the charts into `docs/manual/figures/`, which the repository tracks, and `--figures-dir` moves them. [FIGURES.md](FIGURES.md) lists every image there.

`tools/build_product_manual.py, in _draw_vwap`

```python
price.set_ylabel(f"{label} price, USD")
price.set_title(f"{label} — {len(fills)} fills, {note}")
```

## The trajectory and the sell-over-buy ratio

Each base's page carries two readings, and they answer different questions.

The trajectory is the running buy VWAP. It reads what the units held cost on average, and it keeps moving while the position is open. A falling line says that average cost fell as more units were bought. It is not profit, and it does not become profit until units are sold. No sale enters the line.

The sell-over-buy ratio is the final sell VWAP over the final buy VWAP of one base, across every fill in the export. The ratio is where the two lines of a page end (`tools/build_product_manual.py, in base_rows`). Above 1.000 the average sale price beat the average buy price. Below it the average sale came in under the average cost. The ratio reads how the closed trades performed, and nothing else.

The ratio counts only what completed on both sides, so it says nothing about the units still held. The trajectory counts every buy and no sale, so it says nothing about whether a sale cleared its cost. Neither reading stands in for the other.

A base with fewer than four fills on either side carries no ratio, because a mean over three fills or fewer moves with any one of them. Its page then prints "not read" (`tools/build_product_manual.py, in sale_ratio_text`). The measurement table divides the two averages for every base, with no such floor (`measurement_lines`).

The platform's own average entry price differs from the buy line. It follows the open position only: a buy re-weights it, a sell leaves it alone, and a full close resets it to zero (`src/exchange/position_health.py, in compute_position_health`). The buy line counts every buy in the export and never resets.

`tools/build_product_manual.py, in sell_over_buy`

```python
def sell_over_buy(row: BaseRow) -> float | None:
    """Return ``row``'s sell VWAP over its buy VWAP, or None when a side holds fewer
    than ``RATIO_MIN_SIDE_FILLS`` fills."""
    if min(row.buys, row.sells) < RATIO_MIN_SIDE_FILLS or row.final_buy_vwap <= 0.0:
        return None
    return row.sell_vwap / row.final_buy_vwap
```

## The combined chart

`tools/build_product_manual.py, in _draw_combined` draws the eight bases with the most fills on one axis. Each line is that base's running buy VWAP divided by its own first buy VWAP. The first buy VWAP is the price of the first buy fill, so no later fill moves it. A base priced in cents and a base priced in thousands share one axis and one scale. A base with no buy draws no line.

A rule at 1.0 marks the first value. The legend sits below the plot in four columns and gives each label with its fill count. The note under the axis counts the charted bases and names USD and USDC as the quote currencies it leaves out.

![The running buy VWAP of the eight assets with the most fills, each divided by its own first buy VWAP.](figures/vwap_combined.png)

Five pens carry the eight lines. `accessible_series` keeps each series colour that reaches the large-text contrast floor of 3.0 on the white page (`src/core/contrast.py, in AA_LARGE_FLOOR`). Five of the eight do, so the first five lines run solid and the last three run dashed in the first three pens.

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

`tools/build_product_manual.py, in _draw_combined`

```python
for place, label in enumerate(ranked[:COMBINED_BASES]):
    times, buy_v, _, _ = trajectory(groups[label])
    first = next((value for value in buy_v if not math.isnan(value)), 0.0)
    if first <= 0.0:
        continue
    axis.plot(
        np.asarray(times),
        [value / first for value in buy_v],
        color=pens[place % len(pens)],
        lw=1.5,
        ls="-" if place < len(pens) else (0, (5, 2)),
        label=f"{label} ({len(groups[label])})",
    )
```

## How to read a base's page

`tools/build_product_manual.py, in _draw_vwap` draws one upright page for each labelled base the newest export holds. Three panels share one time axis: the price panel, the pair panel and the net-units panel. The page is sized so its heading, the chart and its caption fill one page of the manual. The title gives the label, the fill count and the band setting.

Every chart takes its colours and type sizes from `tools/design_system.py, in COLORS` and `TYPE`.

### The page layout

The constants below place the three panels and the two legends. The chart legend sits at the foot of the page in three columns: the band and the candles, the Fold and Scrum triangles, and the two VWAP lines. The pair legend sits under the pair panel in two columns. So no legend covers a candle, an order or a line.

`tools/build_product_manual.py, in ASSET_PAGE_SIZE`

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

### The price panel

The price panel draws:

- the Bollinger band, as a grey channel;
- each five-minute candle, as a grey line from its low to its high (`_draw_candles`);
- each Fold, a buy order, as an up triangle, and each Scrum, a sell order, as a down triangle, at its price on its own candle (`_draw_orders`);
- the running buy VWAP and the running sell VWAP;
- a hatch over any stretch with no candle.

A triangle is 18 points across, the size of the second heading, with a thin edge in the page colour. The Fold triangles and the buy line take the first series colour, and the Scrum triangles and the sell line take the sixth (`tools/build_product_manual.py, in ORDER_MARKS`).

Each VWAP line steps at a fill of its own side and holds flat across a fill of the other side. A page of 30 fills or fewer marks each step with a dot (`STEP_DOT_MAX_FILLS`). The dot is as tall as a lowercase letter of the 9-point caption type, the size of a pair's gain dot (`DOT_PT`).

`tools/build_product_manual.py, in _draw_vwap`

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

### The pair panel

The pair panel marks each Scrum-Fold and Fold-Scrum pair at its later order. A stem runs from zero to the pair's gain after fees, as a percent of the sale. The lower part of the stem is the captured share and the upper part is the preserved share. A dot ends each stem, in the win colour where the pair gained and the loss colour where it did not.

The panel title counts each direction's pairs beside the market cycles, the pairs that gained, and the median gain (`tools/build_product_manual.py, in _draw_pairs`). A page with no pair says so in that title.

`tools/build_product_manual.py, in _draw_pairs`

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

### The net-units panel

The net-units panel draws every bought quantity less every sold quantity, running, in the accent colour and filled down to zero. It answers what the price panel cannot: whether the base position grew. Its title carries the base's sell-over-buy ratio.

`tools/build_product_manual.py, in _draw_vwap`

```python
units.fill_between(
    stamps,
    held,
    0.0,
    color=ink("accent"),
    alpha=0.35,
    linewidth=0.0,
)
units.plot(stamps, held, color=ink("accent"), lw=1.0)
units.set_ylabel("net units")
units.set_title(
    f"net units, buys less sells; sell VWAP over buy VWAP {sale_ratio_text(ratio)}",
    loc="left",
    fontsize=size("cap"),
    color=ink("ink_strong"),
)
```

### The axes

The price axis turns logarithmic when the highest fill price is more than eight times the lowest (`LOG_AXIS_SPAN`). A logarithmic axis labels 1, 2, 3, 5 and 7 times each power of ten, each as a plain decimal of at most six significant digits (`price_label`).

A linear axis carries no offset and no multiplier, so no axis on a page reads in scientific notation (`tools/build_product_manual.py, in _label_plain_axis`). The time axis gives the day and the month.

`tools/build_product_manual.py, in _label_price_axis`

```python
def _label_price_axis(axis: Axes, prices: Sequence[float]) -> None:
    lowest = min(prices, default=0.0)
    if lowest > 0 and max(prices) / lowest > LOG_AXIS_SPAN:
        axis.set_yscale("log")
    _label_plain_axis(axis.yaxis)
```

## The Bollinger band behind the price

A grey channel sits behind the candles of each price panel. It is a Bollinger band at period 20 and width 2, on the venue's five-minute candles. The chart calls `BollingerBands.bands`, and the voting panel reads the same class, so the chart holds no second copy of the formula. [The indicator reference](07-indicators.md#bollinger-bands) sets out that formula.

The channel is shaded between the upper and lower lines. The two outer lines are solid, and the middle line is dashed (`tools/build_product_manual.py, in _draw_band`). Where a chart has no band, its title says "no band".

A band entry needs 20 closes. `candle_band` keeps one entry for each candle the band covers, and it flags an entry whose 20 closes are all equal as an entry with no width.

The upper line is two standard deviations above the recent average price. So a Scrum triangle on it or above it is a sale made at the top of the price's recent range. The lower line is the mirror: a Fold triangle on it or below it is a purchase made into the bottom of that range. Those two readings are the reason the band is drawn.

A triangle inside the channel is an ordinary trade. An order at an edge says nothing about profit. It says where in the recent price distribution the trade landed.

`band_tally` counts, for each chart, its band entries, the entries with no width, the fills on a candle that carries a band, and the fills at or past each edge. The deck's two band slides print those counts (`tools/build_product_manual.py, in band_tally`).

`tools/build_product_manual.py, in CHART_BAND`

```python
CHART_BAND = BollingerBands(period=20, std_dev=2.0)
BAND_BAR_MS = 300_000
BAND_BAR_NAME = "five-minute"
```

### Where the candles come from

The Stone Tablets hold five-minute candles, the finest step they store, and every longer timeframe rolls up from them (`src/trading/stone_tablets/registry.py, in NATIVE_TIMEFRAME`). So no finer price exists in this repository. The build reads the tracked tablet of each charted base (`tablet_candles`).

A candle cache in the evidence folder fills each slot a tablet lacks, and it never replaces a tablet candle (`tools/build_product_manual.py, in fill_slots`). The cache folder is `five_minute_candles`.

A chart's window runs from the five-minute slot of its first fill to the slot of its last. Every slot opens on the five-minute grid of epoch time, so a fill takes the same slot on any machine (`bar_start_ms`). `window_candles` leads the window's candles with the 19 before it, so the band starts at the first fill.

`tools/build_product_manual.py, in window_candles`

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

### Fetching candles

The `--fetch-candles` flag first runs the Stone Tablet catch-up over the tracked tablets of the charted bases, as [the Simulator tab reference](08-tabs/simulator.md) sets out. A refusal in that catch-up ends the fetch with exit code 1, before the cache asks the venue for anything (`tools/build_product_manual.py, in catch_up_charted`).

Then `fill_candle_cache` asks the venue for each charted base's missing slots. Those are the stretches of the chart window, opened early for the band, that lie before the tablet's first candle or after its last (`fetch_spans`). A base whose cache file holds those spans already gets no request.

A build run with no flag runs `fill_candle_cache` too, before it draws a figure, so each chart's missing candles arrive without the flag. Only the flag runs the tablet catch-up (`tools/build_product_manual.py, in main`).

The requests go one at a time, spaced by the venue adapter's pause, and a throttled request or a server error is asked again (`VenueRequests`). A product the venue does not list writes no file. A row off the five-minute grid, or one whose high and low do not hold its open and close, stops the fetch (`venue_rows`). The flag builds no PDF.

`tools/build_product_manual.py, in catch_up_charted`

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

### Where a chart draws a hatch

A chart hatches any stretch of its window where neither the tablets nor the cache holds a candle, and writes the dates in the hatch. It draws no band there. `lacking_spans` finds the stretch before the first candle and the stretch after the last, and `_draw_uncovered` hatches each.

The build also names each hatch on the line it prints for that chart, as "no five-minute candles" and the two dates (`tools/build_product_manual.py, in _write_asset_vwap`).

`tools/build_product_manual.py, in lacking_spans`

```python
if start_ms < first_ms:
    spans.append((start_ms, min(first_ms - BAND_BAR_MS, end_ms)))
if end_ms > last_ms:
    spans.append((max(last_ms + BAND_BAR_MS, start_ms), end_ms))
```

## Pairs by order time and MOTD

The builder pairs each base's orders by their time and by the Minimum Opposing Trade Distance, the MOTD ([the novel concepts](05-novel-concepts.md)).

By default every pair clears a 5% MOTD, and the build reads no saved bot setting (`src/trading/order_pairing.py, in DEFAULT_MOTD_PCT`).

The `--motd` flag sets another percent for one build, above 0 and at most 50 (`tools/build_product_manual.py, in motd_percent`).

- An order is the fills of one base and one side stamped in the same second, at their quantity-weighted price (`src/trading/order_pairing.py, in venue_orders`). The export names no order.
- The builder splits one base's orders, in time order, into runs of one side: a run of Scrums, then a run of Folds, then a run of Scrums, and so on.
- A Scrum-Fold pair joins a Scrum of one run to a Fold of the run straight after it. The Fold's price sits at least the MOTD below the Scrum's.
- A Fold-Scrum pair joins a Fold of one run to a Scrum of the run straight after it. The Scrum's price sits at least the MOTD above the Fold's.
- A pair's level is the MOTD level of its first order, so its later order sits on that level or past it (`src/trading/order_pairing.py, in motd_level`).
- Each order of the later run, in time order, takes the latest unpaired order of the earlier run that clears the MOTD with it. An order left over stays unpaired.
- Each order closes at most one pair and opens at most one.
- A pair's units are the smaller of its two orders' quantities. Its extra units are the Fold's units past the Scrum's.
- No pair passes over an order of its own side, so each pair spans only the gap between two neighbouring runs (`src/trading/order_pairing.py, in motd_pairs`).

The rule lives in one module. The builder calls it, and so does the Trade Calculator on [the History tab](08-tabs/history.md#how-the-pair-is-found). Neither holds a copy.

`src/trading/order_pairing.py, in run_pairs`

```python
for closer in later:
    for index in range(len(waiting) - 1, -1, -1):
        if can_pair(waiting[index], closer, motd_pct):
            pairs.append(cycle_pair(waiting.pop(index), closer, motd_pct))
            break
```

### What a pair captured and preserved

A Scrum is "a sale of a position's increased value over the Target Balance", and a Fold folds that value back in ([the novel concepts](05-novel-concepts.md)). A pair's gain is the sale dollars of the pair's units after the sale fee, less what the Fold paid for those units with its fee.

- Captured is the part of the gain the Fold holds as extra units: the cost of its extra units, up to the gain itself. A pair that gains nothing captures nothing.
- Preserved is the rest of the gain, kept as dollars.
- Captured plus preserved equals the gain on every pair.

A page gives each part as a percent of the sale. Only the operator deck gives each pair's dollars, and the build writes that deck outside the repository (`tools/build_product_manual.py, in _deck_pair_dollars`). Each dollar row prints preserved as the gain less the captured part, so its three figures sum (`split_hundredths`).

`tools/build_product_manual.py, in gain_usd`

```python
def gain_usd(pair: CyclePair) -> float:
    """Return ``sale_usd`` less what ``pair.fold`` paid to buy ``pair.units`` back."""
    return sale_usd(pair) - pair.units * unit_cost_usd(pair.fold)


def captured_usd(pair: CyclePair) -> float:
    """Return the cost of ``pair.extra_units`` the pair's own ``gain_usd`` could pay."""
    return min(pair.extra_units * unit_cost_usd(pair.fold), max(0.0, gain_usd(pair)))
```

### Pairs against the lower of buys and sells

The measurement table gives one row per base: its buy and sell orders, the lower of the two, its Scrum-Fold and Fold-Scrum pairs with each one's shortfall against that lower count, its market cycles, and the causes of its unpaired orders. The last row totals every base (`tools/build_product_manual.py, in bound_lines`).

Each unpaired order on the lower side counts under one cause:

- no run of the other side next to its run;
- no order of the run next to it clears the MOTD;
- its run is longer than the run next to it;
- each order of the run next to it that clears the MOTD paired another.

So in each direction the causes sum to the shortfall (`tools/build_product_manual.py, in bound_reading`).

`tools/build_product_manual.py, in bound_lines`

```python
out.append(
    f"| {label} | {buys} | {sells} | {lower} {readings[0].lower_side}"
    f" | {counts} | {cycles.get(label, 0)} | {causes} |"
)
```

## The market cycle count

One market cycle is three alternating touches of the Bollinger band: lower, upper, lower, or upper, lower, upper. The third touch ends that cycle and opens the next one, so one chain of touches holds cycle after cycle (`tools/build_product_manual.py, in market_cycle_count`). With an order at each touch, a cycle reads Fold, Scrum, Fold from the lower line, or Scrum, Fold, Scrum from the upper line.

A touch is a candle whose close or wick reaches a band line or comes within a set tolerance of it. The tolerances are the two the bot's own tick reads around each line (`src/trading/ata_gate_scan.py, in band_touch`).

Each base's page counts its market cycles across its chart window, on the five-minute candles and the band its price panel draws. The pair panel's title states the count beside the pair counts.

- Touches on one side in a row count as one touch, so the touches alternate.
- A candle whose close reaches both lines gives no touch. Neither does a candle whose wicks reach both lines while its close reaches neither.
- A candle whose close reaches one line and whose wick reaches the other gives two touches, the wick's line first.
- A candle with no band gives no touch, and the chain runs on past it.
- A chain of n touches holds (n - 1) / 2 cycles, rounded down.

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

## The measurement table

`python -m tools.build_product_manual --measure` prints the measurement table and builds no PDF (`tools/build_product_manual.py, in measurement_lines`). It prints, in this order:

- the count of exports read;
- the newest export's reading, in the rows below;
- one row per base: its fills, buys and sells, its first and final buy VWAP, their ratio as an index, and its window;
- one row per base: its buys and sells, its buy and sell VWAP, and their ratio;
- the pairs against the lower of buys and sells, as "Pairs against the lower of buys and sells" sets out.

Each page title's fill count matches its base's row, because both read the newest export.

`tools/build_product_manual.py, in _reading_lines`

```python
def _reading_lines(reading: ExportReading) -> list[str]:
    """Return the ``ExportReading`` rows as the manual's side-by-side table writes
    them."""
    causes = "; ".join(
        f"{cause} {count}" for cause, count in sorted(reading.drops.items())
    )
    return [
        f"Physical rows | {reading.physical_rows:,}",
        f"Body rows | {reading.body_rows:,}",
        f"Fills on a charted base | {reading.fills:,}",
        f"Charted bases | {reading.bases}",
        f"First fill | {day_label(reading.opened)}",
        f"Last fill | {day_label(reading.closed)}",
        f"Rows carrying no fill | {sum(reading.drops.values())}",
        f"Drops by cause | {causes}",
    ]
```

## The evidence slides

The same run writes the evidence slide show, [Prototyping-Trading-Evidence.pptx](../prototyping-evidence/Prototyping-Trading-Evidence.pptx), after the charts and before the PDF. Every figure on a slide comes from the newest export, and every chart on a slide is one this run drew (`tools/build_product_manual.py, in write_evidence_deck`). The `--deck` flag moves the file.

The deck sets out the record, the method, the combined chart and where its lines end, the two readings, and the ratio. It then gives one slide per base with its page, and closes on the band, the grader, what the deck does not claim, and where every figure came from.

With `--operator-deck` and a path, the build writes a second deck that adds each base's pair dollars after its page. It refuses a path inside the repository, so no account dollar figure reaches the repository (`tools/build_product_manual.py, in inside_repository`).

The same pass writes the three figures of [the live evidence reference](../reference/13-live-evidence.md), from the newest export that ends on or before the day `LIVE_EVIDENCE_EXPORT_DAY` holds (`tools/build_product_manual.py, in _write_live_evidence`).

`tools/build_product_manual.py, in write_evidence`

```python
def write_evidence(args: argparse.Namespace) -> None:
    """Write and print each evidence figure and deck from one ``read_evidence`` pass over ``args.evidence_dir``."""
    evidence = read_evidence(args.evidence_dir, args.motd)
    for figure, outcome in write_evidence_figures(
        args.figures_dir, args.evidence_dir, evidence
    ):
        print(console_safe(f"figure {figure}: {outcome}"))
    deck = write_evidence_deck(args.deck, args.figures_dir, evidence)
    print(console_safe(f"deck {args.deck.name}: {deck}"))
    if args.operator_deck is not None:
        dollars = write_evidence_deck(
            args.operator_deck, args.figures_dir, evidence, account_dollars=True
        )
        print(console_safe(f"deck {args.operator_deck.name}: {dollars}"))
```

## The pages, one per base

Each heading below holds the page of one labelled base, drawn from the newest export. The sections above set out what each panel draws.

### A01

![A01, 900 fills, a logarithmic price axis, and a net-units panel that empties twice.](figures/vwap_a01.png)

### A02

![A02, 495 fills, with the sell line above the buy line for the whole window.](figures/vwap_a02.png)

### A03

![A03, 459 fills, ending at the lowest index of the eight most-traded assets.](figures/vwap_a03.png)

### A04

![A04, 322 fills, with more sells than buys and both lines rising.](figures/vwap_a04.png)

### A05

![A05, 261 fills, the highest final index of the eight most-traded assets.](figures/vwap_a05.png)

### A06

![A06, 230 fills, with the two lines converging from mid-June.](figures/vwap_a06.png)

### A07

![A07, 226 fills, with a step down at the start of June.](figures/vwap_a07.png)

### A08

![A08, 220 fills, with the sell line crossing below the buy line in mid-June.](figures/vwap_a08.png)

### A09

![A09, 196 fills, with both lines flat from July onward.](figures/vwap_a09.png)

### A10

![A10, 191 fills, priced near six millionths of a dollar.](figures/vwap_a10.png)

### A11

![A11, 178 fills, and the largest rise of the 38.](figures/vwap_a11.png)

### A12

![A12, 159 fills, with the sell line dropping below the buy line at the start of June.](figures/vwap_a12.png)

### A13

![A13, 147 fills, with the sell line above the buy line throughout.](figures/vwap_a13.png)

### A14

![A14, 141 fills, ending 21 August.](figures/vwap_a14.png)

### A15

![A15, 124 fills, with the two lines splitting at the start of June.](figures/vwap_a15.png)

### A16

![A16, 124 fills, with the sell line above the buy line until mid-June.](figures/vwap_a16.png)

### A17

![A17, 119 fills, with both lines nearly flat after June.](figures/vwap_a17.png)

### A18

![A18, 119 fills, with the two lines almost touching across the window.](figures/vwap_a18.png)

### A19

![A19, 113 fills across 22 days in August.](figures/vwap_a19.png)

### A20

![A20, 87 fills, with the sell line crossing below the buy line in mid-August.](figures/vwap_a20.png)

### A21

![A21, 83 fills, with both lines turning up in the last two weeks.](figures/vwap_a21.png)

### A22

![A22, 80 fills, with the two lines meeting in mid-August.](figures/vwap_a22.png)

### A23

![A23, 77 fills, with the two lines within about a dollar of each other.](figures/vwap_a23.png)

### A24

![A24, 75 fills, with both lines falling by more than half.](figures/vwap_a24.png)

### A25

![A25, 74 fills, with a step down at the start of June.](figures/vwap_a25.png)

### A26

![A26, 73 fills, with the sell line above the buy line from late July.](figures/vwap_a26.png)

### A27

![A27, 73 fills, with the sell line about 0.02 above the buy line throughout.](figures/vwap_a27.png)

### A28

![A28, 66 fills, with more sells than buys.](figures/vwap_a28.png)

### A29

![A29, 63 fills, with both lines rising through August.](figures/vwap_a29.png)

### A30

![A30, 58 fills, with both lines falling steadily.](figures/vwap_a30.png)

### A31

![A31, 25 fills, thin enough for the two lines to carry a dot per step.](figures/vwap_a31.png)

### A32

![A32, 24 fills, with eight buys and sixteen sells.](figures/vwap_a32.png)

### A33

![A33, 23 fills across 12 days, the shortest window of the 38.](figures/vwap_a33.png)

### A34

![A34, 23 fills, with the sell line stepping up sharply on 22 August.](figures/vwap_a34.png)

### A35

![A35, 16 fills, with the buy line flat from late July.](figures/vwap_a35.png)

### A36

![A36, 6 fills, three buys and three sells.](figures/vwap_a36.png)

### A37

![A37, 6 fills, closing 16 August.](figures/vwap_a37.png)

### A38

![A38, 5 fills, one buy and four sells.](figures/vwap_a38.png)

### A39

![A39, 10 fills with every step dotted, and no band: its 15 one-day bars are fewer than the 20 the band needs.](figures/vwap_a39.png)

### A40

![A40, 21 fills with every step dotted, and no band: its 4 one-day bars are fewer than the 20 the band needs.](figures/vwap_a40.png)

## Trade grading

The platform grades each completed fill with `src/trading/trade_grader.py, in grade_trade`, and [the History tab reference](08-tabs/history.md) sets out its four axes, its letters and the Grade column that shows them.

## Gate logs behind each trade

A fill says what happened. The gate log says which decision produced it.

The History tab joins each fill to its bot's nearest gate decision. [The History tab reference](08-tabs/history.md) sets out that join and the gate lights it draws, and [the indicator reference](07-indicators.md) sets out the gates the lights name.

Where the join finds no decision, the tooltip says that no gate record joined to the trade (`src/exchange/history_helpers.py, in gate_cell_tooltip`).

### One gate log per exchange and per sector

The platform writes each decision to the log of the venue it is taken on and the sector of the market it is taken in. The path is `trade/gate/<exchange>/<sector>/gate.log` under the log root. Each row carries its own sector in `data.asset_class`, so a row names the file it is in.

One function composes the path, and `path_segment` folds each name to one lowercase directory name. So a venue id cannot reach a parent directory.

`src/core/log_paths.py, in gate_log_path`

```
~/.acervator_logs/trade/gate/coinbase/crypto/gate.log
~/.acervator_logs/trade/gate/robinhood/crypto/gate.log
~/.acervator_logs/trade/gate/robinhood/stocks/gate.log
```

`src/core/logging_engine.py, in LogManager._gate_writer_for` holds one writer per pair and opens it on the first decision. So every bot on one venue that trades one sector appends to one file.

The sector comes from the bot. `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._emit_gate_decision_at_fire` reads the sector of the traded symbol from `BotContainer._asset_class`.

That method answers the class the venue's market recording holds for the pair, then the class the bot's config names, then crypto (`src/trading/bot_container.py, in BotContainer._asset_class`). The Simulator answers the same question through `src/simulator/sim_bus.py, in sim_asset_class`, so a sim decision lands in the sector of its live twin.

Each pair's active file rotates at 50 MB and keeps five backups (`src/core/logging_engine.py, in NDJSONWriter`). So one pair holds at most 300 MB, and each further pair adds 300 MB of its own.

#### Every reader goes through one list

One function lists every gate log once. It lists the single gate log under the trade folder first, while one is there, then each pair's archive members, rotations and active file. Every reader goes through it.

| reader | what it draws |
|---|---|
| `src/trading/live_log_reader.py, in live_gate_decisions` | the entries the History tab and the parity tools join against |
| `src/exchange/history_helpers.py, in build_page_gate_index` | the per-page bot-and-minute index |
| `src/gui/history_tab.py, in read_join_indexes` | the gate and voting indexes the History tab holds for its pages |
| `src/simulator/gate_log_source.py, in GateLogSource.files` | the Simulator's read-only `GateRow` records |
| `src/simulator/sim_bus.py, in sim_log_paths` | the paths the parity report prints |
| `tools/capture_live_baseline.py, in gate_members` | the baseline snapshot's latch distribution |

`src/core/log_paths.py, in gate_log_files`

```python
found = legacy_gate_logs(trade_dir)
for _venue, _sector, bucket in gate_log_buckets(trade_dir):
    found.extend(_bucket_gate_logs(bucket))
return found
```

#### Carrying the single gate log into the layout

`src/core/logging_engine.py, in migrate_legacy_gate_logs` carries the single gate log under the trade folder, and its rotations, into the archives of their pairs. Each new `LogManager` runs it before its first gate writer opens, so no writer holds a file it moves.

- One rename takes each file out of every reader's view, under a name that starts `.consumed-`.
- A file whose records all belong to one pair moves into that pair's archive in a second rename, and no byte is copied.
- A file that holds more than one pair streams each line, as the bytes on disk hold it, into one `.pending-` file per pair, and the carry promotes each in turn.
- A file that holds no readable record is deleted.
- A carry cut short leaves the consumed file in place, and the next `LogManager` finishes it. So the archives never hold one decision twice.

A record that names no sector lands under crypto, the sector `src/core/logging_engine.py, in default_gate_sector` answers. An archive member never rotates, and nothing prunes it, because its records are decisions behind real fills (`src/core/log_paths.py, in GATE_ARCHIVE_DIR_NAME`).

`src/core/logging_engine.py, in _carry_consumed`

```python
token = consumed.name[len(GATE_CONSUMED_PREFIX) :]
buckets = _buckets_in(consumed, default_sector)
if not buckets:
    consumed.unlink()
    return 0
if len(buckets) == 1:
    venue, sector = next(iter(buckets))
    consumed.replace(gate_archive_dir(venue, sector, trade_dir) / token)
    return 1
pairs = _split_into_pending(consumed, token, default_sector, trade_dir)
for pending, final in pairs:
    pending.replace(final)
consumed.unlink()
return len(pairs)
```
