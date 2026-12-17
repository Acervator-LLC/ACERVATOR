# Portfolio Information Panels

Reference. The strip above the tab bar. It shows on every tab and reads the
fleet of the tab in front.

## What builds it

One method builds the strip. It makes the window's central widget, lays one row
across the top of it, and hands back the layout the tab row goes into. The row
holds two halves: the money strip on the left, and the grey counters panel with
the asset class square on the right. The row does not move as you change tabs.

`src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_header_strip`

```python
self._spendable_widget = _spendable_profits_class()()
self._spendable_widget.setMinimumWidth(
    surface.slot_floor_w(surface.SPENDABLE_SLOT)
)
top_row.addWidget(
    self._spendable_widget,
    stretch=surface.slot_stretch(surface.SPENDABLE_SLOT),
)
```

### The two halves

The row gives each half one share, so the two halves draw equal and the gap
between them sits at the window's centre. The class square takes no share. Its
slot shrinks to the square, and the square draws against the row's right edge.

`src/gui/main_tabs/header_strip_surface.py, in TOP_ROW_STRETCH`

```python
TOP_ROW_ORDER = [SPENDABLE_SLOT, COUNTERS_SLOT]

#: One share each, so the two halves draw equal and their edge sits at the
#: row's centre.
TOP_ROW_STRETCH = [1, 1]
```

### The floor both halves share

Both halves carry one floor, the wider of two widths. The first holds the money
strip's seven columns, each at the room its widest figure needs at 10 pixels,
the size a figure shrinks to before it loses a digit
(`src/gui/main_tabs/header_strip_surface.py, in spendable_min_w`). The
second holds the grey panel's segments with the square beside them. The grey
panel's half is the wider, so it sets the floor, and the two halves stay equal at
every window wide enough to hold them.

The window opens no narrower than the wider of its own floor, 1400 pixels, and
the floor the whole row needs (`src/gui/main_window.py, in window_min_w_px`).

Each money figure draws at the largest size from 14 pixels down that keeps it
whole in its column (`src/gui/widgets/fitted_label.py, in FittedLabel._fitted_for`).

`src/gui/main_tabs/header_strip_surface.py, in half_floor_w`

```python
return max(spendable_min_w(), slot_min_w(COUNTERS_SLOT))
```

### One geometry in both builds

Both builds draw the row at the same geometry. The floor the Qt row sets on a
widget is the minimum width the React page sets on the same slot, and the
surface serves that number to both. Both builds put the money strip's columns
on whole pixels, each edge rounded half up
(`src/gui/web/header_strip.js, in kpiPlacer`).

`src/gui/main_tabs/header_strip_surface.py, in width_budget`

```python
"slots": {slot: slot_floor_w(slot) for slot in TOP_ROW_ORDER}
```

## The money strip

Seven columns fill the left half, divided by thin vertical rules
(`src/gui/main_tabs/header_strip_surface.py, in KPI_COLUMNS`). Left to right:
SPENDABLE, LOCKED and MATURE in the first, AMMO TOTAL, BUYERS and SELLERS in the
second, then QUINT, then FOLD TRANCHES, STACK TRANCHES and TOTAL TRANCHE BUDGET,
then TOTAL A15, TOTAL A14 and the total in the local currency, then P/L in two
columns at the far right
(`src/gui/main_tabs/header_strip_surface.py, in KPI_COLUMNS`).

The first P/L column holds P/L 1 HOUR, P/L 1 DAY and P/L 1 WEEK, and the second
holds P/L 1 MONTH, P/L 1 YEAR and P/L YTD
(`src/gui/main_tabs/header_strip_surface.py, in PNL_WINDOW_LINES`).

The seven columns share the strip's width equally, and a column whose caption, or
amount at its smallest size, needs more room than its share takes it from the
others, so every caption draws whole on one line
(`src/gui/main_tabs/header_strip_surface.py, in kpi_widths`). QUINT is drawn
inactive and reads no balance.

The six P/L figures read each exchange's saved record of its own total value
(`src/trading/pnl_periods.py, in window_sum`). No column draws the
realised figure each bot derives from its fills
(`src/gui/main_tabs/header_strip_surface.py, in KPI_LINES`).

