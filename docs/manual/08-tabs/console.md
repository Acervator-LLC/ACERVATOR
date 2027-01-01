# Console

This tab is focused on displaying Python activity and errors. The lower half, which is displaying the Emitter Network activity, will be migrated to the System Status Tab (under the Watchdog). That tab is to be built in the near future.

Now: the Status tab is built. The Emitter Network's records still draw in the lower half of this tab.

Code: `src/gui/main_tabs/console_tab.py, in ConsoleTabMixin._build_console_tab`; `src/gui/main_tabs/system_status_tab.py, in SystemStatusTabMixin._build_system_status_tab`; `src/gui/main_window.py, in MainWindow._drain_signals`

![The Console tab: the log tail above, the Emitter Network below.](p34-i0.png)

## What builds it

One builder makes the Console tab for both builds. It asks the list of screens which tab to draw. A build made for Qt draws the Qt tab, and every other build draws the React tab.

Code: `src/gui/main_tabs/console_tab.py, in ConsoleTabMixin._build_console_tab`; `src/gui/variant_surface.py, in surface_class`; `src/gui/variant_surface.py, in _qt_console`; `src/gui/variant_surface.py, in _react_console`

The builder takes six parts from the tab. They are the log pane, the signal pane, the Pause button, the pause indicator, the pause timer and the log handler. It connects the Pause and Clear presses. Then it attaches the log handler, starts two timers and adds the tab to the tab row.

Code: `src/gui/main_tabs/console_tab.py, in ConsoleTabMixin._build_console_tab`; `src/gui/main_tabs/console_tab.py, in ConsoleTabMixin._console_pressed`

The Qt tab draws a bar of controls above two panes. A divider splits the two panes three parts to two, with the log pane on top. The React tab holds the same six parts and draws the whole tab on one web page. Both tabs give the parts the same names, so the pause, the drain and the health timer make the same calls on either build.

Code: `src/gui/qt_console_tab.py, in ConsoleQtTab.__init__`; `src/gui/react_console_tab.py, in ConsoleReactTab.__init__`; `src/gui/main_tabs/console_tab_surface.py, in SPLITTER`

The two timers start with the tab. The drain timer reads the Emitter Network every half second. The health timer checks the drain every 5 seconds. The builder also sets the drain's seven counters to zero. A third timer, the pause timer, runs only while Pause holds the panes.

Code: `src/gui/main_tabs/console_tab.py, in ConsoleTabMixin._start_console_timers`; `src/gui/main_tabs/console_tab_surface.py, in DRAIN_INTERVAL_MS`; `src/gui/main_tabs/console_tab_surface.py, in HEALTH_INTERVAL_MS`

## Upper pane: the Python log

The upper pane shows the program's log lines. You can read it but not type in it. It uses the Consolas font at 9 points, and long lines do not wrap. It keeps the newest 2,000 lines. Older lines drop off the top, so the pane never grows past that size.

Code: `src/gui/qt_console_tab.py, in ConsoleQtTab.__init__`; `src/gui/main_tabs/console_tab_surface.py, in PANE_MAX_BLOCKS`

In the React build, the same calls land on a pane that the page draws. That pane keeps the same 2,000 lines. The tab waits until the program ends its current step. Then it sends the page one update for every line that step added. A drain that adds 200 records still updates the page only once.

Code: `src/gui/react_console_tab.py, in PagePane`; `src/gui/react_console_tab.py, in ConsoleReactTab.redraw`; `src/gui/react_console_tab.py, in ConsoleReactTab._push_now`

A log handler turns each log record into one line. A relay carries the line to the window's own thread, and the line is painted there. That way, a log line from any part of the program reaches the pane safely. Both builds attach the same handler, so the pause buffer, the level colours and the notice of dropped lines work the same way on each.

Code: `src/gui/main_tabs/console_log_handler.py, in _QtLogHandler.emit`; `src/gui/main_tabs/console_log_handler.py, in _QtLogRelay`

The handler listens to two loggers: the root logger and the application's own logger. It needs both. The program's log manager stops the application's logger from passing its lines on to the root logger.

Code: `src/gui/main_tabs/console_tab_surface.py, in HANDLER_LOGGERS`; `src/core/logging_engine.py, in LogManager.__init__`

### The handler level

The tab sets its own handler to show every level, from debug up. It changes no logger's own level, so the other log outputs keep what they had. Each tab sets that level and the line format on its own handler.

Code: `src/gui/qt_console_tab.py, in ConsoleQtTab.__init__`; `src/gui/react_console_tab.py, in ConsoleReactTab.__init__`; `src/gui/main_tabs/console_tab_surface.py, in HANDLER_LEVEL`

### What a line shows

Each line shows the time, the level, the name of the logger and the message. The figure at the top of this page shows lines from three loggers.

Code: `src/gui/main_tabs/console_tab_surface.py, in LOG_FORMAT`

| Logger | What it writes | Code |
| ------ | -------------- | ---- |
| `acervator.scrumming` | The bots' warnings | `src/trading/scrumming/execution.py, in logger` |
| `acervator.api` | The exchange calls | `src/exchange/api_logger.py, in logger` |
| `acervator.gui` | The window's own lines, such as the feed of the panels | `src/gui/main_window.py, in logger` |

Each of the five levels has its own colour: debug, info, warning, error and critical. Debug is the most muted. The figure shows three of them: warning, info and debug. A message that holds the words INDICATOR PANEL paints in the accent colour, whatever its level.

Code: `src/gui/main_tabs/console_log_handler.py, in _QtLogHandler.COLORS`; `src/gui/main_tabs/console_log_handler.py, in _QtLogHandler.emit`

The warning repeated in the figure is a refused claim. The claim registry refuses a claim that would take the claims on an asset past the holdings. Its message names the claims already held, the units asked for and the holdings.

Code: `src/trading/capital_reservation.py, in CapitalReservationRegistry.reserve`

The FETCH_OHLCV line in the figure names the twelve indicators the voting engine builds. The Indicator Voting Panel shows the same twelve.

Code: `src/trading/container/config.py, in PANEL_INDICATOR_COUNT`

