# System Status Tab (To Be Built)

Now: the bar labels this tab Status, and the tab is built. The window draws it in the Qt build and in the React build, from one read-out of the signal sink (`src/gui/main_tabs/system_status_tab.py, in SystemStatusTabMixin._build_system_status_tab`).

This tab consists of two distinct but closely related parts. The Emitter Network is an embedded system of data activity detectors intended to allow for detailed subsystem performance monitoring. The Watchdog is the raw signal capture for the Emitter Network’s output.

Now: the tab draws the Emitter Network alone (`src/gui/main_tabs/system_status_tab_surface.py, in view_model`). The Watchdog reads no record of the signal sink, and nothing it writes reaches this tab (`acervator_watchdog.py, in _run_watchdog`).

## What the tab draws

A strip at the top names the feed: the file the sink writes, the records it took this run, the records kept in memory, and the records evicted and dropped. With no sink in the process, the feed reads one sentence instead. Totals for the whole network follow, and a legend names the two lights (`src/gui/main_tabs/system_status_tab_surface.py, in FEED_LABELS`).

By subsystem draws one panel per subsystem. A panel carries its light, the tab it serves, six counts and a table of its emitters. Each row of that table names an emitter, the cadence it declares, the times it fired this run, its failed records kept in memory and the newest value it reported (`src/gui/main_tabs/system_status_tab_surface.py, in EMITTER_COLUMNS`).

By tab draws one row per tab on the bar, in bar order, then a row named Engine for the emitters that serve no single tab. A row names the subsystems it holds and adds their counts. Paper, PoA, Quint and Status hold no subsystem, and each reads `no emitters` (`src/core/signal_contract.py, in TAB_BY_SUBSYSTEM`).

The tab draws once, when the window builds it. A Status tab opened later shows what the sink held at that moment (`src/gui/qt_system_status_tab.py, in SystemStatusQtTab`, `src/gui/react_system_status_tab.py, in SystemStatusReactPanel`).

The variant table names the class each build draws.

`src/gui/variant_surface.py, in _qt_system_status`

```python
def _qt_system_status() -> type:
    """Import and return the Qt Status tab."""
    from .qt_system_status_tab import SystemStatusQtTab

    return SystemStatusQtTab


def _react_system_status() -> type:
    """Import and return the React Status tab."""
    from .react_system_status_tab import SystemStatusReactPanel

    return SystemStatusReactPanel
```

The React page carries the style sheet `system_status_tab.css` and the renderer module `src/gui/web/system_status_tab.js`. It reads the Electron shell's panel host from the renderer folder, which every build ships, as [What each variant ships](../../reference/09-updates-and-versioning.md#what-each-variant-ships) lists.

In the Electron shell the module registers a panel, and the bridge answers its `system_status_tab.state` call with the same read-out (`src/core/desktop_bridge.py, in build_registry`).

The records themselves show in the Console tab's lower pane, not on this tab. See [console.md](console.md#lower-pane-the-emitter-network).

## The Emitter Network

### The emit call

One plain function is the whole connection point. A call site passes what it expected and what it saw, and the record goes to the sink. The call site holds no reference to the sink. With no sink installed, the call is a lookup and a return.

A satisfied expectation is recorded the same as a violated one. A call site that never ran therefore stays distinct from one that always passed.

A call with an `every` window writes one record per window for each name at each call site, and that record counts the calls it stands for. `instance` keys the window per object. A failing check is never held back.

`src/core/signal_contract.py, in emit`

```python
def emit(
    name: str,
    actual: Any,
    expected: Any = None,
    ok: Optional[bool] = None,
    context: Optional[dict] = None,
    every: float = 0.0,
    instance: Optional[str] = None,
    module: Optional[str] = None,
    duration: Optional[float] = None,
) -> Optional[Signal]:
```

### One sink per thread

