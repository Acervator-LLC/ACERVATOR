# History Tab

The History Tab is able to pull trade history from all active exchanges via their respective APIs. It also pairs each imported trade with its in-platform trading logic and applies our trade grading system.

Code: `src/exchange/history_helpers.py, in fetch_all_history_chunked`; `src/exchange/history_read_contract.py, in build_row`

![The History tab: filters, graded rows and the gate lights.](p32-i0.png)

History Tab (React):

Code: `src/gui/react_history_tab.py, in HistoryReactTab`

![](p32-i1.png)

## The screen

The top of the tab is the Filters group. It holds the From and To dates, then the Exchange, Symbol and Side lists. Exchange and Symbol list the values in the trades loaded. Side always offers BUY and SELL.

Code: `src/gui/history_tab.py, in HistoryTab._build_ui`; `src/exchange/history_read_contract.py, in filter_options`

Three buttons end the group. Apply narrows or widens the trades shown to the filters. Reset puts the filters back where the tab opened. Refresh asks the venues again.

Code: `src/gui/history_tab.py, in HistoryTab._apply_filters`; `src/gui/history_tab.py, in HistoryTab._reset_filters`; `src/gui/history_tab.py, in HistoryTab.refresh`

The foot of the tab holds Prev, the page counter and Next, which step through the pages. Export CSV writes the trades the filters keep to a file.

Code: `src/gui/history_tab.py, in HistoryTab._prev_page`; `src/gui/history_tab.py, in HistoryTab._next_page`; `src/gui/history_tab.py, in HistoryTab._export_csv`

