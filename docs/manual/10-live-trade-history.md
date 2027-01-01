# VWAP Charts and Trade Grading

This reference page tells you what the manual build draws from your trade record. It also tells you where the gate log behind each trade is kept.

Code: `tools/build_product_manual.py, in write_evidence`; `src/core/log_paths.py, in gate_log_files`

The build draws one page for each base and one combined chart. A base is an asset that your bots buy and sell. The build also writes a slide deck. With one flag, it prints a measurement table and builds no PDF.

Code: `tools/build_product_manual.py, in write_evidence_figures`; `tools/build_product_manual.py, in write_evidence_deck`; `tools/build_product_manual.py, in measurement_lines`

The fill record is the History tab's stored trade record. The build takes every fill from it, and no fill from a venue export. A fill is one trade that the venue completed. The repository holds no copy of the record or of an export, and this manual shows no row of them.

Code: `tools/build_product_manual.py, in read_store`; `tools/build_product_manual.py, in read_evidence`

This page gives no figure from the record. The charts, the measurement table and the slides print those figures each time the build runs.

Code: `tools/build_product_manual.py, in write_evidence`

## The History store the build reads

The History tab keeps each fill that it reads from the venue in its store. The store holds one file for each market, in a folder for each venue.

Code: `src/exchange/history_store.py, in HistoryStore.record_fills`; `src/core/log_paths.py, in get_history_store_dir`

The `--history-dir` flag names the store's folder. The build reads each market file and writes nothing into the folder. With no flag, the record holds no fill, and the build draws no figure from it.

Code: `tools/build_product_manual.py, in main`; `tools/build_product_manual.py, in read_store`

The build reads the lines of each file with the store's own line reader. It never opens the store itself, because the store rewrites a file that holds a line it cannot read. The build counts each line that the reader cannot read, such as a last line that is half written, and prints that count.

Code: `src/exchange/history_store.py, in read_lines`; `tools/build_product_manual.py, in read_store`; `tools/build_product_manual.py, in store_line`

The build turns the lines of each file into the store's own rows, the rows History shows. A row is a venue fill, or the part of a booked piece that no venue fill of its order holds yet.

Code: `src/exchange/history_store.py, in market_rows`; `tools/build_product_manual.py, in read_store`

The build charts each market that the venue prices in one of the two dollar quote currencies. It gives each fill its time to the whole second, as the export writes it. So the fills of one order share one time stamp.

Code: `tools/build_product_manual.py, in read_store`; `tools/build_product_manual.py, in store_fill`

### The window of the record

The record runs from 12 April 2026 to the start of the day on which the build runs, in UTC. It runs across years, and nothing restarts on 1 January. The store's fills from before 12 April 2026 stay out, and the build prints how many there are.

Code: `src/exchange/history_store.py, in RECORD_START_S`; `tools/build_product_manual.py, in record_window`; `tools/build_product_manual.py, in record_reading`

The record's start is held in one place, beside the store's one fill count. The build, the Simulator's YTD reader and the Truth Archetype all read it from there.

Code: `src/exchange/history_store.py, in RECORD_START_S`; `tools/build_product_manual.py, in BASELINE_DAY`

Each day that the build prints carries its year. So a span that crosses 1 January reads in order.

Code: `tools/build_product_manual.py, in day_label`; `tools/build_product_manual.py, in long_day`

The fills of the day on which the build runs stay out until that day ends. So two builds on one day draw the same charts.

Code: `tools/build_product_manual.py, in record_window`; `tools/build_product_manual.py, in record_fills`

### How the build counts fills

The record takes each row of the store whose time is inside its window, and nothing else. A market or a span that the store does not hold adds no fill.

Code: `tools/build_product_manual.py, in record_fills`

Every count of fills the build prints comes from the store's one fill count, `fill_count`, as [How many fills the record holds](08-tabs/history.md#how-many-fills-the-record-holds) on the History page says. The build gives it the span each count names.

Code: `src/exchange/history_store.py, in fill_count`; `tools/build_product_manual.py, in record_reading`

The line that starts "history store:" states the minute, in UTC, at which the build reads the store, and the market files. It then states the store's fills from 12 April 2026 to that minute, its fills from before 12 April 2026, and the lines no reader reads. Last, it states the fills in the record and the day the record ends before. The count to that minute holds the fills of the build's own day up to that minute. So the Truth Archetype, given that minute, counts the same fills.

Code: `tools/build_product_manual.py, in store_line`; `tools/build_product_manual.py, in record_reading`; `src/exchange/history_store.py, in RECORD_START_S`

The `--measure` flag prints the same line before the measurement table. So the count can be read without a PDF build.

Code: `tools/build_product_manual.py, in main`; `tools/build_product_manual.py, in store_line`

Each base's fill count, on its chart and in the measurement table, is the same count over that base's rows in the record's window.

Code: `tools/build_product_manual.py, in base_fill_counts`; `tools/build_product_manual.py, in base_rows`

## The venue export the build reads

Each CSV file in the transactions folder of the evidence folder is one export. The build reads every one.

Code: `tools/build_product_manual.py, in export_files`; `tools/build_product_manual.py, in TRANSACTIONS_FOLDER`

The evidence folder is the evidence-input folder inside the artifacts folder of the repository. Git leaves that folder out, so the export never reaches the public repository. The `--evidence-dir` flag names a different evidence folder.

Code: `tools/build_product_manual.py, in EVIDENCE_DIR`; `tools/build_product_manual.py, in main`

