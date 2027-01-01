# Subsystem Tabs

This part shows how the main window lays out its tabs, and which screens each build draws. The sections on the Main Window, the Market Inspector and the Asset Charts open with the manual's own text. Under that text, a line that starts with "Now:" says what the program does today.

Code: `src/gui/main_window.py, in MainWindow._setup_ui`

The tab bar shows eleven tabs, and each tab has a one-word label. The table lists the tabs from left to right. It gives each tab's full name and the page that describes the tab.

Code: `src/gui/main_tabs/main_window_surface.py, in CANONICAL_TAB_ORDER`; `src/gui/main_tabs/main_window_surface.py, in TAB_TOOLTIPS`

| Label on the bar | Full name | Page | Code |
| --- | --- | --- | --- |
| Sim | Simulator | [Simulator](08-tabs/simulator.md) | `src/gui/main_tabs/simulator_tab.py, in SimulatorTabMixin._build_simulator_tab` |
| Paper | Paper Trader | [Paper Trader](08-tabs/paper-trader.md) | `src/gui/main_tabs/paper_trader_tab.py, in PaperTraderTabMixin._build_paper_trader_tab` |
| Live | Trading | [The Trading tab](06-trading-tab.md) | `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._build_trading_tab` |
| Charts | Asset Charts | [Asset Charts](08-tabs/asset-charts.md) | `src/gui/main_tabs/charts_tab.py, in ChartsTabMixin._build_charts_tab` |
| Inspector | Market Inspector | [Market Inspector](08-tabs/market-inspector.md) | `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._build_market_inspector_tab` |
| Swarm | Bot Swarm | [Bot Swarm](08-tabs/bot-swarm.md) | `src/gui/main_tabs/bot_swarm_tab.py, in BotSwarmTabMixin._build_bot_swarm_tab` |
| PoA | Proof of Accumulation | [Proof of Accumulation](08-tabs/proof-of-accumulation.md) | `src/gui/main_window.py, in MainWindow._add_inactive_tabs` |
| Quint | Quintessence Wallet | none | `src/gui/main_window.py, in MainWindow._add_inactive_tabs` |
| History | History | [History](08-tabs/history.md) | `src/gui/main_tabs/history_tab.py, in HistoryTabMixin._build_history_tab` |
| Status | System Status | [System Status](08-tabs/system-status.md) | `src/gui/main_tabs/system_status_tab.py, in SystemStatusTabMixin._build_system_status_tab` |
| Console | Console | [Console](08-tabs/console.md) | `src/gui/main_tabs/console_tab.py, in ConsoleTabMixin._build_console_tab` |

The Settings dialog opens from the File menu and has its own page, [Settings](08-tabs/settings.md). The alerts have their own page too, [Alerts](08-tabs/alerts.md).

Code: `src/gui/main_tabs/main_window_surface.py, in FILE_MENU_ITEMS`; `src/gui/settings_dialog.py, in SettingsDialog`; `src/gui/alerts_tab.py, in AlertsTab`

A strategy reaches real money in four steps: the Market Inspector, the Simulator, the Paper Trader and the Live tab. Only the Market Inspector hands a strategy on. The Simulator copies Live's saved bots with Import Live Fleet, and the Paper Trader with Load Live Fleet. [The promotion pipeline](08-tabs/promotion-pipeline.md) draws the chain and shows where a step hands nothing to the next.

Code: `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._build_market_inspector_tab`; `src/gui/main_tabs/simulator_tab.py, in SimulatorTabMixin._build_simulator_tab`; `src/gui/main_tabs/paper_trader_tab.py, in PaperTraderTabMixin._build_paper_trader_tab`; `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._build_trading_tab`; `src/gui/main_window.py, in MainWindow._push_candidate_to_sim`; `src/gui/main_window.py, in MainWindow._push_candidate_to_paper`; `src/gui/main_window.py, in MainWindow._adopt_topology_proposal`; `src/simulator/fleet_source.py, in FleetSource.import_live_fleet`; `src/paper/fleet_source.py, in PaperFleetSource.load_live_fleet`