The table shows the trades of one asset class: the class that [the asset class group](../06-trading-tab.md#the-asset-class-group) in the header picks. A trade's class comes from its exchange and its market. When no trade of that class is loaded, one line on the tab says so.

Code: `src/gui/history_tab.py, in HistoryTab.set_asset_class`; `src/gui/main_tabs/class_filter_surface.py, in trades_by_class`; `src/gui/main_tabs/class_filter_surface.py, in EMPTY_NOTE`

The second figure shows the React tab while a fetch runs. Before any row exists, the line above the table shows one of five fixed messages.

Code: `src/exchange/history_read_contract.py, in STATUS_TEXT`; `src/gui/history_tab.py, in HistoryTab._set_status`

| When | The line reads | Code |
|---|---|---|
| Nothing is loaded yet | No history loaded yet — click Refresh. | `src/exchange/history_read_contract.py, in STATUS_TEXT` |
| The tab has no bot manager | Bot manager unavailable — cannot fetch history. | `src/exchange/history_read_contract.py, in STATUS_TEXT` |
| The program's loop is not ready | Async loop not ready — try again after platform starts. | `src/exchange/history_read_contract.py, in STATUS_TEXT` |
| A fetch is running | Fetching trade history from exchanges… | `src/exchange/history_read_contract.py, in STATUS_TEXT` |
| A fetch ran out of time | Fetch timeout (300s). Exchange may be rate-limited; try again. | `src/exchange/history_read_contract.py, in STATUS_TEXT` |

Two more messages carry an error's own words. One shows when a fetch could not start, and one when a fetch failed.

Code: `src/gui/history_tab.py, in HistoryTab._kick_async_fetch`

While a fetch runs, a busy bar shows and Refresh is greyed out. The tab looks for the answer every 0.4 seconds. So a fetch shows on screen up to 0.4 seconds after it ends.

Code: `src/gui/history_tab.py, in HistoryTab._set_fetching`; `src/exchange/history_read_contract.py, in FETCH_POLL_INTERVAL_S`

After 300 seconds the tab stops the fetch and shows the timeout message. So a second Refresh never runs beside an earlier fetch.

Code: `src/exchange/history_read_contract.py, in FETCH_TIMEOUT_S`; `src/gui/history_tab.py, in HistoryTab._kick_async_fetch`

The header strip shows above this tab, as it does above every tab. On this tab it reads the live fleet, as on the Live tab. [The portfolio panels](portfolio-panels.md) page describes its columns.

Code: `src/gui/main_tabs/main_window_surface.py, in ISOLATED_TABS`; `src/gui/main_window.py, in MainWindow._refresh_header_strip`

## The History start date

The History start date is the day the platform first ran on this computer. On the first launch, the platform writes that day to a file in its state folder. Every later launch reads the day there, so it never moves.

Code: `src/exchange/history_start.py, in record_first_launch`; `src/core/log_paths.py, in resolve_first_launch_path`

Each launch writes the day to the program's log, in a line that starts "History starts on".

Code: `main.py, in main`

Both builds open the From date on that day, at midnight on this computer's clock, and Reset goes back to it. The trade counts in History, the header and the bot table all start on that day.

Code: `src/exchange/history_read_contract.py, in default_filters`; `src/exchange/history_start.py, in history_start_s`; `src/trading/bot_container.py, in BotContainer.stored_trade_stats`

Set From earlier than the record reaches, and press Apply. The tab asks the venues once, for the part each market lacks, and the rows show when that read ends. After that, the same From shows that part with no venue call.

Code: `src/gui/history_tab.py, in HistoryTab._apply_filters`; `src/exchange/history_store.py, in HistoryStore.holds_whole`

A launch that finds no recorded day takes the earliest of three moments. They are the oldest file in the log folder, the oldest stored trade from 1 April 2026 on, and now.

Code: `src/exchange/history_start.py, in first_launch_s`

Until the day was recorded, every launch opened History on 1 April 2026. So the History of an older install still shows every trade it showed before.

Code: `src/exchange/history_start.py, in UNRECORDED_FROM_LOCAL`; `src/exchange/history_start.py, in stored_first_s`

## What builds it

One builder makes the History tab for both builds. It asks the list of screens which tab to draw, hands the tab the bot manager, and adds it to the tab row. A build made for Qt draws the Qt tab, and every other build draws the React tab.

Code: `src/gui/main_tabs/history_tab.py, in HistoryTabMixin._build_history_tab`; `src/gui/variant_surface.py, in surface_class`

The React tab is a copy of the Qt tab that draws its controls and its table on a web page. The two share the fetch, the stored record, the filters, the pages and the export.

Code: `src/gui/react_history_tab.py, in HistoryReactTab`; `src/gui/history_tab.py, in HistoryTab`

If the tab fails to build, the window writes one warning line to its log, and the tab row shows no History tab.

Code: `src/gui/main_tabs/history_tab.py, in HistoryTabMixin._build_history_tab`

## Fetching

Refresh asks the venues for your own fills. It walks each exchange that a bot of the fleet trades on, and each market those bots trade. It keeps the new fills in the trade record. Then it shows every stored trade from the From date, newest first.

Code: `src/exchange/history_helpers.py, in fetch_all_history_chunked`; `src/exchange/history_store.py, in HistoryStore.rows`

The exchange is the authority. Each row is a venue fill, or the part of a bot's booked piece that no venue fill covers yet. The platform's own log joins the rows, and never replaces them.

Code: `src/exchange/history_store.py, in market_rows`

Opening the tab asks no venue. It draws the trade record the platform keeps. While the tab shows, it reads the record again every 2 seconds where a fill or a read changed it. It skips that read while a fetch runs.

Code: `src/gui/main_window.py, in MainWindow._on_main_tab_changed`; `src/gui/history_tab.py, in HistoryTab.follow_store`; `src/exchange/history_read_contract.py, in STORE_FOLLOW_S`

Refresh asks each market only for the part the record lacks. That part starts 7 days before the end of the record's whole read that reaches back to the From date. Where no whole read reaches it, the part starts at the From date.

Code: `src/exchange/history_store.py, in HistoryStore.read_from`; `src/exchange/history_store.py, in SETTLE_LAG_S`

The same read runs once at the end of each fleet start, the start at launch among them. It runs when the start finishes or is cancelled.

Code: `src/gui/main_window.py, in MainWindow._scan_history_after_sequence`

Some exchanges document that one fills call answers every market. On such an exchange, Refresh and the read after a fleet start ask once for all its markets. That one call starts at the earliest start among them, and each market keeps the fills from its own start.

Code: `src/exchange/history_helpers.py, in _shared_reads`; `src/exchange/ccxt_connector.py, in EVERY_MARKET_FILLS`

A market whose part of that answer could hold more fills than the call returns is read on its own. When the one call fails, every market is read on its own.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector.get_fills`

A market read on its own asks for up to 500 fills at a time. An answer that holds 500 leaves two smaller spans to read: the one before its oldest fill and the one after its newest. Each span is read the same way until every answer holds fewer than 500.

Code: `src/exchange/history_helpers.py, in CHUNK_PER_CALL_LIMIT`; `src/exchange/history_helpers.py, in _span_read`

```python
if start < oldest and (end is None or oldest < end):
    left.append((start, oldest))
if start < newest and (end is None or newest < end):
    left.append((newest, end))
```

Only then does the record mark the span as read whole. An answer that runs past the end of its span, or that leaves no smaller span, ends the read short, and the span stays unmarked.

Code: `src/exchange/history_helpers.py, in _span_read`; `src/exchange/history_helpers.py, in store_reads`

### The venue call queue a refresh shares

One connector serves every bot on a venue, and it runs a single worker. So every caller on that venue shares one queue of calls. The queue holds at most eight reads that wait or run. An order's calls go ahead of them and are not counted, as [the next section](#a-call-that-waits-its-turn-and-a-call-that-never-answers) says.

Code: `src/exchange/ccxt_connector.py, in SyncWorker`; `src/exchange/ccxt_connector.py, in SyncCall`

A refresh asks for one market at a time. Before each ask, it waits until six or fewer reads wait or run. Only one such read on a venue waits for room at a time. So the balance, price, portfolio and candle reads of the running platform take the worker first.

Code: `src/exchange/history_helpers.py, in _await_slot`; `src/exchange/ccxt_connector.py, in CCXTConnector.await_bulk_read_slot`

```python
held = self._bulk_read_admitted
free = held is None or held.done() or held is asking
if free and self._sync_queue_depth <= BULK_READ_ADMIT_DEPTH:
    break
if time.monotonic() - start >= budget_sec:
    break
await asyncio.sleep(BULK_READ_WAIT_SLICE_SEC)
```

After 60 seconds the ask goes ahead anyway, and a full queue can refuse it. A refusal at the limit costs a market its rows, so one refusal earns a second wait.

Code: `src/exchange/ccxt_connector.py, in BULK_READ_WAIT_BUDGET_SEC`; `src/exchange/history_helpers.py, in BULK_READ_ATTEMPTS`

A venue whose connector does not take its calls one at a time needs no turns, and its wait ends at once.

Code: `src/exchange/base.py, in ExchangeInterface.await_bulk_read_slot`

### A call that waits its turn, and a call that never answers

The worker runs one call at a time, and two lines wait for it. An order, a cancel and each read inside an order's step stand in the first line. Every other read stands in the second.

Code: `src/exchange/ccxt_connector.py, in SyncWorker.take`; `src/exchange/ccxt_connector.py, in SyncCall.to_venue`

```python
if name.startswith(READ_CALL_PREFIX) and not in_order_turn():
    return cls(name, run, read_turn_left_sec(), missed=TurnMissed)
return cls(name, run, ORDER_TURN_WAIT_SEC, goes_first=True, counted=False)
```

The worker starts the first call of the first line. It starts a call of the second line only while the first line is empty. Each line keeps the order its calls came in. So an order waits for the call that runs and for the orders asked before it, never for a read that has not started.

Code: `src/exchange/ccxt_connector.py, in SyncWorker._serve_next`

A read keeps its place until the worker reaches it or its caller stops waiting. A caller waits up to 102 seconds for a read's turn, its tries included. The 102 seconds are eight calls of 12.8 seconds each: the slowest call to the venue's time endpoint, measured on a saturated link.

Code: `src/exchange/ccxt_connector.py, in READ_TURN_WAIT_SEC`; `src/exchange/ccxt_connector.py, in SATURATED_CALL_SEC`

An order or a cancel waits up to 25 seconds for its turn, and so does each try of a read inside an order's step. A call that misses its turn is never sent.

Code: `src/exchange/ccxt_connector.py, in ORDER_TURN_WAIT_SEC`; `src/exchange/ccxt_connector.py, in SyncWorker._serve`

The limit of eight counts the second line alone. A read asked behind eight others is refused at once. Reads in the second line never refuse a call of the first line.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector._call_sync_timed`

A step of an order is the bot's own function that reads for an order and sends it. The steps are a fold, a sale, a rebalance, a detonation, Self-Destruct, Fire, the Extractor's Fire and each check of an order. The mark lasts for the task that runs the step.

Code: `src/exchange/base.py, in in_order_turn`

A task the step starts reads in the second line. So do the holdings audit and the look at the account after a fill, which no order waits on.

Code: `src/exchange/base.py, in in_order_turn`

One call may run for 25 seconds, counted from the moment the worker starts it. A slow answer inside that limit comes back, and the worker keeps the queue. A call with no answer at the limit is stuck. Its caller gets an error at that moment, and a fresh worker takes the queue.

Code: `src/exchange/ccxt_connector.py, in SYNC_CALL_TIMEOUT_SEC`; `src/exchange/ccxt_connector.py, in SyncWorker.stuck_call`

Each call that waited behind the stuck one moves to the fresh worker. The first line's calls move first, and each line keeps its order. Each call goes to the venue once.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector._replace_stuck_worker`

An order or a cancel still goes only inside its own 25 seconds, and one that waited longer is never sent. A stuck order is not sent again. A stuck read is tried again by its caller, up to three tries in all.

Code: `src/exchange/ccxt_connector.py, in SyncCall.missed_turn`; `src/exchange/ccxt_connector.py, in _with_retry`

### The markets the shared price read asks for

One read refills the stored prices of an exchange. It starts at each 5-second mark of the UTC clock, once for each exchange the fleet uses. Every bot on that exchange then checks against its answer.

Code: `src/trading/bot_container.py, in BotManager._refresh_exchange`; `src/exchange/fleet_clock.py, in BLOCK_S`

The read asks for each market whose price the store keeps. Each row that comes back refills its own market. A market the answer leaves out keeps its last price, and its bot asks for that price on its own. Behind slow answers the read starts later, as [the pace of the shared reads](#the-pace-of-the-shared-reads) says.

Code: `src/exchange/data_pool.py, in MarketDataPool.refresh_all_tickers`; `src/exchange/data_pool.py, in MarketDataPool._fill_ticker_entries`

Coinbase, Binance and Bitfinex take the markets by name, in one request, in the form each one's ticker page documents. Coinbase names the parameter once for each market. Binance sends one list of 100 markets at most. Bitfinex sends one list joined by commas.

Code: `src/exchange/ccxt_connector.py, in NAMED_TICKERS`

A market goes by the id in the market list the connector loaded. On Coinbase, a market that list does not hold goes by its two codes. Coinbase answers the ids it lists and leaves out the rest, so a market it does not list costs no other market its price.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector._ticker_ids`; `src/exchange/ccxt_connector.py, in NamedTickers.unloaded_id`

Binance and Bitfinex are asked only for markets their loaded list holds. A contract is never named, and its price comes from its own bot's read.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector._ticker_ids`

The read asks for every market instead, in one request, in four cases.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector._named_ticker_params`

| Case | Code |
|---|---|
| The exchange's ticker page documents no read of several markets. | `src/exchange/ccxt_connector.py, in CCXTConnector._named_ticker_params` |
| The read names more markets than the page allows, or its address is longer than 8,000 characters. | `src/exchange/ccxt_connector.py, in NamedTickers.fits` |
| 15 minutes have passed since the last read of every market, and no such read is on its way. | `src/exchange/ccxt_connector.py, in CCXTConnector._every_ticker_due` |
| The exchange refused a read by name, or answered it with no row. | `src/exchange/ccxt_connector.py, in EVERY_TICKER_DUE` |

The 24-hour volume of a market with no stored price comes from a read of every market. One price answer on Coinbase carries no volume. So the connector gives the volume its last read of every market recorded for that market. Before any such read, it gives the one in the loaded market list.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector._quote_volume_for`

The Extractor ranks its watch list by that volume. The Market Inspector always asks for every market.

Code: `src/trading/extractor_bot.py, in ExtractorBot._refresh_watch_list`; `src/exchange/market_inspector_fetcher.py, in fetch_quote_volumes`

### The moment each price carries

Each price carries the moment the venue answered it. The worker marks that moment when the call comes back. So a price that waits for the program grows older while it waits. Each row of a shared answer carries the moment of that answer.

Code: `src/exchange/ccxt_connector.py, in answered_at`; `src/exchange/ccxt_connector.py, in stamped_rows`

A stored price takes an answer and its moment together. An answer older than the one it holds changes nothing. A price served after a refused call carries the moment of the answer it came from, so it never reads as new.

Code: `src/exchange/data_pool.py, in TickerEntry.take`

The dollar rate of a quote keeps its moment the same way. The bot reads the rate again once it is over 5 seconds old. An order reads both ages against one limit, as [An order and the age of its price](../06-trading-tab.md#an-order-and-the-age-of-its-price) says.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._refresh_quote_to_usd`

### The pace of the shared reads

Each exchange the fleet uses has its own loop, so a slow exchange does not slow another. Each loop starts its read at the next 5-second mark of the UTC clock.

Code: `src/trading/bot_container.py, in BotManager._refresh_exchange`

Behind slow answers, the loop rests at least half as long as the read held the worker. Then it skips to the next 5-second mark after that rest. The account read rides inside the price read only for a cause, as [The calls behind the API load pill](../06-trading-tab.md#the-calls-behind-the-api-load-pill) names.

Code: `src/exchange/data_pool.py, in TURN_PER_HELD_SECOND`; `src/exchange/data_pool.py, in SharedReads.period_s`

That time is counted on the worker. A pause of the program does not add to it, and neither does the wait in the queue. A stored price older than its age limit leaves the [Current Position Value](../06-trading-tab.md#the-bot-tables) cell blank, and [no order starts on it](../06-trading-tab.md#an-order-and-the-age-of-its-price).

Code: `src/exchange/data_pool.py, in held_seconds`; `src/core/price_age.py, in DEFAULT_PRICE_AGE_LIMIT_S`

A throttled answer doubles the time between two reads, from 5 seconds to 10 and then 20. A read with no answer does the same, and each good answer halves it again.

Code: `src/exchange/data_pool.py, in SharedReads.note_failed`; `src/exchange/data_pool.py, in SharedReads.note_good`

The 20 is the age limit of a price, and no setting moves it.

Code: `src/exchange/data_pool.py, in longest_period_s`; `src/core/price_age.py, in DEFAULT_PRICE_AGE_LIMIT_S`

Where a throttled answer names a wait, the loop keeps that wait, up to 300 seconds. After a read with no answer, the loop rests 20 seconds at most.

Code: `src/exchange/data_pool.py, in stated_wait_seconds`; `src/exchange/data_pool.py, in SharedReads.rest_s`

A shared read is sent once, and the next read is the next try. After the first good answers, the loop is back at one read each 5 seconds, with no restart and no press.

Code: `src/exchange/data_pool.py, in SharedReads.note_good`

The API load pill on the [status bar](../06-trading-tab.md#the-menu-row-and-the-status-bar) says when the platform waits. While reads start more than 5 seconds apart, the pill reads "waits: reads every" and that time.

Code: `src/gui/main_tabs/main_window_surface.py, in API_PILL_WAITS_FORMAT`; `src/exchange/data_pool.py, in SharedReads.pace_s`

The time runs from the start of the last read to the start of the next. Where a read on its way has run longer, the pill shows that instead. The words leave once one read follows the last by 5 seconds again.

Code: `src/exchange/data_pool.py, in SharedReads.pace_s`

### What a bot does while a shared read is late

Outside an order's step, a bot whose stored price or balance has passed its lifetime asks the venue nothing. It waits while a shared read is on its way or due.

Code: `src/exchange/data_pool.py, in SharedReads.awaited`

While the venue throttles or gives no answer, the bot waits for the next shared read. It looks again at each step of the program, and takes the new figure from the store. The wait ends after 60 seconds. Then the bot asks alone, or its read ends in an error and the next check tries again.

Code: `src/exchange/data_pool.py, in MarketDataPool._turn_to_ask`; `src/exchange/data_pool.py, in SHARED_WAIT_SECONDS`

A stored price inside its lifetime waits for the next shared read too, outside an order's step. It waits once it is older than 5 seconds, and older than the two newest answers together plus a tenth of a second.

Code: `src/exchange/data_pool.py, in SharedReads.replaces`; `src/trading/bot_container.py, in REFRESH_MIN_SLEEP_S`

A stored balance never waits this way. Its answer stands until one of the platform's own orders ends it.

Code: `src/exchange/data_pool.py, in SharedReads.replaces`

A bot asks the venue alone where no shared read serves it.

Code: `src/exchange/data_pool.py, in MarketDataPool.get_or_fetch_ticker`

| Where no shared read serves | Code |
|---|---|
| A new market, between two shared reads. | `src/exchange/data_pool.py, in MarketDataPool.get_or_fetch_ticker` |
| A market the shared answer leaves out. | `src/exchange/data_pool.py, in MarketDataPool._fill_ticker_entries` |
| A balance that a fill has just ended. | `src/exchange/data_pool.py, in BalanceEntry` |
| A shared read the venue refuses. | `src/exchange/data_pool.py, in SharedReads.left_alone` |
| Shared prices lost while the venue answers other calls. | `src/exchange/data_pool.py, in SharedReads.left_alone` |
| An exchange with no such loop. | `src/exchange/data_pool.py, in SharedReads.awaited` |

Outside an order's step, each market's price goes out alone one read at a time, and each exchange's account one read at a time. A slow price of one market holds back no other market's price.

Code: `src/exchange/data_pool.py, in MarketDataPool._price_turn`; `src/exchange/data_pool.py, in ReadTurn`

Each read asked alone waits for two free places in the queue, so the last place stays for a shared read.

Code: `src/exchange/data_pool.py, in MarketDataPool._ask_alone`; `src/exchange/data_pool.py, in SPARE_PLACES`

A candle read also waits for two free places, 60 seconds at most, and then asks. A shared read waits for one free place.

Code: `src/exchange/data_pool.py, in MarketDataPool._await_place`

A step of an order waits for none of this. It takes a stored price or balance inside its lifetime, or it asks the venue at once. The worker starts that read ahead of every read outside a step.

Code: `src/exchange/data_pool.py, in MarketDataPool._turn_to_ask`

### When the venue answers at its normal speed again

After a slow spell, a throttled spell or a stuck call, the platform comes back to its normal pace by itself. It needs no restart, no press in Settings and no new connection. Each part comes back in its own time, counted from the first answer at normal speed.

Code: `src/exchange/data_pool.py, in SharedReads.note_good`

| Part | How it comes back | Code |
|---|---|---|
| The call that runs | It ends at its answer or at its own 25 seconds. The calls behind it follow at normal speed, so within 28 seconds the queue is back at its normal depth and refuses no call. | `src/exchange/ccxt_connector.py, in SyncWorker.stuck_call` |
| The rest between shared reads | Each good answer takes back one doubling. The loop is back at one read each 5 seconds, on the 5-second marks of the UTC clock. | `src/exchange/data_pool.py, in SharedReads.note_good` |
| Each bot's stored price and balance | The first shared reads write them again: within 51 seconds after a slow spell or a stuck call, and within 21 seconds after a throttled spell. | `src/trading/bot_container.py, in BotManager._refresh_exchange` |
| A bot that cooled down after five errors in a row | It ticks again after its 60 seconds, and that tick reads the new store. | `src/trading/bot_container.py, in BotContainer.COOLDOWN_SECONDS` |
| Candle reads held by a refusal of every market | The first candle answer ends each market's wait. Each bot whose read it held reads again at the next 5-second mark, as [The candles a phantom reads](#the-candles-a-phantom-reads) sets out. | `src/exchange/data_pool.py, in MarketDataPool._candle_wait` |

Two figures keep what the spell left, and hold no call back. The count of refused calls on the status bar is a total since the start, so it stops rising and does not fall. The deepest the queue has been is a peak since the start.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector._call_sync_timed`; `src/exchange/ccxt_connector.py, in CCXTConnector.sync_queue_load`

### The candles a phantom reads

A phantom reads its candles the way its bot reads its own, and so do the detonation check and each pair an Extractor reads. Each asks the store for the newest 300 candles of one market on one timeframe.

Code: `src/trading/bot_container.py, in BotContainer._get_ohlcv`; `src/exchange/data_pool.py, in MarketDataPool.get_or_fetch_ohlcv`

The store keeps one set for each exchange, market and timeframe, for one candle of that timeframe. While the set is that young, the store answers from it and asks the venue nothing. Once it is older, the first reader asks the venue once, and each other reader of that market and timeframe takes the new set.

Code: `src/exchange/data_pool.py, in MarketDataPool.get_or_fetch_ohlcv`; `src/exchange/data_pool.py, in CacheEntry`

After a stop, a read also asks the venue for the candles its chart's Z-Score has not judged. It asks from a free place in the venue's queue, and the store keeps none of those candles.

Code: `src/exchange/data_pool.py, in MarketDataPool.get_ohlcv_since`

A venue that refuses a candle read opens a wait on that market's set. A market whose reads fail while the venue answers other markets asks again after 30 seconds. Its wait doubles, up to 300 seconds, while it keeps failing.

Code: `src/exchange/data_pool.py, in MarketDataPool._candle_wait`; `src/exchange/data_pool.py, in OWN_WAIT_FORMAT`

While every market's candle reads on a venue fail, one read tests the venue each 30 seconds, and its first answer ends every market's wait. Each wait names the venue, its error, since when and the next read. The voting panel and the data pool line show those words.

Code: `src/exchange/data_pool.py, in VENUE_TEST_S`; `src/exchange/data_pool.py, in VENUE_WAIT_FORMAT`

A set that no bot registered leaves the store once no reader has read it for one of its candles. So a chart that moves to another market leaves no set behind to age forever.

Code: `src/exchange/data_pool.py, in MarketDataPool._drop_unread_candles`; `src/exchange/data_pool.py, in UNREAD_PERIODS`

A phantom reads once a minute, at each minute mark of the UTC clock. So its reading changes at most once a candle of its timeframe, as the bot's own reading does. It reads through the bot's present connection, and follows the bot when that connection is replaced.

Code: `src/trading/phantom_balance.py, in PhantomBot._run_loop`; `src/trading/bot_container.py, in BotContainer._get_ohlcv`

The Charts page reads its exchange candles from the same store. It closes the forming candle at the store's shared price.

Code: `src/exchange/chart_data.py, in ChartDataFetcher._fetch_exchange`

The Market Inspector, the Stone Tablets fetcher and the Simulator read candles from the venue on their own. Each needs what the store's set does not hold: a scan's own count of candles, or history from a stated start.

Code: `src/exchange/market_inspector_fetcher.py, in _read_pairs`; `src/trading/stone_tablets/fetcher.py, in CandleAdapter.fetch_chunk`; `src/simulator/read_only_connector.py, in VenueCandles.get_ohlcv`

### The pairs the pairs scout asks for

The window asks the pairs scout on each tick, as [the venue reads a window tick starts](console.md#the-venue-reads-a-window-tick-starts) says. While a reading is on its way, a new ask starts no second one. A new ask waits up to 2 seconds for the readings it starts.

Code: `src/exchange/market_pairs_scout.py, in MarketPairsScout.refresh_from_connectors`; `src/exchange/market_pairs_scout.py, in REFRESH_WAIT_S`

The scout keeps one book of pairs for each exchange. The two Target columns of the bot table and the two Target rows of the Detail window ask it for one base at a time. It keeps each ask for 15 minutes. The Market Inspector's proposals read every book whole.

Code: `src/exchange/market_pairs_scout.py, in MarketPairsScout._note_ask`; `src/exchange/market_pairs_scout.py, in MarketPairsScout._pairs_asked`

On Coinbase, Binance and Bitfinex a reading asks by name. It names each base a row asked for in four quotes: the dollar, its stablecoin and the two coins of the Target columns.

Code: `src/exchange/market_pairs_scout.py, in MarketPairsScout._pairs_asked`; `src/exchange/market_pairs_scout.py, in READER_QUOTES`

One call names 200 pairs at most, and 100 on Binance. A pair Coinbase does not list costs no other pair its price. Binance and Bitfinex are asked only for pairs their loaded list holds. A pair the answer leaves out leaves the book.

Code: `src/exchange/market_pairs_scout.py, in pairs_per_call`; `src/exchange/market_pairs_scout.py, in MarketPairsScout._land`

An exchange that takes no names gets one call for every market. It gets no call where a read of every market landed in the last 10 seconds, or is on its way.

Code: `src/exchange/market_pairs_scout.py, in takes_names`; `src/exchange/market_pairs_scout.py, in MarketPairsScout._at_rest`

A reading by name does not reset the 15 minutes of the shared price read. The first read by name after them asks for every market, and only one such read is on its way at a time.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector._every_ticker_due`

The connector keeps its last answer that held every market, and the scout takes that answer into its book. So a proposal reads a figure up to 15 minutes old for a market that no row asks for.

Code: `src/exchange/market_pairs_scout.py, in MarketPairsScout._take_every_ticker`

Each call waits for a free place in the queue, 20 seconds at most. With no free place the book stays as it is, and the window's next ask starts again.

Code: `src/exchange/market_pairs_scout.py, in MarketPairsScout._free_place`

After a reading, the exchange rests 10 seconds, or twice as long as its answers took where that is longer. After a failed reading it rests 20 seconds or more. One call earns a rest of 50 seconds at most.

Code: `src/exchange/market_pairs_scout.py, in MarketPairsScout._read`; `src/exchange/market_pairs_scout.py, in REST_PER_ANSWER`

So the scout holds one exchange's worker a third of the time at most. A book stays under 20 seconds old while one reading's answers take 6 seconds or less, and it grows older behind slower ones.

Code: `src/exchange/market_pairs_scout.py, in REST_PER_ANSWER`

Each exchange has a reading of its own. No second one starts beside it, and no exchange waits for another. A screen that stops waiting does not end a reading.

Code: `src/exchange/market_pairs_scout.py, in MarketPairsScout.refresh_from_connectors`

A scout at rest has not stopped. A scout that stops hands its books, its asks and the reading on its way to its replacement.

Code: `src/exchange/market_pairs_scout.py, in MarketPairsScout.hold_books`; `src/exchange/market_pairs_scout.py, in _scout_has_stopped`

## Where the trade record is kept

The platform keeps one trade record, one file for each market. The files sit in the history folder under the trade folder of the log folder. Each venue read of fills adds the fills a file lacks. Each verified fill a bot books adds its piece as it happens.

Code: `src/exchange/history_store.py, in HistoryStore`; `src/core/log_paths.py, in get_history_store_dir`; `src/trading/bot_container.py, in BotContainer._store_piece`

Every launch reads the same files, a new build among them.

Code: `src/exchange/history_store.py, in get_store`

A fill line holds the venue's fill id and order id, the exchange, the market and the side. It also holds the units, the price, the fee and its currency, and the time.

Code: `src/exchange/history_store.py, in FILL_FIELDS`

A piece line holds the bot, the venue order id, the exchange, the market and the side. It also holds the units, the price, the fee in dollars, the time and the units its order had filled.

Code: `src/exchange/history_store.py, in PIECE_FIELDS`; `src/exchange/history_store.py, in HistoryStore.record_piece`

A piece line written at a fill also holds the facts of the tick that placed its order. The bot reads them when the venue answers the order. An order that stays open keeps them on its resting record. So a piece booked at a later tick, or after a restart, holds the facts of the tick that placed it.

Code: `src/trading/bot_container.py, in BotContainer._hold_order_facts`; `src/trading/bot_container.py, in BotContainer._fill_facts`

The facts hold the gate row's fields under the gate row's own names. These are the armed flags, blockers and records of the scrum and fold chains, and each indicator's vote, confidence and weight. They are also the compounding snapshot, with the grown Target Balance and the anchor, the tranche totals, the slippage guard, the sector and the tick. Then come the bot's saved settings, its open Fold Tranches and Stack Tranches, its wire credits, the build and the moment the bot read them.

Code: `src/exchange/history_store.py, in GATE_ROW_FACT_FIELDS`; `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._tick_facts`

The facts also hold the voting panel of the tick that placed the order, in the form the voting log keeps at a fill. It holds the counts, the net score and the confidence of the bot's last indicator vote, and each indicator's own vote. One method reads the panel for both, so the two hold the same form. A bot with no vote yet holds an empty panel.

Code: `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._voting_panel`; `src/exchange/history_store.py, in VOTING_PANEL_KEY`

```python
FACTS_KEY = "facts"

SOURCE_KEY = "source"
READ_AT_KEY = "read_at"
BUILD_KEY = "build"
SETTINGS_KEY = "settings"

PLACEMENT_SOURCE = "placement"
GATE_ROW_SOURCE = "gate_row"

SAVED_STATE_FACT_KEYS = (
    "fold_tranches",
    "stack_tranches",
    "pending_wire_credits",
    "pending_wire_ledger",
)

VOTING_PANEL_KEY = "voting_panel"
```

The saved settings in the facts are the bot's A, as [A bot's settings A, B and C](#a-bots-settings-a-b-and-c) says. They hold every field of its configuration and its phantom values.

Code: `src/trading/bot_container.py, in BotContainer._placement_facts`; `src/trading/container/fleet_changes.py, in flat_settings`

An Extractor bot runs no gate chain, so its piece line holds its settings, the build and the moment. A piece of an order sent before this build holds no facts. A reader that builds each piece from its named fields reads a line with the facts as it reads one without. Two readers read the facts themselves: the History tab, for the Gates and Voting cells of each row, and the Simulator's YTD snapshot.

Code: `src/trading/bot_container.py, in BotContainer._placement_facts`; `src/exchange/history_store.py, in piece_row`; `src/exchange/history_store.py, in history_readings`; `src/simulator/ytd_snapshot.py, in fill_values`

The first launch of a build that writes the facts copies, once, the facts of each gate row written at a fill onto the stored piece of that fill. It runs before any bot starts. A file in the history folder then marks it done, so it never runs again.

Code: `main.py, in main`; `src/trading/gate_row_facts.py, in write_once`

A gate row names no order, so the order log joins the two. One booking writes the gate row, then the order's FILLED step, then the piece line, within 2 seconds. The copy is made only where the order's FILLED step follows its ANSWERED step, with nothing of that bot between them but the order's OPEN step. So the gate row comes from the tick that placed the order, and a piece booked after its order stood open takes nothing.

Code: `src/trading/gate_row_facts.py, in booked_rows`; `src/trading/gate_row_facts.py, in sent_in_call`

A gate row holds no settings, tranche records, wire credits or build. So a copied piece holds the gate row's fields, its moment and the source gate_row. The copy adds the facts to a line that holds none and keeps every other field. Where the new line, less the facts, would read differently, the old line stays.

Code: `src/exchange/history_store.py, in line_with_facts`; `src/exchange/history_store.py, in HistoryStore.add_piece_facts`

The first launch of a build that names the bot behind older fills writes, once, a piece line for each stored fill whose order the records tie to one bot. It runs after the copy of gate facts and before any bot starts. A file in the history folder then marks it done, so it never runs again.

Code: `main.py, in main`; `src/trading/older_fill_bots.py, in write_once`

Two kinds of record name a bot at a fill. A gate row written at a fill names the bot, the exchange, the market, the side and the moment. A profit and loss row names the bot, the market, the side, the units and the moment, where SCRUM is a sale and FOLD is a buy. The step reads every gate log, the archived set among them, and every daily profit and loss file.

Code: `src/trading/older_fill_bots.py, in gate_records`; `src/trading/older_fill_bots.py, in pnl_records`; `src/core/log_paths.py, in pnl_day_files`

A record ties an order when the two share the market and the side, and the exchange where the record names one. The record's moment lies from 2 seconds before the order's first fill to 2 seconds after its last. A profit and loss row's units equal the order's units; a gate row holds no units, so it ties by the rest. No other stored order meets these, so a record that meets them for two orders ties neither.

Code: `src/trading/older_fill_bots.py, in meets`; `src/trading/older_fill_bots.py, in matched`; `src/trading/older_fill_bots.py, in tied_bots`

An order with no piece line is named for a bot when every record that ties it names that one bot. Where two records tie it to two bots, it stays unnamed. So does an order with no venue order id, and each order that no record ties.

Code: `src/trading/older_fill_bots.py, in write_once`

The step's launch line counts the orders that stay unnamed. It also names how many of them History reads as made by no bot, and how many as made by the bot of their market. Both counts come from the one function that gives the Bot column its bot.

Code: `src/trading/older_fill_bots.py, in unnamed_orders`; `src/trading/older_fill_bots.py, in counts_line`

The step appends one piece line for each fill of a named order. The line holds the bot, the order, the fill's units, price, fee in dollars and time, and the units its order had filled by then. It also names the kinds of record that tied it. The step changes no existing line, and a market's file takes no piece for an order that already holds one.

Code: `src/trading/older_fill_bots.py, in named_pieces`; `src/exchange/history_store.py, in HistoryStore.add_named_pieces`

A written piece adds no units, because the order's fills already hold them. Every reader of the trade record reads it as it reads a piece that a bot booked. The market's first piece, which decides which orders read "no bot", stays the first piece that a bot booked.

Code: `src/exchange/history_store.py, in unread_units`; `src/exchange/history_store.py, in market_rows`

```python
NAMED_FROM_KEY = "named_from"

first_piece = min(
    (one["timestamp"] for one in record.pieces if not one[NAMED_FROM_KEY]),
    default=None,
)
```

A read that the venue answered in full is kept in a file beside the market's file, as its span.

Code: `src/exchange/history_store.py, in HistoryStore._join_read`; `src/exchange/history_store.py, in READS_SUFFIX`

A line that cannot be read moves to a file beside it, and every other line loads. That market's whole reads start again, so its next read asks the venue for its whole window.

Code: `src/exchange/history_store.py, in HistoryStore._load`; `src/exchange/history_store.py, in DAMAGED_SUFFIX`

The Simulator reads this record and the gate logs as its YTD data, and writes neither. [The Simulator tab](simulator.md#the-ytd-trade-files) says what it reads from them.

Code: `src/simulator/ytd_trade_source.py, in YtdTradeSource`

The exchange history folder holds an older format, one file for each exchange, market and year. An import kept in the tree, outside the running program, fills it from an exchange's transactions export. Nothing in the running program calls the import, and the Simulator reads none of those files.

Code: `src/core/log_paths.py, in get_exchange_history_dir`; `src/exchange/ytd_trade_store.py, in YtdTrade`; `unreached/exchange/ytd_csv_import.py, in import_ytd_csv`

### How many fills the record holds

One function counts the fills in this record. Each count of fills that the platform, the Simulator and the manual build show comes from it.

Code: `src/exchange/history_store.py, in fill_count`

A fill is one row of the record: a venue fill, or the part of a booked piece that no venue fill of its order holds yet. The function counts the rows whose time is in a span. When the caller gives no start, the span starts where the record opens, at 00:00 UTC on 12 April 2026, and runs across years. A row with no time falls in no span. The function keeps no count, so each figure is counted again each time it is read.

Code: `src/exchange/history_store.py, in market_rows`; `src/exchange/history_store.py, in RECORD_START_S`

```python
RECORD_START_S = datetime(2026, 4, 12, tzinfo=timezone.utc).timestamp()


def fill_count(
    rows: Iterable[dict], start_s: float = RECORD_START_S, end_s: float = math.inf
) -> int:
    begin = float(start_s)
    stamps = (finite(row.get(TIMESTAMP_KEY)) for row in rows)
    return sum(1 for at in stamps if at is not None and begin <= at < end_s)
```

The table gives each figure and the span it counts.

| Figure | Span | Code |
| --- | --- | --- |
| A bot's Trades / Fills | The bot's market, from the History start date | `src/exchange/history_store.py, in HistoryStore.counts` |
| TOTAL TRADES / FILLS, and the bot rows of the Exchanges window | From the History start date | `src/exchange/history_store.py, in line_counts` |
| TRADES / FILLS PER DAY | From 00:00 today on this computer's clock | `src/exchange/history_store.py, in line_counts` |
| The fills of one order in the Exchanges window | That order, from the History start date | `src/gui/main_tabs/venue_tree_surface.py, in order_cells` |
| History's summary line and page counter | The From and To dates and the filters | `src/exchange/history_read_contract.py, in summary_text`; `src/exchange/history_read_contract.py, in page_label` |
| The Validation run's first line | From 12 April 2026 | `src/simulator/ytd_trade_source.py, in YtdTradeSource.named_span` |
| The Generate From YTD line of the Sim tab | From 12 April 2026 | `src/simulator/ytd_trade_source.py, in YtdTradeSource.recorded_bots` |
| The manual build's history store line | From 12 April 2026 to the minute the build reads the store, before 12 April 2026, and the record's window | `tools/build_product_manual.py, in record_reading` |

### The trading variables log

The trading variables log keeps each change to a value a Live bot trades by. It is one file, trading_variables.log, in the trade folder of the log folder, beside the trade log. Its writer keeps every rotated file and removes none, as it keeps the gate logs.

Code: `src/core/trading_variables.py, in VariablesLog`; `src/core/logging_engine.py, in KEPT_LOGS`

Each line names its kind, the exchange, the bot and its moment.

| Kind | Written | Holds | Code |
| --- | --- | --- | --- |
| launch | once at each launch, before the fleet loads | the build and the Dynamic ReWire group | `main.py, in main` |
| loaded | for each bot the launch loads | the bot's settings A, B and C | `src/trading/container/fleet_changes.py, in FleetChanges.keep_loaded` |
| settings | at each fleet save that finds a bot's settings changed | each changed setting before and after, and the new A, B and C | `src/trading/container/fleet_changes.py, in FleetChanges.keep_bot` |
| ta_weights | at launch and at each save of the TA Weights | the weights the fleet votes with | `src/trading/bot_container.py, in BotManager.set_ta_weights` |
| rewire | at each Dynamic ReWire change | the group as saved | `src/trading/dynamic_rewire.py, in DynamicRewire.update` |
| wires | at the first fleet save after launch, and at each one that finds a change | every Smart Wire and each bot's wire ledger | `src/trading/container/fleet_changes.py, in FleetChanges.keep_wires` |
| ledger | at the first fleet save after launch, and at each one that finds a change | the bot's ledger | `src/trading/container/fleet_changes.py, in ledger_of` |
| run_state | at the first fleet save after launch, at each one that finds a change, and when a bot leaves the fleet | running, paused, stopped, idle or removed | `src/trading/container/fleet_changes.py, in FleetChanges.keep_fleet` |
| balance | at each venue balance answer that moves a figure | the currency and its free, used and total figures | `src/exchange/data_pool.py, in MarketDataPool._write_balance_entry` |
| rules | at each bot's first read of its market's rules in a launch | every rule the venue publishes for that market | `src/trading/bot_container.py, in BotContainer._keep_market_rules` |

The fleet saves every 60 seconds and at each press that saves it. So a settings, ledger or run state line comes within 60 seconds of its change.

Code: `main.py, in main`; `src/trading/container/restore.py, in StateRestoreMixin.save_all_state`

A bot's ledger is the part of its saved state that a fill, a press, a wire credit, a despawn or an audit moves. It holds the grown Target Balance, its anchor, the cycle cap used and the units held. It holds the Fold and Stack Tranches, the wire credits and the hedge reserve. It also holds the Manual Fire target, the breaker latches and the resting orders. A resting order's line leaves out its placement facts, which the fill's piece line keeps. An Extractor's ledger holds its positions without their live prices, its free chunk and its watch list.

Code: `src/trading/container/fleet_changes.py, in LEDGER_KEYS`; `src/trading/container/fleet_changes.py, in extractor_ledger`

A launch writes one launch line and one ta_weights line, and one loaded line and one rules line for each bot. The other lines come only when a value moves.

Each writer runs after the value it keeps is read. A line that cannot be written leaves one warning in the system log, and changes nothing a bot reads.

Code: `src/core/trading_variables.py, in VariablesLog.keep`

### A bot's settings A, B and C

If we maintain an A, B, C setting paradigm with A being current and C being two changes old, this will give you fall backs and reference points.

Each bot's saved record keeps three sets of its settings. A is the current set, B the set before the last change, and C the set two changes old. Each set holds the second it took effect. The settings are every field of the bot's configuration and the phantom values beside them.

Code: `src/trading/container/fleet_changes.py, in SETTINGS_HISTORY_KEY`; `src/trading/bot_container.py, in BotContainer.settings_record`

At each fleet save, the program compares the bot's settings with its A. Where they differ, A becomes B, B becomes C, and the new settings become A, dated with that save. The same save writes a settings line.

Code: `src/trading/container/fleet_changes.py, in FleetChanges.keep_bot`; `src/trading/container/fleet_changes.py, in shifted_history`

A saved bot with no settings history loads with its present settings as A, dated unknown. It has no B or C until its first change. A bot made on the wizard starts with A dated at its creation.

Code: `src/trading/container/fleet_changes.py, in loaded_history`; `src/trading/container/fleet_changes.py, in FleetChanges.keep_loaded`

```python
def shifted_history(history: list, settings: dict, since: float) -> list:
    return [settings_entry(settings, since), *history][:SETTINGS_HELD]
```

### The orders the Exchanges window lists

The Exchanges window reads this record for the orders it lists under each bot. The fills and pieces of one venue order since the [History start date](#the-history-start-date) join into one line.

Code: `src/exchange/history_store.py, in order_lines`; `src/exchange/history_store.py, in HistoryStore.market_orders`

The line shows the side, the units, the average price, the fees and the fills. The order with the newest last fill comes first. The window reads a market's lines again only when a fill or a piece reaches that market.

Code: `src/exchange/history_store.py, in OrderLine`; `src/exchange/history_store.py, in HistoryStore.market_orders`

Each order goes to one bot of its market, on its exchange. A piece line gives the order to the bot that booked it. An order with no piece, from before the market's first piece, goes to the market's first bot. An order with no piece from after that goes to the exchange's Other orders row. So does an order booked by a bot that no longer trades that market. A piece written at launch for an older fill gives its order to the bot it names, and is not the market's first piece.

Code: `src/exchange/history_store.py, in market_rows`; `src/exchange/history_store.py, in row_holder`

The window takes each order's bot from the one function the Bot column reads, with the market's first bot as the bot of its market. An order whose bot is not one of the market's bots goes to Other orders.

Code: `src/exchange/history_store.py, in order_bot`; `src/exchange/history_store.py, in row_holder`

```python
def order_bot(row: dict, market_bot: str) -> str:
    if row.get(NO_BOT_KEY):
        return OTHER_HOLDER
    return str(row.get(BOT_KEY) or market_bot)


def row_holder(row: dict, bots: tuple) -> str:
    held = order_bot(row, str(bots[0]) if bots else OTHER_HOLDER)
    return held if held in tuple(str(bot) for bot in bots) else OTHER_HOLDER
```

The counters panel counts its trades and fills from the same lines. So the bot rows and the Other orders row add up to the panel. Each line keeps its rows, and the one fill count counts them.

Code: `src/exchange/history_store.py, in line_counts`; `src/exchange/history_store.py, in fill_count`

### The platform's own line for each fill

The platform also keeps its own record. Every fill a bot books writes one line to the trade log in the log folder. A fill that settles in several pieces writes one line for each piece, and the pieces of one order carry the same order id.

Code: `src/core/emit_contracts.py, in SettledFill`; `src/core/log_paths.py, in get_trade_dir`

Each line names the venue order the piece settled. It also names the event id of each tranche the fill spent and of each tranche it opened.

Code: `src/core/emit_contracts.py, in SettledFill`

A scrum, a manual sale and a DIST sale open Fold Tranches. A buy on a Stack Mode bot opens Stack Tranches. A Manual Fire, a detonation, a self-destruct and a stack sale spend tranches.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_scrum_fill`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_dist_fill`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_entry_fill`

A fold's line names the event ids of the Fold Tranches it pays, as [How a fold pays Fold Tranches](../05-novel-concepts.md#how-a-fold-pays-fold-tranches) states. A scrum's line names the event ids of the Internal-mode Stack Tranches it spends.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_calibrating_fill`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_scrum_fill`

A line without these fields still loads. The reader needs only the base fields, and checks the type of each other field where a line holds one.

Code: `src/trading/live_log_reader.py, in _validate_trade_entry`

### The figures of a target increase

A fold that runs the growth step writes its figures on the line of the fill that caused it. The figures are the units bought, the units at scrum, the fill price, the fee percent and the wire share. Then come the gain, the quote rate, the surplus, the surplus past the Cap Room, the cycle cap and the cap already used. Last come the cap room, the growth applied, the surplus held past the Cap Room and the new target.

Code: `src/core/emit_contracts.py, in TargetGrowth`; `src/trading/scrumming_bot.py, in ScrummingBot._apply_fold_target_growth`

A line written before those two figures carries a pool and a pool after. The Trade Calculator reads the surplus less the cap room, never below 0, as the surplus past the Cap Room, and the pool after as the surplus held past the Cap Room.

Code: `src/trading/trade_calculator.py, in current_growth_fields`

The wire share is the one a Manual Fire reads, and 0 where a fold reads none. The bot log line of the same step names the same order. So a target increase joins the fill that caused it by the order id.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._apply_fold_target_growth`

The engine holds no copy of this arithmetic, and one function is the rule. A surplus that is not a finite number counts as zero. A cap room that is not a finite number counts as used. When the surplus is within one billionth of a dollar, nothing moves.

Code: `src/trading/scrumming/sizing.py, in target_growth_applied`

## The Trade Calculator

A double-click on a History row opens the Trade Calculator for that fill. It works in the Qt build and in the React build. Each double-click opens one new window beside the tab, and the tab itself does not change.

Code: `src/gui/history_tab.py, in HistoryTab._open_trade_calculator`; `src/gui/trade_calculator_dialog.py, in TradeCalculatorDialog`

In the Qt build, the table sends the row's place on the page. In the React build, the page sends the row's place and its trade id. Both open the same window.

Code: `src/gui/history_qt_table.py, in HistoryQtTable`; `src/gui/web/history_tab.js, in onRowOpen`; `src/gui/react_history_tab.py, in HistoryReactTab.run_action`

### The steps the window lays out

The window names the fill on its first line. Under it is one table, and each row of that table is one step.

Code: `src/trading/trade_calculator.py, in Step`

| Column | What it holds | Code |
|---|---|---|
| Step | The figure the row names. | `src/trading/trade_calculator.py, in Step` |
| Engine function | The function the engine trades with. | `src/trading/trade_calculator.py, in Step` |
| Inputs | The figures that function reads. | `src/trading/trade_calculator.py, in Step` |
| Computed | The figure the window gets when it calls that function. | `src/trading/trade_calculator.py, in Step` |
| Recorded | The figure the trade record holds. | `src/trading/trade_calculator.py, in Step` |
| Check | "equal" in green, or "differs" in red. | `src/trading/trade_calculator.py, in Step.check` |

A check reads "equal" when the two figures agree to one part in a billion, or to 0.000000001. A step that holds only one of the two figures has no check.

Code: `src/trading/trade_calculator.py, in Step.check`

The table has four parts, in this order.

Code: `src/trading/trade_calculator.py, in calculation_steps`

| Part | What it shows | Code |
|---|---|---|
| The fill | The venue's own figures for the row. | `src/trading/trade_calculator.py, in SECTION_FILL` |
| The platform's record | The trade log lines of the fill, and the tranches each line spent and opened. | `src/trading/trade_calculator.py, in SECTION_RECORD` |
| The arithmetic | One part for each line, with each step of that line. | `src/trading/trade_calculator.py, in SECTION_LINE` |
| The pair | The opposing order, and the pair's accumulation and profit. | `src/trading/trade_calculator.py, in SECTION_PAIR` |

### How the window finds the platform's record

The window reads the trade log and its numbered copies in the log folder. Each line there is the platform's own record of one fill, as [the platform's own line for each fill](#the-platforms-own-line-for-each-fill) says.

Code: `src/trading/trade_calculator.py, in trade_log_files`

The window reads in steps of about 8 milliseconds on the window's own thread, so the screen keeps answering while it reads.

Code: `src/gui/history_tab.py, in JOIN_STEP_S`; `src/trading/trade_calculator.py, in calculation_steps`

The window first takes the lines that name the fill's venue order. Where the fill or a line names no order, it takes the lines that match the fill's exchange, market, side, units and price. Those lines must be written within 60 seconds of the fill.

Code: `src/trading/trade_calculator.py, in matches_figures`; `src/exchange/history_helpers.py, in JOIN_TOLERANCE_SECONDS`

A History row takes its venue order from the venue's own fill. A crypto venue names it as the order. A broker names it as its client order id where it holds one. A broker that publishes no order id leaves it empty.

Code: `src/exchange/history_helpers.py, in venue_order_id`; `src/exchange/history_helpers.py, in ORDER_ID_KEYS`

### How the pair is found

The pairing rule lives in one module. The Trade Calculator calls it, and so does the build of this manual's evidence charts. Neither holds a copy.

Code: `src/trading/order_pairing.py, in pair_fill`; `src/trading/order_pairing.py, in order_pair`

The window tries three ways, in this order.

Code: `src/trading/order_pairing.py, in pair_fill`

| Way | What it does | Code |
|---|---|---|
| By event ids | A line pairs with the fill when it spent a tranche the fill opened, or opened a tranche the fill spent. | `src/trading/order_pairing.py, in pair_fill` |
| By order time at the MOTD | The window joins the History rows of the fill's market into orders. It pairs them as [Pairs by order time and MOTD](../10-live-trade-history.md#pairs-by-order-time-and-motd) sets out. | `src/trading/order_pairing.py, in order_pair` |
| No pair | The window gives the reason, once for the order as the earlier order and once as the later order. | `src/trading/order_pairing.py, in unpaired_causes` |

The MOTD is the distance of the running bot that trades the market on the fill's own exchange. Where no running bot trades it there, the window uses the 5% default.

Code: `src/trading/trade_calculator.py, in MOTD_OF_BOT`; `src/trading/trade_calculator.py, in MOTD_DEFAULT`

### The pair's accumulation and profit

The accumulation is in coins: the units the pair bought less the units it sold. The profit is in dollars: the sale's money after its fee, less the cost to buy back the units sold. That cost uses the pair's buy price and the buy fee.

Code: `src/trading/order_pairing.py, in pair_figures`; `src/trading/scrumming/sizing.py, in sale_surplus_usd`

The profit is never below zero, as the engine's Surplus is never below zero.

Code: `src/trading/scrumming/sizing.py, in sale_surplus_usd`

### The functions the engine and the window share

The window calls the functions the engine trades with, and it holds no copy of their arithmetic.

Code: `src/trading/trade_calculator.py, in calculation_steps`

| Step | Code |
|---|---|
| Units at the price | `src/trading/scrumming/sizing.py, in priced_usd` |
| Fee the venue charged | `src/trading/scrumming/execution.py, in venue_fee_pct` |
| Proceeds after the fee | `src/trading/scrumming/sizing.py, in sale_proceeds_usd` |
| Gain of a fold | `src/trading/scrumming/sizing.py, in fold_gain_usd` |
| Surplus of a fold | `src/trading/scrumming/sizing.py, in growth_surplus_usd` |
| Cap room | `src/trading/scrumming/sizing.py, in fold_cap_remaining_usd` |
| Growth applied and surplus past the Cap Room | `src/trading/scrumming/sizing.py, in target_growth_applied` |
| Wire share | `src/trading/scrumming/sizing.py, in routed_share_pct` |
| Price that re-zeroes its units | `src/trading/scrumming/sizing.py, in rezero_price` |
| Dollars that re-zero its units | `src/trading/scrumming/sizing.py, in restore_cost_usd` |
| Profit of a Scrum | `src/trading/scrumming/sizing.py, in sale_profit_usd` |
| Profit of a pair | `src/trading/scrumming/sizing.py, in sale_surplus_usd` |

Four kinds of buy pay Fold Tranches. They are a fold from the tick, a Manual Fire buy, a Manual Tranche Fire and an earlier order the venue sends back. Each grows the target by the share of its Surplus that the Fold Tranches below the venue VWAP hold.

Code: `src/trading/scrumming/sizing.py, in SURPLUS_GROWTH_SOURCES`

The line does not hold those tranches' dollars. So the window shows the recorded gain, and names `tranche_surplus_usd` in the Engine function column.

Code: `src/trading/trade_calculator.py, in fold_steps`

The window works the gain out again only for a fold line recorded under the source "auto". No fold records that source.

Code: `src/trading/trade_calculator.py, in CHAIN_FOLD_SOURCE`; `src/trading/scrumming/sizing.py, in ARMED_FOLD_SOURCE`

### What the window cannot recompute

The window shows four figures as recorded and does not work them out again.

Code: `src/trading/trade_calculator.py, in fold_steps`

| Figure | Why | Code |
|---|---|---|
| The new target | The record holds the target after the growth, not before it, so the window shows the recorded figure alone. | `src/trading/trade_calculator.py, in fold_steps` |
| The gain of a fold that pays Fold Tranches | The section above sets it out. The window shows the recorded gain and names its source. | `src/trading/trade_calculator.py, in OTHER_SOURCE_GAIN` |
| The surplus of a Scrum where no running bot trades the market | The surplus needs that bot's distance. | `src/trading/trade_calculator.py, in NO_BOT` |
| A line that holds no order or tranche fields | The window finds it by its figures and pairs it by order time. | `src/trading/trade_calculator.py, in matches_figures` |

## Filtering, paging, export

Each control around the table runs one step of the tab.

Code: `src/gui/history_tab.py, in HistoryTab._build_ui`

| Control | What it does | Code |
|---|---|---|
| Exchange, Symbol and Side | Exchange and Symbol list the values in the trades loaded. Side always offers BUY and SELL. | `src/gui/history_tab.py, in HistoryTab._populate_filter_options` |
| Apply | Narrows or widens the trades shown to the filters. | `src/gui/history_tab.py, in HistoryTab._apply_filters` |
| Reset | Puts the five filters back where the tab opened. | `src/gui/history_tab.py, in HistoryTab._reset_filters` |
| To | A To date you leave alone follows the clock, so a fill booked this second stays inside it. A To date you set stays where you put it. | `src/gui/history_tab.py, in HistoryTab._to_bound_ts`; `src/gui/history_tab.py, in HistoryTab._remember_to_bound` |
| Prev and Next | Step one page back or forward, 100 trades to a page. | `src/gui/history_tab.py, in HistoryTab._prev_page`; `src/gui/history_tab.py, in HistoryTab._next_page`; `src/exchange/history_read_contract.py, in PAGE_SIZE` |
| Export CSV | Writes the trades the filters keep to a file you name. | `src/gui/history_tab.py, in HistoryTab._export_csv` |

Export CSV writes eleven columns: the time, exchange, market, bot, side, amount, price, cost, fee, fee currency and trade id. It leaves out Grade, Gates and Voting.

Code: `src/exchange/history_read_contract.py, in CSV_HEADER`; `src/exchange/history_read_contract.py, in csv_rows`

The file writes each row's bot by the rule the Bot column draws with. So the file and the table name the same bot.

Code: `src/exchange/history_read_contract.py, in csv_rows`; `src/exchange/history_read_contract.py, in row_bot_label`

With no trade to write, a box says so and no file is written. After a write, a box names the file and the number of rows.

Code: `src/gui/history_tab.py, in HistoryTab._export_csv`

## Where the cell values come from

One function builds the page the table draws: the rows, the page counter and the state of the two page buttons. It reads the logs only for a caller that hands it neither join index. The tab hands it both, so drawing a page reads no file. [When the logs are read](#when-the-logs-are-read) says when the tab reads them.

Code: `src/exchange/history_read_contract.py, in build_page`; `src/exchange/history_read_contract.py, in build_join_indexes`

The table has thirteen columns. Each cell carries a value, its text, its colour and its mouse-over.

Code: `src/exchange/history_read_contract.py, in COLUMNS`; `src/exchange/history_read_contract.py, in HistoryCell`

| Column | What it shows | Code |
|---|---|---|
| Timestamp (UTC) | The time of the fill. | `src/exchange/history_read_contract.py, in COLUMNS` |
| Exchange | The exchange of the fill. | `src/exchange/history_read_contract.py, in COLUMNS` |
| Symbol | The market of the fill. | `src/exchange/history_read_contract.py, in COLUMNS` |
| Bot | The bot that made the order, or "no bot", by the rule set out below this table. | `src/exchange/history_read_contract.py, in row_bot_label` |
| Side | BUY in green, or SELL in red. | `src/exchange/history_read_contract.py, in build_row` |
| Amount | The units, to eight decimal places. | `src/exchange/history_read_contract.py, in COLUMNS` |
| Price | The price, to eight decimal places. | `src/exchange/history_read_contract.py, in COLUMNS` |
| Cost, in US dollars | The amount times the price. It carries a dollar sign whatever the quote currency is. | `src/exchange/history_read_contract.py, in _cost_cell` |
| Fee | The fee and its currency, or a dash where there is none. | `src/exchange/history_read_contract.py, in _fee_cell` |
| Trade ID | The venue's fill id, cut short after 16 characters. | `src/exchange/history_read_contract.py, in _trade_id_cell` |
| Grade | The letter the trade grader gives, as [Trade grading](#trade-grading) says. | `src/exchange/history_read_contract.py, in grade_row` |
| Gates | The gate state at the trade, and its lights, as [Gate analysis](#gate-analysis) says. | `src/exchange/history_helpers.py, in gate_cell_text` |
| Voting | The indicator vote at the trade. | `src/exchange/history_helpers.py, in voting_cell_text` |

The rows are always newest first, and nothing sorts them again.

Code: `src/exchange/history_read_contract.py, in ROW_ORDER`

One function gives each row the bot that made its order. It gives no bot where the History store marks the order as made by no bot. Else it gives the bot that booked the order. Else it gives the first bot that trades the order's market on the order's own exchange.

Code: `src/exchange/history_store.py, in order_bot`; `src/exchange/history_helpers.py, in resolve_bot_id_for_row`

The store marks an order as made by no bot when no bot booked it and it comes after the market's first booked piece. It also marks an order that no bot booked on a market that no bot of the fleet trades. So before a market's first booked piece, an order that no bot booked reads as the bot that trades its market. A piece written at launch for an older fill names its order's bot here too.

Code: `src/exchange/history_store.py, in market_rows`

The Bot column reads "no bot" where the function gives no bot. A bot that trades the same market on another exchange is never named. A named bot shows as its target coin and the last four characters of its id.

Code: `src/exchange/history_read_contract.py, in row_bot_label`

Every surface that shows whether a row has a bot reads the same function. These are the History read line, the Bot column, Export CSV, the Gates and Voting cells, and the trades no bot made on the summary line. They also include the Other orders of the Exchanges window, the bot of the Trade Calculator and the first line of a Simulator Validation run. So at one read, each surface names the same rows with no bot, in both builds.

Code: `src/gui/history_tab.py, in JoinWants`; `src/exchange/history_store.py, in trade_counts`; `src/exchange/history_store.py, in row_holder`; `src/trading/trade_calculator.py, in bot_for`; `src/simulator/ytd_trade_source.py, in YtdTradeSource.named_span`

The table draws those values and works none of them out. A cost, a grade, a colour or a gate light on screen is always the answer the read contract builds. So no second copy of History grows behind the table.

Code: `src/exchange/history_read_contract.py, in build_row`; `src/gui/history_qt_table.py, in HistoryQtTable`

The page counter at the foot and the summary line above the table follow the same rule. The read contract writes both, and the tab calls it for each. So one sum makes each line on every screen that draws it.

Code: `src/exchange/history_read_contract.py, in page_label`; `src/exchange/history_read_contract.py, in summary_text`

The page counter reads, for example, "Page 1 / 3 (250 fills)". With no trade kept it reads "No matches". Its fill count comes from the one fill count, over the kept rows.

Code: `src/exchange/history_read_contract.py, in page_label`; `src/exchange/history_store.py, in fill_count`

The summary line counts the trades shown against the fills loaded. It gives both sides with their dollar totals, the trades no bot made, and the age of the last fetch. It counts one trade for each venue order. Where the orders hold more fills, it shows the trades and the fills as two figures. The fills shown and the fills loaded both come from the one fill count, over the kept rows and over the loaded rows.

Code: `src/exchange/history_read_contract.py, in summary_text`; `src/exchange/history_store.py, in trade_counts`; `src/exchange/history_store.py, in fill_count`

## Trade grading

The grader scores a trade that has already happened. It never feeds a trading decision, never tunes a setting, and no gate reads it. The same inputs always give the same grade.

Code: `src/trading/trade_grader.py, in grade_trade`

It scores four axes. An axis with no input is skipped: it neither adds to the grade nor takes from it. The overall number is the plain average of the rest.

Code: `src/trading/trade_grader.py, in grade_trade`; `src/trading/trade_grader.py, in PriceContext`

| Axis | What it reads | What a 1.0 means | Code |
|---|---|---|---|
| Execution | The fill price against the reference price at the decision. | No slippage. | `src/trading/trade_grader.py, in _score_execution` |
| Timing | How far the price moved the trade's way against how far it moved the other way, over the prices after the trade. | The trade went far more right than wrong. | `src/trading/trade_grader.py, in _score_timing` |
| Strategic | The asset's discipline ratio before the trade against after it. | The trade moved the ratio the operator's way. | `src/trading/trade_grader.py, in _score_strategic` |
| Outcome | The realised profit for each unit. | A clear gain. | `src/trading/trade_grader.py, in _score_outcome` |

The regime tag reaches the grade and its reasons, and gets no score of its own. A second function grades a batch of trades.

Code: `src/trading/trade_grader.py, in grade_trade`; `src/trading/trade_grader.py, in grade_trades`

On this tab, each trade is graded against the other trades of its market on the same page. Its reference price is the middle price of up to five trades before it, once three exist. Its later prices are those of up to ten trades after it.

Code: `src/exchange/history_read_contract.py, in graded_row`

No discipline ratio and no profit reach the grader on this tab. So the Strategic and Outcome axes are always skipped here.

Code: `src/exchange/history_read_contract.py, in graded_row`

The scale runs from 0.0 to 1.0, not from 0 to 100. The average becomes a letter at fixed marks.

Code: `src/trading/trade_grader.py, in _letter_from_numeric`

| Average | Letter | Code |
|---|---|---|
| 0.93 or more | A+ | `src/trading/trade_grader.py, in _letter_from_numeric` |
| 0.85 or more | A | `src/trading/trade_grader.py, in _letter_from_numeric` |
| 0.70 or more | B | `src/trading/trade_grader.py, in _letter_from_numeric` |
| 0.55 or more | C | `src/trading/trade_grader.py, in _letter_from_numeric` |
| 0.40 or more | D | `src/trading/trade_grader.py, in _letter_from_numeric` |
| Below 0.40 | F | `src/trading/trade_grader.py, in _letter_from_numeric` |

A trade with no input on any axis scores 0.5 and reads D, not ungraded. So a column of Ds can mean poor trades, or prices that never arrived.

Code: `src/trading/trade_grader.py, in grade_trade`

The mouse-over of a Grade cell says what its letter means.

Code: `src/exchange/history_helpers.py, in grade_tooltip`

## Gate analysis

Each trade joins to its bot's nearest gate entry. The join reads the bot that the one function gives the row, as [Where the cell values come from](#where-the-cell-values-come-from) says. A row with no bot joins no gate entry, because a gate entry is the state of the bot that placed the order.

Code: `src/exchange/history_helpers.py, in lookup_gate_entry`; `src/exchange/history_helpers.py, in resolve_bot_id_for_row`

A trade whose own fill record holds the gate fields takes them from the record, and the join reads no gate log for it. The record's fields come from the tick that placed the order. The trade record joins them to each row of that order.

Code: `src/exchange/history_read_contract.py, in record_gate_entry`; `src/exchange/history_read_contract.py, in build_row`; `src/exchange/history_store.py, in market_rows`

The tab reads the gate log once and files its entries by bot and minute, as [When the logs are read](#when-the-logs-are-read) says. Three helpers do the rest.

Code: `src/gui/history_tab.py, in read_join_indexes`

| What the helper does | Code |
|---|---|
| Picks the entry closest to the trade. | `src/exchange/history_helpers.py, in lookup_gate_entry` |
| Writes the text of the Gates cell. | `src/exchange/history_helpers.py, in gate_cell_text` |
| Writes the mouse-over of the Gates cell. | `src/exchange/history_helpers.py, in gate_cell_tooltip` |

One limit decides a match: 60 seconds between the trade and the entry. A trade with no entry inside that limit reads "no record" in the cell. Nothing measures how many trades have an entry across a span of time.

Code: `src/exchange/history_helpers.py, in JOIN_TOLERANCE_SECONDS`; `src/exchange/history_helpers.py, in gate_cell_text`

The cell names each side that was armed. For a side that was not armed, it names the first thing that blocked it. An entry that names nothing reads "held".

Code: `src/exchange/history_helpers.py, in gate_cell_text`

The Voting cell does the same for the indicator vote at each trade. It prefers a vote taken on the trade's own side.

Code: `src/exchange/history_helpers.py, in lookup_voting_entry`; `src/exchange/history_helpers.py, in voting_cell_text`

A trade whose own fill record holds the voting panel takes it from the record, and the join reads no voting log for it.

Code: `src/exchange/history_read_contract.py, in record_voting_entry`; `src/exchange/history_read_contract.py, in build_row`

### The lights

One list of names holds eighteen lights: ten scrum gates, then eight fold gates. The scrum gates are TGT, INT, BB, FIRE, TA, LS, TRND, HTF, CB and OTD. The fold gates are BB, MID, TA, LS, CEIL, HTF, CB and OTD.

Code: `src/trading/gate_vocabulary.py, in _GATE_ORDER_SCRUM`; `src/trading/gate_vocabulary.py, in _GATE_ORDER_FOLD`

Each light draws under its own label, and each bank ends with an S or an F mark. Each light carries its bank, its label, its state and its colour, and nothing in it belongs to Qt.

Code: `src/trading/gate_vocabulary.py, in gate_light_row`; `src/trading/gate_vocabulary.py, in SCRUM_BANK`

Six states paint in five colours.

Code: `src/trading/gate_vocabulary.py, in LIGHT_COLORS`

| State | Colour | Code |
|---|---|---|
| Passed | Green. | `src/trading/gate_vocabulary.py, in LIGHT_COLORS` |
| Blocked | Red: the gate that blocked. | `src/trading/gate_vocabulary.py, in LIGHT_COLORS` |
| Not the blocker | Amber: not armed, for another reason. | `src/trading/gate_vocabulary.py, in LIGHT_COLORS` |
| Not evaluated | Grey: not checked at this candle. | `src/trading/gate_vocabulary.py, in LIGHT_COLORS` |
| Override | Cyan: a landing-strip override. | `src/trading/gate_vocabulary.py, in LIGHT_COLORS` |
| Overridden | Cyan: a gate whose refusal an override replaced. | `src/trading/gate_vocabulary.py, in LIGHT_COLORS` |

In both builds the Gates cell draws the lights on the left and its text on the right. The lights sit in a space every row keeps open, so the text lines up down the column.

Code: `src/gui/history_qt_table.py, in HistoryQtTable._draw_gates`; `src/gui/web/history_panel.js, in GateZones`

A row whose fill record holds no gate fields and whose gate log holds no entry keeps that space empty, and its text reads "no record".

Code: `src/gui/history_qt_table.py, in GateLightsCell`; `src/exchange/history_helpers.py, in gate_cell_text`

The Simulator's gate cell and this table read the same labels and the same blocker words. A gate added on one cannot be missing from the other. So the Simulator compares the same gates this table shows.

Code: `src/trading/gate_vocabulary.py, in gate_light_row`

### When the logs are read

The tab reads the gate log and the voting log once each time rows land. The read waits until the first page draws. Then it runs in steps of about 8 milliseconds on the window's own thread.

Code: `src/gui/history_tab.py, in HistoryTab._start_join_index_build`; `src/gui/history_tab.py, in read_join_indexes`; `src/gui/history_tab.py, in JOIN_STEP_S`

Drawing a page, and pressing Prev or Next, use the entries already in hand and read no file.

Code: `src/gui/history_tab.py, in HistoryTab._start_join_index_build`

The read keeps only the minutes a cell can ask for. A lookup reads a trade's own minute and the two beside it. So an entry in any other minute can never reach a cell, and is not kept.

Code: `src/gui/history_tab.py, in join_bucket_keys`

A row whose fill record holds the gate fields reads no gate log, so the gate logs are read only for the other rows. The voting log is read the same way, for the rows whose record holds no voting panel.

Code: `src/gui/history_tab.py, in JoinWants`; `src/gui/history_tab.py, in read_join_indexes`

Each log is read only over the times of those rows, from 60 seconds before each to 60 seconds after it. The read passes over a file that holds no line in those times. That is a closed file written last before the first time, or a file whose first line is after the last time. In a file it opens, the read stops at the first line more than 60 seconds after the last time.

Code: `src/exchange/history_helpers.py, in join_spans`; `src/trading/live_log_reader.py, in gate_decisions_in`; `src/trading/live_log_reader.py, in voting_snapshots_in`; `src/trading/live_log_reader.py, in _file_reaches`; `src/trading/live_log_reader.py, in _span_lines`

Each fill a bot places from now on holds both readings. So the read stops at the last fill that holds none, and it does not grow as Live keeps every gate log.

Code: `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._tick_facts`; `src/exchange/history_store.py, in history_readings`

Each read writes one line to the program's log, starting "History read". It names the rows and the rows with no bot, which are the rows the Bot column draws as "no bot". It names the rows that no piece names and that read as the bot of their market. Then it names the rows read from fill records and from each log, the times read, the files opened and the seconds the read took.

Code: `src/gui/history_tab.py, in join_line`; `src/gui/history_tab.py, in HistoryTab._on_join_indexes_ready`

## The renderer

Two table classes draw the History table. The React table draws the rows on a web page, inside the web view the program carries. The Qt table draws them with a Qt table widget.

Code: `src/gui/react_history_panel.py, in HistoryWebTable`; `src/gui/history_qt_table.py, in HistoryQtTable`

A build made for Qt gets the Qt table, and every other build gets the React table.

Code: `src/gui/history_table_variant.py, in history_table_class`

The Qt table takes no theme, because its look comes from the program's style sheet. The React table builds its page in a theme. The tab hands a theme to neither.

Code: `src/gui/history_qt_table.py, in HistoryQtTable.__init__`; `src/gui/react_history_panel.py, in HistoryWebTable`

## The rows the Charts tab reads

Each time rows land, the tab sends them on one signal, unchanged. The Charts tab listens for it, and redraws the trade marks of the market it shows.

Code: `src/gui/history_tab.py, in HistoryTab._land_rows`; `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._draw_history`

When History has never fetched, the Charts tab asks it to Refresh once.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._draw_history`

## Paper History

The manual's part list names a Paper History Tab beside this one. No module builds it. The Paper tab keeps its own log, and no screen reads that log as history. [The Paper Trader page](paper-trader.md) describes that log.

Code: `src/paper/paper_paths.py, in paper_trader_log_path`; `src/gui/history_tab.py, in HistoryTab`

In development.

## Bridge

The Electron desktop shell asks the program for this screen through three named calls.

Code: `src/core/desktop_bridge.py, in build_registry`

| Call | What it serves | Code |
|---|---|---|
| history.view_model | The whole screen, built from the read contract. | `src/exchange/history_surface.py, in METHOD` |
| history_tab.chrome | The controls around the table. | `src/gui/main_tabs/history_tab_surface.py, in METHOD` |
| react_history_panel.state | The table. | `src/gui/main_tabs/react_history_panel_surface.py, in METHOD` |

The React tab's page carries two scripts and two style sheets. One pair draws the controls around the table, and the other pair draws the table.

Code: `src/gui/react_history_tab.py, in TAB_SCRIPT_ASSETS`; `src/gui/react_history_tab.py, in TAB_STYLE_ASSETS`

## The trade historian's own fetch

Refresh is not the only thing that asks the venue for fills. A launch also runs the trade historian, once for every market the fleet's bots register. The historian calls the venue directly, not through the connector's paced queue.

Code: `src/core/trade_historian.py, in TradeHistorian._fetch_sync`; `src/exchange/ccxt_connector.py, in CCXTConnector._scan_trade_history`

The fills it reads go into the stored trade record, as a read that claims no span as whole. Its Console line names the orders and the fills as two figures where they differ.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector._store_history_scan`; `src/core/trade_historian.py, in HistoryAnalysis.fetched_text`

### The published limit

Coinbase publishes a limit for its private fills endpoint: ten requests a second for each profile, with bursts up to twenty. One fetch every tenth of a second sits on that figure. The platform works the gap out from the figure, rather than picking a number.

Code: `src/core/trade_historian.py, in PUBLISHED_FILLS_RPS`; `src/core/trade_historian.py, in HISTORY_FETCH_INTERVAL_S`

One gate spaces the fetches for the whole program, so every market's fetch queues behind the last one. A second connector's threads wait their turn in the same queue. So the rate stays at the published figure, however many connectors a launch builds.

Code: `src/core/trade_historian.py, in _FETCH_GATE`; `src/core/trade_historian.py, in _HistoryFetchGate`

### A refused fetch

A venue can refuse for reasons the platform does not control, so a refused fetch is tried again. The historian uses the retry the exchange paths already share. It makes three tries, the wait doubling each time, and only for errors that name a passing condition.

Code: `src/core/trade_historian.py, in HISTORY_FETCH_ATTEMPTS`; `src/core/retry.py, in retry_sync`

A refusal is the venue answering normally, so it records nothing about the connection. Nothing on this path writes the lost-connection state that turns a venue's row red in Settings. That state keeps its one writer, the credential check.

Code: `src/exchange/credential_state.py, in record_connection_lost`

Once every try is spent, the market gets no history. The line above the table then says so, with the count. It reads, for example, "Trade history missing for 2 of 9 markets — the venue refused the fetch."

Code: `src/core/trade_historian.py, in MISSING_HISTORY_FORMAT`; `src/gui/history_tab.py, in HistoryTab.missing_history_status`

The Qt tab adds that line to the summary line. So while a fetch stands refused, the summary reads longer on the Qt tab than on the React tab.

Code: `src/gui/history_tab.py, in HistoryTab._paint_chrome`; `src/gui/react_history_tab.py, in HistoryReactTab._paint_chrome`

Back to [the subsystem index](README.md).
