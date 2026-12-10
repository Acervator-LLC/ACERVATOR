# Console

Reference. The code behind each pane of this tab, and the log lines the bots and the window write.

This tab is focused on displaying Python activity and errors. The lower half, which is displaying the Emitter Network activity, will be migrated to the System Status Tab (under the Watchdog) which is to be built in the near future.

![The Console tab: the log tail above, the Emitter Network below.](p34-i0.png)

Now: the Status tab is built (`src/gui/main_tabs/system_status_tab.py, in SystemStatusTabMixin._build_system_status_tab`), and the signal tail stays in this tab's lower pane (`src/gui/main_window.py, in MainWindow._drain_signals`).

## What builds it

The builder asks the variant surface for the Console tab class and takes six parts off the tab: the log pane, the signal pane, the Pause button, the pause indicator, the pause refresh timer and the log handler. It attaches the handler, starts two timers and adds the tab to the tab row.

`src/gui/main_tabs/console_tab.py, in ConsoleTabMixin._build_console_tab`

```python
tab = surface_class(CONSOLE)()
self._console_tab = tab
self._console = tab.log_pane
self._signal_view = tab.signal_view
self._console_pause_btn = tab.pause_button
self._console_pause_indicator = tab.pause_indicator
```

Two classes answer that call. The Qt class builds the two panes, the control bar and a vertical splitter weighted three to two. The React class holds the same parts and draws the whole tab in one web view. A build stamped for Qt gets the Qt class, and every other build gets the React class. Both name the same parts, so the pause, the drain and the health timer call one set of methods on either side.

`src/gui/variant_surface.py, in _qt_console`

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

The timer starter runs two timers: the signal drain every half second and the console health every five seconds. It also sets the seven drain counters to zero. The pause refresh timer is built with the tab and runs only while Pause holds the panes.

`src/gui/main_tabs/console_tab.py, in ConsoleTabMixin._start_console_timers`

```python
self._signal_timer = QTimer(self)
self._signal_timer.setInterval(surface.DRAIN_INTERVAL_MS)
self._signal_timer.timeout.connect(self._drain_signals)
self._signal_timer.start()
```

## Upper pane: the Python log

The upper pane is a read-only text view in Consolas at 9 points, with no line wrap. It holds two thousand blocks at most, and that cap bounds its memory.

`src/gui/qt_console_tab.py, in ConsoleQtTab.__init__`

```python
self.log_pane = QPlainTextEdit()
self.log_pane.setReadOnly(True)
self.log_pane.setFont(
    QFont(surface.PANE_FONT_FAMILY, surface.PANE_FONT_POINT_SIZE)
)
self.log_pane.setStyleSheet(surface.PANE_STYLE)
self.log_pane.setLineWrapMode(QPlainTextEdit.NoWrap)
self.log_pane.setMaximumBlockCount(surface.PANE_MAX_BLOCKS)
```

Under React the same calls land on a page pane, which holds the blocks and pushes them to the page. The pushes of one event-loop turn join into one. `redraw` starts a zero-interval single-shot timer, and `_push_now` builds the payload and pushes it once when the timer fires. A drain that appends 200 rows therefore pushes the page once.

`src/gui/react_console_tab.py, in ConsoleReactTab.redraw`

```python
        def redraw(self) -> None:
            """Ask for one push of both panes on the next event-loop turn; the
            asks of one turn coalesce into one ``_push_now``."""
            if not self._redraw_timer.isActive():
                self._redraw_timer.start()
```

A log handler formats each record and hands the line to a relay. The relay carries the line over a Qt signal to the thread that built it, and paints it there. A log call from any thread therefore reaches the pane without touching the widget from that thread. Both tab classes attach the same handler class, so the pause buffer, the level colours and the drop notice sit in one place (`src/gui/main_tabs/console_log_handler.py, in _QtLogHandler`).

The handler attaches to two loggers, the root logger and the application logger. Both are needed, because the logging engine clears propagation on the application logger.

`src/gui/main_tabs/console_tab.py, in ConsoleTabMixin._build_console_tab`

```python
for name in surface.HANDLER_LOGGERS:
    logging.getLogger(name).addHandler(tab.log_handler)
```

### The handler level

The tab sets its own handler to debug and changes no logger's level, so the verbosity stays inside this pane. Each tab class sets that level and the line format on its own handler.

`src/gui/react_console_tab.py, in ConsoleReactTab.__init__`

```python
self.log_handler.setFormatter(
    logging.Formatter(surface.LOG_FORMAT, datefmt=surface.LOG_DATEFMT)
)
self.log_handler.setLevel(surface.HANDLER_LEVEL)
```

