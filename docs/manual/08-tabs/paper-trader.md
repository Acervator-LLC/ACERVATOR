# Paper Trader Tab (To Be Built)

Now: the tab is built, and the bar names it Paper. It runs paper bots on live prices against a fake budget. It sends no order to any exchange.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab`; `src/gui/paper/paper_react_trading_tab.py, in PaperTradingTabReact`

Real-time, API-fed trades against a fake budget. This tab is designed as the second tier of strategy validation within the platform.

Code: `src/paper/paper_exchange.py, in PaperExchange`; `src/paper/fake_balance.py, in opening_ledger`

The Paper tab is the third step of [the promotion pipeline](promotion-pipeline.md). That page explains how Live, Paper and the Simulator run one body of trading logic. Only the source of the prices and the money differs.

Code: `src/paper/paper_run.py, in tick`

## What the step is

Paper works in real time. The Simulator replays stored candles as fast as the computer allows. Paper reads the live prices as fast as the market sets them.

Code: `src/paper/paper_run.py, in PaperRunner`; `src/simulator/back_test.py, in walk`

The paper budget is not real, and it has no limit. Paper Spendable and Paper Locked each open at the sum of the fleet's Target Balances. No fold is refused for lack of cash, so Paper Spendable can read below zero.

Code: `src/paper/fake_balance.py, in opening_ledger`; `src/paper/paper_run.py, in apply_fold`

One limit holds. While the venue has not settled the cash from a sale, a fold spends at most the cash less that unsettled amount.

Code: `src/paper/paper_run.py, in apply_fold`; `src/trading/scrumming/sizing.py, in spend_less_unsettled_usd`

## Where the tab sits

Paper sits second on the tab bar, after Sim. The bar reads Sim, Paper, Live, Charts, Inspector, Swarm, PoA, Quint, History, Status and Console.

Code: `src/gui/main_tabs/main_window_surface.py, in BAR_TAB_ORDER`

Each build draws its own copy of the tab. The window asks one list of screens for the Qt copy or the React copy. The tab's name is written in one place, and the window reads it there.

Code: `src/gui/variant_surface.py, in surface_class`; `src/gui/paper/paper_trading_tab_surface.py, in HEADING`

The Electron desktop shell's bridge answers the tab's method with Live's tab model, which holds no venue. The shell loads no module that draws the Paper tab.

Code: `src/core/desktop_bridge.py, in build_registry`; `src/gui/paper/paper_trading_tab_surface.py, in view_model`

The window opens at least 1400 pixels wide, or wider where the header strip needs more room. It opens at least 900 pixels tall.

Code: `src/gui/main_window.py, in window_min_w_px`; `src/gui/main_window.py, in WINDOW_MIN_H_PX`

The window hands the tab the exchange connections that are signed in. The tab reads prices through them for a Robinhood bot or a broker bot, and it sends nothing through them.

Code: `src/gui/main_tabs/paper_trader_tab.py, in PaperTraderTabMixin._build_paper_trader_tab`; `src/exchange/public_market.py, in ConnectorMarket`

The window also hands the tab the names of the exchanges that hold an authorized API on this computer, and no other part of Live's settings. +Exchange lists them, as [+Exchange on the Paper tab](#exchange-on-the-paper-tab) says.

Code: `src/gui/main_tabs/paper_trader_tab.py, in PaperTraderTabMixin._authorized_venues`; `src/exchange/api_access.py, in authorized_venues`

If the tab fails to build, the window writes one warning line to its log. The bar then shows no Paper tab. The header strip, Push to Paper and the sector buttons all treat the tab as absent. The Sim tab is different: when it fails to build, it shows a note that names what went wrong.

Code: `src/gui/main_tabs/paper_trader_tab.py, in PaperTraderTabMixin._build_paper_trader_tab`; `src/gui/main_tabs/simulator_tab.py, in BuildFailureNote`

```python
def _build_paper_trader_tab(self) -> None:
    """Insert the Paper tab at ``PAPER_BUILD_INDEX``."""
    try:
        from ..variant_surface import PAPER_TRADER, surface_class

        self._paper_trader_tab = surface_class(PAPER_TRADER)()
        self._paper_trader_tab.set_connector_source(
            lambda: getattr(self, "_exchange_connectors", {}),
            self._schedule_async,
        )
        self._paper_trader_tab.set_authorized_source(self._authorized_venues)
        self._main_tabs.insertTab(
            PAPER_BUILD_INDEX, self._paper_trader_tab, HEADING
        )
    except Exception as exc:  # noqa: BLE001 - a missing tab is not a crash
        logger.warning("Paper tab unavailable: %s", exc)
        self._paper_trader_tab = None
```

## Live's tab over Paper's data

Both builds of the Paper tab draw Live's own widgets and Live's own web modules. Each part reads the Paper Trader's fleet, adapter, ledger and logs, and never Live's. So the Paper tab draws what Live draws, in Live's places, sizes and colours.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab`; `src/gui/paper/paper_react_trading_tab.py, in PaperTradingTabReact`

| Part of the Paper tab | What draws it | Code |
|---|---|---|
| The layers, the exchange tab row and the Get Started card, in the Qt build | Live's layer builder and Live's exchange tab book | `src/gui/main_tabs/trading_tab.py, in make_layer`; `src/gui/main_tab_book.py, in ExchangeTabBook` |
| The page of a sector with no trading layer, in the Qt build | Live's page builder | `src/gui/main_tabs/trading_tab.py, in make_unlayered_page` |
| Each venue page, in the Qt build | Live's venue page, with Paper's tables and readers | `src/gui/paper/paper_exchange_tab.py, in PaperExchangeTab`; `src/gui/widgets/exchange_tab.py, in ExchangeTab` |
| The Scrumming Bots table | Live's table, with three readings changed | `src/gui/paper/paper_bot_status_table.py, in PaperBotStatusTable`; `src/gui/widgets/bot_status_table.py, in BotStatusTable` |
| The Extractor Bots table | Live's table | `src/gui/paper/paper_extractor_bot_table.py, in PaperExtractorBotTable`; `src/gui/widgets/extractor_bot_table.py, in ExtractorBotTable` |
| The Indicator Voting Panel, in the Qt build | Live's panel, with Live's sends cut | `src/gui/paper/paper_indicator_panel.py, in PaperIndicatorVotingPanel`; `src/gui/indicator_panel.py, in IndicatorVotingPanel` |
| The Trading Gate Activity pane, in the Qt build | Live's pane, with one more call that takes a fill's own time | `src/gui/paper/paper_status_log.py, in PaperStatusLog`; `src/gui/widgets/status_log.py, in StatusLog` |
| The whole tab, in the React build | Live's page modules, the tab's frame among them | `src/gui/react_trading_tab.py, in CHILD_MODULES`; `src/gui/react_trading_tab.py, in PANEL_MODULE` |
| The tab's model, in the React build | Live's tab model, over Paper's venues | `src/gui/paper/paper_trading_tab_surface.py, in build_view_model`; `src/gui/main_tabs/trading_tab_surface.py, in build_view_model` |
| Each venue's models, in the React build | Live's venue, table and news models | `src/gui/paper/paper_react_trading_tab.py, in PaperVenue` |
| The Bot Settings window and its tabs | Live's Bot Settings window | `src/gui/paper/paper_bot_detail.py, in PaperBotDetailDialog`; `src/gui/paper/paper_react_bot_detail.py, in dialog_class`; `src/gui/bot_live_settings.py, in BotLiveSettingsDialog` |
| The exchange chooser | The Simulator's chooser | `src/gui/paper/paper_exchange_choice.py, in PaperExchangeChoiceDialog`; `src/gui/simulator/sim_exchange_choice.py, in SimExchangeChoiceDialog` |
| The paper fleet | The Simulator's fleet, with one fleet and no run mode | `src/paper/fleet_source.py, in PaperFleetSource`; `src/simulator/fleet_source.py, in FleetSource` |
| The paper bot manager | The Simulator's bot manager | `src/paper/paper_bot_manager.py, in PaperBotManager`; `src/simulator/sim_bot_manager.py, in SimBotManager` |

### What the tab draws

Both builds draw Live's four dividers at Live's sizes, and the vertical bar starts where Live's starts. On top, the venue pages sit beside the Indicator Voting Panel. Below, the Trading Gate Activity sits beside the API Interaction Log. Each part carries Live's title.

Code: `src/gui/main_tabs/trading_tab_surface.py, in LIVE_TOP_SPLITTER_SIZES_PX`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._build`

The window hands the Paper tab the main tabs' edges, as it hands them to Live. The venue tabs take the main tabs' places, and each list's columns and the command bar line up with the main tabs. In the Qt build, the Paper tab's vertical bar moves onto the edge of Live's bar each time the tab shows.

Code: `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._send_tab_edges`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab.show_tab_edges`; `src/gui/react_trading_tab.py, in TabEdgeMixin.show_tab_edges`