A tag inside a log message shows as written. The pane never reads it as formatting. The Qt pane and the React pane both put each log line in as plain text.

Code: `src/gui/main_tabs/console_log_handler.py, in _QtLogHandler._append_to_widget`; `src/gui/react_console_tab.py, in PagePane.append_line`

Each Emitter Network record reaches the lower pane as a line with colour formatting. The Qt pane reads that formatting for its colours. The React pane takes the formatting out, and keeps the line's words and its first colour.

Code: `src/gui/react_console_tab.py, in PagePane.appendHtml`; `src/gui/main_tabs/console_tab_surface.py, in line_text`; `src/gui/main_tabs/console_tab_surface.py, in line_channels`

## Pausing

Pause and Clear sit in a bar above the upper pane. Pause holds both panes. New log lines wait in a buffer of up to 5,000 lines, and the drain of the lower pane stops. While Pause holds, the button reads Resume. Twice a second, the indicator beside it counts the waiting lines, with the buffer's limit and any lines dropped.

Code: `src/gui/main_window.py, in MainWindow._toggle_console_pause`; `src/gui/main_window.py, in MainWindow._refresh_console_pause_indicator`; `src/gui/main_tabs/console_log_handler.py, in _QtLogHandler._append_to_widget`

Resume shows the waiting lines in the order they came. If the buffer was full, one notice line names how many lines were dropped, so a gap is never silent. The next drain reads every record that came in while the lower pane was held.

Code: `src/gui/main_tabs/console_log_handler.py, in _QtLogHandler.set_paused`; `src/gui/main_window.py, in MainWindow._drain_signals`

Clear empties the upper pane. It does not touch the log files on disk.

Code: `src/gui/main_tabs/console_tab.py, in ConsoleTabMixin._console_pressed`; `src/gui/main_tabs/console_tab_surface.py, in CLEAR_BUTTON_TOOLTIP`

## Lower pane: the Emitter Network

The lower pane opens with the header "SIGNALS — name · expected · actual". The drain runs twice a second. Each pass reads the records that came in since the last pass, and draws the newest 200 of them. When a pass skips older records, one marker line above the 200 says how many it skipped. The marker also names the file that keeps every record, so nothing is lost.

Code: `src/gui/main_window.py, in MainWindow._drain_signals`; `src/gui/main_tabs/main_window_surface.py, in signal_gap_marker_text`

Each record draws one line. The line starts with a mark. The mark is OK for a check that passed, and FAIL for a check that failed. A record that checks nothing gets two dashes. Then come the signal's name and the place in the code that sent it. Last come the value seen, after "got=", and the value expected, after "exp=", when the record holds one.

Code: `src/gui/main_window.py, in MainWindow._drain_signals`

A check that passes is recorded, as well as one that fails. A place in the code that never ran therefore reads differently from one that always passed.

Code: `src/core/signal_contract.py, in emit`

The place is the file name and the line number of the code that sent the record. It is read when the record is made, so it moves whenever the code moves. The line numbers in the figure name places in the build that the figure shows.

Code: `src/core/signal_contract.py, in _caller_site`