### What a line shows

Each line carries the time, the level, the logger name and the message. Three logger names appear in the figure at the top of this page.

| Logger | Writes |
| ------ | ------ |
| `acervator.scrumming` | The bot warnings |
| `acervator.api` | The venue calls |
| `acervator.gui` | The panel feed |

Five levels each carry a colour, and the figure shows three of them: warning, info and debug, with debug the most muted. A message that holds the words INDICATOR PANEL paints in the accent colour, whatever its level.

`src/gui/main_tabs/console_log_handler.py, in _QtLogHandler.COLORS`

```python
COLORS = {
    "DEBUG": QColor(ds.TEXT_MUTED),
    "INFO": QColor(ds.TEXT_INACTIVE),
    "WARNING": QColor(ds.WARNING),
    "ERROR": QColor(ds.ERROR),
    "CRITICAL": QColor(ds.MAIN_LOG_CRITICAL),
}
```

The repeated warning in the figure names a capital-reservation over-commit. The registry refuses a claim whose total would pass the holdings, and names the existing claims, the request and the holdings (`src/trading/capital_reservation.py, in CapitalReservationRegistry.reserve`).

The `FETCH_OHLCV` line in the figure lists the twelve indicators the voting engine builds, the same count the Indicator Voting Panel shows (`src/trading/container/config.py, in PANEL_INDICATOR_COUNT`).

A tag inside a message is shown as written, never read as markup. The Qt pane inserts each log line as plain text. Under React the page pane takes the tags out of a signal line, puts back each escaped character, and keeps the line's first colour.

`src/gui/react_console_tab.py, in PagePane.appendHtml`

```python
def appendHtml(self, markup: str) -> None:  # noqa: N802
    """Append one line of markup, as ``QPlainTextEdit.appendHtml`` does.

    The tags come out and the line keeps the first colour they named.
    """
    self.append_line(surface.line_text(markup), surface.line_channels(markup))
```

## Pausing

Pause and Clear sit above the upper pane. Pause holds both panes: new log lines wait in a bounded buffer, and the signal drain stops. On resume the buffer replays, and one notice names any lines the cap dropped, so a gap is never silent. While Pause holds, the indicator beside it counts the lines in the buffer. Clear empties the upper pane.

`src/gui/main_tabs/console_log_handler.py, in _QtLogHandler.set_paused`

```python
def set_paused(self, paused: bool) -> None:
    """Hold new lines in ``_buffer`` while ``paused``, and drain them on resume.

    A drain that followed a ``_buffer_max`` overflow appends one notice line.
    """
```

## Lower pane: the Emitter Network

The lower pane opens with the header `SIGNALS — name · expected · actual`. The drain runs twice a second and draws the newest 200 records. It counts the records the slice drops, and draws one gap marker above the slice that names them.

Each record draws a pass marker, a fail marker or a neutral one. Then come the signal name, the site that emitted it, the actual value after `got=`, and the expected value after `exp=` where the record holds one. A met expectation is recorded the same as a missed one, so a call site that never ran reads differently from one that always passed.

`src/gui/main_window.py, in MainWindow._drain_signals`

```python
if r.ok is True:
    mark, colour = "OK  ", ds.SUCCESS
elif r.ok is False:
    mark, colour = "FAIL", ds.ERROR
else:
    mark, colour = "--  ", ds.STATUS_NEUTRAL
```

The site is the file and the line of the frame that made the call, read off the stack when the record is made. It moves whenever the code moves, so the line numbers in the figure name the call sites of the build the figure shows.

`src/core/signal_contract.py, in _caller_site`

```python
def _caller_site(depth: int = 2) -> str:
    """Return `file:line` of the calling frame at the given stack `depth`."""
    try:
        f = sys._getframe(depth)
        return f"{Path(f.f_code.co_filename).name}:{f.f_lineno}"
```

The drain reads the sink that `get_sink` answers on the GUI thread, which is the process sink. A Simulator run routes its worker thread to the Simulator's own sink, so the walk's records do not reach this pane. The Simulator's presses on the GUI thread do reach it, and so does the one `sim.sink.routed` record each run leaves at its end. See [simulator.md](simulator.md#what-a-run-writes).

`src/core/signal_contract.py, in get_sink`

```python
def get_sink() -> Optional[SignalSink]:
    """The sink the calling thread emits into: its `route_thread` sink when one
    is set, else the process sink."""
```

