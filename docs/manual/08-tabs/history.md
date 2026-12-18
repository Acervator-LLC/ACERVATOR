# History Tab

Reference. The sections below name the code behind each part of this tab.

The History Tab is able to pull trade history from all active exchanges via their respective APIs. It also pairs each imported trade with its in-platform trading logic and applies our trade grading system.

![The History tab: filters, graded rows and the gate lights.](p32-i0.png)

History Tab (React):

![](p32-i1.png)

## The screen

The Filters group carries From and To date pickers, then Exchange, Symbol and Side, each filled from the rows in hand. Apply narrows or widens the set, Reset restores it, and Refresh goes back to the venues. Prev, the page counter and Next page the result at the foot, and Export CSV writes the current selection out.

The second figure shows the React tab while the fetch runs. Five fixed status strings cover the states before any row exists, and the one on screen is the fetching entry.

`src/exchange/history_read_contract.py, in STATUS_TEXT`

```python
STATUS_TEXT = {
    "idle": "No history loaded yet — click Refresh.",
    "no_bot_manager": "Bot manager unavailable — cannot fetch history.",
    "no_async_loop": "Async loop not ready — try again after platform starts.",
    "fetching": "Fetching trade history from exchanges…",
    "timeout": "Fetch timeout (300s). Exchange may be rate-limited; try again.",
}
```

Two constants bound the fetch. The poll runs on a 400 ms timer, so an observed latency is the true latency plus up to one interval. The fetch is abandoned after three hundred seconds, and at that limit it is cancelled, so a second Refresh has no earlier fetch beside it.

`src/exchange/history_read_contract.py, in FETCH_POLL_INTERVAL_S`

```python
FETCH_POLL_INTERVAL_S = 0.4
```

The header strip shows on this tab, which marks the screen as a live-trading tab. REALISED and MATURE draw the exchange figures the Live tab draws, because one strip serves every tab that shows it. Where the venue has answered for no bot they stay empty, and Privacy Mode leaves an empty column empty.

## The History start date

The History start date is the day the platform was first launched on this computer. The first launch writes that day to the state folder, and each later launch reads it there, so the day never moves (`src/exchange/history_start.py, in record_first_launch`).

```python
day = history_start_day()
if recorded_day() is not None:
    return day
path = resolve_first_launch_path()
```

Both builds open the From picker on that day at 00:00 on the computer's clock, and Reset returns to it. The trade counts of History, the header and the bot table start on the same day (`src/exchange/history_read_contract.py, in default_filters`).

```python
return HistoryFilters(
    from_ts=int(history_start_s()),
```

A From set before the stored record's whole reads asks the venue once, for the span each market lacks, and the rows land when that read ends. The stored record then holds that span, and the same From shows it with no venue call (`src/gui/history_tab.py, in HistoryTab._apply_filters`).

```python
if self._store_holds(self._since_ts()):
    self.show_stored()
else:
    self.refresh_because(
```

A launch that finds no recorded day takes the earliest of three moments: the first file in the log folder, the first stored trade from 1 April 2026, and now. Every launch opened History on 1 April 2026 until the day was recorded, so an install keeps every trade its History showed (`src/exchange/history_start.py, in first_launch_s`).

```python
held = [time.time() if now_s is None else float(now_s)]
for found in (log_root_first_s(), stored_first_s()):
    if found is not None:
        held.append(found)
return min(held)
```

## What builds it

One builder asks the variant surface for the History tab class, hands the tab the bot manager, and adds it to the tab row. A build stamped for Qt gets the Qt tab, and every other build gets the React tab.

`src/gui/main_tabs/history_tab.py, in HistoryTabMixin._build_history_tab`

```python
from ..variant_surface import HISTORY, surface_class

self._history_tab = surface_class(HISTORY)()
self._history_tab.set_bot_manager(self._bot_manager)
self._main_tabs.addTab(self._history_tab, HISTORY_TAB)
```

## Fetching

Refresh asks every active exchange for the operator's own fills. The helper walks each exchange and symbol pair the bot manager exposes, keeps the fills in the trade record, and answers every stored row from the From date, newest first.

`src/exchange/history_helpers.py, in fetch_all_history_chunked`

```python
async def fetch_all_history_chunked(
```

The exchange is the authority here. Each row is a venue fill, or the part of a bot's booked piece that no venue fill covers yet, and the platform's own log joins to the rows rather than replacing them (`src/exchange/history_store.py, in market_rows`).

Opening the tab asks no venue. It draws the trade record the platform keeps, and while it shows, it reads that record again every 2 seconds where a fill or a read moved it.

`src/gui/history_tab.py, in HistoryTab.follow_store`

```python
if self._fetch_in_flight or self._store_version == get_store().rows_version:
    return False
self.show_stored(keep_page=self._store_version >= 0)
return True
```

Refresh asks each market only for the span the record lacks. That span starts 7 days before the market's last whole read, or at the From date where no whole read reaches it (`src/exchange/history_store.py, in HistoryStore.read_from`). The same read runs once at the end of each fleet start, the boot's last step among them, when the start reaches done or cancelled (`src/gui/main_window.py, in MainWindow._scan_history_after_sequence`).

Some exchanges document that one fills call answers every market. On such an exchange, Refresh and the read at a fleet start ask once for all its markets, from the earliest span start among them. Each market keeps the fills from its own start. A market whose part could hold more than that call returns is read alone.

`src/exchange/history_helpers.py, in _shared_reads`

```python
answered = await exch.get_fills(
    sorted(starts), earliest, CHUNK_PER_CALL_LIMIT, {"paginate": True}
)
```

A market read alone whose answer holds 500 fills reads two more spans: the one before that answer's oldest fill and the one after its newest. Each is read the same way until every answer holds fewer than 500, whichever end of a span the exchange answers first. The record marks the span whole only then.

`src/exchange/history_helpers.py, in _span_read`

```python
if start < oldest and (end is None or oldest < end):
    left.append((start, oldest))
if start < newest and (end is None or newest < end):
    left.append((newest, end))
```

### The venue call queue a refresh shares

