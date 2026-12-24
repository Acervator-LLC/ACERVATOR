# Subsystem Tabs

Reference. Main Window, Market Inspector and Asset Charts each have a heading
below, and the manual's own text for the screen comes first with what the code
does today under it. Every other screen has one section of its own, one file per
screen in [08-tabs/](08-tabs/README.md), and this part points at it rather than
repeating it.

Detail: [08-tabs/simulator.md](08-tabs/simulator.md).
Detail: [08-tabs/paper-trader.md](08-tabs/paper-trader.md).
Detail: [08-tabs/proof-of-accumulation.md](08-tabs/proof-of-accumulation.md).
Detail: [08-tabs/bot-swarm.md](08-tabs/bot-swarm.md).
Detail: [08-tabs/history.md](08-tabs/history.md).
Detail: [08-tabs/console.md](08-tabs/console.md).
Detail: [08-tabs/system-status.md](08-tabs/system-status.md).
Detail: [08-tabs/settings.md](08-tabs/settings.md).

A strategy reaches real money through four steps: Market Inspector, Simulator,
Paper Trader, Live. Each step is a gate, and all four screens are built.
[08-tabs/promotion-pipeline.md](08-tabs/promotion-pipeline.md) draws the chain
and marks where a step hands nothing to the next.

The sections below run in the order
[04-manual-parts.md](04-manual-parts.md) lists the tabs.

### Tab bar

The bar draws eleven tabs, each under one word. One list sets their order, and
the window moves each tab into place after the builders run.

`src/gui/main_tabs/main_window_surface.py, in CANONICAL_TAB_ORDER`

```python
CANONICAL_TAB_ORDER = (
    SIM_TAB,
    PAPER_TAB,
    LIVE_TAB,
    CHARTS_TAB,
    INSPECTOR_TAB,
    SWARM_TAB,
    POA_TAB,
    QUINT_TAB,
    HISTORY_TAB,
    STATUS_TAB,
    CONSOLE_TAB,
)
```

The manual names seven screens by a longer name than the bar does.

| The manual's name | The label on the bar |
| --- | --- |
| Simulator | Sim |
| Paper Trader | Paper |
| Trading | Live |
| Asset Charts | Charts |
| Market Inspector | Inspector |
| Bot Swarm | Swarm |
| System Status | Status |

History and Console carry the same name in both places. PoA and Quint sit over
an empty page, and no click, key or drag opens either
(`src/gui/main_window.py, in MainWindow._add_inactive_tabs`).

A tab that fails to build takes no slot, so the tabs after it still land in
order (`src/gui/main_tabs/main_window_surface.py, in reordered_tabs`).

No tab holds a colour of its own. The bar takes its look from the theme's Qt
style sheet, under its tab rules (`src/gui/theme_engine.py, in _theme_qss`). The
selected tab of an asset class's tab book takes that class's accent
(`src/gui/main_tabs/main_window_surface.py, in mode_tab_styles`).

Under the Qt build the bar belongs to one tab book. Its tabs share the width up
to the Live tab's vertical bar, and the Privacy Mode button sits in its right
corner (`src/gui/main_tab_book.py, in MainTabBook`).

Under the React build one web view draws the bar above the same pages, and the
book's own bar stays hidden (`src/gui/react_main_window.py, in MainTabBookReact`).
The web view runs the Electron shell's own scripts, so the shell and the window
draw one bar (`src/gui/react_main_window.py, in SHELL_SCRIPTS`).

A press moves the real tab book to that tab. A drag reports the two slots, and
the hidden bar moves the page. The bar draws the visible tabs alone, and a press
still reaches the page its label names. A press or a drag on PoA or Quint
changes nothing (`src/gui/react_main_window.py, in MainTabBookReact.run_action`).

The window publishes the labels, the bridge method of each tab and the two tabs
that open no screen, and no colour
(`src/gui/main_tabs/main_window_surface.py, in MainWindowModel.as_dict`). The
Electron shell draws its bar from that report and holds no list of its own. The
registered screen that calls the bridge method the window serves a tab from
fills that tab (`desktop/renderer/tab_bar.js`).

The menu bar, the title, the icon and the status bar are Qt in both builds
(`src/gui/main_window.py, in MainWindow._setup_status_bar`).

## Main Window

### Portfolio Information Panels

Found at the top of the Main Window at all times, this provides metrics for total performance and activity of the platform.

Now: the strip shows on every tab. With Sim in front it reads the Simulator's fleet, with Paper in front the Paper Trader's ledger, and on every other tab the live fleet (`src/gui/main_window.py, in MainWindow._refresh_header_strip`).

The window is built in three parts: the menu bar, the header strip, and the tab
row. The panels above fill that strip, and each tab below sits in that row.

