# Portfolio Information Panels

This reference page describes the header strip, the row of panels above the tab bar.

Code: `src/gui/main_tabs/header_strip.py, in HeaderStripMixin`

The strip shows on every tab, and it reads the fleet of the tab in front.

Code: `src/gui/main_window.py, in MainWindow._refresh_header_strip`; `src/gui/main_tabs/main_window_surface.py, in ISOLATED_TABS`

[The header strip](../06-trading-tab.md#the-header-strip) on the Trading page lists what each figure shows.

Code: `src/gui/main_tabs/header_strip_surface.py, in KPI_LINES`; `src/gui/main_tabs/header_strip_surface.py, in COUNTER_CARDS`

## What builds it

The window builds the strip first, before any tab. The strip is one row across the top of the window, and the tab row sits under it.

Code: `src/gui/main_window.py, in MainWindow._setup_ui`; `src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_header_strip`

The row holds two halves. The money strip fills the left half. The grey counters panel and the asset class square fill the right half.

Code: `src/gui/main_tabs/header_strip_surface.py, in TOP_ROW_ORDER`; `src/gui/main_tabs/header_strip_surface.py, in COUNTERS_SLOT`

The row stays in place when you change tabs.

Code: `src/gui/main_window.py, in MainWindow._on_main_tab_changed`; `src/gui/main_tabs/main_window_surface.py, in ISOLATED_TABS`

### The two halves

Each half takes one equal share of the row. So the two halves are the same width, and the gap between them sits at the centre of the window.

Code: `src/gui/main_tabs/header_strip_surface.py, in TOP_ROW_STRETCH`

The asset class square takes no share of the row. It keeps its own size and sits against the right edge of the row.

Code: `src/gui/main_tabs/header_strip_surface.py, in CLASS_GROUP_STRETCH`; `src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_header_strip`

### How narrow the halves can be

Both halves share one narrowest width: the larger of two widths.

Code: `src/gui/main_tabs/header_strip_surface.py, in half_floor_w`

The first width holds the money strip's seven columns. Each column gets the room its widest figure needs at 10 pixels. A figure shrinks to 10 pixels before it loses a digit.

Code: `src/gui/main_tabs/header_strip_surface.py, in spendable_min_w`; `src/gui/main_tabs/header_strip_surface.py, in MONEY_CELL_MIN_W`

The second width holds the grey panel's segments, with the asset class square beside them. The second width is the larger, so it sets the narrowest width of both halves. The two halves stay equal in every window wide enough to hold them.

Code: `src/gui/main_tabs/header_strip_surface.py, in slot_min_w`; `src/gui/main_tabs/header_strip_surface.py, in counters_floor_w`

The window opens no narrower than 1400 pixels, or than the width the whole row needs, where that is wider.

Code: `src/gui/main_window.py, in window_min_w_px`; `src/gui/main_tabs/header_strip_surface.py, in window_min_w`

Each money figure draws at the largest size, from 14 pixels down to 10, that keeps the whole figure in its column.

Code: `src/gui/widgets/fitted_label.py, in FittedLabel._fitted_for`; `src/gui/web/header_strip.js, in fitFigure`

### The same layout in both builds

The two builds lay out the row in the same way. Only the two panels differ: the Qt build draws them as Qt widgets, and the React build draws each one as a web page.

Code: `src/gui/main_tabs/header_strip.py, in _spendable_profits_class`; `src/gui/main_tabs/header_strip.py, in _counter_panel_class`

The Electron desktop shell draws the whole strip as one page. It gives each half the same narrowest width that the Qt row gives it.

Code: `src/gui/main_tabs/header_strip_surface.py, in width_budget`; `src/gui/web/header_strip.js, in floorOf`

Both builds place the money strip's columns on whole pixels, with each column edge rounded half up.

Code: `src/gui/main_tabs/header_strip_surface.py, in pixel_rooms`; `src/gui/web/header_strip.js, in kpiPlacer`

## The money strip

Seven columns fill the left half, with a thin upright rule between each two. Each column holds up to three figures, each under its caption. From left to right:

Code: `src/gui/main_tabs/header_strip_surface.py, in KPI_COLUMNS`; `src/gui/main_tabs/header_strip_surface.py, in SEPARATOR`

| Column | Captions, top to bottom | Code |
| --- | --- | --- |
| 1 | SPENDABLE, LOCKED, MATURE | `src/gui/main_tabs/header_strip_surface.py, in KPI_COLUMNS`; `src/gui/main_tabs/header_strip_surface.py, in profits_payload` |
| 2 | AMMO TOTAL, BUYERS, SELLERS | `src/gui/main_tabs/header_strip_surface.py, in ammo_column` |
| 3 | QUINT | `src/gui/main_tabs/header_strip_surface.py, in QUINT_LABEL` |
| 4 | FOLD TRANCHES, STACK TRANCHES, TOTAL TRANCHE BUDGET | `src/gui/main_tabs/header_strip_surface.py, in TRANCHE_SOURCES` |
| 5 | TOTAL A15, TOTAL A14, and TOTAL with your local currency's code | `src/gui/main_tabs/header_strip_surface.py, in COIN_TOTAL_KEYS`; `src/gui/main_tabs/header_strip_surface.py, in LOCAL_TOTAL_KEY` |
| 6 | P/L 1 HOUR, P/L 1 DAY, P/L 1 WEEK | `src/gui/main_tabs/header_strip_surface.py, in PNL_WINDOW_LINES` |
| 7 | P/L 1 MONTH, P/L 1 YEAR, P/L YTD | `src/gui/main_tabs/header_strip_surface.py, in PNL_WINDOW_LINES` |

The seven columns share the strip's width equally. A column whose caption, or whose figure at its smallest size, needs more room than its share takes that room. The other columns share what is left. So every caption draws whole, on one line.

Code: `src/gui/main_tabs/header_strip_surface.py, in kpi_widths`

QUINT draws greyed out and reads no balance. It stays that way until the Quint chain and its token are live.

Code: `src/gui/main_tabs/header_strip_surface.py, in QUINT_TOOLTIP`; `src/gui/main_tabs/header_strip_surface.py, in VALUE_SKIN_INACTIVE`

The six P/L figures read the total value each exchange reports, as the app saves it. No column draws the realised profit that each bot works out from its fills.

Code: `src/trading/pnl_periods.py, in window_sum`; `src/gui/main_tabs/header_strip_surface.py, in KPI_LINES`

Both builds draw the same seven columns, from one list.

Code: `src/gui/main_tabs/spendable_profits_surface.py, in COLUMNS`

Rest the pointer on a figure to read its description. A figure with no description of its own shows its caption's description, in both builds.

Code: `src/gui/main_tabs/header_strip_surface.py, in kpi_cells`

### A figure with nothing behind it

A figure with no reading draws a dash (—), never a zero. So no reading looks different from a reading of zero.

Code: `src/gui/main_tabs/header_strip_surface.py, in money_text`; `src/gui/main_tabs/header_strip_surface.py, in EMPTY_TEXT`

MATURE comes from the exchange. It draws a dash until the exchange has answered for at least one bot.

Code: `src/gui/main_tabs/header_strip_surface.py, in exchange_amount`; `src/gui/main_tabs/header_strip_surface.py, in EXCHANGE_FRESHNESS_KEY`

A P/L figure draws a dash until each exchange's saved record reaches back to the start of its window. It also draws a dash while no exchange of the fleet reports a total value.

Code: `src/trading/pnl_periods.py, in window_sum`

An exchange whose newest saved total is more than 3 minutes old adds nothing to the P/L figures. The P/L mouse-overs name that exchange. While the P/L figures are hidden, the mouse-overs give only a count of such exchanges.

Code: `src/trading/pnl_periods.py, in STALE_S`; `src/gui/main_tabs/header_strip_surface.py, in pnl_note_text`

### The totals

Each figure in the fifth column starts from SPENDABLE plus LOCKED, as the strip draws them, from the same read.

Code: `src/gui/main_tabs/header_strip_surface.py, in account_total`

While either of those two has no reading, each total draws a dash. Its mouse-over names the figure that has none.

Code: `src/gui/main_tabs/header_strip_surface.py, in NO_TOTAL_WORDS`

TOTAL A15 and TOTAL A14 show that sum counted in each coin. Each one divides by the same rate that the bot list's Target column for that coin divides by.

Code: `src/gui/main_tabs/header_strip_surface.py, in coin_total_cell`

On the live fleet, that rate comes from the shared currency rate feed. When the feed stops, the total keeps the last rate the feed read, and (held) follows the figure. The mouse-over then says so.

Code: `src/exchange/currency_rate_monitor.py, in live_coin_rates`; `src/gui/main_tabs/header_strip_surface.py, in HELD_RATE_WORDS`; `src/gui/main_tabs/table_cells_surface.py, in RATE_HELD_MARKER`

With Paper or Sim in front, the rate comes from the fleet's own row of that coin.

Code: `src/gui/paper/paper_bot_status_table_surface.py, in fleet_coin_rates`; `src/gui/main_tabs/simulator_tab_surface.py, in fleet_aggregate`

The third total shows the sum in a fiat currency. It starts at the Local Currency on the User page of Settings.

Code: `src/gui/main_tabs/header_strip_surface.py, in settings_currency`; `src/gui/main_tabs/header_strip_surface.py, in local_cycle`

Each press on the third total steps to another fiat currency that the portfolio scans find. After the Settings currency, the presses go through the others in alphabetical order. A press on the last one steps back to the Settings currency.

Code: `src/gui/main_tabs/header_strip_surface.py, in stepped_local`; `src/gui/main_tabs/header_strip_surface.py, in local_cycle`

The US dollar needs no rate. Each other currency uses the dollar rate of its cash row in the portfolio scan: the row's dollar value divided by its units.

Code: `src/gui/main_tabs/header_strip_surface.py, in local_rate`; `src/trading/pnl_periods.py, in fiat_rates`

A currency with no rate draws a dash. The mouse-over gives the cause: no scan holds the currency, the scan holds no balance of it, or an exchange gave no breakdown.

Code: `src/gui/main_tabs/header_strip_surface.py, in NOT_FOUND_CAUSE`; `src/gui/main_tabs/header_strip_surface.py, in NO_BALANCE_CAUSE`; `src/gui/main_tabs/header_strip_surface.py, in UNREAD_SCAN_CAUSE`

The mouse-over gives the dollars, the rate for a currency other than the dollar, and the currency the next press shows.

Code: `src/gui/main_tabs/header_strip_surface.py, in local_total_cell`

A Save that changes the Local Currency starts the third total again at the new currency, in both builds.

Code: `src/gui/main_tabs/spendable_profits_surface.py, in SpendableProfitsModel.update_profits`

Paper and Sim read no portfolio scan. So with either one in front, a press keeps the Settings currency, and a currency other than the dollar draws a dash.

Code: `src/gui/main_tabs/header_strip_surface.py, in NO_SCAN_CAUSE`

## The venue's figures and the bot's own

The exchange's portfolio breakdown gives five figures for each open position. They are the cost basis, the average entry price, the unrealised profit, the units held and their dollar value.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector._add_spot_row`

The app reads the breakdown of every portfolio in the account. Where two portfolios hold the same coin, their figures add into one row.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector.get_spot_positions`; `src/exchange/ccxt_connector.py, in CCXTConnector._portfolio_uuids`

A cash row in a fiat currency is kept beside the positions and read the same way. Every other cash row is left out.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector.get_spot_positions`; `src/exchange/ccxt_connector.py, in FIAT_CURRENCY_CODES`

Each bot's refresh reads its position's cost basis and average entry price, and keeps them as its own.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.refresh_exchange_position_health`

A stock broker gives the same figures from its own positions call. Each figure is the broker's own. A figure the broker does not publish has no reading.

Code: `src/stocks/broker_exchange.py, in BrokerExchange.get_spot_positions`; `src/stocks/broker_exchange.py, in spot_row`

A crypto pair's row is filed under the pair's first coin, and a stock's row under its symbol. Where two of a broker's positions file under one name, that row has no figures, and the log names it.

Code: `src/stocks/broker_exchange.py, in position_asset`; `src/stocks/broker_exchange.py, in spot_rows`

The table names the field each broker publishes for each figure. A cell that reads none means the broker publishes no such figure.

Code: `src/stocks/broker_base.py, in StockPosition`; `src/stocks/broker_base.py, in published_figure`

| Broker | Average entry price | Cost basis | Unrealised profit | Dollar value | Code |
| --- | --- | --- | --- | --- | --- |
| Alpaca | `avg_entry_price` | `cost_basis` | `unrealized_pl` | `market_value` | `src/stocks/alpaca_connector.py, in position_record` |
| E\*TRADE | `pricePaid` | `totalCost` | `totalGain` | `marketValue` | `src/stocks/etrade_connector.py, in EtradeConnector._position`; `src/stocks/etrade_connector.py, in POSITION_TOTAL_COST_FIELD` |
| Interactive Brokers, a position in dollars | `avgPrice` | none | `unrealizedPnl` | `mktValue` | `src/stocks/ibkr_connector.py, in IbkrConnector._position` |
| tastytrade | `average-open-price` | none | none | none | `src/stocks/tastytrade_connector.py, in TastytradeConnector._position` |
| Webull | `cost_price` | none | `unrealized_profit_loss` | none | `src/stocks/webull_connector.py, in WebullConnector._position` |
| Robinhood | `average_price` | none | none | none | `src/stocks/robinhood_broker.py, in RobinhoodMcpBroker.get_positions` |

An Interactive Brokers position in another currency has none of these figures.

Code: `src/stocks/ibkr_connector.py, in IbkrConnector._position`

Fidelity and Schwab give no positions, so they have no figures.

Code: `src/stocks/fidelity_connector.py, in FidelityConnector.get_positions`; `src/stocks/schwab_connector.py, in SchwabConnector.get_positions`

One read of each exchange serves two things: each bot's unrealised profit, and the saved total that the P/L figures use.

Code: `src/trading/bot_container.py, in BotManager._read_pnl`; `src/trading/pnl_periods.py, in write_bot_unrealised`

The breakdown gives no lifetime realised profit for a position. So each bot works out its own realised profit from every fill the exchange holds for its market. The bot matches the fills first in, first out.

Code: `src/exchange/position_health.py, in compute_position_health`

The bot's Details window shows that figure as Realised P/L, on its Status tab.

Code: `src/gui/main_tabs/live_status_tab_surface.py, in REALISED_ATTRIBUTE`; `src/gui/main_tabs/live_status_tab_surface.py, in REALISED_ROW_LABEL`

### The basis check

The exchange's cost basis checks the bot's own matching. After the bot matches its fills, it writes a log line with three figures. They are the exchange's cost basis, the cost of the buys that the first in, first out match leaves open, and the average-cost basis.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._log_basis_check`; `src/exchange/position_health.py, in PositionHealth`

The line gives the gap of each method as a per cent of the exchange's figure, and names the closer method. An account that matches by another method shows a gap on both.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._log_basis_check`

An exchange may report no average entry price or no cost basis. Once the bot's fill history is complete, the bot takes the missing figure from its own fills. The check runs only on a cost basis the exchange reports.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.refresh_exchange_position_health`

### The first in, first out match

Each sell is matched against the oldest open buy. The realised profit grows by the sell price less that buy's price, times the units matched.

Code: `src/exchange/position_health.py, in compute_position_health`

So after a market falls, a sell above the latest fold but below the first buy lowers the realised figure.

Code: `src/exchange/position_health.py, in compute_position_health`

### The fill history

Each bot keeps the whole fill history of its market.

Code: `src/exchange/fill_history.py, in FillHistory`

The bot reads the exchange's fill history once an hour, and again when its connection attaches. Between two reads, each fill the bot books joins the history it keeps, and the bot works out its realised figure again.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.FILL_WALK_REFRESH_SEC`; `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.bootstrap_exchange_state`; `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._join_fill_history`

The first read goes through the exchange page by page, newest first, until a page comes back short. Each later read stops at the first page that holds a fill the bot already has.

Code: `src/exchange/fill_history.py, in FillHistory.refresh`; `src/exchange/fill_history.py, in FILL_PAGE_LIMIT`

An exchange that takes a start time for its fills answers in one request instead. The request starts where the last whole read ended.

Code: `src/exchange/fill_history.py, in FillHistory._span_refresh`; `src/exchange/fill_history.py, in FillHistory._span_since`

A read that stops before the end of the history marks the history incomplete, and the log says so.

Code: `src/exchange/fill_history.py, in FillHistory.refresh`

### Realised reads the same on every start

A bot writes its realised figure only when its read reached the end of the exchange's history. A read that stops short keeps the last whole figure, and the log says so. So the same fills always give the same figure.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.refresh_exchange_position_health`

The fleet adds the bots' realised figures into one total, which no cell of the strip draws. It marks the total whole only while every bot the exchange has answered for has a complete history. Paper and the Simulator read no exchange history, so their totals carry no such mark.

Code: `src/trading/container/aggregation.py, in FleetAggregationMixin.get_aggregate_stats`; `src/paper/fleet_source.py, in aggregate_stats`; `src/simulator/fleet_source.py, in aggregate_stats`

### The fleet's P/L figures

The six P/L figures read each exchange once, however many bots trade on it. The app saves each exchange's total value once a minute.

Code: `src/trading/pnl_periods.py, in PnlReader._save_total`; `src/trading/value_record.py, in RECORD_INTERVAL_S`

Each figure is the newest saved value less the value saved at the start of its window, added across the exchanges. No trade is read, so a deposit shows as a rise.

Code: `src/trading/pnl_periods.py, in window_sum`; `src/gui/main_tabs/header_strip_surface.py, in PNL_WINDOW_TOOLTIP`

Each window starts its own length back from the newest saved value: 1 hour, 24 hours, 7 days, 30 days or 365 days.

Code: `src/trading/pnl_periods.py, in WINDOWS`; `src/trading/pnl_periods.py, in window_starts`

P/L YTD starts at midnight on 1 January of the newest saved value's year, on this computer's clock. So it draws a dash until the saved record reaches back to that day.

Code: `src/trading/pnl_periods.py, in ytd_start_s`

### Mature

A position is mature once its value reaches three times its cost basis. MATURE adds up the part of each mature position's value above that line.

Code: `src/trading/smart_wire.py, in MATURE_GROWTH_PCT`; `src/trading/smart_wire.py, in mature_profit_usd`

For example, a position worth $350 on a $100 cost basis holds $50 of mature profit.

Code: `src/trading/smart_wire.py, in mature_profit_usd`

A position at exactly three times its cost is mature, but it holds nothing above the line. So it adds nothing to MATURE.

Code: `src/trading/smart_wire.py, in is_mature`; `src/trading/smart_wire.py, in mature_threshold_usd`

A position counts only once its exchange has answered for its bot.

Code: `src/trading/container/aggregation.py, in FleetAggregationMixin._add_bot_stats`

## The grey counters panel

One grey panel of six segments follows the money strip. Each line in a segment shows a caption above its figure. From left to right:

Code: `src/gui/main_tabs/header_strip_surface.py, in COUNTER_SEGMENTS`; `src/gui/widgets/dashboard_stat_card.py, in StatLine`

| Segment | Captions, top to bottom | Code |
| --- | --- | --- |
| 1 | SCRUMMED, FOLDED, ACCUMULATED | `src/gui/main_tabs/header_strip_surface.py, in COUNTER_SEGMENTS`; `src/gui/main_tabs/header_strip_surface.py, in COUNTER_CARDS` |
| 2 | TRADE NOW, WAITING, OUTSIDE | `src/gui/main_tabs/header_strip_surface.py, in COUNTER_SEGMENTS`; `src/gui/main_tabs/header_strip_surface.py, in COUNTER_CARDS` |
| 3 | CYCLES TODAY, TOTAL CYCLES, CYCLE TIME | `src/gui/main_tabs/header_strip_surface.py, in COUNTER_SEGMENTS`; `src/gui/main_tabs/header_strip_surface.py, in COUNTER_CARDS` |
| 4 | TRADES / FILLS PER DAY, TOTAL TRADES / FILLS, TRADING TIMER | `src/gui/main_tabs/header_strip_surface.py, in COUNTER_CARDS`; `src/exchange/history_store.py, in TRADES_FILLS_WORDS` |
| 5 | EXCHANGES, BOTS, ERRORS | `src/gui/main_tabs/header_strip_surface.py, in COUNTER_SEGMENTS`; `src/gui/main_tabs/header_strip_surface.py, in COUNTER_CARDS` |
| 6 | none; the segment is empty | `src/gui/main_tabs/header_strip_surface.py, in COUNTER_SEGMENTS` |

One privacy dot sits under each segment that shows figures.

Code: `src/gui/widgets/dashboard_stat_card.py, in StatSegment.attach_privacy_dot`

The money strip and the grey panel each share their whole width across the segments that draw. The first segment starts at the panel's inner edge, so no empty band sits before it, in both builds.

Code: `src/gui/widgets/dashboard_stat_card.py, in SegmentedPanel`; `src/gui/web/header_strip.js, in mountCounterPanel`

### The ERRORS line

A press on the ERRORS line opens the Error Log, where Reset clears the count. The line's mouse-over says so.

Code: `src/gui/main_tabs/header_strip_surface.py, in ERRORS_CLICK_TOOLTIP`; `src/gui/main_window.py, in MainWindow._show_error_log_dialog`

A press on any other line opens the Exchanges window, as [The Exchanges window](../06-trading-tab.md#the-exchanges-window) describes.

Code: `src/gui/main_tabs/header_strip_surface.py, in ACTIONS`; `src/gui/main_tabs/venue_tree.py, in VenueTreeMixin._show_venue_tree`

### The counter descriptions

The SCRUMMED mouse-over reads: "Dollars every bot has sold this year, read from the exchange's own trade history. It survives a restart."

Code: `src/gui/main_tabs/header_strip_surface.py, in SCRUMMED_TOOLTIP`

The FOLDED mouse-over reads the same, with "bought" in place of "sold".

Code: `src/gui/main_tabs/header_strip_surface.py, in FOLDED_TOOLTIP`

### The asset class square

One square ends the row. It holds one button for each asset class, two to a row.

Code: `src/gui/main_tabs/asset_class_surface.py, in grid_shape`; `src/gui/main_tabs/asset_class_surface.py, in GRID_COLUMNS`

A press on a button makes that class active. The app stores the class, so the window opens on it at the next launch.

Code: `src/gui/main_tabs/header_strip.py, in HeaderStripMixin.select_asset_class`; `src/gui/main_tabs/header_strip.py, in HeaderStripMixin._store_asset_class`; `src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_class_group`

The square keeps its own size and never stretches. The square is a Qt widget in both builds.

Code: `src/gui/main_tabs/header_strip.py, in ClassGroupBar.set_side`; `src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_class_group`

A class name too wide for its button breaks over two lines. A name too wide for two lines ends in an ellipsis.

Code: `src/gui/main_tabs/header_strip.py, in ClassGroupBar._fitted`

## Privacy

A privacy dot covers every figure on the strip but QUINT. QUINT reads no balance, so it has no dot.

Code: `src/gui/widgets/spendable_profits.py, in SpendableProfitsWidget._setup_ui`; `src/gui/main_tabs/header_strip_surface.py, in KPI_COLUMNS`

A filled dot shows its figures, and a hollow dot hides them. Press a dot to switch it.

Code: `src/gui/main_tabs/privacy_dot_surface.py, in REVEALED_GLYPH`; `src/gui/main_tabs/privacy_dot_surface.py, in MASKED_GLYPH`; `src/gui/main_tabs/privacy_dot_surface.py, in tooltip`

Once a line has its dot, the line draws its figure through the mask. The counter lines take their dots in the same way.

Code: `src/gui/widgets/dashboard_stat_card.py, in StatLine.attach_privacy_dot`; `src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_counters`

One store holds the mask state for the whole program. It saves the state in settings.json, in the .acervator folder of your home folder. So a mask stays set after a restart.

Code: `src/core/privacy_mask_registry.py, in get_privacy_mask_registry`; `src/core/privacy_mask_registry.py, in PrivacyMaskRegistry._persist_unlocked`

### Dots that mask a group

Every dot sits on the bottom row of its panel, under its segment's text. Each panel has seven rows, and the dots sit on the seventh. The money strip has six dots.

Code: `src/gui/main_tabs/header_strip_surface.py, in DOT_ROW`; `src/gui/main_tabs/header_strip_surface.py, in PANEL_ROWS`

One dot serves SCRUMMED, FOLDED and ACCUMULATED. The store keeps those three as one group, so a press hides or shows all three. Where the saved state differs between them, all three load hidden.

Code: `src/core/privacy_mask_registry.py, in MASK_GROUPS`; `src/core/privacy_mask_registry.py, in PrivacyMaskRegistry.is_masked`

SPENDABLE, LOCKED and MATURE share one dot in the same way, and so do EXCHANGES, BOTS and ERRORS.

Code: `src/core/privacy_mask_registry.py, in MASK_GROUPS`

The two P/L columns each carry a dot for the same field. So a press on either dot hides or shows all six P/L figures, and both dots change together.

Code: `src/gui/widgets/spendable_profits.py, in SpendableProfitsWidget._on_privacy_toggle`; `src/gui/main_tabs/header_strip_surface.py, in KPI_COLUMNS`

The dot of the totals column hides or shows its three figures together.

Code: `src/core/privacy_mask_registry.py, in KPI_FIELD_IDS`; `src/gui/main_tabs/header_strip_surface.py, in KPI_COLUMNS`

### What a masked figure shows

A hidden figure shows four asterisks. A figure with no reading keeps its dash while hidden. So an empty figure still looks different from a hidden one.

Code: `src/core/privacy_mask_registry.py, in mask_or`; `src/core/privacy_mask_registry.py, in ABSENT_TEXT`

## Where the numbers come from

At each redraw, the window writes every counter line and every money strip figure from one fleet total. So two figures cannot disagree about the same fleet.

Code: `src/gui/main_window.py, in MainWindow._write_header_strip`; `src/trading/container/aggregation.py, in FleetAggregationMixin.get_aggregate_stats`

TRADING TIMER counts up each second between redraws.

Code: `src/gui/main_tabs/header_strip_surface.py, in TICKED_KEYS`; `src/gui/main_window.py, in MainWindow._tick_trading_timer`

The fleet's bot rows limit the AMMO column and CYCLE TIME to the asset class in front.

Code: `src/gui/main_tabs/header_strip_surface.py, in sector_ammo`; `src/gui/main_tabs/header_strip_surface.py, in cycle_bots`

[The header strip](../06-trading-tab.md#the-header-strip) on the Trading page says when the strip redraws.

Code: `src/gui/main_window.py, in MainWindow._refresh_dashboard`

## Which fleet the strip reads

The strip shows on every tab. With Sim in front, it reads the Simulator's fleet. With Paper in front, it reads the Paper Trader's ledger and records. On every other tab, it reads the live fleet.

Code: `src/gui/main_window.py, in MainWindow._refresh_header_strip`; `src/gui/main_tabs/main_window_surface.py, in SIM_FED_TABS`; `src/gui/main_tabs/main_window_surface.py, in PAPER_FED_TABS`

The window picks the fleet at each redraw and at each change of tab.

Code: `src/gui/main_window.py, in MainWindow._on_main_tab_changed`

[The header strip with Sim in front](simulator.md#the-header-strip-with-sim-in-front) and [the header strip with Paper in front](paper-trader.md#the-header-strip-with-paper-in-front) say what each figure reads there.

Code: `src/gui/main_tabs/simulator_tab_surface.py, in fleet_aggregate`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab.aggregate`

## The bridge to the React build

Inside the window, the React build draws the money strip and the grey counters panel as two web pages. Each page answers the same calls that its Qt widget answers.

Code: `src/gui/react_spendable_profits.py, in SpendableProfitsReact`; `src/gui/react_dashboard_stat_card.py, in CounterPanelReact`

The Electron desktop shell draws the whole strip as one web page. The page asks the program for the strip through one named call, its bridge method. The program answers from the fleet it holds, with the figures the Qt strip draws.

Code: `src/gui/web/header_strip.js, in Strip`; `src/gui/main_tabs/header_strip_surface.py, in METHOD`; `src/gui/main_tabs/header_strip_surface.py, in live_view_model`

Back to [the subsystem index](README.md).