The sink also stamps each record with its cadence, its silence budget and its tab (`src/core/signal_contract.py, in SignalSink.emit`). The pane draws none of the three. [The Status tab page](system-status.md) says what each one holds.

Seven counters ride along: the sequence watermark, drain ticks, records read, records drawn, records the slice dropped, gap markers drawn and health ticks seen. The health timer publishes them every five seconds. Ticks count calls, not records, so a quiet sink reads differently from a stopped timer.

`src/gui/main_window.py, in MainWindow._drain_signals`

```python
# Counts invocations, not records: a quiet sink is not a stopped timer.
self._signal_drain_ticks = getattr(self, "_signal_drain_ticks", 0) + 1
```

## Bridge

Two methods serve this screen.

| Bridge method | Serves | Renderer module |
| ------------- | ------ | --------------- |
| `console.tab` | Both panes | `console_tab.js` |
| `console.log_lines` | The log tail | `console_log.js` |

The surface holds the two behaviours the tab owns rather than describes, so neither is written twice.

| In the surface | Holds |
| -------------- | ----- |
| `ConsolePane` | The same capped block buffer, at the same two-thousand-block limit |
| `SignalLedger` | The same seven counters |
| `format_record` | The same formatter the tab attaches to its handler |

## The gate and fire lines

A bot writes its trade lines to its bot log. The Trading Gate Activity pane on the Live tab draws them, as [the two log panes](../06-trading-tab.md#the-two-log-panes) describes, and `diagnostics.log` keeps them (`src/core/logging_engine.py, in LogManager._on_bot_log_bus`). This tab's upper pane shows the Python log lines named below.

Each tick whose gate lights changed writes one GATES line to the bot log. It names each bank as armed, or as blocked with its blocking labels, then the price and the panel's three direction counts. A tick whose lights did not change writes nothing. The same change writes one info line to this tab's upper pane with the lights, both blocker lists and the whole voter panel.

`src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._emit_gate_light_line`

```python
logger.info(
    "Bot %s GATES %s | scrum %s | fold %s | %s",
    self.bot_id[:8],
    key,
    scrum_blockers,
    fold_blockers,
    _panel_line(summary),
)
```

A scrum or a fold that fires writes one TRADE FIRED line to the bot log. It names the side, the price, the side's own decision figures and the voter panel.

`src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._emit_trade_fire_snapshot`

```python
msg = (
    f"TRADE FIRED [{side.upper()}] at ${ticker_last:.8f}. "
    f"{extra_str}"
    f"{_panel_line(summary)}"
)
```

The panel prints as a count and three direction groups, strongest confidence first. A voter's weight is a setting that does not move between ticks, and a neutral voter's confidence is zero, so neither reaches the line. Direction, confidence and each indicator's own raw detail remain.

`src/trading/scrumming/snapshots.py, in _panel_line`

```python
rows = [_panel_counts(panel)]
for direction, voters in grouped.items():
    voters.sort(key=lambda one: (-one[0], one[1]))
    named = ", ".join(text for _, text in voters) or NONE_TEXT
    rows.append(f"{direction.lower()} {named}.")
return " ".join(rows)
```

Three more emitters sit in the same mixin: a trade notification with its own text prefix, a voting-panel snapshot at each fill's booking, and a gate decision at each fill's booking. The last two emit events, not text lines. The snapshot lands in `voting.log` and the decision in the gate log, and [the History tab](history.md#gate-analysis) joins both to each fill.

## Capital reservation lines

A bot claims the units it works with, so that a second bot on the same asset cannot sell them. It places the claim on its first tick and resizes it on later ticks, and admission places none. The claim registry holds the claims in memory and in its claim file (`src/trading/capital_reservation.py, in CapitalReservationRegistry`). Each line below reaches this tab's upper pane.

### A sale whose claim check raises

Before a sale, the bot asks the registry how many units the other bots leave it. Where that check raises, the bot writes one warning and refuses the sale, because a check that cannot answer is not an allowance. The bot log reads `SELL REFUSED (capital reservation unreadable)`, and a SCRUM notification at the REFUSED stage carries the same reason. The warning comes once for each candle, as [one line per reason per candle](#one-line-per-reason-per-candle) describes.

`src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_sell`

```python
logger.warning(
    "Bot %s sell of %.6f %s is NOT bounded by any other bot's "
    "capital reservation: the pre-check raised %s: %s. A sibling "
    "bot's claim on this asset is invisible to this sell.",
```

### A claim file that will not read

The registry reads the claim file once, at start-up. A file that will not parse is caught there, and the table is then empty because the registry read nothing. That is not the same as a file that holds no claims (`src/trading/capital_reservation.py, in CapitalReservationRegistry._load`).

The registry then refuses to answer the sale check, and the sale check turns that into a refused sale. The message names the file and what to do.

`src/trading/capital_reservation.py, in CapitalReservationRegistry.effective_available`

```python
if not self._state_read:
    raise ClaimsUnreadable(
        f"the claim file {self._state_path.name} did not read at "
        f"start-up, so no other bot's claim on {asset} is known and "
        f"an empty table here means nothing. Repair or move the file "
        f"and restart"
    )
```

The writer holds back on the same shape. It writes no file it could not read, because the write would replace the operator's claims with the few this run knows about. It logs an error that names the file and the count of changes that are not on disk (`src/trading/capital_reservation.py, in CapitalReservationRegistry._save`).

### A claim that never reached the disk

A failed write does not stop the bot. The writer logs an error that names the file, the reason and the count of changes that are not on disk.

The line that records a claim names `on_disk`, at error level when the value is False and at information level when it is True (`src/trading/capital_reservation.py, in CapitalReservationRegistry.reserve`).

Read the last such line, not the first. A claim the disk does not hold exists for this run only, and the next start loses it.

### A claim the bot does not place

The bot reads its exchange balance before it claims. A read that fails answers None and writes one warning that names the bot, the asset, the venue and the error. The line tells a venue that refused from a venue that answered zero.

`src/trading/scrumming_bot.py, in ScrummingBot._get_cached_exchange_balance`

```
Bot <id> could not read its <asset> balance on <venue> (TimeoutError: the
venue balance endpoint did not answer). No holdings figure bounds a claim, so
no new claim is placed and no standing one is resized. Retrying next call.
```

A balance that did not read is not a balance of zero, and it is not a licence to claim. The claim step stops on that answer (`src/trading/scrumming/capital_reservation_mixin.py, in CapitalReservationMixin._ensure_capital_reservation`). It places no new claim and resizes no claim the bot holds. A bot that holds no claim yet writes a warning that names the bot and the asset. The step tries again on the next call.

### The Extractor's claim

The Extractor reads its base currency the same way, and the read answers nothing when the venue call fails (`src/trading/extractor_bot.py, in ExtractorBot._read_base_holdings`). The chunk-rate step then places no claim and writes one warning that names the bot and the asset.

`src/trading/extractor_bot.py, in ExtractorBot.set_initial_chunk_rate`

```
Bot <id> could not read its <asset> balance; placing no claim, because no
holdings figure bounds it.
```

The same step writes a warning and runs with no claim when the base currency is empty, and when the claim itself raises. The Extractor claims once for each run, so it does not try again on a later call. A start reads the balance again.

### The bots named in a refused sale

A sale stops when other bots claim the units. The bot log names each bot that holds a claim and the units it holds, and this pane gets one info line with the amount asked and the units left (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_sell`).

Stopping a named bot releases its claim (`src/trading/scrumming_bot.py, in ScrummingBot.stop`). No page edits the claim table, so the refusal names no page.

### A claim that expires on its own clock

A bot pulses a heartbeat while it runs. A bot that stops pulsing leaves a claim that blocks every other bot on the same asset. The registry drops a claim after 120 seconds of silence, and each drop writes one warning (`src/trading/capital_reservation.py, in CapitalReservationRegistry.prune_expired`).

The registry runs that check at most once every 30 seconds. Two methods ask for it: the sale check before it answers, and the heartbeat after it stamps. A running bot stamps first, so it never drops its own claim. No setting changes either interval (`src/trading/capital_reservation.py, in CapitalReservationRegistry._prune_on_schedule`).

## Trade notifications and refusals

These lines go to the bot log and the Trading Gate Activity pane, as [the gate and fire lines](#the-gate-and-fire-lines) describes.

### The stage word

A trade notification carries a stage after the pair (`src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._emit_trade_notification`). The Trading Gate Activity pane paints the line by the stage it names.

| Stage | What the bot did |
|---|---|
| `SENT` | an order is about to reach the venue |
| `FILLED` | the venue reported the fill |
| `REFUSED` | a gate stopped the trade, and no order went out |

The colour table names each of the three stages, and also `PLACED`, which no caller passes. A stage the table does not name paints in the error colour.

`src/gui/main_tabs/status_log_surface.py, in STAGE_COLORS`

```python
STAGE_COLORS = (
    ("FILLED", ds.SUCCESS),
    ("PLACED", ds.WARNING),
    ("SENT", ds.PRIMARY),
    ("REFUSED", ds.ERROR),
)
STAGE_DEFAULT_COLOR = ds.ERROR
```

### One line per reason per candle

The tick evaluates every gate on every pass, many times inside one candle. Each refusal and each state line therefore asks one guard before it writes (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._refusal_is_new`). The guard answers yes on the first call for a reason, on a candle other than the one the last call saw, and when no candle is known. It also answers yes once the price moves a tenth of a percent from the price the last call carried.

The guard holds only the line. The gate refuses on the same inputs at the same threshold, so a bot that sits in a refusal stays visible: each new candle writes the line once more, and a price move inside a candle writes it on the next pass.

`src/trading/scrumming/execution.py, in ExecutionEngineMixin._refusal_is_new`

```python
if held is None or bar <= 0.0:
    return True
held_bar, held_px = held
if held_bar != bar or held_px <= 0.0 or px <= 0.0:
    return True
return abs(px - held_px) / held_px >= REFUSAL_HOLD_MOVE_FRACTION
```

Two lines take a different bound. `FOLD HOLD (Position Ceiling)` keeps a counter of its own and writes once every sixty passes. `HEDGE REBALANCE` follows an action that happens once.

Each settled piece of an armed scrum spends the Internal-mode Stack Tranches at or under its price, as [Stack Tranches](../05-novel-concepts.md#stack-tranches) states. The bot log writes one `STACK TRANCHE <index> SPENT BY THE SCRUM` line for each Stack Tranche it spends (`src/trading/scrumming_bot.py, in ScrummingBot._spend_rungs_by_sale`).

### The state lines

Seven lines report the tick's state rather than a verdict, and each asks the same guard. A key that carried a moving reading would be new on every pass, so no key carries a price, a confidence, a delta or a band position. Each key is a fixed prefix plus the state the line names, so a change of that state writes the line at once.

| Line | Key | Values it can take |
|---|---|---|
| `DELTA` | `state_delta_<pos\|neg>` | 2 |
| `READ` | `state_read` | 1 |
| `TA VOTE` | `state_ta_vote_<direction>` | 3 |
| `ZONE TIMING` | `state_zone_timing_<SCRUM\|FOLD>_<deeper\|slipping>` | 4 |
| `LATE TURN` | `state_late_turn_<scrum\|fold>` | 2 |
| `BULLSEYE FOLD` | `state_bullseye_fold_<fires\|racing\|gate>` | 2, plus one per fold gate |
| `BULLSEYE SCRUM` | `state_bullseye_scrum_<fires\|gate>` | 1, plus one per scrum gate |

The tick writes the first five (`src/trading/scrumming_bot.py, in ScrummingBot.tick`). The two BULLSEYE lines report a read at or past the live band: the chain armed to fire, the band racing past its normal pace, or the gate that holds it (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_bullseye_notices`).

A scrum writes no racing line, because no band-pace gate holds a scrum. A touched side writes no ZONE TIMING line.

A parked bot writes its state once, then nothing until something moves. The `ta.voting` event the Indicator Voting Panel reads is not held. It comes on every pass and carries a silence budget (`src/core/emit_contracts.py, in CONTRACTS`). The bot log has no entry there and so no silence budget, so a quiet pass raises no fault.

## A sealed fleet

An optional password seals the saved fleet. A launch that finds the password set, and holds no key for it, draws every screen and loads no bot. It writes one line saying the fleet waits on the unlock. A locked launch is not an error, and it writes no fault.

### The three launches

One answer decides the lock for every launch site, so no two sites can decide it differently (`src/core/state_manager.py, in StateManager.launch_classification`). It reads the plain-text latch first, and it classifies the file only when that latch is set.

| the saved file | the answer | what the launch does |
| -------------- | ---------- | -------------------- |
| no latch | `open` | restores the fleet and arms the start |
| latch, key held | `unlocked` | the same, with the sealed payload opened |
| latch, no key | `locked` | draws every screen, loads no bot, records why |

### Where the latch is read

The launch reads the classification before the fleet-start callback and before the fallback timer. Both sit inside a branch a locked launch never takes, so no bot starts and nothing is scheduled.

`main.py, in main`

```python
if _fleet_launch == LAUNCH_LOCKED:
    _hold_fleet_for_unlock()
    try:
        _splash._on_finished_callback = _ask_for_unlock
    except Exception:
        QTimer.singleShot(9500, _ask_for_unlock)
elif _autostart_bot_count > 0:
```

### The lines a sealed fleet writes

The window writes these lines to the Trading Gate Activity pane. The locked-launch line also reaches this tab's upper pane at info level (`src/gui/main_window.py, in MainWindow.hold_fleet_for_unlock`). One module declares every line, so the Qt build and the React build draw the same words (`src/gui/main_tabs/main_window_surface.py, in FLEET_LOCKED_TEXT`).

| when | the line |
| ---- | -------- |
| a locked launch | `The saved fleet is sealed. Every screen is open and no bot is loaded. The fleet starts when the unlock password is given.` |
| Start All while locked | the same line, and no bot is taken as eligible |
| a password that does not open | `That password did not open the saved fleet. The fleet stays sealed and no bot is loaded.` |
| a password that opens the key file and not the fleet | `That password opened the key file, but the saved fleet did not open with that key. The fleet stays sealed and no bot is loaded.` |
| a password that opens | `The saved fleet is open: N bot(s) loaded.` |
| the wires that came with it | `N Smart Wire(s) loaded with the fleet.` |

The fleet sequence asks whether the window is latched before it reads the fleet at all, so Start All while locked starts nothing (`src/gui/main_window.py, in MainWindow.run_fleet_sequence`).

### The unlock given mid-session

The window takes the password with no restart (`src/gui/main_window.py, in MainWindow.unlock_fleet`). The order is fixed:

1. The state manager holds the key (`src/core/state_manager.py, in StateManager.unlock`).
2. It opens the payload (`src/core/state_manager.py, in StateManager.load_state`).
3. The bot manager restores the bots and the Smart Wires (`src/trading/bot_container.py, in BotManager.restore_bots_from_state`).
4. The callback the window holds runs (`src/gui/main_window.py, in MainWindow.set_fleet_start_callback`).

The launch registers that callback (`main.py, in main`). The callback asks the instance guard again with the bots the unlock loaded, because the launch asked it with a fleet of none (`src/core/instance_guard.py, in InstanceGuard.evaluate`).

An unlock answers False when the password opens the key file and the saved fleet does not open with that key. That happens when the two files come from two different seals, or when the fleet file is damaged. The window then stays held and holds no key.

### An unattended restart writes no fault

The automatic start answers `WITHHELD_FLEET_SEALED` before it reads the ownership decision and before it can ask for consent (`src/core/instance_guard.py, in authorise_auto_start`). A machine with nobody at it is never shown a question it cannot answer.

### The unlock screen

Two screens take the password. The Settings User tab draws the Password and Confirm Password rows that set it (`src/gui/settings_dialog.py, in SettingsDialog._create_fleet_lock_group`). The unlock screen takes it back (`src/gui/fleet_unlock_dialog.py, in FleetUnlockDialog`).

The launch hands the unlock screen to the splash's finished hook, inside the branch a locked launch takes. The screen therefore opens over a window that already drew every tab. Dismissing it leaves the fleet sealed and the line in place. The Unlock the fleet now button on the Settings User tab raises the same screen again.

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

The Unlock button does nothing while the row is empty. A wrong password answers refused, shows the refusal sentence on the screen, leaves the fleet sealed and changes no file. The right password answers opened, and the bots and the wires load in the same session. A screen whose window cannot unlock answers no_window and says so on the screen.

The screen takes its detail line and its refusal line from the window's own declarations, so the screen and the pane cannot disagree (`src/gui/main_tabs/fleet_unlock_surface.py, in DETAIL_TEXT`). [The Settings page](settings.md) holds the rows that set the password.

### The prices a locked launch reads

A locked launch reads three prices: the rate strip, the Charts ATA-SMP list and the Market Inspector scans. The venue keys are sealed with the fleet, so each of these reads goes through a route that carries no key. The prices that come through a bot or a venue connection wait for the unlock.

While the window is latched, each dashboard redraw feeds the two price screens it owns. It rebuilds the Charts ATA-SMP list, fetches the market on screen with no connector, and asks for the rates (`src/gui/main_window.py, in MainWindow._feed_locked_price_screens`).

`src/gui/main_window.py, in MainWindow._refresh_dashboard`

```python
if self.fleet_locked():
    self._feed_locked_price_screens()
```

| the screen | the read | the route, no key |
| --- | --- | --- |
| Live tab, the rate strip, on both builds | BTC/USD and ETH/USD | `src/exchange/currency_rate_monitor.py, in CurrencyRateMonitor.refresh_from_feed`, through `src/paper/live_feed_source.py, in LiveFeedSource.ticker` |
| Charts, the ATA-SMP list | the candles of the market on screen | `src/exchange/chart_data.py, in ChartDataFetcher.fetch`, which reads CoinGecko with no connector |
| Market Inspector, Scan Now and Scan All | each scanned market's candles | `src/gui/main_tabs/market_inspector_surface.py, in sector_candle_read`, the public Coinbase route |

| the read | why it waits |
| --- | --- |
| the venue page bot rows, the bulk ticker refresher, the Charts live list, the header strip, the voting panel's votes | each one reads a bot, and no bot is loaded |
| the market pairs scout | it reads its pairs through a venue connection, and only a bot's start opens one |
| Market Inspector, Refresh | its markets are the connected venue's own list, read through a venue connection |

A venue connection opens only when a bot connects. Every line that writes the window's connector map sits inside a connect step that takes a bot (`src/gui/main_window.py, in MainWindow._connect_exchange_for_bot`). A window that is not latched and holds no venue connection asks for no rate read (`src/gui/main_window.py, in MainWindow._pump_currency_rates`).

On a locked launch the Market Inspector's Refresh line names the seal instead of asking for an exchange.

`src/gui/main_tabs/market_inspector_surface.py, in SEALED_NO_CONNECTORS_TEXT`

```
The saved fleet is sealed, so no bot has opened a venue connection. Give the password: Settings, User tab, Unlock the fleet now.
```

The Paper and Sim tabs read their own public routes for their own bots, and the lock seals neither of those fleets.

### A sealed fleet makes no new bot

While the saved fleet is sealed, New Bot, +Fleet and Adopt make no bot. Each press puts one box over the window and one line in the Trading Gate Activity pane. Nothing opens and nothing is written. A bot made then could not be saved, so it would trade with no record the next launch could load.

Every press stops in one place, which reads the same answer as every launch site (`src/gui/main_window.py, in MainWindow._refuse_while_sealed`).

`src/gui/main_window.py, in MainWindow._create_bot`

```python
def _create_bot(
    self,
    exchange_id: str = "",
    defaults_override: Optional[dict] = None,
) -> None:
    """Open the Bot Creation Wizard; ``defaults_override`` merges in."""
    if self._refuse_while_sealed(exchange_id):
        return
```

| the press | how it reaches the stop |
| --- | --- |
| +Bot, Qt build | `src/gui/widgets/exchange_tab.py, in ExchangeTab.__init__` hands it to `src/gui/main_window.py, in MainWindow._create_bot` |
| +Bot, React build | `src/gui/react_exchange_tab.py, in ExchangeTabReact.new_bot` hands it to `src/gui/main_window.py, in MainWindow._create_bot` |
| +Fleet, Qt build | `src/gui/widgets/exchange_tab.py, in ExchangeTab.__init__` hands it to `src/gui/fleet_creation.py, in FleetCreationMixin._create_fleet`, which asks the stop before its menu opens |
| +Fleet, React build | `src/gui/react_exchange_tab.py, in ExchangeTabReact.new_fleet` hands it to the same fleet step |
| Adopt, both builds | `src/gui/main_window.py, in MainWindow._adopt_topology_proposal` asks the stop before its confirm box and before its wire snapshot |

These are the only presses that make a live bot. The restore at launch and the restore at the unlock bring back the saved fleet, and neither runs while it is sealed. Paper and Sim bots live in their own fleets, and the lock seals neither.

Both builds draw the same box, because one window holds every page in both.

| where | the words |
| --- | --- |
| the box title | Unlock the fleet first |
| the box and the pane line | The saved fleet is sealed. A bot made now could not be saved, so no bot is made. Unlock the fleet first: Settings, User tab, Unlock the fleet now. |

The last sentence takes the button name from the Settings surface, so the route and the button cannot disagree (`src/gui/main_tabs/settings_dialog_surface.py, in FLEET_LOCK_UNLOCK_BUTTON_TEXT`). The API log records one `BOT_CREATE_REFUSED` line.

## Fleet import at launch

A launch that finds no saved fleet asks what to do. The first-run screen gives two choices: import a fleet file from any folder, or start a new instance with no bots. A fleet file moves a set-up instance from one computer to another.

### The launch with no saved fleet

The screen opens once per launch, after the splash closes. It opens only when the expected place holds no `bot_state.json` and no `bot_state.backup.json`. A file that is there but does not read, or is sealed, is a fleet, and the screen does not open over it.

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

The launch arms the screen on the splash, in the same place it arms the unlock screen and the fleet start.

`main.py, in main`

```python
elif not fleet_on_disk():
    try:
        _splash._on_finished_callback = _offer_fleet_import
    except Exception:
        QTimer.singleShot(9500, _offer_fleet_import)
```

The screen shows the full path of the expected place, because the folder name starts with a dot and some file browsers hide it. On every system the place is the `.acervator` folder in the home folder (`src/core/log_paths.py, in resolve_fleet_path`).

### The two choices on the first-run screen

| the press | what happens |
| --- | --- |
| Import a fleet file... | Opens the system file picker in the home folder. The picked file is checked. A file that passes is copied into the expected place, byte for byte, and the screen closes. A file that fails leaves the screen open with one sentence that says why, so you can pick again or start a new instance. `src/gui/fleet_import_dialog.py, in FleetImportDialog._on_import` |
| Start a new instance | Closes the screen. Nothing is written, and the platform runs with no bots. Escape and the close button do the same. `src/gui/fleet_import_dialog.py, in FleetImportDialog._on_new` |

### What an import checks and carries

The import reads the picked file and, for a sealed fleet, the `master_key.json` beside it. It reads nothing else, so no settings file and no exchange key comes across. Each refusal writes nothing, and `src/core/fleet_import.py` declares every sentence.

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

An import never replaces a file. `src/core/fleet_import.py, in import_fleet` writes through `src/core/io_utils.py, in atomic_write_bytes`, and the last check before the file moves into place refuses if a fleet or a key file is there. A key file with the same bytes as the one beside the sealed fleet stays as it is, and only the fleet is written.

### After the import

A plain fleet loads at once. Every bot is restored Idle and none starts, and the Trading Gate Activity pane reads:

`main.py, in main`

```
Imported fleet: N of M bot(s) loaded. Every bot is Idle, and none starts until you start it.
```

A sealed fleet takes the locked launch's path, so the unlock screen opens. The right password loads every bot Idle, and in that session the unlock starts no bot. The save that runs every 60 seconds waits while the first-run screen is open, so it cannot write an empty fleet under it.

The import carries no exchange keys, so Settings lists no exchange for the imported bots. Their venue page on the Live tab appears at once, and its API ACCESS REQUIRED line stays until that exchange's keys are saved in Settings.
[A bot whose exchange has no keys](../06-trading-tab.md#a-bot-whose-exchange-has-no-keys)
says what Start and Start All do with these bots.

### The build checks of the first-run screen

Every build and every release runs a check in each system's build workflow. The check presses the import in each built variant on a scratch home folder, answers the system file picker, and reads the screen through the system's accessibility interface. It reads four results:

- the screen opens over the main window, and nothing is written before a press;
- a file that is not a fleet: its sentence is read off the screen, and nothing is written;
- a fleet file: the file written has the same SHA-256 as the file picked;
- the main window lists both bots of the file.

| system | the check | the tool |
| --- | --- | --- |
| Windows | `.github/workflows/windows-build.yml`, in "Press the fleet import in each executable and read what it wrote" | pywinauto, through UI Automation |
| macOS | `.github/workflows/macos-build.yml`, in "Press the fleet import in each bundle and read what it wrote" | osascript, through System Events |
| Linux | `.github/workflows/linux-build.yml`, in "Press the fleet import in each AppImage and read what it wrote" | libatspi, through AT-SPI |

A screen reader reads each sentence on the first-run screen, a refusal included (`src/gui/fleet_import_dialog.py, in FleetImportDialog._line`).

On the React build, a screen reader reads each bot row's pair and bot id (`src/gui/web/bot_status_table.js, in rowLabel`), and the bot the voting panel shows (`src/gui/web/indicator_panel.js, in chosenText`).

## The venue reads a window tick starts

The window ticks when it redraws. It redraws once each exchange's 5-second fleet block lands and every bot's check of it is done, 4 seconds at most, so every figure moves at the same moment (`src/gui/main_window.py, in MainWindow._on_fleet_refreshed`). A 2-second timer redraws only while no block landed in the last 10 seconds, as with no live bot running.

`src/gui/main_window.py, in MainWindow._refresh_unfed_dashboard`

```python
if time.monotonic() - self._fleet_refreshed_s > FLEET_REFRESH_LAPSE_S:
    self._refresh_dashboard()
```

A tick can ask a venue for three kinds of data: the candles of the chart on screen, the two prices of the rate strip, and the pairs of each connected exchange. Each kind has a slot, and the pairs have one slot for each exchange.

A slot has one read on its way at a time. An ask made meanwhile waits, and a newer ask takes its place. The waiting read starts when the read on its way ends. No tick ends a read.

`src/gui/read_slot.py, in ReadSlot.ask`

```python
self._close_waiting()
self._waiting = ask
if self._serving:
    return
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
