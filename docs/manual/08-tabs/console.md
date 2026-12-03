# Console

Reference. A raw log tail in the upper pane and the emitter signal stream
in the lower one.

## What builds it

`ConsoleTabMixin._build_console_tab` in `src/gui/main_tabs/console_tab.py`
builds both panes into a vertical splitter, weighted three to two, and starts
three timers.

The builder does not hold the panes. It asks `variant_surface` for the tab
class, takes the parts off it, and adds it to the tab row.

`src/gui/main_tabs/console_tab.py` — `ConsoleTabMixin._build_console_tab`

```python
tab = surface_class(CONSOLE)()
self._console_tab = tab
self._console = tab.log_pane
self._signal_view = tab.signal_view
self._console_pause_btn = tab.pause_button
self._console_pause_indicator = tab.pause_indicator
```

Two classes answer that call. `ConsoleQtTab` builds the Qt panes, the control
bar and the vertical splitter. `ConsoleReactTab` holds the same six parts and
draws all of them in one web view. React is the running choice.

`src/gui/variant_surface.py` — the two loaders for the Console

```python
def _qt_console() -> type:
    """Import and return the Qt Console tab."""
    from .qt_console_tab import ConsoleQtTab

    return ConsoleQtTab


def _react_console() -> type:
    """Import and return the React Console tab."""
    from .react_console_tab import ConsoleReactTab

    return ConsoleReactTab
```

`_start_console_timers` starts two timers, the signal drain and the console
health. The pause refresh timer is built with the tab and started by the pause
action.

`src/gui/main_tabs/console_tab.py` — `ConsoleTabMixin._start_console_timers`

```python
self._signal_timer = QTimer(self)
self._signal_timer.setInterval(surface.DRAIN_INTERVAL_MS)
self._signal_timer.timeout.connect(self._drain_signals)
self._signal_timer.start()
```

## Upper pane: the Python log

The upper pane is a read-only text view capped at two thousand blocks, which is
what bounds its memory.

`src/gui/main_tabs/console_tab.py` — `ConsoleTabMixin._build_console_tab`

```python
self._console = QPlainTextEdit()
self._console.setReadOnly(True)
self._console.setFont(QFont("Consolas", 9))
```

`ConsoleQtTab` builds that view. Under React the same calls land on `PagePane`,
which holds the blocks and pushes them to the page.

The pushes of one event-loop turn coalesce into one. `redraw` starts a
zero-interval single-shot timer and `_push_now` builds the payload and pushes
it once when the timer fires, so a signals drain that appends 200 rows pushes
the page once rather than 200 times. Measured on a Portfolio Battery walk,
whose gate chain fires the TA engine's thirteen postcondition pins per
evaluation into the drain: with a push per append the walk thread reached
5,000 bars in 257 seconds while the GUI thread rebuilt the page per row; with
the pushes coalesced, 14 seconds.

`src/gui/react_console_tab.py` — the coalesced push

```python
        def redraw(self) -> None:
            """Ask for one push of both panes on the next event-loop turn; the
            asks of one turn coalesce into one ``_push_now``."""
            if not self._redraw_timer.isActive():
                self._redraw_timer.start()
```

`src/gui/qt_console_tab.py` — `ConsoleQtTab.__init__`

```python
self.log_pane = QPlainTextEdit()
self.log_pane.setReadOnly(True)
self.log_pane.setFont(
    QFont(surface.PANE_FONT_FAMILY, surface.PANE_FONT_POINT_SIZE)
)
self.log_pane.setMaximumBlockCount(surface.PANE_MAX_BLOCKS)
```

A log handler formats each record and hands the line to a relay. The relay
carries it over a Qt signal to the thread that constructed it and paints it
there, so a log call from any thread reaches the pane without touching the
widget from that thread. Colour follows the level, and a message holding the
phrase `INDICATOR PANEL` paints in the accent colour.

The handler attaches at two points, and both are needed because the logging
engine clears propagation on the application logger.

`src/gui/main_tabs/console_tab.py` — `ConsoleTabMixin._build_console_tab`

```python
logging.getLogger().addHandler(qt_handler)
logging.getLogger("acervator").addHandler(qt_handler)
```

The builder reads those two names from the surface and adds the tab's own
handler to each.

`src/gui/main_tabs/console_tab.py` — `ConsoleTabMixin._build_console_tab`

```python
for name in surface.HANDLER_LOGGERS:
    logging.getLogger(name).addHandler(tab.log_handler)
```

### The handler level

The tab sets its own handler to debug and changes no logger's level. An earlier
build raised the root logger and never restored it, which left the whole
application logging at debug volume for the life of the process. Setting the
handler instead keeps the verbosity local to this pane.

`src/gui/main_tabs/console_tab.py` — `ConsoleTabMixin._build_console_tab`

```python
# Two disjoint attach points: `logging_engine` clears `acervator.propagate`.
for name in surface.HANDLER_LOGGERS:
    logging.getLogger(name).addHandler(tab.log_handler)
```

Each tab class sets that level on its own handler, from `HANDLER_LEVEL` in the
surface.

`src/gui/qt_console_tab.py` — `ConsoleQtTab.__init__`

```python
self.log_handler.setFormatter(
    logging.Formatter(surface.LOG_FORMAT, datefmt=surface.LOG_DATEFMT)
)
self.log_handler.setLevel(surface.HANDLER_LEVEL)
```

## Pausing

Pause holds new lines in a bounded buffer. On resume the buffer replays and one
notice names anything the cap dropped, so a gap is never silent.

`src/gui/main_tabs/console_log_handler.py` — `_QtLogHandler.set_paused`

```python
def set_paused(self, paused: bool) -> None:
    """Hold new lines in ``_buffer`` while ``paused``, and drain them on resume.

    A drain that followed a ``_buffer_max`` overflow appends one notice line.
    """
```

`buffered_count` feeds the pause indicator, and Clear empties the pane.

## Lower pane: the Emitter Network

The signal tail drains twice a second and renders the newest two hundred
records. Each line carries a pass marker, a fail marker or a neutral one, then
the signal name, the site, the actual value and the expected one. Records the
slice drops are counted and announced with a gap marker drawn above the slice.

`src/gui/main_window.py` — `_drain_signals`

```python
def _drain_signals(self) -> None:
    """Render sink records past `_signal_seq`, keeping the newest 200."""
```