The sections below follow the order of the tab list in [the manual's parts](04-manual-parts.md). The Main Window comes first.

Code: `src/gui/main_window.py, in MainWindow._setup_ui`

## Main Window

From top to bottom, the window holds four parts: the menu bar, the header strip, the tab row and the status bar. The menu bar, the title, the icon and the status bar are Qt in both builds.

Code: `src/gui/main_window.py, in MainWindow._setup_menu`; `src/gui/main_window.py, in MainWindow._setup_ui`; `src/gui/main_window.py, in MainWindow._setup_status_bar`

### The tab bar

The window builds the tabs in one order, then moves each tab to its place on the bar. A tab that fails to build takes no place, so the tabs after it still land in order.

Code: `src/gui/main_tabs/main_window_surface.py, in BUILT_TAB_ORDER`; `src/gui/main_tabs/main_window_surface.py, in BAR_TAB_ORDER`; `src/gui/main_window.py, in MainWindow._reorder_main_tabs`

PoA and Quint sit over an empty page. No click, key or drag opens either one. If a drag puts another tab between them, the window moves Quint back beside PoA.

Code: `src/gui/main_window.py, in MainWindow._add_inactive_tabs`; `src/gui/main_window.py, in MainWindow._join_inactive_tabs`; `src/gui/main_tabs/main_window_surface.py, in joined_tabs`

Each tab shows a short description when the pointer rests on it. Both builds show the same words.

Code: `src/gui/main_tabs/main_window_surface.py, in TAB_TOOLTIPS`; `src/gui/main_window.py, in MainWindow._describe_main_tabs`

No tab has a colour of its own. The bar takes its look from the theme's Qt style sheet. In the tab book of an asset class, the selected tab takes that class's accent colour.

Code: `src/gui/theme_engine.py, in _theme_qss`; `src/gui/main_tabs/main_window_surface.py, in mode_tab_styles`

In the Qt build, one tab book holds the bar. Its tabs share the width up to the Live tab's vertical bar. The Privacy Mode button sits in the bar's right corner.

Code: `src/gui/main_tab_book.py, in MainTabBook`; `src/gui/main_tab_book.py, in PrivacySlot`

In the React build, one web view draws the bar above the same pages, and the tab book's own bar stays hidden. The web view runs the navigation scripts of the Electron desktop shell. So the window and the shell draw the same bar.

Code: `src/gui/react_main_window.py, in MainTabBookReact`; `src/gui/react_main_window.py, in SHELL_SCRIPTS`

A press on a tab moves the hidden tab book to that tab. A drag reports the two places, and the hidden bar moves the page. A press or a drag on PoA or Quint changes nothing.

Code: `src/gui/react_main_window.py, in MainTabBookReact.run_action`

A web page asks the Python program for a tab's contents through one named call, the tab's bridge method. The window publishes each tab's label, its bridge method and the two tabs that open no screen.

Code: `src/gui/main_tabs/main_window_surface.py, in MainWindowModel.as_dict`; `src/gui/main_tabs/main_window_surface.py, in TAB_METHODS`

The Electron shell builds its bar from that report and keeps no list of its own. A screen fills a tab when it calls the bridge method of that tab.

Code: `desktop/renderer/tab_bar.js, in apply`; `desktop/renderer/panel_host.js, in screens`

### Portfolio Information Panels

Found at the top of the Main Window at all times, this provides metrics for total performance and activity of the platform.

Now: the strip shows on every tab. With Sim in front, it reads the Simulator's fleet. With Paper in front, it reads the Paper Trader's ledger. On every other tab, it reads the live fleet.

Code: `src/gui/main_window.py, in MainWindow._refresh_header_strip`; `src/gui/main_tabs/main_window_surface.py, in ISOLATED_TABS`

The strip's columns, its counters, its privacy dots and the figures behind them are on [the portfolio panels page](08-tabs/portfolio-panels.md). [The header strip](06-trading-tab.md#the-header-strip) on the Trading page lists what each cell reads.

Code: `src/gui/main_tabs/header_strip.py, in HeaderStripMixin`

![The header strip and the tab row, with Privacy Mode off.](p29-i0.png)

### Theme menu

The menu row and the status bar, with the Theme menu and the API load pill, are on [the Trading page](06-trading-tab.md#the-menu-row-and-the-status-bar).

Code: `src/gui/main_tabs/main_window_surface.py, in MENU_TITLES`; `src/gui/main_window.py, in MainWindow._setup_status_bar`

A Theme press that changes the theme or the accent also repaints the Swarm tab, the Charts tab and every React page already open. A press on the theme the window already wears repaints nothing.

Code: `src/gui/main_window.py, in MainWindow._switch_theme`; `src/gui/theme_engine.py, in ThemeManager.apply_to_windows`

The press paints each window that has no parent window. It leaves the application's own style sheet as the launch set it. Dialogs, menus and mouse-over boxes opened from a window take that window's theme.

Code: `src/gui/theme_engine.py, in ThemeManager.apply_to_windows`; `src/gui/theme_engine.py, in window_sheet`

After the first such press, a window built later with no parent takes the theme before it first draws.

Code: `src/gui/theme_watch.py, in ThemeWatch`; `src/gui/theme_watch.py, in watch_windows`

An open React page takes the new colours without a rebuild. One colour script runs on every web view under the window, so each page keeps its rows and its scroll position. A page built later opens in the theme the window wears.

Code: `src/gui/react_history_panel.py, in repaint_pages`; `src/gui/react_history_panel.py, in palette_script`; `src/gui/react_history_panel.py, in page_theme`

The table of chart colours takes its theme names from the theme table. So a theme cannot be in one table and missing from the other.

Code: `src/gui/tradingview_chart.py, in CHART_THEMES`

The theme does not reach the contents of a page. The Python side sends a page its rows, panes and buttons as Qt style sheet text. That text comes from the one dark colour table, which holds no theme.

Code: `src/gui/design_system.py, in SURFACE_CHART`

### The theme's style sheet

Each divider handle between two panes is 5 pixels wide, and it draws its two edges in the theme's accent border colour. A handle under the pointer paints the accent colour.

Code: `src/gui/theme_engine.py, in _theme_qss`

A pressed handle paints the accent at 85 percent strength. The style sheet writes that as alpha 217, because a Qt style sheet has no opacity setting.

Code: `src/gui/theme_engine.py, in SPLITTER_PRESSED_ALPHA`

The Electron shell asks for a theme through its own bridge method. Its own copy of the style sheet template fills in the values of the one theme table.

Code: `src/gui/main_tabs/theme_engine_surface.py, in THEMES`; `src/gui/main_tabs/theme_engine_surface.py, in generate_qss`; `src/core/desktop_bridge.py, in build_registry`

The design system rounds corners by 0, 4, 6, 8, 12 or 16 pixels. Buttons, inputs and cards use 8 pixels by default.

Code: `src/gui/design_system.py, in RADIUS_NONE`; `src/gui/design_system.py, in RADIUS_SM`; `src/gui/design_system.py, in RADIUS_LG`

### Mouse-over descriptions

A control's mouse-over description draws in a box. The box is at most 560 pixels wide, with 12-pixel text and 8 pixels of padding. It opens after the pointer rests for 3 seconds.

Code: `src/gui/theme_engine.py, in TOOLTIP_MAX_WIDTH_PX`; `src/gui/theme_engine.py, in TOOLTIP_FONT_SIZE_PX`; `src/gui/theme_engine.py, in TOOLTIP_PADDING_PX`; `src/gui/theme_engine.py, in TOOLTIP_DELAY_MS`

Every style sheet that draws the box reads those four figures from one place. The Simulator's darker look repeats the box rule under its own selector, with the same four figures.

Code: `src/gui/theme_engine.py, in _theme_qss`; `src/gui/theme_engine.py, in nigredo_qss`

The wait is a setting that Qt reads, not a timer. At launch, the program gives the application a style that answers Qt's wait question with 3,000 milliseconds. Qt starts the wait again at every pointer move, so the pointer must rest for the full 3 seconds.

Code: `src/gui/tooltips.py, in WakeDelayStyle`; `src/gui/tooltips.py, in install`; `main.py, in main`

The React History page declares the width and the wait on its own root, and its box and its timer read them. A React control that sets a title draws the browser's own box, which reads neither figure.

Code: `src/gui/web/history_panel.js, in TOOLTIP_DELAY_PROPERTY`

A description is at most 20 words, and no kind of control is an exception. Every screen sets its descriptions through one helper. A description over the limit still shows. The GUI log names it with its word count once in a launch, the first time a screen sets it.

Code: `src/gui/descriptions.py, in DESCRIPTION_WORD_LIMIT`; `src/gui/tooltips.py, in set_description`

The Settings dialog sets each control's sentence from that control's own declaration.

Code: `src/gui/settings_dialog.py, in SettingsDialog._describe_controls`

One file holds a list of descriptions for each screen, keyed by the control's name. The Live, Paper and Simulator copies of each screen read it. A sentence that both builds draw is written once, in that file or in the screen's surface module.

Code: `src/gui/descriptions.py, in SETTINGS_TAB_DESCRIPTIONS`; `src/gui/descriptions.py, in BOT_WIZARD_DESCRIPTIONS`

A direct Qt mouse-over call sits in only three places. The three places are the helper itself, the header strip card that the helper calls, and screens that the window does not build.

Code: `src/gui/tooltips.py, in set_description`; `src/gui/react_dashboard_stat_card.py, in StatCardReact`; `src/gui/audio_suite.py, in DroneEnginePanel`

A description built from live values adds each extra line only while the whole text stays within 20 words.

Code: `src/gui/descriptions.py, in fitted`

A live cause, such as a bot's refusal or a hold, is cut to the words that the rest of the text leaves. Where it is cut, it ends with "…".

Code: `src/gui/main_tabs/bot_status_table_surface.py, in cause_fitted`

| Control | What its description says | Code |
| --- | --- | --- |
| The Fire button | The first gates that hold it, by their labels, and a count of the rest. Then a ceiling line and a detonation line, while they fit, the ceiling line first. | `src/gui/main_tabs/bot_status_table_surface.py, in blockers_text` |
| The Fire button, when the bot refuses a press | MANUAL FIRE WILL NOT ACT, then the bot's refusal, cut to fit. | `src/gui/main_tabs/bot_status_table_surface.py, in manual_fire_noop_tooltip` |
| The Symbol cell | The mode and the state. During a hold, a HELD line comes first. While a first buy waits, its hold follows, cut to fit. | `src/gui/main_tabs/bot_status_table_surface.py, in symbol_tooltip` |
| The TA-IVP Timing row | The phase and what the read did. Where the phase's full name and the outcome pass 20 words, the phase takes its short name. | `src/gui/main_tabs/indicator_panel_surface.py, in timing_words` |
| A History Gates cell | The market and the bot state. Then each side, armed or held by its first three gate labels, with a count of the rest. | `src/exchange/history_helpers.py, in gate_cell_tooltip` |
| A History Voting cell | The vote counts, the net score, the confidence and the timeframe. Then the strongest indicator and its side. | `src/exchange/history_helpers.py, in voting_cell_tooltip` |
| A Fold Tranche's projection cells | Why the Surplus grows no Target, first. The Surplus figures and the quote rate follow while they fit. | `src/gui/main_tabs/fold_tranches_tab_surface.py, in projection_cells` |
| An Extractor Tranche row | The Extractor that holds the lease and the amount leased. Then the alt units and the mark, while they fit. | `src/gui/main_tabs/fold_tokens_surface.py, in extractor_tranche_tooltip` |
| A Bot Swarm node | The bot's market, state, mode, price, volume, P/L, stage, Growth and bot id. | `src/gui/main_tabs/bot_node_surface.py, in TOOLTIP_FORMAT` |
| The creation wizard's information button | What a press does. The box it opens holds the asset's full description. | `src/gui/main_tabs/bot_wizard_surface.py, in info_tool_tip` |
| The indicator panel's staleness banner | One sentence, the same on both builds, that names when the banner shows. | `src/gui/main_tabs/indicator_panel_surface.py, in STALENESS_TOOLTIP` |

The Ammo figure prices the same count of units that Position Value prices.

Code: `src/gui/main_tabs/bot_status_table_surface.py, in measured_units_of`

A column heading's sentence comes from one function, and no heading carries a privacy line. The dot under the label shows the privacy state.

Code: `src/gui/main_tabs/bot_status_table_surface.py, in header_tooltip`

Each blank heading of the indicator panel sits over a group of columns that the other table titles. The blank heading carries that group's sentence.

Code: `src/gui/main_tabs/indicator_panel_surface.py, in column_tooltips`

The Extractor table's eight column sentences sit in one declaration, and the Qt screen and the browser screen both read it.

Code: `src/gui/main_tabs/extractor_bot_table_surface.py, in COLUMN_TOOLTIPS`

### Start All

SHIFT Start All runs the fleet sequence, the same start the platform runs at launch. It opens one progress window for that run.

Code: `src/gui/main_window.py, in MainWindow.run_fleet_sequence`

The window's second line states the run's waits, and it says that no bot is started twice. Each bot has up to 8 seconds to start after its exchange answers. A bot that has not started by then is listed as timed out. The next bot starts 2 seconds after a bot starts, times out or is held by a hard breaker. A bot whose exchange has no stored API keys is listed as held, and the next bot starts at once.

Code: `src/gui/main_tabs/start_all_progress_surface.py, in SUBLINE_TEXT`

The fleet sequence and the window's words read the same three values, so a changed wait changes the words. While a bot starts, the sequence checks on it every quarter of a second.

Code: `src/gui/main_tabs/start_all_progress_surface.py, in FLEET_SEQUENCE_VERIFY_TIMEOUT_S`; `src/gui/main_tabs/start_all_progress_surface.py, in FLEET_SEQUENCE_MIN_GAP_MS`; `src/gui/main_tabs/start_all_progress_surface.py, in FLEET_SEQUENCE_POLL_INTERVAL_MS`

Each run carries its own Cancel. Cancel stops that run before its next bot, and bots already started keep running. A second Start All starts a second run with its own window, and each window draws only its own run's progress.

Code: `src/gui/main_tabs/start_all_progress_surface.py, in SequenceRun`

Under the React build, the dialog replaces only the method that builds its controls. The progress handling, the Cancel press and the unsubscribe on close run the code the Qt dialog runs. Each control is a small holder over the dialog's store, which answers the list and button calls the Qt code makes.

Code: `src/gui/react_start_all_progress.py, in StartAllProgressReactDialog`

The bot manager's own start-all routine, which no press runs, is kept in the quarantine folder.

Code: `quarantine/src/trading/bot_manager_start_all.py, in BotManagerStartAll`

## Live Tab

The Live tab is where the bots trade real money on a real exchange. The exchange pages fill the left, and the Indicator Voting Panel fills the right. The Trading Gate Activity and the API Interaction Log sit side by side at the foot.

Code: `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._build_trading_tab`

Under the React build, one web view draws the tab. The page puts the Trading Gate Activity, the Indicator Voting Panel and the venue page into places it keeps. The venue page holds both bot tables and the news strip.

Code: `src/gui/react_trading_tab.py, in TradingTabReact`; `src/gui/react_trading_tab.py, in CHILD_MODULES`

Each small table of the voting panel shows the rows its data names. It cuts off the rest with no scroll bar, as the Qt table does.

Code: `src/gui/web/indicator_panel.js, in bodyHeight`

The Live tab's own page is [the Trading tab](06-trading-tab.md), and the indicators are on [the indicators page](07-indicators.md).

Code: `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._build_trading_tab`; `src/gui/indicator_panel.py, in IndicatorVotingPanel`

## Inspector

### Market Inspector Tab

The concept with the Market Inspector Tab is to evaluate markets from a higher point of view and provide strategy proposals in three forms. The three forms are Oppositional Trading Pairs (Trading Pairs w/ Opposing Trends), Bot Swarm Topologies (Bot Swarm Network Proposals), and Exchange Comparison Arbitrage.

Now: the bar labels this tab Inspector, and it draws six zones. Opposing Trades steps through the opposing pairs one at a time, and Bot Swarm Topologies holds the proposal cards. Multi-Exchange Arbitrage names the exchanges in reach and draws no arbitrage panel. A scan walks only the lit Sector buttons of the ATA-SMP zone, and each Sector reads every connected venue that serves it. A Refresh reads every venue the crypto Sector reads.

Code: `src/gui/main_tabs/market_inspector_surface.py, in arbitrage_text`; `src/gui/main_tabs/market_inspector_surface.py, in sector_reads`; `src/gui/main_tabs/market_inspector_surface.py, in RIGHT_ZONE_TITLES`

The tab's own page is [the Market Inspector page](08-tabs/market-inspector.md).

Code: `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._build_market_inspector_tab`

![The Market Inspector tab, before the first scan.](p29-i1.png)

## Charts

Under the Asset Charts Tab, you will find our active bot (position) chart display. This chart display will be upgraded to display only one chart at a time. It will be able to display all indicators found in the Indicator Voting Panel.

Now: the bar labels this tab Charts, and it draws one chart at a time. Two arrows and a ticker menu pick the asset, and the list wraps at both ends. A readout says which asset of how many is on screen. The chart carries fifteen overlays: the twelve Indicator Voting Panel indicators, the Z-Score algo point, BB Bullseye and the Cycle Map. Each overlay has a box under the chart that turns it on and off.

Code: `src/gui/widgets/trade_charts_tab.py, in POSITION_FORMAT`; `src/gui/native_chart.py, in CHART_OVERLAYS`

![The Asset Charts tab, one panel per running bot.](p31-i0.png)

With no asset to show, the ticker reads No asset, the readout reads 0 of 0, and both arrows are off. The list of overlays declares each overlay once, and the chart draws from that list. So another overlay is one more entry and one more drawing step.

Code: `src/gui/widgets/trade_charts_tab.py, in EMPTY_TICKER_TEXT`; `src/gui/widgets/trade_charts_tab.py, in EMPTY_POSITION_TEXT`; `src/gui/native_chart.py, in ChartOverlay`

The chart's toolbar, its candle sources, its colours and its ATA-SMP list are on [the Asset Charts page](08-tabs/asset-charts.md).

Code: `src/gui/main_tabs/charts_tab.py, in ChartsTabMixin._build_charts_tab`

## Converting the Interface to React

Each screen in the next table has a Qt build and a React build. A packaged build runs the variant stamped into it. A source checkout reads the ACERVATOR_VARIANT setting. With no setting, it reads a stamped variant file if one exists, and otherwise it runs React.

Code: `src/_variant.py, in resolve_variant`; `src/_variant.py, in DEFAULT_VARIANT`

One table holds the Qt loader and the React loader of each screen. Each place that builds a screen asks that table for the class the running variant draws.

Code: `src/gui/variant_surface.py, in register`; `src/gui/variant_surface.py, in surface_class`

The React pages are plain JavaScript files, drawn with the React and ReactDOM files in the vendor folder. They run inside the Chromium web engine that Qt ships.

Code: `src/gui/react_history_panel.py, in page_html`; `src/gui/react_bot_live_settings.py, in dialog_class`

| Screen | Code |
| --- | --- |
| Main tab book | `src/gui/main_tab_book.py, in MainTabBook`; `src/gui/react_main_window.py, in MainTabBookReact` |
| Spendable profits | `src/gui/widgets/spendable_profits.py, in SpendableProfitsWidget`; `src/gui/react_spendable_profits.py, in SpendableProfitsReact` |
| Dashboard stat card | `src/gui/widgets/dashboard_stat_card.py, in StatCard`; `src/gui/react_dashboard_stat_card.py, in StatCardReact` |
| Exchanges window | `src/gui/venue_tree_window.py, in VenueTreeWindow`; `src/gui/react_venue_tree.py, in VenueTreeReactWindow` |
| Sim | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab`; `src/gui/simulator/sim_react_trading_tab.py, in SimTradingTabReact` |
| Paper | `src/gui/paper/paper_trading_tab.py, in PaperTradingTab`; `src/gui/paper/paper_react_trading_tab.py, in PaperTradingTabReact` |
| Trading, a plain Qt page that the Live tab's builder fills | `src/gui/variant_surface.py, in _qt_trading`; `src/gui/react_trading_tab.py, in TradingTabReact` |
| Charts | `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab`; `src/gui/react_charts_tab.py, in ChartsTabReact` |
| Market Inspector | `src/gui/market_inspector.py, in MarketInspectorTab`; `src/gui/react_market_inspector_tab.py, in MarketInspectorReactTab` |
| Bot Swarm | `src/gui/bot_visualizer.py, in BotVisualizationTab`; `src/gui/react_bot_swarm_tab.py, in BotSwarmReactTab` |
| History | `src/gui/history_tab.py, in HistoryTab`; `src/gui/react_history_tab.py, in HistoryReactTab` |
| History table | `src/gui/history_qt_table.py, in HistoryQtTable`; `src/gui/react_history_panel.py, in HistoryWebTable` |
| Status | `src/gui/qt_system_status_tab.py, in SystemStatusQtTab`; `src/gui/react_system_status_tab.py, in SystemStatusReactPanel` |
| Console | `src/gui/qt_console_tab.py, in ConsoleQtTab`; `src/gui/react_console_tab.py, in ConsoleReactTab` |
| Exchange page | `src/gui/widgets/exchange_tab.py, in ExchangeTab`; `src/gui/react_exchange_tab.py, in ExchangeTabReact` |
| Bot live settings | `src/gui/bot_live_settings.py, in BotLiveSettingsDialog`; `src/gui/react_bot_live_settings.py, in dialog_class` |
| Paper bot settings | `src/gui/paper/paper_bot_detail.py, in PaperBotDetailDialog`; `src/gui/paper/paper_react_bot_detail.py, in dialog_class` |
| Simulator bot settings | `src/gui/simulator/sim_bot_detail.py, in SimBotDetailDialog`; `src/gui/simulator/sim_react_bot_detail.py, in dialog_class` |
| Bot creation wizard | `src/gui/bot_wizard.py, in BotCreationWizard`; `src/gui/react_bot_wizard.py, in BotWizardReactDialog` |
| Paper bot creation wizard | `src/gui/paper/paper_bot_wizard.py, in PaperBotCreationWizard`; `src/gui/paper/paper_react_bot_wizard.py, in PaperBotWizardReactDialog` |
| Simulator bot creation wizard | `src/gui/simulator/sim_bot_wizard.py, in SimBotCreationWizard`; `src/gui/simulator/sim_react_bot_wizard.py, in SimBotWizardReactDialog` |
| Fleet menu | `src/gui/fleet_menu.py, in FleetMenuDialog`; `src/gui/react_fleet_menu.py, in FleetMenuReactDialog` |
| Settings dialog | `src/gui/settings_dialog.py, in SettingsDialog`; `src/gui/react_settings_dialog.py, in SettingsDialogReact` |
| Start All progress dialog | `src/gui/start_all_progress_dialog.py, in StartAllProgressDialog`; `src/gui/react_start_all_progress.py, in StartAllProgressReactDialog` |
| Buy confirmation dialog | `src/gui/buy_confirmation_dialog.py, in BuyConfirmationDialog`; `src/gui/react_buy_confirmation.py, in BuyConfirmationReactDialog` |
| Notifications and Alerts | `src/gui/alerts_tab.py, in AlertsTab`; `src/gui/react_alerts_tab.py, in AlertsReactTab` |
| Empty tab | `src/gui/main_tabs/empty_tabs.py, in EmptyTabQtPanel`; `src/gui/react_empty_tab.py, in EmptyTabReactPanel` |

Nothing calls the empty-tab builder, so neither empty-tab class is ever built.

Code: `src/gui/main_tabs/empty_tabs.py, in EmptyTabsMixin._add_empty_tab`

Each React page names the scripts and the style sheets it loaded, and each style sheet carries a name of its own.

Code: `src/gui/react_history_panel.py, in page_html`

### How to read the module table

Each row of the module table below is one Qt module. The table says whether a JavaScript module serves it, whether the React build draws that module, and whether the running window reaches the Qt module.

Code: `src/gui/variant_surface.py, in surface_class`; `tools/conversion_scope.py, in verdict`

| Column | What it says | Code |
| --- | --- | --- |
| React module | Yes when a JavaScript module under the web folder serves this Qt module | `src/gui/react_bot_live_settings.py, in dialog_class`; `src/gui/react_trading_tab.py, in CHILD_MODULES` |
| Drawn in the React build | Yes when a page inside the window loads the module. Shell when only the Electron desktop shell loads and draws it. No when nothing draws it. A dash when no JavaScript module serves the row. | `src/gui/react_history_panel.py, in page_html`; `desktop/renderer/panel_host.js, in register`; `tools/sync_renderer_modules.py, in MANIFEST` |
| Reached | The answer the scope rule gives for the Qt module | `tools/conversion_scope.py, in verdict` |

The scope rule walks from the main window and follows a name only where a module calls it, builds on it or reads from it. A list that only passes names along reaches nothing.

Code: `tools/conversion_scope.py, in used_names`; `tools/conversion_scope.py, in closure`

| Reached | What it means | Code |
| --- | --- | --- |
| in scope | The React build draws the module, or the running window builds a class from it | `tools/conversion_scope.py, in built_modules` |
| React side | The module exists because of the React build, so it needs no React module of its own | `tools/conversion_scope.py, in react_pairs` |
| not a screen | The window reaches the module, and the module defines no class or only marks a package | `tools/conversion_state.py, in plumbing_reason` |
| shelved | Nothing the window builds reaches the module | `tools/conversion_scope.py, in verdict` |

Seven rows name a Qt module in the unreached folder, and no module imports any of the seven.

Code: `unreached/gui/init_wizard.py, in InitWizard`; `unreached/gui/react_simulator_tab.py, in SimulatorTabPage`

The table holds no row for the Paper or the Simulator folder. Both builds of the Paper tab and of the Sim tab are in the screen table above.

Code: `src/gui/variant_surface.py, in _qt_paper_trader`; `src/gui/variant_surface.py, in _qt_simulator`

### The module table

The table holds 68 rows. A JavaScript module serves 52 of them. The React build draws 39 inside the window, and only the Electron shell draws 2. The scope rule reads 45 rows in scope.

Code: `tools/conversion_scope.py, in scope_cells`

| Module | React module | Drawn in the React build | Reached | Code |
| --- | --- | --- | --- | --- |
| Alerts tab | yes | yes | in scope | `src/gui/alerts_tab.py, in AlertsTab`; `src/gui/web/alerts_tab.js, in Tab` |
| Audio suite | yes | no | in scope | `src/gui/audio_suite.py, in AudioSuiteTab`; `src/gui/web/audio_suite.js, in AudioSuite` |
| Bot live settings | yes | yes | in scope | `src/gui/bot_live_settings.py, in BotLiveSettingsDialog`; `src/gui/web/bot_live_settings.js, in Window` |
| Bot visualizer | yes | yes | in scope | `src/gui/bot_visualizer.py, in BotVisualizationTab`; `src/gui/web/bot_visualizer.js, in Tab` |
| Bot wizard | yes | yes | in scope | `src/gui/bot_wizard.py, in BotCreationWizard`; `src/gui/web/bot_wizard.js, in Wizard` |
| Buy confirmation dialog | yes | yes | in scope | `src/gui/buy_confirmation_dialog.py, in BuyConfirmationDialog`; `src/gui/web/buy_confirmation.js, in Screen` |
| Crypto news ticker | yes | yes | in scope | `src/gui/crypto_news_ticker.py, in CryptoNewsTicker`; `src/gui/web/crypto_news_ticker.js, in Ticker` |
| Fleet menu | yes | yes | in scope | `src/gui/fleet_menu.py, in FleetMenuDialog`; `src/gui/web/fleet_menu.js, in Menu` |
| History Qt table | no | - | React side | `src/gui/history_qt_table.py, in HistoryQtTable` |
| History tab | yes | yes | in scope | `src/gui/history_tab.py, in HistoryTab`; `src/gui/web/history_tab.js, in Tab` |
| Indicator panel | yes | yes | in scope | `src/gui/indicator_panel.py, in IndicatorVotingPanel`; `src/gui/web/indicator_panel.js, in Panel` |
| Init wizard | yes | no | shelved | `unreached/gui/init_wizard.py, in InitWizard`; `src/gui/web/init_wizard.js, in Wizard` |
| Instance consent dialog | yes | no | shelved | `src/gui/instance_consent_dialog.py, in InstanceConsentDialog`; `src/gui/web/instance_consent_dialog.js, in ConsentDialog` |
| Journal tab | yes | no | shelved | `unreached/gui/journal_tab.py, in JournalTab`; `src/gui/web/journal_tab.js, in Tab` |
| Launcher | yes | no | shelved | `unreached/gui/launcher.py, in LauncherWindow`; `src/gui/web/launcher.js, in Launcher` |
| Live bot window | no | - | shelved | `unreached/gui/live_bot_window.py, in LiteLiveBotWindow` |
| Bot swarm tab | yes | yes | in scope | `src/gui/live_settings/bot_swarm_tab.py, in BotSwarmTabMixin`; `src/gui/web/bot_swarm_settings_tab.js, in Tab` |
| Fold chrome | yes | yes | in scope | `src/gui/live_settings/fold_chrome.py, in _TrancheRowBorderDelegate`; `src/gui/web/fold_chrome.js, in Chrome` |
| Fold tokens | yes | yes | in scope | `src/gui/live_settings/fold_tokens.py, in fold_table_chrome_px`; `src/gui/web/fold_tokens.js, in Panel` |
| Fold tranches tab | yes | yes | in scope | `src/gui/live_settings/fold_tranches_tab.py, in FoldTranchesTabMixin`; `src/gui/web/fold_tranches_tab.js, in Tab` |
| Market inspector tab | yes | yes | in scope | `src/gui/live_settings/market_inspector_tab.py, in MarketInspectorTabMixin`; `src/gui/web/market_inspector_tab.js, in Tab` |
| Phantom bots tab | yes | yes | in scope | `src/gui/live_settings/phantom_bots_tab.py, in PhantomBotsTabMixin`; `src/gui/web/phantom_bots_tab.js, in Tab` |
| Positions held tab | no | - | in scope | `src/gui/live_settings/positions_held_tab.py, in PositionsHeldTabMixin` |
| Settings tab | yes | yes | in scope | `src/gui/live_settings/settings_tab.py, in SettingsTabMixin`; `src/gui/web/live_settings_tab.js, in Tab` |
| Stack tranches tab | yes | yes | in scope | `src/gui/live_settings/stack_tranches_tab.py, in StackTranchesTabMixin`; `src/gui/web/stack_tranches_tab.js, in Tab` |
| Status tab | yes | yes | in scope | `src/gui/live_settings/status_tab.py, in StatusTabMixin`; `src/gui/web/live_status_tab.js, in StatusTab` |
| Audio suite surface | no | - | shelved | `src/gui/main_tabs/audio_suite_surface.py, in UnknownStep` |
| Buy confirmation surface | no | - | React side | `src/gui/main_tabs/buy_confirmation_surface.py, in BuyConfirmationModel` |
| Console log handler | no | - | in scope | `src/gui/main_tabs/console_log_handler.py, in _QtLogHandler` |
| Console tab | yes | yes | in scope | `src/gui/main_tabs/console_tab.py, in ConsoleTabMixin`; `src/gui/web/console_tab.js, in Tab` |
| Empty tabs | no | - | React side | `src/gui/main_tabs/empty_tabs.py, in EmptyTabsMixin` |
| Header strip | yes | yes | in scope | `src/gui/main_tabs/header_strip.py, in HeaderStripMixin`; `src/gui/web/header_strip.js, in Strip` |
| Stock main window surface | no | - | React side | `src/gui/main_tabs/stock_main_window_surface.py, in StockMainWindowModel` |
| System status tab | yes | yes | in scope | `src/gui/main_tabs/system_status_tab.py, in SystemStatusTabMixin`; `src/gui/web/system_status_tab.js, in StatusTab` |
| Trading tab | yes | yes | in scope | `src/gui/main_tabs/trading_tab.py, in TradingTabMixin`; `src/gui/web/trading_tab.js, in Tab` |
| Tradingview chart surface | no | - | React side | `src/gui/main_tabs/tradingview_chart_surface.py, in TradingViewChartModel` |
| Main window | yes | yes | in scope | `src/gui/main_window.py, in MainWindow`; `src/gui/web/main_window.js, in TabBar` |
| Market inspector | yes | yes | in scope | `src/gui/market_inspector.py, in MarketInspectorTab`; `src/gui/web/market_inspector.js, in Screen` |
| Market inspector topologies | yes | yes | in scope | `src/gui/market_inspector_topologies.py, in MarketInspectorTopologies`; `src/gui/web/market_inspector_topologies.js, in Preview` |
| Native chart | yes | shell | in scope | `src/gui/native_chart.py, in ChartOverlay`; `src/gui/web/native_chart.js, in Chart` |
| Qt safe events | no | - | not a screen | `src/gui/qt_safe_events.py, in safe_process_events` |
| React history panel | no | - | React side | `src/gui/react_history_panel.py, in HistoryPanelAssetMissing` |
| React history tab | no | - | React side | `src/gui/react_history_tab.py, in HistoryReactTab` |
| React simulator tab | no | - | shelved | `unreached/gui/react_simulator_tab.py, in SimulatorTabReact` |
| React system status tab | no | - | React side | `src/gui/react_system_status_tab.py, in SystemStatusReactPanel` |
| Settings dialog | yes | yes | in scope | `src/gui/settings_dialog.py, in SettingsDialog`; `src/gui/web/settings_dialog.js, in Dialog` |
| Simulator tab | yes | shell | in scope | `src/gui/simulator_tab.py, in SimulatorTabQt`; `src/gui/web/simulator_tab.js, in SimulatorTab` |
| Start all progress dialog | yes | yes | in scope | `src/gui/start_all_progress_dialog.py, in StartAllProgressDialog`; `src/gui/web/start_all_progress.js, in Dialog` |
| Stock main window | no | - | shelved | `unreached/gui/stock_main_window.py, in StockMainWindow` |
| Tradingview chart | yes | no | shelved | `src/gui/tradingview_chart.py, in ChartAssetMissing`; `src/gui/web/tradingview_chart.js, in Chart` |
| Usb auth widget | yes | no | shelved | `unreached/gui/usb_auth_widget.py, in USBAuthWidget`; `src/gui/web/usb_auth_widget.js, in Panel` |
| Bot node | yes | yes | in scope | `src/gui/visualizer/bot_node.py, in BotNodeWidget`; `src/gui/web/bot_node.js, in Card` |
| Quick routing | yes | yes | in scope | `src/gui/visualizer/quick_routing.py, in QuickRoutingMatrix`; `src/gui/web/quick_routing.js, in Matrix` |
| Themes | yes | yes | in scope | `src/gui/visualizer/themes.py, in THEMES`; `src/gui/web/visualizer_themes.js, in skin` |
| Wire canvas | yes | yes | in scope | `src/gui/visualizer/wire_canvas.py, in _WireCanvas`; `src/gui/web/wire_canvas.js, in Sheet` |
| Widgets package | no | - | not a screen | `src/gui/widgets/__init__.py, in CardStyle` |
| Api tester tab | yes | no | shelved | `src/gui/widgets/api_tester_tab.py, in APITesterTab`; `src/gui/web/api_tester_tab.js, in Tab` |
| Bot selection | yes | no | in scope | `src/gui/widgets/bot_selection.py, in BotListPanelLink`; `src/gui/web/bot_selection.js, in Panel` |
| Bot status table | yes | yes | in scope | `src/gui/widgets/bot_status_table.py, in BotStatusTable`; `src/gui/web/bot_status_table.js, in Table` |
| Dashboard stat card | yes | yes | in scope | `src/gui/widgets/dashboard_stat_card.py, in StatCard`; `src/gui/web/dashboard_stat_card.js, in Segments` |
| Exchange tab | yes | yes | in scope | `src/gui/widgets/exchange_tab.py, in ExchangeTab`; `src/gui/web/exchange_tab.js, in Tab` |
| Extractor bot table | yes | yes | in scope | `src/gui/widgets/extractor_bot_table.py, in ExtractorBotTable`; `src/gui/web/extractor_bot_table.js, in Table` |
| Notification spool | yes | no | shelved | `src/gui/widgets/notification_spool.py, in NotificationSpool`; `src/gui/web/notification_spool.js, in Spool` |
| Privacy dot | yes | yes | in scope | `src/gui/widgets/privacy_dot.py, in PrivacyDot`; `src/gui/web/privacy_dot.js, in Dot` |
| Pulse manager | yes | no | shelved | `src/gui/widgets/pulse_manager.py, in PulseManager`; `src/gui/web/pulse_manager.js, in Panel` |
| Spendable profits | yes | yes | in scope | `src/gui/widgets/spendable_profits.py, in SpendableProfitsWidget`; `src/gui/web/spendable_profits.js, in Strip` |
| Status log | yes | yes | in scope | `src/gui/widgets/status_log.py, in StatusLog`; `src/gui/web/status_log.js, in Log` |
| Trade charts tab | yes | yes | in scope | `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab`; `src/gui/web/trade_charts_tab.js, in Tab` |

### The Electron shell

The Electron desktop shell loads every JavaScript module on its generated list, and one tool writes that list. A module that draws a panel registers it with the shell's panel host, under the module's own file name.

Code: `tools/sync_renderer_modules.py, in MANIFEST`; `desktop/renderer/panel_host.js, in register`

A screen panel takes a tab when it calls the bridge method that serves the tab. A chrome panel stays on screen above every tab, and the header strip draws that way. A panel that does not draw is named on screen, with the reason.

Code: `desktop/renderer/panel_host.js, in screens`; `desktop/renderer/panel_host.js, in faults`; `desktop/renderer/tab_bar.js, in apply`

A parent module keeps a place for each child module and asks the panel host to draw the child there.

Code: `desktop/renderer/panel_host.js, in mount`

The shell page links the style sheets of the History table, the Live Bot Settings window, the Market Inspector and the Status tab. Their rules name each colour by a token rather than writing it out.

Code: `tools/sync_renderer_modules.py, in INDEX_HTML`

In the shell, the Live Bot Settings window fills each tab page through that tab's own loader. Each tab asks for the bot the window built, and one page is on screen at a time.

Code: `src/gui/main_tabs/bot_live_settings_surface.py, in tab_bot`

The shell answers with a stand-in bot that carries only the fields it is given. So the Settings page, which reads every settings field, draws nothing there.

Code: `src/gui/main_tabs/bot_live_settings_surface.py, in BotConfigSource`

The shell shows the live exchanges only when it runs inside the trading program. With any other backend, the Live tab's venue page and Extractor table read only what the request carries.

Code: `src/core/desktop_bridge.py, in build_registry`

The shell feeds the news strip through the same connection the Qt strip uses.

Code: `src/core/desktop_bridge.py, in build_registry`; `src/gui/main_tabs/crypto_news_ticker_surface.py, in use_fetch`

### The header strip in the React build

Under the React build, one web view draws the money strip and one draws the grey counters panel. Each answers the calls its Qt widget answers, and writes them into the data the Qt widget reads.

Code: `src/gui/react_spendable_profits.py, in SpendableProfitsReact`; `src/gui/react_dashboard_stat_card.py, in CounterPanelReact`

The counters panel follows the stat card's entry in the screen table.

Code: `src/gui/main_tabs/header_strip.py, in _counter_panel_class`

A press on a counter line reaches its signal only while the strip makes that line pressable. A press on a privacy dot runs the same flip the Qt dot runs. One function gives every dot its glyph, its mouse-over, its look and its pointing hand.

Code: `src/gui/main_tabs/privacy_dot_surface.py, in dot_view`

The page reads no theme sheet. So the stat card's own look carries the 1-pixel edge, the rounded corner and the padding that Qt paints on a framed panel. The edge and the padding come from the design tokens. The corner comes from the theme's medium rounding, as on the Qt panel.

Code: `src/gui/main_tabs/dashboard_stat_card_surface.py, in frame_style`; `src/gui/main_tabs/header_strip_surface.py, in panel_corner_style`

In the Electron shell, the strip asks with an empty request, and the strip's surface fills it from the fleet the bridge serves. The shell draws the figures the Qt strip draws.

Code: `src/gui/main_tabs/header_strip_surface.py, in live_view_model`

### The Exchanges window in the React build

Under the React build, one web view draws the Exchanges window, from the same data the Qt window draws. A press on a row's arrow reaches the window as one line from the page. The window then draws again, with that row open or closed.

Code: `src/gui/react_venue_tree.py, in VenueTreeReactWindow`; `src/gui/react_venue_tree.py, in toggled_row`

The window takes its size from the drawn table. Its width is the table's width, and its height holds the column headings and ten exchange rows, with a margin on each.

Code: `src/gui/react_venue_tree.py, in fitted_size`; `src/gui/main_tabs/venue_tree_surface.py, in VISIBLE_VENUES`

### The buy confirmation dialog

The broker in the window opens the dialog class that the screen table names. So the React build opens the page, and the Qt build opens the Qt widgets.

Code: `src/gui/buy_confirmation_dialog.py, in dialog_class`

Nothing calls the broker's request method, which is the only sender of the signal that opens the dialog. So the running window has no path to this screen.

Code: `src/gui/buy_confirmation_dialog.py, in _BuyConfirmationBroker`

Python writes every figure the page shows. The page draws the seven detail rows the Qt label shows, and no arithmetic runs in the page.

Code: `src/gui/main_tabs/buy_confirmation_surface.py, in details_text`

A press on the page names a button. Python turns that name into an answer and closes the dialog through the answer method the Qt buttons call. So the page places no order and decides nothing.

Code: `src/gui/react_buy_confirmation.py, in BuyConfirmationReactDialog`

A dialog closed without a press answers no. A request that nobody answers within 60 seconds is refused.

Code: `src/gui/main_tabs/buy_confirmation_surface.py, in TIMEOUT_SEC`

### The bot creation wizard

The React wizard draws in one web view, and its own style sheet paints it. The page carries every script and style sheet it needs, and it fetches nothing over the network.

Code: `src/gui/react_bot_wizard.py, in BotWizardReactDialog`

One set of data from the wizard's surface draws every page. A press comes back to Python as one line from the page, and the dialog answers it with fresh data.

Code: `src/gui/react_bot_wizard.py, in BotWizardReactDialog.answer_call`

The exchange list and the market list arrive with the dialog, so the dialog opens no connection of its own and creates no bot. A finished walk accepts the dialog and hands the window its settings. A cancelled walk rejects it.

Code: `src/gui/react_bot_wizard.py, in BotWizardReactDialog`

The style sheet paints the parts that the page names. The table lists the main parts.

Code: `src/gui/web/bot_wizard.js, in TITLE_PART`

| Part | What the style sheet paints | Code |
| --- | --- | --- |
| The window title | The window's name in the accent colour, over a line | `src/gui/web/bot_wizard.js, in TITLE_PART` |
| The page rail | One pill for each page, and the current page's pill takes the accent | `src/gui/web/bot_wizard.js, in RAIL_STOP_PART` |
| The page title and subtitle | The page heading and its line of help | `src/gui/web/bot_wizard.js, in PAGE_TITLE_PART`; `src/gui/web/bot_wizard.js, in PAGE_SUBTITLE_PART` |
| A field group | A block with a border, and its title in the accent | `src/gui/web/bot_wizard.js, in GROUP_PART` |
| A field row | A label aligned to the right, beside a control that grows | `src/gui/web/bot_wizard.js, in ROW_LABEL_PART`; `src/gui/web/bot_wizard.js, in FIELD_PART` |
| The pair box and the info button | The pair box and the info button, on one line | `src/gui/web/bot_wizard.js, in TARGET_PART`; `src/gui/web/bot_wizard.js, in INFO_BUTTON_PART` |
| The timeframe row | One check box for each timeframe | `src/gui/web/bot_wizard.js, in TIMEFRAME_ROW_PART` |
| The pair list | The list of pairs that the pool page fills | `src/gui/web/bot_wizard.js, in ALT_LIST_PART`; `src/gui/web/bot_wizard.js, in ALT_ROW_PART` |
| The warning box | The message about the call budget that the phantom page raises | `src/gui/web/bot_wizard.js, in WARNING_PART` |
| A walk step | The Next, Back, Cancel and Finish buttons | `src/gui/web/bot_wizard.js, in WALK_STEP_PART` |

The React page draws the four step names as buttons, and it never turns one off. The data carries the four step names and their mouse-overs, and no on or off state for them.

Code: `src/gui/main_tabs/bot_wizard_surface.py, in WALK_STEPS`; `src/gui/main_tabs/bot_wizard_surface.py, in WALK_TOOLTIPS`

The Qt wizard uses Qt's own Back, Next, Finish and Cancel buttons. Qt turns Back off on the first page and shows Finish only on the last page. Both rules follow from the order of the pages, which the surface already holds.

Code: `src/gui/bot_wizard.py, in BotCreationWizard`

The surface does not yet hold the words or the on and off state for the React buttons. The block below holds the proposal.

Code: `src/gui/main_tabs/bot_wizard_surface.py, in WALK_STEPS`

```
PROPOSED

WALK_WORDS = {"back": "< Back", "next": "Next >", "finish": "Finish",
              "cancel": "Cancel"}

walk_live(page) -> {"back": page is not the first, "next": a page follows,
                    "finish": no page follows, "cancel": True}
```

### The venue page

One web view draws the page of one exchange. The page carries its scripts and style sheets inside it and fetches nothing. A press on the page reaches Python as one line. The host then runs the surface that owns the press and sends the page its new data.

Code: `src/gui/react_exchange_tab.py, in ExchangeTabReact.run_action`

The host starts no bot and places no order while it builds or draws. The venue page keeps a place for each bot table and for the news strip. The strip reads its stories through the same connection the Qt strip uses.

Code: `src/gui/react_exchange_tab.py, in ExchangeTabReact`; `src/gui/react_exchange_tab.py, in bind_news_transport`

The data carries its own colours for the Privacy Mode button, the data pool line and the section labels. The style sheet paints the rest. Both bot tables draw the Qt colours. The column heading text is in the accent, over a 2-pixel accent underline, and the Detail and Fire buttons sit on #1a1a28.

Code: `src/gui/react_exchange_tab.py, in ExchangeTabReact`; `src/gui/design_system.py, in SURFACE_2`

A coin with no stored logo draws a coloured disc, from one function that both builds read.

Code: `src/gui/color_alpha.py, in coin_disc_color`

The table heading's background differs between the builds. Qt draws it on #16162a, the theme's card colour, which no design token holds. The style sheet names only colours that the design system holds. The column line differs for the same reason.

Code: `src/gui/theme_engine.py, in ThemeTokens`; `src/gui/design_system.py, in SURFACE_2`