The exports name the bases, as [Labels in place of asset names](#labels-in-place-of-asset-names) sets out. One dated export draws the market figure of the live evidence reference. No export adds a fill to the record.

Code: `tools/build_product_manual.py, in labels_across`; `tools/build_product_manual.py, in _write_live_evidence`

A row is a fill when its transaction type is a buy or a sell. Advanced Trade Buy and Buy are buys. Advanced Trade Sell and Sell are sells.

Code: `tools/build_product_manual.py, in BUY_KINDS`; `tools/build_product_manual.py, in SELL_KINDS`

The build counts every other row under its own transaction type, and charts no fill from it.

Code: `tools/build_product_manual.py, in load_fills`

The build names two dollar quote currencies: the dollar itself and one dollar stablecoin. A buy or a sell of either one is a quote cash leg. The build counts it, and charts no fill from it. So every other asset with a buy or a sell is a charted base.

Code: `tools/build_product_manual.py, in QUOTE_ASSETS`; `tools/build_product_manual.py, in load_fills`

The side of a fill comes from its transaction type. Its size is the Quantity Transacted, without its sign. So every sell row reads the same way, whichever sign its quantity carries.

Code: `tools/build_product_manual.py, in load_fills`

A row with no positive price and quantity stops the read with an error.

Code: `tools/build_product_manual.py, in load_fills`

The price is the Price at Transaction column. The build never reads the Subtotal or the Total. So a fill whose Subtotal rounds to zero keeps its units.

Code: `tools/build_product_manual.py, in load_fills`; `tools/build_product_manual.py, in EXPORT_COLUMNS`

The fee column, Fees and/or Spread, enters only the gain of a pair. A fee is a cost of the trade, not a price.

Code: `tools/build_product_manual.py, in FEE_CELL`; `tools/build_product_manual.py, in gain_usd`

## How the VWAP is drawn

VWAP means volume-weighted average price. It is an average price in which each fill counts by its size.

Code: `tools/build_product_manual.py, in trajectory`

The build walks one base's fills in time order. For each side, it keeps two running sums: price times quantity, and quantity. After each fill, it divides the first sum by the second. The result is the side's VWAP at that fill.

Code: `tools/build_product_manual.py, in trajectory`

So a fill moves the line of its own side, and the other line stays flat.

Code: `tools/build_product_manual.py, in trajectory`

The same walk keeps the net units. It adds each quantity bought and takes away each quantity sold.

Code: `tools/build_product_manual.py, in trajectory`

A worked case shows the weighting. One unit at $10 and three units at $20 average $17.50, because (10 + 60) / 4 is 17.50. The plain average of the two prices is $15.00. The deck's method slide draws this case.

Code: `tools/build_product_manual.py, in WORKED_BUYS`; `tools/build_product_manual.py, in _deck_method`

## Labels in place of asset names

Every chart, table row and slide names a base by a label such as A01, never by its asset name.

Code: `tools/build_product_manual.py, in labels_across`

One export ranks the bases by fill count, and the base with the most fills takes A01. That export is the oldest one that holds 38 bases or more. Where no export holds 38, the newest export does the ranking.

Code: `tools/build_product_manual.py, in label_export`; `tools/build_product_manual.py, in base_labels`; `tools/build_product_manual.py, in RANKED_BASES`

Two bases with the same fill count take their labels in the order they first appear in that export.

Code: `tools/build_product_manual.py, in base_labels`

A base that the ranking export does not hold takes the next free number. These bases take their numbers in the order of their first fill in the newest export. A base that no export holds comes after them, in the order of its first fill in the record.

Code: `tools/build_product_manual.py, in labels_across`; `tools/build_product_manual.py, in extend_labels`

So a label stays with its base while the same export does the ranking.

Code: `tools/build_product_manual.py, in label_export`

Each title, axis label and legend shows a label, a count or a fixed word. So no chart names a traded asset. Each page's file name carries its label too, as in vwap_a01.png.

Code: `tools/build_product_manual.py, in _draw_vwap`; `tools/build_product_manual.py, in asset_figure_name`

The build groups the record's fills by label, never by asset name. It draws one page from each group.

Code: `tools/build_product_manual.py, in label_groups`

The measurement table carries no ticker, no account and no export file name.

Code: `tools/build_product_manual.py, in measurement_lines`

The build writes the charts into the figures folder of the manual, which the repository keeps. The `--figures-dir` flag sends them to another folder. [The figure list](FIGURES.md) describes the figures in that folder.

Code: `tools/build_product_manual.py, in DEFAULT_FIGURES_DIR`; `tools/build_product_manual.py, in main`

## The trajectory and the sell-over-buy ratio

Each base's page carries two readings. They answer different questions.

Code: `tools/build_product_manual.py, in _draw_vwap`; `tools/build_product_manual.py, in sell_over_buy`

The trajectory is the running buy VWAP. It shows what the units bought cost on average, and it keeps moving while the position is open.

Code: `tools/build_product_manual.py, in trajectory`

A falling line says that the average cost fell as more units were bought. It is not profit. It does not become profit until units are sold, and no sale enters the line.

Code: `tools/build_product_manual.py, in trajectory`

The sell-over-buy ratio is the final sell VWAP divided by the final buy VWAP of one base, across every fill in the record. The two lines of a page end at these two values.

Code: `tools/build_product_manual.py, in base_rows`; `tools/build_product_manual.py, in sell_over_buy`

Above 1.000, the average sale price beat the average buy price. Below 1.000, the average sale came in under the average cost. The ratio tells you how the closed trades did, and nothing else.

Code: `tools/build_product_manual.py, in sell_over_buy`

The ratio counts only the trades that completed on both sides. So it says nothing about the units you still hold. The trajectory counts every buy and no sale. So it says nothing about whether a sale cleared its cost. Neither reading stands in for the other.

Code: `tools/build_product_manual.py, in sell_over_buy`; `tools/build_product_manual.py, in trajectory`

A base with fewer than four fills on either side gets no ratio. A mean over three fills or fewer moves with any one of them. Its page then prints "not read".

Code: `tools/build_product_manual.py, in RATIO_MIN_SIDE_FILLS`; `tools/build_product_manual.py, in sale_ratio_text`

The measurement table divides the two averages for every base, with no such floor.

Code: `tools/build_product_manual.py, in measurement_lines`

The platform's own average entry price is not the buy line. It follows the open position only. A buy re-weights it, a sale leaves it alone, and a full close sets it back to zero. The buy line counts every buy in the record and never resets.

Code: `src/exchange/position_health.py, in avg_entry_after`; `src/exchange/position_health.py, in compute_position_health`

## The combined chart

This chart draws the eight bases with the most fills on one axis.

Code: `tools/build_product_manual.py, in _draw_combined`; `tools/build_product_manual.py, in COMBINED_BASES`

Each line is a base's running buy VWAP divided by its own first buy VWAP. The first buy VWAP is the price of the base's first buy fill, so no later fill moves it. A base priced in cents and a base priced in thousands share one axis and one scale. A base with no buy draws no line.

Code: `tools/build_product_manual.py, in _draw_combined`

A rule at 1.0 marks the first value. The legend sits below the plot in four columns, and gives each label with its fill count.

Code: `tools/build_product_manual.py, in _draw_combined`; `tools/build_product_manual.py, in PAGE_COMBINED_LAYOUT`

The chart is 7 inches wide and 5 inches tall.

Code: `tools/build_product_manual.py, in PAGE_COMBINED`

The note under the chart counts the charted bases. It also says that the two dollar quote currencies are left out.

Code: `tools/build_product_manual.py, in _draw_combined`; `tools/build_product_manual.py, in QUOTE_ASSETS`

![The running buy VWAP of the eight assets with the most fills, each divided by its own first buy VWAP.](figures/vwap_combined.png)

Five pens draw the eight lines. A pen is a series colour that reaches the large-text contrast floor of 3.0 on the white page. Five of the eight series colours do.

Code: `tools/build_product_manual.py, in accessible_series`; `src/core/contrast.py, in AA_LARGE_FLOOR`; `tools/design_system.py, in COLORS`

The first five lines are solid, one in each pen. The last three lines are dashed, in the first three pens.

Code: `tools/build_product_manual.py, in _draw_combined`

The table gives each series colour, in the order of the series. A line's rank is its base's place by fill count.

Code: `tools/design_system.py, in COLORS`; `src/core/contrast.py, in contrast_ratio`

| Series colour | Contrast on the white page | Lines it draws, by rank | Code |
| --- | ---: | --- | --- |
| #0072B2 | 5.19 | first, solid; sixth, dashed | `tools/design_system.py, in COLORS`; `tools/build_product_manual.py, in accessible_series` |
| #E69F00 | 2.25 | none | `tools/design_system.py, in COLORS`; `src/core/contrast.py, in validate_contrast` |
| #009E73 | 3.42 | second, solid; seventh, dashed | `tools/design_system.py, in COLORS`; `tools/build_product_manual.py, in accessible_series` |
| #CC79A7 | 3.06 | third, solid; eighth, dashed | `tools/design_system.py, in COLORS`; `tools/build_product_manual.py, in accessible_series` |
| #56B4E9 | 2.31 | none | `tools/design_system.py, in COLORS`; `src/core/contrast.py, in validate_contrast` |
| #D55E00 | 3.87 | fourth, solid | `tools/design_system.py, in COLORS`; `tools/build_product_manual.py, in accessible_series` |
| #F0E442 | 1.32 | none | `tools/design_system.py, in COLORS`; `src/core/contrast.py, in validate_contrast` |
| #000000 | 21.00 | fifth, solid | `tools/design_system.py, in COLORS`; `tools/build_product_manual.py, in accessible_series` |

## How to read a base's page

Each labelled base in the record gets one upright page. Three panels share one time axis: the price panel, the pair panel and the net-units panel.

Code: `tools/build_product_manual.py, in _write_asset_vwap`; `tools/build_product_manual.py, in _draw_vwap`

The chart is 7 inches wide, the width of the page's text, and 7.58 inches tall. Its height leaves room on the page for the tallest heading, a caption of two lines and a HODL statement of four lines. So the heading, the chart, the caption and the statement fit on one page.

Code: `tools/build_product_manual.py, in PAGE_CHART`; `tools/build_product_manual.py, in page_text_room`; `tools/build_product_manual.py, in STATEMENT_LINES`

A statement longer than four lines stops the build with an error.

Code: `tools/build_product_manual.py, in _figure_flowables`

The build draws each chart at the size of its frame and never crops it. A chart that draws past the edge of its frame stops the build with an error.

Code: `tools/build_product_manual.py, in chart_png`

The price panel's title gives the label, the fill count and the band setting. Its price axis gives the label, the word price and the dollar quote code. So the page names its base by the label alone.

Code: `tools/build_product_manual.py, in _draw_vwap`; `tools/build_product_manual.py, in _draw_band`

Every chart takes its colours and its type sizes from the design system.

Code: `tools/design_system.py, in COLORS`; `tools/design_system.py, in TYPE`

### The page layout

The price panel takes the upper half of the page. The pair panel sits under it, and the net-units panel sits at the bottom.

Code: `tools/build_product_manual.py, in PAGE_BASE`; `tools/build_product_manual.py, in BaseLayout`

The chart legend sits at the foot of the page, in three columns. It names the band, the candles, the Fold and Scrum triangles, and the two VWAP lines, in that order.

Code: `tools/build_product_manual.py, in PAGE_BASE`; `tools/build_product_manual.py, in LegendSpot`

The pair legend sits under the pair panel, in two columns. So no legend covers a candle, an order or a line.

Code: `tools/build_product_manual.py, in PAGE_BASE`; `tools/build_product_manual.py, in _place_legend`

### The price panel

This panel draws six things.

Code: `tools/build_product_manual.py, in _draw_vwap`

| What it draws | How it looks | Code |
| --- | --- | --- |
| The band behind the price | A light grey channel between two grey lines, with a dashed middle line | `tools/build_product_manual.py, in _draw_band` |
| Each five-minute candle | A grey line from the candle's low to its high | `tools/build_product_manual.py, in _draw_candles` |
| Each Fold, a buy order | An up triangle at its price, on its own candle | `tools/build_product_manual.py, in _draw_orders`; `tools/build_product_manual.py, in ORDER_MARKS` |
| Each Scrum, a sell order | A down triangle at its price, on its own candle | `tools/build_product_manual.py, in _draw_orders`; `tools/build_product_manual.py, in ORDER_MARKS` |
| The running buy VWAP and the running sell VWAP | Two lines, each in the colour of its side's triangles | `tools/build_product_manual.py, in _draw_vwap` |
| The part of the window before the first candle, and the part after the last | A hatch, with its dates written from its outer edge | `tools/build_product_manual.py, in _draw_uncovered` |

A triangle is 9 points across, half the size of the second heading. Its thin edge takes the page colour.

Code: `tools/build_product_manual.py, in ORDER_MARKER_PT`; `tools/build_product_manual.py, in ORDER_EDGE_PT`

The Fold triangles and the buy line take the first series colour, a blue. The Scrum triangles and the sell line take the sixth series colour, an orange-red.

Code: `tools/build_product_manual.py, in ORDER_MARKS`; `tools/build_product_manual.py, in BUY_PEN`; `tools/build_product_manual.py, in SELL_PEN`

Each VWAP line steps at a fill of its own side, and holds flat across a fill of the other side.

Code: `tools/build_product_manual.py, in trajectory`

A page with 30 fills or fewer marks each step with a dot. The dot is as tall as a lowercase letter of the 9-point caption type. A pair's gain dot has the same size.

Code: `tools/build_product_manual.py, in STEP_DOT_MAX_FILLS`; `tools/build_product_manual.py, in DOT_PT`

### The pair panel

This panel marks each Scrum-Fold and Fold-Scrum pair at its later order. [Pairs by order time and MOTD](#pairs-by-order-time-and-motd) tells how the build finds each pair.

Code: `tools/build_product_manual.py, in _draw_pairs`

A stem runs from zero to the pair's gain after fees, as a percent of the sale. The lower part of the stem is the captured share, in dark blue. The upper part is the preserved share, in the fourth series colour.

Code: `tools/build_product_manual.py, in _draw_pairs`; `tools/build_product_manual.py, in PRESERVED_PEN`

A dot ends each stem. The dot is green where the pair gained, and red where it did not.

Code: `tools/build_product_manual.py, in _draw_pairs`

The panel's title counts the pairs of each direction, beside the market cycles. It also gives how many pairs gained, and the median gain. A page with no pair says so in that title.

Code: `tools/build_product_manual.py, in _draw_pairs`

### The net-units panel

The net-units panel draws the units bought less the units sold, as a running total. It draws them in dark blue, filled down to zero.

Code: `tools/build_product_manual.py, in _draw_vwap`

This panel answers what the price panel cannot: whether the base position grew. Its title carries the base's sell-over-buy ratio.

Code: `tools/build_product_manual.py, in _draw_vwap`; `tools/build_product_manual.py, in sale_ratio_text`

### The axes

The price axis turns logarithmic when the highest fill price is more than eight times the lowest.

Code: `tools/build_product_manual.py, in LOG_AXIS_SPAN`; `tools/build_product_manual.py, in _label_price_axis`

A logarithmic axis labels 1, 2, 3, 5 and 7 times each power of ten. Each label is a plain decimal, rounded to six digits from its first digit that is not zero.

Code: `tools/build_product_manual.py, in PRICE_LOG_SUBS`; `tools/build_product_manual.py, in price_label`

A linear axis carries no offset and no multiplier. So no axis on a page reads in scientific notation.

Code: `tools/build_product_manual.py, in _label_plain_axis`

The time axis gives the day and the month.

Code: `tools/build_product_manual.py, in _draw_vwap`

## The Bollinger band behind the price

A grey channel sits behind the candles of each price panel. It is a Bollinger band of period 20 and width 2, on five-minute candles.

Code: `tools/build_product_manual.py, in CHART_BAND`; `tools/build_product_manual.py, in BAND_BAR_MS`

The voting panel uses the same band class, so the chart holds no second copy of the formula. [The indicator reference](07-indicators.md#bollinger-bands) sets out that formula.

Code: `tools/build_product_manual.py, in candle_band`; `src/trading/ta_engine.py, in INDICATOR_CLASSES`; `src/trading/indicators/bollinger.py, in BollingerBands`

The channel is shaded between the upper and lower lines. The two outer lines are solid, and the middle line is dashed. Where a chart has no band, its title says "no band".

Code: `tools/build_product_manual.py, in _draw_band`

A band entry needs 20 closes. The build keeps one entry for each candle that the band covers. It marks an entry whose 20 closes are all equal as an entry with no width.

Code: `tools/build_product_manual.py, in candle_band`; `src/trading/indicators/helpers.py, in _window_has_no_range`

The upper line is two standard deviations above the recent average price. So a Scrum triangle on it or above it is a sale at the top of the recent price range. The lower line is the mirror. A Fold triangle on it or below it is a purchase at the bottom of that range.

Code: `src/trading/indicators/bollinger.py, in BollingerBands`; `tools/build_product_manual.py, in CHART_BAND`

A triangle inside the channel is an ordinary trade. An order at an edge says nothing about profit. It says where in the recent price range the trade landed.

Code: `tools/build_product_manual.py, in _draw_orders`; `tools/build_product_manual.py, in _draw_band`

For each chart, the build counts its band entries and the entries with no width. It also counts the fills on a candle that carries a band, and the fills at or past each edge. Of those fills, it counts the sales at the upper edge and the buys at the lower edge. The deck's two band slides print these counts.

Code: `tools/build_product_manual.py, in band_tally`; `tools/build_product_manual.py, in BandTally`; `tools/build_product_manual.py, in _deck_band_bars`; `tools/build_product_manual.py, in _deck_band_edges`

### Where the candles come from

The Stone Tablets are the repository's store of venue candles. The build reads the five-minute tablet of each charted base.

Code: `tools/build_product_manual.py, in tablet_candles`; `tools/build_product_manual.py, in TABLETS_DIR`

The tablets build every other supported size from their five-minute candles. They keep one-minute and one-week candles as tablets of their own.

Code: `src/trading/stone_tablets/registry.py, in NATIVE_TIMEFRAME`; `src/trading/stone_tablets/registry.py, in OWN_TIMEFRAMES`

A candle cache in the evidence folder fills each slot that a tablet lacks. It never replaces a tablet candle. The cache folder is five_minute_candles.

Code: `tools/build_product_manual.py, in fill_slots`; `tools/build_product_manual.py, in CANDLE_CACHE_FOLDER`

A chart's window runs from the five-minute slot of its first fill to the slot of its last. Every slot starts on a fixed five-minute grid in UTC. So a fill takes the same slot on any machine.

Code: `tools/build_product_manual.py, in chart_window`; `tools/build_product_manual.py, in bar_start_ms`

The window's candles start 19 candles before the first fill. So the band is ready at the first fill.

Code: `tools/build_product_manual.py, in window_candles`

### Fetching candles

The `--fetch-candles` flag first runs the Stone Tablet catch-up over the tablets of the charted bases. [The Simulator tab reference](08-tabs/simulator.md) sets out the catch-up. A refusal in the catch-up ends the fetch with exit code 1, before the cache asks the venue for anything.

Code: `tools/build_product_manual.py, in catch_up_charted`; `src/trading/stone_tablets/catch_up.py, in run_catch_up`

Then the build asks the venue for each charted base's missing slots. These slots are the stretches of the chart window before the tablet's first candle or after its last. The window opens early here, so the venue also gives the candles the band needs first.

Code: `tools/build_product_manual.py, in fill_candle_cache`; `tools/build_product_manual.py, in fetch_spans`; `tools/build_product_manual.py, in FETCH_LEAD_MS`

A base whose cache file already holds those stretches gets no request. The fetch asks only for candles that have closed.

Code: `tools/build_product_manual.py, in cached_spans`; `tools/build_product_manual.py, in cache_plan`

A build run with no flag fills the cache too, before it draws a figure. So each chart's missing candles arrive without the flag. Only the flag runs the tablet catch-up.

Code: `tools/build_product_manual.py, in main`

The requests go one at a time, spaced by the venue adapter's pause. The build asks again after a timeout answer, a request to slow down, a server error, a failed connection or an answer it cannot read.

Code: `tools/build_product_manual.py, in VenueRequests`; `src/trading/stone_tablets/ra_fetcher.py, in is_transient_http`; `src/trading/stone_tablets/ra_fetcher.py, in RETRYABLE_HTTP_CODES`

A product that the venue does not list writes no file.

Code: `tools/build_product_manual.py, in write_cache_file`

A row off the five-minute grid stops the fetch. So does a row whose high and low do not hold its open and close.

Code: `tools/build_product_manual.py, in venue_rows`

The flag builds no PDF.

Code: `tools/build_product_manual.py, in main`

### Where a chart draws a hatch

A chart hatches the part of its window before its first candle, and the part after its last. It writes the dates from the outer edge of the hatch, so they stay inside the chart, and it draws no band there. A gap between two candles gets no hatch.

Code: `tools/build_product_manual.py, in lacking_spans`; `tools/build_product_manual.py, in _draw_uncovered`

The build also names each hatch on the line it prints for that chart, as "no five-minute candles" and the two dates.

Code: `tools/build_product_manual.py, in _write_asset_vwap`; `tools/build_product_manual.py, in uncovered_text`

## Pairs by order time and MOTD

The build pairs each base's orders by their time and by the MOTD, the Minimum Opposing Trade Distance. [The novel concepts](05-novel-concepts.md) set out the MOTD.

Code: `src/trading/order_pairing.py, in motd_pairs`

By default, every pair clears a 5% MOTD. The build reads no saved bot setting.

Code: `src/trading/order_pairing.py, in DEFAULT_MOTD_PCT`

The `--motd` flag sets another percent for one build. It takes a value above 0 and at most 50.

Code: `tools/build_product_manual.py, in motd_percent`; `src/trading/otd_math.py, in OTD_MAX_PCT`

An order is all the fills of one base and one side that carry the same time stamp. Its price is the quantity-weighted price of those fills.

Code: `src/trading/order_pairing.py, in venue_orders`

The table gives the pairing rules, in order.

Code: `src/trading/order_pairing.py, in motd_pairs`

| Rule | Code |
| --- | --- |
| The build splits one base's orders, in time order, into runs of one side: a run of Scrums, a run of Folds, a run of Scrums, and so on. | `src/trading/order_pairing.py, in side_runs` |
| A Scrum-Fold pair joins a Scrum of one run to a Fold of the next run. The Fold's price sits at least the MOTD below the Scrum's price. | `src/trading/order_pairing.py, in clears_motd`; `src/trading/otd_math.py, in fold_rebuy_price` |
| A Fold-Scrum pair joins a Fold of one run to a Scrum of the next run. The Scrum's price sits at least the MOTD above the Fold's price. | `src/trading/order_pairing.py, in clears_motd`; `src/trading/otd_math.py, in opposing_sale_price` |
| A pair's level is the MOTD level of its first order. Its later order sits on that level or past it. | `src/trading/order_pairing.py, in motd_level` |
| Each order of the later run, in time order, takes the latest unpaired order of the earlier run that clears the MOTD with it. An order left over stays unpaired. | `src/trading/order_pairing.py, in run_pairs` |
| Each order closes one pair at most, and opens one pair at most. | `src/trading/order_pairing.py, in motd_pairs` |
| A pair's units are the smaller of its two orders' quantities. Its extra units are the Fold's units past the Scrum's. | `src/trading/order_pairing.py, in cycle_pair` |
| No pair passes over an order of its own side. So each pair spans only the gap between two neighbouring runs. | `src/trading/order_pairing.py, in motd_pairs` |

The rule lives in one module. The build calls it, and so does the Trade Calculator on [the History tab](08-tabs/history.md#how-the-pair-is-found). Neither one holds a copy.

Code: `src/trading/order_pairing.py, in motd_pairs`; `src/trading/order_pairing.py, in order_pair`

### What a pair captured and preserved

A Scrum is "a sale of a position's increased value over the Target Balance", and a Fold folds that value back in. [The novel concepts](05-novel-concepts.md) set out both.

Code: `src/trading/order_pairing.py, in CyclePair`

A pair's gain starts from what the sale raised on the pair's units, after the sale fee. From that, the build takes away what the Fold paid for those units, with its fee.

Code: `tools/build_product_manual.py, in gain_usd`; `tools/build_product_manual.py, in sale_usd`; `tools/build_product_manual.py, in unit_cost_usd`

The gain splits into two parts.

Code: `tools/build_product_manual.py, in captured_usd`

| Part | What the part holds | Code |
| --- | --- | --- |
| Captured | The part of the gain that the Fold holds as extra units: the cost of its extra units, up to the gain itself. A pair that gains nothing captures nothing. | `tools/build_product_manual.py, in captured_usd` |
| Preserved | The rest of the gain, kept as dollars. | `tools/build_product_manual.py, in _draw_pairs`; `tools/build_product_manual.py, in split_hundredths` |

Captured plus preserved equals the gain on every pair.

Code: `tools/build_product_manual.py, in split_hundredths`

A page gives each part as a percent of the sale. Only the operator deck gives each pair's dollars. The build writes that deck outside the repository.

Code: `tools/build_product_manual.py, in sale_share_pct`; `tools/build_product_manual.py, in _deck_pair_dollars`; `tools/build_product_manual.py, in inside_repository`

Each dollar row prints preserved as the gain less the captured part, so its three figures add up.

Code: `tools/build_product_manual.py, in split_hundredths`

### Pairs against the lower of buys and sells

The measurement table gives one row for each base. The last row totals every base.

Code: `tools/build_product_manual.py, in bound_lines`

The table gives the columns of each base's row.

Code: `tools/build_product_manual.py, in bound_lines`

| Column | What the column holds | Code |
| --- | --- | --- |
| Buys and Sells | The base's buy orders and its sell orders | `tools/build_product_manual.py, in bound_lines` |
| Lower | The lower of the two counts, and the side it belongs to | `tools/build_product_manual.py, in bound_reading` |
| Scrum-Fold and its Short | The Scrum-Fold pairs, and their shortfall against the lower count | `tools/build_product_manual.py, in bound_lines`; `tools/build_product_manual.py, in bound_reading` |
| Fold-Scrum and its Short | The Fold-Scrum pairs, and their shortfall against the lower count | `tools/build_product_manual.py, in bound_lines`; `tools/build_product_manual.py, in bound_reading` |
| Market cycles | The base's market cycles | `tools/build_product_manual.py, in bound_lines`; `tools/build_product_manual.py, in market_cycle_count` |
| Unpaired, in each direction | The causes of the unpaired orders | `tools/build_product_manual.py, in bound_reading`; `tools/build_product_manual.py, in cause_text` |

Each unpaired order on the lower side counts under one cause.

Code: `src/trading/order_pairing.py, in unpaired_cause`

| Cause | Code |
| --- | --- |
| no run of the other side next to its run | `src/trading/order_pairing.py, in NO_RUN_BESIDE` |
| no order of the run next to it clears the MOTD | `src/trading/order_pairing.py, in NONE_CLEARS` |
| its run is longer than the run next to it | `src/trading/order_pairing.py, in LONGER_RUN` |
| each order of the run next to it that clears the MOTD paired another | `src/trading/order_pairing.py, in OTHERS_PAIRED` |

So in each direction, the causes add up to the shortfall.

Code: `tools/build_product_manual.py, in bound_reading`

## The market cycle count

One market cycle is three points on the Bollinger band that take turns: lower, upper, lower, or upper, lower, upper. The third point ends that cycle and opens the next one. So one chain of points holds one cycle after another.

Code: `tools/build_product_manual.py, in market_cycle_count`; `src/trading/market_cycles.py, in cycle_ends`

With an order at each point, a cycle reads Fold, Scrum, Fold from the lower band. From the upper band, it reads Scrum, Fold, Scrum.

Code: `tools/build_product_manual.py, in market_cycle_count`

The build counts cycles by the rule that the Charts tab and the header read. So the manual and the platform give one cycle count for one market, candle size and span. [The Charts tab](08-tabs/asset-charts.md) draws the same cycles in its Cycle Map box.

Code: `src/trading/market_cycles.py, in window_points`; `src/gui/native_chart.py, in ChartPainter._read_cycles`

A candle touches the upper band when its high reaches the band or comes within the zone of it. It touches the lower band when its low reaches the lower band or comes within the zone of it. The zone is the default BB Tolerance, 1% of price. The Charts tab takes the same zone for a market with no bot, and the build reads no saved bot setting.

Code: `src/trading/market_cycles.py, in zone_contacts`; `src/trading/market_cycles.py, in default_zone_pct`

Each base's page counts its market cycles across its chart window. The count uses the five-minute candles that the price panel draws. Its band is a Bollinger band of period 20 and width 2, the same figures as the price panel's band. The pair panel's title gives the count beside the pair counts.

Code: `tools/build_product_manual.py, in market_cycle_count`; `src/trading/market_cycles.py, in BAND`; `tools/build_product_manual.py, in _draw_pairs`

The table gives the rules of the count.

Code: `src/trading/market_cycles.py, in zone_contacts`; `src/trading/market_cycles.py, in zigzag_points`

| Rule | Code |
| --- | --- |
| A run of touches on one band makes one point, at its first candle, so the points take turns. | `src/trading/market_cycles.py, in zigzag_points` |
| A candle that touches both bands gives no touch. | `src/trading/indicators/bb_proximity.py, in candle_band` |
| A candle with no band gives no touch, and the chain goes on past it. | `src/trading/market_cycles.py, in contact` |
| A band whose upper line is not above its lower line gives no touch. | `src/trading/market_cycles.py, in contact` |
| A band over 20 equal closes gives no touch. | `src/trading/market_cycles.py, in contact` |
| A touch before the chart window makes no point. | `src/trading/market_cycles.py, in window_points` |
| A chain of n points holds (n - 1) / 2 cycles, rounded down. | `src/trading/market_cycles.py, in cycle_ends` |

The next table shows how these rules count the candles of a chart.

Code: `src/trading/market_cycles.py, in zigzag_points`; `src/trading/market_cycles.py, in cycle_ends`

| Candles in time order | Points | Cycles | Code |
| --- | ---: | ---: | --- |
| no candle | 0 | 0 | `tools/build_product_manual.py, in market_cycle_count` |
| three candles at neither band | 0 | 0 | `src/trading/indicators/bb_proximity.py, in candle_band` |
| lower, lower, lower | 1 | 0 | `src/trading/market_cycles.py, in zigzag_points` |
| lower, upper | 2 | 0 | `src/trading/market_cycles.py, in cycle_ends` |
| lower, upper, lower | 3 | 1 | `src/trading/market_cycles.py, in cycle_ends` |
| upper, lower, upper | 3 | 1 | `src/trading/market_cycles.py, in cycle_ends` |
| lower, fifty uppers, lower | 3 | 1 | `src/trading/market_cycles.py, in zigzag_points` |
| lower, upper, lower, upper | 4 | 1 | `src/trading/market_cycles.py, in cycle_ends` |
| lower, upper, lower, upper, lower | 5 | 2 | `src/trading/market_cycles.py, in cycle_ends` |
| lower, two at neither band, upper, one at neither band, lower | 3 | 1 | `src/trading/market_cycles.py, in zigzag_points` |
| lower, an upper candle with no band, lower | 1 | 0 | `src/trading/market_cycles.py, in contact` |
| lower, an upper candle with no band, upper, lower | 3 | 1 | `src/trading/market_cycles.py, in contact` |
| lower, a candle at both bands, lower | 1 | 0 | `src/trading/indicators/bb_proximity.py, in candle_band` |

## The measurement table

The command `python -m tools.build_product_manual --measure` prints the measurement table. It builds no PDF.

Code: `tools/build_product_manual.py, in main`; `tools/build_product_manual.py, in measurement_lines`

The table gives what it prints, in order.

Code: `tools/build_product_manual.py, in measurement_lines`

| What it prints | Code |
| --- | --- |
| The line that starts "history store:" | `tools/build_product_manual.py, in store_line` |
| The count of exports read | `tools/build_product_manual.py, in measurement_lines` |
| The record's reading: the store's market files, the minute the build read the store, the store's fills from 12 April 2026 to that minute, the fills in the record, the charted bases, the first and last fill, the day the record ends before, the store's fills from before 12 April 2026, and the store's lines that no reader reads | `tools/build_product_manual.py, in _reading_lines`; `tools/build_product_manual.py, in record_reading` |
| One row per base: its fills, buys and sells, its first and final buy VWAP, their ratio as an index, and its window | `tools/build_product_manual.py, in base_rows`; `tools/build_product_manual.py, in measurement_lines` |
| One row per base: its buys and sells, its buy and sell VWAP, and their ratio | `tools/build_product_manual.py, in measurement_lines` |
| The pairs against the lower of buys and sells, as [Pairs against the lower of buys and sells](#pairs-against-the-lower-of-buys-and-sells) sets out | `tools/build_product_manual.py, in bound_lines` |

Each page title's fill count matches its base's row, because both read the same count of the base's fills in the record.

Code: `tools/build_product_manual.py, in _draw_vwap`; `tools/build_product_manual.py, in base_rows`; `tools/build_product_manual.py, in base_fill_counts`

## The evidence slides

The same run writes [the evidence slide show](../prototyping-evidence/Prototyping-Trading-Evidence.pptx). It writes the slides after the charts and before the PDF.

Code: `tools/build_product_manual.py, in write_evidence`; `tools/build_product_manual.py, in DEFAULT_DECK`

Every figure on the slides before the TA report comes from the record, except on the slides of the Acervator Precision Examples. Every chart on the other slides is one that this run drew for the slide. The `--deck` flag writes the slides to another file.

Code: `tools/build_product_manual.py, in write_evidence_deck`; `tools/build_product_manual.py, in main`

The deck opens on its title slide. Then it sets out the record, the method, the combined chart and where its lines end, the two readings, and the ratio.

Code: `tools/build_product_manual.py, in _deck_title`; `tools/build_product_manual.py, in write_evidence_deck`

Next comes one slide for each base, with its chart and its HODL statement. One slide setting HODL against the bots for the whole portfolio follows them. Then come the band, the grader, what the deck does not claim, and where every figure came from.

Code: `tools/build_product_manual.py, in _deck_base`; `tools/build_product_manual.py, in _deck_hodl`; `tools/build_product_manual.py, in _deck_provenance`

In both decks, the Acervator Precision Examples of a base come directly after the slide of that base. Each example has a slide of its own, and the examples follow the order of their numbers. Examples that share a number follow the order of their letters. Each example is a Coinbase capture of yours, with every ticker and asset name hidden. Its slide names the label of the base and the number of the example. The capture keeps its shape, at the largest size that fits below that heading.

Code: `tools/build_product_manual.py, in capture_slides`; `tools/build_product_manual.py, in _deck_capture`; `tools/build_product_manual.py, in capture_frame`

Each example's picture is a file in the [precision examples folder](../prototyping-evidence/precision-examples/) beside the slide show, and the build reads the pictures from there only. The pairing of each example with its ticker is the `index.csv` file in the `precision` folder of the evidence folder. The repository does not hold that file. The build puts each example after the slide that carries the label of its ticker. No ticker goes on a slide. Without the index, the decks hold no capture slide. The build prints how many examples it read, and for each deck how many it placed.

Code: `tools/build_product_manual.py, in read_precision`; `tools/build_product_manual.py, in PRECISION_EXAMPLES_DIR`; `tools/build_product_manual.py, in write_evidence`

An example whose base has no chart slide goes into no deck. The build prints its number.

Code: `tools/build_product_manual.py, in write_evidence_deck`

The deck closes on the TA report. The build draws it from [the TA report page](20-ta-report.md) at every run, so no slide is added by hand. One slide carries the page's opening. Then one slide carries each section of the page, in page order: its first table, or its text where it has no table. The Department Leads' readings become table slides, as many Leads to a slide as fit, and the themes across the ten follow them. Each text takes the largest type size at which it fits inside its slide.

Code: `tools/build_product_manual.py, in _deck_ta_report`; `tools/build_product_manual.py, in lead_groups`; `tools/build_product_manual.py, in fitted_table_size`

A first table that fits one slide at none of the table sizes splits over slides, as many rows to a slide as fit. Each of those slides names its first and last row in its title.

Code: `tools/build_product_manual.py, in row_groups`; `tools/build_product_manual.py, in _deck_ta_report`

### The slide pictures

One chart generator draws each chart twice: once at the size of the manual page, and once at the size of the slide frame. The slide frame is 12 inches wide and 4.4 inches tall.

Code: `tools/build_product_manual.py, in chart_pictures`; `tools/build_product_manual.py, in SLIDE_CHART`

Under a base's slide picture sits its HODL statement. It takes the largest type size from 13 to 7 points at which it fits its box. A statement that fits at none of them stops that deck with an error.

Code: `tools/build_product_manual.py, in DECK_STATEMENT`; `tools/build_product_manual.py, in DECK_STATEMENT_SIZES`; `tools/build_product_manual.py, in fitted_text_size`

A base's slide picture carries the three panels of its page, with the same type sizes. The panels share the width of the frame, and the two legends sit at its right. The combined chart's slide uses the same frame.

Code: `tools/build_product_manual.py, in SLIDE_BASE`; `tools/build_product_manual.py, in SLIDE_COMBINED_LAYOUT`

Each slide picture sits exactly in the one frame, at the size of the frame in pixels. The slide pictures go into the decks only, and the figures folder keeps the page pictures.

Code: `tools/build_product_manual.py, in DECK_FRAME`; `tools/build_product_manual.py, in slide_pictures`; `tools/build_vwap_deck.py, in framed_picture`

Before the build writes a deck, it reads the deck back. A picture of another size in pixels, or one in another frame, stops that deck. The build names the slide and the size of the picture, and exits with code 1. The file at the deck path stays as it was.

Code: `tools/build_product_manual.py, in deck_frame_faults`; `tools/build_product_manual.py, in write_evidence_deck`; `tools/build_product_manual.py, in write_evidence`

On a capture slide, the read-back holds the picture to the size in pixels of its capture. It also holds the picture to the largest frame that keeps its shape. A stretched or cut capture stops the deck in the same way.

Code: `tools/build_product_manual.py, in deck_frame_faults`; `tools/build_product_manual.py, in capture_frame`

### The dates and the second deck

The dates on the title slide run from the record's start, 12 April 2026, to the last fill of the record.

Code: `tools/build_product_manual.py, in _deck_title`; `tools/build_product_manual.py, in BASELINE_DAY`; `src/exchange/history_store.py, in RECORD_START_S`

With `--operator-deck` and a path, the build writes a second deck. It adds each base's pair dollars after the base's page. The build refuses a path inside the repository, so no dollar figure of your account reaches the repository.

Code: `tools/build_product_manual.py, in write_evidence_deck`; `tools/build_product_manual.py, in inside_repository`

That deck also lays each base's price over the venue's year-to-date chart of your portfolio. After each base's own slides, one slide shows the chart with that base's daily close over it. After the HODL slide for the whole portfolio, one slide shows the four bases you named together: A01, A03, A14 and A15.

Code: `tools/build_product_manual.py, in portfolio_pictures`; `tools/build_product_manual.py, in _deck_portfolio`

The next slide, Portfolio perspective, shows the chart with the daily close of each active target asset over it. An active target asset is the target asset of a bot that Live loaded at its newest launch. The build reads those bots in the trading variables log, in the folder above the History store. So it draws this slide only when it gets `--history-dir`.

Code: `tools/build_product_manual.py, in active_targets`; `tools/build_product_manual.py, in read_perspective`; `tools/build_product_manual.py, in _deck_perspective`

Each line on that slide is thin and has a colour that no other line has. Each colour has a contrast of at least 3 to 1 against the dark ground of the chart. The build takes each next colour as the one that looks most different from the ground, from white and from the colours it took before. It measures that difference in a colour space made to match what the eye sees. White is the colour of the portfolio's own line.

Code: `tools/build_product_manual.py, in trace_pens`; `tools/build_product_manual.py, in oklab`

Each line carries the name of its asset in small type of its own colour, on one of its own daily closes. The build tries the closes of a line in turn. It takes the first close where the name touches no other name and stays inside the chart's line. Each line starts at a different point along the time axis. Where no close fits, the build tries a smaller type. Where no close fits at the smallest type, the build writes neither deck and exits with code 1.

Code: `tools/build_product_manual.py, in place_label`; `tools/build_product_manual.py, in LabelRoom`; `tools/build_product_manual.py, in staggered`

The build prints how many active target assets it drew and the smallest difference between two colours. It also prints the lowest contrast and the type sizes of the names. It then measures the drawn names again. A pair of names that touch, or a name off its own close, stops the build in the same way.

Code: `tools/build_product_manual.py, in perspective_picture`; `tools/build_product_manual.py, in label_faults`

The build reads the newest picture in the `portfolio` folder of the evidence folder. The chart's line runs from 12 April 2026 to the day in the picture's file name, and each day takes the same width. Each price line spans the height of the chart's line over those days, so it shows direction, not dollars. A price line breaks over each day for which the record holds no close. The picture stays in the evidence folder, so the tracked deck and this manual never carry it.

Code: `tools/build_product_manual.py, in read_portfolio`; `tools/build_product_manual.py, in portfolio_column`; `tools/build_product_manual.py, in trace_path`

The build prints the day on which each month name on the picture falls. It also prints the day on which the chart's line first rises, beside the days on which the bases make their first buys. A month name that falls outside its own month shows that the picture's days are wrong.

Code: `tools/build_product_manual.py, in portfolio_lines`; `tools/build_product_manual.py, in main`

After the portfolio slides, that deck gives each base's deepest fall of held value below its running peak. For the peak and for the low, it gives the time, the units held, the close and the held value. Then it gives each base where the bot holds fewer units than HODL. For each, it gives both sides' units, HODL's money in and the mean price HODL paid a unit. It also gives the last close, the bot's held value and the cause. The TA report gives the same readings by label, in shares.

Code: `tools/build_product_manual.py, in _deck_fall_dollars`; `tools/build_product_manual.py, in _deck_cause_dollars`

The same pass draws the three figures of [the live evidence reference](../reference/13-live-evidence.md). Its two HODL figures read the same HODL comparison as the statements below. Its market figure reads the newest export that ends on or before a day the build holds for it.

Code: `tools/build_product_manual.py, in _write_hodl_units`; `tools/build_product_manual.py, in _write_hodl_shares`; `tools/build_product_manual.py, in _write_live_evidence`; `tools/build_product_manual.py, in LIVE_EVIDENCE_EXPORT_DAY`

## HODL against the bots

Under each base's chart, on its slide in both decks and on its page below, the build prints one HODL statement. It sets the units HODL holds on the record's last day against the units the bot holds.

Code: `tools/build_product_manual.py, in hodl_statement`; `tools/build_product_manual.py, in page_statements`

HODL starts from the base's first buy from 12 April 2026, fee included, and makes no Scrum or Fold. It puts in the same money on the same dates as the bot's Target Balance. A raise buys its dollars at the recorded close of the reading where it changes, and a cut sells them. Each buy after the first pays the bot's own buy fee rate: the fees the bot's buys paid in the record over the dollars they bought. The build values both sides at the base's last recorded candle close up to the record's last day, and his deck names that day.

Code: `tools/build_product_manual.py, in hodl_money_in`; `tools/build_product_manual.py, in buy_fee_rate`

The build reads the gate logs in the trade folder that holds the History store. A record that a bot writes at a decision carries the bot's Target Balance. Every change between two readings is money in, except a return from an Extractor Tranche.

Code: `tools/build_product_manual.py, in gate_readings`; `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._compounding_snapshot`

A return from an Extractor Tranche lifts the Target Balance, and it is accumulation, not money in. The build reads each return's line in the diagnostics logs of the same trade folder. Where the returns between two readings add up to the change, the change stays out of the money in. A change not in whole cents that no line ties stays in, and the statement says so. The diagnostics logs keep five backups, so a build reads only their newest lines.

Code: `tools/build_product_manual.py, in extractor_returns`; `src/trading/scrumming_bot.py, in ScrummingBot.apply_extractor_tranche_return`

The opening reading is the last reading at or before the first buy, else the first reading after it. Any part of it the first buy and its fee leave unspent, counted in whole cents, is money in. Where the opening reading comes before the first buy, HODL buys that part at the first buy's price. Where the first buy sits above the opening reading, the records cannot settle the money in, and the statement says so.

Code: `tools/build_product_manual.py, in hodl_money_in`; `tools/build_product_manual.py, in unsettled_words`

Where the first reading comes after the first buy, the gate log cannot date that part. Nor can it date a change across the stretch its rotation removed, between its archive and its oldest backup, before the log kept every backup. For each such change, HODL is a range: those dollars bought at the highest and at the lowest recorded price in the span the log cannot date.

Code: `tools/build_product_manual.py, in hodl_sum`; `tools/build_product_manual.py, in window_extremes`

The tracked deck and this manual give the label, whether HODL holds fewer or more units than the bot, and how many Target Balance changes the gate log cannot date. They also say whether the bot's buys less its sales come to more or less than HODL's money in. His own deck gives the asset, the money in with its dates, the units and the dollars. It also gives the bot's buys, fees in, less its sales after fees, over the same dates.

Code: `tools/build_product_manual.py, in spent_words`; `tools/build_product_manual.py, in net_buys_usd`

After the base slides, one slide states the same for the whole portfolio, in value. The HODL section of [the TA report](20-ta-report.md) closes on that statement.

Code: `tools/build_product_manual.py, in _deck_hodl`; `tools/build_product_manual.py, in hodl_portfolio_statement`

The gate log keeps every backup of each active file and removes none, so a later build reads every reading from its oldest backup on. Its archive holds the readings that the platform carried over when it split the log by venue and sector, and it takes no new ones.

Code: `src/core/logging_engine.py, in backups_kept`; `src/core/logging_engine.py, in migrate_legacy_gate_logs`; `src/core/log_paths.py, in gate_log_files`

## The pages, one per base

Each heading below holds the page of one labelled base, drawn from the record, with its HODL statement under the caption. The sections above tell what each panel draws.

Code: `tools/build_product_manual.py, in _write_asset_vwap`; `tools/build_product_manual.py, in asset_figure_name`

### A01

![A01's page: its prices and orders, its pairs, and its net units.](figures/vwap_a01.png)

### A02

![A02's page: its prices and orders, its pairs, and its net units.](figures/vwap_a02.png)

### A03

![A03's page: its prices and orders, its pairs, and its net units.](figures/vwap_a03.png)

### A04

![A04's page: its prices and orders, its pairs, and its net units.](figures/vwap_a04.png)

### A05

![A05's page: its prices and orders, its pairs, and its net units.](figures/vwap_a05.png)

### A06

![A06's page: its prices and orders, its pairs, and its net units.](figures/vwap_a06.png)

### A07

![A07's page: its prices and orders, its pairs, and its net units.](figures/vwap_a07.png)

### A08

![A08's page: its prices and orders, its pairs, and its net units.](figures/vwap_a08.png)

### A09

![A09's page: its prices and orders, its pairs, and its net units.](figures/vwap_a09.png)

### A10

![A10's page: its prices and orders, its pairs, and its net units.](figures/vwap_a10.png)

### A11

![A11's page: its prices and orders, its pairs, and its net units.](figures/vwap_a11.png)

### A12

![A12's page: its prices and orders, its pairs, and its net units.](figures/vwap_a12.png)

### A13

![A13's page: its prices and orders, its pairs, and its net units.](figures/vwap_a13.png)

### A14

![A14's page: its prices and orders, its pairs, and its net units.](figures/vwap_a14.png)

### A15

![A15's page: its prices and orders, its pairs, and its net units.](figures/vwap_a15.png)

### A16

![A16's page: its prices and orders, its pairs, and its net units.](figures/vwap_a16.png)

### A17

![A17's page: its prices and orders, its pairs, and its net units.](figures/vwap_a17.png)

### A18

![A18's page: its prices and orders, its pairs, and its net units.](figures/vwap_a18.png)

### A19

![A19's page: its prices and orders, its pairs, and its net units.](figures/vwap_a19.png)

### A20

![A20's page: its prices and orders, its pairs, and its net units.](figures/vwap_a20.png)

### A21

![A21's page: its prices and orders, its pairs, and its net units.](figures/vwap_a21.png)

### A22

![A22's page: its prices and orders, its pairs, and its net units.](figures/vwap_a22.png)

### A23

![A23's page: its prices and orders, its pairs, and its net units.](figures/vwap_a23.png)

### A24

![A24's page: its prices and orders, its pairs, and its net units.](figures/vwap_a24.png)

### A25

![A25's page: its prices and orders, its pairs, and its net units.](figures/vwap_a25.png)

### A26

![A26's page: its prices and orders, its pairs, and its net units.](figures/vwap_a26.png)

### A27

![A27's page: its prices and orders, its pairs, and its net units.](figures/vwap_a27.png)

### A28

![A28's page: its prices and orders, its pairs, and its net units.](figures/vwap_a28.png)

### A29

![A29's page: its prices and orders, its pairs, and its net units.](figures/vwap_a29.png)

### A30

![A30's page: its prices and orders, its pairs, and its net units.](figures/vwap_a30.png)

### A31

![A31's page: its prices and orders, its pairs, and its net units.](figures/vwap_a31.png)

### A32

![A32's page: its prices and orders, its pairs, and its net units.](figures/vwap_a32.png)

### A33

![A33's page: its prices and orders, its pairs, and its net units.](figures/vwap_a33.png)

### A34

![A34's page: its prices and orders, its pairs, and its net units.](figures/vwap_a34.png)

### A35

![A35's page: its prices and orders, its pairs, and its net units.](figures/vwap_a35.png)

### A36

![A36's page: its prices and orders, its pairs, and its net units.](figures/vwap_a36.png)

### A37

![A37's page: its prices and orders, its pairs, and its net units.](figures/vwap_a37.png)

### A38

![A38's page: its prices and orders, its pairs, and its net units.](figures/vwap_a38.png)

### A39

![A39's page: its prices and orders, its pairs, and its net units.](figures/vwap_a39.png)

### A40

![A40's page: its prices and orders, its pairs, and its net units.](figures/vwap_a40.png)

### A41

![A41's page: its prices and orders, its pairs, and its net units.](figures/vwap_a41.png)

### A42

![A42's page: its prices and orders, its pairs, and its net units.](figures/vwap_a42.png)

### A43

![A43's page: its prices and orders, its pairs, and its net units.](figures/vwap_a43.png)

### A44

![A44's page: its prices and orders, its pairs, and its net units.](figures/vwap_a44.png)

### A45

![A45's page: its prices and orders, its pairs, and its net units.](figures/vwap_a45.png)

## Trade grading

The platform grades each completed trade with its trade grader. [The History tab reference](08-tabs/history.md#trade-grading) sets out the grader's four axes, its letters and the Grade column that shows them.

Code: `src/trading/trade_grader.py, in grade_trade`; `src/exchange/history_read_contract.py, in graded_row`

## Gate logs behind each trade

A fill says what happened. The gate log says which decision made it happen.

Code: `src/core/logging_engine.py, in LogManager.log_gate_decision`

The History tab joins each fill to its bot's nearest gate decision. [The History tab reference](08-tabs/history.md#gate-analysis) sets out that join and the gate lights it draws. [The indicator reference](07-indicators.md) sets out the gates that the lights name.

Code: `src/gui/history_tab.py, in read_join_indexes`; `src/exchange/history_helpers.py, in lookup_gate_entry`

A fill whose own trade record line holds the gate fields of the tick that placed its order takes them from that line, and the tab reads no gate log for it.

Code: `src/exchange/history_read_contract.py, in record_gate_entry`; `src/exchange/history_store.py, in history_readings`

Where the join finds no decision, the mouse-over says that no gate record joined to the trade. It gives two possible reasons: gate logging was not running, or the trade fired on a path that skips the gate chain.

Code: `src/exchange/history_helpers.py, in gate_cell_tooltip`

### One gate log per exchange and per sector

The platform writes each decision to one log for its venue and its market's sector. A sector is a class of market, such as crypto or stocks.

Code: `src/core/logging_engine.py, in LogManager._gate_writer_for`; `src/core/log_paths.py, in gate_log_path`

The logs sit in the gate folder, inside the trade folder of the log folder. The ACERVATOR_CRASH_LOG_ROOT environment setting names the log folder. Where it is unset, the log folder is the .acervator_logs folder in your home folder.

Code: `src/core/log_paths.py, in resolve_log_root`; `src/core/log_paths.py, in get_trade_dir`; `src/core/log_paths.py, in gate_root`

Inside the gate folder, each venue has a folder, and each sector has a folder inside its venue's folder. Each sector folder holds one active file, gate.log. So the decisions of the Coinbase bots that trade crypto go to the gate.log file in the crypto folder of the coinbase folder.

Code: `src/core/log_paths.py, in gate_log_dir`; `src/core/log_paths.py, in GATE_LOG_NAME`

Each row carries its own sector in its data, so a row names the file it is in.

Code: `src/core/logging_engine.py, in LogManager.log_gate_decision`

One function turns each venue id and each sector name into one lowercase folder name. Every character that it does not keep becomes an underscore. So a venue id cannot reach a parent folder.

Code: `src/core/log_paths.py, in path_segment`

The platform holds one writer for each venue and sector, and opens it on the first decision. So every bot on one venue that trades one sector adds to one file.

Code: `src/core/logging_engine.py, in LogManager._gate_writer_for`

The sector comes from the bot. When the bot books a fill, it sends its gate decision with the sector of the traded market.

Code: `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._emit_gate_decision_at_fire`

The bot reads that sector from the venue's market record. Where the bot's settings name a sector and the record lists the pair under that sector, that sector wins. Otherwise the bot takes the record's sector for the pair, then the sector its settings name, then crypto.

Code: `src/trading/bot_container.py, in BotContainer._asset_class`; `src/exchange/market_rules_store.py, in recorded_class`

A perpetual or dated contract on a crypto market files under the futures_perps sector.

Code: `src/trading/bot_container.py, in BotContainer._asset_class`; `src/trading/ata_spm.py, in contract_class`

The Simulator names a sector for each of its own decisions, so that a sim decision files under the sector of its live twin. Its gate logs sit in the Simulator's logs, under the sim folder of the log folder, and each row names the run that wrote it.

Code: `src/simulator/sim_bus.py, in sim_asset_class`; `src/simulator/clone/core/log_paths.py, in resolve_log_root`

Each active file moves to a numbered backup at 50 MB, and the writer keeps every backup. At each move every backup takes the next number up, and none is overwritten or removed. So a pair's files grow by about 50 MB at each move, with no limit. A pair's archive comes on top, because an archive file never moves to a backup.

Code: `src/core/logging_engine.py, in rotate_log`; `src/core/logging_engine.py, in backups_kept`; `src/core/log_paths.py, in GATE_ARCHIVE_DIR_NAME`

#### Every reader goes through one list

One function lists every gate log once. While the old single gate log is still in the trade folder, it comes first. Then come each pair's archive files, backups and active file, oldest first.

Code: `src/core/log_paths.py, in gate_log_files`; `src/core/log_paths.py, in legacy_gate_logs`

Every reader goes through this list.

Code: `src/core/log_paths.py, in gate_log_files`

| Reader | What it builds | Code |
| --- | --- | --- |
| The live gate reader | Every entry from a set moment on, which the count of gate decisions by bot reads | `src/trading/live_log_reader.py, in live_gate_decisions` |
| The live gate reader over set times | The entries inside the times the History tab and the History page index need, from the files that can hold them | `src/trading/live_log_reader.py, in gate_decisions_in` |
| The History page index | The index by bot and minute for one page of rows | `src/exchange/history_helpers.py, in build_page_gate_index` |
| The History tab's join | The gate and voting indexes that the History tab holds for its pages | `src/gui/history_tab.py, in read_join_indexes` |
| The Simulator's gate source | The Simulator's read-only records of recorded decisions | `src/simulator/gate_log_source.py, in GateLogSource.files` |
| The Simulator's log list | The paths of the Simulator's logs that a run wrote, which the parity report prints | `src/simulator/sim_bus.py, in run_log_paths` |
| The baseline capture tool | The latch counts of the baseline snapshot | `tools/capture_live_baseline.py, in gate_members` |

#### Moving the old single gate log into the folders

Before the split into folders, the platform wrote one gate log in the trade folder. Each new log manager moves that file and its backups into the archives of their pairs. It does this before its first gate writer opens, so no writer holds a file that it moves.

Code: `src/core/logging_engine.py, in migrate_legacy_gate_logs`; `src/core/logging_engine.py, in LogManager`

The table gives each step of the move.

Code: `src/core/logging_engine.py, in _carry_consumed`

| Step | Code |
| --- | --- |
| One rename takes each file out of every reader's view, under a name that starts .consumed-. | `src/core/logging_engine.py, in GATE_CONSUMED_PREFIX`; `src/core/logging_engine.py, in migrate_legacy_gate_logs` |
| A file whose records all belong to one pair moves into that pair's archive in a second rename. No byte is copied. | `src/core/logging_engine.py, in _carry_consumed` |
| A file that holds more than one pair copies each line, byte for byte, into one .pending- file per pair. Then each one moves into place in turn. | `src/core/logging_engine.py, in _split_into_pending`; `src/core/logging_engine.py, in GATE_PENDING_PREFIX` |
| A file that holds no readable record is deleted. | `src/core/logging_engine.py, in _carry_consumed` |
| A move cut short leaves the renamed file in place, and the next log manager finishes it. So the archives never hold one decision twice. | `src/core/logging_engine.py, in migrate_legacy_gate_logs` |

A record that names no sector lands under crypto, the default sector.

Code: `src/core/logging_engine.py, in default_gate_sector`; `src/trading/container/config.py, in ASSET_CLASS_DEFAULT`

An archive file never moves to a backup, and nothing deletes it, because its records are the decisions behind real fills.

Code: `src/core/log_paths.py, in GATE_ARCHIVE_DIR_NAME`