Both builds draw one column per entry of that list.
[06-trading-tab.md](../06-trading-tab.md#the-header-strip) lists what each cell
reads. A figure whose cell has no mouse-over of its own takes its caption's
description, in both builds
(`src/gui/main_tabs/header_strip_surface.py, in kpi_cells`).

`src/gui/main_tabs/spendable_profits_surface.py, in COLUMNS`

```python
COLUMNS = header.KPI_COLUMNS
```

### A figure with nothing behind it

A value the payload leaves out draws an em dash rather than a zero, so "no
reading" and "a reading of nothing" stay apart. MATURE comes from the venue,
and it draws the em dash while the venue has answered for no bot
(`src/gui/main_tabs/header_strip_surface.py, in exchange_amount`).

A P/L window draws the em dash until each exchange's saved record covers its
start, and while no exchange of the fleet reports a total value
(`src/trading/pnl_periods.py, in window_sum`).

`src/gui/main_tabs/header_strip_surface.py, in money_text`

```python
amount = money_amount(value)
if amount is None:
    return EMPTY_TEXT
return f"{MONEY_PREFIX}{amount:{MONEY_FORMAT}}"
```

### The totals

The totals column adds SPENDABLE and LOCKED as the strip draws them, at the same
read (`src/gui/main_tabs/header_strip_surface.py, in account_total`). While
either figure has no reading, each total draws a dash and its mouse-over names
the figure (`src/gui/main_tabs/header_strip_surface.py, in NO_TOTAL_WORDS`).

TOTAL A15 and TOTAL A14 divide that sum by the rate the bot list's Target column
for that coin divides by
(`src/gui/main_tabs/header_strip_surface.py, in coin_total_cell`). On Paper and
Sim that rate comes from the fleet's own row of that coin
(`src/gui/paper/paper_bot_status_table_surface.py, in fleet_coin_rates`).

The third line starts at the Local Currency of the Settings User page
(`src/gui/main_tabs/header_strip_surface.py, in settings_currency`). Each press
steps to the next fiat currency the portfolio scans find, in name order, and the
last steps back to the first
(`src/gui/main_tabs/header_strip_surface.py, in stepped_local`).

The dollar needs no rate, and every other currency divides by the dollar rate
the scan's cash row gives, its value over its units
(`src/gui/main_tabs/header_strip_surface.py, in local_rate`). A currency no scan
holds draws a dash, and the mouse-over says why
(`src/gui/main_tabs/header_strip_surface.py, in NOT_FOUND_CAUSE`).

The mouse-over names the dollars, the rate of a currency other than the dollar,
and the currency the next press shows
(`src/gui/main_tabs/header_strip_surface.py, in local_total_cell`). A Save that
changes the Local Currency starts the line again at it, in both builds
(`src/gui/main_tabs/spendable_profits_surface.py, in SpendableProfitsModel.update_profits`).

Paper and Sim read no portfolio scan, so a press keeps the Settings currency, and
a currency other than the dollar draws a dash there
(`src/gui/main_tabs/header_strip_surface.py, in NO_SCAN_CAUSE`).

`src/gui/main_tabs/header_strip_surface.py, in local_cycle`

```python
first = str(data.get(SETTINGS_CURRENCY_KEY) or LOCAL_CURRENCY_DEFAULT)
figure = data.get(FIAT_RATES_KEY)
found = figure.get("rates") if isinstance(figure, dict) else None
codes = {str(code) for code in found} if isinstance(found, dict) else set()
return (first, *sorted(codes - {first}))
```

## The venue's figures and the bot's own

The venue's portfolio breakdown answers five figures per open spot position:
the cost basis, the average entry price, the unrealised profit, the units and
their dollar value
(`src/exchange/ccxt_connector.py, in CCXTConnector._add_spot_row`). Each
bot's refresh reads the cost basis and the average entry price and holds them as
its own
(`src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.refresh_exchange_position_health`).

A cash row whose code names a fiat currency is kept beside the positions, read
the same way, and every other cash row is left out
(`src/exchange/ccxt_connector.py, in CCXTConnector.get_spot_positions`).

A broker answers the same figures from its own positions route. Each figure is
the broker's own, and a figure its route does not publish has no reading
(`src/stocks/broker_exchange.py, in BrokerExchange.get_spot_positions`). A
crypto pair's row is filed under the pair's first coin, and a stock's under its
symbol.

| Broker | Average entry price | Cost basis | Unrealised profit | Dollar value |
| --- | --- | --- | --- | --- |
| Alpaca | `avg_entry_price` | `cost_basis` | `unrealized_pl` | `market_value` |
| E\*TRADE | `pricePaid` | `totalCost` | `totalGain` | `marketValue` |
| Interactive Brokers, a position in dollars | `avgPrice` | none | `unrealizedPnl` | `mktValue` |
| tastytrade | `average-open-price` | none | none | none |
| Webull | `cost_price` | none | `unrealized_profit_loss` | none |
| Robinhood | `average_price` | none | none | none |

`src/stocks/broker_exchange.py, in spot_row`

```python
return SpotPosition(
    asset=asset,
    cost_basis_usd=published_figure(getattr(position, "cost_basis", None)),
    avg_entry_price=published_figure(getattr(position, "avg_entry_price", None)),
    unrealized_pnl_usd=published_figure(getattr(position, "unrealized_pnl", None)),
    balance=published_figure(getattr(position, "quantity", None)),
    value_usd=published_figure(getattr(position, "market_value", None)),
)
```

Each bot's unrealised profit is written from the same breakdown answer the
header's P/L windows read, at the same read
(`src/trading/pnl_periods.py, in write_bot_unrealised`).

The breakdown carries no lifetime realised figure for a spot position. So each
bot derives its realised figure from every fill the venue holds for its symbol,
matched first in, first out. The bot's Details window draws that figure as
Realised P/L on its Status tab
(`src/gui/main_tabs/live_status_tab_surface.py, in REALISED_ATTRIBUTE`).

`src/exchange/ccxt_connector.py, in CCXTConnector.get_spot_positions`

```python
for uuid in await self._portfolio_uuids():
    await self._rate_limit()
    rows = await self._call_sync(self._ex.fetch_portfolio_details, uuid)
    answered += 1
    for row in rows or []:
        ...
        if not row.get("is_cash"):
            self._add_spot_row(positions, asset, row)
        elif asset.upper() in FIAT_CURRENCY_CODES:
            self._add_spot_row(cash, asset.upper(), row)
```

### The basis check

The venue's cost basis checks the derivation. After the fills are matched, the
bot logs the venue's cost basis beside the cost of the buys first in, first out
left open, and beside the average-cost basis. It gives each gap in per cent and
names the closer of the two. A venue whose account uses another matching method
shows a gap on both.

A venue that reports no figure gives that figure no reading. The bot takes each
figure its venue does not report, the average entry price or the cost basis,
from its own fills once its history is complete, and the check runs only on a
cost basis the venue reports
(`src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.refresh_exchange_position_health`).

`src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._log_basis_check`

```python
_fifo_gap = abs(_fifo - float(venue_basis)) / _scale
_avg_gap = abs(_avg - float(venue_basis)) / _scale
_closer = "fifo" if _fifo_gap <= _avg_gap else "average"
```

### The first in, first out match

A sell is matched against the oldest open buy. So a sell placed above the latest
fold and below the first buy of a market that has fallen since lowers the
figure.

`src/exchange/position_health.py, in compute_position_health`

```python
while sell_remaining > 1e-12 and buy_queue:
    buy_lot = buy_queue[0]
    take = min(buy_lot[0], sell_remaining)
    realized += (t.price - buy_lot[1]) * take
```

### The fill history

Each bot holds the complete fill history for its symbol. The first refresh
pages the venue newest to oldest until a page comes back short. Every later
refresh fetches one page and stops at the first fill it already holds. A venue
that names a start for its fills answers in one paged read instead, from the end
of the last whole read (`src/exchange/fill_history.py, in FillHistory._span_refresh`).

`src/exchange/fill_history.py, in FillHistory.refresh`

```python
if len(fills) < FILL_PAGE_LIMIT:
    ended_short = True
    break
if joined:
    break
```

### Realised reads the same on every start

A bot writes its realised figure only when its walk reached the end of the
venue's history. A walk that stops short keeps the last whole reading, writes
`stats.fill_history_complete` False and says so in the log. So the same fills
always answer the same figure.

The fleet aggregate adds the bots' figures. Its `realised_history_complete`
reads False while the venue has answered for no bot, or while any bot it
answered for has a short history
(`src/trading/container/aggregation.py, in FleetAggregationMixin.get_aggregate_stats`).
The Paper and Simulator aggregates walk no venue history and carry no such flag.

`src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.refresh_exchange_position_health`

```python
_complete = bool(getattr(self._fill_history, "complete", False))
self.stats.fill_history_complete = _complete
_asset_base = self.config.symbol.split("/")[0]
_ph = compute_position_health(_trades, _asset_base)

if _complete:
    self.stats.realized_pnl_exchange = self.stats.realised_pnl = float(
        _ph.realized_pnl_usd
    )
```

### The fleet's P/L figures

The six P/L windows read each exchange once, however many bots trade on it, from
the total value the reader saves for it once a minute
(`src/trading/pnl_periods.py, in PnlReader._save_total`). Each window is the
newest saved value less the value saved at its start, added across exchanges.

Each window starts its own length back from the newest saved value. P/L YTD
starts at midnight on 1 January of the year that holds the newest saved value,
on this computer's clock, so it draws the em dash until the saved record covers
that day (`src/trading/pnl_periods.py, in window_starts`).

`src/trading/pnl_periods.py, in window_starts`

```python
starts = {name: at_s - length for name, length in WINDOWS}
starts[YTD_WINDOW] = ytd_start_s(at_s)
return starts
```

### Mature

MATURE adds up, over the positions that reach it, the part of each position's
value that sits over three times its cost. A position worth $350 on a $100 cost
basis holds $50 of mature profit. Three times the cost is the one threshold the
platform applies wherever it decides maturity
(`src/trading/smart_wire.py, in MATURE_GROWTH_PCT`).

A position at exactly three times its cost is mature and holds nothing over the
threshold. So the aggregate counts it as a mature position while the column adds
nothing for it (`src/trading/smart_wire.py, in is_mature`).

`src/trading/smart_wire.py, in mature_profit_usd`

```python
if not is_mature(cost_basis_usd, current_value_usd):
    return 0.0
return float(current_value_usd) - mature_threshold_usd(cost_basis_usd)
```

## The grey counters panel

One grey panel of six segments follows the money strip. The first segment holds
three lines: Scrummed, Folded and Accumulated, in that order. The next two hold
ZONE, with Trade Now, Waiting and Outside, and CYCLES, with Cycles Today, Total
Cycles and Cycle Time. The fourth holds Trades / Fills Per Day, Total Trades /
Fills and Trading Timer. Exchanges, Bots and Errors share the fifth segment, and
the sixth is empty. Each caption sits on the row above its figure, and one
privacy dot sits under each segment that shows figures.
[06-trading-tab.md](../06-trading-tab.md#the-header-strip) lists what each
figure reads.

`src/gui/main_tabs/header_strip_surface.py, in COUNTER_SEGMENTS`

```python
COUNTER_SEGMENTS = (
    {"key": "totals", "lines": ("scrummed", "folded", "accumulated")},
    {"key": "zone", "lines": ("zone_trade_now", "zone_waiting", "zone_outside")},
    {"key": "cycles", "lines": ("cycles_today", "cycles", CYCLE_TIME_KEY)},
    {"key": "trades", "lines": ("trades_today", "trades", TIMER_KEY)},
    {"key": "bots", "lines": ("exchanges", "bots", "errors")},
    {"key": "market_fear", "lines": ()},
)
```

### The ERRORS line

A press on the ERRORS line opens the Error Log, where Reset clears the count.
The line's mouse-over adds that click line to its own description
(`src/gui/main_tabs/header_strip_surface.py, in ERRORS_CLICK_TOOLTIP`). A press
on any other line opens the Exchanges window, as
[The Exchanges window](../06-trading-tab.md#the-exchanges-window) describes.

`src/gui/main_tabs/header_strip_surface.py, in ACTIONS`

```python
ACTIONS = {
    **{
        f"{card['key']}.clicked": (
            ERROR_LOG_ACTION if card["key"] == "errors" else VENUE_TREE_ACTION
        )
        for card in COUNTER_CARDS
    },
    "mode_button.clicked": "select_asset_class",
}
```

### The counter descriptions

The SCRUMMED and FOLDED descriptions each hold to twenty words. Each names the
exchange's own trade history, the source the line draws from, and says the
figure survives a restart.

`src/gui/main_tabs/header_strip_surface.py, in SCRUMMED_TOOLTIP`

```python
SCRUMMED_TOOLTIP = (
    "Dollars every bot has sold this year, read from the exchange's own trade "
    "history. It survives a restart."
)
```

### The asset class square

One square ends the row. It holds one button per asset class, two to a row, and
a press makes that class active
(`src/gui/main_tabs/asset_class_surface.py, in grid_shape`). The square keeps
its own size, never stretches, and sits against the row's right edge.

`src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_header_strip`

```python
half_row.addWidget(
    self._build_class_group(),
    surface.CLASS_GROUP_STRETCH,
    Qt.AlignVCenter | Qt.AlignRight,
)
```

## Privacy

Every field on the strip but QUINT draws through a privacy dot. A dot registers
its field, and from then on the line draws its value through the mask. QUINT
reads no balance, so it holds no dot. The counter lines attach their dots the
same way (`src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_counters`).

One registry holds the mask state for the whole program and saves it in the
settings file (`src/core/privacy_mask_registry.py, in get_privacy_mask_registry`).

`src/gui/widgets/spendable_profits.py, in SpendableProfitsWidget._setup_ui`

```python
if column["field_id"]:
    self._privacy_dots.append(
        segment.attach_privacy_dot(
            column["field_id"], on_toggle=self._on_privacy_toggle
        )
    )
```

### Dots that mask a group

Every dot in the row, the money strip's six included, sits on the seventh row
of its panel, under its segment's text
(`src/gui/main_tabs/header_strip_surface.py, in DOT_ROW`). One dot serves
Scrummed, Folded and Accumulated. The registry holds those three field ids as
one group, so a press masks or shows all three, and a saved state that differs
between them loads masked. Spendable, Locked and Mature share one dot the same
way, and so do Exchanges, Bots and Errors.

The two P/L segments each carry a dot on one field, so a press on either masks
or shows all six P/L figures, and both dots repaint together
(`src/gui/widgets/spendable_profits.py, in SpendableProfitsWidget._on_privacy_toggle`).

The totals segment's dot masks or shows its three figures together
(`src/core/privacy_mask_registry.py, in KPI_FIELD_IDS`).

`src/core/privacy_mask_registry.py, in PrivacyMaskRegistry.is_masked`

```python
return any(
    bool(self._mask_state.get(member, False))
    for member in mask_group(field_id)
)
```

### What a masked figure shows

A hidden figure shows four asterisks. A field with no reading keeps its em dash
under Privacy Mode, so an empty field stays apart from a masked one.

`src/core/privacy_mask_registry.py, in mask_or`

```python
text = str(value)
if field_id not in ALL_FIELD_IDS or text == ABSENT_TEXT:
    return text
```

## Where the numbers come from

Each redraw writes every counter line and every money strip column from one
fleet aggregate, so two figures cannot disagree about the same fleet. The
fleet's bot rows scope the AMMO column and CYCLE TIME to the asset class in
front (`src/gui/main_window.py, in MainWindow._write_header_strip`).

The aggregate is
`src/trading/container/aggregation.py, in FleetAggregationMixin.get_aggregate_stats`.
[06-trading-tab.md](../06-trading-tab.md#the-header-strip) states when the strip
redraws.

`src/gui/main_window.py, in MainWindow._refresh_dashboard`

```python
agg = self._bot_manager.get_aggregate_stats()
self._refresh_header_strip(agg)
```

## Which fleet the strip reads

The strip shows on every tab, because no tab is isolated. With Sim in front it
reads the Simulator's fleet, with Paper in front the Paper Trader's ledger and
records, and on every other tab the live fleet
(`src/gui/main_window.py, in MainWindow._refresh_header_strip`). The window
picks the fleet at every redraw and at every tab change
(`src/gui/main_window.py, in MainWindow._on_main_tab_changed`).

[simulator.md](simulator.md#the-header-strip-with-sim-in-front) and
[paper-trader.md](paper-trader.md#the-header-strip-with-paper-in-front) state
what each field reads there.

`src/gui/main_tabs/main_window_surface.py, in ISOLATED_TABS`

```python
ISOLATED_TABS: tuple = ()

#: The tabs the header strip reads the Simulator's fleet on, not the live one.
SIM_FED_TABS = (SIM_TAB,)

#: The tabs the header strip reads the Paper Trader's ledger and records on.
PAPER_FED_TABS = (PAPER_TAB,)
```

## Bridge

The strip answers one bridge method, and one renderer module draws it:
`src/gui/web/header_strip.js`.

`src/gui/main_tabs/header_strip_surface.py, in METHOD`

```python
METHOD = "header.strip"
```

Back to [the subsystem index](README.md).