| Part of a venue page | What it does | Code |
|---|---|---|
| News line | Live's news line, from the same public news feeds. | `src/gui/crypto_news_ticker.py, in CryptoNewsTicker`; `src/gui/main_tabs/crypto_news_ticker_surface.py, in view_model` |
| Data pool line | Live's line, read from the Paper Trader's own adapter: its ticker and candle slots, their ages and the share of reads the slots answered. Live's data pool is not read. | `src/paper/paper_exchange.py, in PaperExchange.pull_rate_summary`; `src/gui/main_tabs/exchange_tab_surface.py, in pull_rate_text` |
| DATA POOL STOPPED line | Shows when Paper made no call to the venue in the last minute and its newest reading is over 60 seconds old. | `src/paper/paper_exchange.py, in PaperExchange.calls_per_minute`; `src/gui/main_tabs/exchange_tab_surface.py, in pool_stopped_words` |
| API ACCESS REQUIRED line | Stays hidden. Paper holds no key of its own. | `src/gui/main_tabs/exchange_tab_surface.py, in access_wait_words` |
| +Exchange | Live's button, in Live's place and colour. A press offers the authorized exchanges of the active sector that Paper does not show yet, as [+Exchange](#exchange-on-the-paper-tab) says. | `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._add_exchange` |
| +Bot | Live's button, in Live's place and colour. A press opens [the Bot Creation Wizard](#the-bot-creation-wizard). | `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._create_bot` |
| +Fleet | Live's button, in Live's place and colour. A press opens Live's fleet menu over the paper fleet, with Load Live Fleet, as [+Fleet](#fleet-on-the-paper-tab) says. | `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._create_fleet` |
| Start Run | The one button Live lacks. It sits under +Bot and beside +Fleet, in the add buttons' colour, and reads Stop Run while a run is up. | `src/gui/paper/paper_exchange_tab.py, in PaperExchangeTab._add_seats`; `src/gui/paper/paper_trading_tab_surface.py, in run_seat` |
| Reset | A second button Live lacks. It sits left of +Exchange, in the add buttons' colour and size. A press clears the paper fleet, as [Reset](#reset) says. | `src/gui/paper/paper_exchange_tab.py, in PaperExchangeTab._add_seats`; `src/gui/paper/paper_trading_tab_surface.py, in reset_seat` |
| Scrumming Bots and Extractor Bots tables | One row for each paper bot on the venue. In the Qt build, each table stays hidden until it has a row. | `src/gui/widgets/exchange_tab.py, in ExchangeTab.update_bots` |
| Command bar | Start, Pause, Stop, Restart and Delete, as [the command bar](#the-command-bar) says. | `src/gui/main_tabs/exchange_tab_surface.py, in COMMAND_BUTTONS` |

Live's bots trade under Live's bot manager from the moment Start is pressed. Paper's runner and its paper ledger open together at Start Run, over the fleet held at that moment, so Start Run is the one control Live lacks.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._toggle_run`; `src/paper/paper_run.py, in start`

Now: Reset is a second control Live lacks. It clears the paper fleet, as [Reset](#reset) says.

Code: `src/gui/paper/paper_exchange_tab.py, in PaperExchangeTab._add_seats`; `src/gui/web/exchange_tab.js, in resetButton`

Privacy Mode is the window's one button under the Market Sector square. It shows with Paper in front, as it does with Live, and a press redraws the Paper tab's figures and dots.

Code: `src/gui/main_tabs/privacy_slot.py, in PRIVACY_SLOT_TABS`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab.refresh_privacy_widgets`

The panel draws its header, bars, pillars and figures as [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab) does, in both builds. Every bar takes its colour from one colour scale.

Code: `src/gui/paper/paper_indicator_panel.py, in PaperIndicatorVotingPanel`; `src/gui/indicator_panel.py, in IndicatorVotingPanel`

| Part of the panel | What it does | Code |
|---|---|---|
| Title, Bot selector and its privacy dot, rate strip | As on Live's panel. The Bot: label's text is 10 pixels in size. The selector shows its words on one line at 10 pixels, or at 9 pixels where they need the room. | `src/gui/main_tabs/indicator_panel_surface.py, in BOT_LABEL_STYLE_SHEET`; `src/gui/widgets/header_parts.py, in WrappedComboBox._refit` |
| Header layout | The privacy dot, the Bot: label and the selector sit under the Market Sector square only while the square lies wholly over the header, as on Live's panel. Otherwise the header shares its width out evenly. | `src/gui/main_tabs/indicator_panel_surface.py, in header_spans` |
| Votes | Draws the votes of the selected bot's newest Paper check, as Live's panel draws a bot's newest tick. | `src/gui/paper/paper_trading_tab_surface.py, in votes_for`; `src/gui/main_tabs/indicator_panel_surface.py, in timeframe_votes` |
| Votes, before a check | Names why no vote shows: no bot selected, the bot not running, a bot error, or the reason the run refused the bot's last check. With none of those, it names no price yet, or too few candles. | `src/gui/paper/paper_trading_tab_surface.py, in ivp_feed` |
| Timing row | Names the phase in the strategy's terms, as Live's does, with one bar filled to its printed percent. It reads the state that the selected bot's newest Paper check acted on. Its trade now words and its phase follow the zone count of that check, as the header and the Fire button do. | `src/gui/paper/paper_trading_tab_surface.py, in zone_state_for`; `src/trading/zone_phase.py, in bot_count` |
| Timing row, after each check | Redraws with the bot rows after each Paper check, so it follows the run with no press on a bot, in both builds. | `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._redraw_stats`; `src/gui/paper/paper_react_trading_tab.py, in PaperTradingTabReact._redraw_stats` |
| Timing row, its distances | Measures from the bot's previous Paper trade. A Paper check sets no Minimum Opposing Trade Distance, so MOTD + BBEx turns green once the Scrumming Interval passes. A touch of the band, the forming candle's wick included, fires or holds as on Live. | `src/simulator/back_test.py, in tape_meter` |
| Both indicator tables, both confidence bar graphs, the timeframe lock line, the staleness banner | As on Live's panel. | `src/gui/indicator_panel.py, in IndicatorVotingPanel` |

A refused check also writes one line on the Trading Gate Activity. It writes that line again only when the bot's reason changes.

Code: `src/paper/paper_run.py, in PaperRunner.work`; `src/paper/paper_run.py, in REFUSAL_LINE_FORMAT`

### The Get Started card

The exchange tab row holds no button, as on Live. Until a sector holds a paper venue, its layer shows Live's Get Started card: its heading, its Add Exchange button and its hint. The button runs +Exchange.

Code: `src/gui/main_tabs/trading_tab.py, in make_layer`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._add_exchange`

### What the React page asks

The React page loads Live's own page modules, and draws what the program sends it. The program builds one set of figures for the tab, the Trading Gate Activity, the panel, and each venue's page, two tables and news line. Each press on the page is written to a console line that only the program reads, and the program answers it from the Paper tab's own models.

Code: `src/gui/paper/paper_react_trading_tab.py, in PaperTradingTabReact.run_action`; `src/gui/paper/paper_react_trading_tab.py, in ACTION_PREFIX`

The React page carries Live's two style sheets, `trading_tab.css` and `exchange_tab.css`.

Code: `src/gui/react_trading_tab.py, in STYLE_ASSETS`; `src/gui/react_history_panel.py, in page_html`

### What Paper leaves out

The Paper tab holds no live bot manager and no event bus. Its venue page, its panel and its logs send nothing to Live: no signal check, no bot selector event, no stored TA reading and no made-up reading. The watchdog and the API Interaction Log are the tab's own.

Code: `src/gui/paper/paper_exchange_tab.py, in PaperExchangeTab._report_signal`; `src/gui/paper/paper_indicator_panel.py, in PaperIndicatorVotingPanel`

The data pool read behind Live's price is cut too. So are the demo readings that Live's panel makes up from a random walk. No part of the Paper tab loads a live bot, Live's bot manager, a credential reader or the ccxt exchange library. The venues' shared market reader makes the ccxt reads.

Code: `src/gui/paper/paper_bot_status_table.py, in PaperBotStatusTable._display_price`; `src/gui/indicator_panel.py, in _DemoWalk`; `src/exchange/public_market.py, in CcxtMarket`

The Simulator's run modes, its row of ways in, its replay view, its Stone Tablets, its Portfolio Battery and its darker colours are not copied.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab`

A row's Fire button asks the paper fleet to fire. The fleet answers every such ask with a refusal, and the refusal lands on the Trading Gate Activity.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._on_bot_fire`; `src/paper/fleet_source.py, in PaperFleetSource.__getattr__`

## The paper fleet

### Load Live Fleet

Load Live Fleet sits on the +Fleet menu, beside Create, in both builds. It copies the saved live fleet into the paper fleet.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._load_live_fleet`; `src/gui/paper/paper_react_trading_tab.py, in PaperTradingTabReact._load_live_fleet`

A press looks for the saved fleet file on this computer, the file Live saves. Where no file lies there, a file picker asks where one is. Cancel writes one line that names the path looked at, and copies nothing.

Code: `src/core/log_paths.py, in resolve_fleet_path`; `src/gui/paper/paper_trading_tab_surface.py, in LOAD_NONE_CHOSEN_FORMAT`

Each bot record in the file is copied whole, every field of it, under its own bot id. A paper record with the same id is replaced, and every other paper record stays. A record that names no market is refused with that cause. When the file is sealed and this session holds no key for it, the whole file is refused with the sealed note.

Code: `src/paper/fleet_source.py, in PaperFleetSource.load_live_fleet`; `src/paper/fleet_source.py, in LOAD_NO_MARKET_CAUSE`

Now: a load that copies a bot first clears the paper fleet, with the same clear that [Reset](#reset) uses. So the paper fleet then holds the copied bots alone, and a second load leaves one copy of each bot. A load that copies no bot, a sealed file for one, leaves the paper fleet as it was.

Code: `src/paper/fleet_source.py, in PaperFleetSource.load_live_fleet`; `src/paper/fleet_source.py, in PaperFleetSource.clear`

The press reads the file through the one reader of the state file, and writes nothing to it.

Code: `src/core/state_manager.py, in load_state_file`

Then the paper fleet file is saved, a venue page appears for each venue the copied bots name, and each table draws one row for each copied bot. One line names the file read, each bot copied and each bot refused with its cause. The same line goes to the log.

Code: `src/gui/paper/paper_trading_tab_surface.py, in load_live_fleet_line`; `src/gui/paper/paper_trading_tab_surface.py, in LOAD_LINE_FORMAT`

The line also counts the paper bots the load cleared. A load that copies no bot says that the paper fleet is unchanged.

Code: `src/gui/paper/paper_trading_tab_surface.py, in LOAD_LINE_FORMAT`; `src/gui/paper/paper_trading_tab_surface.py, in LOAD_KEPT_FORMAT`

### A second press of Load Live Fleet

A load that copies a bot while a paper run is up ends the run first, as Reset does.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._load_live_fleet`; `src/gui/paper/paper_react_trading_tab.py, in PaperTradingTabReact._load_live_fleet`

A press while the last load still reads its venues writes one line and loads nothing. So does a press while a run that a Reset or a load ended is still ending. So a second press never starts a second load.

Code: `src/gui/paper/paper_trading_tab_surface.py, in load_refusal`; `src/gui/paper/paper_trading_tab_surface.py, in LOAD_READING_TEXT`

### +Fleet on the Paper tab

The +Fleet menu is Live's fleet menu over the paper fleet. It holds Base Currency, Target Balance, Hedging, Preset, the "Show targeted assets" box and the matrix, in Live's order. Its matrix leaves out each asset a paper Scrumming bot already trades.

Code: `src/gui/main_tabs/fleet_menu_surface.py, in FleetMenuModel`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._create_fleet`

Create takes the checked markets one at a time, through the menu's own refusals. Each market that passes becomes one idle paper bot. A refused market is named and skipped. Paper reads no venue for the batch, so no pre-flight check runs.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._make_fleet`; `src/gui/main_tabs/fleet_menu_surface.py, in FleetMenuModel.market_refusal`

The menu draws Load Live Fleet only where its model offers it, and only the Paper tab's model does. The Presets are the ones Live saves, read and never written.

Code: `src/gui/main_tabs/fleet_menu_surface.py, in EXTRA_PARAM`; `src/trading/bot_presets.py, in PresetStore`

### Reset

Reset sits left of +Exchange on each paper venue page, in both builds. It takes the size and the colour of +Exchange, +Bot, +Fleet and Start Run. Live's venue page has no Reset.

Code: `src/gui/paper/paper_exchange_tab.py, in PaperExchangeTab._add_seats`; `src/gui/web/exchange_tab.js, in resetButton`

The news line ends at Reset. The data pool line keeps its width, and runs under the empty place below Reset.

Code: `src/gui/widgets/exchange_tab.py, in ExchangeTab._place_add_buttons`; `src/gui/main_tabs/exchange_tab_surface.py, in venue_layout`

A press asks first, in a Yes and No box that names the count of paper bots and their venues. No writes one line and clears nothing. With no paper bot and no venue, a press writes one line and asks nothing.

Code: `src/gui/paper/paper_trading_tab_surface.py, in reset_question`; `src/gui/paper/paper_trading_tab_surface.py, in RESET_NOTHING_TEXT`

Yes clears every paper bot, every wire, every wire record and every venue the paper fleet holds. Then the paper fleet file is saved, and the tab shows the Get Started card, as it does with no paper fleet. No order reaches an exchange.

Code: `src/paper/fleet_source.py, in PaperFleetSource.clear`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._reset_fleet`; `src/gui/paper/paper_react_trading_tab.py, in PaperTradingTabReact._clear_fleet`

A paper run that is up ends first, at the check it reached. Its last figures, bot figures and wires do not come back to the paper fleet.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._drop_run`; `src/gui/paper/paper_react_trading_tab.py, in PaperTradingTabReact._drop_run`

One line names each paper bot cleared and its venues. It goes to the Trading Gate Activity and to the program's log.

Code: `src/gui/paper/paper_trading_tab_surface.py, in reset_line`; `src/gui/paper/paper_trading_tab_surface.py, in RESET_LINE_FORMAT`

### One running paper bot per coin on each exchange

A coin runs at most one paper bot on one exchange, by Live's rule on [the Live page](../06-trading-tab.md#one-running-bot-per-coin-on-each-exchange). The same market on another exchange can run a paper bot of its own.

Code: `src/paper/fleet_source.py, in PaperFleetSource.held_line`; `src/trading/coin_holder.py, in running_holder`

+ New Bot's Finish, +Fleet's Create and Push to Paper make no paper bot on a coin that a running paper bot holds on that exchange. A push that names such a coin is refused whole. +Fleet names the refused market, skips it and makes the rest.

Code: `src/paper/fleet_source.py, in PaperFleetSource.create`; `src/paper/fleet_source.py, in PaperFleetSource.push_candidate`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._make_fleet`

Start, Restart and their SHIFT forms start no paper bot on such a coin. The refused bot keeps its state, and SHIFT starts every other bot.

Code: `src/paper/paper_bot_manager.py, in PaperBotManager.start`; `src/paper/paper_bot_manager.py, in PaperBotManager.restart`

Load Live Fleet asks the same question for each bot it copies. It clears the paper fleet and copies every bot idle first, so no paper bot runs when it asks.

Code: `src/paper/fleet_source.py, in PaperFleetSource.load_live_fleet`

Each refusal writes one line in the log, and one pop-up over the tab lists every refusal of the press.

Code: `src/paper/fleet_source.py, in PaperFleetSource.note_held`; `src/gui/widgets/coin_held_box.py, in CoinHeldBox`

### The paper fleet file

The paper fleet file holds the paper records in the same shape as the live fleet file. Its name is `paper_fleet.json`, in the paper folder that [Where the log lives](#where-the-log-lives) names.

Code: `src/paper/paper_paths.py, in PAPER_FLEET_NAME`; `src/paper/fleet_source.py, in PaperFleetSource.save`

The tab starts empty. It shows only the records this file holds, so with no paper fleet there is no venue, no row and no figure. At each launch, the tab reads the file once and draws its rows from it. Every change to the fleet saves the file.

Code: `src/paper/fleet_source.py, in PaperFleetSource`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab.__init__`

Each save writes the time, the number of bots, the bots, the Smart Wires and the wire records.

Code: `src/paper/fleet_source.py, in PaperFleetSource.save`

### The wires in the paper fleet file

The paper fleet file keeps its Smart Wires and their wire records under the same two names that the live fleet file uses. The Paper tab holds one fleet and no run mode. So both names sit at the top level of the file, where the Simulator keeps them inside each mode.

Code: `src/paper/fleet_source.py, in WIRES_KEY`; `src/paper/fleet_source.py, in WIRE_LEDGERS_KEY`

A run's wires are built from those records. After the run, the fleet takes the wires back for the next save. So a paper wire stays across a restart, as a live wire does.

Code: `src/paper/fleet_source.py, in PaperFleetSource.wire_manager`; `src/paper/fleet_source.py, in PaperFleetSource.hold_wire_manager`

When a run ends, the tab saves the file with what each wire carried during the run. So that record is on disk before the tab closes.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._take_paper_run`

A file that holds neither name reads as a fleet with no wire. Deleting a paper bot drops its wire record and every wire that names it, as the live fleet file does. So no wire points at a bot that the fleet does not hold.

Code: `src/paper/fleet_source.py, in PaperFleetSource.remove`

### A loaded bot reads IDLE

Load Live Fleet sets each copied record to idle, whatever the live file saved. A record loaded from the paper fleet file reads idle too. Live and the Simulator restore their bots the same way.

Code: `src/paper/fleet_source.py, in loaded_idle`

The Scrumming Bots table has no Bot ID column. A row's state shows as the colour of its Symbol cell, and as the State: line of that cell's mouse-over. The Extractor Bots table keeps its own Bot ID column.

Code: `src/gui/main_tabs/bot_status_table_surface.py, in COLUMN_LABELS`; `src/gui/paper/paper_extractor_bot_table.py, in PaperExtractorBotTable`

### The command bar

The command bar moves a paper record's state. It connects to no exchange. Each press writes Live's line on the Trading Gate Activity and plays Live's sound.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._on_bot_command`; `src/paper/paper_bot_manager.py, in PaperBotManager`

| Button | What it does | Code |
|---|---|---|
| Start | Moves the record to running and writes Live's RUNNING line. A record already running keeps its state. | `src/paper/paper_bot_manager.py, in PaperBotManager.start` |
| Pause | Moves the record to paused. | `src/paper/paper_bot_manager.py, in PaperBotManager.pause` |
| Stop | Moves the record to stopped. | `src/paper/paper_bot_manager.py, in PaperBotManager.stop` |
| Restart | Moves the record to stopped, then to running. | `src/paper/paper_bot_manager.py, in PaperBotManager.restart` |
| Delete | Asks Yes or No, as Live's Delete box does. Yes drops the record from the paper fleet. | `src/paper/paper_bot_manager.py, in PaperBotManager.unregister` |
| SHIFT and a button | Start, Stop and Restart act on every paper bot, on every exchange and class. Pause acts on every running one. Delete has no SHIFT form. Each button's mouse-over says which bots its SHIFT form takes. | `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._global_bot_cmd`; `src/trading/container/config.py, in PAPER_FLEET_STATES`; `src/trading/container/config.py, in fleet_takes`; `src/gui/main_tabs/exchange_tab_surface.py, in PAPER_COMMAND_TOOLTIPS` |
| Detail, on a row | Opens the Bot Settings window over the record: seven tabs for a Scrumming bot, three for an Extractor. | `src/gui/paper/paper_bot_detail.py, in PaperBotDetailDialog._setup_ui` |

### A paper bot's settings reach its record

The Bot Settings window draws every field that a live bot's window draws. Apply Changes writes each changed field into the bot's own record, and the paper fleet file keeps it.

Code: `src/paper/fleet_source.py, in PaperFleetSource.set_config_field`

You can make a variant of a bot in two ways. You can change the settings of an imported bot. Or you can make a bot with the Bot Creation Wizard, on a pair that no live bot trades.

Code: `src/paper/fleet_source.py, in PaperFleetSource.create`

The write takes every field of the bot settings. It also takes three fields that the record keeps outside them: the Phantom Bots switch, the phantom timeframes and the lock count. Any other field is refused.

Code: `src/paper/fleet_source.py, in RECORD_FIELDS`; `src/paper/fleet_source.py, in CONFIG_FIELD_NAMES`

A window opened with no way to write refuses every change. It says so on the line where it reports an applied change.

Code: `src/paper/paper_bot_view.py, in PaperBotView.set_config_field`; `src/gui/paper/paper_bot_live_settings_surface.py, in CHANGE_APPLIED_FORMAT`

### A stored figure no box can hold draws a dash

The Bot Settings tab and the creation wizard check each stored dollar figure before a box shows it. The check refuses six kinds of figure. It refuses a stored true or false flag, a number written as text, and a value that is not a number. It also refuses an endless number, a whole number too large to convert, and a figure outside the box's own range.

Code: `src/trading/container/config.py, in as_box_figure`

A refused figure leaves the box at the bottom of its range. The box draws the dash that the indicator panel draws for a cell it cannot read. The log names the field. The dash clears the first time you move the box. It never reads as zero.

Code: `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._show_admitted_figure`

The Paper Settings tab uses Live's own two box readers. So Target Balance and Hedge Balance show what Live's boxes show, and each of the six kinds still builds the tab.

Code: `src/gui/paper/paper_settings_tab.py, in PaperSettingsTabMixin`

The two rows that show the target in A15 and A14 refuse the first five kinds. A finite target outside the box's range of $1 to $1,000,000 still shows in those two rows as money.

Code: `src/gui/paper/paper_settings_tab.py, in PaperSettingsTabMixin._refresh_target_denom_rows`; `src/trading/container/config.py, in as_finite_float`

The wizard's Trading Parameters page shows the stored default target through the same check. Finish stays grey while that dash shows, so no paper bot is made on a target nobody chose.

Code: `src/gui/paper/paper_bot_wizard.py, in PaperTradingParamsPage.isComplete`

Apply writes nothing for a refused box. Only a box you moved reaches the write.

Code: `src/paper/paper_bot_view.py, in PaperBotView.set_config_field`

The React build reads the same figures. Its wizard loads Live's own wizard page. Its Bot Settings window loads Live's own settings page, over Live's settings model with Paper's readings. So the page draws the dash inside the box, as the Qt build does.

Code: `src/gui/paper/paper_react_bot_wizard.py, in PaperBotWizardReactDialog`; `src/gui/paper/paper_live_settings_tab_surface.py, in PaperLiveSettingsTabModel`

### The Bot Creation Wizard

A press on a venue page's + New Bot button opens the Paper Trader's Bot Creation Wizard, in both builds. The Qt tab opens it at once. The React tab opens it a moment later, because a web page opened inside another page's press never finishes loading.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._create_bot`; `src/gui/paper/paper_react_trading_tab.py, in PaperTradingTabReact._create_bot`

One entry in the list of screens names both builds of the wizard. The Qt build opens a window of five pages. The React build opens Live's own wizard page with the same pages.

Code: `src/gui/variant_surface.py, in register`; `src/gui/paper/paper_bot_wizard.py, in PaperBotCreationWizard`; `src/gui/paper/paper_react_bot_wizard.py, in PaperBotWizardReactDialog`

The wizard lists the venues that have a page on the tab, the venue whose + New Bot you pressed first. The asset page lists each venue's own products, read from that venue and sorted by name.

Code: `src/gui/main_tabs/bot_wizard_surface.py, in asked_venue_first`; `src/gui/paper/paper_bot_wizard_surface.py, in venue_markets`

The asset page asks in Live's grids, in both builds: Exchange, Sector, Sub-sector, Base Currency and Target Asset. Each grid pages as the Exchange Status grid does. The Exchange grid holds the venues that have a page on the tab, because each of those is a venue the tab reads. The Sector grid opens on the class active in the square. For another class, the page lists no market, because the tab reads its venues for the active class alone. See [Live's page](../06-trading-tab.md#select-asset-pair-page).

Code: `src/gui/paper/paper_bot_wizard.py, in PaperAssetSelectionPage`; `src/gui/pick_grid.py, in PickGridsMixin`

For a sector with groups, the Sub-sector grid offers the groups of the sector active in the square, and it opens on the group pressed there, in both builds.

Code: `src/gui/paper/paper_bot_wizard_surface.py, in view_model`

The mode page offers the variants of the class active in the square, as Live's does, and lists them under the Scrumming row. Finish refuses a market whose variant its class does not offer, and names why. See [Live's Trading Mode page](../06-trading-tab.md#trading-mode-page).

Code: `src/gui/paper/paper_bot_wizard.py, in PaperModeSelectionPage`; `src/gui/paper/paper_bot_wizard.py, in PaperAssetSelectionPage.target_reason`

A product shows its last price where its venue gives one, and no volume. The price is in the pair's own quote currency: two decimal places at one unit or more, else up to eight with trailing zeros cut. A product the venue priced at nothing shows no price.

Code: `src/gui/paper/paper_bot_wizard_surface.py, in price_label`

Finish on an Extractor is refused unless exactly one Scrumming bot in the paper fleet holds its base currency on that venue. A box and one line name why.

Code: `src/gui/paper/paper_bot_wizard_surface.py, in extractor_parent_refusal`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._create_bot`

### The record a wizard bot gets

Finish hands the wizard's settings to the paper fleet. The new record takes the shape of a live record, and its state is idle. A mark on it says the wizard made it, and that it is not a copy.

Code: `src/paper/fleet_source.py, in PaperFleetSource.create`; `src/paper/fleet_source.py, in wizard_record`

A made bot works as a copied bot does, and the command bar starts and stops it the same way. So the wizard is a way into the paper fleet, beside +Fleet and Load Live Fleet.

Code: `src/paper/fleet_source.py, in PaperFleetSource.create`; `src/paper/paper_bot_manager.py, in PaperBotManager`

### Phantom and Hedge Balance figures in the paper wizard

The Phantom Bots page opens its tick box, its timeframe and its lock length on Paper's own Phantom Bots set. The Phantom Bots page under the Paper section of the Settings window sets it. The first time the set is read, it takes Live's three values, once, and keeps them in Paper's own file. After that, a change on Live's page leaves Paper's set as it is. With nothing stored for Live either, the box opens ticked, the timeframe is 1d and the lock opens at 2 candles.

Code: `src/gui/paper/paper_bot_wizard.py, in PaperPhantomConfigPage`; `src/gui/paper/paper_bot_wizard_surface.py, in stored_defaults`; `src/paper/paper_options.py, in phantom_defaults`

The record keeps the wizard's Candles to lock beside the two phantom settings, and never below 1, as a live bot does. The Phantom Bots tab of the Bot Settings window reads it. A record with no such figure shows the default of 2.

Code: `src/paper/fleet_source.py, in wizard_record`; `src/gui/paper/paper_phantom_bots_tab.py, in PaperPhantomBotsTabMixin`

The Hedge Balance box opens at $200, the bot's own default, which the Live, Simulator and Electron wizards also read. The despawn box reads the one whole-days rule, which the Paper Fold Tranches tab reads as well.

Code: `src/trading/container/config.py, in BotConfig`; `src/trading/container/config.py, in whole_despawn_days`

## Push to Paper

On the Market Inspector, a Push to Paper button sits beside Push to Sim. It shows on an open Opposing Trades entry and in the topology preview. One press makes one paper Scrumming bot for each market the proposal names, and adds the Smart Wires between them.

Code: `src/gui/main_window.py, in MainWindow._push_candidate_to_paper`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab.push_to_paper`

### The venue and timeframe a pushed bot takes

Paper has no run mode, and a push adds none. A pushed bot is idle, like a bot the wizard makes. Start Run then works it against its venue's own prices. Paper reads the venue live, so a push needs no Stone Tablet.

Code: `src/paper/fleet_source.py, in PaperFleetSource.push_candidate`

A proposal carries the venue that the Market Inspector's Refresh scanned, and every pushed bot takes that venue. A proposal that names no venue is refused whole, and no venue is read.

Code: `src/trading/ata_spm.py, in candidate_venue`; `src/paper/fleet_source.py, in PUSH_NO_VENUE_TEXT`

A pushed bot takes the default timeframe of the bot settings. A pushed market keeps the quote currency its symbol names. A symbol that names no pair makes no bot, and a market named twice makes one bot.

Code: `src/paper/fleet_source.py, in PUSHED_TIMEFRAME_DEFAULT`; `src/paper/fleet_source.py, in push_configs`

### The Target Balance a pushed bot takes

A proposal that names no dollar figure, or names zero, takes the $200 that the Bot Wizard offers. Push to Paper and Push to Sim read this one rule. Any other figure that cannot trade refuses the whole push. That covers a true or false flag, an endless number and a value that is not a number. It also covers a negative figure, and a value that reads as no number.

Code: `src/trading/container/config.py, in pushed_target_usd`

### The wires a push carries

Each wire goes on the paper fleet's own wire list, between the bots the push made. The fleet keeps the wires, so the next save writes them to the paper fleet file.

Code: `src/paper/fleet_source.py, in register_pushed_wires`; `src/paper/fleet_source.py, in PaperFleetSource.hold_wire_manager`

A wire that cannot be delivered refuses the whole push, and the push makes nothing. A wire the push cannot read counts as naming no market. Five faults refuse a wire. An end names no market, both ends name one market, or an end names a market the push did not make. One pair is named twice, or a share sits outside the range a wire takes.

Code: `src/paper/fleet_source.py, in undeliverable_wires`

A pair holds one share, so the count of wires the push reports is the count the fleet holds.

Code: `src/paper/fleet_source.py, in register_pushed_wires`

A pushed bot is a paper record and nothing else. No live bot is made and no order is placed. The live engine and the live logs see nothing of it, and a pushed wire never reaches the live wire list.

Code: `src/paper/fleet_source.py, in PaperFleetSource.push_candidate`

### The lines a push writes

A push that lands writes one line that names the bots it made. When the proposal carried wires, it writes one more line that names them. A refusal writes its own line, and nothing else changes.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab.push_to_paper`

A press that finds no Paper tab is refused by the window. Its line reads: "Push to Paper refused: the Paper tab did not build, so no paper bot was spawned."

Code: `src/gui/paper/paper_trading_tab_surface.py, in PUSH_NO_PAPER_TAB_TEXT`

## The exchange adapter

The tab holds one paper exchange adapter, and it is the tab's only path to market data. Each read names the paper bot's own venue and goes to that venue. The adapter answers no write.

Code: `src/paper/paper_exchange.py, in PaperExchange`

Each venue has one reader of its public market data:

Code: `src/exchange/public_market.py, in public_market`

| Venue | How it reads | Code |
|---|---|---|
| Coinbase | Through its public Advanced Trade market reads, which need no key and no signature. | `src/exchange/public_market.py, in CoinbaseMarket` |
| Each other venue of the ccxt exchange library | Through a ccxt connection of its own that holds no key. | `src/exchange/public_market.py, in CcxtMarket` |
| Robinhood and each broker | Through the connection the window holds signed in for that venue. With none signed in, the read is refused and the refusal says so. | `src/exchange/public_market.py, in ConnectorMarket` |
| A venue no reader serves | Refuses every read. No other venue answers for it. | `src/exchange/public_market.py, in UnreadMarket` |

Paper never signs in a venue itself, so it opens no second session beside Live's. Each reader names how it reads, and the adapter answers that name for each venue.

Code: `src/exchange/public_market.py, in PUBLIC_ROUTE`; `src/paper/paper_exchange.py, in PaperExchange.route`

### What the adapter answers

The adapter answers ten reads. Four bring market data: the venue's products, prices, one market's ticker, and candles. Six serve the adapter itself: the connections it reads through, how it reads each venue, whether the venue publishes candles, its count of calls, its calls in the last minute, and its slot summary.

Code: `src/paper/paper_exchange.py, in READ_NAMES`

| Read | What it answers | Code |
|---|---|---|
| Products | The products the venue trades. On Coinbase, a product counts while it is online and trading is not turned off, the rule the Market Inspector uses. On a ccxt venue, each spot market it still lists. | `src/exchange/market_inspector_fetcher.py, in _product_trades`; `src/paper/paper_exchange.py, in PaperExchange.products` |
| Prices | The prices of the named markets, one ask for each venue. Coinbase answers with its product list. A ccxt venue answers one read of many tickers. A connection answers one ticker read for each market. | `src/paper/paper_exchange.py, in PaperExchange.prices` |
| Ticker | The last trade's price, with the book's best bid and best ask from the same answer. The last price is empty when the venue reports no trade. | `src/paper/paper_exchange.py, in PaperExchange.ticker` |
| Candles on Coinbase | The nine candle sizes that Coinbase documents, 4h among them, and at most 350 candles a call. A size outside the nine goes to Coinbase as written. Coinbase refuses it, and the refusal lands on the API Interaction Log as an error. | `src/exchange/timeframes.py, in VENUE_CANDLE_WORDS`; `src/exchange/public_market.py, in MAX_CANDLES` |
| Candles on a ccxt venue | The candle sizes ccxt lists for the venue, and at most the candles ccxt lists for one read. A larger ask reads in pages, newest page first. | `src/exchange/public_market.py, in CcxtMarket` |
| Candles from a venue with no candle read | Nothing is asked. The bot's check is refused with that reason, and no other venue's candles stand in. | `src/paper/paper_run.py, in refusal_for` |
| Candles for a Robinhood bot | The candles of Robinhood's minute record, through the signed-in connection, as [Robinhood's candles](../06-trading-tab.md#robinhoods-candles) explains. | `src/exchange/robinhood_connector.py, in RobinhoodCryptoConnector.get_ohlcv` |

Every candle read answers rows of time, open, high, low, close and volume, oldest first.

Code: `src/paper/paper_exchange.py, in PaperExchange.candles`

### The weekly rollup

A venue may offer no weekly candle, as Coinbase does. Then a 1w ask reads daily candles instead, in pages of at most the venue's candle limit, newest page first. It reads until it holds seven days for each week asked. A 100-week window on Coinbase needs 700 daily candles, which is two calls.

Code: `src/paper/paper_exchange.py, in weekly_rows`; `src/exchange/market_inspector_fetcher.py, in weekly_from_daily`

The daily candles then join into weeks, through the same rollup that every built-up Stone Tablet timeframe uses. Every week starts on Monday at 00:00 UTC, as the Market Inspector's weeks do.

Code: `src/paper/paper_exchange.py, in weekly_rows`

```python
def weekly_rows(daily: Sequence[Sequence[float]]) -> list[list[float]]:
    """One weekly row per calendar week of ``daily`` through ``_rollup``, each
    bucket starting on Monday 00:00 UTC by ``MONDAY_OFFSET_MS``."""
    shifted = [[row[0] - MONDAY_OFFSET_MS, *row[1:6]] for row in daily]
    return [
        [float(int(row[0]) + MONDAY_OFFSET_MS), *row[1:6]]
        for row in _rollup(shifted, DAYS_PER_WEEK, WEEK_MS)
    ]
```

### Stored and spaced as Live

The adapter keeps each ticker answer and each candle window in a slot of its own, one for each venue and market. Live's market data pool keeps the same kinds of slot. A ticker asked again within 5 seconds comes from its slot, with no call.

Code: `src/exchange/data_pool.py, in TICKER_TTL_SECONDS`; `src/paper/paper_exchange.py, in PaperExchange.ticker`

A candle window comes from its slot until the next candle of its timeframe opens, while the slot holds enough rows, as on Live.

Code: `src/exchange/data_pool.py, in CacheEntry.can_serve`

Each venue's calls keep that venue's own spacing. Coinbase waits 0.1 seconds after each call, the spacing of the Market Inspector's public reads. A ccxt venue waits the spacing ccxt lists for it. Each venue's calls wait their turn, one at a time, so two asks at once are spaced too.

Code: `src/exchange/market_inspector_fetcher.py, in PUBLIC_MIN_INTERVAL_S`; `src/paper/paper_exchange.py, in PaperExchange._wait`

```python
def _wait(self, venue: str, interval_s: float) -> None:
    """Sleep until ``interval_s`` has passed since ``_last_call_mono[venue]``."""
    gap = interval_s - (time.monotonic() - self._last_call_mono.get(venue, 0.0))
    if gap > 0:
        time.sleep(gap)
```

A venue may answer that the program asks too often. The adapter then writes a warning block, waits the time the venue names, and asks once more.

Code: `src/paper/paper_exchange.py, in PaperExchange._call`

### Every read is a block on the API Interaction Log

The adapter writes one block for each venue call on the tab's own API Interaction Log. Live's log never receives it. A read through a signed-in connection is also written by that connection, on the log that Live's tab draws.

Code: `src/paper/paper_exchange.py, in PaperExchange._record`

A block carries Live's fields. They are the exchange, the action, the reason, the venue's address and the settings sent. They also hold the result, the time to answer, the level and the data size. The exchange is the bot's own venue. The action uses Live's words: FETCH_MARKETS, FETCH_TICKERS, FETCH_TICKER or FETCH_OHLCV. The reason names what the read feeds and why it is asked now.

Code: `src/paper/paper_exchange.py, in PaperExchange._record`; `src/exchange/api_logger.py, in why_now`

A read runs in the background, never on the screen's own worker. Each block waits until the screen is free, as Live's blocks do, and then draws as Live's block draws.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._cross_api_event`

### Load Live Fleet reads each venue once

After Load Live Fleet copies the records, the tab reads each venue the copied records name once, in the background. It reads the venue's products once, then one ticker for each copied record on it. Each read lands on the pane as it finishes, and the screen never waits on one. Push to Paper reads the venue the same way for the pushed markets.

Code: `src/paper/paper_exchange.py, in read_fleet`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._load_live_fleet`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab.push_to_paper`

When the reads end, one line lands on the Trading Gate Activity and in the program's log. It counts the products the venue trades and how many of the fleet's products are among them. It also counts the tickers that answered and the calls it took. It names any fleet product the venue does not trade. When the venue gave no product list, the line says so.

Code: `src/gui/paper/paper_trading_tab_surface.py, in feed_line`; `src/gui/paper/paper_trading_tab_surface.py, in FEED_LINE_FORMAT`

### Every write name is refused

The adapter refuses every name outside its ten reads. It refuses before it looks the name up, so placing, cancelling or any other write has no way in. A read added to the adapter later, without a place on that list, is refused too.

Code: `src/paper/paper_exchange.py, in PaperExchange.__getattribute__`

```python
def __getattribute__(self, name: str):
    """Answer a private name or one of ``READ_NAMES``; refuse the rest."""
    if not name.startswith("_") and name not in READ_NAMES:
        raise SendRefused(REFUSED_FORMAT.format(read_names=READ_NAMES, name=name))
    return object.__getattribute__(self, name)
```

## The paper run

### Start Run and Stop Run

Start Run opens a run over the held fleet, and starts one runner in the background. It writes the started line, and the button reads Stop Run on every venue page. A fleet with no record writes one line and starts nothing.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._start_paper_run`; `src/gui/paper/paper_trading_tab_surface.py, in RUN_STARTED_FORMAT`

While the run is up, a press on the same button writes the stopping line and tells the runner to stop. The run ends at the check it reached.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._stop_paper_run`; `src/gui/paper/paper_react_trading_tab.py, in PaperTradingTabReact._stop_paper_run`; `src/paper/paper_run.py, in PaperRunner.stop`

Then the tab keeps the final figures, and saves the run's wires to the paper fleet file. It writes the ended line, and the button reads Start Run again. The balances, the ledger and the trades stay readable after the end.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._take_paper_run`; `src/paper/paper_run.py, in stop`

A run that a Reset or a load ended keeps no figure and saves no wire. Each bot figure it sends after that press is dropped.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._drop_run`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._take_bot_stats`

The command bar moves one record's state, and the runner reads that state on each pass. Start Run starts the runner whatever the records read. So a bot you start on the bar during a run is checked from the next pass.

Code: `src/paper/paper_run.py, in PaperRunner.advance`

### Who runs a paper bot

One background runner works each run. Its loop checks the fleet once in each 5-second step of the UTC clock, as each Live bot checks. Then it waits for the next step. Before each pass, it looks for the stop.

Code: `src/paper/paper_run.py, in PaperRunner`; `src/paper/paper_run.py, in TICK_INTERVAL_S`

Each pass reads each record's state, which the tab keeps current. A record that reads running is checked. A paused, stopped or idle record is skipped, and the pass after the command bar moves it picks it up.

Code: `src/paper/paper_run.py, in PaperRunner.advance`

A running bot runs its full check at its first check, and at each new candle of its Read Rate. It also runs it at each step while the price sits in its band zone. Only the full check reads the ticker and the candles, each from the bot's own venue.

Code: `src/paper/paper_run.py, in PaperRunner.advance`; `src/paper/paper_run.py, in PaperRunner.work`

```python
due = {
    bot.bot_id: block_runs_full(
        bot.bot_id not in self._full_block,
        False,
        self._full_block.get(bot.bot_id, 0.0),
        block_s,
        read_period_s(bot),
    )
    for bot in running
}
```

In each step, the runner reads the prices once for each venue. That one read gives a price to every running bot that runs no full check.

Code: `src/paper/paper_run.py, in PaperRunner.block_prices`

A bot's Read Rate is the refresh size its venue offers for its TA timeframe. It is read when the record loads. Every read runs in the background, never on the screen's own worker.

Code: `src/paper/fleet_source.py, in paper_bot_from_record`; `src/exchange/timeframes.py, in read_timeframe`

### What a check evaluates

A check builds the same gate reading that a live bot builds, and runs the scrum and fold gate chains on it. Paper adds no gate and changes none.

Code: `src/paper/paper_run.py, in tick`; `src/paper/paper_run.py, in paper_tape_context`

The vote clears the floor a live bot's vote clears on each side, eased by that side's position boost. While the bot's Hunger box is ticked, its hunger count eases the floor too, as [Hunger and satiety](../05-novel-concepts.md#hunger-and-satiety) states. The run keeps each count in memory.

Code: `src/simulator/back_test.py, in ta_direction`; `src/paper/paper_run.py, in PaperRun`

The vote weighs each indicator by Paper's own TA Weights, which the TA Weights page under the Paper section of the Settings window sets. The run reads them before each vote, so a Save reaches the next check. The first time they are read, they take the twelve weights Live's bots vote at, once, and keep them in Paper's own file. After that, a change to Live's weights leaves Paper's as they are.

Code: `src/paper/paper_run.py, in PaperRunner.take_weights`; `src/paper/paper_options.py, in ta_weights`

The check prices the position at the ticker's last trade, as Live's check does. That price sets the last price, the position's value, and the Target Delta against the grown target. The candles drive the band position, every indicator and the trend reading. The Simulator prices a position at the newest candle's close, the only price a Stone Tablet holds.

Code: `src/paper/paper_run.py, in paper_tape_context`; `src/simulator/back_test.py, in tape_context`

The higher-timeframe reading is empty, so the two flags that defer to it block nothing.

Code: `src/paper/paper_run.py, in paper_tape_context`

Each check first runs the growth cycle's test on the candle's band position. So the growth cycle and the gates read the same candle. A cycle opened on the lower side clears its used cap when the band position reaches 0.75. A cycle opened on the upper side clears it at 0.25.

Code: `src/simulator/back_test.py, in reset_growth_cycle`

### The fill price and the fee

A scrum fills at the check's best bid, and a fold at its best ask. Both come from the one ticker read of that check, moved onto the market's price step. Neither fills at the last price.

Code: `src/paper/paper_run.py, in tick`

The fee is the record's trading fee where it is set. Otherwise it is 0.6 percent on every venue, Coinbase Advanced Trade's fee for an order that fills at once, at its default tier.

Code: `src/paper/paper_run.py, in taker_fee_pct`

Each fill carries the bid, the ask and the last price of its read. It also carries the figures its size came from, and the bot's target after the fill. So the paper log can replay it through the same steps. Each fill takes the time of its check.

Code: `src/paper/paper_run.py, in PaperTrade`; `src/paper/paper_run.py, in tick`

### A scrum

A scrum sizes its sale through one sizing rule. Where the venue published the market's size step and minimum, the rule uses them. Otherwise it uses the unit rule for the market's class and the bot's venue, which allows parts of a unit on Coinbase.

Code: `src/trading/scrumming/sizing.py, in sized_order`

Each full check reads that rule for the bot's venue. A bot whose market has no recorded size rule, on a venue with no unit rule, opens no balance. Its panel names the reason.

Code: `src/paper/paper_run.py, in refusal_for`; `src/paper/paper_run.py, in PaperRunner.work`

The sale takes units from the highest-priced lot first. Each wire takes its share of the sale's Profit. The cash gains the proceeds, less the fee and those shares.

Code: `src/paper/paper_run.py, in apply_scrum`; `src/paper/paper_run.py, in route_sale_profit`

The sale then queues one Fold Tranche for each lot it sold from. Each Fold Tranche carries that lot's share of the proceeds. On a market that trades whole units only, the sale also marks and funds its Standing Tranches.

Code: `src/paper/paper_run.py, in apply_scrum`

### A fold

A fold buys the Target Delta, times the Position Ceiling's size cut, as Live's fold buys. The cut is one while the bot's ceiling is off. Otherwise it follows the position's size against its ceiling.

Code: `src/paper/paper_run.py, in apply_fold`; `src/paper/paper_run.py, in fold_taper`

The cash pays for the buy plus the fee. A fold whose units fall under the venue's smallest position is refused.

Code: `src/paper/paper_run.py, in apply_fold`

A fold pays each Fold Tranche that its fill price reaches. The Surplus of those Fold Tranches is their dollars, less what the fold's units cost at the fill with the buy fee. Live, Paper and the Simulator read this one rule.

Code: `src/paper/paper_run.py, in apply_fold`; `src/trading/scrumming/sizing.py, in tranche_surplus_usd`

The Surplus grows the target through the Simulator's own growth step. The step first sends the share that Standing Tranches hold to Standing Profits. Then it keeps only the share that the Fold Tranches below the position's VWAP pay, as [Growth below the venue VWAP](../05-novel-concepts.md#growth-below-the-venue-vwap) explains. VWAP is the average price of the position, weighted by volume.

Code: `src/simulator/back_test.py, in grow_target`

Paper's VWAP opens at the opening fill. A Paper buy moves it, and a Paper sale keeps it.

Code: `src/paper/paper_run.py, in opening_balance`; `src/simulator/back_test.py, in book_vwap_fill`

The step holds the Surplus to what the cycle cap leaves. It adds the part it applies to the target and to the cycle's used cap, and keeps the rest for a later fold. It records each step on the target's path. The cap is the bot's growth percent of the target for each cycle. A record with profit folding off grows nothing.

Code: `src/paper/paper_run.py, in apply_fold`; `src/simulator/back_test.py, in grow_target`

```python
realized = (
    tranche_surplus_usd(eligible_usd, units, float(price), fee_pct) if plan else 0.0
)
if plan:
    grow_target(
        bot,
        balance,
        realized,
        int(candle_ts_ms),
        paid=paid,
        standing_usd=standing_usd,
    )
```

### Who holds the money

Each paper bot's balance is a copy of the Simulator's position. It holds the units and the lots they sit in, the cash, and the Fold Tranches in Live's shape. It also holds the target, the growth cycle's figures and the trade counts that a live bot keeps. The balances live in memory during the run.

Code: `src/paper/fake_balance.py, in FakeBalance`

A balance opens on the bot's first full check. It holds the units that its Target Balance buys at the read's last price, as one lot, sized by the one sizing rule. It also holds cash equal to the target, which is the bot's share of the unlimited budget.

Code: `src/paper/paper_run.py, in opening_balance`

### What reaches the screen

The runner works in the background, and five kinds of message carry its work to the screen, as on the Simulator:

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._start_paper_run`

| Message | What it carries | Code |
|---|---|---|
| A line | Each line the runner writes, at the level it names. A line that names no level is a plain line. | `src/gui/paper/paper_trading_tab.py, in PaperTradingTab.run_line` |
| A fill | Each fill, which draws its own line on the Trading Gate Activity. | `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._take_trade` |
| The figures | The ledger's figures, worked out in the background after each pass that priced or checked a bot. The tab keeps the newest set, and the header strip reads that set. | `src/gui/paper/paper_trading_tab.py, in PaperTradingTab.aggregate` |
| A bot's stats | One bot's figures, as [The run writes the record](#the-run-writes-the-record) says. | `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._take_bot_stats` |
| The end | The run, when the runner stops. | `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._take_paper_run` |

### The run writes the record

The runner hands the tab one set of stats for each bot at three moments. One comes when the bot's balance opens, and one when the run ends. In between, one comes after each full check the run did not refuse. The stats come from the Simulator's own builder, so a paper row and a simulated row carry the same fields.

Code: `src/paper/paper_run.py, in PaperRunner.work`; `src/paper/paper_run.py, in PaperRunner.post_stats`

The tab writes each set into the bot's record. It redraws the rows at most once every 2 seconds, the redraw spacing of Live's dashboard. Stats for a record the fleet no longer holds are dropped.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._take_bot_stats`; `src/gui/paper/paper_trading_tab_surface.py, in STATS_REDRAW_MS`

The row reads the record, so one write moves its value, its trades and its target. The counter cards read the same records.

Code: `src/paper/fleet_source.py, in PaperFleetSource.write_stats`

Stats marked running move the record to running and redraw at once. They write Live's RUNNING line and one line that names the units, the price and the target. Stats marked stopped move the record to stopped the same way. They write one line that names the fills, the target at the start and at the end, the position and the queued tranches.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._take_bot_stats`; `src/gui/paper/paper_trading_tab_surface.py, in BOT_ENDED_FORMAT`

The Fold Tranches tab of the Bot Settings window draws the Fold Tranches the record holds. So a window opened during a run draws the run's open Fold Tranches. Live refreshes no open Bot Settings window on a timer, and Paper adds none. The window draws what the record held when it opened.

Code: `src/gui/paper/paper_fold_tranches_tab.py, in PaperFoldTranchesTabMixin`

## The paper ledger

The fake balance is one figure for the whole fleet, not one figure for each bot. Each press of Start Run builds the ledger from the fleet it is given. So both opening figures change on the next press, never during a run. Five paper bots with a $200 target open Paper Spendable at $1000 and Paper Locked at $1000.

Code: `src/paper/fake_balance.py, in opening_ledger`; `src/paper/paper_run.py, in start`

### The four figures

| Figure | What it holds | Code |
|---|---|---|
| Paper Spendable | The cash the fleet holds. Each open balance puts its own cash in place of its share of the opening figure. A bot the runner has not opened counts its target. | `src/paper/fake_balance.py, in PaperLedger.figures` |
| Paper Locked | What the fleet's units are worth at the last price the market gave. Each open balance puts its own value in place of its share of the opening figure. | `src/paper/fake_balance.py, in PaperLedger.figures` |
| Paper Realized Profits | The sum of each fold's Surplus over the Fold Tranches it paid. | `src/paper/fake_balance.py, in PaperLedger.record_close` |
| Paper Mature Profits | The profit on positions past 200 percent growth, the figure the live wing reads. | `src/trading/smart_wire.py, in MATURE_GROWTH_PCT`; `src/paper/fake_balance.py, in FakeBalance.mature_usd` |

After each bot's check, the Paper Trader removes the oldest Fold Tranches of the fleet while their dollars add up to more than Paper Spendable. Each removal writes one line in the paper log.

Code: `src/paper/paper_run.py, in PaperRunner.fit_fold_budget`; `src/simulator/back_test.py, in fit_fold_budget`

While Paper Spendable reads below zero, it removes none. It writes FOLD TRANCHE BUDGET FIT HELD in the paper log once.

Code: `src/paper/paper_run.py, in FIT_HELD_FORMAT`

The four figures live in memory during the run. No paper figure is written into the live fleet file. The header strip shows them only while Paper is in front.

Code: `src/paper/fake_balance.py, in FIGURE_LABELS`; `src/gui/main_tabs/main_window_surface.py, in header_strip_reads_paper`

## The header strip with Paper in front

The header strip stays on screen with Paper in front, because no tab hides it. With Paper in front, the strip reads the Paper Trader's figures. With Sim in front, it reads the Simulator's fleet, and on every other tab it reads the live fleet. No paper figure shows on either of those.

Code: `src/gui/main_tabs/main_window_surface.py, in ISOLATED_TABS`; `src/gui/main_window.py, in MainWindow._refresh_header_strip`

The tab's figures are Live's sums over the paper records, with the ledger's four money figures in place of Live's four. The strip repaints when the window redraws, as [the header strip](../06-trading-tab.md#the-header-strip) explains.

Code: `src/paper/fleet_source.py, in strip_aggregate`; `src/paper/fleet_source.py, in LEDGER_TO_AGGREGATE`

| Cell | What it reads with Paper in front | Code |
|---|---|---|
| SPENDABLE, LOCKED | Paper Spendable and Paper Locked. Before a run, both read zero and each line draws a dash, as Live's lines do with no bot. | `src/paper/fleet_source.py, in strip_aggregate`; `src/gui/main_tabs/header_strip_surface.py, in profits_payload` |
| MATURE | Paper Mature Profits, once the run has opened a balance. Before that, a dash. No line of the strip shows Paper Realized Profits. | `src/gui/main_tabs/header_strip_surface.py, in exchange_amount`; `src/gui/main_tabs/header_strip_surface.py, in KPI_COLUMNS` |
| FOLD TRANCHES, STACK TRANCHES, TOTAL TRANCHE BUDGET | The three tranche budgets over the saved tranches of the paper records. | `src/paper/fleet_source.py, in aggregate_stats` |
| EXCHANGES | The venues that have a page on the tab. | `src/gui/main_window.py, in MainWindow._refresh_header_strip` |
| P/L 1 HOUR to P/L YTD | A dash in each of the six cells, because the paper fleet publishes no profit and loss for a period. The mouse-over says so. | `src/gui/main_tabs/header_strip_surface.py, in pnl_notes` |
| TOTAL A15, TOTAL A14 | Paper Spendable plus Paper Locked, divided by the price a paper record gives that coin. That is the rate the Paper Target columns divide by. | `src/gui/paper/paper_bot_status_table_surface.py, in fleet_coin_rates` |
| TOTAL and a currency's code | The Settings currency alone, because the paper fleet reads no portfolio scan. A currency other than the dollar draws a dash. | `src/gui/main_tabs/header_strip_surface.py, in local_rate` |
| TRADE NOW, WAITING, OUTSIDE | The run's running Scrumming bots, each counted by the zone count of its newest Paper check, as Live counts its own. A bot's Fire button glows solid on the same count. | `src/gui/paper/paper_trading_tab.py, in PaperTradingTab.aggregate`; `src/trading/container/aggregation.py, in zone_figures` |
| Counter cards | Read from the paper records. | `src/paper/fleet_source.py, in aggregate_stats` |

### BUYERS and SELLERS with Paper in front

With Paper in front, AMMO TOTAL, BUYERS and SELLERS draw a dash in both builds. The strip reads no bot rows from this tab, so neither side holds a bot. The paper fleet does publish its Ammo total and its two bot counts, and those three cells do not read them.

Code: `src/gui/main_window.py, in MainWindow._fleet_rows`; `src/paper/fleet_source.py, in aggregate_stats`

One step works out those three figures for every fleet. So the Paper Trader, the Simulator and Live cannot work them out in different ways.

Code: `src/trading/target_bands.py, in fleet_ammo`

Each bot's reading takes its grown target where it has one, the same target its own Ammo cell measures against. The fleet's Ammo total is the sum of the paper bots' Ammo cells. A paper bot with no target adds nothing to either figure.

Code: `src/paper/fleet_source.py, in aggregate_stats`

## Wires between paper bots

A paper sale sends each wire its share of the sale's Profit, as a live sale does. It moves whole cents and carries the remainder on the wire. Those dollars leave the source bot's cash for the target bot's. A paper fold sends nothing over a wire.

Code: `src/paper/paper_run.py, in route_sale_profit`; `src/paper/paper_wire.py, in PaperWireManager.distribute_sale_profit`

The share adds to the dollars of the target's queued Fold Tranches below its VWAP, and it joins the target's cash. It lands by the rule a Wire Credit lands by on a live bot, so a Standing Tranche takes none.

Code: `src/paper/paper_wire.py, in PaperWireManager.land_parked_credits`

A share waits on the target's record when the target has no Fold Tranche below its VWAP. It also waits when it arrives before the target's balance opens. A waiting share leaves the source's cash at the sale. It lands when the target opens, or after the target's own scrum or fold, each time only on Fold Tranches below the VWAP.

Code: `src/paper/paper_wire.py, in PaperWireManager.land_parked_credits`; `src/paper/paper_run.py, in land_wire_credits`

A share to a target that trades another wallet books nothing.

Code: `src/paper/paper_wire.py, in PaperWireManager`

The paper wire list holds the wires and one record for each paper bot. A record holds the dollars sent over its lifetime, the dollars received, the source of each credit and the waiting shares.

Code: `src/paper/paper_wire.py, in PaperWireManager`

| What the wire list does | Code |
|---|---|
| Sets the share from a source bot to a target bot, from 0 to 100 percent | `src/paper/paper_wire.py, in PaperWireManager.register_wire` |
| Drops one wire | `src/paper/paper_wire.py, in PaperWireManager.unregister_wire` |
| Holds the balance of an open paper bot that a share can reach | `src/paper/paper_wire.py, in PaperWireManager.attach_bot` |
| Gives that balance back when the run ends | `src/paper/paper_wire.py, in PaperWireManager.release_bot` |
| Moves each wire's share of one sale's Profit, in whole cents, with the rest carried | `src/paper/paper_wire.py, in PaperWireManager.distribute_sale_profit` |
| Spreads waiting shares over the Fold Tranches a balance holds | `src/paper/paper_wire.py, in PaperWireManager.land_parked_credits` |
| Hands the wires to the paper fleet file, and reads them back | `src/paper/paper_wire.py, in PaperWireManager.export_wires`; `src/paper/paper_wire.py, in PaperWireManager.import_wires` |
| Hands the wire records to the paper fleet file, and reads them back | `src/paper/paper_wire.py, in PaperWireManager.export_ledgers`; `src/paper/paper_wire.py, in PaperWireManager.import_ledgers` |

A paper wire reaches paper money only. The wire list delivers nothing to a bot it holds no record for. So a wire pointed at a live bot or a simulated bot moves nothing, and reports that the target has no record.

Code: `src/paper/paper_wire.py, in PaperWireManager._park_credit`

## The bot tables

### Live's table with Paper's readings

The Scrumming Bots table is Live's table with three Paper readings. The row's price is the row's own price. The Target A15 and Target A14 cells use the fleet's own rates. A column sort orders by those two readings. The React page draws Live's own table module over Live's table model, with the same three readings.

Code: `src/gui/paper/paper_bot_status_table.py, in PaperBotStatusTable`; `src/gui/paper/paper_bot_status_table_surface.py, in PaperBotStatusTableModel`; `src/gui/web/bot_status_table.js, in renderTable`

A heading press sorts the table, and the captions and privacy dots draw as [Live's bot tables](../06-trading-tab.md#the-bot-tables) do, in both builds. The sort reads the row's own figures, never Live's price pool. With no paper bot, the header draws and a heading press changes nothing.

Code: `src/gui/paper/paper_bot_status_table.py, in PaperBotStatusTable._display_price`

Each row carries its bot's lowest confidence for a detonation. So the Fire button's mouse-over names the figure a vote has to pass.

Code: `src/paper/fleet_source.py, in row_status`

### The Asset column

The table's first column is Asset, in both builds. Where the logo library keeps a file for the asset, the cell draws that image at 32 pixels and holds no text. Where it keeps none, the cell shows the asset's ticker.

Code: `src/gui/web/bot_status_table.js, in AssetLogo`; `src/gui/main_tabs/bot_status_table_surface.py, in COLUMN_LABELS`

Where the asset list knows the asset's organisation, a press on the cell opens its web page. Neither build fetches anything while a row draws.

Code: `src/gui/main_tabs/bot_status_table_surface.py, in open_in_browser`

The page checks the figures it is given, and lists any cell field that is missing. So a cell that loses its fields is reported, never drawn as a blank square.

Code: `src/gui/web/bot_status_table.js, in CELL_FIELDS`

### A row press moves the Paper panel

A press on a row shows that bot on the Paper Trader's own panel, never on Live's. A second press on the same row empties the panel. A press on another row moves the panel to that bot. The panel's own selector picks a bot too, and the row it names lights up in the list.

Code: `src/gui/widgets/bot_selection.py, in BotListPanelLink`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab.__init__`

### The Extractor Bots table

This table is Live's Extractor Bots table, in both builds, and its headings sort as [Live's bot tables](../06-trading-tab.md#the-bot-tables) do. A press on an Extractor row selects it for the command bar and lets the Scrumming row go. A press on a Scrumming row moves the bar back.

Code: `src/gui/paper/paper_react_trading_tab.py, in PaperVenue._select_scrum`; `src/gui/paper/paper_extractor_bot_table.py, in PaperExtractorBotTable`

## Sectors on the Paper tab

### The class group and Add Exchange

The asset class buttons belong to the header strip, not to one tab. They stay on screen with Paper in front, and a press reaches the Paper tab as it reaches every other tab.

Code: `src/gui/main_tabs/class_filter_tab.py, in SELF_COUNTING_TABS`

The window keeps the one active class, and the settings file keeps it for the next launch. The Paper tab holds no class of its own. The window hands the class to the tab, and the tab keeps only that class's rows.

Code: `src/gui/main_tabs/class_filter_tab.py, in ClassFilterTabMixin._apply_asset_class`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab.set_asset_class`

The Get Started card's Add Exchange button reads the active class, as on Live. Its words come from the one label rule that Live's card reads.

Code: `src/gui/main_tabs/trading_tab.py, in make_layer`; `src/gui/main_tabs/asset_class_surface.py, in add_exchange_label`

### +Exchange on the Paper tab

+Exchange, and the card's Add Exchange button, add a paper page for one venue of the active class, in both builds. For a class that no venue serves, a press writes that class's note and adds nothing. It never offers another class's venues.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._add_exchange`; `src/gui/main_tabs/asset_class_surface.py, in add_exchange_enabled`

A chooser lists each exchange of the class that Live holds as authorized on this computer and that has no paper page yet. The program's log names the exchanges that each press lists.

Code: `src/gui/paper/paper_trading_tab_surface.py, in add_venue_options`; `src/gui/paper/paper_trading_tab_surface.py, in OFFERED_FORMAT`

An exchange is authorized when Settings holds its entry with every key field that a Live Start reads. That is the rule of [a bot whose exchange has no keys](../06-trading-tab.md#a-bot-whose-exchange-has-no-keys). Live's Start and Paper's list read that one rule over the one list of saved exchanges. The rule checks that each field holds a value, and it decrypts nothing.

Code: `src/exchange/api_access.py, in authorized_venues`; `src/exchange/api_access.py, in api_access_required`

```python
def authorized_venues(settings: Any, sector: Any = "") -> list[str]:
    """Each ``list_exchanges`` id ``api_access_required`` passes on ``sector``, sorted; none while ``settings`` is None."""
    if settings is None:
        return []
    listed = {str(one.get("exchange_id") or "") for one in settings.list_exchanges()}
    return sorted(
        eid for eid in listed - {""} if not api_access_required(settings, eid, sector)
    )
```

When no exchange of the class is authorized, the chooser does not open. One line says so, and says to save the exchange and its API keys in Settings. When each authorized exchange already has a page, one line says so. Cancel writes one line and adds nothing.

Code: `src/gui/paper/paper_trading_tab_surface.py, in empty_choice_line`; `src/gui/paper/paper_trading_tab_surface.py, in NO_AUTHORIZED_FORMAT`

The chosen venue gets an empty page, and +Bot and +Fleet on that page make paper bots on it. The press asks for no key and never opens Live's venue settings. The paper fleet keeps the venue for this session only. After a restart, a venue shows once the paper fleet holds a bot on it.

Code: `src/paper/fleet_source.py, in PaperFleetSource.add_venue`; `src/paper/fleet_source.py, in PaperFleetSource.exchanges`

A Reset, or a load that copies a bot, clears such a venue with the rest of the paper fleet.

Code: `src/paper/fleet_source.py, in PaperFleetSource.clear`

The line the add writes names how Paper reads the venue: its public market data, a ccxt connection that holds no key, or the connection Live holds signed in for it. The line also says that Paper sends the venue no order. It goes to the Trading Gate Activity and to the program's log.

Code: `src/gui/paper/paper_trading_tab_surface.py, in ROUTE_LINES`; `src/paper/paper_exchange.py, in PaperExchange.route`

Then the tab reads the venue once, in the background. It reads the venue's products, then the ticker and the 5m candles of one product, the first one the venue gave a price for. When the reads end, one Feed line gives the count of products, the last price and the count of candles, or names what did not answer. The line goes to the Trading Gate Activity and to the log.

Code: `src/paper/paper_exchange.py, in read_venue`; `src/gui/paper/paper_trading_tab_surface.py, in venue_feed_line`

Start Run then fills each paper bot's orders on this computer, at the prices its own venue answers. A sale fills at the ticker's best bid and a buy at its best ask, as [the fill price and the fee](#the-fill-price-and-the-fee) says.

Code: `src/paper/paper_run.py, in apply_scrum`; `src/paper/paper_run.py, in apply_fold`

The broker venues that go to the stock layer come from one list of venue names, as on the Live tab.

Code: `src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES`

### One page per sector

The tab holds one page for each of the six sectors that have a trading layer, in both builds. It holds no list of sectors of its own. The React page reads that list each time it draws. The Qt tab adds one page for each name on the same list as it builds. So the two builds cannot hold different pages.

Code: `src/gui/main_tabs/asset_class_surface.py, in layered_classes`; `src/gui/paper/paper_trading_tab_surface.py, in build_view_model`

The page on show follows the active sector, and a name that no layer has shows the Crypto page. [The Simulator page](simulator.md#the-asset-class-group-on-this-tab) explains what a sector press does on its own tab.

Code: `src/gui/main_tabs/asset_class_surface.py, in layer_page`

### The sector a Paper row answers

A Paper row has no sector of its own, so its sector comes from its venue and its symbol. The venue's market record names the pair's sector. Otherwise the one sector the venue serves answers. Where the venue serves more than one sector and the record has no row for the pair, the row shows under no sector button.

Code: `src/gui/main_tabs/asset_class_surface.py, in symbol_class`; `src/gui/main_tabs/class_filter_surface.py, in bot_class`

Every recorded sector answers for itself, and the record files a perpetual under Futures / Perps. A retired derivatives name counts as Futures / Perps.

Code: `src/gui/main_tabs/asset_class_surface.py, in retired_onto`

### A note while a sector holds no paper bot

No sector replaces, hides or turns off the Paper tab. A sector where Paper holds no venue draws the same page, with its Get Started card, and the card's Add Exchange button names the sector.

Code: `src/gui/main_tabs/trading_tab.py, in make_layer`

While the tab keeps no row of the active sector, a note shows at the top of its page. It reads No Crypto paper bot to show, with that sector's name.

Code: `src/gui/main_tabs/class_filter_tab.py, in ClassFilterTabMixin._draw_class_notes`; `src/gui/main_tabs/class_filter_surface.py, in empty_note`

## The Paper Trader log

Every full check writes one line to one file. Each line holds the gate decision of that check, the book it read and the ledger's figures. When the check filled, the line also holds the pretend trade, in the shape a Coinbase fill is stored in. It holds every field of the fill too. The gate half takes the shape that the Simulator's gate log reader reads.

Code: `src/paper/paper_log.py, in paper_row`

```python
return {
    "timestamp": iso_stamp(tick.wall_ms),
    "category": CATEGORY,
    "exchange": str(exchange_id),
    "bot_id": str(tick.bot_id),
    "data": gate_half(tick),
    "book": book_half(tick),
    "trade": trade_half(tick.filled) if tick.filled is not None else None,
    "fill": fill_half(tick.filled) if tick.filled is not None else None,
    "ledger": dict(figures or {}),
}
```

A trade is never made up. A line holds a trade only where the gate chain fired and a fake balance took the fill. The run's record step is the only writer.

Code: `src/paper/paper_run.py, in record`

### The gate row and its overrides

A check's gate row lists, for each side, each refusal that a release rule or an override lifted. It keeps the refusal's own words beside the rule's name. A row that passed outright and a row that a release passed read apart.

Code: `src/paper/paper_log.py, in scrum_fixture`; `src/paper/paper_log.py, in fold_fixture`

The name of that record is written once for all three data sources. So Live's gate log, the Paper Trader's gate row and the Simulator's gate event record a release the same way.

Code: `src/trading/gate_chain.py, in OVERRIDES_APPLIED_KEY`

Neither gate chain holds an override gate, so no gate has an override that covers it. The zone release is recorded under the rule name band_zone, and a band touch under band_touch. [The indicators page](../07-indicators.md) explains which gate each release covers.

Code: `src/trading/gate_chain.py, in GateChain.covering_overrides`

Gate names come from one place. The row records the blocking phrases the chain wrote, and the gate names those phrases map to. It writes no gate name of its own. The fired verdict and the refusal list are the chain's own.

Code: `src/trading/gate_vocabulary.py, in gate_for_blocker`

### A fill's Trading Gate Activity line

A fill draws its own line on the Paper Trading Gate Activity the moment it happens, in both builds. The line takes the trade shape of Live's Trading Gate Activity. It shows the side, the market, the size to six decimal places and the price to eight. Its time is the fill's own time, never the moment the pane drew it.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._take_trade`; `src/gui/paper/paper_trading_tab_surface.py, in fill_stamp`; `src/gui/paper/paper_trading_tab_surface.py, in FILL_LINE_FORMAT`

One fill leaves two records, and each names the side in its reader's words. The pane line says SCRUM or FOLD, from the table its symbol reads, so the line's role and its symbol cannot disagree.

Code: `src/gui/paper/paper_trading_tab_surface.py, in FILL_ROLES`

The stored row says SELL or BUY, the words the stored fill reader reads. So Validation reads a paper row through the same reader it reads a live row through.

Code: `src/paper/paper_log.py, in SIDE_FOR`

### Where the log lives

The paper log has a folder of its own, `.acervator_paper` in your home folder. It sits beside the live folders and never inside one, so nothing a paper run writes can land in a live folder. The file is `paper_trader.log` in that folder.

Code: `src/paper/paper_paths.py, in PAPER_ROOT`; `src/paper/paper_paths.py, in paper_trader_log_path`

## The Paper Swarm sub-tab

The Swarm tab's third sub-tab, Paper Swarm, draws rows that run nothing. In the Qt build, + Add Paper Bot adds a row. A row's Start button only flips the row's own flag, and changes its own words and status. No bot is made, no price is read and no order is recorded.

Code: `src/gui/bot_visualizer.py, in BotVisualizationTab._create_paper_bot_row`

The sub-tab's caption is empty, so it promises nothing. The React page draws the bench buttons and no row, as [the bench rows](bot-swarm.md#the-bench-rows) on the Swarm page explain.

Code: `src/gui/main_tabs/bot_visualizer_surface.py, in PAPER_DESCRIPTION_TEXT`

## Paper Trade History

[The part list](../04-manual-parts.md) names a Paper History tab that reads the paper trade log. No such screen exists. The History tab reads live venue history alone. Every full check lands in the file that [the Paper Trader log](#the-paper-trader-log) names, and no screen reads that file.

Code: `src/gui/history_tab.py, in HistoryTab`; `src/paper/paper_paths.py, in paper_trader_log_path`

In development.

Back to [the subsystem index](README.md).