One connector serves every bot on a venue and runs a single worker, so every
caller on that venue shares one call queue eight deep. The eight are the reads
outside an order's step. An order's calls go ahead of them and are not counted, as
[the next section](#a-call-that-waits-its-turn-and-a-call-that-never-answers)
describes. A refresh asks for one symbol at a time, and before each ask it waits
until six or fewer of those reads wait or run (`src/exchange/history_helpers.py, in _await_slot`). The
balance, ticker, portfolio and OHLCV reads the running platform polls therefore
take the worker first. Past its budget of 60 seconds the ask goes through at once,
and a full queue can refuse it.

`src/exchange/ccxt_connector.py, in CCXTConnector.await_bulk_read_slot`

```python
if free and self._sync_queue_depth <= BULK_READ_ADMIT_DEPTH:
    break
if time.monotonic() - start >= budget_sec:
    break
await asyncio.sleep(BULK_READ_WAIT_SLICE_SEC)
```

A refusal at the cap costs a symbol its rows, so one refused submission earns a
second wait.

`src/exchange/history_helpers.py, in BULK_READ_ATTEMPTS`

```python
BULK_READ_ATTEMPTS = 2
```

A venue that does not serialise its calls needs no turn-taking, and the default
waits for nothing.

`src/exchange/base.py, in ExchangeInterface.await_bulk_read_slot`

```python
del budget_sec
return 0.0
```

### A call that waits its turn, and a call that never answers

The worker runs one call at a time. Two lines wait for it. An order, a cancel and
each read inside an order's step stand in the first line, and every other read
stands in the second. The worker starts the first call of the first line, and the
first call of the second line only while the first line is empty. Each line keeps
the order its calls were asked in. So an order waits for the call that runs and for
the orders asked before it, and never for a read that has not started.

`src/exchange/ccxt_connector.py, in SyncWorker._serve_next`

```python
job, call = (self._goes_first or self._gives_way).pop(0)
```

A read keeps its place in the queue until
the worker reaches it or its caller stops waiting. A caller waits up to 102
seconds for a read's turn, retries included. That is a full queue of eight calls
at 12.8 seconds each, the slowest call to the venue's time endpoint on a
saturated link (`src/exchange/ccxt_connector.py, in SATURATED_CALL_SEC`). An order or a cancel waits up
to 25 seconds, and so does each try of a read inside an order's step. A call that
misses its turn is not sent.

`src/exchange/ccxt_connector.py, in SyncCall.to_venue`

```python
if name.startswith(READ_CALL_PREFIX) and not in_order_turn():
    return cls(name, run, read_turn_left_sec(), missed=TurnMissed)
return cls(name, run, ORDER_TURN_WAIT_SEC, goes_first=True, counted=False)
```

The limit of eight counts the second line alone. A read asked behind eight others
is refused at once, and a line of reads refuses no call of the first line.

`src/exchange/ccxt_connector.py, in CCXTConnector._call_sync_timed`

```python
if call.counted and self._sync_queue_depth >= SYNC_QUEUE_CAP:
```

A step of an order is the bot's own function that reads for an order and sends it:
a fold, a sale, a rebalance, a detonation, Self-Destruct, Fire, the Extractor's
Fire, and each poll of an order. The mark holds for the task that runs the step. A
task the step starts reads in the second line, and so do the holdings audit and the
look at the account after a fill, which no order waits on.

`src/exchange/base.py, in in_order_turn`

```python
task = _ORDER_TASK.get()
return task is not None and task is asyncio.current_task()
```

The limit on one call is 25 seconds, and it starts when the worker starts the
call. A slow answer inside the limit comes back, and its worker keeps the queue.
A call with no answer at the limit is stuck. Its caller reads an error at that
moment, and a fresh worker takes the queue.

`src/exchange/ccxt_connector.py, in SyncWorker.stuck_call`

```python
call = self.running
return call if call is not None and call.run_left_sec() <= 0.0 else None
```

Each call that waited behind the stuck call moves to the fresh worker, the calls
of the first line first and each line in its own order, and goes to the
venue once. An order or a cancel still goes only inside its own 25 seconds, and one
that waited past them is never sent. A stuck order is not sent again. A stuck read is
tried again by its caller, up to three tries in all.

`src/exchange/ccxt_connector.py, in CCXTConnector._replace_stuck_worker`

```python
if fresh is not None:
    fresh.take(call)
else:
    call.dropped = True
```

### The markets the shared price read asks for

One read refills the stored prices of an exchange. It starts at each 5-second block on the UTC clock for each exchange the fleet uses, and every bot on that exchange checks on its answer (`src/trading/bot_container.py, in BotManager._refresh_exchange`). It hands the connector the markets that have a stored price. Each row that comes back refills its own market. A market the answer leaves out keeps its last price. Behind slow answers the read starts later, as [the pace of the shared reads](#the-pace-of-the-shared-reads) describes.

`src/exchange/data_pool.py, in MarketDataPool.refresh_all_tickers`

```python
return await reader(asked)
```

Coinbase, Binance and Bitfinex take the markets by name, in one request, each in
the form its own ticker page documents. Coinbase names the parameter once for
each market, Binance sends one list of 100 markets at most, and Bitfinex sends
one list joined by commas. A market goes by the id in the market list the
connector loaded. On Coinbase a market that list does not hold goes by its two
codes, and Coinbase answers the ids it lists and leaves out the rest, so a market
it does not list costs no other market its price. Binance and Bitfinex are asked
only for markets their loaded list holds. A contract is never named, and its
price comes from its own bot's read.

`src/exchange/ccxt_connector.py, in NAMED_TICKERS`

```python
"binance": NamedTickers(
    address="https://api.binance.com/api/v3/ticker/24hr",
    ids_param="symbols",
    joined=json_ids,
    most_ids=100,
),
```

`src/exchange/ccxt_connector.py, in CCXTConnector._ticker_ids`

```python
market = markets.get(symbol) or {}
asked = str(market.get("id") or named.unloaded_id(symbol))
if asked and not is_contract_market(market):
    ids[asked] = None
```

The read asks for every market instead, in one request, in four cases:

- on every exchange whose ticker page documents no read of several markets;
- for more markets than the exchange's page allows in one read, or a request
  address longer than 8,000 characters;
- once 15 minutes have passed since the last read of every market;
- after the exchange refused a read by name, or answered it with no row.

`src/exchange/ccxt_connector.py, in CCXTConnector._named_ticker_params`

```python
if symbols is None or named is None or self._every_ticker_due():
    return None
ids = self._ticker_ids(symbols, named)
if not named.fits(ids):
    return None
```

The 24 hour volume of a market with no stored price comes from a read of every
market. One price answer on Coinbase carries no volume, so the connector gives
the volume its last read of that market recorded, and before any read the one in
the loaded market list. The Extractor ranks its watch list by it. The Market
Inspector always asks for every market.

`src/exchange/ccxt_connector.py, in CCXTConnector._quote_volume_for`

```python
recorded = self._quote_volumes.get(symbol)
if recorded is not None:
    return float(recorded)
markets = getattr(self._ex, "markets", None) or {}
return record_quote_volume(markets.get(symbol))
```

### The moment each price carries

Each price carries the moment the venue answered it. The worker marks that moment
when the call comes back, so a price that waits for the program grows older while it
waits. Each row of a shared answer carries the moment of that answer.

`src/exchange/ccxt_connector.py, in answered_at`

```python
return ReadMoment.at_monotonic(timing.finished_at)
```

A stored price takes an answer and its moment together. An answer older than the one
it holds changes nothing. A price served after a refused call carries the moment of
the answer it came from, so it is never read as new.

`src/exchange/data_pool.py, in TickerEntry.take`

```python
if self.read_at is not None and ticker.read_at.before(self.read_at):
    return False
```

The dollar rate of a quote keeps its moment in the same way. The bot reads the rate
again once it is over 5 seconds old. An order reads both ages against one limit, which
[An order and the age of its price](../06-trading-tab.md#an-order-and-the-age-of-its-price)
describes.

`src/trading/scrumming_bot.py, in ScrummingBot._refresh_quote_to_usd`

```python
self._quote_to_usd = rate
self._quote_rate_read_at = usd_ticker.read_at
```

### The pace of the shared reads

Each exchange the fleet uses has its own loop, so a slow exchange does not slow another. Each loop starts its read at the next 5-second block on the UTC clock. Behind slow answers the rest stays at least half the time the read held the worker, so the loop skips to the next block after that rest. The account read rides inside the price read only for a cause, as [The calls behind the API load pill](../06-trading-tab.md#the-calls-behind-the-api-load-pill) names.

`src/trading/bot_container.py, in BotManager._refresh_exchange`

```python
blocks = max(1, math.ceil(reads.period_s() / BLOCK_S - 1e-9))
rest = reads.rest_s()
wake = block_s + blocks * BLOCK_S
```

That time is counted on the worker. A pause of the program does not add to it, and
the wait in the queue does not. A stored price older than its age limit leaves the
[Current Position Value](../06-trading-tab.md#the-bot-tables) cell blank, and
[no order starts on it](../06-trading-tab.md#an-order-and-the-age-of-its-price).

A throttled answer doubles the time between two reads, from 5 seconds to 10 and 20,
and a read with no answer does the same. A good answer halves it. The 20 is the age
limit of a price, and a smaller stored limit ends the doubling there. The Price Age
Limit row of [Settings > Trading](settings.md#settings--trading) sets that limit.
Where a throttled answer names a wait, the loop keeps that wait, up to 300 seconds.
After a read with no answer the loop rests 20 seconds at most. A shared read is sent
once, and the next one is the next try. After the first good answers the loop is back
at one read each 5 seconds, with no restart and no press.

`src/exchange/data_pool.py, in SharedReads.note_failed`

```python
if label == VENUE_LOST:
    self.lost_at[kind] = time.monotonic()
else:
    stated = min(stated_wait_seconds(exc), DEFAULT_MAX_COOLOFF_S)
    self.wait_until = max(self.wait_until, time.monotonic() + stated)
```

The API load pill on the
[status bar](../06-trading-tab.md#the-menu-row-and-the-status-bar) says when the
platform waits. While the time from one read to the next is longer than 5 seconds,
the pill reads "waits: reads every" and that time. It is the time from the start of
the last read to the start of the next, or the time a read on its way has run where
that is longer. The words leave once one read follows the last by 5 seconds again.

`src/exchange/data_pool.py, in SharedReads.pace_s`

```python
running_s = time.monotonic() - self.turn_began if self.turn_reads else 0.0
return max(self.last_period_s, running_s)
```

### What a bot does while a shared read is late

A bot whose stored price or balance has passed its lifetime asks the venue nothing
while a shared read is on its way or due, outside an order's step. While the venue
throttles or gives no
answer, the bot waits for the next shared read. It looks again at each step of the
program and takes the new figure from the store. The wait ends after 60 seconds. The
bot then asks alone, or its read ends in an error and the next tick tries again.

`src/exchange/data_pool.py, in SharedReads.awaited`

```python
if self.slowed():
    return True
soon = self.due_at - now <= sum(self.answer_s.values())
return now < ends_at and (bool(self.reading) or soon)
```

A stored price inside its lifetime waits for the next shared read too, outside an order's step, once it is older than 5 seconds and older than the two newest answers together. A stored balance never waits this way: its answer stands until one of the platform's own orders ends it.

`src/exchange/data_pool.py, in SharedReads.replaces`

```python
if kind != PRICES_CALL or self.attendant is None or self.left_alone(kind):
    return False
```

A bot asks the venue alone where no shared read serves it:

- a new market, between two shared reads;
- a market the shared answer leaves out;
- a balance that a fill has just ended;
- a shared read the venue refuses;
- shared prices that are lost while the venue answers other calls;
- an exchange with no such loop.

Outside an order's step, each market's price goes out alone one read at a time, and
one account read at a time for each exchange. A slow price of one market holds no
other market's price. Each waits for two free places in the queue, so the last place
stays for a shared read.

`src/exchange/data_pool.py, in MarketDataPool._price_turn`

```python
key = f"price|{_ticker_key(exchange_id, symbol)}"
return self._slot_turns.setdefault(key, ReadTurn())
```

`src/exchange/data_pool.py, in MarketDataPool._ask_alone`

```python
token = self._take_turn(turn, label)
if token is None or reads.places.take(connector, SPARE_PLACES):
    return token
```

A candle read waits for two free places as well, 60 seconds at most, and then asks.
A shared read waits for one free place.

`src/exchange/data_pool.py, in MarketDataPool._await_place`

```python
places = self.shared_reads(exchange_id).places
ends_at = time.monotonic() + SHARED_WAIT_SECONDS
while not places.take(connector, spare) and time.monotonic() < ends_at:
    await asyncio.sleep(SHARED_WAIT_SLICE_SECONDS)
```

A step of an order waits for none of this. It takes a stored price or balance inside
its lifetime, or it asks the venue at once, and the worker starts that read ahead of
every read outside a step.

`src/exchange/data_pool.py, in MarketDataPool._turn_to_ask`

```python
if in_order_turn():
    return None if served() else object()
```

### When the venue answers at its normal speed again

After a slow spell, a throttled spell or a stuck call, the platform comes back to its
normal pace by itself. It needs no restart, no press in Settings and no new connection.
Each part comes back in its own time, counted from the first answer at the normal
speed.

- The call that runs at that moment ends at its answer or at its own 25 seconds. The
  calls behind it follow at the normal speed, so within 28 seconds the queue is back at
  its normal depth and refuses no call.
- Each good answer takes back one doubling of the shared reads' rest, so the loop is
  back at one read each 5 seconds, on the 5-second blocks of the UTC clock.
- The first shared reads write each bot's stored price and balance again: within 51
  seconds after a slow spell or a stuck call, and within 21 seconds after a throttled
  spell.
- A bot that cooled down after five errors in a row ticks again after its 60 seconds,
  and that tick reads the new store.
- The first candle answer after a refusal that held every market ends each of those
  markets' waits, and each bot whose read it held reads again at the next 5-second
  block, as [The candles a phantom reads](#the-candles-a-phantom-reads) sets out.

`src/exchange/data_pool.py, in SharedReads.note_good`

```python
self.refused.discard(kind)
self.lost_at.pop(kind, None)
self.steps = max(0, self.steps - 1)
self.answered_at = time.monotonic()
```

Two figures keep what the spell left and hold no call back. The count of refused calls
on the status bar is a total since the start, so it stops rising and does not fall. The
deepest the queue has been is a peak since the start.

`src/exchange/ccxt_connector.py, in CCXTConnector._call_sync_timed`

```python
self._sync_queue_depth_peak = max(
    self._sync_queue_depth_peak, self._sync_queue_depth
)
```

### The candles a phantom reads

A phantom reads its candles the way its bot reads its own, and so do the detonation
check and each pair an Extractor reads. Each asks the store for the newest 300 candles
of one market on one timeframe. The store keeps one set for each exchange, market and
timeframe, for one candle of that timeframe. While the set is that young, the store
answers from it and asks the venue nothing. Once it is older, the first reader asks the
venue once, and each other reader of that market and timeframe takes the new set. After
a stop, a read also asks the venue for the candles its chart's Z-Score has not judged.
It asks from a free place in the venue's queue, and the store keeps none of them
(`src/exchange/data_pool.py, in MarketDataPool.get_ohlcv_since`).

`src/trading/bot_container.py, in BotContainer._get_ohlcv`

```python
if self._data_pool is not None:
    return await self._data_pool.get_or_fetch_ohlcv(
        self.exchange,
        self.config.exchange_id,
        symbol,
        timeframe,
        limit=limit,
    )
```

A venue that refuses a candle read opens a wait on that market's set. A market whose
reads fail while the venue answers other markets asks again after 30 seconds, and the
wait doubles to 300 seconds while it keeps failing. While every market's candle reads
on a venue fail, one read tests the venue each 30 seconds, and its first answer ends
every market's wait. Each wait names the venue, its error, since when and the next
read, and the voting panel and the data pool line show those words.

`src/exchange/data_pool.py, in MarketDataPool._candle_wait`

```python
if self._fails_with_venue(entry):
    if now >= venue.test_at_s:
        venue.test_at_s = now + VENUE_TEST_S
        return ""
elif now >= entry.retry_at_s:
    return ""
```

A set that no bot registered leaves the store once no reader has read it for one of
its candles, so a chart that moves to another market leaves no set that ages for ever
(`src/exchange/data_pool.py, in MarketDataPool._drop_unread_candles`).

A phantom reads once a minute, so its reading changes once a candle of its timeframe at
most, as the bot's own reading does. It reads through the bot's present connection, and
follows the bot when that connection is replaced.

The Charts page reads its exchange candles from the same store, and closes the forming candle at the store's shared price. The Market Inspector, the Stone Tablets fetcher and the Simulator read candles from the venue on their own. Each needs what the store's set does not hold: a scan's own count of candles, or history from a stated start.

`src/exchange/chart_data.py, in ChartDataFetcher._fetch_exchange`

```python
pool = get_data_pool()
raw = await pool.get_or_fetch_ohlcv(
    reader, venue, symbol, timeframe, limit=limit
)
```

### The pairs the pairs scout asks for

The window asks the pairs scout on each tick, as
[the venue reads a window tick starts](console.md#the-venue-reads-a-window-tick-starts)
describes, and while a reading is on its way the newest ask waits for it. The scout
keeps one book of pairs for each exchange. The two Target columns of the bot table and
the two Target rows of the Detail window ask it for one base at a time, and it keeps
each ask for 15 minutes. The Market Inspector's proposals read every book whole.

`src/exchange/market_pairs_scout.py, in MarketPairsScout._note_ask`

```python
venue = ANY_EXCHANGE if exchange_id is None else exchange_id
self.asked[(venue, base, quote)] = time.monotonic()
```

On Coinbase, Binance and Bitfinex a reading asks by name. It names each base a row
asked for in four quotes: the dollar, its stablecoin and the two coins of the
Target columns. One call names 200 pairs at most, and 100 on Binance
(`src/exchange/market_pairs_scout.py, in pairs_per_call`). A pair
Coinbase does not list costs no other pair its price, and Binance and Bitfinex are
asked only for pairs their loaded list holds. A pair the answer leaves out leaves
the book. An exchange that takes no names gets one call for every market. It gets
no call where a read of every market landed in the last 10 seconds or is on its
way.

`src/exchange/market_pairs_scout.py, in MarketPairsScout._pairs_asked`

```python
quotes = {*READER_QUOTES, quote} - {base}
names.update(f"{base}/{one}" for one in quotes)
```

A reading by name does not reset the 15 minutes of the shared price read. The first
read by name after them asks for every market, and one such read is on its way at a
time. The connector keeps its last answer that held every market, and the scout
takes that answer into its book. A proposal reads a figure up to 15 minutes old for
a market that no row asks for.

`src/exchange/market_pairs_scout.py, in MarketPairsScout._take_every_ticker`

```python
read_at, rows = answer()
if read_at <= self.last_refresh(exchange_id):
    return False
self.ingest_tickers(exchange_id, rows, now=read_at)
```

Each call waits for a free place in the queue, 20 seconds at most. With no free
place the book stays, and the next ask of the window starts again. After a reading
the exchange rests 10 seconds, or twice the time its answers took where that is
longer. After a failed reading it rests 20 seconds or more. One call earns a rest
of 50 seconds at most. So the scout holds the worker of one exchange for a third of
the time at most. A book stays under 20 seconds old while the answers of one reading
take 6 seconds or less, and it grows older behind slower ones.

`src/exchange/market_pairs_scout.py, in MarketPairsScout._read`

```python
rest = max(shortest_rest, REST_PER_ANSWER * took)
book.rest_until = time.monotonic() + rest
```

Each exchange has a reading of its own. No second one starts beside it, and no
exchange waits for another. The window waits for the reading, and ends it only at a
limit, a close, a disconnect or a locked fleet. A scout at rest has not stopped. A
scout that stops shares its books, its asks and the reading on its way with its
replacement.

`src/exchange/market_pairs_scout.py, in MarketPairsScout.hold_books`

```python
self.books = other.books
self.asked = other.asked
```

## Where the trade record is kept

The platform keeps one trade record, one file per market, in the `trade/history` folder of the log folder (`src/exchange/history_store.py, in HistoryStore`). Each venue read of fills adds the fills the file lacks. Each verified fill a bot books adds its piece as it happens. A launch, a new build among them, reads the same files.

A fill line holds the venue's fill id, order id, side, units, price, fee and time. A piece line holds the bot, the venue order id, the units, the price, the time and the units its order had filled. A read the venue answered in full is kept beside the file as its span.

`src/exchange/history_store.py, in HistoryStore.record_fills`

```python
if fresh:
    lines = [
        stored_line(FILL_KIND, one, FILL_FIELDS) for one in fresh.values()
    ]
    if not self._append(self.market_path(exchange, symbol), lines):
        return 0
```

A line that cannot be read moves to a file beside it, and every other line loads. That market's whole reads start again, so its next read asks the venue for its whole window (`src/exchange/history_store.py, in HistoryStore._load`).

The year of trades the Simulator needs is kept separately, on disk, under the exchange
history bucket. One file holds one exchange, one symbol and one year, and every file
names its exchange inside itself.

`src/core/log_paths.py, in get_exchange_history_dir`

```python
def get_exchange_history_dir() -> Path:
    """``exchange_history/`` bucket — the YTD trade files.
```

The files are filled from a transactions CSV exported from the exchange. The
import keeps buys and sells, counts and drops everything that is not a trade,
and refuses a file that is missing a column it needs. Re-importing an
overlapping export adds only the rows whose id is new.

The import reads the export through a column map chosen by the exchange id it
is given. One map exists, for Coinbase. An exchange with no map is refused by name,
with a line saying a sample export is needed, and nothing is written. Where the
export covers a period and carries no trade for a symbol in it, that period is
written to a gap record rather than filled.
[The Simulator tab](simulator.md#the-ytd-trade-files) gives the file format and the
reader.

`unreached/exchange/ytd_csv_import.py, in import_ytd_csv`

```python
def import_ytd_csv(
    csv_path: Path,
    exchange_id: str,
    root: Optional[Path] = None,
) -> ImportResult:
    """Read ``csv_path`` and write ``exchange_id``'s trade files under
    ``get_ytd_root(root)``."""
    column_map = export_map_for(exchange_id)
```

### The orders the Exchanges window lists

The Exchanges window reads this record for the orders it lists under each bot. The fills and pieces of one venue order since the [History start date](#the-history-start-date) join into one line (`src/exchange/history_store.py, in order_lines`). The line shows the side, the units, the average price, the fees and the fills, and the newest last fill comes first. The window reads a market's lines again only when a fill or a piece reaches that market (`src/exchange/history_store.py, in HistoryStore.market_orders`).

Each order goes to one bot of its market on its exchange. A piece line gives the order to the bot that booked it. An order with no piece, from before that market's first piece, goes to the market's first bot. An order with no piece from after that goes to the exchange's Other orders row. An order that a bot no longer on that market booked goes there too (`src/exchange/history_store.py, in row_holder`).

The counters panel counts its trades and fills from the same lines (`src/exchange/history_store.py, in line_counts`). The bot rows and the Other orders row therefore add up to the panel.

`src/exchange/history_store.py, in row_holder`

```python
booked = str(row.get(BOT_KEY) or "")
if booked:
    return booked if booked in bots else OTHER_HOLDER
if row.get(NO_BOT_KEY) or not bots:
    return OTHER_HOLDER
return str(bots[0])
```

### The platform's own line for each fill

The platform also keeps its own record. Every fill a bot books writes one line
to `trade.log` in the log folder. A fill that settles in several pieces writes
one line for each piece, and the pieces of one order carry the same order id.
Each line names the venue order the piece settled. It also names the event id
of each tranche the fill spent and of each tranche it opened.

A scrum, a manual sale and a DIST sale open Fold Tranches. A buy on a Stack Mode bot opens Stack Tranches. A Manual Fire, a detonation, a self-destruct and a stack sale spend tranches.

A fold's line names the event ids of the Fold Tranches it pays, as [How a fold pays Fold Tranches](../05-novel-concepts.md#how-a-fold-pays-fold-tranches) states (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_calibrating_fill`). A scrum's line names the event ids of the Internal-mode Stack Tranches it spends (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_scrum_fill`).

`src/core/emit_contracts.py, in SettledFill`

```python
    venue_order_id: str = ""
    spent_event_ids: tuple[str, ...] = ()
    opened_event_ids: tuple[str, ...] = ()
    fee_usd: Optional[float] = None
    fee_refusal: Optional[str] = None
    target_growth: Optional[TargetGrowth] = None
```

A line without these fields still loads. The reader requires only the base fields, and checks the type of each other field where a line holds one (`src/trading/live_log_reader.py, in _validate_trade_entry`).

### The figures of a target increase

A fold that runs the growth step writes its figures on the line of the fill
that caused it, under `target_growth`. The figures are the units bought, the
units at scrum, the fill price, the fee percent, the wire share, the gain, the
quote rate, the surplus, the pool, the cycle cap, the cap already used,
the cap room, the growth applied, the pool after and the new target. The wire
share is the one a Manual Fire reads, and 0 where a fold reads none.

The bot log line of the same step names the same order. So a target increase
joins the fill that caused it by the order id.

`src/trading/scrumming_bot.py, in ScrummingBot._apply_fold_target_growth`

```python
        cap_room = fold_cap_remaining_usd(cycle_cap, consumed)
        applied, standing_after = target_growth_applied(surplus_usd, standing, cap_room)
```

The engine holds no copy of this arithmetic: `target_growth_applied` is the one
rule. A surplus or a pool that is not a finite number counts as zero. A cap room
that is not a finite number counts as used. When the surplus and the pool are
both within one billionth of a dollar, nothing moves.

`src/trading/scrumming/sizing.py, in target_growth_applied`

```python
    surplus = max(0.0, finite_reading(surplus_usd))
    standing = max(0.0, finite_reading(standing_usd))
    if surplus <= GROWTH_DUST_USD and standing <= GROWTH_DUST_USD:
        return 0.0, standing
```

## The Trade Calculator

A double-click on a History row opens the Trade Calculator for that fill. It
works in the Qt build and in the React build. Each double-click opens one new
window beside the tab. The tab itself does not change.

`src/gui/history_tab.py, in HistoryTab._open_trade_calculator`

```python
            dialog = TradeCalculatorDialog(self)
            dialog.finished.connect(
                lambda result: self._close_calculator(dialog, result)
            )
            self._calculators.append(dialog)
            dialog.show()
```

In the Qt build, the table sends the row's place on the page. In the React
build, the page sends the row's place and its trade id to the tab. Both open
the same window.

`src/gui/web/history_tab.js, in onRowOpen`

```javascript
    return global.acervatorHistoryTabHostAction(CALCULATOR_ACTION, {
      row: Number(row.getAttribute("data-row-index")),
      trade_id: row.getAttribute("data-trade-id") || ""
    });
```

### The steps the window lays out

The window names the fill on its first line. Under it is one table, and each
row of the table is one step. The table has six columns:

- Step names the figure.
- Engine function names the function the engine trades with.
- Inputs gives the figures that function reads.
- Computed is the figure the window gets when it calls that function.
- Recorded is the figure the trade record holds.
- Check reads "equal" in green or "differs" in red.

A check reads "equal" when the two figures agree to one part in a billion, or
to 0.000000001. A step that holds only one of the two figures has no check.

`src/trading/trade_calculator.py, in Step.check`

```python
        if self.computed is None or self.recorded is None:
            return ""
        if math.isclose(self.computed, self.recorded, rel_tol=1e-9, abs_tol=1e-9):
            return EQUAL
        return DIFFERS
```

The table has four parts, in this order:

- The fill: the venue's own figures for the row.
- The platform's record: the trade log lines of the fill, and the tranches
  each line spent and opened.
- The arithmetic: one part for each line, with each step of that line.
- The pair: the opposing order, and the pair's accumulation and profit.

`src/trading/trade_calculator.py, in SECTION_LINE`

```python
SECTION_FILL = "The fill"
SECTION_RECORD = "The platform's record"
SECTION_PAIR = "The pair"
SECTION_LINE = "The arithmetic, line {number}: {action} at {stamp}"
```

### How the window finds the platform's record

The window reads the trade log and its numbered copies in the log folder. Each
line there is the platform's own record of one fill, as
[the platform's own line for each fill](#the-platforms-own-line-for-each-fill)
sets out. The window reads in steps of about 8 ms on the window thread, so the
screen keeps answering while it reads.

The window first takes the lines that name the fill's venue order. Where the
fill or a line names no order, it takes the lines that hold the fill's
exchange, symbol, side, units and price, written within 60 seconds of it.

`src/trading/trade_calculator.py, in matches_figures`

```python
    return (
        not (line.order_id and fill.order_id)
        and line.exchange in ("", fill.exchange)
        and line.symbol == fill.symbol
        and line.side == fill.side
        and math.isclose(line.amount, fill.amount, rel_tol=1e-9)
        and math.isclose(line.price, fill.price, rel_tol=1e-9)
        and abs(line.epoch - fill.timestamp) <= JOIN_TOLERANCE_SECONDS
    )
```

A History row takes its venue order from the venue's own fill. A crypto venue
names it as the order. A broker names it as its client order id where it holds
one, and a broker that publishes no order id leaves it empty.

`src/exchange/history_helpers.py, in venue_order_id`

```python
    for key in ORDER_ID_KEYS:
        held = raw.get(key)
        if held is not None and str(held):
            return str(held)
    return ""
```

### How the pair is found

The pairing rule lives in one module. The Trade Calculator calls it, and so
does the builder of this manual's evidence charts. Neither holds a copy.

The window tries three ways, in this order:

1. By event ids. A line pairs with the fill when it spent a tranche the fill
   opened, or opened a tranche the fill spent.
2. By order time at the MOTD. The window joins the History rows of the fill's
   market into orders. It then pairs them as
   [Pairs by order time and MOTD](../10-live-trade-history.md#pairs-by-order-time-and-motd)
   sets out.
3. No pair. The window then gives the reason, once for the order as the earlier
   order and once as the later order.

The MOTD is the distance of the running bot that trades the market on the
fill's own exchange. Where no running bot trades it there, the window uses the
5% default.

`src/trading/order_pairing.py, in pair_fill`

```python
    partners = tuple(record for record, ids in records if own.meets(ids))
    if partners:
        return FillPairing(PAIRED_BY_EVENT_IDS, partners, None, ("", ""))
    pair = order_pair(order, orders, motd_pct)
    if pair is not None:
        return FillPairing(PAIRED_BY_ORDER_TIME, (), pair, ("", ""))
    return FillPairing(NOT_PAIRED, (), None, unpaired_causes(order, orders, motd_pct))
```

### The pair's accumulation and profit

The accumulation is in tokens: the units the pair bought less the units it
sold. The profit is in dollars: the sale proceeds after the sale fee, less the
cost to buy back the units sold at the pair's buy price with the buy fee. The
profit is never below zero, as the engine's surplus is never below zero.

`src/trading/order_pairing.py, in pair_figures`

```python
    return PairFigures(
        units_sold=sold,
        units_bought=bought,
        accumulated_units=bought - sold,
        proceeds_usd=proceeds,
        buy_price=price,
        buy_fee_pct=fee_pct,
        profit_usd=sale_surplus_usd(proceeds, sold, price, fee_pct),
    )
```

### The functions the engine and the window share

The window calls the functions the engine trades with, and it holds no copy of
their arithmetic.

| Step | Function | Module |
| ---- | -------- | ------ |
| Units at the price | `priced_usd` | `src/trading/scrumming/sizing.py` |
| Fee the venue charged | `venue_fee_pct` | `src/trading/scrumming/execution.py` |
| Proceeds after the fee | `sale_proceeds_usd` | `src/trading/scrumming/sizing.py` |
| Gain of a fold | `fold_gain_usd` | `src/trading/scrumming/sizing.py` |
| Surplus of a fold | `growth_surplus_usd` | `src/trading/scrumming/sizing.py` |
| Cap room | `fold_cap_remaining_usd` | `src/trading/scrumming/sizing.py` |
| Growth applied and pool after | `target_growth_applied` | `src/trading/scrumming/sizing.py` |
| Wire share | `routed_share_pct` | `src/trading/scrumming/sizing.py` |
| Price that re-zeroes its units | `rezero_price` | `src/trading/scrumming/sizing.py` |
| Dollars that re-zero its units | `restore_cost_usd` | `src/trading/scrumming/sizing.py` |
| Profit of a Scrum | `sale_profit_usd` | `src/trading/scrumming/sizing.py` |
| Profit of a pair | `sale_surplus_usd` | `src/trading/scrumming/sizing.py` |

A fold from the tick, a Manual Fire buy, a Manual Tranche Fire and an earlier order the venue sends back each pay Fold Tranches. Each grows the target by the share of their Surplus that those below the venue VWAP hold. The line does not hold those tranches' dollars, so the window shows the recorded gain and names `tranche_surplus_usd` in the Engine function column. The window recomputes the gain only for a fold line recorded under the source auto, and no fold records that source (`src/trading/scrumming/sizing.py, in ARMED_FOLD_SOURCE`).

`src/trading/trade_calculator.py, in fold_steps`

```python
    gain_function = (
        "tranche_surplus_usd"
        if growth.source in SURPLUS_GROWTH_SOURCES
        else "fold_gain_usd"
    )
```

### What the window cannot recompute

- The new target. The record holds the target after the growth, not before it,
  so the window shows the recorded figure alone.
- The gain of a fold that pays Fold Tranches, as the section above sets out. The
  window shows the recorded gain and names its source.
- The surplus of a Scrum where no running bot trades the market. The surplus
  needs that bot's distance.
- A line that holds no order or tranche fields. The window finds it by its
  figures and pairs it by order time.

`src/trading/trade_calculator.py, in OTHER_SOURCE_GAIN`

```python
OTHER_SOURCE_GAIN = "a {source} gain is the share of the spent tranches' Surplus that those below the venue VWAP hold, and the line holds no tranche's dollars"
```

## Filtering, paging, export

Eight methods carry the controls under the table.

| Method | What it does |
| ------ | ------------ |
| `_populate_filter_options` | Fills the exchange, symbol and side pickers from the rows in hand |
| `_apply_filters` | Narrows the set |
| `_reset_filters` | Restores the full set |
| `_current_filters` | Reports the active state |
| `_remember_to_bound`, `_to_bound_ts` | Hold the upper date bound across a refresh |
| `_render_page`, `_prev_page`, `_next_page` | Page the result |
| `_export_csv` | Writes the current selection out |

Export CSV writes each row's Bot field by the rule the Bot column draws with
(`src/exchange/history_read_contract.py, in csv_rows`). The file and the table
name the same bot.

`src/gui/history_tab.py, in HistoryTab._export_csv`

```python
w = csv.writer(f)
w.writerow(hrc.CSV_HEADER)
w.writerows(hrc.csv_rows(self._filtered, self._bot_manager))
```

## Where the cell values come from

One function returns the rendered page: the rows plus the pager state. It reads the logs only for a caller that hands it neither join index. The tab hands it both, so drawing a page reads no file, and [when the logs are read](#when-the-logs-are-read) says when the tab reads them.

`src/exchange/history_read_contract.py, in build_page`

```python
def build_page(
    filtered: list[dict],
    page: int = 0,
    bot_manager: Any = None,
    gate_index: Optional[dict] = None,
    voting_index: Optional[dict] = None,
) -> HistoryPage:
    """One rendered page: the ``HistoryRow`` list plus the pager state.

    ``build_join_indexes`` runs when neither index is supplied, and it is the
    only disk read on this path.
    """
```

Thirteen columns each yield one cell carrying a value, its text, its colour and
its tooltip. BUY draws green and SELL red.

`src/exchange/history_read_contract.py, in COLUMNS`

```python
COLUMNS: tuple[HistoryColumn, ...] = (
    HistoryColumn(0, "timestamp", "Timestamp (UTC)"),
    HistoryColumn(1, "exchange", "Exchange"),
    HistoryColumn(2, "symbol", "Symbol"),
    HistoryColumn(3, "bot", "Bot"),
    HistoryColumn(4, "side", "Side"),
    HistoryColumn(5, "amount", "Amount"),
    HistoryColumn(6, "price", "Price"),
    HistoryColumn(7, "cost", "Cost USD"),
    HistoryColumn(8, "fee", "Fee"),
    HistoryColumn(9, "trade_id", "Trade ID"),
```

Grade, Gates and Voting close the set. The order is fixed newest first, and
nothing re-sorts.

`src/exchange/history_read_contract.py, in ROW_ORDER`

```python
ROW_ORDER = "timestamp_desc"
"""Newest first. ``fetch_all_history_chunked`` sorts ``reverse=True``,
``HistoryTab`` calls no ``setSortingEnabled``, and nothing re-sorts."""
```

The Bot column names the bot that booked the order. Before a market's first stored piece, an order on a market a bot trades on the order's own exchange reads as that bot's (`src/exchange/history_store.py, in market_rows`).

A bot that trades the same symbol on another exchange is never named, and every other order reads `no bot` (`src/exchange/history_read_contract.py, in row_bot_label`).

`src/exchange/history_helpers.py, in resolve_bot_id_for_row`

```python
market = (str(row.get("exchange", "") or ""), str(row.get("symbol", "") or ""))
for bot in _bots_of(bot_manager):
    if market_of(bot) == market:
        return str(getattr(bot, "bot_id", "") or "")
return ""
```

The table renders those fields and derives none of them. A cost, a grade, a
colour or a gate light on screen is always the contract's answer, so no second
copy of History grows behind the renderer.

The footer's two strings follow the same rule. The contract declares the page
counter and the summary line, and the tab calls the contract for both, so one
arithmetic produces each string for every surface that draws it.

`src/exchange/history_read_contract.py, in page_label`

```python
def page_label(page: int, total: int) -> str:
    """The footer's page counter, or "No matches" when ``total`` is zero."""
    if total == 0:
        return "No matches"
    page = clamp_page(page, total)
    return f"Page {page + 1} / {page_count(total)} ({total} fills)"
```

The summary line counts the trades shown against the fills loaded, both sides with their dollar totals, the trades no bot made, and the age of the last fetch. It counts one trade per venue order, and where the orders hold more fills it shows the trades and the fills as two figures (`src/exchange/history_read_contract.py, in summary_text`).

## Trade grading

The grader scores a trade that has already happened. It never feeds a trading
decision, it never tunes a parameter, and no gate consults it. The same inputs
always give the same grade.

Four axes are scored. An axis with no input is skipped: it neither credits nor
penalises, and the overall number is the unweighted mean of the rest.

`src/trading/trade_grader.py, in grade_trade`

```python
def grade_trade(record: TradeRecord, ctx: PriceContext) -> TradeGrade:
    """Grade one ``record`` against its ``ctx``.

    ``TradeGrade.overall_numeric`` is the unweighted mean of the sub-scores
    whose inputs were present, or 0.5 when no axis could be scored.
    """
    exec_score, exec_bps = _score_execution(record, ctx)
    timing_score, mfe, mae = _score_timing(record, ctx)
    strategic_score, sb_delta = _score_strategic(record, ctx)
    outcome_score, realized = _score_outcome(record, ctx)
```

| Axis | What it reads | What a 1.0 means |
| ---- | ------------- | ---------------- |
| Execution | fill price against the reference price at decision time | no slippage |
| Timing | the favourable excursion against the adverse one over the following candles | the trade went far more right than wrong before it closed |
| Strategic | the asset's discipline ratio before the trade against after it | the trade moved the ratio the operator's way |
| Outcome | realised profit per unit | a clear gain |

The regime tag reaches the grade and its rationale, and gets no score of its own.
`grade_trades` runs the batch.

The scale is 0.0 to 1.0, not 0 to 100, and the mean becomes a letter at fixed
boundaries.

`src/trading/trade_grader.py, in _letter_from_numeric`

```python
def _letter_from_numeric(num: float) -> str:
    """Map ``num`` in [0.0, 1.0] to ``A+``, ``A``, ``B``, ``C``, ``D`` or ``F``."""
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

A trade with no input on any axis scores 0.5 and reads D, not ungraded. A column
of Ds can mean poor trades, or price context that never arrived.

## Gate analysis

Each trade joins to its bot's nearest gate entry. Four helpers in
`src/exchange/history_helpers.py` do the join.

The join reads the bot that booked the trade, else the bot that trades its
symbol on its own exchange (`src/exchange/history_helpers.py, in resolve_bot_id_for_row`).

| Helper | What it does |
| ------ | ------------ |
| `build_page_gate_index` | Buckets the gate log entries by bot id and minute |
| `lookup_gate_entry` | Picks the closest entry to a trade |
| `gate_cell_text` | Renders the cell text |
| `gate_cell_tooltip` | Renders its tooltip |

One threshold decides what counts as a match, and a trade with no entry inside
it reads "no record" in the cell. Nothing measures coverage across a window.

`src/exchange/history_helpers.py, in JOIN_TOLERANCE_SECONDS`

```python
JOIN_TOLERANCE_SECONDS = 60.0
"""Largest gap ``_best_entry_within_window`` accepts between a trade and a log
entry, and the backdate the index builders apply to ``since``."""
```

`build_page_voting_index` and `lookup_voting_entry` do the same for the
indicator voting snapshot behind each trade.

### The lights

The Gates cell opens with the blocker text, then the lights. One vocabulary holds
eighteen of them: the ten scrum gates TGT, INT, BB, FIRE, TA, LS, TRND, HTF, CB and
OTD, then the eight fold gates BB, MID, TA, LS, CEIL, HTF, CB and OTD. Each light
draws under its own label, and each bank ends with an S or an F marker. Each
light carries its bank, its label, its state and its colour, and no Qt type
crosses that boundary (`src/trading/gate_vocabulary.py, in gate_light_row`).

`src/trading/gate_vocabulary.py, in _GATE_ORDER_FOLD`

```python
_GATE_ORDER_FOLD: tuple[str, ...] = (
    "BB",  # BB-above-lower-detect
    "MID",  # fold_ok_midline=False
    "TA",  # TA-not-bearish
    "LS",  # landing-strip override
    "CEIL",  # position ceiling
    "HTF",  # HTF-bearish
    "CB",  # circuit breaker
    "OTD",  # opposing-trade-distance hysteresis
)
```

Six states paint in five colours. Green is passed, red the gate that blocked,
amber not armed for another reason, and grey not evaluated at this candle. Cyan is
a landing-strip override, or a gate whose refusal an override replaced.

`src/trading/gate_vocabulary.py, in LIGHT_COLORS`

```python
LIGHT_COLORS: dict[str, str] = {
    "override": "#22d3ee",
    "overridden": "#22d3ee",
    "not_evaluated": "#333340",
    "blocked": "#ff3366",
    "passed": "#00cc55",
    "not_the_blocker": "#c8901e",
}
```

The blocker text and the light banks share the one cell. The Qt table writes the
text once, into the lights cell's own label, and leaves the table item under that
cell blank. A row whose gate log holds no entry has no lights cell, and there the
table item carries the `no record` text itself.

The Simulator's gate cell and this table read the same labels and the same
blocker prefixes. A gate added on one cannot be missing from the other, so the
Simulator compares the same gates this table shows.

### When the logs are read

The tab reads the gate log and the voting log once each time rows land. The read
waits until the first page draws, then runs in steps of about 8 ms on the window
thread. Drawing a page and pressing Prev or Next read the indexes already in hand
and touch no file.

`src/gui/history_tab.py, in HistoryTab._start_join_index_build`

```python
def _start_join_index_build(self) -> None:
    """Run ``join_steps`` over ``_all_trades``; ``_on_join_indexes_ready``
    takes the newest build's answer.

    ``_render_page`` then reads the held indexes, so no page draw and no
    pager press touches disk.
    """
```

The read keeps only the minutes a cell can ask for. A lookup reads a trade's
own minute and the two beside it, so an entry in any other minute can never
reach a cell and is not held.

`src/gui/history_tab.py, in join_bucket_keys`

```python
def join_bucket_keys(rows: list, bot_manager) -> set:
    """The ``(bot_id, minute)`` keys the gate and voting lookups can reach.

    ``lookup_gate_entry`` reads a row's own minute and the two beside it, so an
    index holding only these keys answers every lookup identically.
    """
```

## The renderer

Two table classes answer the History table. The React table draws the rows inside
the Chromium that PySide6 ships, and the Qt table draws them with a Qt table
widget. A build stamped for Qt gets the Qt table, and every other build gets the
React table (`src/gui/history_table_variant.py, in history_table_class`).

The Qt table takes no theme, because its chrome comes from the application
stylesheet. The React table builds its page in a theme. The tab hands a theme to
neither.

`src/gui/history_qt_table.py, in HistoryQtTable.__init__`

```python
        def __init__(self, parent=None) -> None:
            super().__init__(parent)
            self.setAccessibleName("Qt History Table")
            self._last_model: dict = {}
```

## The rows the Charts tab reads

Each time rows land, the tab sends them on one signal, with no conversion. The
Charts tab connects to it and redraws the trade marks of the market it shows
(`src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._draw_history`).

`src/gui/history_tab.py, in HistoryTab.history_refreshed`

```python
history_refreshed = Signal(object)
```

## Paper History

The manual's part list names a Paper History Tab beside this one. No module
builds it. The Paper tab keeps its own log, and no screen reads it as history.
See [paper-trader.md](paper-trader.md).

## Bridge

Three methods serve this screen.

| Bridge method | Serves |
| ------------- | ------ |
| `history.view_model` | The whole screen, assembled from the read contract |
| `history_tab.chrome` | The surrounding controls |
| `react_history_panel.state` | The table |

Three renderer files draw it: `history_tab.js` for the chrome, then
`history_panel.js` and its stylesheet for the table.

## The trade historian's own fetch

Refresh is not the only thing that asks the venue for fills. A launch also
runs the trade historian, once for every market in the fleet, and the
historian calls the venue directly rather than through the connector's
paced read path.

`src/core/trade_historian.py, in TradeHistorian._fetch_sync`

```python
trades = self._exchange.fetch_my_trades(symbol, limit=limit) or []
```

The fills the historian reads go into the stored trade record, as a read that claims no span in full. Its Console line names the orders and the fills as two figures where they differ (`src/exchange/ccxt_connector.py, in CCXTConnector._store_history_scan`).

### The published limit

Coinbase publishes the limit for the private fills endpoint as ten requests
per second per profile, with bursts up to twenty. One fetch every hundred
milliseconds sits on that published figure, and the platform derives the
interval from it rather than picking a number.

`src/core/trade_historian.py, in HISTORY_FETCH_INTERVAL_S`

```python
PUBLISHED_FILLS_RPS = 10.0
HISTORY_FETCH_INTERVAL_S = 1.0 / PUBLISHED_FILLS_RPS
```

The gate is one object for the whole program, so every market's fetch
queues behind the last one. A second connector's threads wait their turn
in the same queue, which keeps the request rate at the published figure
however many connectors a launch builds.

`src/core/trade_historian.py, in _FETCH_GATE`

```python
_FETCH_GATE = _HistoryFetchGate(HISTORY_FETCH_INTERVAL_S)
```

### A refused fetch

A venue can refuse for reasons the platform does not control, so a refusal
is tried again. The historian uses the retry the exchange paths already
share: three attempts, doubling the wait each time, and only for the error
classes that name a transient condition.

`src/core/trade_historian.py, in HISTORY_FETCH_ATTEMPTS`

```python
HISTORY_FETCH_ATTEMPTS = 3
HISTORY_RETRY_BASE_DELAY_S = 1.0
```

A refusal is the venue answering normally, so it records nothing about the
connection. Nothing on this path writes the lost-connection state that
turns a venue's row red in Settings, and that state keeps its one writer in
the credential validator.

`src/exchange/credential_state.py, in record_connection_lost`

```python
def record_connection_lost(
    exchange_id: Any, when: Any = None, path: Any = None
) -> bool:
```

Once every attempt is spent the market gets no history, and the line above
the table says so with the count.

`src/core/trade_historian.py, in MISSING_HISTORY_FORMAT`

```python
MISSING_HISTORY_FORMAT = (
    "Trade history missing for {refused} of {scanned} markets — "
    "the venue refused the fetch."
)
```

The Qt tab adds that line to the summary it gets back, so while a fetch stands
refused the summary reads longer on the Qt tab than on the React panel.

`src/gui/history_tab.py, in HistoryTab._paint_chrome`

```python
missing = self.missing_history_status()
self._set_status(f"{summary}  {missing}" if missing else summary)
```

Back to [the subsystem index](README.md).
