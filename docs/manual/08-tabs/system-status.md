# System Status Tab (To Be Built)

Now: the tab is built, and the bar labels it Status. The Qt build and the React build both draw it, from one reading of the Emitter Network.

Code: `src/gui/main_tabs/system_status_tab.py, in SystemStatusTabMixin._build_system_status_tab`; `src/gui/main_tabs/system_status_tab_surface.py, in view_model`; `src/gui/main_tabs/system_status_tab_surface.py, in HEADING`

This tab consists of two distinct but closely related parts. The Emitter Network is an embedded system of data activity detectors intended to allow for detailed subsystem performance monitoring. The Watchdog is the raw signal capture for the Emitter Network’s output.

Now: the tab draws the Emitter Network alone. The Watchdog is a separate program that starts the platform and watches it from outside. It reads no Emitter Network record, and nothing it writes reaches this tab.

Code: `src/gui/main_tabs/system_status_tab_surface.py, in view_model`; `acervator_watchdog.py, in _run_watchdog`

## What the tab draws

Each part of the program, called a subsystem, reports on its own work through small checks called emitters. One list in the code, the register, names every emitter.

Code: `src/core/signal_contract.py, in subsystem_of`; `src/core/signal_contract.py, in CADENCE_BY_NAME`

Each emitter writes records into the program's record store. The tab shows how the emitters of each subsystem have reported this run.

Code: `src/core/signal_contract.py, in emit`; `src/core/signal_contract.py, in subsystem_health`

In the Qt build, a strip runs across the top of the tab. It holds the tab's name, the record feed and, at its right end, the totals for the whole network.

Code: `src/gui/qt_system_status_tab.py, in SystemStatusQtTab._header_bar`

The React build shows the same parts one under another: the name, the record feed, then the totals.

Code: `src/gui/web/system_status_tab.js, in StatusTab`

The record feed shows five labels.

Code: `src/gui/main_tabs/system_status_tab_surface.py, in FEED_LABELS`

| Label | What it shows | Code |
|---|---|---|
| file | The file the record store writes to | `src/gui/main_tabs/system_status_tab_surface.py, in _feed` |
| records | The records the store took this run | `src/core/signal_contract.py, in SignalSink.health` |
| in memory | The records the store still keeps in memory | `src/core/signal_contract.py, in SignalSink.health` |
| evicted | The records that left memory and stay in the file | `src/core/signal_contract.py, in SignalSink.emit` |
| dropped | The records that never reached the file | `src/core/signal_contract.py, in SignalSink.flush` |

With no record store in the program, the feed shows one sentence instead: "No emitter sink is installed in this process."

Code: `src/gui/main_tabs/system_status_tab_surface.py, in NO_FEED_TEXT`; `src/gui/qt_system_status_tab.py, in SystemStatusQtTab._feed`