The drain reads the record store that the window's own thread writes to, which is the store of the whole program. A Simulator run writes its records into the record file of the Simulator's logs. The Simulator's tablet fetch sends its records to the Simulator's store. Neither reaches this pane. The Simulator's presses on the window's thread do reach it. [The Simulator page](simulator.md#what-a-run-writes) says what a run writes.

Code: `src/core/signal_contract.py, in get_sink`; `src/simulator/sim_bus.py, in routed_run`

The store also marks each record with how often it should come, how long it may stay silent, and the tab it belongs to. This pane draws none of the three. [The Status tab page](system-status.md) says what each one holds.

Code: `src/core/signal_contract.py, in SignalSink.emit`

The drain keeps seven counters. Three count records: the records read, drawn and skipped. One holds the number of the last record read. One counts the drain's passes, and one counts the marker lines drawn. The last holds the passes the health timer saw at its last check. A pass counts even when no record came in. A quiet store therefore reads differently from a stopped timer.

Code: `src/gui/main_tabs/console_tab.py, in ConsoleTabMixin._start_console_timers`; `src/gui/main_window.py, in MainWindow._drain_signals`

Every 5 seconds, the health timer makes three checks from the counters. The first compares the records drawn with the records read. The second compares the lines the pane holds with the lines drawn. The third asks whether the drain ran since the last check. A check that passes is recorded at most once every 30 seconds, and a check that fails is recorded every time.

Code: `src/gui/main_window.py, in MainWindow._emit_console_health`; `src/core/signal_contract.py, in emit`

## Bridge

The Electron desktop shell reaches this tab through two named calls.

Code: `src/core/desktop_bridge.py, in build_registry`

| Call | What it serves | Code |
| ---- | -------------- | ---- |
| `console.tab` | Both panes | `src/gui/main_tabs/console_tab_surface.py, in view_model`; `src/gui/web/console_tab.js, in renderTab` |
| `console.log_lines` | The log lines | `src/gui/main_tabs/console_log_surface.py, in view_model`; `src/gui/web/console_log.js, in renderLog` |

The tab's declarations hold three pieces as plain data. With them, the React tab and the desktop shell keep the same limit, counters and line format as the Qt tab.

Code: `src/gui/main_tabs/console_tab_surface.py, in build_view_model`

| Piece | What it holds | Code |
| ----- | ------------- | ---- |
| The pane buffer | The text of one pane, with the same 2,000-line limit | `src/gui/main_tabs/console_tab_surface.py, in ConsolePane` |
| The drain counters | The same seven counters | `src/gui/main_tabs/console_tab_surface.py, in SignalLedger` |
| The line formatter | The same line format the tab's handler uses | `src/gui/main_tabs/console_tab_surface.py, in format_record` |

## The gate and fire lines

A bot writes its trade lines to its bot log. The Trading Gate Activity pane on the Live tab draws them, as [the two log panes](../06-trading-tab.md#the-two-log-panes) describes. A diagnostics log file keeps them too. This tab's upper pane shows the Python log lines named below.

Code: `src/core/logging_engine.py, in LogManager._on_bot_log_bus`

Each tick whose gate lights changed writes one GATES line to the bot log. The line says whether each side, scrum and fold, is armed, or names the labels that block it. Then it gives the price and the panel's counts of bullish, bearish and neutral votes. A tick whose lights did not change writes nothing.

Code: `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._emit_gate_light_line`; `src/trading/scrumming/snapshots.py, in _gate_line_text`

The same change writes one info line to this tab's upper pane. That line holds the lights, both lists of blockers and the whole voter panel. Its first field is the first 8 characters of the bot's id:

Code: `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._emit_gate_light_line`

```
Bot <id> GATES <lights> | scrum <blockers> | fold <blockers> | <panel>
```

A scrum or a fold that fires writes one TRADE FIRED line to the bot log. The line names the side and the price, then the side's own decision figures, then the voter panel.

Code: `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._emit_trade_fire_snapshot`

The voter panel prints as the three counts, then one group for each direction, strongest confidence first. A voter's weight is a setting that does not change between ticks, so it is not printed. A neutral voter has zero confidence, so only its name is printed. A voter that carries an ADX, Z-score or efficiency ratio reading also shows that reading.

Code: `src/trading/scrumming/snapshots.py, in _panel_line`; `src/trading/scrumming/snapshots.py, in _panel_counts`

Five more emitters sit in the same part of the bot's code.

Code: `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin`

| Emitter | What it writes | Code |
| ------- | -------------- | ---- |
| The trade notification | One line that starts TRADE NOTIFICATION, then names the trade's role, its market and its stage | `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._emit_trade_notification` |
| The voting panel at a fill | One event when each fill is booked, kept in the voting log | `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._emit_voting_panel_snapshot_at_fire` |
| The gate decision at a fill | One event when each fill is booked, kept in the gate log | `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._emit_gate_decision_at_fire` |
| The gate decision of a quiet tick | One event for each new refusal while the ticks fire nothing, kept in the gate log | `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._emit_gate_decision_at_quiet_tick` |
| A refused Manual Fire press | A REFUSED notification and one gate decision event | `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._note_press_refusal_row` |

[The History tab](history.md#gate-analysis) joins the voting panel and the gate decision to each fill.

Code: `src/gui/history_tab.py, in read_join_indexes`

## Capital reservation lines

A bot claims the units it works with, so a second bot on the same asset cannot sell them. The bot places its claim at the top of a tick, on the first tick that knows a price. A later tick changes the claim's size when the size it needs moves by more than 1 percent. Adding a bot to the fleet places no claim. The claim registry keeps the claims in memory and in its claim file. Each line below reaches this tab's upper pane.

Code: `src/trading/scrumming/capital_reservation_mixin.py, in CapitalReservationMixin._ensure_capital_reservation`; `src/trading/scrumming_bot.py, in ScrummingBot.tick`; `src/trading/capital_reservation.py, in CapitalReservationRegistry`

### A sale whose claim check raises

Before a sale, the bot asks the registry how many units the other bots leave it. If that check fails with an error, the bot writes one warning here and refuses the sale. A check that cannot answer does not allow a sale. The bot log reads "SELL REFUSED (capital reservation unreadable)". A SCRUM notification at the REFUSED stage gives the same reason.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_sell`

```
Bot <id> sell of <units> <asset> is NOT bounded by any other bot's capital
reservation: the pre-check raised <error type>: <error text>. A sibling bot's
claim on this asset is invisible to this sell.
```

The warning comes once. It comes again on a new candle, or after the price moves a tenth of a percent, as [one line per reason per candle](../06-trading-tab.md#one-line-per-reason-per-candle) describes.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._refusal_is_new`; `src/trading/scrumming/execution.py, in REFUSAL_HOLD_MOVE_FRACTION`

### A claim file that will not read

The registry reads the claim file once, when the program starts. A file that will not read is caught there, and the registry writes an error here. The claim table is then empty because nothing was read. An empty table here is not the same as a file that holds no claims.

Code: `src/trading/capital_reservation.py, in CapitalReservationRegistry._load`

The registry then refuses to answer the sale check, and the sale check turns that refusal into a refused sale. The message names the file and the asset. It says that no other bot's claim is known, and it says to repair or move the file and restart.

Code: `src/trading/capital_reservation.py, in CapitalReservationRegistry.effective_available`; `src/trading/capital_reservation.py, in ClaimsUnreadable`

The registry also writes no claim file it could not read. That write would replace the operator's claims with the few claims this run knows. Instead it writes an error that names the file and the count of changes that are not on disk.

Code: `src/trading/capital_reservation.py, in CapitalReservationRegistry._save`

### A claim that never reached the disk

A failed write does not stop the bot. The registry writes an error that names the file, the reason and the count of changes that are not on disk.

Code: `src/trading/capital_reservation.py, in CapitalReservationRegistry._save`

The line that records a claim names `on_disk`. It is an error line when the value is False, and an info line when it is True. Read the last such line, not the first. A claim that the disk does not hold lasts for this run only, and the next start loses it.

Code: `src/trading/capital_reservation.py, in CapitalReservationRegistry.reserve`

### A claim the bot does not place

The bot reads its exchange balance before it claims. If the read fails, it answers no figure and writes one warning. The warning names the bot, the asset, the exchange and the error. The line therefore tells an exchange that refused apart from an exchange that answered zero.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._get_cached_exchange_balance`

```
Bot <id> could not read its <asset> balance on <exchange> (<error type>:
<error text>). No holdings figure bounds a claim, so no new claim is placed
and no standing one is resized. Retrying next call.
```

A balance that did not read is not a balance of zero, and it does not allow a claim. The claim step stops on that answer. It places no new claim, and it changes the size of no claim the bot holds. A bot that holds no claim yet also writes a warning that names the bot and the asset. The step tries again on the next call.

Code: `src/trading/scrumming/capital_reservation_mixin.py, in CapitalReservationMixin._ensure_capital_reservation`

### The Extractor's claim

The Extractor reads the balance of its base currency in the same way. If the read fails, it answers no figure and writes its own warning, with the bot, the asset and the error. The step that sets the Extractor's chunk size then places no claim. It writes one more warning, which names the bot and the asset.

Code: `src/trading/extractor_bot.py, in ExtractorBot._read_base_holdings`; `src/trading/extractor_bot.py, in ExtractorBot.set_initial_chunk_rate`

```
Bot <id> could not read its <asset> balance; placing no claim, because no
holdings figure bounds it.
```

The same step also writes a warning and runs with no claim when the base currency is empty, and when the claim itself fails. The Extractor claims once in each run, so it does not try again on a later call. The next start reads the balance again.

Code: `src/trading/extractor_bot.py, in ExtractorBot.set_initial_chunk_rate`

### The bots named in a refused sale

A sale stops when other bots claim the units. The bot log names each bot that holds a claim, with the units it holds. This pane gets one info line with the units asked for and the units left.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_sell`

Stopping a named bot releases its claim. No page edits the claim table, so the refusal names no page.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.stop`; `src/trading/scrumming/capital_reservation_mixin.py, in CapitalReservationMixin._release_capital_reservation`

### A claim that expires on its own clock

A bot sends a heartbeat while it runs. A bot that stops sending one would leave a claim that blocks every other bot on the same asset. The registry therefore drops a claim after 120 seconds with no heartbeat. Each drop writes one warning.

Code: `src/trading/capital_reservation.py, in CapitalReservationRegistry.prune_expired`; `src/trading/capital_reservation.py, in HEARTBEAT_TTL`

For the first 60 seconds after a start, the registry keeps every claim it read from the claim file. That time lets each bot send its first heartbeat.

Code: `src/trading/capital_reservation.py, in RESTART_GRACE_SECONDS`; `src/trading/capital_reservation.py, in CapitalReservationRegistry.prune_expired`

The sale check and the heartbeat run the expiry check at most once every 30 seconds. The sale check runs it before it answers. The heartbeat runs it after it stamps the bot, so a running bot never drops its own claim. Each new claim runs the expiry check every time, before it adds up the claims on the asset. No setting changes these times.

Code: `src/trading/capital_reservation.py, in CapitalReservationRegistry._prune_on_schedule`; `src/trading/capital_reservation.py, in HEARTBEAT_INTERVAL`; `src/trading/capital_reservation.py, in CapitalReservationRegistry.reserve`

## Trade notifications and refusals

Three topics sit on the Trading tab's page, with [the two log panes](../06-trading-tab.md#the-two-log-panes) that draw them. They are the stage word of a trade notification, the guard that writes one line per reason per candle, and the seven state lines.

Code: `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._emit_trade_notification`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._refusal_is_new`

A parked bot writes its state once, then nothing until something changes. The voting event that the Indicator Voting Panel reads is not held back. It comes on every pass, with a limit on how long it may stay silent. The bot log has no such limit, so a quiet pass raises no fault.

Code: `src/core/emit_contracts.py, in CONTRACTS`

## A sealed fleet

A password can seal the saved fleet. A launch that finds the fleet sealed, and holds no key for it, draws every screen and loads no bot. The Trading Gate Activity pane gets one line that says the fleet starts when the password is given. This tab's upper pane gets three lines: the sealed note, the same line, and the instance guard's note. A locked launch is not an error, and it writes no fault.

Code: `main.py, in main`; `src/core/state_manager.py, in FLEET_SEALED_NOTE`; `src/gui/main_window.py, in MainWindow.hold_fleet_for_unlock`; `src/core/instance_guard.py, in FLEET_SEALED_WITHHELD_LOG`

### The three launches

One answer decides the lock for every launch site, so no two sites can decide it differently. The answer first reads a plain-text latch in the saved file. It reads whether the file is really sealed only when the latch is set.

Code: `src/core/state_manager.py, in StateManager.launch_classification`; `src/core/state_manager.py, in StateManager.latch_on`

| The saved file | The answer | What the launch does | Code |
| -------------- | ---------- | -------------------- | ---- |
| No latch | open | Restores the fleet and makes the start ready | `src/core/state_manager.py, in LAUNCH_OPEN` |
| A latch, and the key is held | unlocked | The same, with the sealed fleet opened | `src/core/state_manager.py, in LAUNCH_UNLOCKED` |
| A latch, and no key | locked | Draws every screen, loads no bot, and records why | `src/core/state_manager.py, in LAUNCH_LOCKED` |

### Where the latch is read

The launch reads the answer before it sets up the fleet start and its backup timer. Both sit in a branch that a locked launch never takes. No bot starts, and nothing is set to start one. A locked launch instead holds the fleet, and sets the unlock screen to open when the splash screen closes. If the splash screen cannot take that step, a timer opens the unlock screen after 9.5 seconds.

Code: `main.py, in main`

### The lines a sealed fleet writes

The window writes these lines to the Trading Gate Activity pane. The line of a locked launch also reaches this tab's upper pane, as an info line. One module declares every line, so the Qt build and the React build show the same words.

Code: `src/gui/main_window.py, in MainWindow.hold_fleet_for_unlock`; `src/gui/main_window.py, in MainWindow.unlock_fleet`

| When | The line | Code |
| ---- | -------- | ---- |
| A locked launch | The saved fleet is sealed. Every screen is open and no bot is loaded. The fleet starts when the unlock password is given. | `src/gui/main_tabs/main_window_surface.py, in FLEET_LOCKED_TEXT` |
| Start All while locked | The same line, and no bot is taken to start | `src/gui/main_window.py, in MainWindow.run_fleet_sequence` |
| A password that does not open | That password did not open the saved fleet. The fleet stays sealed and no bot is loaded. | `src/gui/main_tabs/main_window_surface.py, in FLEET_UNLOCK_REFUSED_TEXT` |
| A password that opens the key file and not the fleet | That password opened the key file, but the saved fleet did not open with that key. The fleet stays sealed and no bot is loaded. | `src/gui/main_tabs/main_window_surface.py, in FLEET_UNLOCK_SEALED_TEXT` |
| A password that opens | The saved fleet is open: N bot(s) loaded. | `src/gui/main_tabs/main_window_surface.py, in FLEET_UNLOCKED_FORMAT` |
| The Smart Wires that came with it | N Smart Wire(s) loaded with the fleet. | `src/gui/main_tabs/main_window_surface.py, in FLEET_UNLOCK_WIRES_FORMAT` |
| An unlock with no fleet-start step held | The saved fleet is open and no fleet-start step is registered, so the bots stay idle. Start All starts them. | `src/gui/main_tabs/main_window_surface.py, in FLEET_UNLOCK_NO_START_TEXT` |
| A window with no reader of the saved state | No saved-state reader is attached to this window, so the unlock cannot reach the fleet file. | `src/gui/main_tabs/main_window_surface.py, in FLEET_UNLOCK_NO_READER_TEXT` |

Start All asks whether the window holds the fleet before it reads the fleet at all. While the fleet is locked, Start All starts nothing.

Code: `src/gui/main_window.py, in MainWindow.run_fleet_sequence`

### The unlock given mid-session

The window takes the password with no restart. The steps run in a fixed order.

Code: `src/gui/main_window.py, in MainWindow.unlock_fleet`

| Step | What happens | Code |
| ---- | ------------ | ---- |
| 1 | The state manager holds the key that the password opens. | `src/core/state_manager.py, in StateManager.unlock` |
| 2 | It opens the saved fleet with that key. | `src/core/state_manager.py, in StateManager.load_state` |
| 3 | The bot manager restores the bots, then the Smart Wires. | `src/trading/bot_container.py, in BotManager.restore_bots_from_state`; `src/trading/container/restore.py, in StateRestoreMixin.restore_smart_wires_from_state` |
| 4 | The window runs the fleet-start step it holds. | `src/gui/main_window.py, in MainWindow.set_fleet_start_callback` |

The launch registers that fleet-start step. The step asks the instance guard again, with the bots the unlock loaded, because the launch asked it with a fleet of none.

Code: `main.py, in main`; `src/core/instance_guard.py, in InstanceGuard.evaluate`

An unlock answers False when the password opens the key file and the saved fleet does not open with that key. The two files then come from two different seals, or the fleet file is damaged. The window stays held, and it lets go of the key.

Code: `src/gui/main_window.py, in MainWindow.unlock_fleet`

### An unattended restart writes no fault

The automatic start answers that the fleet is sealed before it reads which computer owns the fleet. It also answers before it can ask for consent. A computer with nobody at it never shows a question that nobody can answer.

Code: `src/core/instance_guard.py, in authorise_auto_start`; `src/core/instance_guard.py, in WITHHELD_FLEET_SEALED`

### The unlock screen

Two screens take the password. The Settings User tab draws the Password and Confirm Password rows that set it. The unlock screen takes it back.

Code: `src/gui/settings_dialog.py, in SettingsDialog._create_fleet_lock_group`; `src/gui/fleet_unlock_dialog.py, in FleetUnlockDialog`

The launch hands the unlock screen to the step that runs when the splash screen closes. That step sits in the branch a locked launch takes, and the screen opens over a window that already drew every tab. Not now leaves the fleet sealed and the line in place. The Unlock the fleet now button on the Settings User tab opens the same screen again.

Code: `main.py, in main`; `src/gui/fleet_unlock_dialog.py, in ask_for_unlock`; `src/gui/settings_dialog.py, in SettingsDialog._open_fleet_unlock`

```mermaid
flowchart TD
    A[The launch reads the saved fleet as sealed] --> B[The window holds the fleet]
    B --> C[The sealed line shows, and no bot is loaded]
    C --> D[The splash screen closes]
    D --> E[The unlock screen opens]
    E -->|the right password| F[The fleet loads in this session]
    E -->|a wrong password| E
    E -->|Not now| G[The fleet stays sealed]
    G --> H[Settings, User tab, Unlock the fleet now]
    H --> E
```

The Unlock the fleet button stays greyed out while the password row is empty. A wrong password answers refused: the screen shows the refusal, the fleet stays sealed, and no file changes. The right password answers opened, and the bots and the Smart Wires load in the same session. A screen whose window cannot unlock answers no_window, and says so on the screen.

Code: `src/gui/fleet_unlock_dialog.py, in FleetUnlockDialog._on_unlock`; `src/gui/main_tabs/fleet_unlock_surface.py, in OUTCOME_REFUSED`; `src/gui/main_tabs/fleet_unlock_surface.py, in OUTCOME_NO_WINDOW`

The screen takes its detail line and its refusal line from the window's own declarations, so the screen and the pane cannot disagree. [The Settings page](settings.md) holds the rows that set the password.

Code: `src/gui/main_tabs/fleet_unlock_surface.py, in DETAIL_TEXT`; `src/gui/main_tabs/fleet_unlock_surface.py, in REFUSED_TEXT`

### The prices a locked launch reads

While the fleet is sealed, the window reads two kinds of prices: the rate strip and the Market Inspector scans. The Charts ATA-SMP list reads none. The exchange keys are sealed with the fleet, so each of these reads goes by a route that needs no key. The prices that come through a bot or an exchange connection wait for the unlock.

Code: `src/gui/main_window.py, in MainWindow._feed_locked_price_screens`

While the window holds the fleet, each redraw of the dashboard feeds the price screens it owns. It rebuilds the Charts ATA-SMP list, reads the market on screen with no exchange connection, and asks for the rates.

Code: `src/gui/main_window.py, in MainWindow._refresh_dashboard`; `src/gui/main_window.py, in MainWindow._feed_locked_price_screens`

| The screen | The read | The route, with no key | Code |
| --- | --- | --- | --- |
| Live tab, the rate strip, on both builds | The A15 and A14 prices in dollars | A public price read | `src/exchange/currency_rate_monitor.py, in CurrencyRateMonitor.refresh_from_feed`; `src/paper/live_feed_source.py, in LiveFeedSource.ticker` |
| Charts, the ATA-SMP list | None. A market with no call names no exchange, and the chart says so. | None | `src/exchange/chart_data.py, in NO_VENUE_FORMAT` |
| Market Inspector, Scan Now and Scan All | The candles of each scanned market | The public reads of the platform's public exchange, for each lit Sector it serves | `src/gui/main_tabs/market_inspector_surface.py, in sector_candle_read`; `src/gui/main_tabs/market_inspector_surface.py, in sector_reads` |

| The read | Why it waits | Code |
| --- | --- | --- |
| The bot rows of each exchange page, the Charts list of live markets, the header strip and the votes of the voting panel | Each one reads a bot, and no bot is loaded | `src/gui/main_window.py, in MainWindow._refresh_dashboard` |
| The shared price read of each exchange | It reads through an exchange connection, and no bot has opened one | `src/trading/bot_container.py, in BotManager._refresh_exchange` |
| The market pairs scout | It reads its pairs through an exchange connection, and only a bot's start opens one | `src/gui/main_window.py, in MainWindow._pump_market_pairs_scout` |

An exchange connection opens only when a bot connects. Every line that adds to the window's list of connections sits inside a connect step that takes a bot. A window that does not hold the fleet, and holds no exchange connection, asks for no rate read.

Code: `src/gui/main_window.py, in MainWindow._connect_exchange_for_bot`; `src/gui/main_window.py, in MainWindow._connect_broker_for_bot`; `src/gui/main_window.py, in MainWindow._connect_written_crypto_for_bot`; `src/gui/main_window.py, in MainWindow._pump_currency_rates`

The Market Inspector's Refresh waits on no bot. With no crypto venue connected, it reads the public reads of the platform's public exchange. Once a crypto venue connects, it reads every connected crypto venue. An exchange that answers only through a signed-in connection is refused, and the refusal names that cause.

Code: `src/gui/main_tabs/market_inspector_surface.py, in sector_reads`; `src/exchange/public_market.py, in PUBLIC_EXCHANGE`; `src/exchange/public_market.py, in venue_reader`

The Paper and Sim tabs read their own public routes for their own bots. The lock seals neither of those fleets.

Code: `src/paper/fleet_source.py, in PaperFleetSource`; `src/simulator/fleet_source.py, in FleetSource`; `src/paper/live_feed_source.py, in LiveFeedSource`

### A sealed fleet makes no new bot

While the saved fleet is sealed, +Bot, +Fleet and Adopt make no bot. Each press puts one box over the window and one line in the Trading Gate Activity pane. Nothing opens and nothing is written. A bot made then could not be saved, and it would trade with no record that the next launch could load.

Code: `src/gui/main_window.py, in MainWindow._refuse_while_sealed`

Every press stops in one place. That place reads the same answer as every launch site.

Code: `src/gui/main_window.py, in MainWindow._refuse_while_sealed`; `src/gui/main_tabs/main_window_surface.py, in fleet_is_sealed`

| The press | How it reaches the stop | Code |
| --- | --- | --- |
| +Bot, Qt build | The exchange page's button hands the press to the window's step that makes a bot. | `src/gui/widgets/exchange_tab.py, in ExchangeTab.__init__`; `src/gui/main_window.py, in MainWindow._create_bot` |
| +Bot, React build | The page's press reaches the same step. | `src/gui/react_exchange_tab.py, in ExchangeTabReact.new_bot`; `src/gui/main_window.py, in MainWindow._create_bot` |
| +Fleet, Qt build | The exchange page's button hands the press to the fleet step. That step asks the stop before its menu opens. | `src/gui/widgets/exchange_tab.py, in ExchangeTab.__init__`; `src/gui/fleet_creation.py, in FleetCreationMixin._create_fleet` |
| +Fleet, React build | The page's press reaches the same fleet step. | `src/gui/react_exchange_tab.py, in ExchangeTabReact.new_fleet`; `src/gui/fleet_creation.py, in FleetCreationMixin._create_fleet` |
| Adopt, both builds | The adopt step asks the stop before its confirm box, and before its snapshot of the Smart Wires. | `src/gui/main_window.py, in MainWindow._adopt_topology_proposal` |

These presses are the only ones that make a live bot. The restore at launch and the restore at the unlock bring back the saved fleet, and neither runs while it is sealed. Paper and Sim bots live in their own fleets, and the lock seals neither.

Code: `main.py, in main`; `src/gui/main_window.py, in MainWindow.unlock_fleet`

Both builds draw the same box, because one window holds every page in both.

Code: `src/gui/main_window.py, in MainWindow._refuse_while_sealed`

| Where | The words | Code |
| --- | --- | --- |
| The box title | Unlock the fleet first | `src/gui/main_tabs/main_window_surface.py, in FLEET_SEALED_CREATE_TITLE` |
| The box and the pane line | The saved fleet is sealed. A bot made now could not be saved, so no bot is made. Unlock the fleet first: Settings, User tab, Unlock the fleet now. | `src/gui/main_tabs/main_window_surface.py, in FLEET_SEALED_CREATE_TEXT` |

The last sentence takes the button's name from the Settings declarations, so the route and the button cannot disagree. The API log records one BOT_CREATE_REFUSED line.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in FLEET_LOCK_UNLOCK_BUTTON_TEXT`; `src/gui/main_tabs/main_window_surface.py, in FLEET_SEALED_CREATE_ACTION`

## Fleet import at launch

A launch that finds no saved fleet asks what to do. The first-run screen gives two choices: import a fleet file from any folder, or start a new instance with no bots. A fleet file moves a set-up instance from one computer to another.

Code: `src/gui/fleet_import_dialog.py, in FleetImportDialog`; `src/gui/fleet_import_dialog.py, in ask_for_import`

### The launch with no saved fleet

The screen opens once for each launch, after the splash screen closes. It opens only when the expected place holds neither the fleet file nor its backup copy. A file that is there but does not read, or that is sealed, is still a fleet. The screen does not open over it.

Code: `src/core/fleet_import.py, in fleet_on_disk`; `main.py, in main`

```mermaid
flowchart TD
    A[The window is built, and every screen is drawn] --> B[The launch reads the saved fleet]
    B -->|sealed| C[The unlock screen opens]
    B -->|open, with bots to start| D[The fleet start runs]
    B -->|no fleet file and no backup copy| E[The first-run screen opens]
    E -->|Import a fleet file| F[The picked file is checked]
    F -->|refused, with one sentence| E
    F -->|a plain fleet is written| G[Every bot loads, Idle]
    F -->|a sealed fleet is written| C
    E -->|Start a new instance| H[No bots, and nothing is written]
```

The launch sets the screen to open when the splash screen closes. It does so in the same place where it sets the unlock screen and the fleet start. If the splash screen cannot take that step, a timer opens the screen after 9.5 seconds.

Code: `main.py, in main`

The screen shows the full path of the expected place, because the folder name starts with a dot and some file browsers hide it. On every system the place is the folder named .acervator in the home folder.

Code: `src/gui/fleet_import_dialog.py, in DETAIL_FORMAT`; `src/core/log_paths.py, in resolve_fleet_path`

### The two choices on the first-run screen

| The press | What happens | Code |
| --- | --- | --- |
| Import a fleet file... | Opens the system file picker in the home folder, and checks the picked file. A file that passes is copied into the expected place, byte for byte, and the screen closes. A file that fails leaves the screen open, with one sentence that says why. You can then pick again or start a new instance. | `src/gui/fleet_import_dialog.py, in FleetImportDialog._on_import` |
| Start a new instance | Closes the screen. Nothing is written, and the platform runs with no bots. Escape and the close button do the same. | `src/gui/fleet_import_dialog.py, in FleetImportDialog._on_new` |

### What an import checks and carries

The import reads the picked file. For a sealed fleet, it also reads the master key file beside it. It reads nothing else, so no settings file and no exchange key comes across. A refused file writes nothing, and the screen shows one sentence that says why.

Code: `src/core/fleet_import.py, in import_fleet`; `src/core/fleet_import.py, in _key_beside`

| The picked file | What the sentence says | Code |
| --- | --- | --- |
| Any file, while a fleet is already in the expected place | The folder already holds a fleet, so no file is imported into it. | `src/core/fleet_import.py, in FLEET_PRESENT_TEXT` |
| The expected place itself | It is the file this instance reads its fleet from, so it cannot be imported into itself. | `src/core/fleet_import.py, in EXPECTED_PLACE_TEXT` |
| No file at that path | No file was found at the path. | `src/core/fleet_import.py, in MISSING_TEXT` |
| A folder | The path is a folder, not a fleet file. | `src/core/fleet_import.py, in FOLDER_TEXT` |
| A file the system will not read | The file could not be read, with the system's reason. | `src/core/fleet_import.py, in UNREADABLE_TEXT` |
| Not JSON text | It is not a fleet file, because it does not hold JSON text. | `src/core/fleet_import.py, in NOT_JSON_TEXT` |
| JSON that is not one object | It is not a fleet file, because its JSON is not one object. | `src/core/fleet_import.py, in NOT_OBJECT_TEXT` |
| An object with no map of bots | It is not a fleet file, because it holds no map of bots. | `src/core/fleet_import.py, in NO_BOTS_TEXT` |
| Marked sealed, with no sealed fleet in it | It is marked sealed, but it carries no sealed fleet. | `src/core/fleet_import.py, in NO_PAYLOAD_TEXT` |
| A sealed fleet with no key file beside it | It is a sealed fleet, and no master key file is beside it. | `src/core/fleet_import.py, in NO_KEY_TEXT` |
| A sealed fleet whose key file does not read | It is a sealed fleet, and the master key file beside it could not be read. | `src/core/fleet_import.py, in KEY_UNREADABLE_TEXT` |
| A sealed fleet, with another key file in the expected place | The expected place already holds another master key. | `src/core/fleet_import.py, in KEY_DIFFERS_TEXT` |
| A file whose write fails | The fleet could not be written, with the system's reason. | `src/core/fleet_import.py, in WRITE_FAILED_TEXT` |

An import never replaces a file. Each write refuses to replace a file that is already there. The last check before the file moves into place refuses if a fleet or a key file is there. A key file with the same bytes as the one beside the sealed fleet stays as it is. Then only the fleet is written.

Code: `src/core/fleet_import.py, in _write_fleet`; `src/core/io_utils.py, in atomic_write_bytes`; `src/core/fleet_import.py, in _key_needs_writing`

### After the import

A plain fleet loads at once. Every bot is restored Idle, and none starts. The Trading Gate Activity pane reads:

Code: `main.py, in main`

```
Imported fleet: N of M bot(s) loaded. Every bot is Idle, and none starts until you start it.
```

When the fleet carries Smart Wires, one more line names how many loaded. A sealed fleet takes the path of a locked launch, so the unlock screen opens. The right password loads every bot Idle, and in that session the unlock starts no bot. The pane then says that the imported fleet is open, and that every bot is Idle.

Code: `main.py, in main`

The save that runs every 60 seconds waits while the first-run screen is open, so it cannot write an empty fleet under the screen.

Code: `main.py, in main`

The import carries no exchange keys, so Settings lists no exchange for the imported bots. Their exchange page on the Live tab appears at once. Its API Access Required line stays until that exchange's keys are saved in Settings. [A bot whose exchange has no keys](../06-trading-tab.md#a-bot-whose-exchange-has-no-keys) says what Start and Start All do with these bots.

Code: `src/core/fleet_import.py, in import_fleet`; `src/gui/main_tabs/exchange_tab_surface.py, in access_wait_words`

### The build checks of the first-run screen

Every build and every release runs a check in each system's build workflow. The check presses the import in each built variant, on a scratch home folder. It answers the system file picker, and reads the screen through the system's accessibility interface. It reads four results:

- the screen opens over the main window, and nothing is written before a press;
- a file that is not a fleet: its sentence is read off the screen, and nothing is written;
- a fleet file: the file written has the same SHA-256 as the file picked;
- the main window lists both bots of the file.

Code: `.github/workflows/windows-build.yml, in windows`; `.github/workflows/macos-build.yml, in macos`; `.github/workflows/linux-build.yml, in linux`

| System | The step | The tool | Code |
| --- | --- | --- | --- |
| Windows | Press the fleet import in each executable and read what it wrote | pywinauto, through UI Automation | `.github/workflows/windows-build.yml, in windows` |
| macOS | Press the fleet import in each bundle and read what it wrote | osascript, through System Events | `.github/workflows/macos-build.yml, in macos` |
| Linux | Press the fleet import in each AppImage and read what it wrote | libatspi, through AT-SPI | `.github/workflows/linux-build.yml, in linux` |

A screen reader reads each sentence on the first-run screen, a refusal included.

Code: `src/gui/fleet_import_dialog.py, in FleetImportDialog._line`

On the React build, a screen reader reads the pair and the bot id of each bot row. It also reads the bot that the voting panel shows.

Code: `src/gui/web/bot_status_table.js, in rowLabel`; `src/gui/web/indicator_panel.js, in chosenText`

## The venue reads a window tick starts

The window ticks when it redraws. Each exchange makes one shared price read every 5 seconds. The window redraws once that read lands and every bot has checked it, 4 seconds at most. Every figure then moves at the same moment. A 2-second timer redraws only while no shared read landed in the last 10 seconds, as when no live bot runs.

Code: `src/gui/main_window.py, in MainWindow._on_fleet_refreshed`; `src/trading/bot_container.py, in BotManager._refresh_exchange`; `src/gui/main_window.py, in MainWindow._refresh_unfed_dashboard`; `src/gui/main_window.py, in UNFED_REFRESH_MS`

A tick can ask an exchange for three kinds of data. They are the candles of the chart on screen, the two prices of the rate strip, and the pairs of each connected exchange. Each kind has one slot, and the pairs have one slot for each exchange.

Code: `src/gui/main_window.py, in CHART_SLOT`; `src/gui/main_window.py, in CURRENCY_SLOT`; `src/gui/main_window.py, in PAIRS_SLOT_FORMAT`

A slot has one read on its way at a time. An ask made meanwhile waits, and a newer ask takes its place. The waiting read starts when the read on its way ends. No tick ends a read.

Code: `src/gui/read_slot.py, in ReadSlot.ask`; `src/gui/read_slot.py, in ReadSlot._serve`

```python
self._close_waiting()
self._waiting = ask
if self._serving:
    return
```

A read ends with its answer, with an error, or at its limit. One exchange call takes 128.4 seconds at most. It may wait 102.4 seconds for its turn, run for 25 seconds, and take 1 second to hand back its answer. A read has that time for each call it makes.

Code: `src/gui/read_slot.py, in VENUE_CALL_SEC`; `src/gui/read_slot.py, in ReadAsk.limit_sec`; `src/exchange/ccxt_connector.py, in READ_TURN_WAIT_SEC`; `src/exchange/ccxt_connector.py, in SYNC_CALL_TIMEOUT_SEC`; `src/exchange/ccxt_connector.py, in CCXT_TIMEOUT_HEADROOM_SEC`

| The read | Its exchange calls | Its limit | Code |
| --- | --- | --- | --- |
| The chart on screen | The exchange, then the public source | 256.8 seconds | `src/gui/main_window.py, in CHART_READ_CALLS` |
| The rate strip | Two prices from each connected exchange | 256.8 seconds for each exchange | `src/gui/main_window.py, in CURRENCY_READ_CALLS` |
| The pairs of one exchange | One for each 200 pairs | 256.8 seconds with no call that lands | `src/gui/main_window.py, in PAIRS_READ_CALLS`; `src/exchange/market_pairs_scout.py, in PAIRS_PER_CALL` |

The pairs read waits for [the reading of the pairs scout](history.md#the-pairs-the-pairs-scout-asks-for). That reading makes one call for each 200 pairs. Each call that lands gives the next call the same time again. A long reading runs to its end while its calls keep landing.

Code: `src/gui/read_slot.py, in ReadSlot._answer`; `src/gui/main_window.py, in MainWindow._read_market_pairs`; `src/exchange/market_pairs_scout.py, in MarketPairsScout._land`

```python
while not task.done() and mark != ask.mark():
    mark = ask.mark()
    await asyncio.wait({task}, timeout=ask.limit_sec)
```

A read with no answer at its limit is ended, and the waiting read starts. The upper pane gets one line that names the read and its limit. The read's name is chart, currency rates, or pairs of the exchange.

Code: `src/gui/read_slot.py, in ReadSlot._answer`

```
window read <read> gave no answer in <limit>s and was ended
```

A window close and a locked fleet end every read. A disconnect ends the reads that can ask that exchange. Nothing stays on its way and nothing waits. The next tick asks again, on the connections the window has then.

Code: `src/gui/main_window.py, in MainWindow._end_reads`; `src/gui/main_window.py, in MainWindow.closeEvent`; `src/gui/main_window.py, in MainWindow._release_connector`; `src/gui/read_slot.py, in ReadSlot.end`

The end of a pairs read ends the reading of the pairs scout with it.

Code: `src/gui/main_window.py, in MainWindow._read_market_pairs`

The rate feed is kept while it waits for an answer, so the strip reads that answer when it lands.

Code: `src/exchange/currency_rate_monitor.py, in _monitor_has_stopped`

The shared rate feed counts as stopped only when no read is on its way. The reads asked since the last answer must also have gone one refresh, 60 seconds, with no answer. A slow read that is still on its way never counts. A refused read and a read ended at its limit give no answer.

Code: `src/exchange/currency_rate_monitor.py, in CurrencyRateMonitor.has_stopped`; `src/exchange/currency_rate_monitor.py, in DEFAULT_REFRESH_SECONDS`

A stopped feed is built again, at most once in each cool-off window. The new feed keeps the last figures and their time. Its held mark stays on until the next answer lands. The rate strip names only the exchange, in both builds. A Target A15 or Target A14 cell adds (held) to its figure while the mark is on.

Code: `src/exchange/lazy_singleton.py, in LazySingleton.get`; `src/exchange/currency_rate_monitor.py, in _carry_rates`; `src/gui/main_tabs/indicator_panel_surface.py, in rate_strip_text`; `src/gui/main_tabs/table_cells_surface.py, in RATE_HELD_MARKER`

Two more clocks ask an exchange: the confirmation timers of the [Market Inspector](market-inspector.md), and the one ask of the [History tab](history.md).

Code: `src/gui/market_inspector.py, in MarketInspectorTab._tick_follow_ups`; `src/gui/history_tab.py, in HistoryTab.refresh`

Back to [the subsystem index](README.md).
