# Simulator Tab (Hot Mess; Complete Rebuild In Progress)

Now: the Sim tab draws the Live tab's layout over stored candles, with three run modes, and it sends no order (`src/gui/main_tabs/simulator_tab.py, in SimulatorTabMixin._build_simulator_tab`).

![The Simulator tab, with no fleet loaded.](p33-i0.png)

The figure shows controls the tab does not draw: the Mode list, Load live fleet, Fetch YTD, Start Replay and the Simulator Log.

## How to use the Simulator tab

This part is for lookup. Each row names a control or a group of them, says what it does, and cites the code that reads it. A row that holds a value gives its range and start value, or links to the Live row that holds them. Where Live's page holds a row for the same control, this page's row or section links there and says what differs.

The Sim tab holds its own fleet. A bot here is a stored record and not a live bot. The tab places no order, and it saves to the sim fleet file and not to the live fleet file (`src/simulator/fleet_source.py, in FleetSource.save`).

### Two builds of this tab

A frozen build draws the variant stamped into it. A source run reads `ACERVATOR_VARIANT` and draws React when nothing names a variant (`src/_variant.py, in resolve_variant`).

The React page sends its presses to Python (`src/gui/simulator/sim_react_trading_tab.py, in SimTradingTabReact.run_action`). One reaches nothing there: the panel's Privacy dot. A control that works in one build alone is marked.

### The three run modes

The tab opens on the mode the sim fleet file names, else Validation (`src/simulator/fleet_source.py, in _read_sim_mode`). Each mode holds its own fleet. A mode press draws that fleet and writes one line on the Trading Gate Activity (`src/gui/simulator/sim_trading_tab.py, in SimTradingTab.set_mode`).

| Mode | What a run does and what it reads |
| --- | --- |
| Validation | Puts each trade in the YTD trade files on its Stone Tablet candle, runs the gate chains again on that candle, and sets the new gate lights beside the lights Live recorded. A trade needs a tablet and a recorded gate row within five minutes of it. A pair with files for two years reruns the newest file alone. One press reruns up to 400 trades. Then it replays each bot over its tablet's newest 288 candles with a holding, as [The replay with a holding](#the-replay-with-a-holding) says. `src/simulator/validation.py, in _validate`, `src/gui/main_tabs/simulator_tab_surface.py, in VALIDATION_RERUN_LIMIT`, `src/simulator/holding_replay.py, in tab_replays` |
| Back Test | Walks each bot along every stored bar of its asset on its own venue: the 5m tablet rolled up to its TA Timeframe, or a 1m or 1w tablet of its own. A bot whose venue documents no candle at its TA Timeframe, or that names no venue, walks nothing, and its line says why. The bot opens worth its Target Balance at the 30th bar, and each fold spends that bot's own sale proceeds. After each fill the walk removes the bot's oldest Fold Tranches while they mark more dollars than the cash it holds. `src/simulator/back_test.py, in walk`, `src/simulator/back_test.py, in no_tablet_line` |
| Portfolio Battery | Walks a named historical portfolio over one span and sets each Harvest-Fold end beside the HODL end. No cash cap holds a fold, though a venue's settlement delay can. The budget, the sum of the Target Balances, is a reported figure, and after each fill a walk removes its bot's oldest Fold Tranches while they mark more dollars than that budget. A crypto bot walks its own timeframe and 1d, and any other bot walks 1d, 1w and 1M. `src/simulator/portfolio_battery.py, in bot_timeframes`, `src/simulator/back_test.py, in apply_fold`, `src/simulator/back_test.py, in walk_spendable_usd` |

The tab saves the three fleets, their wires and the mode in force to the sim fleet file when the fleet changes. Run Portfolio's end figures wait for the next such save. Each bot loads idle at the next launch (`src/simulator/fleet_source.py, in loaded_idle`).

### The fleet and run buttons

With no fleet held, the Get Started card offers the mode's two ways in. With a fleet held, a row above the exchange tabs offers Clear Fleet, the two ways in and Start Run (`src/gui/simulator/sim_trading_tab_surface.py, in way_in_buttons`).