The strip's columns, its counter segments, its privacy dots and the figures
behind them are on [08-tabs/portfolio-panels.md](08-tabs/portfolio-panels.md).
[06-trading-tab.md](06-trading-tab.md#the-header-strip) lists what each cell
reads.

![The header strip and the tab row, with Privacy Mode off.](p29-i0.png)

### Theme menu

The menu row and the status bar, the Theme menu and the API load pill among
them, are on
[06-trading-tab.md](06-trading-tab.md#the-menu-row-and-the-status-bar). A Theme
press that changes the theme or the accent also repaints the Swarm tab, the
Charts tab and every React page already open. A press on the theme the window
already wears repaints nothing (`src/gui/theme_engine.py, in ThemeManager.apply_to_windows`).

The press paints each window with no parent and leaves the application's sheet
as launch set it. Dialogs, menus and mouse-over boxes opened from a window take
its theme. From the first such press on, a window built later with no parent
takes the theme before it is first drawn (`src/gui/theme_watch.py, in ThemeWatch`).

`src/gui/main_window.py, in MainWindow._switch_theme`

```python
windows = [
    one
    for one in QApplication.topLevelWidgets()
    if one.parentWidget() is None
]
if tm.apply_to_windows(name, windows, app.styleSheet(), taken):
    watch_windows(app)
    swarm = getattr(self, "_bot_viz", None)
    if hasattr(swarm, "set_app_theme"):
        swarm.set_app_theme(name)
    painted = repaint_pages(self, name)
    self._charts_tab.set_theme(tm.current)
self._remember_theme(name)
```

An open page takes the new palette without a rebuild. One palette script runs
on every web view under the window, so each page keeps its rows and its scroll
position. A page built later opens in the theme the window is painted in
(`src/gui/react_history_panel.py, in page_theme`).

The chart chrome table takes its names from the theme table, so a theme cannot
sit in one and not the other (`src/gui/tradingview_chart.py, in CHART_THEMES`).

The theme does not reach the contents of a page. Its rows, panes and buttons
arrive on the payload as Qt style sheet text built from the one dark token
table, which holds no theme (`src/gui/design_system.py, in SURFACE_CHART`).

### The theme's style sheet

Each splitter handle draws its two edges in the theme's `border_accent`, and a
hovered handle paints the accent. A pressed handle paints the accent at alpha
217, which is 0.85 of full, because a Qt style sheet has no opacity
(`src/gui/theme_engine.py, in SPLITTER_PRESSED_ALPHA`).

`src/gui/theme_engine.py, in _theme_qss`

```python
QSplitter::handle:horizontal {{
    width: 5px;
    background-color: {t.border_primary};
    border-left:  1px solid {t.border_accent};
    border-right: 1px solid {t.border_accent};
}}
```

The React build keeps its own copy of the palette table and the style sheet
template, and both builds write the same style sheet for each theme
(`src/gui/main_tabs/theme_engine_surface.py, in generate_qss`).

The design system's corner radii run 0, 4, 6, 8, 12 and 16 pixels, and 8 is the
default for buttons, inputs and cards (`src/gui/design_system.py, in RADIUS_SM`).

### Mouse-over descriptions

A control's mouse-over description draws in a box. Four figures in one
declaration set the box's width, text size and padding, and the wait before it
opens. Every style sheet that draws the box reads them.

`src/gui/theme_engine.py, in TOOLTIP_DELAY_MS`

```python
TOOLTIP_MAX_WIDTH_PX = 560
TOOLTIP_FONT_SIZE_PX = 12
TOOLTIP_PADDING_PX = 8
TOOLTIP_DELAY_MS = 3000
```

The wait is a style hint, not a timer. `src/gui/tooltips.py, in WakeDelayStyle`
answers Qt's wake-up hint with the 3000 ms figure, and `main.py` puts that style
on the application at launch. Qt restarts the wait at every pointer move, so the
pointer must rest for the full three seconds.

The Simulator's darker tone restates the box rule under its own selector, built
from the same four figures (`src/gui/theme_engine.py, in nigredo_qss`).

The React History page declares the width and the wait on its own root, and its
box and its timer read them (`src/gui/web/history_panel.css`). A React control
that passes a title property draws the browser's own box, which takes neither
declaration.

A description holds to twenty words, and no kind of control is exempt
(`src/gui/descriptions.py, in DESCRIPTION_WORD_LIMIT`). Every control the window
builds carries a description, and none names a version, an issue or a pull
request.

Every screen the window builds sets a description through one helper
(`src/gui/tooltips.py, in set_description`). A description over the limit is
still shown, and the GUI log names it with its word count. The Settings dialog
sets each control's sentence from that control's declaration
(`src/gui/settings_dialog.py, in SettingsDialog._describe_controls`).

`src/gui/descriptions.py` holds one dictionary per screen, keyed by the
control's own name, and the Live, Paper and Simulator copies of each screen read
it. A sentence that both builds draw sits once, in that file or in the screen's
surface module. A direct Qt mouse-over call in the GUI sits inside the helper,
in the header strip card the helper calls through, or on a screen the window
does not build.

A description built from live values keeps each added line only while the whole
stays within twenty words (`src/gui/descriptions.py, in fitted`).

- The Fire button's sentences sit once, in the surface both builds read. It
  names the first gates that hold it by their gate label and counts the rest,
  then adds a ceiling line and a detonation line while they fit, the ceiling
  line first (`src/gui/main_tabs/bot_status_table_surface.py, in blockers_text`).
- An Extractor Tranche row names the Extractor that holds the lease and the
  amount leased, then the alt units and the mark while they fit
  (`src/gui/main_tabs/fold_tokens_surface.py, in extractor_tranche_tooltip`).
- The Position Value cell gives the exchange's count where it differs from the
  bot's. Ammo prices the bot's count, as Position Value does.
- A Bot Swarm node reads Growth.
- The creation wizard's information button says what a press does. The box it
  opens holds the asset's full description.
- The indicator panel's staleness banner keeps its own sentence on each build.
  The Live panel also draws it when a bot has no stored reading, so its
  sentence says more.

A column heading's sentence comes from
`src/gui/main_tabs/bot_status_table_surface.py, in header_tooltip`, and no
heading carries a privacy line: the dot under the label carries the privacy
state. Each blank head of the indicator panel sits over a pillar the other table
titles, and it carries that pillar's sentence
(`src/gui/main_tabs/indicator_panel_surface.py, in column_tooltips`).

The Extractor table's eight column sentences sit in one declaration, and the Qt
screen and the browser screen both read it
(`src/gui/main_tabs/extractor_bot_table_surface.py, in COLUMN_TOOLTIPS`). On the
Qt build the Status tab's column heads are labels, and they carry the sentences
the browser build draws.

### Start All

SHIFT Start All runs the fleet sequence, the same start the platform runs at
launch. It opens one progress window for that run.

Code: `src/gui/main_window.py, in MainWindow.run_fleet_sequence`

The window's second line states the run's waits, and it says that no bot is
started twice. Each bot has up to 8 seconds to start after its exchange answers.
A bot that has not started by then is listed as timed out. The next bot starts 2
seconds after a bot starts, times out or is held by a hard breaker. A bot whose
exchange has no stored API keys is listed as held, and the next bot starts at
once.

Code: `src/gui/main_tabs/start_all_progress_surface.py, in SUBLINE_TEXT`

The fleet sequence and the window's words read the same values, so a changed
wait changes the words.

```python
FLEET_SEQUENCE_VERIFY_TIMEOUT_S = 8.0
FLEET_SEQUENCE_POLL_INTERVAL_MS = 250
FLEET_SEQUENCE_MIN_GAP_MS = 2000
```

Each run carries its own Cancel. Cancel stops that run before its next bot, and
bots already started keep running. A second Start All starts a second run with
its own window, and each window draws only its own run's progress.

Code: `src/gui/main_tabs/start_all_progress_surface.py, in SequenceRun`

```python
    def emit(self, bus: Any, **fields: Any) -> None:
        bus.emit(TOPIC, **{RUN_FIELD: self}, **fields)

    def emitted(self, event: Any) -> bool:
        return getattr(event, "data", {}).get(RUN_FIELD) is self
```

Under the React build the dialog replaces only the method that builds its
controls. The progress handling, the Cancel press and the unsubscribe on close
run the code the Qt dialog runs. Each control is a small holder over the
dialog's store, which answers the list and button calls the Qt code makes.

Code: `src/gui/react_start_all_progress.py, in StartAllProgressReactDialog`

The bot manager's own start-all routine, which no press runs, is kept in the
quarantine folder.

Code: `quarantine/src/trading/bot_manager_start_all.py, in BotManagerStartAll`

## Inspector

### Market Inspector Tab

The concept with the Market Inspector Tab is evaluate markets from a higher point of view and provide strategy proposals in three forms: Oppositional Trading Pairs (Trading Pairs w/ Opposing Trends), Bot Swarm Topologies (Bot Swarm Network Proposals), and Exchange Comparison Arbitrage.

Now: the bar labels this tab Inspector, and it draws six zones. Opposing Trades steps through the opposing pairs one at a time, and Bot Swarm Topologies carries the proposal cards. Multi-Exchange Arbitrage names the venues in reach and draws no arbitrage panel (`src/gui/main_tabs/market_inspector_surface.py, in arbitrage_text`). Every scan and Refresh reads the one venue the Exchange box names (`src/gui/main_tabs/market_inspector_surface.py, in venue_choices`).

Detail: [08-tabs/market-inspector.md](08-tabs/market-inspector.md).

![The Market Inspector tab, before the first scan.](p29-i1.png)

## Charts

Under the Asset Charts Tab, you will find our active bot (position) chart display. This will be upgraded to display only one chart at a time and will be able to display all indicators found in the Indicator Voting Panel.

Now: the bar labels this tab Charts, and it draws one chart at a time. Two arrows and a ticker menu pick the asset, the list wraps at both ends, and a readout names which of how many is on screen (`src/gui/widgets/trade_charts_tab.py, in POSITION_FORMAT`). The chart carries the twelve Indicator Voting Panel indicators and two overlays no voter reads, each with a toggle box under the chart (`src/gui/native_chart.py, in CHART_OVERLAYS`).

![The Asset Charts tab, one panel per running bot.](p31-i0.png)

With no asset to show, the ticker reads No asset, the readout reads 0 of 0, and
both arrows are off. The overlay list declares each overlay once, and the paint
routine walks that list, so another overlay is one entry and one draw method.

The chart's toolbar, its candle sources, its colours and its ATA-SMP list are on
[08-tabs/asset-charts.md](08-tabs/asset-charts.md).

## Live Tab

The Live tab is where the bots trade real money on a real exchange. The
exchange connections fill the left, the Indicator Voting Panel fills the right,
and the Trading Gate Activity and the API Interaction Log close the foot.

Under the React build one web view draws the tab. The page mounts the Trading
Gate Activity, the Indicator Voting Panel and the venue screen into spaces it
keeps, and the venue screen mounts both bot tables and the news strip
(`src/gui/react_trading_tab.py, in CHILD_MODULES`). Each mini-panel table of the
voting panel shows the rows the payload names and cuts off the rest with no
scroll bar, as the Qt table does.

Detail: [06-trading-tab.md](06-trading-tab.md).
Detail: [07-indicators.md](07-indicators.md).

## Converting the Interface to React

Each screen in the table below has a Qt build and a React build. A packaged
build runs the variant baked into it. A source checkout reads
`ACERVATOR_VARIANT` and runs React when it names none
(`src/_variant.py, in resolve_variant`).

One table holds the Qt loader and the React loader of each screen, and each
build site asks it for the class the running variant draws
(`src/gui/variant_surface.py, in surface_class`). The React pages are plain
JavaScript under src/gui/web, drawn with the React and ReactDOM files in its
vendor folder, inside the Chromium that Qt ships.

`src/gui/variant_surface.py, in register`

| Screen | Qt build | React build |
| --- | --- | --- |
| Main tab book | `MainTabBook` | `MainTabBookReact` |
| Spendable profits | `SpendableProfitsWidget` | `SpendableProfitsReact` |
| Dashboard stat card | `StatCard` | `StatCardReact` |
| Exchanges window | `VenueTreeWindow` | `VenueTreeReactWindow` |
| Sim | `SimTradingTab` | `SimTradingTabReact` |
| Paper | `PaperTradingTab` | `PaperTradingTabReact` |
| Trading | a plain `QWidget` that `TradingTabMixin` fills | `TradingTabReact` |
| Charts | `TradeChartsTab` | `ChartsTabReact` |
| Market Inspector | `MarketInspectorTab` | `MarketInspectorReactTab` |
| Bot Swarm | `BotVisualizationTab` | `BotSwarmReactTab` |
| History | `HistoryTab` | `HistoryReactTab` |
| History table | `HistoryQtTable` | `HistoryWebTable` |
| Status | `SystemStatusQtTab` | `SystemStatusReactPanel` |
| Console | `ConsoleQtTab` | `ConsoleReactTab` |
| Exchange page | `ExchangeTab` | `ExchangeTabReact` |
| Bot live settings | `BotLiveSettingsDialog` | `BotLiveSettingsReactDialog` |
| Paper bot settings | `PaperBotDetailDialog` | `PaperBotDetailReactDialog` |
| Simulator bot settings | `SimBotDetailDialog` | `SimBotDetailReactDialog` |
| Bot creation wizard | `BotCreationWizard` | `BotWizardReactDialog` |
| Paper bot creation wizard | `PaperBotCreationWizard` | `PaperBotWizardReactDialog` |
| Simulator bot creation wizard | `SimBotCreationWizard` | `SimBotWizardReactDialog` |
| Fleet menu | `FleetMenuDialog` | `FleetMenuReactDialog` |
| Settings dialog | `SettingsDialog` | `SettingsDialogReact` |
| Start All progress dialog | `StartAllProgressDialog` | `StartAllProgressReactDialog` |
| Buy confirmation dialog | `BuyConfirmationDialog` | `BuyConfirmationReactDialog` |
| Notifications and Alerts | `AlertsTab` | `AlertsReactTab` |
| Empty tab | `EmptyTabQtPanel` | `EmptyTabReactPanel` |

Nothing calls the empty-tab builder, so neither empty-tab class is built
(`src/gui/main_tabs/empty_tabs.py, in EmptyTabsMixin._add_empty_tab`). Each
React page names the modules and the style sheets it loaded, and each style
sheet carries a name of its own (`src/gui/react_history_panel.py, in page_html`).

### How to read the table

Each row of the conversion table is a Qt module. The columns are the steps of
the conversion, in the order the work happens.

| Column | What the mark means |
| ------ | ------------------- |
| React module | A renderer module in `src/gui/web` serves this screen |
| Uses React | The renderer module calls React to draw |
| Bridge | A Python view model of the screen, with no toolkit in it, is registered as a method the frontend may call |
| Manifest | The renderer module is named in the shell's module list |
| Registers in Electron | The module registers a panel with the Electron shell's panel host |
| Ships in the build | The newest built React bundle carries the module |
| RENDERS | What the operator sees when he opens that screen |
| Scope | Whether the running window reaches the screen |

A row is finished only when RENDERS reads `yes`. Every other column can be
marked while the operator sees no change, and that is the difference between
wiring written and a screen replaced.

RENDERS takes three values, and none of them is derived from the bridge or the
manifest. `yes` means React draws the screen in place of the Qt widget. `shell`
means the module draws in the Electron shell and nowhere else. A dash means the
Qt widget is the screen.

A dash under Registers in Electron marks a module that registers no panel of its
own. Another module draws it inside its own tree, like the privacy dot, the
counter cards and the bot tables, or a window opens it, like the bot wizard, the
buy confirmation, the Settings dialog and the Start All dialog.

The Scope column takes five values. Header strip and window chrome are the parts
of the Main Window that sit outside the tab row.

| Value | What it means |
| ----- | ------------- |
| in scope | The running window builds this screen, and the cell names what builds it |
| React side | The file exists because of this conversion, so a React module for it would be a module for a module |
| not a screen | The module defines no view |
| builds the shell | The module fills the tab bar rather than sitting in it |
| shelved | Nothing the window builds reaches it |

`tools/conversion_scope.py` writes the Scope column. Its walk starts at the main
window and follows an imported name only where the module calls that name,
subclasses it or reads an attribute of it, so a re-export block reaches nothing.
A row is in scope when some module on that walk builds one of the classes the
row defines. A converted screen the window does not reach keeps `shelved`,
because that cell answers reachability.

`tools/conversion_table.py` writes Ships in the build from the newest bundle
under dist and recounts the totals under the table. Both tools rewrite the
widest table on this page that opens with the conversion table's head
(`tools/conversion_table.py, in table_span`).

### The conversion table

| Qt file | React module | Uses React | Bridge | Manifest | Registers in Electron | Ships in the build | RENDERS | Scope |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `splash_screen.py` | no | - | yes | no | no | - | no | shelved |
| `src/gui/alerts_tab.py` | `alerts_tab.js` | yes | yes | yes | - | yes | yes | in scope |
| `analytics_tab.py` | `analytics_tab.js` | yes | yes | yes | no | yes | no | shelved |
| `src/gui/audio_suite.py` | `audio_suite.js` | yes | yes | yes | no | yes | no | shelved |
| `src/gui/bot_live_settings.py` | `bot_live_settings.js` | yes | yes | yes | yes | yes | yes | in scope |
| `bot_swarm_list` | removed | - | - | - | - | - | - | deleted |
| `src/gui/bot_visualizer.py` | `bot_visualizer.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/bot_wizard.py` | `bot_wizard.js` | yes | yes | yes | - | yes | yes | in scope |
| `src/gui/buy_confirmation_dialog.py` | `buy_confirmation.js` | yes | yes | yes | - | yes | yes | in scope |
| `src/gui/crypto_news_ticker.py` | `crypto_news_ticker.js` | yes | yes | yes | - | yes | shell | in scope |
| `src/gui/fleet_menu.py` | `fleet_menu.js` | yes | yes | yes | - | - | yes | in scope |
| `src/gui/history_qt_table.py` | no | - | no | no | no | - | no | React side |
| `src/gui/history_tab.py` | `history_tab.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/indicator_panel.py` | `indicator_panel.js` | yes | yes | yes | yes | yes | shell | in scope |
| `unreached/gui/init_wizard.py` | `init_wizard.js` | yes | yes | yes | no | yes | no | shelved |
| `src/gui/instance_consent_dialog.py` | `instance_consent_dialog.js` | yes | no | yes | no | yes | no | shelved |
| `unreached/gui/journal_tab.py` | `journal_tab.js` | yes | yes | yes | no | yes | no | shelved |
| `unreached/gui/launcher.py` | `launcher.js` | yes | yes | yes | no | yes | no | shelved |
| `unreached/gui/live_bot_window.py` | no | - | yes | no | no | - | no | shelved |
| `src/gui/live_settings/bot_swarm_tab.py` | `bot_swarm_tab.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/live_settings/fold_chrome.py` | `fold_chrome.js` | yes | yes | yes | - | yes | yes | in scope |
| `src/gui/live_settings/fold_tokens.py` | `fold_tokens.js` | yes | yes | yes | no | yes | no | not a screen |
| `src/gui/live_settings/fold_tranches_tab.py` | `fold_tranches_tab.js` | yes | yes | yes | - | yes | yes | in scope |
| `src/gui/live_settings/market_inspector_tab.py` | `market_inspector_tab.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/live_settings/phantom_bots_tab.py` | `phantom_bots_tab.js` | yes | yes | yes | - | yes | yes | in scope |
| `src/gui/live_settings/positions_held_tab.py` | no | - | no | no | no | - | - | in scope |
| `src/gui/live_settings/settings_tab.py` | `live_settings_tab.js` | yes | yes | yes | no | yes | yes | in scope |
| `src/gui/live_settings/stack_tranches_tab.py` | `stack_tranches_tab.js` | yes | yes | yes | - | yes | yes | in scope |
| `src/gui/live_settings/status_tab.py` | no | - | yes | no | no | - | yes | in scope |
| `src/gui/main_tabs/audio_suite_surface.py` | no | - | yes | no | no | - | no | React side |
| `src/gui/main_tabs/buy_confirmation_surface.py` | no | - | yes | no | no | - | no | React side |
| `src/gui/main_tabs/console_log_handler.py` | no | - | no | no | yes | - | - | in scope |
| `src/gui/main_tabs/console_tab.py` | `console_tab.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/main_tabs/empty_tabs.py` | no | - | no | no | no | - | - | shelved |
| `src/gui/main_tabs/header_strip.py` | `header_strip.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/main_tabs/stock_main_window_surface.py` | no | - | yes | no | no | - | no | React side |
| `src/gui/main_tabs/system_status_tab.py` | `system_status_tab.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/main_tabs/trading_tab.py` | `trading_tab.js` | yes | yes | yes | yes | yes | - | in scope |
| `src/gui/main_tabs/tradingview_chart_surface.py` | no | - | yes | no | no | - | no | React side |
| `src/gui/main_window.py` | `main_window.js` | yes | yes | yes | no | yes | yes | in scope |
| `src/gui/market_inspector.py` | `market_inspector.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/market_inspector_topologies.py` | `market_inspector_topologies.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/native_chart.py` | `native_chart.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/qt_safe_events.py` | no | - | yes | no | no | - | no | not a screen |
| `src/gui/react_history_panel.py` | no | - | yes | no | no | - | no | React side |
| `src/gui/react_history_tab.py` | no | - | no | no | no | - | no | React side |
| `unreached/gui/react_simulator_tab.py` | no | - | no | no | no | - | no | React side |
| `src/gui/react_system_status_tab.py` | no | - | no | no | no | - | no | React side |
| `src/gui/settings_dialog.py` | `settings_dialog.js` | yes | yes | yes | - | yes | yes | in scope |
| `src/gui/simulator_tab.py` | `simulator_tab.js` | yes | yes | yes | yes | yes | yes | in scope |
| `fleet_replay_panel` | `fleet_replay_panel.js` | yes | yes | yes | no | no | yes | shelved |
| `sim_visuals` | `sim_visuals.js` | yes | yes | yes | no | no | yes | shelved |
| `nuclear_mode_panel` | `nuclear_mode_panel.js` | yes | yes | yes | no | no | yes | shelved |
| `sim_stat_strip` | `sim_stat_strip.js` | yes | yes | yes | no | no | yes | shelved |
| `SimulatorTab` | `simulator_tab.js` | yes | yes | yes | yes | yes | yes | shelved |
| `src/gui/start_all_progress_dialog.py` | `start_all_progress.js` | yes | yes | yes | - | yes | yes | in scope |
| `unreached/gui/stock_main_window.py` | no | - | yes | no | no | - | no | shelved |
| `src/gui/tradingview_chart.py` | `tradingview_chart.js` | yes | yes | yes | no | yes | no | shelved |
| `unreached/gui/usb_auth_widget.py` | `usb_auth_widget.js` | yes | yes | yes | no | yes | no | shelved |
| `src/gui/visualizer/bot_node.py` | `bot_node.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/visualizer/quick_routing.py` | `quick_routing.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/visualizer/themes.py` | `visualizer_themes.js` | - | yes | yes | yes | yes | yes | in scope |
| `src/gui/visualizer/wire_canvas.py` | `wire_canvas.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/widgets/__init__.py` | no | - | yes | no | no | - | no | not a screen |
| `src/gui/widgets/api_tester_tab.py` | `api_tester_tab.js` | yes | yes | yes | no | yes | no | shelved |
| `src/gui/widgets/bot_selection.py` | `bot_selection.js` | yes | yes | yes | no | yes | no | not a screen |
| `src/gui/widgets/bot_status_table.py` | `bot_status_table.js` | yes | yes | yes | - | yes | yes | in scope |
| `capital_registry_panel` | no | - | no | no | no | - | no | shelved |
| `src/gui/widgets/dashboard_stat_card.py` | `dashboard_stat_card.js` | yes | yes | yes | - | yes | yes | in scope |
| `src/gui/widgets/exchange_tab.py` | `exchange_tab.js` | yes | yes | yes | no | yes | - | in scope |
| `src/gui/widgets/extractor_bot_table.py` | `extractor_bot_table.js` | yes | yes | yes | no | yes | yes | in scope |
| `src/gui/widgets/notification_spool.py` | `notification_spool.js` | yes | yes | yes | no | yes | no | shelved |
| `src/gui/widgets/privacy_dot.py` | `privacy_dot.js` | yes | yes | yes | - | yes | yes | in scope |
| `src/gui/widgets/pulse_manager.py` | `pulse_manager.js` | yes | yes | yes | no | yes | no | shelved |
| `src/gui/widgets/spendable_profits.py` | `spendable_profits.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/widgets/status_log.py` | `status_log.js` | yes | yes | yes | yes | yes | shell | in scope |
| `src/gui/widgets/trade_charts_tab.py` | `trade_charts_tab.js` | yes | yes | yes | yes | yes | yes | in scope |

A row whose Qt file cell holds a bare name and no path names a module or class
the tree does not hold. The row stays so the totals still count it. Seven rows
name a Qt file under unreached/gui, and no module imports any of the seven.

The table holds no row for src/gui/paper or src/gui/simulator. Both builds of
the Paper tab and of the Sim tab sit in the variant table above.

The totals below count the marks in the table above.

```
React module             58
Uses React               56
Bridge                   67
Manifest                 57
Registers in Electron    23
Ships in the build       52
RENDERS                  43
RENDERS, in scope        35 of 42
out of scope             35
```

### The Electron shell

The Electron shell loads every renderer module the generated roster names, and
`tools/sync_renderer_modules.py` writes that roster. Each module registers a
panel with the shell's panel host by name (`desktop/renderer/panel_host.js`).

A screen panel takes a tab when it calls the bridge method the window serves
that tab from. A chrome panel stays on screen above every tab, and the header
strip draws that way. A panel that does not draw is named on screen with the
reason. A parent module keeps a space for each child and asks the panel host to
draw the child there.

The shell page links the style sheets of the History table, the Live Bot
Settings window, the Market Inspector and the Status tab
(`desktop/renderer/index.html`). Each rule names a design token rather than a
colour.

In the shell the Live Bot Settings window fills each tab page through that tab
module's own loader, and it asks each tab for the bot the window built
(`src/gui/main_tabs/bot_live_settings_surface.py, in tab_bot`). One page is on
screen at a time. The shell answers with a stand-in bot that carries only the
fields it is given, so the Settings page, whose surface reads every settings
field, draws nothing there
(`src/gui/main_tabs/bot_live_settings_surface.py, in BotConfigSource`).

In the shell the Live tab names an exchange only when the backend is the trading
program itself, so with any other backend neither the venue screen nor the
Extractor table is built. The shell feeds the news strip through the transport
the Qt strip uses (`src/core/desktop_bridge.py, in build_registry`).

### The header strip in the React build

Under the React build one web view draws the money strip and one draws the grey
counters panel. Each answers the calls its Qt widget answers and writes them into
the view model the Qt widget reads
(`src/gui/react_spendable_profits.py, in SpendableProfitsReact`). The counters
panel follows the stat card's entry in the variant table
(`src/gui/main_tabs/header_strip.py, in _counter_panel_class`).

A press on a counter line reaches its signal only while the strip makes that
line pressable. A press on a privacy dot runs the registry flip the Qt dot runs.
The glyph, the mouse-over, the skin and the pointing hand of every dot come from
one function (`src/gui/main_tabs/privacy_dot_surface.py, in dot_view`).

The page reads no theme sheet, so the stat card's own skin carries the one-pixel
edge, the rounded corner and the padding Qt paints on a framed panel. The edge and
the padding come from the design tokens, and the corner from the applied theme's
`radius_md`, as on the Qt panel.

`src/gui/main_tabs/dashboard_stat_card_surface.py, in frame_style`

```python
return (
    "border-style: solid; "
    f"border-width: {FRAME_LINE_WIDTH_PX}px; "
    f"border-color: {ds.OUTLINE}; "
    f"{header.panel_corner_style()} "
    f"padding: {ds.SPACE_CARD_PAD}px;"
)
```

In the Electron shell the strip asks with an empty request, and the surface fills
it from the fleet the bridge is bound to. The shell draws the figures the Qt
strip draws (`src/gui/main_tabs/header_strip_surface.py, in live_view_model`).

### The Exchanges window in the React build

Under the React build one web view draws the Exchanges window from the view
model the Qt window draws (`src/gui/react_venue_tree.py, in VenueTreeReactWindow`).
A press on a row's arrow reaches the window through the page's console line
(`src/gui/react_venue_tree.py, in toggled_row`). The window then draws again
with that row open or closed. The window takes its size from the drawn table:
its width, and its column header plus ten exchange rows.

`src/gui/react_venue_tree.py, in fitted_size`

```python
row_px = float(found.get("row") or style["row_height_px"])
width = int(float(found.get("width") or 0)) + PAGE_ROOM_PX
height = int(float(found.get("head") or 0) + int(style["visible_venues"]) * row_px)
return width, height + PAGE_ROOM_PX
```

### The buy confirmation dialog

The broker the window builds raises the class the variant table names, so the
React build opens the page and the Qt build opens the Qt widgets
(`src/gui/buy_confirmation_dialog.py, in dialog_class`). Nothing calls the
broker's request method, the only sender of the signal that opens the dialog, so
the running window has no path to this screen.

Python writes every figure the page shows. The page draws the seven detail rows
the Qt label shows, and no arithmetic runs in the page
(`src/gui/main_tabs/buy_confirmation_surface.py, in details_text`).

A press on the page names a button. Python turns that name into an answer and
closes the dialog through the same answer method the Qt buttons call, so the
page places no order and decides nothing. A dialog closed without a press
answers no, and a request nobody answers inside sixty seconds is refused.

### The bot creation wizard

The React wizard draws in one web view, and its own style sheet paints it. The
page carries every script and style sheet it needs and fetches nothing over the
network. One payload from the wizard's surface draws every page. A press comes
back to Python as one console line, and the dialog answers it with a fresh
payload (`src/gui/react_bot_wizard.py, in BotWizardReactDialog.answer_call`).

The venue list and the market list arrive as arguments, so the dialog opens no
connection of its own and creates no bot. A finished walk accepts the dialog and
hands the window its configuration. A cancelled walk rejects it.

Every rule of the sheet selects one part the module names.

| part | what the sheet paints |
| ---- | --------------------- |
| wizard-title | the window name, in the accent colour, over a rule |
| page-rail-stop | one pill per page, and the current page takes the accent |
| page-title, page-subtitle | the page heading and its line of help |
| field-group | a bordered block with its title in the accent |
| field-row-label, field | a right-aligned label against a growing control |
| target-combo, info-button | the pair box, its circle and the info button, on one line |
| timeframe-row | one chip per timeframe, and a chip the venue refuses dims |
| alt-list, alt-row | the pair list the pool page fills |
| warning-box | the call-budget message the phantom page raises |
| walk-step | the Next, Back, Cancel and Finish buttons |

The walk row is not finished. The React page draws the four step names as words,
where the Qt wizard draws Back, Next, Commit, Finish and Cancel and turns Back
and Finish off on the first page. The payload carries the four step names and
their mouse-overs, and no words and no on-or-off state for them
(`src/gui/main_tabs/bot_wizard_surface.py, in WALK_STEPS`). Back is dead on the
first page and Finish until the last, and both follow from the step order the
surface already holds.

```
PROPOSED, in bot_wizard_surface.py

WALK_WORDS = {"back": "< Back", "next": "Next >", "commit": "Commit",
              "finish": "Finish", "cancel": "Cancel"}

walk_live(page) -> {"back": page is not the first, "next": a page follows,
                    "finish": no page follows, "cancel": True}
```

### The venue page

One web view draws one venue's page. The page carries its modules and its style
sheets inside it and fetches nothing. A press on the page reaches Python as one
console line, and the host drives the surface that owns the press, then pushes
the new payload (`src/gui/react_exchange_tab.py, in ExchangeTabReact.run_action`).

The host starts no bot and places no order while it builds or draws. The venue
screen keeps a space for each bot table and for the news strip. The strip reads
its stories through the transport the Qt strip uses
(`src/gui/react_exchange_tab.py, in bind_news_transport`).

The payload carries its own colours for the Privacy Mode button, the data-pool
line and the section labels, and the style sheet paints the rest. Both bot
tables draw the Qt colours: the column header text in the accent over a
two-pixel accent underline, and the Detail and Fire buttons on #1a1a28. A coin
with no cached logo draws a coloured disc, from one function both builds read
(`src/gui/color_alpha.py, in coin_disc_color`).

The table header ground differs. Qt draws it on #16162a, which no design token
holds, and the style sheet names only colours the design system holds. The
column rule differs for the same reason.