The totals are the count of subsystems, then the six counts each subsystem panel shows. A legend under them names the two lights, as [the two lights](#the-two-lights) describes.

Code: `src/gui/main_tabs/system_status_tab_surface.py, in LABELS`; `src/gui/main_tabs/system_status_tab_surface.py, in view_model`; `src/gui/main_tabs/system_status_tab_surface.py, in LEGEND`

In the Qt build, two columns fill the rest of the tab, side by side. The wider column, By subsystem, holds one panel for each subsystem. The narrower one, By tab, holds one panel for each tab.

Code: `src/gui/qt_system_status_tab.py, in SystemStatusQtTab._columns`; `src/gui/main_tabs/system_status_tab_surface.py, in LABELS`

The React build shows the By subsystem panels first, then the By tab panels under them.

Code: `src/gui/web/system_status_tab.js, in StatusTab`

### A subsystem panel

A subsystem panel shows the subsystem's name, its light and the tab it serves. Under them come six counts and a table of the subsystem's emitters.

Code: `src/gui/qt_system_status_tab.py, in subsystem_panel`; `src/gui/main_tabs/system_status_tab_surface.py, in COUNT_LABELS`

| Count | What it counts | Code |
|---|---|---|
| declared | The emitters the register names for this subsystem | `src/core/signal_contract.py, in _count_emitter` |
| fired | The declared emitters that wrote a record this run | `src/core/signal_contract.py, in _count_emitter` |
| silent | The declared emitters that wrote no record this run | `src/core/signal_contract.py, in _count_emitter` |
| always-on silent | The silent emitters that should write on every pass of a loop | `src/core/signal_contract.py, in _count_emitter` |
| records | The records the subsystem wrote this run | `src/core/signal_contract.py, in _emitted_by_name` |
| failed | The subsystem's failed records still kept in memory | `src/core/signal_contract.py, in _retained_by_name` |

Each row of the emitter table is one emitter. Each column heading carries a mouse-over that says what the column holds.

Code: `src/gui/qt_system_status_tab.py, in emitter_table`; `src/gui/main_tabs/system_status_tab_surface.py, in EMITTER_COLUMN_TOOLTIPS`; `src/gui/web/system_status_tab.js, in emitterTable`

| Column | What it shows | Code |
|---|---|---|
| Emitter | The emitter's name | `src/gui/main_tabs/system_status_tab_surface.py, in EMITTER_COLUMNS` |
| Cadence | always_on for an emitter in a loop, toggle for one that needs a trigger, or undeclared for a name the register does not hold | `src/core/signal_contract.py, in CADENCE_UNDECLARED` |
| Fired | The records the emitter wrote this run | `src/core/signal_contract.py, in _emitted_by_name` |
| Failed | The emitter's failed records still kept in memory | `src/core/signal_contract.py, in _retained_by_name` |
| Latest value | The value the emitter's newest record in memory carries | `src/core/signal_contract.py, in _retained_by_name` |

### A tab panel

The By tab column holds one panel for each tab, in the order the bar opens in. A last panel, Engine, holds the subsystems that serve no single tab.

Code: `src/gui/main_tabs/system_status_tab_surface.py, in _tab_order`; `src/gui/main_tabs/main_window_surface.py, in CANONICAL_TAB_ORDER`; `src/core/signal_contract.py, in ENGINE_GROUP`

A tab panel names the subsystems it holds and adds up their six counts. Its light follows the same rule as a subsystem's light.

Code: `src/gui/main_tabs/system_status_tab_surface.py, in _tab_rows`; `src/gui/main_tabs/system_status_tab_surface.py, in _roll`

No emitter the register declares serves Paper, PoA, Quint or Status, so each of those panels reads "no emitters". Dragging a tab to a new place on the bar does not move its panel.

Code: `src/gui/main_tabs/system_status_tab_surface.py, in NO_EMITTERS_TEXT`; `src/gui/main_tabs/system_status_tab_surface.py, in _tab_order`

### When the tab reads the records

The tab reads the record store once, when the window builds it at launch. It does not read the store again. A Status tab opened later still shows what the store held at launch.

Code: `src/gui/qt_system_status_tab.py, in SystemStatusQtTab.__init__`; `src/gui/react_system_status_tab.py, in SystemStatusReactPanel.__init__`

The React build draws its page the first time you open the tab. It draws that page from the same reading, taken at launch.

Code: `src/gui/react_system_status_tab.py, in SystemStatusReactPanel.showEvent`; `src/gui/react_system_status_tab.py, in SystemStatusReactPanel.build_panel`

### The two builds

One builder makes the tab for both builds. A build made for Qt draws the tab with Qt widgets, and every other build draws the React page.

Code: `src/gui/main_tabs/system_status_tab.py, in SystemStatusTabMixin._build_system_status_tab`; `src/gui/variant_surface.py, in surface_class`; `src/gui/variant_surface.py, in _qt_system_status`; `src/gui/variant_surface.py, in _react_system_status`

If the tab fails to build, the window writes one warning line to its log, and the bar shows no Status tab.

Code: `src/gui/main_tabs/system_status_tab.py, in SystemStatusTabMixin._build_system_status_tab`

The React page carries its own style sheet and its own drawing script. It also carries the script the Electron desktop shell uses to open a panel, read from the shell's own folder. Every build ships that folder, as [What each variant ships](../../reference/09-updates-and-versioning.md#what-each-variant-ships) lists.

Code: `src/gui/react_system_status_tab.py, in PANEL_STYLE_ASSET`; `src/gui/react_system_status_tab.py, in PANEL_MODULE`; `src/gui/react_system_status_tab.py, in SHELL_SCRIPT`; `src/gui/react_system_status_tab.py, in panel_html`

The Electron desktop shell reaches this tab through one named call. The program answers it with the same reading.

Code: `src/core/desktop_bridge.py, in build_registry`

| Call | What it serves | Code |
|---|---|---|
| `system_status_tab.state` | The whole tab | `src/gui/main_tabs/system_status_tab_surface.py, in view_model`; `src/gui/web/system_status_tab.js, in loadSystemStatusTab` |

The records themselves draw in the lower pane of the Console tab, not on this tab. [The Console page](console.md#lower-pane-the-emitter-network) describes that pane.

Code: `src/gui/main_window.py, in MainWindow._drain_signals`

## The Emitter Network

### The emit call

Every emitter reaches the network through one plain function. The code passes what it expected and what it saw, and the function hands the record to the record store.

Code: `src/core/signal_contract.py, in emit`

The place in the code that calls the function needs no link to the store. With no store in the program, the call finds none and returns.

Code: `src/core/signal_contract.py, in emit`; `src/core/signal_contract.py, in get_sink`

A check that passes writes a record, just as a check that fails does. So a place in the code that never ran stays apart from one that always passed.

Code: `src/core/signal_contract.py, in SignalSink.emit`

A call can set a window, a number of seconds. One emitter at one place in the code then writes at most one record per window. That record counts the calls it stands for.

Code: `src/core/signal_contract.py, in emit`; `src/core/signal_contract.py, in _throttle_admit`

A call can also name the object it reports on, so each object gets its own window. A failed check is never held back by a window.

Code: `src/core/signal_contract.py, in _throttle_admit`; `src/core/signal_contract.py, in emit`

### One record store per thread

The program does more than one job at once, each on its own thread. Each record goes to the store of the thread that sends it: the thread's own store when it has one, else the program's store.

Code: `src/core/signal_contract.py, in get_sink`; `src/core/signal_contract.py, in route_thread`

Each Simulator run writes its records into the record file of the Simulator's logs, and each record names the run. The Simulator's tablet fetch sends the records of its thread to the Simulator's own store. Neither reaches the program's own record file. [The Simulator page](simulator.md#what-a-run-writes) says what a run writes.

Code: `src/simulator/sim_bus.py, in held_run`; `src/simulator/sim_bus.py, in routed_run`

### The register

One list in the code, the register, names each emitter once. It puts each emitter in one of two groups. An always-on emitter sits in a loop or a timer, so it writes on every pass.

Code: `src/core/signal_contract.py, in _ALWAYS_ON_PINS`

A toggle emitter needs a trigger, such as a press, so silence from it is normal. Each entry carries one line that says why the emitter belongs to its group.

Code: `src/core/signal_contract.py, in _TOGGLE_PINS`

The register names 90 emitters: 16 always-on and 74 toggle. Each emitter's group is declared, never guessed from how often it writes.

Code: `src/core/signal_contract.py, in CADENCE_BY_NAME`; `src/core/signal_contract.py, in cadence_of`

A name the register does not hold still shows on the tab. It draws as a row whose cadence reads undeclared, under its own subsystem.

Code: `src/core/signal_contract.py, in subsystem_health`; `src/core/signal_contract.py, in _emitter_rows`

The window's dashboard refresh reaches every always-on emitter of the charts and exchange subsystems. [The header strip](../06-trading-tab.md#the-header-strip) gives the refresh's timing.

Code: `src/core/signal_contract.py, in _ALWAYS_ON_PINS`

### The tab each subsystem serves

An emitter's subsystem is the first part of its name, up to the first dot. The register names the tab each subsystem serves.

Code: `src/core/signal_contract.py, in subsystem_of`; `src/core/signal_contract.py, in TAB_BY_SUBSYSTEM`

A subsystem the register does not place falls under Engine. The Status tab reads the register's list and keeps no copy of it.

Code: `src/core/signal_contract.py, in tab_of`; `src/gui/main_tabs/system_status_tab_surface.py, in _subsystem_rows`

| Tab | The subsystems it holds | Code |
|---|---|---|
| Sim | sim, fleet | `src/core/signal_contract.py, in TAB_BY_SUBSYSTEM` |
| Live | exchange, trading | `src/core/signal_contract.py, in TAB_BY_SUBSYSTEM` |
| Charts | charts | `src/core/signal_contract.py, in TAB_BY_SUBSYSTEM` |
| Inspector | inspector | `src/core/signal_contract.py, in TAB_BY_SUBSYSTEM` |
| Swarm | swarm | `src/core/signal_contract.py, in TAB_BY_SUBSYSTEM` |
| History | history | `src/core/signal_contract.py, in TAB_BY_SUBSYSTEM` |
| Status | status, which no declared emitter's name starts with | `src/core/signal_contract.py, in TAB_BY_SUBSYSTEM` |
| Console | console | `src/core/signal_contract.py, in TAB_BY_SUBSYSTEM` |
| Engine | apitest, bot, extractor, gui, instance, ta, tick, topology and ytd, and any subsystem the register does not place | `src/core/signal_contract.py, in TAB_BY_SUBSYSTEM`; `src/core/signal_contract.py, in tab_of` |

One function splits a name into its subsystem. The record on disk and the panel on screen both use it, so the two always agree.

Code: `src/core/signal_contract.py, in subsystem_of`; `src/core/signal_contract.py, in Signal.to_json`; `src/core/signal_contract.py, in _emitter_rows`

### The two lights

Each subsystem panel and each tab panel carries one light. Yellow means a failed record is still kept in memory, or an always-on emitter has not written this run.

Code: `src/core/signal_contract.py, in subsystem_health`; `src/gui/main_tabs/system_status_tab_surface.py, in _roll`

Green means neither, and the part wrote at least one record this run. A part with neither light shows "no records this run" instead.

Code: `src/core/signal_contract.py, in subsystem_health`; `src/gui/main_tabs/system_status_tab_surface.py, in NO_RECORDS_TEXT`

No light shows red. The register names a red state, and the health reading never gives it. The legend on the tab says the same.

Code: `src/core/signal_contract.py, in HEALTH_RED`; `src/core/signal_contract.py, in HEALTH_STATES`; `src/gui/main_tabs/system_status_tab_surface.py, in LEGEND`

Each always-on emitter has a budget: the seconds it may stay silent. An emitter with no window has 10 seconds.

Code: `src/core/signal_contract.py, in always_on_stale_after`; `src/core/signal_contract.py, in ALWAYS_ON_STALE_AFTER`

An emitter with a window has 10 seconds or 2.11 times its window, whichever is longer. The 2.11 is 10 seconds divided by 4.736 seconds, the widest gap a healthy always-on emitter showed.

Code: `src/core/signal_contract.py, in always_on_stale_after`; `src/core/signal_contract.py, in ALWAYS_ON_SLACK`; `src/core/signal_contract.py, in ALWAYS_ON_WORST_HEALTHY_GAP`

A toggle emitter has no budget. The lights do not read the budget either. They count silence since launch, so an emitter that wrote once and then stopped still counts as fired.

Code: `src/core/signal_contract.py, in SignalSink.emit`; `src/core/signal_contract.py, in subsystem_health`

Only the store's cadence report reads an emitter as late past its budget, and nothing in the running program asks for that report.

Code: `src/core/signal_contract.py, in SignalSink.cadence_report`; `src/core/signal_contract.py, in cadence_verdict`

### What a record carries

Each record is one line in the record file, with eighteen fields.

Code: `src/core/signal_contract.py, in Signal.to_json`

| Field | What it holds | Code |
|---|---|---|
| `ts` | The time the record was made | `src/core/signal_contract.py, in SignalSink.emit` |
| `seq` | The record's number in its store, counted from 1 | `src/core/signal_contract.py, in SignalSink.emit` |
| `module` | The module of the code that sent it | `src/core/signal_contract.py, in _caller_module` |
| `name` | The emitter's name | `src/core/signal_contract.py, in Signal` |
| `subsystem` | The first part of the name, up to the first dot | `src/core/signal_contract.py, in subsystem_of` |
| `kind` | check for a record judged against an expected value, sample for a plain reading | `src/core/signal_contract.py, in SignalSink.emit` |
| `ok` | The verdict: true, false, or empty when nothing was judged | `src/core/signal_contract.py, in SignalSink.emit` |
| `expected` | The value the code expected | `src/core/signal_contract.py, in Signal` |
| `actual` | The value the code saw | `src/core/signal_contract.py, in Signal` |
| `count` | The calls the record stands for, when a window folded several into one | `src/core/signal_contract.py, in _throttle_admit` |
| `dt` | The seconds since the last record of the same emitter at the same place | `src/core/signal_contract.py, in SignalSink.emit` |
| `nth` | The record's number among the records of that emitter at that place | `src/core/signal_contract.py, in SignalSink.emit` |
| `duration` | How long the step took, when the code measured it | `src/core/signal_contract.py, in _as_measured_duration` |
| `site` | The file name and line number of the code that sent it | `src/core/signal_contract.py, in _caller_site` |
| `context` | Any extra details the code added | `src/core/signal_contract.py, in Signal` |
| `cadence` | always_on or toggle, or empty for a name the register does not hold | `src/core/signal_contract.py, in cadence_of` |
| `budget_s` | The always-on budget in seconds, or empty for every other emitter | `src/core/signal_contract.py, in always_on_stale_after` |
| `tab` | The tab the emitter's subsystem serves | `src/core/signal_contract.py, in tab_of` |

The record store stamps the last three fields from the register as it takes each record. So a reader of the file can judge a silence from the line alone.

Code: `src/core/signal_contract.py, in SignalSink.emit`; `src/core/signal_contract.py, in SignalSink._declared_for`

The budget uses the widest window the store has seen for that emitter at that place in the code. The store reads the register once for each name and keeps the answer.

Code: `src/core/signal_contract.py, in SignalSink.emit`; `src/core/signal_contract.py, in SignalSink._declared_for`

One function reads a record file back into records. It checks each of the three stamps. The cadence must be one of its two words, the budget a number above zero, and the tab some text.

Code: `src/core/signal_contract.py, in read_records`; `src/core/signal_contract.py, in _as_cadence`; `src/core/signal_contract.py, in _as_budget`; `src/core/signal_contract.py, in _as_tab`

A stamp that fails its check reads back empty, and the record still reads back. A line without the three stamps reads all three back empty. Nothing in the running program calls this function.

Code: `src/core/signal_contract.py, in read_records`

### The record store's limits

The program's record store writes one file, named session.jsonl, in the signals folder of the log folder. It keeps the newest 350,000 records in memory.

Code: `src/core/signal_contract.py, in install_process_sink`; `src/core/signal_contract.py, in RETAIN_ROWS`

An older record leaves memory and stays in the file. The store holds 500 records, then writes them to the file in one batch.

Code: `src/core/signal_contract.py, in SignalSink.records`; `src/core/signal_contract.py, in PROCESS_SINK_FLUSH_EVERY`; `src/core/signal_contract.py, in SignalSink.flush`

At 50 MB, the file moves to a numbered backup and a new file starts. Five backups stay.

Code: `src/core/signal_contract.py, in MAX_FILE_BYTES`; `src/core/signal_contract.py, in FILE_BACKUP_COUNT`; `src/core/signal_contract.py, in SignalSink._roll`

Two more limits hold the file and its backups. The first is an age. Each time the store writes, it deletes any backup older than fourteen days.

Code: `src/core/signal_contract.py, in MAX_FILE_AGE_SECONDS`; `src/core/signal_contract.py, in SignalSink._retire_aged`

So old backups go even while the live file stays under 50 MB. The live file is never deleted, and a backup that cannot be deleted stays.

Code: `src/core/signal_contract.py, in SignalSink._retire_aged`

The second limit is a share. One emitter at one place in the code may fill a tenth of one live file with passing records.

Code: `src/core/signal_contract.py, in MAX_IDENTITY_SHARE`; `src/core/signal_contract.py, in SignalSink._share_budget`

So ten of them are needed to fill a file. The count starts again when the file moves to a backup.

Code: `src/core/signal_contract.py, in SignalSink._admitted_lines`; `src/core/signal_contract.py, in SignalSink._rotate_if_needed`

A failed check is always written, and it never counts against the share. A record from a new emitter and place is written the same way once the store tracks 10,000 of them.

Code: `src/core/signal_contract.py, in SignalSink._admitted_lines`; `src/core/signal_contract.py, in MAX_IDENTITIES`

The age limit caps how long a backup stays. The window and the share make the same file space cover a longer stretch of time.

Code: `src/core/signal_contract.py, in SignalSink._roll`; `src/core/signal_contract.py, in _throttle_admit`

Beside the main file, a digest file named session.digest.jsonl takes at most one line per emitter and place every ten seconds.

Code: `src/core/signal_contract.py, in SignalSink.digest_path`; `src/core/signal_contract.py, in DIGEST_MIN_INTERVAL`

Each digest line also counts the records it stands for since that emitter's last line. A passing record the share keeps off the main file is counted there too.

Code: `src/core/signal_contract.py, in SignalSink._digest_rows`; `src/core/signal_contract.py, in SignalSink.flush`

The two busiest emitters belong to the indicator voting engine. They take the digest's ten seconds as their window, kept apart for each market and timeframe. So one market's reading never holds back another's.

Code: `src/trading/ta_engine.py, in TA_EMIT_EVERY`; `src/trading/ta_engine.py, in VotingEngine.compute_all`

The store also keeps counters about itself, so a partial set of records shows. The record feed at the top of the tab shows five of them. Six more describe the limits above, and no screen shows them.

Code: `src/core/signal_contract.py, in SignalSink.health`; `src/gui/main_tabs/system_status_tab_surface.py, in _feed`

| Counter | What it holds | Code |
|---|---|---|
| `age_retired` | The backups of the main file the age limit deleted | `src/core/signal_contract.py, in SignalSink.health` |
| `digest_age_retired` | The backups of the digest file the age limit deleted | `src/core/signal_contract.py, in SignalSink.health` |
| `max_file_age` | The age limit in force, in seconds | `src/core/signal_contract.py, in SignalSink.health` |
| `share_refused` | The passing records the share kept off the live file | `src/core/signal_contract.py, in SignalSink.health` |
| `share_budget` | The bytes one emitter at one place may fill before the file moves on | `src/core/signal_contract.py, in SignalSink._share_budget` |
| `share_identities` | The emitters and places counted against the share since the file last moved | `src/core/signal_contract.py, in SignalSink.health` |

### The messages a run watches

Parts of the program also send each other messages. Each message goes out under a topic name, such as `trade.filled` for a fill.

Code: `src/core/emit_contracts.py, in FILL_TOPIC`

A second list in the code declares the topics a run watches. For each topic, a contract names the fields a message must carry, the fields it may carry, and the words a field may hold.

Code: `src/core/emit_contracts.py, in EmitContract`; `src/core/emit_contracts.py, in CONTRACTS`

An observer counts the messages that arrive. It records each break of a contract as one of three kinds. The kinds are a topic that never sent a message, a missing field, and a value outside its words.

Code: `src/core/emit_contracts.py, in EmitObserver.observe`; `src/core/emit_contracts.py, in EmitObserver.finish`

| Topic | Fields it must carry | What else it may carry | Silence budget | Code |
|---|---|---|---|---|
| `trade.filled` | Every field of the one fill shape, and exactly one of its two fee fields | The target growth of a fold that ran the growth step | None | `src/core/emit_contracts.py, in CONTRACTS`; `src/core/emit_contracts.py, in SETTLED_FILL_FIELDS` |
| `bot.gate_decision` | The market | The market's class, and for the scrum side and the fold side, whether it is armed, what blocks it and the inputs its gates read | 660 seconds | `src/core/emit_contracts.py, in CONTRACTS` |
| `pnl.event` | None | Realised and unrealised profit and loss, and the market | None | `src/core/emit_contracts.py, in CONTRACTS` |
| `ta.voting` | None | The voting panel and its timeframe | 660 seconds | `src/core/emit_contracts.py, in CONTRACTS` |
| `market_inspector.scan_started` | Whether the scan was forced | The number of connectors and the active markets | None | `src/core/emit_contracts.py, in CONTRACTS` |
| `market_inspector.scan_finished` | The number of markets and the scan's length in seconds | The signal and pair counts, the source and an error | None | `src/core/emit_contracts.py, in CONTRACTS` |

The fill contract reads its message flat. It names the two sides and the trade kinds a fill may carry.

Code: `src/core/emit_contracts.py, in CONTRACTS`; `src/core/emit_contracts.py, in FILL_SIDES`; `src/core/emit_contracts.py, in TRADE_TYPES`

The fill's trade kind is named type, where a trade log line names it action. A message with neither fee field reads as a missing field. One with both reads as a bad value.

Code: `src/core/emit_contracts.py, in CONTRACTS`; `src/core/emit_contracts.py, in FILL_FEE_FIELDS`; `src/core/emit_contracts.py, in EmitObserver.observe`

### Silence from a topic

A file of records cannot show silence, because a record is written only when something happens. So the observer reads each topic against the silence budget its contract declares.

Code: `src/core/emit_contracts.py, in EmitObserver.silence`

| Reading | What it means | Code |
|---|---|---|
| unbounded | The topic declares no budget, so silence from it is not evidence. | `src/core/emit_contracts.py, in SILENCE_UNBOUNDED` |
| never | A budget is declared and the topic has sent nothing. Its sender is absent, which is not the same as stopped. | `src/core/emit_contracts.py, in SILENCE_NEVER` |
| within | The topic's last message is inside the budget. | `src/core/emit_contracts.py, in SILENCE_WITHIN` |
| overdue | The topic sent messages, then stopped for longer than its budget. | `src/core/emit_contracts.py, in SILENCE_OVERDUE` |

Two topics declare a budget: the gate decision and the voting panel. Each bot's own loop drives both.

Code: `src/core/emit_contracts.py, in CONTRACTS`; `src/core/emit_contracts.py, in LOOP_DRIVEN_SILENCE_BUDGET`

Their budget is 660 seconds, the age at which the record store reads an emitter as stale. The code takes that age from one place, so the two readings cannot drift apart.

Code: `src/core/emit_contracts.py, in LOOP_DRIVEN_SILENCE_BUDGET`; `src/core/signal_contract.py, in STALE_AFTER`

A fill, a profit movement and a scan each need a trigger, so those topics read unbounded. A caller that replays time faster than the clock passes its own clock.

Code: `src/core/emit_contracts.py, in EmitObserver.silence`

The Simulator holds one observer for each run, over the fill topic and the gate decision topic. It reads the observer's report, silence readings included, when the run closes.

Code: `src/simulator/sim_bus.py, in RunEmitter`; `src/simulator/sim_bus.py, in RunEmitter.close`; `src/simulator/sim_bus.py, in SIM_TOPICS`

One function turns a report into lines: a tally of the silence readings, and one line for each topic that reads never or overdue. Nothing calls it, and no screen shows it.

Code: `src/core/emit_contracts.py, in format_observer_lines`

## The Watchdog

### When the Watchdog runs

The Watchdog runs outside the program it watches, so a crash of the program cannot take the Watchdog down with it.

Code: `acervator_watchdog.py, in _run_watchdog`

The Watchdog starts the platform as a second program, its child. It copies all the child prints to its own window and to a console log.

Code: `acervator_watchdog.py, in ChildRunner.start_with_env`; `acervator_watchdog.py, in ChildRunner._reader_loop`

A built app starts under the Watchdog, and so does a run from the source given the --watchdog option. A built app given --no-watchdog starts with no Watchdog.

Code: `main.py, in _force_watchdog`; `main.py, in _no_watchdog`; `acervator_watchdog.py, in run_self_watchdog`

If the Watchdog cannot start, the platform starts on its own. At start, the Watchdog deletes the heartbeat file a previous run left behind.

Code: `main.py, in _force_watchdog`; `main.py, in main`; `acervator_watchdog.py, in _run_watchdog`

After a ten-second grace, the Watchdog looks at the heartbeat file every two seconds. A hang is a heartbeat file that stays unchanged for more than 60 seconds.

Code: `acervator_watchdog.py, in HeartbeatMonitor.check`; `acervator_watchdog.py, in HEARTBEAT_POLL_INTERVAL`; `acervator_watchdog.py, in DEFAULT_STALL_SECONDS`

On a hang, the Watchdog writes a post-mortem, then stops the child. Run on its own, the Watchdog takes options that change the 60 seconds, or skip the post-mortem or the stop.

Code: `acervator_watchdog.py, in _run_watchdog`; `acervator_watchdog.py, in main`

When the child ends with an error code, the Watchdog writes a post-mortem as well. After a hard crash or a kill by the system, the platform cannot write that record itself.

Code: `acervator_watchdog.py, in _run_watchdog`; `acervator_watchdog.py, in write_postmortem`

Nothing in the platform reads the files the Watchdog writes.

Code: `acervator_watchdog.py, in write_postmortem`; `acervator_watchdog.py, in _record`

### The heartbeat file

The platform rewrites the file heartbeat.txt in the log folder every two seconds, for as long as it runs. The line holds the time and the process number.

Code: `main.py, in _write_heartbeat`; `main.py, in _heartbeat_path`

The Watchdog reads only the time the file last changed. The line inside names the run that wrote it.

Code: `acervator_watchdog.py, in HeartbeatMonitor.check`; `main.py, in _write_heartbeat`

A 2,000-millisecond timer on the window's thread writes the line. So anything that holds that thread also holds the heartbeat.

Code: `main.py, in main`

A start, a restart and the start at launch ask no venue on the window's thread. The connect and the account read of a start run on the venue's own worker.

Code: `src/gui/main_window.py, in MainWindow._on_bot_command`; `src/gui/main_window.py, in MainWindow.run_fleet_sequence`; `src/gui/main_window.py, in MainWindow._begin_venue_start`

The start goes on in the window when the answer lands, so a slow venue does not hold the heartbeat.

Code: `src/gui/main_window.py, in MainWindow._run_venue_start`

Six presses and screens ask their venue on a thread of their own, through one helper.

Code: `src/gui/venue_wait.py, in VenueWait`

| Press or screen | What it asks the venue | Code |
|---|---|---|
| Settings, Test Connection and Add | Whether the keys work with the venue | `src/gui/settings_dialog.py, in SettingsDialog._start_test` |
| Settings, sign-in with a code | The sign-in | `src/gui/settings_dialog.py, in SettingsDialog._connect_verification_code_venue` |
| Settings, sign-in in the browser | The sign-in | `src/gui/settings_dialog.py, in SettingsDialog._connect_browser_venue` |
| The new-bot wizard | Its market list | `src/gui/bot_wizard.py, in _load_markets` |
| Create, on the +Fleet menu | The venue, once for the whole batch | `src/gui/fleet_creation.py, in FleetBatch.start` |
| The pre-flight check | The bot's market and target, before the bot is made | `src/gui/main_window.py, in MainWindow._preflight_then_create` |

### Post-mortem bundles

Each post-mortem is a folder in the log folder, named for the moment it is written. It holds a summary and a copy of the console log.

Code: `acervator_watchdog.py, in write_postmortem`

The folder also holds copies of the newest crash log, fault-handler log and thread-violation log.

Code: `acervator_watchdog.py, in write_postmortem`; `acervator_watchdog.py, in _recent_file`

A hang writes two folders: one while the child still runs, and one after the Watchdog stops it.

Code: `acervator_watchdog.py, in _run_watchdog`

The console log moves to a backup at 100 MB, and three backups stay.

Code: `acervator_watchdog.py, in ChildRunner.ROTATE_BYTES`; `acervator_watchdog.py, in ChildRunner.ROTATE_KEEP`; `acervator_watchdog.py, in ChildRunner._rotate_if_needed`

Two limits bound the folders. The newest twenty stay, and a folder older than thirty days goes, whatever its place.

Code: `acervator_watchdog.py, in POSTMORTEM_KEEP_LATEST`; `acervator_watchdog.py, in POSTMORTEM_MAX_AGE_DAYS`; `acervator_watchdog.py, in prune_postmortem_bundles`

The Watchdog applies both limits when it starts and after each post-mortem it writes.

Code: `acervator_watchdog.py, in _run_watchdog`; `acervator_watchdog.py, in write_postmortem`

At start, the Watchdog also names the size of the log folder. Past 5 GB it adds a warning, and it deletes nothing.

Code: `acervator_watchdog.py, in report_log_dir_footprint`; `acervator_watchdog.py, in POSTMORTEM_SIZE_WARN_BYTES`

### One encoding for the child, the pipe and the log

Three places carry the child's text: what the child prints, what the pipe hands back, and what the console log holds.

Code: `acervator_watchdog.py, in ChildRunner._start_internal`

Text with no named encoding falls back to the computer's own setting. So the Watchdog names one encoding, UTF-8, which can carry every character, at all three places.

Code: `acervator_watchdog.py, in CHILD_IO_ENCODING`; `acervator_watchdog.py, in ChildRunner.child_env`

Both ways of starting the child, the built app and the source run, take their settings from one place. The pipe, the console log and each new log file after a backup name the same encoding.

Code: `acervator_watchdog.py, in ChildRunner.child_env`; `acervator_watchdog.py, in ChildRunner._start_internal`; `acervator_watchdog.py, in ChildRunner._rotate_if_needed`

The Watchdog sets its own window's output to that encoding too, because it passes each child line on to it.

Code: `acervator_watchdog.py, in _set_relay_encoding`

A character the encoding cannot carry becomes a stand-in mark. So the child does not stop on it, and the reader loses no line.

Code: `acervator_watchdog.py, in CHILD_IO_ERRORS`

The start also reads the computer's identity in UTF-8, with the same stand-in rule, on macOS and on Linux. Neither reader catches a decoding error, so the stand-in rule keeps one from ending the start.

Code: `src/core/instance_guard.py, in _machine_id_linux`; `src/core/instance_guard.py, in _machine_id_darwin`

## The crash log

### The six writers

Each start of the program opens its own crash log in the log folder, named for the moment it starts. The Watchdog copies the newest one into each post-mortem.

Code: `main.py, in _get_crash_log_path`; `acervator_watchdog.py, in write_postmortem`

Six writers reach the crash log.

Code: `main.py, in _crash_log`

| Writer | What reaches it | When it is set up | Code |
|---|---|---|---|
| The main error hook | An error nothing catches | At import, before the window exists | `main.py, in _install_diagnostic_hooks` |
| The thread error hook | The same, on a worker thread | At import | `main.py, in _install_diagnostic_hooks` |
| The clean-up error hook | A failure Python cannot pass on, such as one in a clean-up step or at exit | At import | `main.py, in _install_unraisable_hook` |
| The crash-log handler | Every log line at ERROR and above | At import | `main.py, in _install_crash_log_handler`; `main.py, in _CrashLogHandler` |
| The Qt message handler | Every message Qt writes | Once the application object exists | `main.py, in _install_qt_message_handler` |
| The work loop's error handler | An error the background work loop reports | Before the loop's timer starts | `main.py, in _install_asyncio_handler` |

Five writers start each entry with one line that names the time, a category and the thread. An entry for an error carries the error's frames on the lines below.

Code: `main.py, in _crash_entry`; `main.py, in _crash_record`

```
[<time>] [<category>] [thread=<thread name>] <message>
```

The clean-up error hook writes its own block instead. The block opens with `[UNRAISABLE]` and the error, and it names no time.

Code: `main.py, in _unraisable_report`

The crash-log handler sees an error the hooks cannot. A broad catch that reports the error through the log at ERROR, then goes on, reaches no hook.

Code: `main.py, in _CrashLogHandler`

The log manager stops the application's own log lines from reaching the root log. So the handler attaches to both logs.

Code: `main.py, in CRASH_LOG_HANDLER_LOGGERS`; `src/core/logging_engine.py, in LogManager.__init__`

A log line that carries no error of its own takes any error that is live where it was logged. Its entry then reads "exception live at log time".

Code: `main.py, in _CrashLogHandler._write`

A line that carries an error reads "exception declared on the record". A fault logged below ERROR, such as a debug line, reaches none of the six writers.

Code: `main.py, in _CrashLogHandler._write`; `main.py, in _install_crash_log_handler`

### A fault that cannot be printed

An entry names the error's type and its message first, then its frames. Each name is read through a guard, so a name whose text fails cannot stop the write.

Code: `main.py, in _crash_record`; `main.py, in _exc_headline`; `main.py, in _safe_text`

The type and the message reach the file even when no frame can be read.

Code: `main.py, in _crash_record`

The standard printer of frames fails when a module it needs is gone, or when the error's own text fails. The entry then reads the frames itself.

Code: `main.py, in _render_traceback`; `main.py, in _frame_text`

A frame the entry cannot read is written as `<frame unreadable>`.

Code: `main.py, in _traceback_frames`

### A repeating entry

An entry equal to the one before it is counted, not written. The count lands as one REPEAT entry when a different entry arrives.

Code: `main.py, in _crash_log`; `main.py, in _release_crash_repeats`

The count also lands at the hundredth repeat, and when the program exits. The first copy of an entry is always written. No category is silenced, and no distinct entry is dropped.

Code: `main.py, in CRASH_REPEAT_RELEASE_AT`; `main.py, in _flush_crash_repeats`; `main.py, in _crash_log`

```
[<time>] [REPEAT] [thread=<thread name>] previous <category> entry repeated <count> more times
```

The count catches an entry that repeats with nothing between. Two entries that take turns are each written every time.

Code: `main.py, in _crash_log`

### The exchange tab privacy sweep

The privacy button runs a sweep. The sweep refreshes the privacy marks across the window, and the bot rows of each exchange tab.

Code: `src/gui/main_tabs/privacy_slot.py, in PrivacySlotMixin._on_privacy_slot_pressed`; `src/gui/main_window.py, in MainWindow.refresh_all_privacy_widgets`

A failure in the exchange tabs' part reports through one of two faults. Each fault names what stopped and what you lose. A failure anywhere else in the sweep writes only a debug line.

Code: `src/gui/main_window.py, in MainWindow.refresh_all_privacy_widgets`

| What stops | What the line says you lose | Code |
|---|---|---|
| The exchange tab bot list | Every bot row on each exchange tab keeps its last figures and stops refreshing. | `src/gui/main_window.py, in MainWindow._tab_bots_fault` |
| The exchange tab privacy button | The privacy button on each exchange tab stops following the privacy mode it is set to. | `src/gui/main_window.py, in MainWindow._tab_privacy_fault` |

Each fault writes one line, then holds back for thirty seconds. Failures inside that window are counted, not written. Each later window doubles, up to five minutes.

Code: `src/exchange/lazy_singleton.py, in ThrottledFault.note_failure`; `src/exchange/lazy_singleton.py, in DEFAULT_BASE_COOLOFF_S`; `src/exchange/lazy_singleton.py, in DEFAULT_MAX_COOLOFF_S`

Only the first line of an outage is at ERROR, so only that line reaches the crash log. The later lines are warnings, so they stay out of it.

Code: `src/exchange/lazy_singleton.py, in ThrottledFault.note_failure`; `main.py, in _CrashLogHandler`

| When | The line starts with | Level | Code |
|---|---|---|---|
| The first failure | FEATURE OFFLINE | ERROR | `src/exchange/lazy_singleton.py, in ThrottledFault._offline_line` |
| A failure after a window ends | FEATURE STILL OFFLINE | Warning | `src/exchange/lazy_singleton.py, in ThrottledFault._still_offline_line` |
| The first success once a window ends | FEATURE RESTORED | Warning | `src/exchange/lazy_singleton.py, in ThrottledFault._restored_line` |

The window's reads of the currency rates and of the market pairs each report through a fault of the same kind.

Code: `src/gui/main_window.py, in MainWindow._currency_pump_fault`; `src/gui/main_window.py, in MainWindow._scout_pump_fault`

### A stopped work loop

A 50-millisecond timer advances the background work loop. That loop runs every bot's venue reads.

Code: `main.py, in _make_async_pump_timer`

When the call that advances the loop fails, the loop does not move on that tick. While it keeps failing, every bot stops reading its venue. Every figure on screen keeps its last value.

Code: `main.py, in _make_async_pump_timer`; `main.py, in PumpStallReport._stopped_line`

A report writes a line at the first failure, naming the cause. While the failures go on, it writes one more line every thirty seconds.

Code: `main.py, in PumpStallReport.note_failure`; `src/exchange/lazy_singleton.py, in DEFAULT_BASE_COOLOFF_S`

Once the failures have lasted sixty seconds, one line asks for a restart: close the platform and start it again.

Code: `main.py, in PumpStallReport.note_failure`; `src/exchange/fetch_stall.py, in STALL_THRESHOLD_SECONDS`

| When | The line starts with | Code |
|---|---|---|
| The first failure | BACKGROUND WORK STOPPED | `main.py, in PumpStallReport._stopped_line` |
| Each further thirty seconds of failures | BACKGROUND WORK STILL STOPPED | `main.py, in PumpStallReport._still_stopped_line` |
| Sixty seconds of failures | RESTART NEEDED | `main.py, in PumpStallReport._restart_line` |
| The first call that advances the loop again | BACKGROUND WORK RUNNING AGAIN | `main.py, in PumpStallReport._running_line` |

The sixty seconds are the span after which an exchange tab's red line says its fetching has stopped. So the two agree on when a stop begins.

Code: `src/exchange/fetch_stall.py, in stall_seconds`; `src/gui/main_tabs/exchange_tab_surface.py, in pool_stopped_words`

The thirty seconds are the window every other feature fault uses.

Code: `src/exchange/lazy_singleton.py, in DEFAULT_BASE_COOLOFF_S`

## The log folder

One function names the log folder. The ACERVATOR_CRASH_LOG_ROOT environment setting names it, else it is the .acervator_logs folder in your home folder. An empty setting counts as unset.

Code: `src/core/log_paths.py, in resolve_log_root`; `src/core/log_paths.py, in LOG_ROOT_ENV`

The entry point writes four files there: the crash log, the fault-handler log, the stale-build marker and the heartbeat file.

Code: `main.py, in _crash_log_root`; `main.py, in _get_crash_log_path`; `main.py, in _setup_faulthandler`; `main.py, in _check_stale_dist_binary`; `main.py, in _heartbeat_path`

Every folder of the log tree sits under it as well. Each folder's function reads the setting again on each call. With the setting unset, a home folder pointed elsewhere moves every one of them.

Code: `src/core/log_paths.py, in resolve_log_root`; `src/core/log_paths.py, in get_log_root`

| Folder | Code |
|---|---|
| activity | `src/core/log_paths.py, in get_activity_dir` |
| api | `src/core/log_paths.py, in get_api_dir` |
| console | `src/core/log_paths.py, in get_console_dir` |
| trade | `src/core/log_paths.py, in get_trade_dir` |
| pnl, inside trade | `src/core/log_paths.py, in get_pnl_dir` |
| history, inside trade | `src/core/log_paths.py, in get_history_store_dir` |
| exchange_values, inside trade | `src/core/log_paths.py, in get_exchange_values_dir` |
| price_minutes, inside trade | `src/core/log_paths.py, in get_price_minutes_dir` |
| gate, inside trade | `src/core/log_paths.py, in gate_root` |
| exchange_history | `src/core/log_paths.py, in get_exchange_history_dir` |
| _meta | `src/core/log_paths.py, in get_meta_dir` |
| reports | `src/core/log_paths.py, in get_reports_dir` |
| sim | `src/core/log_paths.py, in get_sim_dir` |
| signals | `src/core/log_paths.py, in get_signals_dir` |

The Watchdog reads the setting once, when it starts, and hands its child the same settings. So its console logs, post-mortem folders and error log land in that folder.

Code: `acervator_watchdog.py, in LOG_DIR`; `acervator_watchdog.py, in ERROR_LOG_PATH`; `acervator_watchdog.py, in ChildRunner.child_env`

The Watchdog also looks for the heartbeat file there, where the platform writes it.

Code: `acervator_watchdog.py, in HEARTBEAT_PATH`; `main.py, in _heartbeat_path`

A call that reaches the window off its own thread is refused. The refusal goes to a dated thread-violation log in the log folder.

Code: `src/gui/main_window.py, in MainWindow._on_api_event`

The Paper tab and the Sim tab write their refusals to the same log.

Code: `src/gui/paper/paper_trading_tab_surface.py, in api_event_off_thread`; `src/gui/simulator/sim_trading_tab_surface.py, in api_event_off_thread`

## The periodic memory collection

Python's automatic memory clean-up is off. A timer on the window's thread collects in its place every five seconds. So the clean-up never runs on an exchange worker thread.

Code: `main.py, in main`; `main.py, in GC_TICK_INTERVAL_MS`

A quick pass looks only at the objects made since the last pass. A full pass looks at every live object, so it touches every page of memory the program holds.

Code: `main.py, in periodic_gc_generation`

Eleven ticks in twelve run the quick pass, and the twelfth runs the full pass. So one full pass runs each minute.

Code: `main.py, in periodic_gc_generation`; `main.py, in GC_FULL_EVERY_TICKS`

A loop of objects that point at each other, and that outlives a quick pass, waits up to a minute for the full pass. An object outside such a loop is freed the moment nothing points at it.

Code: `main.py, in periodic_gc_generation`

Back to [the subsystem index](README.md).