| Button | What it does and what it reads |
| --- | --- |
| Import Live Fleet (Validation, Back Test) | Copies the saved live bots of one exchange into this mode's fleet, under their own ids, each idle. It reads the live fleet file and writes nothing there. With two or more exchanges saved, a chooser asks which. A sealed fleet reads as holding no bot. `src/simulator/fleet_source.py, in FleetSource.import_live_fleet` |
| Generate From YTD (Validation) | Holds one idle bot per traded pair in one exchange's YTD trade files, on the bot config's built-in values with phantoms off. Its Target Balance is the units bought less the units sold, at the last fill's price. A pair that sold as much as it bought holds no Target Balance, and one line counts them. A pair with a listed file missing is not held, and one line names the file. `src/simulator/fleet_source.py, in FleetSource.generate_from_ytd`, `src/simulator/fleet_source.py, in ytd_record` |
| Create New Bots (Back Test) | Opens the [Bot Wizard](#how-to-use-the-bot-wizard-on-this-tab). `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._create_bot` |
| Run Portfolio (Portfolio Battery) | Opens a chooser of one portfolio, one span and one crypto venue, then walks that portfolio. Each crypto symbol reads its tablets on the chosen venue and fetches its missing candles there, and No venue reads none. The held fleet walks when it holds a Scrumming bot with a Target Balance for each symbol, on that symbol's venue. Otherwise the press generates one bot per symbol, at the portfolio's recorded size, else at $500 a symbol shared by its mix. Either way, a held record outside the run leaves the fleet. `src/simulator/portfolio_battery.py, in plan_run`, `src/simulator/fleet_source.py, in FleetSource.hold_battery_fleet` |
| Run Every Portfolio (Portfolio Battery) | Opens the chooser with the span and the venue alone, and the press empties the held fleet. The run holds one portfolio's bots, walks them, writes their report and clears them, then takes the next. `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._run_battery`, `src/simulator/portfolio_battery.py, in run_battery` |
| Clear Fleet | Asks Yes or No. Yes empties this mode's fleet and its wires, and the other two fleets stay. `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._clear_fleet` |
| Start Run | Runs the mode. Portfolio Battery opens Run Portfolio's chooser. Validation and Back Test cover the Scrumming bots of one venue. The Qt build takes the venue on the Crypto tab bar, whichever layer is on show, and with none seated there it writes one line and starts nothing. The React build takes the last venue pressed, else the first seated. `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._start_run_pressed`, `src/gui/simulator/sim_react_trading_tab.py, in SimTradingTabReact._current_venue_id` |
| Push to Sim, on the Inspector tab | Holds one bot per pushed market in the Back Test fleet, registers the pushed wires, and shows Back Test. A market with no Stone Tablet, an unusable target or a wire that cannot be delivered refuses the whole push, and one line says why. `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.push_to_back_test` |

While a Validation or Back Test run is in flight, a mode press, Clear Fleet, Start Run and the command bar each write one line and do nothing, except Stop on a bot of that run (`src/gui/simulator/sim_trading_tab_surface.py, in run_in_flight_line`). While a Portfolio Battery walks, a mode press, Clear Fleet and Start Run do the same.

### The choosers

| Row | What it does and what it reads |
| --- | --- |
| Exchange (the exchanges the live fleet file or the YTD manifest names, first) | Picks the exchange for Import Live Fleet or Generate From YTD. It shows with two or more to pick from. `src/gui/simulator/sim_exchange_choice.py, in SimExchangeChoiceDialog` |
| Portfolio (35 portfolios, first by name) | Picks the portfolio, with its symbol count and description. Run Every Portfolio draws no such row. `src/gui/simulator/sim_exchange_choice.py, in SimPortfolioChoiceDialog`, `src/simulator/portfolios.py, in PORTFOLIOS` |
| Span (All and seven periods, All) | Picks the candles a walk covers. `src/simulator/portfolio_battery.py, in SPANS` |
| Venue (No venue, then each venue that serves crypto; the venue most held crypto bots sit on, else No venue) | Picks the venue each crypto symbol reads its tablets on and fetches missing candles from. `src/gui/simulator/sim_trading_tab_surface.py, in battery_venue_options`, `src/gui/simulator/sim_trading_tab_surface.py, in held_venue` |
| Cost line | States what the choice would fetch before OK, by venue and size: candles, calls and size, or that nothing needs fetching. With No venue it says no crypto tablet is read. `src/simulator/portfolio_battery.py, in cost_line` |
| OK, Cancel | OK takes the pick. Cancel writes one line and moves nothing. `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._import_live_fleet`, `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._run_battery` |

### The Get Started card

| Part | What it does and what it reads |
| --- | --- |
| Get Started tab | Shows on a class layer that seats no venue. The title reads No Crypto Fleet Loaded and the hint Load a Crypto fleet to begin a run, each naming the layer's class. See [Live's row](../06-trading-tab.md#one-sub-tab-per-exchange). `src/gui/simulator/sim_trading_tab_surface.py, in placeholder_title_text` |
| Validation, Back Test, Portfolio Battery (the saved mode, else Validation) | The venue page's three mode buttons, so an empty mode can be left. `src/gui/simulator/sim_trading_tab_surface.py, in placeholder_mode_buttons` |
| Clear Fleet and the two ways in | The buttons of the row above the exchange tabs, at the card's size. Clear Fleet shows while this mode holds a bot. `src/gui/simulator/sim_trading_tab_surface.py, in placeholder_way_in_buttons` |

### The venue page

Each venue sub-tab holds one exchange's page. Live's Privacy Mode, news line, Add Exchange button and DATA POOL STOPPED banner are not on this tab.

`yahoo` serves no class, so it seats nothing. Portfolio Battery files a non-crypto bot there unless another venue alone holds its tablet. Such a bot walks with no sub-tab and no row, so a run of such bots alone shows no Stop (`src/gui/simulator/sim_trading_tab.py, in SimTradingTab.add_exchange_tab`, `src/simulator/portfolio_battery.py, in plan_venue`).

| Control | What it does and what it reads |
| --- | --- |
| Venue sub-tabs (the exchanges the fleet names, the first seated) | A press shows that exchange, in both builds, and on the React page that can be an empty page, as [the asset class group](#the-asset-class-group-on-this-tab) says. The Qt build seats a venue on one layer: Stock for a broker in `EQUITY_VENUES`, Crypto for the rest. The React build seats it on each layer it serves, so Coinbase draws on all six. See [Live's row](../06-trading-tab.md#one-sub-tab-per-exchange). `src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES`, `src/gui/main_tabs/trading_tab_surface.py, in layer_exchanges` |
| Validation, Back Test, Portfolio Battery (the saved mode, else Validation) | Pick the run mode. The lit button names the mode in force. `src/gui/simulator/sim_exchange_tab_surface.py, in mode_style` |
| + New Bot | Opens the [Bot Wizard](#how-to-use-the-bot-wizard-on-this-tab) in any mode, in both builds. Finish holds one idle record in this mode's fleet. Neither of [Live's refusals](../06-trading-tab.md#one-sub-tab-per-exchange) applies. `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._create_bot`, `src/simulator/fleet_source.py, in FleetSource.create` |
| Data pool row | Holds nothing, and keeps the height of [Live's line](../06-trading-tab.md#one-sub-tab-per-exchange). `src/gui/simulator/sim_exchange_tab_surface.py, in DATA_POOL_ROW_TEXT` |
| Splitter handles | A drag shares the space between two panes, in both builds. `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._build`, `src/gui/web/sim_trading_tab.js, in Splitter` |

### The asset class group on this tab

A press moves the tab to that class's layer and keeps that class's rows (`src/gui/simulator/sim_trading_tab.py, in SimTradingTab.set_asset_class`). While the class keeps no row, the tab draws a note that reads No Crypto simulated bot to show, with that class's name (`src/gui/main_tabs/class_filter_tab.py, in ClassFilterTabMixin._draw_class_notes`).

In the Qt build the kept rows go to the venue's own page, on the Crypto or Stock layer. A Stock pair on a Crypto-layer venue lands on a page that is not on show. The Commodities, Forex, Indices and Futures / Perps layers seat no venue, so they draw no row (`src/gui/simulator/sim_trading_tab.py, in SimTradingTab.refresh_bots`).

In the React build each layer shows one venue, and a venue's page fills on the first layer showing it. A later layer showing that venue has an empty page (`src/gui/web/sim_trading_tab.js, in renderExchangePane`).

A row carries no class of its own, so its class comes from the venue. The venue's market recording names the pair, or the venue serves one class. A pair on a venue that serves several classes, with no recording of the pair, draws no row. The bot stays in the fleet, and a Scrumming bot stays in the panel's selector. An Extractor's symbol is `*/` and its base, which a recording does not name, so an Extractor on such a venue draws no row (`src/gui/main_tabs/class_filter_surface.py, in bot_class`, `src/gui/main_tabs/asset_class_surface.py, in symbol_class`).

### The bot tables

Both tables are Live's. The Scrumming table is Live's own class with three readings replaced (`src/gui/simulator/sim_bot_status_table.py, in SimBotStatusTable`).

| Scrumming Bots column | What differs from Live |
| --- | --- |
| Row press, column sort | A row press that changes the panel's bot also moves the Tablet chooser to that bot's tablet. On the React page the sort mark sits at the top of the label, where Live's sits at the bottom, and a scroll leaves the highlight on a row out of view, where Live's drops it. See [The bot tables](../06-trading-tab.md#the-bot-tables). `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._follow_bot_tablet`, `src/gui/web/sim_bot_status_table.js, in SortMark` |
| Round header dots | Nothing. See [The bot tables](../06-trading-tab.md#the-bot-tables). `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel.on_privacy_toggled` |
| Asset, Symbol | Nothing. Both builds open the site, as [Live's rows](../06-trading-tab.md#the-bot-tables) say. `src/gui/main_tabs/bot_status_table_surface.py, in open_in_browser`, `src/gui/simulator/sim_react_trading_tab.py, in SimVenue.answer` |
| Trades / Fills, Target | Nothing. See [The bot tables](../06-trading-tab.md#the-bot-tables). `src/gui/simulator/sim_bot_status_table.py, in SimBotStatusTable` |
| Value | Held units at the row's own last price, which a walk writes. No age check applies. See [The bot tables](../06-trading-tab.md#the-bot-tables). `src/gui/simulator/sim_bot_status_table.py, in SimBotStatusTable._display_price` |
| Target A15, Target A14 | The target at the rate of the A15 or A14 row in this table, with no 24-hour drift. It reads pending with no such row or with no price on that row, and it never reads Live's unlisted dash. See [The bot tables](../06-trading-tab.md#the-bot-tables). `src/gui/simulator/sim_bot_status_table_surface.py, in sim_target_denom_cell` |
| Ammo | Live's cell, over the row's own last price. See [The bot tables](../06-trading-tab.md#the-bot-tables). `src/gui/main_tabs/table_cells_surface.py, in TableCellsModel.ammo_cell` |
| Fire | A press on a running or paused bot writes one refusal line on the Trading Gate Activity and moves nothing. The button glows solid on a walk step whose fill went out, while the header counts that bot in TRADE NOW (`src/trading/zone_phase.py, in with_counts`). A stored record arms nothing, so Live's dashed and ceiling looks do not draw. See [The Fire button](../06-trading-tab.md#the-fire-button). `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._on_bot_fire`, `src/simulator/fleet_source.py, in row_status` |
| Detail button | Opens the [Bot Settings window](#how-to-use-the-bot-settings-window-on-this-tab). See [The bot tables](../06-trading-tab.md#the-bot-tables). `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._on_bot_detail` |

| Extractor Bots column | What differs from Live |
| --- | --- |
| Bot ID, Symbol, Mode, Trades, Pool, Liquid, Fire | Nothing, and a run walks no Extractor. See [The bot tables](../06-trading-tab.md#the-bot-tables). `src/gui/simulator/sim_extractor_bot_table.py, in SimExtractorBotTable`, `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._run_bots` |
| Row press | Nothing. Both builds select the row for the command bar, as [Live's](../06-trading-tab.md#the-bot-tables) does, and a Scrumming row press moves the bar back. `src/gui/simulator/sim_react_trading_tab.py, in SimVenue._select_extractor` |
| Detail button | Opens the [Bot Settings window](#how-to-use-the-bot-settings-window-on-this-tab) and selects the row for the command bar, in both builds. See [The bot tables](../06-trading-tab.md#the-bot-tables). `src/gui/simulator/sim_extractor_bot_table.py, in SimExtractorBotTable._on_detail`, `src/gui/web/sim_extractor_bot_table.js, in ActionButton` |

### The command bar

Each command acts on the selected row, as on [The command bar](../06-trading-tab.md#the-command-bar). With no row selected it logs "Select a bot first." This bar has no SHIFT form, connects to no venue and walks nothing (`src/gui/simulator/sim_trading_tab.py, in SimTradingTab._on_bot_command`).

On the React page the bar sends its press to the venue the page drew last, which is the last layer's venue on show. With seated venues that serve different layers, that can be a venue other than the one on show (`src/gui/web/sim_exchange_tab.js, in sendCommand`, `src/gui/web/sim_trading_tab.js, in mountExchanges`).

| Button | What differs from Live |
| --- | --- |
| Start | Moves the record to running, which lets the panel read its tablet. See [Live's row](../06-trading-tab.md#the-command-bar). `src/simulator/sim_bot_manager.py, in SimBotManager.start` |
| Pause | Moves the record to paused. See [Live's row](../06-trading-tab.md#the-command-bar). `src/simulator/sim_bot_manager.py, in SimBotManager.pause` |
| Stop | Moves the record to stopped. On a bot of the run in flight, it ends the run, a walk at the bar reached and a Validation before its next trade, and the report reads as stopped. See [Live's row](../06-trading-tab.md#the-command-bar). `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._stop_run`, `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._stop_battery` |
| Restart | Moves the record to stopped, then to running. See [Live's row](../06-trading-tab.md#the-command-bar). `src/simulator/sim_bot_manager.py, in SimBotManager.restart` |
| Delete | Asks Yes or No, as [Live's row](../06-trading-tab.md#the-command-bar) does. Yes drops the record from this mode's fleet. `src/simulator/sim_bot_manager.py, in SimBotManager.unregister` |

### The Indicator Voting Panel on this tab

The panel is a copy of Live's, and fed one reading the two fill the same table cells (`src/gui/simulator/sim_indicator_panel.py, in SimIndicatorVotingPanel`). It draws its header, its Timing row, its bars, its pillars and its figures as [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab) does, in both builds.

| Control | What differs from Live |
| --- | --- |
| Flip button: Replay, Indicators | Not on Live's panel. Replay shows the replay layer and Indicators brings the panel back. It sits first in the header on both layers. `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.flip_layer` |
| Bot selector (the fleet's Scrumming bots, the first) | Lists the Scrumming bots of the mode's fleet. A pick also moves the Tablet chooser. In the Qt build it also selects that bot's table row, and on the React page it does not. No Previous or Next button draws, and a Bot: label stands before it, at the header's one size and in the colour of the rest of the header. See [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab). `src/gui/simulator/sim_indicator_panel.py, in SimIndicatorVotingPanel.update_bot_list` |
| Timing row | Names the phase in the strategy's terms, as Live's does, with one bar filled to its printed percent. It measures from the walk's previous trade, and reads the band and the price the walk's newest step read, which each step's snapshot carries to the tab, and no reading before a walk (`src/gui/simulator/sim_trading_tab.py, in SimTradingTab._take_bot_stats`). It redraws with the bot rows after each step, so it follows the walk with no press on a bot (`src/gui/simulator/sim_trading_tab.py, in SimTradingTab._redraw_stats`). A walk arms no Minimum Opposing Trade Distance, so MOTD + BBEx turns green once the Scrumming Interval passes. A touch of the band, the step's own wick included, fires or holds as Live's touch does. Its trade now words follow the ZONE count the walk's snapshots carry, and none shows for a bot the walk stopped (`src/trading/zone_phase.py, in bot_count`). See [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab). `src/simulator/back_test.py, in tape_meter`, `src/simulator/back_test.py, in stats_snapshot` |
| Votes | Read the last 300 candles of a tablet at the bot's own timeframe, while the bot is running or paused, at the weights your settings hold now. Every voter but the Z-Score reads the newest 100 of them, and the Z-Score also reads the turns of the whole tablet, found once a tablet (`src/gui/main_tabs/simulator_tab_surface.py, in tablet_turns`). The repository's tablets are 5m, so a bot at the wizard's 1h start value reads none. `src/gui/simulator/sim_trading_tab_surface.py, in ivp_feed` |
| TF column, Comp | A phantom's row needs a tablet at the phantom's timeframe. With 5m tablets the bot's own row draws alone, and Comp reads no phantom. See [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab). `src/gui/simulator/sim_trading_tab_surface.py, in ivp_feed` |
| Bars | Each voter's bar and the Net and Comp pillars draw from a centre line across the middle of their space, and the Conf pillar fills up from its base, as on Live's panel, in both builds. Each takes its own reading's colour. See [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab). `src/gui/simulator/sim_indicator_panel.py, in CollatedPillarsWidget`, `src/gui/web/sim_indicator_panel.js, in Pillar` |
| Staleness label | Names the age of the votes, the tablet's last day and the weights note. With no votes, the React page names the cause and the Qt build hides the label. See [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab). `src/gui/simulator/sim_indicator_panel.py, in SimIndicatorVotingPanel.show_no_data` |
| Rate strip | A15 and A14 rates from the fleet's own rows, and a dash with no such row. See [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab). `src/gui/simulator/sim_trading_tab_surface.py, in rate_snapshot` |
| Privacy dot | The Qt build masks the selector text as Live's does, and its dot shows the state by colour where Live's shows a glyph. On the React page the press reaches nothing. See [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab). `src/gui/simulator/sim_indicator_panel.py, in SimIndicatorVotingPanel._apply_privacy_mask`, `src/gui/web/sim_indicator_panel.js, in renderPanel` |
| BB, VTX, MACD, SRsi, Ichi, Vol, Sling, ADX, STrd, ZSc, KER, RSI, Net, Conf, Locks line | Nothing. See [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab). `src/gui/simulator/sim_indicator_panel.py, in SimIndicatorVotingPanel` |

`src/gui/simulator/sim_indicator_panel.py, in CollatedPillarsWidget`

```python
fill_top, fill_bottom = ivp.fill_edges_px(
    one.get("signed_share"), one.get("line_share"), top, base
)
```

### The replay layer

The flip button's Replay face swaps the panel for this layer.

| Control | What it does and what it reads |
| --- | --- |
| Tablet chooser (the tablets the mode reads, the selected bot's, else the newest) | Lists every tablet the mode reads, then each held market with no tablet at the size its bot reads, marked no tablet. Each venue's items sit under its own heading, which cannot be picked, in both builds. A bot that names no venue adds no market. A bot pick moves it to that bot's tablet. After a run it takes the tablet of the bot with the run's last fill. With no such bot it takes the selected bot's tablet, else the newest. `src/gui/main_tabs/simulator_tab_surface.py, in tablet_choices`, `src/gui/main_tabs/simulator_tab_surface.py, in default_tablet_key` |
| Retrieve Tablet, Update Tablet | Reads Retrieve for a market with no tablet and Update for one with a tablet. A press fetches the chosen item's missing candles from that market's own venue and appends them to the tablet: its public candles with no key, the minute record of Robinhood's own prices, or a broker's signed-in connector. A size the venue does not document, a broker with no connector signed in and a venue with no candle reader each refuse before any request, and the line names why. Each read draws a block naming its venue on the API Interaction Log, the minute record makes no call, and the first refusal ends the fetch. With no item chosen, the Qt button greys, and on the React page a press writes one line. `src/simulator/back_test.py, in adapter_for`, `src/trading/stone_tablets/fetcher.py, in adapter_builder` |
| Figures line | Names the shown bot, its scrum and fold pairs, their mean and median distance and, after a Portfolio Battery, its improvement over HODL. After a Validation the pairs read 0 and the distances a dash. It reads no run while no fill of that bot matches the tablet's timeframe. After a walk a 1h bot over a 5m tablet reads no run, and so does the layer after Run Every Portfolio, which holds no bot. `src/gui/main_tabs/simulator_tab_surface.py, in fills_for`, `src/gui/main_tabs/simulator_tab_surface.py, in trade_pairs`, `src/gui/main_tabs/simulator_tab_surface.py, in improvement_for` |
| VWAP window | Draws the close and the VWAP over the tablet's last 100 candles. `src/gui/main_tabs/simulator_tab_surface.py, in vwap_payload` |
| Stone Tablet Playback window | Draws those candles and marks the shown bot's fills: the bot with the run's last fill, else the selected bot, else the lowest id on that market. A fill marks when its timeframe matches the tablet's and its time is a candle's stamp in the window. A Validation fill keeps its own time, so it marks on an exact stamp alone. Each mark is the fill's hermetic character, a twentieth of the window tall and whole inside it, drawn by the function the Charts tab draws with. `src/gui/main_tabs/simulator_tab_surface.py, in mark_shapes`, `src/simulator/validation.py, in rerun_trade`, `src/gui/native_chart.py, in paint_mark` |

### The two log panes

| Control | What differs from Live |
| --- | --- |
| Trading Gate Activity | The same pane as [Live's](../06-trading-tab.md#the-two-log-panes), with no gate lights. A walk's trade line carries its candle's time and a Validation trade line its fill's time, and each run adds its own lines. `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.log_trade`, `src/gui/simulator/sim_status_log.py, in SimStatusLog.log` |
| Pause Console, Resume Console | The same hold and buffer as [Live's](../06-trading-tab.md#the-two-log-panes), and both presses work in both builds. On the React page a trade line held during the pause stops Resume Console at that line: it and the held lines after it are lost. `src/gui/simulator/sim_status_log.py, in SimStatusLogModel.log_at`, `src/gui/main_tabs/status_log_surface.py, in StatusLogModel.resume` |
| API Interaction Log | The same block as [Live's](../06-trading-tab.md#the-two-log-panes), and it takes two entries: one per Stone Tablet call and one per Generate From YTD read. Any other entry is refused. `src/simulator/sim_api_log.py, in SimApiLog.record` |
| Pause API Log, Resume API Log | Both presses work in both builds. The Qt build holds as [Live's](../06-trading-tab.md#the-two-log-panes) does, and a full buffer drops the oldest. On the React page a full buffer drops the newest. `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._on_api_event`, `src/gui/main_tabs/trading_tab_surface.py, in ApiPauseBuffer.hold` |

### The header strip with Sim in front

The strip reads the fleet of the mode in force and repaints as [Live's strip](../06-trading-tab.md#the-header-strip) does (`src/gui/main_window.py, in MainWindow._refresh_header_strip`). No walk stamps a record with a venue reading, so the cells that need one read a dash until a held record brings its stamp from Live.

| Cell | What it reads with Sim in front |
| --- | --- |
| SPENDABLE | Under Validation and Portfolio Battery, the sum of the held Target Balances. Under Back Test, the highest cash a held record carries, and a walk writes none. A dash until cash or positions read above zero, as on Live. `src/gui/main_tabs/simulator_tab_surface.py, in fleet_aggregate`, `src/gui/main_tabs/header_strip_surface.py, in profits_payload` |
| LOCKED | Each bot's units at its own price, else its stored position value, summed. A dash until cash or positions read above zero, as on Live. `src/simulator/fleet_source.py, in aggregate_stats`, `src/gui/main_tabs/header_strip_surface.py, in profits_payload` |
| MATURE | A dash until a held record carries a venue stamp. `src/simulator/fleet_source.py, in aggregate_stats` |
| AMMO TOTAL, BUYERS, SELLERS | A dash in both builds, because the strip reads no fleet rows from this tab. `src/gui/main_window.py, in MainWindow._fleet_rows` |
| QUINT | A dash with no dot, as on Live, until the Quint chain and its token are live. `src/gui/main_tabs/header_strip_surface.py, in KPI_COLUMNS` |
| FOLD TRANCHES, STACK TRANCHES, TOTAL TRANCHE BUDGET | The three budgets over the held records' saved Fold and Stack Tranches, each at its record's quote rate. FOLD TRANCHES draws red while it is over the cash SPENDABLE reads here. `src/simulator/fleet_source.py, in aggregate_stats` |
| TOTAL A15, TOTAL A14 | SPENDABLE plus LOCKED as read here, divided by the price a held record gives that coin, the rate this tab's Target columns divide by. A dash while no held record holds that coin. `src/gui/main_tabs/simulator_tab_surface.py, in fleet_aggregate` |
| TOTAL and a currency's code | The Settings currency alone, because the sim fleet reads no portfolio scan. A currency other than the dollar draws a dash, and the mouse-over says so. `src/gui/main_tabs/header_strip_surface.py, in local_rate` |
| P/L 1 HOUR, P/L 1 DAY, P/L 1 WEEK, P/L 1 MONTH, P/L 1 YEAR, P/L YTD | A dash, because the sim fleet publishes no P/L by window, and the mouse-over says so (`src/gui/main_tabs/header_strip_surface.py, in pnl_notes`). |
| SCRUMMED, FOLDED | The fleet's sum of this year's dollars, and the sum of lifetime dollars while that reads zero. A walk writes lifetime dollars. `src/simulator/fleet_source.py, in aggregate_stats` |
| ACCUMULATED | A dash. The sim fleet publishes no such figure. `src/gui/main_tabs/header_strip_surface.py, in COUNTER_CARDS` |
| TRADE NOW, WAITING, OUTSIDE | The walk's running Scrumming bots, each by the ZONE count its newest step's snapshot carries, counted as Live's are. The walk's end stops each bot, so none counts after it. `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.aggregate` |
| TRADES | The sum over the held records. `src/simulator/fleet_source.py, in aggregate_stats` |
| EXCHANGES | Venues seated on the Crypto layer. `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.exchange_count` |
| ERRORS | The sum over the held records. A press opens the Error Log over the live fleet and not this one. `src/simulator/fleet_source.py, in aggregate_stats`, `src/gui/main_window.py, in MainWindow._build_error_log_dialog` |
| BOTS | Held bots reading running. `src/simulator/fleet_source.py, in aggregate_stats` |
| Round cell dots | Live's dots. See [Live's strip](../06-trading-tab.md#the-header-strip). `src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_header_strip` |

## How to read a run

### The gate-latch criterion

Validation's criterion is that the rerun's gate lights and both armed flags read as the recorded row's did. Profit and a trade count play no part (`src/simulator/validation.py, in RowComparison.latches_identically`). The ADX, Efficiency Ratio and Z-score gates carry no light, and a rerun passes them (`src/simulator/validation.py, in rerun_context`). The run's verdict lines give two counts, the reruns that latched identically and the gate lights that agreed, and no word of pass or fail. With no row compared, one line says so (`src/simulator/validation.py, in verdict_lines`).

The recorded row is the one nearest the trade within five minutes, so it can sit on another candle (`src/simulator/validation.py, in nearest_gate_row`).

A bot imported from Live matches gate rows by its own id. Any other bot matches on exchange and symbol (`src/simulator/validation.py, in _validate`).

### The replay with a holding

A Validation run ends with one replay for each bot. The replay reads the bot's tablet at each candle close over the newest 288 candles. At each read it runs the bot's own scrum and fold chains (`src/simulator/holding_replay.py, in tab_replays`).

The replay carries a holding. At the first read the holding is worth the bot's Target Balance. The bot's last recorded scrum or fold before that read sets the side and the pivot price that the Minimum Opposing Trade Distance reads. At each read the Target Delta picks the chain. The Scrumming Interval holds a delta under it. The Minimum Opposing Trade Distance holds a trade until price moves far enough from the pivot. A chain that fires fills at the candle's close and re-zeroes the holding there.

`src/simulator/holding_replay.py, in Holding.fill`

```python
self.units = self.target_usd / float(price)
self.last_side, self.pivot_price = side, float(price)
```

One line for each bot names the opening holding and the bot's last trade. It also counts the sales and buys the replay made, and the recorded automatic trades it fired within one candle of. A recorded trade is automatic when its action is SCRUM, CARTRIDGE_SCRUM, FOLD or CARTRIDGE_FOLD. A bot imported from Live matches its trades by its own id, and any other bot by its symbol (`src/simulator/holding_replay.py, in replay_line`).

The same replay runs over a window from the command line, `python -m src.simulator.holding_replay`. It takes each bot's Target Balance from the gate log reading nearest the window's start. It takes the Scrumming Interval and the fee from the same gate log, and the trades from the trade log. A run with `--stood-down` adds a pass that reads each chain with the interval and the opposing distance passed. A run with `--changes` adds the TA report's seven changes and a null change, each over the same reads (`src/simulator/holding_replay.py, in variants_for`).

A run with `--twins` replays four gate-chain changes in each pass and counts, for each, the reads whose decision moved on each side, the reads where another gate's holds moved, and the bots that end the window holding fewer or more units.

Code: `src/simulator/holding_replay.py, in TWIN_CHANGES`; `src/simulator/holding_replay.py, in bot_variants`

### Which markets a run can walk

Each bot trades under a unit rule, fractional or whole, read from one table by class and venue. A bot whose class and venue hold no row walks nothing. Back Test names it on the Trading Gate Activity. Portfolio Battery names it in `diagnostics.log` and counts its asset on one Trading Gate Activity line (`src/simulator/back_test.py, in cited_rule_for`, `src/trading/scrumming/sizing.py, in CITED_UNIT_RULES`).

Where the market recording holds the venue's size step for the pair, a walk floors each order onto that step, and a recorded minimum amount refuses an order under it. A whole-unit rule overrides a fractional step, and a recorded minimum with no step leaves the sizing to the unit rule. With neither recorded, the unit rule sizes the order (`src/trading/scrumming/sizing.py, in sized_order`). A Back Test writes one line for each bot it walks, naming the recorded figures where either is held and the unit rule otherwise (`src/simulator/back_test.py, in rule_source_line`). A walk needs at least 30 bars, and a bot with no bar at its timeframe walks nothing (`src/simulator/back_test.py, in walk`).

A recorded minimum cost refuses no order in a walk. Live refuses a sale or a fold under it before it calls the venue (`src/trading/bot_container.py, in BotContainer.guarded_place_order`).

### What a run writes

| Output | What it holds |
| --- | --- |
| Trading Gate Activity | One line per fill a walk makes or a Validation reruns, and the run's start and end lines. A walk adds progress lines, and a Validation adds none. A Validation's end adds one replay line for each bot. `src/gui/simulator/sim_trading_tab_surface.py, in trade_line`, `src/simulator/validation.py, in ValidationRun.lines` |
| The bot rows | A walk writes each bot's figures into its record, once per two seconds on screen. Validation and Back Test leave their bots stopped. Under Portfolio Battery a walk's end stops its bot, a bot that walked nothing keeps its state, and Run Every Portfolio clears each fleet. `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._take_bot_stats`, `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._battery_portfolio_finished` |
| Trade parity report | One Markdown file and one JSON file under `reports/simulator` in the log folder, named for the mode, the subject, the span and the time. The Trading Gate Activity names it. Run Every Portfolio writes one pair per portfolio and one summary pair. A pass that raises writes a partial report where it can, and the Trading Gate Activity gets the failed line in place of the report's name. `src/simulator/parity_report.py, in report_name`, `src/simulator/parity_report.py, in write_partial` |
| The sim bucket | `trade.log`, `voting.log`, `diagnostics.log` and one `gate/<exchange>/<sector>/gate.log` under `sim` in the log folder. `src/simulator/sim_bus.py, in sim_log_paths` |
| The sim signal file | `signals/session.jsonl` under `sim`. A run's worker thread sends its signals here, the Trading Gate Activity names the path at the start, and the main signal file gains one row at the end. `src/simulator/sim_bus.py, in routed_run` |
| The sim fleet file | `sim_fleet.json` under `sim`, with each mode's fleet, wires and wire ledgers. `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._hold_run_wires`, `src/simulator/fleet_source.py, in FleetSource.save` |

### Where the data comes from

| Source | What it is |
| --- | --- |
| Stone Tablets | Stored candles by asset, size, year and exchange, tracked in the repository's `stone_tablets` folder. 5m serves every size from 5m to 1d by rollup, and 1m and 1w keep tablets of their own. A frozen build reads `.acervator/stone_tablets` in your home folder instead. Validation and Back Test read these. `src/trading/stone_tablets/storage.py, in _tablet_root`, `src/trading/stone_tablets/registry.py, in OWN_TIMEFRAMES` |
| RA-StoneTablets | The portfolios' own history in `.acervator_ra_tablets` in your home folder: 5m for crypto and 1d for the rest. Portfolio Battery reads these, and first fetches missing crypto candles from the chosen venue. `src/trading/stone_tablets/ra_paths.py, in RA_STONE_TABLETS_DIR`, `src/simulator/portfolio_battery.py, in retrieve_tablets` |
| The recorded gate log | Live's gate rows, read only. Validation compares against them. `src/simulator/gate_log_source.py, in GateLogSource` |
| The recorded trade log | Live's trade log, read only. Validation's replay takes each bot's recorded trades from it. `src/simulator/holding_replay.py, in recorded_trades` |
| Saved live fleet | The live fleet file, read only, for Import Live Fleet. `src/simulator/fleet_source.py, in FleetSource.stored_records` |

### The Stone Tablets kept current

At the end of every boot, each 5m tablet gains every closed candle its own venue holds that it lacks (`src/trading/stone_tablets/catch_up.py, in catch_up_after_boot`). The catch-up starts when the fleet start reads done or cancelled, or when the step after the splash starts no fleet. It takes the venues one at a time (`src/trading/stone_tablets/catch_up.py, in TabletKeeper._catch_up_each`). Each venue's tablets read that venue's own candle reader: its public candles with no key, Robinhood's minute record, or a broker's signed-in connector. The first pass brings every tablet to the newest closed candle. Coinbase and Robinhood's minute record answer every step of a window. On those two, a second pass fills the holes inside each tablet and the stretch back to 1 April 2026. A market the fleet trades in a quote `TABLET_QUOTES` names, with no tablet on its venue, gains one, filled from 1 April 2026. The header's CYCLES count from these tablets (`src/trading/stone_tablets/fetcher.py, in YTD_START_MS`). A 1m or 1w tablet gains candles only when a back test or a Retrieve press asks for them.

On each venue the catch-up waits five times the venue's own pace between two requests (`src/trading/stone_tablets/catch_up.py, in PublicCandleAdapter`). On Coinbase that is one request each half second at most. It sends a request only while no trading call waits or runs. It sends it on its own thread, so no trading call waits on it. The first refused or throttled reply, or a request that gets no answer, ends that venue's catch-up until the next boot. The next venue still runs. A market the venue does not list answers 404, a request it calls bad answers 400, and the catch-up goes on to the next tablet.

While the program runs, the tablet of each market the fleet trades gains each 5m candle as it closes. The candle comes from the fetch the bot already makes, so the tablet makes no venue call for it.

No recorded candle changes. A write copies the stored bytes of every row and adds the new rows beside them. Each span Coinbase or Robinhood's minute record answered is kept in `ANSWERED.json` beside the MANIFEST. A step inside an answered span with no candle is a gap the venue holds no candle for, and no catch-up asks for it again.

From the source tree the program keeps the tracked `stone_tablets` folder current, and a frozen build keeps the folder in your home folder. The Console tab shows the start of each catch-up, its outcome, and a failed request.

The command `python -m src.trading.stone_tablets.fetcher catch-up` runs the same catch-up once over the tracked folder, venue by venue, and prints each tablet's reach and each venue's requests. The manual's evidence fetch, `python -m tools.build_product_manual --fetch-candles`, runs it before it fills its candle cache, and only over the tracked tablets of the markets the manual's charts read. Those tablets reach the newest closed candle each time the evidence is rebuilt. Every other tracked tablet keeps the candles it holds, so the repository grows only by the charted markets' candles.

`src/trading/stone_tablets/catch_up.py, in PublicCandleAdapter`

```python
# src/trading/stone_tablets/catch_up.py
CATCH_UP_SHARE: int = 5
MARGIN_STEPS: int = 1
PASSED_STATUSES: frozenset[int] = frozenset({BAD_REQUEST_STATUS, NOT_LISTED_STATUS})
WINDOW_ANSWER_VENUES: frozenset[str] = frozenset({"coinbase"})
TABLET_QUOTES: tuple[str, ...] = ("USD", "USDC")

# in PublicCandleAdapter.__init__
self.chunk_limit = max(1, inner.chunk_limit - 2 * MARGIN_STEPS)
self.spacing_s = CATCH_UP_SHARE * float(inner.chunk_sleep_s)

# each venue in turn: TabletKeeper._catch_up_each
for venue in catch_up_venues(registry, fleet):
    adapter = venue_adapter(
        venue,
        PublicCandles(venue, self._connectors, self._schedule),
        ready=lambda: self._turn_ready(registry),
    )

# the signed-in connectors a broker's catch-up reads: main.py, in main
get_keeper().hold_connector_source(
    lambda: dict(getattr(crypto_window, "_exchange_connectors", {}) or {}),
    crypto_window._schedule_async,
)

# the end of boot: main.py, in main
_splash._on_finished_callback = catch_up_after_boot(
    _splash._on_finished_callback,
    bus,
    _start_all.TOPIC,
    _start_all.BEGIN,
    (_start_all.DONE, _start_all.CANCELLED),
    _trading_connectors,
)

# each closed candle: src/exchange/data_pool.py, in MarketDataPool.get_or_fetch_ohlcv
note_closed_candles(
    exchange_id, symbol, timeframe, candles or [], time.time()
)

# the evidence fetch: tools/build_product_manual.py, in catch_up_charted
_, labels = labelled_exports(evidence_dir)
return run_catch_up(TABLETS_DIR, frozenset(labels))
```

### The YTD trade files

One file holds one exchange, one symbol and one year, and a manifest beside the files lists them. Each row holds a fill's id, time, side, amount, price, cost, fee and fee currency (`src/exchange/ytd_trade_store.py, in YtdTrade`).

A gap record marks a year the export covers with no trade for a symbol, and the covered days before that symbol's first row and after its last. A quiet stretch between two trades writes no gap (`unreached/exchange/ytd_csv_import.py, in _store_year`, `unreached/exchange/ytd_csv_import.py, in _edge_gaps`).

The import reads an exchange's export through that exchange's column map. A map exists for Coinbase, and an exchange with no map is refused by name (`unreached/exchange/ytd_csv_import.py, in export_map_for`). Nothing in the running program calls the import (`unreached/exchange/ytd_csv_import.py, in import_ytd_csv`). The Sim tab reads the files through one reader, which writes no trade file (`src/simulator/ytd_trade_source.py, in YtdTradeSource`).

## How to use the Bot Wizard on this tab

The wizard's title reads Create Auto Trader. The Qt build draws `SimBotCreationWizard` and the React build draws `SimBotWizardReactDialog`, through `src/gui/variant_surface.py, in surface_class`. Finish holds a record, and the bot stays idle. Its walk matches [Live's walk](../06-trading-tab.md#the-walk-through-the-wizard), apart from the rows below.

### What differs from Live's wizard

| Part | What differs from Live |
| --- | --- |
| Trading Mode page: Accumulation Trading (Scrumming), Base Currency Extractor (Multi-Target) | The Qt build offers these two on each class. The React build offers Crypto Scrumming and the same Extractor on each class. See [Live's page](../06-trading-tab.md#trading-mode-page). `src/gui/simulator/sim_bot_wizard.py, in SimModeSelectionPage`, `src/gui/simulator/sim_react_bot_wizard.py, in SimBotWizardReactDialog.model` |
| Select Asset Pair page: Exchange | Lists the venues seated on the Crypto layer, then each venue a tablet names. See [Live's row](../06-trading-tab.md#select-asset-pair-page). `src/gui/simulator/sim_bot_wizard_surface.py, in wizard_exchanges`, `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._create_bot` |
| Select Asset Pair page: Base Currency | Both builds list the seven declared legs, where Live adds any other leg the venue quotes. See [Live's row](../06-trading-tab.md#select-asset-pair-page). `src/gui/simulator/sim_bot_wizard.py, in SimAssetSelectionPage`, `src/gui/web/sim_bot_wizard.js, in comboItems` |
| Select Asset Pair page: Target Asset | Lists each tablet's asset under each base currency, and no venue is called. A seated venue with no tablet lists nothing in the Qt build and its recorded crypto markets in the React build. A tablet row carries no volume, so the list keeps the tablets' order with no volume label. The Qt list marks no market as untradeable, and with no pair it reads No pairs found. See [Live's row](../06-trading-tab.md#select-asset-pair-page). `src/gui/simulator/sim_bot_wizard_surface.py, in tablet_markets`, `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.on_exchange_changed` |
| Select Asset Pair page: Status line | The Qt line counts the pairs, where Live's also counts those that cannot carry a bot. See [Live's row](../06-trading-tab.md#select-asset-pair-page). `src/gui/simulator/sim_bot_wizard.py, in SimAssetSelectionPage._filter_assets` |
| Information button | Nothing. See [Live's row](../06-trading-tab.md#select-asset-pair-page). `src/gui/simulator/sim_bot_wizard.py, in SimAssetSelectionPage._show_info` |
| Extractor Pool page: Exchange, Pool Base Currency, Alternate pair list | The same venue list. The alternate pair list reads the tablet's markets. In the React build a seated venue with no tablet lists its recorded crypto markets when the asset page loaded them, else none. See [Extractor rows](../06-trading-tab.md#extractor-rows). `src/gui/simulator/sim_bot_wizard.py, in SimExtractorPoolPage`, `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.on_pool_exchange_changed` |
| Extractor Pool page: Status line | Counts the alternate pairs. `src/gui/simulator/sim_bot_wizard.py, in SimExtractorPoolPage` |
| Whole-Unit Market group, Contract Expiry group: Open Position At, Expiry Close, Expiry Lead Mode, Lead Fraction, Lead Days, Expiry Horizon | The Qt build draws neither group. The React build draws each on Live's rule, and Finish stores their values, which no walk reads. See [Live's rows](../06-trading-tab.md#whole-unit-market-and-contract-expiry-rows). `src/gui/simulator/sim_bot_wizard.py, in SimTradingParamsPage`, `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.set_market_groups` |
| Unit lines | Neither build draws them. See [Live's row](../06-trading-tab.md#scrumming-settings-rows). `src/gui/simulator/sim_bot_wizard.py, in SimTradingParamsPage` |
| Finish on a market no bot can trade | The Qt build takes the market. The React build keeps the wizard open, and its line shows the bare word `market_untradeable`. See [Live's row](../06-trading-tab.md#the-walk-through-the-wizard). `src/gui/simulator/sim_bot_wizard.py, in SimBotCreationWizard`, `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.finish` |
| Phantom Bots page, Next | The Qt build asks no API load box. `src/gui/simulator/sim_bot_wizard.py, in SimPhantomConfigPage.validatePage` |
| Pre-flight check | None runs. See [Live's row](../06-trading-tab.md#the-walk-through-the-wizard). `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._create_bot` |
| Parent check | Live's rule, over this mode's fleet. See [Live's row](../06-trading-tab.md#the-walk-through-the-wizard). `src/gui/simulator/sim_bot_wizard_surface.py, in extractor_parent_refusal` |

### What a run reads from the wizard's rows

Each row below holds Live's range and start value, and its link goes to Live's rows. A walk reads a bot's record through a shorter list than a live bot does, so most rows store a value that no walk reads (`src/simulator/fleet_source.py, in SimBot`, `src/simulator/back_test.py, in tape_context`).

| Rows | In a Back Test walk |
| --- | --- |
| Target Balance, TA Timeframe, Opposing Trade Interval, Trading Fee %. See [Scrumming Settings rows](../06-trading-tab.md#scrumming-settings-rows) | Read. The interval sets the Target Delta a scrum needs and, with the fee, the buy-back distance, which leaves out Band Travel. The opposing-distance gates pass on each bar, so a scrum has no such distance. The fee is the box's figure, and a box of 0 reads as 0.6. `src/simulator/back_test.py, in apply_fold`, `src/simulator/back_test.py, in tape_context` |
| Landing Strip Candles, BB Tolerance. See [Scrumming Settings rows](../06-trading-tab.md#scrumming-settings-rows) | Read for the band reading. `src/simulator/validation.py, in bb_reading` |
| BB Proximity Boost, Landing Strip Boost. See [Scrumming Settings rows](../06-trading-tab.md#scrumming-settings-rows) | Read for the zone's wait: each raises the bar the vote must reach to hold a trade inside the zone. `src/simulator/back_test.py, in tape_context` |
| Max Target Growth %. See [Scrumming Settings rows](../06-trading-tab.md#scrumming-settings-rows) | Read for the cycle cap, over the share of each fold's Surplus that the Fold Tranches below the walk's VWAP pay. The walk's VWAP opens at its opening fill, and a buy moves it and a sale keeps it. `src/simulator/back_test.py, in grow_target` |
| BB Tolerance zone. See [Advanced Scrumming rows](../06-trading-tab.md#advanced-scrumming-rows) | Read for the band gate and the released gates; Detect Threshold and BB Midline Gate are retired. `src/simulator/back_test.py, in tape_context` |
| SCRUM requires bullish TA, SCRUM holds in sustained uptrend, SCRUM defers to higher-TF bullish, FOLD requires bearish TA, FOLD defers to higher-TF bearish. See [Strategy Gate Flags rows](../06-trading-tab.md#strategy-gate-flags-rows) | Read. `src/simulator/back_test.py, in tape_context` |
| Enable Position Ceiling, Ceiling Multiple. See [Risk Controls rows](../06-trading-tab.md#risk-controls-rows) | Read for the fold taper. `src/simulator/back_test.py, in fold_taper` |
| Enable Phantom Bots, Timeframe boxes. See [Phantom Bots rows](../06-trading-tab.md#phantom-bots-rows) | Read. A walk runs one phantom at most, on the highest stored timeframe, as a live bot does, or on the next length above its own with none stored. The phantom is the walk's own candles rolled up to that length. A length the walk cannot roll up to, such as 1w or one that is not a whole multiple, builds no phantom, and the gates read no bias from it. `src/simulator/back_test.py, in phantom_timeframes_for`, `src/simulator/back_test.py, in phantom_tapes` |
| Order Visibility, Split Distance, Tranche Count, Spacing. See [Trading Parameters rows](../06-trading-tab.md#trading-parameters-rows) | Stored and not read. A walk sells in one piece, with no ladder. `src/simulator/back_test.py, in apply_scrum` |
| Stack Mode. See [Trading Parameters rows](../06-trading-tab.md#trading-parameters-rows) | Read for one bot line. A walk opens no Stack Tranche, and each of its folds on a bot whose record holds Stack Mode on writes FOLD STACK NOT OPENED saying so. `src/simulator/back_test.py, in walk` |
| Max Entry Price, Min Entry Price. See [Scrumming Settings rows](../06-trading-tab.md#scrumming-settings-rows) | Stored and not read. A walk's sale queues one Fold Tranche per lot it sells from, carrying every dollar the sale leaves after the fee and the wires. `src/simulator/back_test.py, in apply_scrum` |
| Read Rate, Band Travel. See [Advanced Scrumming rows](../06-trading-tab.md#advanced-scrumming-rows) | Stored and not read; Fire Threshold is retired. A walk evaluates each bar from the 30th on. `src/simulator/back_test.py, in evaluations_expected` |
| Hedge Rebalance Active, Hedge Balance. See [Hedge Rebalance rows](../06-trading-tab.md#hedge-rebalance-rows) | Stored and not read. `src/simulator/fleet_source.py, in SimBot` |
| Soft CB Threshold, Hard CB Threshold, Soft CB Cooldown. See [Circuit Breakers rows](../06-trading-tab.md#circuit-breakers-rows) | Stored and not read. Neither breaker blocks a gate in a walk. `src/simulator/back_test.py, in tape_context` |
| Max Cartridge Size, Smart Cartridge, Smart Ceiling. See [Circuit Breakers rows](../06-trading-tab.md#circuit-breakers-rows) | Stored and not read, so a walk makes no calibrating fold. `src/simulator/fleet_source.py, in SimBot` |
| Enable Detonation, Detonation TF, Min Confidence. See [Risk Controls rows](../06-trading-tab.md#risk-controls-rows) | No walk reads them. While Enable Detonation is on, the Fire button's mouse-over can name them. `src/simulator/fleet_source.py, in row_status`, `src/gui/main_tabs/bot_status_table_surface.py, in risk_lines` |
| Candles to lock. See [Phantom Bots rows](../06-trading-tab.md#phantom-bots-rows) | Stored and not read. `src/simulator/sim_bot_view.py, in PhantomLock` |
| Chunk size (USD), Artillery size (USD), Watch list top-N, Watch list refresh, Exit %. See [Extractor rows](../06-trading-tab.md#extractor-rows) | Stored, and no run walks an Extractor. `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._run_bots` |

The wizard and the Settings tab offer no Scrum Fold Ratio, BB Bullseye Check or Aggressive Trading row, and a saved bot that holds one of them loads without it (`src/trading/container/config.py, in _sanitize_deprecated_kwargs`).

A Portfolio Battery walk reads the same rows of a held bot. A bot it generates walks on built-in values, and a non-crypto bot walks 1d, 1w and 1M whatever its TA Timeframe (`src/simulator/portfolio_battery.py, in generated_bot`, `src/simulator/portfolio_battery.py, in bot_timeframes`).

## How to use the Bot Settings window on this tab

The Detail button opens this window over one stored record. A Scrumming bot's window carries Status, Settings, Fold Tranches, Stack Tranches, Bot Swarm, Market Inspector and Phantom Bots, and an Extractor's carries Status, Settings and Positions Held, as [Live's window](../06-trading-tab.md#how-to-use-a-running-bot) does (`src/gui/simulator/sim_bot_detail.py, in SimBotDetailDialog`). The window shows the record and changes nothing: each write it tries is refused (`src/simulator/sim_bot_view.py, in SimBotView`).

| Control | What it does and what it reads |
| --- | --- |
| Apply Changes | Greys until a row moves. A press refuses each pending change, and the record keeps its values. See [Live's row](../06-trading-tab.md#the-windows-own-buttons). `src/gui/simulator/sim_bot_detail.py, in SimBotDetailDialog._apply_changes` |
| Pending line | Names the fields waiting for Apply, then reads Refused, with the count. See [Live's row](../06-trading-tab.md#the-windows-own-buttons). `src/gui/simulator/sim_bot_detail.py, in SimBotDetailDialog._mark_changed` |
| Close | Closes the window and drops unapplied edits, as [Live's](../06-trading-tab.md#the-windows-own-buttons) does. `src/gui/simulator/sim_bot_detail.py, in SimBotDetailDialog._setup_ui` |
| Prev, Next | Walk the bots of the same exchange and keep the tab, where [Live's](../06-trading-tab.md#the-windows-own-buttons) walk every bot. Ctrl+Left and Ctrl+Right do the same, Qt build only. On the React page Fold Tranches, Stack Tranches and Phantom Bots open empty after Prev or Next, until a tab press redraws them. `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._on_bot_detail`, `src/gui/simulator/sim_bot_detail.py, in SimBotDetailDialog._setup_ui`, `src/gui/web/sim_bot_live_settings.js, in mountPage` |
| Status tab | Read-only: the record's trades, open orders, price, uptime and last error. Realised P/L reads a pending dash until the record brings a venue figure from Live, and Unrealised P/L, Avg Entry, Cost Basis Total and Fees Paid draw only then. See [Live's row](../06-trading-tab.md#the-windows-other-tabs). `src/gui/simulator/sim_bot_detail.py, in SimBotDetailDialog._create_status_tab` |
| Settings tab, the wizard's rows | Show the record's values, and Apply refuses a change. A stored Trading Fee % of 0 draws 0.60. On both pages the TA Timeframe box lists the venue's own lengths, and on the React page a stored length outside them draws 1h. After a refused Apply, a box keeps the typed figure until the window reopens. Neither build draws the Expiry rows. The note that changes take effect at Apply is Live's text. `src/gui/simulator/sim_settings_tab.py, in SimSettingsTabMixin`, `src/gui/main_tabs/live_settings_tab_surface.py, in timeframe_index`, `src/gui/main_tabs/live_settings_tab_surface.py, in bot_market_expires` |
| Live target, Standing surplus, Cycle growth budget, Over-cap tranches, Target A15, Target A14 | Show the record's figures, as [Live's rows](../06-trading-tab.md#rows-only-a-running-bot-shows) do. A record with no stored anchor reads anchor $0.00, with the whole target as accrued. The two target rows read the fleet's own rates, with no 24-hour gap and no 5-second repaint. `src/gui/simulator/sim_settings_tab.py, in SimSettingsTabMixin._refresh_target_denom_rows` |
| Profit Folding Active | Shows the stored value. A walk reads it, and Apply refuses a change. See [Live's row](../06-trading-tab.md#rows-only-a-running-bot-shows). `src/simulator/back_test.py, in grow_target` |
| Tranche Despawn Timer | Shows the stored value. No walk reads it. See [Live's row](../06-trading-tab.md#rows-only-a-running-bot-shows). `src/simulator/fleet_source.py, in SimBot` |
| TA Timeframe notice | Both builds, as on Live's screens. On this tab and on the wizard, a line names the candle the box shows when the venue does not serve the one chosen, and says the bot reads none where the venue serves no candle. `src/gui/simulator/sim_settings_tab.py, in SimSettingsTabMixin._create_settings_tab`, `src/gui/simulator/sim_bot_wizard.py, in SimTradingParamsPage.set_exchange_id`, `src/gui/main_tabs/live_settings_tab_surface.py, in LiveSettingsTabModel._timeframe_notice`, `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.set_exchange_id` |
| Hunger, Hunger Pace, Accumulation Shadow | Not drawn. No walk reads them. See [Live's rows](../06-trading-tab.md#rows-only-a-running-bot-shows). `src/gui/simulator/sim_live_settings_tab_surface.py, in SimLiveSettingsTabModel` |
| Reset All Breakers | Changes nothing. The Qt button reads Reset failed for two seconds, and the React page's line under the buttons names the refusal. See [Live's row](../06-trading-tab.md#rows-only-a-running-bot-shows). `src/gui/simulator/sim_react_bot_detail.py, in press_method` |
| Self-Destruct | The Qt build asks for the typed word, then a box reads Nothing was sold and nothing was paused. The React page refuses at once, and the line under the buttons names the refusal. See [Live's row](../06-trading-tab.md#rows-only-a-running-bot-shows). `src/gui/simulator/sim_settings_tab.py, in SimSettingsTabMixin._on_self_destruct_clicked`, `src/gui/simulator/sim_react_bot_detail.py, in press_method` |
| Fold Tranches tab | Lists the record's queued Fold Tranches, their counters, the despawn timer, the cycle's fold budget, and the three tranche budgets with their check against the Simulator's SPENDABLE. Its Arbiter column reads a dash. Fire, each Clear button and Clear Wire Credits end in a refusal. See [Live's row](../06-trading-tab.md#the-windows-other-tabs). `src/gui/simulator/sim_fold_tranches_tab.py, in SimFoldTranchesTabMixin` |
| Fold Tranches: Order, Filter | Qt build only. They sort and hide rows, as [Live's](../06-trading-tab.md#the-windows-other-tabs) do. `src/gui/live_settings/fold_chrome.py, in build_fold_row_controls` |
| Stack Tranches tab | Lists the record's rising sell levels and counters. Its Clear buttons end in a refusal, and a walk opens no level. Neither build draws Live's Shadow Tranches rows. See [Live's row](../06-trading-tab.md#the-windows-other-tabs). `src/gui/simulator/sim_stack_tranches_tab.py, in SimStackTranchesTabMixin` |
| Bot Swarm tab | Reads Bot Swarm not active, because the tab hands the window no wire manager. See [Live's row](../06-trading-tab.md#the-windows-other-tabs). `src/simulator/sim_bot_view.py, in SimBotView` |
| Market Inspector tab | Reads No Market Inspector scan yet, because a stored record holds no scan. See [Live's row](../06-trading-tab.md#the-windows-other-tabs). `src/gui/simulator/sim_market_inspector_tab_surface.py, in per_bot_view` |
| Phantom Bots tab | Enable Phantom Bots, Timeframe and Candles to lock show the stored set. In the Qt build Apply refuses a change, and a line under Timeframe names a refused pick. On the React page these controls take no edit and Apply stays grey. Phantoms started reads NO, Dropped by the venue reads none and SCRUM lock state reads UNLOCKED, whatever the record holds. The other status rows follow the record. With phantoms on, a line reads Phantoms enabled but not yet started, whatever a run did. See [Live's row](../06-trading-tab.md#the-windows-other-tabs). `src/gui/simulator/sim_phantom_bots_tab.py, in SimPhantomBotsTabMixin`, `src/gui/web/sim_phantom_bots_tab.js, in renderTab` |
| Positions Held tab | Lists an Extractor's stored positions, and each Fire is refused. Pool color, Chunk size, Chunk free and Lifetime extracted read the record. See [Live's section](../06-trading-tab.md#a-running-extractor). `src/gui/simulator/sim_positions_held_tab.py, in SimPositionsHeldTabMixin` |