The function stays one, and a thread may send to a sink of its own. Each emit reaches the sink `get_sink` answers for the calling thread: its routed sink, else the process sink. The Simulator routes each run's worker thread to a sink under the sim bucket, so a run's records never rotate the process sink (`src/simulator/sim_bus.py, in routed_run`). See [simulator.md](simulator.md#what-a-run-writes).

`src/core/signal_contract.py, in route_thread`

```python
def route_thread(sink: SignalSink) -> None:
    """Send every `emit` raised on the calling thread to `sink` until `unroute_thread`."""
```

### The register

The register declares each emitter once, by name, in one of two groups. A loop or a timer reaches an always-on pin on every pass. A toggle pin needs a trigger, so silence from it is normal. Each entry carries one line that names the call-site reason for its group.

`CADENCE_BY_NAME` joins the two groups, so each pin's cadence is declared and never inferred. A name the register does not hold draws on the tab too, as a row whose cadence reads undeclared, under its own subsystem (`src/core/signal_contract.py, in subsystem_health`).

The window's dashboard refresh reaches each always-on pin of the charts and exchange subsystems. [The header strip](../06-trading-tab.md#the-header-strip) gives the refresh's cadence.

`src/core/signal_contract.py, in _ALWAYS_ON_PINS`

```python
_ALWAYS_ON_PINS: dict[str, str] = {
    "bot.01.002.postcondition.capital_reservation": (
        "the no-raise arm of a call every tick of every bot makes"
    ),
```

### The tab each subsystem serves

A subsystem is the part of an emitter's name before its first dot. The register names the tab each subsystem serves, and `tab_of` answers Engine for a subsystem the map does not place. The Status tab's surface imports the map and the function and holds no copy.

`subsystem_of` is the one function that splits a name. The record on disk and `SignalSink.by_subsystem` both read it, so the row on disk and the panel on screen agree.

`src/core/signal_contract.py, in tab_of`

```python
def tab_of(subsystem: str) -> str:
    """Return the tab `subsystem`'s emitters serve, or `ENGINE_GROUP` when none does."""
    return TAB_BY_SUBSYSTEM.get(subsystem, ENGINE_GROUP)
```

### The two lights

Each subsystem panel and each tab row carries one light. Yellow means a failed record is kept in memory, or an always-on emitter has not fired this run. Green means neither, and the subsystem wrote at least one record this run. A subsystem that reads neither shows `no records this run` in place of a light.

No light shows Red. The register module declares Red, and the health report never returns it.

Each always-on pin carries a budget, the seconds it may stay silent. A pin with no `every` window has ten seconds. A pin with a window has the larger of ten seconds and 2.11 times that window. The factor is ten seconds over 4.736 seconds, the widest gap a healthy always-on pin showed. A toggle has no budget (`src/core/signal_contract.py, in always_on_stale_after`).

The lights read no budget. They count silence since launch, so a pin that fired once and then stopped counts as fired. Only `cadence_verdict` reads a pin as stale past its budget.

`src/core/signal_contract.py, in HEALTH_STATES`

```python
HEALTH_STATES = (HEALTH_GREEN, HEALTH_YELLOW)
"""The states `subsystem_health` returns; `HEALTH_RED` is not one of them."""
```

### What a record carries

`Signal.to_json` writes each record as one line of eighteen fields. `SignalSink.emit` stamps three of them from the register, so a reader can judge a silence from the line alone.

| field | what it holds | the function that gives it | what a restored value must be |
| --- | --- | --- | --- |
| `cadence` | `always_on` or `toggle`, empty for a name the register does not hold | `cadence_of` | one of the two words |
| `budget_s` | the always-on budget in seconds, empty for every other pin | `always_on_stale_after` | a finite number above zero |
| `tab` | the tab the emitter's subsystem serves | `tab_of` | text that is not empty |

The budget uses the widest `every` window the sink has seen for that name at that call site. The sink reads the register once per name and keeps the answer (`src/core/signal_contract.py, in SignalSink._declared_for`).

`read_records` restores each of the three through its own check. A value that fails its check restores empty, and the record is kept. A line without the three restores all three empty.

`src/core/signal_contract.py, in Signal.to_json`

```python
        payload = {
            "ts": self.ts,
            "seq": self.seq,
            "module": self.module,
            "name": self.name,
            "subsystem": subsystem_of(self.name),
            "kind": self.kind,
            "ok": self.ok,
            "expected": self.expected,
            "actual": self.actual,
            "count": self.count,
            "dt": self.dt,
            "nth": self.nth,
            "duration": self.duration,
            "site": self.site,
            "context": self.context or {},
            "cadence": self.cadence,
            "budget_s": self.budget_s,
            "tab": self.tab,
        }
```

### The sink's bounds

The process sink writes `signals/session.jsonl` in the log folder (`src/core/signal_contract.py, in install_process_sink`). It keeps its newest 350,000 records in memory, and an older record leaves memory and stays in the file. It buffers 500 records, then writes them in one batch. The live file rotates to a numbered backup at 50 MB, and five backups stay.

Two more bounds hold the file and its backups. Each time the sink writes, it unlinks a backup older than fourteen days, so old backups go even while the live file stays under the size bound. The live file is never unlinked, and a backup that cannot be unlinked stays.

One name at one call site may fill a tenth of one live file with passing records, so ten of them are needed to fill a file. The charge clears when the file rotates. A record whose check failed is always written and never charged, and so is a record from a new name and call site past the sink's identity limit (`src/core/signal_contract.py, in SignalSink._admitted_lines`).

The age bound caps how long a backup stays. The window throttle and the share bound make the same bytes cover a longer span.

Beside the main file, `session.digest.jsonl` takes at most one line per name and call site each ten seconds. Each line adds a folded count of the records it stands for since that name's last line. A passing record the share bound keeps off the main file is counted there the same way (`src/core/signal_contract.py, in SignalSink._digest_rows`).

The two loudest emitters, in `VotingEngine.compute_all`, take the digest's ten seconds as their window, keyed per market and timeframe. One market's reading therefore never holds back another's (`src/trading/ta_engine.py, in TA_EMIT_EVERY`).

`src/core/signal_contract.py, in MAX_FILE_BYTES`

```python
DEFAULT_FLUSH_EVERY = 200
PROCESS_SINK_FLUSH_EVERY = 500
RETAIN_ROWS = 350_000
MAX_FILE_BYTES = 50 * 1024 * 1024
FILE_BACKUP_COUNT = 5
MAX_FILE_AGE_SECONDS = 14.0 * 24.0 * 3600.0
MAX_IDENTITY_SHARE = 0.10
```

`SignalSink.health` returns the sink's own counters, so a partial record set shows. The tab's feed draws five of them. The bounds above add six.

| reading | what it carries |
| --- | --- |
| `age_retired` | backups the age bound unlinked beside the main file |
| `digest_age_retired` | the same beside the digest file |
| `max_file_age` | the age bound in force |
| `share_refused` | passing records the share bound kept off the live file |
| `share_budget` | bytes one name at one call site may fill between rotations |
| `share_identities` | the names and call sites holding a charge since the last rotation |

### Tracked bus topics

A second module declares the bus topics a run watches. A contract names a topic, the fields its payload must carry, the fields it may carry and the words a field may hold. The observer counts what arrives and records each breach as one of three kinds: a topic that never fired, a missing required field, or a value outside its words (`src/core/emit_contracts.py, in EmitObserver`).

| Topic | Required | What else it may carry | Silence budget |
| --- | --- | --- | --- |
| `trade.filled` | every field of the one fill shape, and exactly one of its two fee fields | the target growth of a fold that ran the growth step | none |
| `bot.gate_decision` | `symbol` | the market's class, and the scrum and fold arm state, blockers and fixture at fire time | 660 seconds |
| `pnl.event` | none | realised and unrealised profit and loss, and the symbol | none |
| `ta.voting` | none | the voting panel and its timeframe | 660 seconds |
| `market_inspector.scan_started` | `forced` | the connector count and the active symbols | none |
| `market_inspector.scan_finished` | `market_count`, `duration_s` | the signal and pair counts, the source and an error | none |

The fill contract reads its payload flat and names the sides and the trade kinds a fill may carry. Its trade kind is `type`, where a trade log line calls it `action`. A payload with neither fee field reads as a missing field, and one with both reads as a bad value.

`src/core/emit_contracts.py, in CONTRACTS`

```python
    EmitContract(
        topic=FILL_TOPIC,
        required=SETTLED_FILL_FIELDS,
        optional=(*FILL_FEE_FIELDS, FILL_GROWTH_FIELD),
        exclusive=FILL_FEE_FIELDS,
        vocab={"side": FILL_SIDES, "type": TRADE_TYPES},
        nested_key=None,
```

### Silence on a bus topic

A file of written records cannot report silence, because a record is written only when something happened. The observer reads each declared topic against the budget its contract declares (`src/core/emit_contracts.py, in EmitObserver.silence`).

| reading | what it means |
| --- | --- |
| `unbounded` | the topic declares no budget, so silence from it is not evidence |
| `never` | a budget is declared and the topic has not emitted at all; its producer is absent, which is not the same as stopped |
| `within` | the last emission is inside the budget |
| `overdue` | the topic emitted and then stopped past its budget |

Two topics declare a budget, the two a bot's own evaluation loop drives. Their budget is the age at which the network reads a pin stale, imported rather than copied, so the two readings keep one age. A fill, a profit movement and a scan each need a trigger, so those topics read `unbounded`. A caller that replays compressed time passes its own clock.

The Simulator holds one observer per run over the fill and gate-decision topics, and reads its report, the silence readings among them, when the run closes (`src/simulator/sim_bus.py, in RunEmitter.close`). `format_observer_lines` turns a report into lines, among them a tally of the silence readings and one line per topic that reads never or overdue. Nothing calls it, and no screen reads it.

`src/core/emit_contracts.py, in LOOP_DRIVEN_SILENCE_BUDGET`

```python
LOOP_DRIVEN_SILENCE_BUDGET = STALE_AFTER
```

## The Watchdog

### When the Watchdog runs

The Watchdog runs outside the process that can crash. It launches the program as a child process, and tees the child's output to its own console and to a console log. A frozen build starts under the Watchdog, and so does a source run given `--watchdog` (`acervator_watchdog.py, in run_self_watchdog`).

After a ten-second grace, the Watchdog polls the heartbeat file every two seconds. A heartbeat whose modification time stops changing for longer than the stall threshold counts as a hang. By default the Watchdog then writes a post-mortem and stops the child (`acervator_watchdog.py, in HeartbeatMonitor.check`).

When the child dies with an error code, the Watchdog writes a post-mortem. That is the record an in-process hook cannot write for a hard abort or an operating-system kill. Nothing in the program reads the files the Watchdog writes.

`acervator_watchdog.py, in DEFAULT_STALL_SECONDS`

```python
DEFAULT_STALL_SECONDS = 60  # must match or exceed Acervator's longest sync call (CCXT: ~15s typical, 30s timeout)
HEARTBEAT_POLL_INTERVAL = 2.0
```

### The heartbeat file

The program rewrites `heartbeat.txt` in the log folder every two seconds for its whole life. The line holds a timestamp and the process id. The Watchdog reads only the file's modification time, and the contents name the run that wrote it.

A 2000 ms timer on the window's thread drives the write, so anything that holds that thread also holds the line (`main.py, in main`). A start, a restart and the start at launch call no venue there. Settings' Test, Add and browser sign-in, the new-bot wizard's market list and the pre-flight check each ask through `VenueWait`, on a thread of its own.

The connect and the account read of a start run on the venue's worker, and the start goes on in the window when the answer lands (`src/gui/main_window.py, in MainWindow._begin_venue_start`). A slow venue therefore leaves the two-second beat in place.

`main.py, in _write_heartbeat`

```python
def _write_heartbeat():
    """Write the current timestamp and pid to heartbeat.txt; never raises."""
    try:
        with open(_heartbeat_path(), "w", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat()} pid={os.getpid()}\n")
```

### Post-mortem bundles

Each post-mortem is a folder in the log folder, named for its time. It holds a summary and copies of the console log and of the newest crash log, fault-handler log and thread-violation log (`acervator_watchdog.py, in write_postmortem`). A hang writes two bundles: one while the child runs, and one after the Watchdog stops it.

The console log rotates at 100 MB and keeps three backups (`acervator_watchdog.py, in ChildRunner.ROTATE_BYTES`).

Two constants bound the bundles. The newest twenty stay, and a bundle older than thirty days goes whatever its place. `prune_postmortem_bundles` runs when the Watchdog starts and after each post-mortem it writes. The third constant only warns: at start the Watchdog names the log folder's size, with a warning past 5 GB, and deletes nothing (`acervator_watchdog.py, in report_log_dir_footprint`).

`acervator_watchdog.py, in POSTMORTEM_KEEP_LATEST`

```python
POSTMORTEM_KEEP_LATEST: int = 20  # most-recent N bundles preserved
POSTMORTEM_MAX_AGE_DAYS: int = 30  # anything older is dropped
POSTMORTEM_SIZE_WARN_BYTES: int = 5 * 1024 * 1024 * 1024  # 5 GB warning threshold
```

### One encoding for the child, the pipe and the log

Three ends carry the child's text: what the child writes, what the pipe hands back and what the console log holds. A text stream that names no encoding falls back to the machine's locale. The Watchdog therefore names one encoding at every end.

`ChildRunner.child_env` sets the child's output encoding, and both launch branches build their environment there. The pipe the Watchdog reads, the console log it opens and each file a rotation reopens name the same encoding (`acervator_watchdog.py, in ChildRunner._rotate_if_needed`).

The Watchdog sets its own output streams to that encoding as well, because it relays each child line to them (`acervator_watchdog.py, in _set_relay_encoding`).

The error policy is replace at both ends. A character the encoding cannot carry becomes a stand-in, so the child does not die on it and the reader loses no line.

The launch reads the machine identity in UTF-8 with replace as well, on macOS and on Linux. Neither reader's handler catches a decode error, so replace keeps one from ending the launch (`src/core/instance_guard.py, in _machine_id_linux`).

`acervator_watchdog.py, in CHILD_IO_ENCODING`

```python
CHILD_IO_ENCODING = "utf-8"
CHILD_IO_ERRORS = "replace"
```

## The crash log

### The six writers

`crash_<date>_<time>.log` in the log folder holds a fault, one file per run (`main.py, in _get_crash_log_path`). The Watchdog copies the newest into every post-mortem bundle. Six writers reach it.

| writer | what reaches it | installed by |
| --- | --- | --- |
| `sys.excepthook` | an exception no `except` caught | `main.py, in _install_diagnostic_hooks` |
| `threading.excepthook` | the same, on a worker thread | `main.py, in _install_diagnostic_hooks` |
| `sys.unraisablehook` | a failure the interpreter cannot propagate | `main.py, in _install_unraisable_hook` |
| `_CrashLogHandler` | every log record at ERROR and above | `main.py, in _install_crash_log_handler` |
| the Qt message handler | every message Qt emits | `main.py, in _install_qt_message_handler` |
| the work loop's exception handler | an error the background work loop reports | `main.py, in _install_asyncio_handler` |

The program installs the first four at import, before the window exists. It installs the Qt handler once the application object exists, and the work loop's handler before the loop's timer starts (`main.py, in main`).

The log handler sees a fault the hooks cannot. A broad `except` that reports through `logger.error` and returns reaches no hook. The logging engine stops the acervator logger's records from reaching the root logger, so the handler attaches to both.

A record that carries no exception of its own is written with the exception live at its call site, labelled `exception live at log time`. A record that carries one is labelled `exception declared on the record`.

The handler takes records at ERROR and above. A fault reported below ERROR, such as through `logger.debug`, reaches none of the six.

`main.py, in _install_crash_log_handler`

```python
def _install_crash_log_handler() -> None:
    """Attach one ``_CrashLogHandler`` at ERROR to every name in ``CRASH_LOG_HANDLER_LOGGERS``.

    ``logging_engine`` clears ``acervator.propagate`` and the root logger alone
    never sees a record from ``acervator.gui``.
    """
    handler = _CrashLogHandler(level=logging.ERROR)
    for name in CRASH_LOG_HANDLER_LOGGERS:
        logging.getLogger(name).addHandler(handler)
```

### A fault that cannot be printed

The crash record names the exception's type and its message first, then its frames. Each name is read through a guard, so a text conversion that raises cannot stop the write. The type and the message reach the file when no frame can be read.

The standard traceback printer raises when the module it needs is gone, or when the exception's own text raises. The record then reads the frames itself and writes a frame it cannot read as `<frame unreadable>`.

`main.py, in _crash_record`

```python
def _crash_record(category: str, exc_type, exc_value, tb, prefix: str = "") -> None:
    """Write one exception through ``_crash_log``, naming it with ``_exc_headline`` before ``_render_traceback`` walks ``tb``.

    ``exc_type`` and ``exc_value`` reach the file when no frame can be read.
    """
    headline = _exc_headline(exc_type, exc_value)
    try:
        body = _render_traceback(exc_type, exc_value, tb)
    except BaseException:
        body = "    traceback unreadable\n"
    _crash_log(category, f"{prefix}{headline}\n{body}")
```

### A repeating entry

An entry equal to the one before it is counted, not written. The count lands as one `REPEAT` entry when a different entry arrives, at the hundredth repeat, or at exit. The first copy of an entry is always written. No category is silenced, and no distinct entry is dropped.

The count catches an entry that repeats with nothing between. Two entries that take turns are each written every time.

`main.py, in _crash_log`

```python
            if (category, message) == _CRASH_REPEAT_KEY:
                _CRASH_REPEAT_COUNT += 1
                _CRASH_REPEAT_TS = ts
                if _CRASH_REPEAT_COUNT < CRASH_REPEAT_RELEASE_AT:
                    return
                _write_crash_text(_release_crash_repeats())
                return
```

### The exchange tab privacy sweep

The privacy-mode button runs a sweep that refreshes each exchange tab's privacy button and bot rows (`src/gui/main_window.py, in MainWindow.refresh_all_privacy_widgets`). A failure in the sweep reports through a throttled fault at ERROR, which names what the operator loses.

The throttle is the one the window's currency-rate and market-pairs pumps use. The first failure writes one line and opens a thirty-second window. Failures inside a window are counted and not written, and each later window doubles, up to five minutes (`src/exchange/lazy_singleton.py, in ThrottledFault`).

`src/gui/main_window.py, in MainWindow._tab_bots_fault`

```python
        _tab_bots_fault = ThrottledFault(
            "the exchange tab bot list",
            "Every bot row on each exchange tab keeps its last figures and "
            "stops refreshing.",
        )
        _tab_privacy_fault = ThrottledFault(
            "the exchange tab privacy button",
            "The privacy button on each exchange tab stops following the "
            "privacy mode it is set to.",
        )
```

### A stopped work loop

A fifty-millisecond timer advances the background work loop that runs every bot's venue reads. When the call that advances the loop raises, the loop does not advance. Every bot then stops reading its venue, and nothing a running platform does recovers it.

The pump's report writes one line at the first raising pump, naming what stopped and what is lost. While the pumps keep raising, it writes one more line per thirty-second window. Once the raising has lasted the sixty-second stall span, one line names the restart: close the platform and start it again. A pump that advances again writes a line that says so (`main.py, in PumpStallReport`).

The span is the one the Exchange sub-tab's red line reads, so the Console and that line agree on when a stop begins. The window is the thirty seconds every other feature fault uses.

`main.py, in _make_async_pump_timer`

```python
    stall_report = PumpStallReport(
        stall_seconds=STALL_THRESHOLD_SECONDS,
        cooloff_seconds=DEFAULT_BASE_COOLOFF_S,
        render_span=span_words,
    )
```

## The log folder

One function names the log folder: the directory the `ACERVATOR_CRASH_LOG_ROOT` variable names, else `.acervator_logs` in the home folder. An empty value counts as unset.

The entry point writes four files there: the crash log, the fault-handler log, the stale-build marker and the heartbeat file (`main.py, in _crash_log_root`). Every bucket folder of the log tree resolves under it as well, and reads the variable on each call (`src/core/log_paths.py, in layout_map`). With the variable unset, a redirected home folder moves every one of them.

| folder | the function that names it |
| --- | --- |
| `activity/` | `get_activity_dir` |
| `api/` | `get_api_dir` |
| `console/` | `get_console_dir` |
| `trade/` | `get_trade_dir` |
| `trade/pnl/` | `get_pnl_dir` |
| `trade/history/` | `get_history_store_dir` |
| `exchange_history/` | `get_exchange_history_dir` |
| `_meta/` | `get_meta_dir` |
| `reports/` | `get_reports_dir` |
| `sim/` | `get_sim_dir` |
| `signals/` | `get_signals_dir` |

The Watchdog reads the variable once, when it starts, and hands its child the same environment. So its console logs, post-mortem bundles and error log land in that folder, and it polls the heartbeat the run writes there (`acervator_watchdog.py, in LOG_DIR`).

A call that reaches the window off its own thread is refused, and the refusal goes to a dated thread violation log in that folder (`src/gui/main_window.py, in MainWindow._on_api_event`).

The Paper tab writes its refusals to the same log (`src/gui/paper/paper_trading_tab_surface.py, in api_event_off_thread`), and so does the Sim tab (`src/gui/simulator/sim_trading_tab_surface.py, in api_event_off_thread`).

`src/core/log_paths.py, in resolve_log_root`

```python
def resolve_log_root() -> Path:
    """Return the log root ``LOG_ROOT_ENV`` names, else ``~/.acervator_logs``.

    An empty ``LOG_ROOT_ENV`` counts as unset, and ``resolve_log_root``
    creates nothing.
    """
    override = os.environ.get(LOG_ROOT_ENV)
    return Path(override) if override else Path.home() / ".acervator_logs"
```

## The periodic memory collection

Python's automatic memory collector is off. A timer on the thread that draws the window collects in its place every five seconds, so the collector never runs on an exchange worker thread (`main.py, in main`).

A shallow read covers only the objects made since the last read. A full read covers every live object, and so touches every page of memory the program holds. Eleven ticks in twelve run the shallow read and the twelfth runs the full read, so one full read runs each minute.

A reference cycle that outlives a shallow read waits up to a minute for the full read. An object outside a reference cycle is freed the moment nothing points at it.

`main.py, in periodic_gc_generation`

```python
def periodic_gc_generation(tick: int) -> int:
    """Return the gc generation the periodic collection reads on tick, counted from 1.

    Generation 0 falls on every tick, so a collection still happens at the
    timer's own cadence. A full generation 2 pass reads every live object, and
    so every page the heap occupies; it falls on one tick in
    ``GC_FULL_EVERY_TICKS``.
    """
    return 2 if tick % GC_FULL_EVERY_TICKS == 0 else 0
```

Back to [the subsystem index](README.md).