The drain reads the process sink, the one `get_sink` answers on the GUI
thread. A Simulator run routes its worker thread to the Simulator's own sink
under the sim bucket, so the walk's pins, the TA engine's thirteen
postcondition pins per evaluation among them, no longer reach this pane; the
Simulator's own presses on the GUI thread and the one `sim.sink.routed` row
each run leaves at its end do. See [simulator.md](simulator.md#what-a-run-writes).

`src/core/signal_contract.py` — the sink the drain reads

```python
def get_sink() -> Optional[SignalSink]:
    """The sink the calling thread emits into: its `route_thread` sink when one
    is set, else the process sink."""
```

Seven counters ride along, published every five seconds: the sequence
watermark, drain ticks, records read, records rendered, records the slice
dropped, gap markers drawn, and health ticks seen. Ticks count invocations
rather than records, which is what separates a quiet sink from a stopped timer.

`src/gui/main_window.py` — `_drain_signals`

```python
# Counts invocations, not records: a quiet sink is not a stopped timer.
self._signal_drain_ticks = getattr(self, "_signal_drain_ticks", 0) + 1
```

## Where the lower pane goes

The signal pane belongs to the Status tab once that screen exists. See
[system-status.md](system-status.md).

## Bridge

Two methods serve this screen.

| Bridge method | Serves | Renderer module |
| ------------- | ------ | --------------- |
| `console.tab` | Both panes | `console_tab.js` |
| `console.log_lines` | The log tail | `console_log.js` |

The surface holds the two behaviours the tab owns rather than describes, so
neither is written twice.

| In the surface | Holds |
| -------------- | ----- |
| `ConsolePane` | The same capped block buffer, at the same two-thousand-block limit |
| `SignalLedger` | The same seven counters |
| `format_record` | The same formatter the tab attaches to its handler |

## 2026-09-07 15:58 - no issue recorded - ten single-word tabs, each on its own ground

This tab is focused on displaying Python activity and errors. The lower half, which is displaying the Emitter Network activity, will be migrated to the System Status Tab (under the Watchdog) which is to be built in the near future.

The tab keeps the name Console. It sits last on the bar, on the gold
ground with red text.

The tab builds both panes into a vertical splitter. The upper one is a raw log
tail: a handler formats each record and a relay paints it on the GUI thread,
which lets a log call from any thread reach the pane safely.

`src/gui/qt_console_tab.py` — `ConsoleQtTab.__init__`

```python
self.log_pane = QPlainTextEdit()
self.log_pane.setReadOnly(True)
self.log_pane.setFont(
    QFont(surface.PANE_FONT_FAMILY, surface.PANE_FONT_POINT_SIZE)
)
```

The tab sets its own handler to debug and changes no logger's level; an earlier
build raised the root logger and never restored it.

`src/gui/qt_console_tab.py` — `ConsoleQtTab.__init__`

```python
# The tab sets its own handler's level and leaves every logger level alone.
self.log_handler.setLevel(surface.HANDLER_LEVEL)
```

Pause holds lines in a bounded buffer and announces anything it had to drop.

`src/gui/main_tabs/console_log_handler.py` — `_QtLogHandler.set_paused`

```python
self._paused = bool(paused)
if not self._paused and self._buffer:
    for msg, r, g, b in self._buffer:
        self._append_signal.emit(msg, r, g, b)
    self._buffer.clear()
```

The lower pane is the Emitter Network. It reads the sink twice a second and
renders the newest 200 records with their expected and actual values, keeping
seven counters, which lets a quiet sink and a stopped timer read differently.

`src/gui/main_window.py` — `_drain_signals`

```python
sink = get_sink()
if sink is None:
    return
new = sink.since(getattr(self, "_signal_seq", 0))
```

![The Console tab: the log tail above, the Emitter Network below.](p34-i0.png)

Pause and Clear sit above the upper pane. Pause holds lines in the bounded
buffer and announces anything it had to drop when it resumes. Clear empties the
pane.

Each line in the upper pane carries the time, the level, the logger name and
the message, coloured by level. Three logger names appear in the figure.

React draws this tab. The choice is made in one place, under the screen name
`CONSOLE`. A build stamped for Qt gets the pane set above. Every other build
gets the web one, which holds the whole tab in a single view.

`src/gui/main_tabs/console_tab.py` — `ConsoleTabMixin._build_console_tab`

```python
        from ..variant_surface import CONSOLE, surface_class

        tab = surface_class(CONSOLE)()
        self._console_tab = tab
        self._console = tab.log_pane
        self._signal_view = tab.signal_view
        self._console_pause_btn = tab.pause_button
        self._console_pause_indicator = tab.pause_indicator
```

Both tabs name the same six parts, so the pause, the drain and the health timer
call one set of methods whichever side is built. The pause buffer, the level
colours and the drop notice stay in the one handler both sides attach.

`src/gui/main_tabs/console_log_handler.py` — `_QtLogHandler.__init__`

```python
    def __init__(self, text_edit, painter: Callable[[str, int, int, int], None] = None):
        """Paint into ``text_edit``, or into ``painter`` when one is given."""
```

A line reaches the page as markup the surface writes, with the message escaped,
so a log message holding a tag is shown rather than read as one.

`src/gui/main_tabs/console_tab_surface.py` — `line_html`

```python
def line_html(text: Any, red: int, green: int, blue: int) -> str:
    """One console line as the markup a pane paints it with.

    The text is escaped, so a message holding a tag is shown rather than
    read as markup.
    """
```

| Logger | Writes |
| ------ | ------ |
| `acervator.scrumming` | The bot warnings |
| `acervator.api` | The venue calls |
| `acervator.gui` | The panel feed |

Five levels each carry a colour, and the figure shows three of them: warning,
info and debug, with debug the most muted of the three. A sixth colour follows
the text of the message rather than its level, and it marks the indicator panel
feed.

`src/gui/main_tabs/console_log_handler.py` — the level colours

```python
COLORS = {
    "DEBUG": QColor(ds.TEXT_MUTED),
    "INFO": QColor(ds.TEXT_INACTIVE),
    "WARNING": QColor(ds.WARNING),
    "ERROR": QColor(ds.ERROR),
    "CRITICAL": QColor(ds.MAIN_LOG_CRITICAL),
}
```

Two of those lines are worth reading against the code. The repeated warning
naming a capital-reservation over-commit comes from
`src/trading/capital_reservation.py`, where a claim whose total would pass the
holdings is refused and the existing claims, the request and the holdings are
named. The `FETCH_OHLCV` line names a twelve-indicator engine and lists all
twelve indicators, which is the number the voting engine builds and the number
the Indicator Voting Panel shows.

The lower pane opens with the header `SIGNALS — name · expected · actual`. Each
record draws a pass marker, a fail marker or a neutral one, then the signal
name, the site that emitted it, the actual value and the expected one. A
satisfied expectation is recorded the same as a violated one, which keeps a
call site that never ran distinct from one that always passed.

`src/gui/main_window.py` — `_drain_signals`, the three markers

```python
if r.ok is True:
    mark, colour = "OK  ", ds.SUCCESS
elif r.ok is False:
    mark, colour = "FAIL", ds.ERROR
else:
    mark, colour = "--  ", ds.STATUS_NEUTRAL
```

The site is the file and the line of the frame that made the call, read off the
stack at the moment of emission. It moves whenever the code moves. The numbers
in the figure are the numbers those call sites held on the day of the capture,
not the numbers they hold now.

`src/core/signal_contract.py` — `_caller_site`

```python
def _caller_site(depth: int = 2) -> str:
    """Return `file:line` of the calling frame at the given stack `depth`."""
    try:
        f = sys._getframe(depth)
        return f"{Path(f.f_code.co_filename).name}:{f.f_lineno}"
```


### The two snapshot emitters

Two symmetric records go to the bot log, and the Console tab is where an
operator reads them. A blocked trade and a fired trade write the same shape, so
the log holds both halves of the decision and not only the half that acted.

`src/trading/scrumming/snapshots.py` — `SnapshotEmitterMixin._emit_risk_gate_snapshot`

```python
f"RISK GATE SNAPSHOT [{side.upper()}] "
f"risk_blockers={risk_blockers_sorted} "
f"ticker_last={ticker_last:.6g} "
f"panel={snapshot}"
```

The fired-side companion carries the same prefix shape.

`src/trading/scrumming/snapshots.py` — `SnapshotEmitterMixin._emit_trade_fire_snapshot`

```python
f"TRADE FIRED SNAPSHOT [{side.upper()}] "
f"ticker_last={ticker_last:.6g} "
f"panel={snapshot}{extra_str}"
```

| Method | Line prefix | Written when |
| ------ | ----------- | ------------ |
| `_emit_risk_gate_snapshot` | `RISK GATE SNAPSHOT [SIDE] ` | a risk gate blocks a trade |
| `_emit_trade_fire_snapshot` | `TRADE FIRED SNAPSHOT [SIDE] ` | a scrum or a fold actually fires |

Both lines carry the last ticker price and a panel dictionary holding every
voter's direction, confidence, weight and detail at that moment. The fire
record adds the list of overrides that engaged, so a reader can tell an
override-driven fire from a consensus-driven one without opening anything else.

The two code blocks above and the prefixes in the table are the shape these
lines had before the tick-message rewrite. The current prefixes are
`RISK GATE [SIDE]` and `TRADE FIRED [SIDE]`, and both write the same panel
through one renderer.

| Method | Line prefix | Written when |
| ------ | ----------- | ------------ |
| `_emit_risk_gate_snapshot` | `RISK GATE [SIDE] ` | a risk gate blocks a trade |
| `_emit_trade_fire_snapshot` | `TRADE FIRED [SIDE] ` | a scrum or a fold actually fires |

The panel prints as a count and three direction groups rather than as a
dictionary. A voter's weight is a configuration value that never moves between
ticks, and a neutral voter's confidence is fixed at zero in the indicator code,
so neither reaches the line. Direction, confidence and an indicator's own raw
detail all remain.

`src/trading/scrumming/snapshots.py` — the grouped panel

```python
counts = ", ".join(f"{len(grouped[name])} {name.lower()}" for name in _PANEL_GROUPS)
rows = [f"Panel {counts}."]
for direction, voters in grouped.items():
    voters.sort(key=lambda one: (-one[0], one[1]))
```

True today: the measurement record is not in the tree, and the two figures it
carried are kept here. The dictionary form measured 1,005 to 1,017 characters
across 1,143 recorded snapshots, and the grouped form of the same panel
measures 322.

Three further emitters sit in the same mixin: a trade notification carrying its
own text prefix, a voting-panel snapshot at fire time, and a gate decision at
fire time. The last two emit events rather than text lines, and the Console
tab's signal pane reads them.

### A missing capital reservation in the log

A bot claims the units it is allowed to work with so that a second bot on the
same asset cannot sell them. Four places let a bot carry on when that claim is
not there, and all four now write a warning naming what was lost. They appear in
the upper pane at warning level.

`src/trading/scrumming/execution.py` — the one that bears on a sale

```python
logger.warning(
    "Bot %s sell of %.6f %s is NOT bounded by any other bot's "
    "capital reservation: the pre-check raised %s: %s. A sibling "
    "bot's claim on this asset is invisible to this sell.",
```

The other three name an allocation that is not held aside at admission, an
Extractor whose base currency is empty, and a dollar grant made without an
over-allocation check.

```
src/trading/container/registry.py      at admission
src/trading/extractor_bot.py           at the chunk-rate claim
capital_registry                       at the dollar grant
```

All three of those lines have changed. `capital_registry` is
removed, so no dollar grant is made and that warning can no longer be written.
The admission warning in `src/trading/container/registry.py` is removed as well.
It was never true. A bot claims its own capital on its first tick, through
`CapitalReservationMixin._crr`, so admission writes no claim and nothing is
lost there. The Extractor writes a second warning now, described under the next
heading but one.

### The sale stops when the claim cannot be read

One sentence above is overtaken for the first of the four places, and it stays as
written:

> "Four places let a bot carry on when that claim is not there, and all four now
> write a warning naming what was lost."

The true sentence for the place that bears on a sale: the warning is written and
then the sale is refused. A check that cannot answer is not an allowance, which
is what the open-orders read one screen below already does with a failure of its
own.

`src/trading/scrumming/execution.py` — the refusal that follows the warning

```python
self._emit_trade_notification(
    "SCRUM", "CANCELLED", "capital reservation unreadable"
)
return None
```

Driven on the real sell path with the claim read raising, twice: once on a claim
table holding a quantity that is not a number, and once on a registry that could
not be resolved. Both readings are the record the bot itself emitted.

```
before   SELL signal: 20.000000 @ $100.00000000 (VH:clean, MARKET)
         SCRUM SENT, venue order calls 1
after    SELL REFUSED (capital reservation unreadable)
         SCRUM CANCELLED, venue order calls 0
```

The operator sees a cancelled scrum with its reason in the upper pane, where a
completed sale used to appear.

### A claim file that will not read

A read can fail in two shapes, and only one of them raises. The claim file is
read once, at start-up, by `_load` in `src/trading/capital_reservation.py`. A
file that will not parse is caught there. The table is then empty because
nothing was read, which is not the same as a file holding no claims.

The sale used to go through on that shape. The table read as empty, so
`effective_available` reported the bot's whole holding as free, the pre-check
passed it, and the operator saw a scrum sent.

`effective_available` now refuses to answer instead. It raises
`ClaimsUnreadable`, which the pre-check one screen away already turns into a
refusal. Both shapes of a failed read now end the same way.

Driven on the real sell path, with the claim file on disk holding bytes that
will not parse. Both readings are the record the bot itself emitted.

```
before   SELL signal: 4.000000 @ $100.00000000 (VH:clean, LIMIT)
         SCRUM SENT, venue order calls 1
after    SELL REFUSED (capital reservation unreadable)
         SCRUM CANCELLED, venue order calls 0
```

The refusal names the file and what to do:

> "the claim file reservation_state.json did not read at start-up, so no other
> bot's claim on the asset is known and an empty table here means nothing.
> Repair or move the file and restart"

The writer holds back on the same shape. `_save` will not write a file it could
not read, because writing it would replace the operator's claims with the few
this run happens to know about. It logs an error naming the file and the count
of changes that are not on the disk.

### A claim that never reached the disk

The registry keeps the claim table in memory and writes it to a file. The
writer is `_save` in `src/trading/capital_reservation.py`. A failed write does
not stop the bot. It logs an error that names the file, the reason, and the
count of changes that are not on the disk.

The line that records the claim now carries the answer as well.
`CapitalReservationRegistry.reserve` logs the field `on_disk`. The line is an
error when the value is False, and information when the value is True. Read
the last line, not the first: a claim with `on_disk=False` exists for this run
only, and the next start loses it.

### A claim the bot refuses to place

The bot reads its exchange balance before it claims. The reader is
`_get_cached_exchange_balance` in `src/trading/scrumming_bot.py`. The reader
answers None when the venue call fails.

A balance that did not read is not a balance of zero, and it is not a licence
to claim. `CapitalReservationMixin._ensure_capital_reservation` in
`src/trading/scrumming/capital_reservation_mixin.py` stops on that answer. It
places no new claim. It resizes no standing claim. It writes a warning that
names the bot and the asset, and it tries again on the next call.

#### The Extractor refuses on the same answer

The Extractor reads its base currency the same way. The reader is
`_read_base_holdings` in `src/trading/extractor_bot.py`, and it answers nothing
when the venue call fails.

`set_initial_chunk_rate` stops on that answer. It places no claim, and it writes
one warning at the upper pane that names the bot and the asset. The line reads:

```
Bot <id> could not read its <asset> balance; placing no claim, because no
holdings figure bounds it.
```

The Extractor claims once for each run, so it does not try again on a later
call. A start reads the balance again.

#### The reader names the venue and the error

The refusal above tells you a claim was not placed. It does not tell you which
venue would not answer, or what the venue said. The reader writes that itself,
at warning level, so the whole failure sits on one line in this pane.

`src/trading/scrumming_bot.py` — `_get_cached_exchange_balance`

```
Bot <id> could not read its <asset> balance on <venue> (TimeoutError: the
venue balance endpoint did not answer). No holdings figure bounds a claim, so
no new claim is placed and no standing one is resized. Retrying next call.
```

Warning is the level this pane reads. The program runs its logging at
information level, so a line written below that is dropped before any pane
sees it. A venue that answered zero and a venue that refused used to look the
same here; the line above tells them apart.

Driven with a venue stand-in whose balance call raises, the line was absent
from a reading taken at warning level and present in a reading taken one level
below it. It is now present in both. A neighbouring warning the same bot writes
was present in all four readings, so the reading itself reports.

### The bot named in a refused sale

A sale stops when another bot claims the units. The check is
`effective_available` in `src/trading/capital_reservation.py`, and the caller
is `src/trading/scrumming/execution.py`.

The refusal names the bots that hold the claim and the units each one holds.
Stop a named bot to release its claim: `ScrummingBot.stop` calls
`_release_capital_reservation`. The refusal names no page, because no page
edits this table.

### A claim that expires on its own clock

A bot pulses a heartbeat while it runs. A bot that stops pulsing leaves a
claim that blocks every other bot on the same asset.

`prune_expired` in `src/trading/capital_reservation.py` drops a claim after
`HEARTBEAT_TTL` seconds of silence, which is 120. `_prune_on_schedule` runs it
once every HEARTBEAT_INTERVAL seconds, which is 30. Two methods call it:
`effective_available`, before it answers, and `heartbeat`, after it stamps.
A running bot stamps first, so it never drops its own claim. No setting
changes either interval.

## 2026-09-23 - #34 - the drained record carries three more fields

`SignalSink.emit` in `src/core/signal_contract.py` stamps `cadence`, `budget_s`
and `tab` on every record. The drain reads the same records, so every record
this pane renders carries them. See
[system-status.md](system-status.md) for what each field holds.

### What the pane draws after the three fields land

The rendered line does not change. `_drain_signals` in
`src/gui/main_window.py` reads five attributes off each record: `ok`, `name`,
`site`, `actual` and `expected`. None of the three new fields is one of them.

`src/gui/main_window.py` - `_drain_signals`, the five it reads

```python
view.appendHtml(
    f'<span style="color:{colour}">{mark}</span> '
    f'<span style="color:{ds.MAIN_LOG_NAME}">{_esc(r.name)}</span>'
    f'<span style="color:{ds.MAIN_LOG_SITE}"> {_esc(r.site)}</span>'
)
```

The seven counters do not change either. They count drain ticks, records read
and records rendered, and no counter reads a field of the record.

## 2026-10-20 - #1392 - a gate refusal reads REFUSED, once a candle

### The stage word

A trade notification carries a stage. `_emit_trade_notification` in
`src/trading/scrumming/snapshots.py` writes it after the pair, and
`stage_color` in `src/gui/main_tabs/status_log_surface.py` paints the line by
reading it back out.

Three stages are passed anywhere in the tree.

| Stage | What the bot did |
|---|---|
| `SENT` | an order is about to reach the venue |
| `FILLED` | the venue reported the fill |
| `REFUSED` | a gate stopped the trade and no order was sent |

Ten sites used to pass `CANCELLED`. Every one of them is reached before
`guarded_place_order`, so no order existed at any of them and nothing was
pulled. `grep -rn '"CANCELLED"' src/trading/` now returns nothing.

`STAGE_COLORS` in `src/gui/main_tabs/status_log_surface.py` names `REFUSED`, so
the pane paints it from the table rather than from
`STAGE_DEFAULT_COLOR`. The colour is the same colour `CANCELLED` drew.

Two sentences and two readings above are overtaken. Quoted whole:

> "The operator sees a cancelled scrum with its reason in the upper pane, where
> a completed sale used to appear."

```
after    SELL REFUSED (capital reservation unreadable)
         SCRUM CANCELLED, venue order calls 0
```

True today: the operator sees a refused scrum with its reason in the upper
pane, and the second line of both readings is
`SCRUM REFUSED, venue order calls 0`. The code block one screen above, quoted
whole:

```python
self._emit_trade_notification(
    "SCRUM", "CANCELLED", "capital reservation unreadable"
)
```

True today, the same call:

```python
self._emit_trade_notification(
    "SCRUM", "REFUSED", "capital reservation unreadable"
)
```

### One line per reason per candle

`tick` evaluates every gate on every pass, and a pass happens every few
seconds. On a five-minute timeframe the band position cannot move between most
of those passes, so a refusal used to be announced again with identical
numbers each time.

`_refusal_is_new` in `src/trading/scrumming/execution.py` decides whether an
evaluation is news. It answers yes on the first call for a reason, on a candle
different from the one the last call saw, when no candle is known, and when the
price differs by `REFUSAL_HOLD_MOVE_FRACTION` from the price the previous call
carried. Every verdict in `tick`'s scrum and fold chain now asks it before it
writes anything.

The refusal itself is untouched. The gate refuses on the same inputs at the
same threshold, and only the announcement is held.

Driven on the real `tick`, a bot built from invented configuration, 20 passes
with the candle tape held still.

```
                                     before   after
refusal lines in bot.log                 20       1
trade notifications                      20       1
venue order calls                         0       0
```

The bot sitting in a refusal stays visible. Each new candle carries one line,
and a price move inside a candle re-opens the announcement on the next pass.

```
20 passes, nothing moving               before 20 lines    after 1 line
the candle rolls, nothing else moving   before 1 line      after 1 line
the band moves inside one candle        before 1 line      after 1 line
the band crosses the detect line        before 0 lines     after 0 lines, the trade fires
```

The gate's own reading was taken on a fresh bot at each of 30 band positions
from 0.39 to 0.92, before and after: `_last_bb.bb_position`,
`_bb_detect_thresholds` in `src/trading/scrumming/circuit_breakers.py`,
whether the position is at or above the upper threshold, and the count of venue
order calls. All 30 rows read the same both times. The gate closes from 0.390
through 0.873 with no order call, and opens from 0.889 through 0.920.

### What is not held back

Four lines a pass are written with no guard: `DELTA`, `TA VOTE`,
`BB PRIORITY SKEW` and `BULLSEYE UPPER`. They report the tick's state rather
than a verdict. `FOLD HOLD (Position Ceiling)` is bounded by a counter of its
own, one line per sixty passes, and `SCRUM SERVED BY STACK` and
`HEDGE REBALANCE` each follow an action that happened once.

## 2026-10-21 - #1392 - the state lines take the same guard

One sentence above is overtaken. Quoted whole:

> "Four lines a pass are written with no guard: `DELTA`, `TA VOTE`,
> `BB PRIORITY SKEW` and `BULLSEYE UPPER`."

True today: those four lines ask `_refusal_is_new` before they write, as the
verdicts do. Two more lines of the same kind went in with them. `READ` is the
same report on the other side of the scrumming interval, written by the same
branch of `tick`. `BULLSEYE LOWER` is the same line on the other band, written
by `_tick_bullseye_notices` beside its upper twin. The rest of that sentence's
paragraph stands: `FOLD HOLD (Position Ceiling)` is bounded by a counter of its
own, and `SCRUM SERVED BY STACK` and `HEDGE REBALANCE` each follow an action
that happened once.

Now: the tick no longer writes `SCRUM SERVED BY STACK`. An armed scrum sells
the Target Delta, and activated Stack Tranches stay queued
(`src/trading/scrumming_bot.py, in ScrummingBot.tick`).

**The words "and activated Stack Tranches stay queued" in the Now line above are
overtaken.** They are not edited and not removed.

Now: each settled piece of an armed scrum spends the Internal-mode Stack
Tranches at or under its price, and the log writes one
`STACK TRANCHE <index> SPENT BY THE SCRUM` line for each one it spends
(`src/trading/scrumming_bot.py, in ScrummingBot._spend_rungs_by_sale`).

### What each line keys on

A refusal has one reason. A state line reports a reading that moves on every
pass, so a key carrying the reading would be a new key each pass, the guard
would answer new every time, and nothing would change. No key here carries a
price, a confidence, a delta or a band position.

Each key is a fixed prefix plus the categorical state the line's own words
already name, so a flip of that state re-announces at once.

| Line | Key | Values it can take |
|---|---|---|
| `DELTA` | `state_delta_<pos\|neg>` | 2 |
| `READ` | `state_read` | 1 |
| `TA VOTE` | `state_ta_vote_<direction>` | 3 |
| `BB PRIORITY SKEW` | `state_bb_skew_<scrum\|fold>` | 2 |
| `BULLSEYE UPPER` | `state_bullseye_upper_<wick\|close>` | 2 |
| `BULLSEYE LOWER` | `state_bullseye_lower_<wick\|close>` | 2 |

Twelve keys, every one from a bounded set. A key space that cannot grow with
the reading cannot fall back to announcing every pass.

**Current reading.** The BB priority skew is gone, and so is its line. Two state
lines took its place, under the same guard (`src/trading/scrumming_bot.py, in ScrummingBot.tick`).

| Line | Key | Values it can take |
|---|---|---|
| `ZONE TIMING` | `state_zone_timing_<SCRUM\|FOLD>_<deeper\|slipping>` | 4 |
| `LATE TURN` | `state_late_turn_<scrum\|fold>` | 2 |

**Current reading.** The BULLSEYE UPPER and BULLSEYE LOWER lines are gone.
One line per side reports a read at or past the live band, under the same
guard: the chain armed to fire, the band racing past its normal pace, or the
gate that holds it. A touched side writes no ZONE TIMING line (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_bullseye_notices`).

| Line | Key | Values it can take |
|---|---|---|
| `BULLSEYE FOLD` | `state_bullseye_fold_<fires\|racing\|gate>` | 2, plus one per fold gate |
| `BULLSEYE SCRUM` | `state_bullseye_scrum_<fires\|racing\|gate>` | 2, plus one per scrum gate |

**The values "racing" and "2, plus one per scrum gate" in the BULLSEYE SCRUM row above are overtaken.** They are not edited and not removed.

Now: a scrum at the upper band writes no racing line, because no band-pace gate holds a scrum. Its key takes fires or the name of the gate that holds it, 1 plus one per scrum gate (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_bullseye_notices`).

### What it reads like now

Driven on the real `tick`, a bot built from invented configuration, with the
candle tape held still.

```
                          20 passes      8 passes       8 passes
                          upper band     under interval lower band
                          before after   before after   before after
DELTA                        20     1
TA VOTE                      20     1
BB PRIORITY SKEW             20     1
BULLSEYE UPPER               20     1
READ                                        8     1
BULLSEYE LOWER                                             8     1
records per pass        [7,4,4,…] [7,0,0,…]
ta.voting events          1 each    1 each
venue order calls             0     0        0     0        0     0
```

A parked bot writes its state once and then writes nothing until something
moves. The `ta.voting` event is untouched: it is a structured event the
Indicator Voting Panel reads, it carries a silence budget in
`src/core/emit_contracts.py`, and the run above reads it at one per pass both
before and after. `bot.log` has no entry in that file and so no silence budget,
which is why a quiet pass raises no fault.

### The state still reaches him

```
                          before  after
the candle rolls             1       1      every line, every new candle
the next pass, same candle   1       0      the quiet one
the price moves              1       1      every line, at once
```

The gate did not move. The gate's own reading was taken on a fresh bot at each
of 30 band positions, before and after: all 30 rows read the same both times,
the gate closed from 0.390 through 0.873 with no venue order call and open from
0.889 through 0.920. The 35 message templates in `tick` and the 2 in
`_tick_bullseye_notices` are unchanged, none lost and none gained. The skew
itself still applies on every pass, because `_skewed_confidence_floor` is read
above the line that announces it.

## 2026-10-28 - #1374 - a locked launch starts no bot and the Console says what it waits for

An optional password can seal the saved fleet. A launch that finds that password
set, and holds no key for it, now draws every screen, loads no bot, and writes
one Console line saying the fleet waits on the unlock. A locked launch is not an
error and it writes no fault.

### The three launches

`src/core/state_manager.py, in launch_classification` is the one answer every
launch site reads, so no two sites can decide the lock differently. It reads the
plain-text latch first, through `in latch_on`, and classifies the file through
`in probe` only when that latch is set.

| the saved file | the answer | what the launch does |
| -------------- | ---------- | -------------------- |
| no latch | `open` | restores the fleet and arms the start, as before |
| latch, key held | `unlocked` | the same, with the sealed payload opened |
| latch, no key | `locked` | draws every screen, loads no bot, records why |

Driven on a hand-built fleet of two bots and one wire, the three launches give
three different answers. Pointed at one file instead, all three give `open` and
the reading reports them alike, so the three answers are a reading of the file
and not a fixed result.

### Where the latch is read

`main.py, in main` reads the classification before the fleet-start callback and
before the fallback timer. Both the callback and the timer sit inside one branch
a locked launch never takes, so no bot starts and nothing is scheduled.

```mermaid
flowchart TD
    A[MainWindow built, every screen drawn] --> B[launch_classification]
    B -->|open or unlocked| C[probe reads has_bots]
    C --> D[restore_bots_from_state]
    D --> E{eligible bots}
    E -->|more than none| F[splash callback, with a 9500 ms timer behind it]
    F --> G[run_fleet_sequence start]
    B -->|locked| H[hold_fleet_for_unlock]
    H --> I[one Console line, no bot loaded, no timer armed]
```

The launch with no latch is unchanged. Measured over six saved-file shapes —
no bots, one bot, two bots and a wire, nested lots and tranches, unicode and
floats and nulls, and an unknown top-level field — `in latch_on`, `in probe`,
`in has_saved_state` and `in load_state` answer the same through the files
before this section and the files after it. The control: one wire rate moved
from 25.0 to 26.0 and the same comparison named `load_state` as different, so
the six readings are a comparison that can fail.

### What the Console says

`src/gui/main_tabs/main_window_surface.py` declares every line below, so the Qt
build and the React build draw the same words.

| when | the line |
| ---- | -------- |
| a locked launch | `The saved fleet is sealed. Every screen is open and no bot is loaded. The fleet starts when the unlock password is given.` |
| Start All while locked | the same line, and no bot is taken as eligible |
| a password that does not open | `That password did not open the saved fleet. The fleet stays sealed and no bot is loaded.` |
| a password that opens | `The saved fleet is open: N bot(s) loaded.` |
| the wires that came with it | `N Smart Wire(s) loaded with the fleet.` |

`src/gui/main_window.py, in hold_fleet_for_unlock` writes the first line and
latches the window, and `in run_fleet_sequence` asks `in fleet_locked` before it
reads the fleet at all. Driven with one eligible bot and the window latched, the
sequence answered 0, never read the bot map, and left that line in the Console.
With the same bot and the window not latched it read the bot map and went on
into the start path, so the latch is what stops it.

### The unlock given mid-session

`src/gui/main_window.py, in unlock_fleet` takes the password, and no restart is
needed. The order is fixed: `in unlock` holds the key, `in load_state` opens the
payload, `in restore_bots_from_state` and `in restore_smart_wires_from_state`
put the fleet in the process, and the callback `in set_fleet_start_callback`
holds then runs. `main.py` registers that callback, which asks
`InstanceGuard.evaluate` again with the bots the unlock loaded, because the
launch asked it with a fleet of none.

Driven on the sealed fleet of two:

| the password | the answer | still locked | handed over | the fleet start |
| ------------ | ---------- | ------------ | ----------- | --------------- |
| wrong | False | yes | nothing | did not run |
| right | True | no | both bots and the wire | ran once |

### An unattended restart writes no fault

`src/core/instance_guard.py, in authorise_auto_start` answers
`WITHHELD_FLEET_SEALED` before it reads the ownership decision and before it can
ask for consent, so a machine with nobody at it is never shown a question it
cannot answer. Measured with every log record of the run counted:

| the run | records | faults | consent asked | files written |
| ------- | ------- | ------ | ------------- | ------------- |
| the fleet is sealed | 1 at INFO | 0 | 0 | none |
| the control: consent given, no exclusive handle | 1 at ERROR | 1 | 1 | — |

The control is a condition that genuinely is a fault, and it reads as one
through the same instrument, so the zero above is a reading.

### What a locked launch does not read

A locked launch reads no price. `src/exchange/data_pool.py, in register` has one
caller, `src/trading/bot_container.py, in start`, and
`in refresh_all_tickers` has one caller that walks the fleet's own connectors.
`src/gui/main_window.py, in _pump_currency_rates` and `in _pump_market_pairs_scout`
both read `_exchange_connectors`, and every line that writes that map sits
inside `in _connect_broker_for_bot`, `in _connect_written_crypto_for_bot` or
`in _connect_exchange_for_bot` — each of which takes a bot. No bot, no
connector, no price. A launch with an empty saved file reads no price for the
same reason, so a locked launch reads what a fleet of none reads.

### Not drawn yet

No screen takes the password. `src/gui/settings_dialog.py` owns that screen and
it is not built, so `in unlock_fleet` is reachable from code and not yet from a
keystroke.

The Product Manual PDF rebuild is owed for this page.


## 2026-10-28 - #1374 - the screen that takes the password is built

### Where the sentences about the unlock now read differently

Two readings above describe the build before the screens landed. They stand as
written, and these are the readings that replaced them.

| written above | what it reads now |
| --- | --- |
| "No screen takes the password. `src/gui/settings_dialog.py` owns that screen and it is not built, so `in unlock_fleet` is reachable from code and not yet from a keystroke." | Two screens take it. `src/gui/settings_dialog.py, in _create_fleet_lock_group` draws the Password and Confirm Password rows that set it, and `src/gui/fleet_unlock_dialog.py, in FleetUnlockDialog` takes it back. `in unlock_fleet` is reached from a keystroke |
| "The Product Manual PDF rebuild is owed for this page." | `docs/Acervator-Product-Manual.pdf` is rebuilt in this branch and carries this page |

### Where the unlock screen appears

`main.py, in main` hands `_ask_for_unlock` to the splash's finished hook inside
the branch a locked launch takes, beside `in hold_fleet_for_unlock`. The screen
therefore opens over a window that already drew every tab. Dismissing it leaves
the fleet sealed and the Console line in place, and the Unlock the fleet now
button on the Settings User tab raises the same screen again.

```mermaid
flowchart TD
    A[launch_classification reads locked] --> B[hold_fleet_for_unlock]
    B --> C[one Console line, no bot loaded]
    C --> D[the splash closes]
    D --> E[ask_for_unlock]
    E -->|password given| F[unlock_fleet, the fleet loads]
    E -->|Not now| G[the fleet stays sealed]
    G --> H[Settings, User tab, Unlock the fleet now]
    H --> E
```

### What the screen was measured doing

Driven as a built widget against a sealed fleet of two bots and one wire: the
Unlock button is dead on an empty row; a wrong password answered `refused`, put
the Console's own refusal sentence on the screen, left the fleet sealed and
changed no file; the right password answered `opened` and both bots and the wire
came out of the payload in the same session.

The control for that reading: the same screen pointed at a window answering no
`unlock_fleet` answered `no_window`, reported no unlock, and said so on the
screen. So a reading that reports a reachable screen can also report that no
screen accepts the password.

The words on the screen are the Console's words.
`src/gui/main_tabs/fleet_unlock_surface.py` takes its detail line from
`src/gui/main_tabs/main_window_surface.py, FLEET_LOCKED_TEXT` and its refusal
line from `FLEET_UNLOCK_REFUSED_TEXT`, so the screen and the Console cannot
disagree.

The rows that set the password are on the Settings page. See
[the Settings page](settings.md).


## 2026-10-28 - #1374 - a locked launch reads the prices a screen draws for a market

A locked launch now reads every price a screen draws for a market, not for a
bot. The venue keys are sealed with the fleet, so each of these reads goes
through a route that carries no key.

### Where the sentence about prices now reads differently

The reading above stands as written. This is the reading that replaced it.

| written above | what it reads now |
| --- | --- |
| "A locked launch reads no price." | A locked launch reads three prices: the rate strip, the Charts ATA-SMP list and the Market Inspector scans. The prices that come through a bot or a venue connection wait for the unlock |

### The prices a locked launch reads

The dashboard tick runs every two seconds. While the window is latched, it feeds
the two price screens it owns, and no other launch takes that branch.

```python
if self.fleet_locked():
    self._feed_locked_price_screens()
```

`src/gui/main_window.py, in _feed_locked_price_screens` rebuilds the Charts
ATA-SMP list, fetches the market on screen with no connector, and asks
`in _pump_currency_rates` for the rates.

| the screen | the read | the route, no key |
| --- | --- | --- |
| Live tab, the rate strip, on both builds | BTC/USD and ETH/USD | `src/exchange/currency_rate_monitor.py, in refresh_from_feed`, through `src/paper/live_feed_source.py, in LiveFeedSource.ticker` |
| Charts, the ATA-SMP list | the candles of the market on screen | `src/exchange/chart_data.py, in ChartDataFetcher.fetch`, which reads CoinGecko with no connector |
| Market Inspector, Scan Now and Scan All | each scanned market's candles | `src/gui/main_tabs/market_inspector_surface.py, in sector_candle_read`, the public Coinbase route |

The Market Inspector scans read on a locked launch before this change. The rate
strip and the Charts ATA-SMP list did not.

### The prices that wait for the unlock

| the read | why it waits |
| --- | --- |
| the venue page bot rows, the bulk ticker refresher, the Charts live list, the header strip, the voting panel's votes | each one reads a bot, and no bot is loaded |
| the market pairs scout | it reads its pairs through a venue connection, and only a bot's start opens one |
| Market Inspector, Refresh | its markets are the connected venue's own list, read through a venue connection |

On a locked launch the Refresh line names the seal instead of asking for an
exchange. `src/gui/main_tabs/market_inspector_surface.py,
SEALED_NO_CONNECTORS_TEXT` holds it:

```
The saved fleet is sealed, so no bot has opened a venue connection. Give the password: Settings, User tab, Unlock the fleet now.
```

The Paper and Sim tabs read their own public routes for their own bots, and the
lock seals neither of those fleets.

### What the price readings were measured doing

Driven through the real dashboard tick, with every venue answered by a stand-in
shaped like the public replies the code parses:

```
latched, no bot       rate strip   both prices, on the Qt panel and the React line
                      Charts       96 candles from CoinGecko
                      Scan Now     300 candles from the public route
                      Refresh      the sealed line
not latched, no bot   rate strip   pending, Charts 0 candles, Refresh asks for an exchange
before this change    latched      rate strip pending, Charts 0 candles
```

The unlatched run is the control: the same reading reports the reads that did
not run. A launch with no password reads the same through the files before this
section and the files after it: with a fleet and a connector the tick schedules
the same rate read, and with neither it schedules nothing.

The Product Manual PDF rebuild is owed for this page.


## 2026-10-28 - #1374 - a sealed fleet makes no new bot

While the saved fleet is sealed, New Bot, +Fleet and Adopt make no bot. Each press puts
one box over the window and one line in the Console, and nothing opens and
nothing is written. A bot made then could not be saved, so it would trade with
no record that the next launch could load.

### Where the press stops

`src/gui/main_window.py, in _refuse_while_sealed` is the one place every press
stops. It reads `src/core/state_manager.py, in launch_classification`, which is
the answer every launch site reads and the answer under which each save is
refused.

```python
def _create_bot(self, exchange_id="", defaults_override=None):
    """Open the Bot Creation Wizard; ``defaults_override`` merges in."""
    if self._refuse_while_sealed(exchange_id):
        return
```

| the press | how it reaches the stop |
| --- | --- |
| +Bot, Qt build | `src/gui/widgets/exchange_tab.py, in ExchangeTab.__init__` hands it to `in _create_bot` |
| +Bot, React build | `src/gui/react_exchange_tab.py, in ExchangeTabReact.new_bot` hands it to `in _create_bot` |
| +Fleet, Qt build | `src/gui/widgets/exchange_tab.py, in ExchangeTab.__init__` hands it to `src/gui/fleet_creation.py, in FleetCreationMixin._create_fleet`, which asks the stop before its menu opens |
| +Fleet, React build | `src/gui/react_exchange_tab.py, in ExchangeTabReact.new_fleet` hands it to the same `_create_fleet` |
| Adopt, both builds | `in _adopt_topology_proposal` asks the stop before its confirm box and before its wire snapshot |

These are the only presses that make a live bot. The restore at launch and the
restore at the unlock bring back the saved fleet, and neither runs while it is
sealed. Paper and Sim bots live in their own fleets, and the lock seals neither.

### What he sees

Both builds draw the same box, because one window holds every page in both.
`src/gui/main_tabs/main_window_surface.py` declares the words.

| where | the words |
| --- | --- |
| the box title | Unlock the fleet first |
| the box and the Console line | The saved fleet is sealed. A bot made now could not be saved, so no bot is made. Unlock the fleet first: Settings, User tab, Unlock the fleet now. |

The last sentence takes the button name from
`src/gui/main_tabs/settings_dialog_surface.py, FLEET_LOCK_UNLOCK_BUTTON_TEXT`, so
the route and the button cannot disagree. The API log records one
`BOT_CREATE_REFUSED` line.

### What was measured

Driven with the home redirected, against a sealed fleet of two bots, through the
files before this section and the files after it. The wizard, the pre-flight
check and the venue connect were stand-ins, and every other part was the real
one. No socket left the machine.

| the press | before | after |
| --- | --- | --- |
| + New Bot, Qt build | the wizard built, 1 bot made and not saved, and its Start reached the venue connect | the box and the line; no wizard, no bot, the file unchanged |
| + New Bot, React build | the same | the same |
| Adopt, 2 bots and 1 wire | the confirm box, a snapshot file, 2 bots and 1 wire made and not saved | the box and the line; no confirm box, no snapshot, no bot, no wire |

With no password set, and after an unlock, all three presses made the same bots
through both sets of files, on both builds, and saved them. The control: one
target balance moved from 200 to 201, and the comparison named the bot that
differed.

### An unlock that opens the key and not the fleet

`src/gui/main_window.py, in unlock_fleet` now answers False when the password
opens the key file and the saved fleet does not open with that key. That happens
when the two files come from two different seals, or the fleet file is damaged.
The window stays held, no key is held, and the Console says:

```
That password opened the key file, but the saved fleet did not open with that key. The fleet stays sealed and no bot is loaded.
```

Measured both ways on a key file from another seal. Before, the unlock answered
True, the window let go of the lock, the Console said the fleet was open with 0
bots, and the fleet start ran, while a save still left the file unchanged. After,
the unlock answered False, the window stayed held, and the fleet start did not
run.

### Where an earlier sentence now reads differently

The sentence above stands as written. This is the reading that replaced it.

| written above | what it reads now |
| --- | --- |
| "The Product Manual PDF rebuild is owed for this page." | `docs/Acervator-Product-Manual.pdf` is rebuilt with this section and carries this page |


## 2026-11-17 - a new instance offers a fleet import at launch

A launch that finds no saved fleet now asks what to do. The first-run screen
gives two choices: import a fleet file from any folder, or start a new instance
with no bots. A fleet file moves a set-up instance from one computer to another.

### The launch with no saved fleet

The screen opens once per launch, after the splash closes. It opens only when
the expected place holds no `bot_state.json` and no `bot_state.backup.json`. A
file that is there but does not read, or is sealed, is a fleet, and the screen
does not open over it.

```mermaid
flowchart TD
    A[MainWindow built, every screen drawn] --> B[launch_classification]
    B -->|locked| C[ask_for_unlock]
    B -->|open, saved bots| D[run_fleet_sequence start]
    B -->|open, fleet_on_disk answers False| E[ask_for_import]
    E -->|Import a fleet file| F[import_fleet]
    F -->|refused, one sentence| E
    F -->|plain fleet written| G[restore_bots_from_state, every bot Idle]
    F -->|sealed fleet written| C
    E -->|Start a new instance| H[no bots, nothing written]
```

`main.py, in main` arms the screen on the splash in the same place it arms the
unlock screen and the fleet start:

```python
elif not fleet_on_disk():
    try:
        _splash._on_finished_callback = _offer_fleet_import
    except Exception:
        QTimer.singleShot(9500, _offer_fleet_import)
```

The screen shows the full path of the expected place, because the folder name
starts with a dot and some file browsers hide it. On every system the place is
the `.acervator` folder in the home folder (`src/core/log_paths.py, in
resolve_fleet_path`).

### The two choices on the first-run screen

| the press | what happens |
| --- | --- |
| Import a fleet file... | Opens the system file picker in the home folder. The picked file is checked. A file that passes is copied into the expected place, byte for byte, and the screen closes. A file that fails leaves the screen open with one sentence that says why, so you can pick again or start a new instance. `src/gui/fleet_import_dialog.py, in FleetImportDialog._on_import` |
| Start a new instance | Closes the screen. Nothing is written, and the platform runs with no bots. Escape and the close button do the same. `src/gui/fleet_import_dialog.py, in FleetImportDialog._on_new` |

### What an import checks and carries

The import reads the picked file and, for a sealed fleet, the `master_key.json`
beside it. It reads nothing else, so no settings file and no exchange key comes
across. Each refusal writes nothing, and `src/core/fleet_import.py` declares
every sentence.

| the picked file | the sentence on the screen |
| --- | --- |
| no file at that path | No file was found at the path. |
| a folder | The path is a folder, not a fleet file. |
| a file the system will not read | The file could not be read, with the system's reason. |
| not JSON text | It is not a fleet file, because it does not hold JSON text. |
| JSON that is not one object | It is not a fleet file, because its JSON is not one object. |
| an object with no map of bots | It is not a fleet file, because it holds no map of bots. |
| marked sealed, with no sealed fleet in it | It is marked sealed, but it carries no sealed fleet. |
| a sealed fleet with no key file beside it | It is a sealed fleet, and no `master_key.json` is beside it. |
| a sealed fleet whose key file does not read | It is a sealed fleet, and the `master_key.json` beside it could not be read. |
| the expected place itself | It is the file this instance reads its fleet from. |
| a sealed fleet, with another key file in the expected place | The expected place already holds another master key. |

An import never replaces a file. `src/core/fleet_import.py, in import_fleet`
writes through `src/core/io_utils.py, in atomic_write_bytes`, and the last check
before the file moves into place refuses if a fleet or a key file is now there.
A key file with the same bytes as the one beside the sealed fleet stays as it is,
and only the fleet is written.

### After the import

A plain fleet loads at once. Every bot is restored Idle and none starts, and the
Console says:

```
Imported fleet: N of M bot(s) loaded. Every bot is Idle, and none starts until you start it.
```

A sealed fleet takes the locked launch's path, so the unlock screen opens. The
right password loads every bot Idle, and in that session the unlock starts no
bot. The save that runs every 60 seconds waits while the first-run screen is
open, so it cannot write an empty fleet under it.

The import carries no exchange keys, so Settings lists no exchange for the
imported bots. Their venue page on the Live tab appears at once, and its API
ACCESS REQUIRED line stays until that exchange's keys are saved in Settings.
[A bot whose exchange has no keys](../06-trading-tab.md#a-bot-whose-exchange-has-no-keys)
says what Start and Start All do with these bots.

### What the first-run screen was measured doing

Driven as a built widget on a scratch home folder, with the file picker answered
inside the process. Every fleet file was written by `in save_state`.

| the expected place holds | the screen | an import called anyway |
| --- | --- | --- |
| nothing | opens | the next table |
| a fleet file | does not open | 12 of 12 picks refused, no byte changed |
| only a backup | does not open | 12 of 12 picks refused, no byte changed |
| a fleet file that does not read | does not open | 12 of 12 picks refused, no byte changed |
| a sealed fleet | does not open | 12 of 12 picks refused, no byte changed |
| only a key file | opens | the next table |

| with the screen open | nothing in the expected place | only a key file there |
| --- | --- | --- |
| refused with its sentence, nothing written | 10 of 12 | 11 of 12 |
| imported, the fleet file equal byte for byte | the plain fleet and the sealed fleet, its key file equal too | the plain fleet |

The plain fleet, read back through `in load_state`, gave 2 bots, and
`in restore_bots_from_state` restored both Idle. The sealed fleet read `locked`
after the import. A wrong password did not open it, and the right one loaded
both bots Idle.

The control is the same empty home through the files before this section. It
read `open` and `no_file`, and no module offered a screen. Through these files
the same home drew the screen. These readings were taken on Windows. On macOS
and on Linux, the build checks read the four results in the next table, in
both built variants, each on a scratch home folder.

| the reading, in each built variant | Windows | macOS | Linux |
| --- | --- | --- | --- |
| the screen opens over the main window, and nothing is written before a press | yes | yes | yes |
| a file that is not a fleet: its sentence is read off the screen, and nothing is written | yes | yes | yes |
| a fleet file: the file written has the same SHA-256 as the file picked | yes | yes | yes |
| the main window lists both bots of the file | yes | yes | yes |

Each build check presses the import, answers the system file picker and reads
the screen through the system's accessibility interface. It runs on every
build and every release.

| system | the check | the tool |
| --- | --- | --- |
| Windows | `.github/workflows/windows-build.yml`, in "Press the fleet import in each executable and read what it wrote" | pywinauto, through UI Automation |
| macOS | `.github/workflows/macos-build.yml`, in "Press the fleet import in each bundle and read what it wrote" | osascript, through System Events |
| Linux | `.github/workflows/linux-build.yml`, in "Press the fleet import in each AppImage and read what it wrote" | libatspi, through AT-SPI |

A screen reader reads each sentence on the first-run screen, a refusal
included (`src/gui/fleet_import_dialog.py, in FleetImportDialog._line`).

On the React build, a screen reader reads each bot row's pair and bot id
(`src/gui/web/bot_status_table.js, in rowLabel`), and the bot the voting panel
shows (`src/gui/web/indicator_panel.js, in chosenText`).

## The venue reads a window tick starts

The window ticks each 2 seconds, and a tick can ask a venue for three kinds of data.
One kind is the candles of the chart on screen. One is the two prices of the rate
strip. One is the pairs of each connected exchange. Each kind has a slot, and the
pairs have one slot for each exchange.

A slot has one read on its way at a time. An ask made meanwhile waits, and a newer
ask takes its place. The waiting read starts when the read on its way ends. No tick
ends a read.

`src/gui/read_slot.py, in ReadSlot.ask`

```python
self._close_waiting()
self._waiting = ask
if self._serving:
    return
```

**The words "The window ticks each 2 seconds" above are overtaken.** They are not edited and not removed.

Now: the window redraws once each exchange's 5-second fleet block lands and every bot's check of it is done, 4 seconds at most, so every figure moves at the same moment (`src/gui/main_window.py, in MainWindow._on_fleet_refreshed`). The 2-second timer redraws only while no block landed in the last 10 seconds, as with no live bot running (`src/gui/main_window.py, in MainWindow._refresh_unfed_dashboard`).

```python
if time.monotonic() - self._fleet_refreshed_s > FLEET_REFRESH_LAPSE_S:
    self._refresh_dashboard()
```

A read ends with its answer, with an error or at its limit. One venue call takes 128.4
seconds at most: 102.4 for its turn, 25 for its run and 1 for the hand-off of its
answer. A read has that time for each call it makes.

`src/gui/read_slot.py, in VENUE_CALL_SEC`

```python
VENUE_CALL_SEC: float = (
    READ_TURN_WAIT_SEC + SYNC_CALL_TIMEOUT_SEC + CCXT_TIMEOUT_HEADROOM_SEC
)
```

| the read | its venue calls | its limit |
| --- | --- | --- |
| the chart on screen | the venue, then the public source | 256.8 seconds |
| the rate strip | two prices of each connected exchange | 256.8 seconds for each exchange |
| the pairs of one exchange | one for each 200 pairs | 256.8 seconds without a call that lands |

The pairs read waits for
[the reading of the pairs scout](history.md#the-pairs-the-pairs-scout-asks-for).
That reading makes one call for each 200 pairs. Each call that lands gives the next
one the same time, so a long reading ends by itself.

`src/gui/read_slot.py, in ReadSlot._answer`

```python
while not task.done() and mark != ask.mark():
    mark = ask.mark()
    await asyncio.wait({task}, timeout=ask.limit_sec)
```

A read with no answer at its limit is ended, and the waiting one starts. The upper
pane takes one line that names the read and the limit.

`src/gui/read_slot.py, in ReadSlot._answer`

```python
logger.warning(
    "window read %s gave no answer in %.1fs and was ended",
    self.name,
    ask.limit_sec,
)
```

A window close and a locked fleet end every read. A disconnect ends the reads that can
ask that exchange. Nothing stays on its way and nothing waits. The next tick asks
again, on the connection the window has then.

`src/gui/main_window.py, in MainWindow._end_reads`

```python
for name, held in list(slots.items()):
    if not eid or held.may_ask(eid):
        slots.pop(name).end()
```

The end of a pairs read ends the reading of the scout with it.

`src/gui/main_window.py, in MainWindow._read_market_pairs`

```python
finally:
    book = scout.books.get(eid)
    if book is not None and book.reading is not None:
        book.reading.cancel()
```

A rate monitor that waits for an answer is kept until the answer lands, so the strip
reads that answer.

`src/exchange/currency_rate_monitor.py, in _monitor_has_stopped`

```python
return monitor.snapshot().last_updated > 0 and monitor.has_stopped()
```

The shared rate feed counts as stopped only when no read is on its way and the reads
asked since the last answer have had no answer for one refresh, 60 seconds. A slow read
that is still on its way never counts. A refused read and a read ended at its limit give
no answer.

`src/exchange/currency_rate_monitor.py, in CurrencyRateMonitor.has_stopped`

```python
if self.reading or self._unanswered_since <= 0:
    return False
_now = time.time() if now is None else now
return _now - self._unanswered_since > self._refresh_s
```

A stopped feed is built again, at most once in each cool-off window. The new feed keeps
the last figures and their time, and its `held` field reads True until the next answer
lands. The rate strip names the venue alone, in both builds. A Target A15 or Target A14
cell adds (held) to its figure while `held` reads True.

`src/exchange/currency_rate_monitor.py, in _carry_rates`

```python
replacement.hold_reading(replace(reading, held=True))
```

Two more clocks ask a venue: the confirmation clock of the
[Market Inspector](market-inspector.md) and the one ask of the
[History tab](history.md).

Back to [the subsystem index](README.md).
