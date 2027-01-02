# Simulator Tab (Hot Mess; Complete Rebuild In Progress)

Now: the Sim tab draws the Live tab's layout over stored candles. It has three run modes, and it sends no order to any exchange. If the tab fails to build, its page says so and names what the build reported.

Code: `src/gui/main_tabs/simulator_tab.py, in SimulatorTabMixin._build_simulator_tab`; `src/gui/main_tabs/simulator_tab.py, in BuildFailureNote`

![The Simulator tab, with no fleet loaded.](p33-i0.png)

The figure shows controls the tab does not draw: the Mode list, Load live fleet, Fetch YTD, Start Replay and the Simulator Log.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._build`

## How to use the Simulator tab

This part is for lookup. Each row names a control or a group of controls and says what it does. Its last column names the code behind it. A row that holds a value gives its range and its opening value.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab`; `src/gui/simulator/sim_react_trading_tab.py, in SimTradingTabReact`

The Live tab is the tab that trades real money, and [the Trading page](../06-trading-tab.md) describes it. Where Live's page has a row for the same control, this page links to it and says what is different here.

Code: `src/gui/main_tabs/main_window_surface.py, in BAR_TAB_ORDER`

The Sim tab keeps its own fleet. A bot here is a saved record of a bot's settings and figures, not a running bot. The tab places no order. It saves to its own fleet file, the sim fleet file, and never to the live fleet file.

Code: `src/simulator/fleet_source.py, in FleetSource.save`

### Two builds of this tab

Each downloaded build draws one fixed interface: Qt or React. When you run the program from its source files, the ACERVATOR_VARIANT setting picks the interface. When nothing names an interface, it draws React.

Code: `src/_variant.py, in resolve_variant`

In the React build, the page sends each press to the program. One press reaches nothing: the Privacy dot on the Indicator Voting Panel. Where a control works in one build only, its row says so.

Code: `src/gui/simulator/sim_react_trading_tab.py, in SimTradingTabReact.run_action`

### The three run modes

The tab opens on the mode that the sim fleet file names, else on Validation. Each mode keeps its own fleet. A mode press shows that mode's fleet and writes one line on the Trading Gate Activity pane.

Code: `src/simulator/fleet_source.py, in _read_sim_mode`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.set_mode`

This page uses two terms. A Stone Tablet is a stored file of past candles for one asset on one exchange. A walk runs one bot over the candles of a tablet, one candle at a time.

Code: `src/trading/stone_tablets/storage.py, in _tablet_root`; `src/simulator/back_test.py, in walk`

| Mode | What a run does | Code |
| --- | --- | --- |
| Validation | First brings each bot's tablet current with the History data, as [The tablets checked before a Validation run](#the-tablets-checked-before-a-validation-run) says. Then it makes the YTD snapshot of Live's records, as [The YTD snapshot](#the-ytd-snapshot) says. Then runs each bot in a worker process of its own, on the Simulator's own copy of Live's bots, over its own market's tablet, with the fills that the History data books to that bot laid over its run, as [The copy's run in Validation](#the-copys-run-in-validation) says. Then it lists each candle where a recorded trade occurred as the copy answered it, as [The Validation baseline](#the-validation-baseline) says. Then, for each bot whose baseline holds, it names each potential re-zero miss and the changes it proposes, as [The re-zero misses](#the-re-zero-misses) says. | `src/simulator/tablet_check.py, in bring_current`; `src/simulator/run_process.py, in run_on_copy`; `src/simulator/validation.py, in bot_baseline`; `src/simulator/rezero_misses.py, in bot_misses` |
| Back Test | Runs every bot of one exchange on the Simulator's own copy of Live's bots: each Scrumming bot, each Extractor and each variant. Each bot runs over every 5-minute candle of its own market's tablets, on the Simulator's venue and the run's clock, with no History trade laid over the run. The run makes the price paths that you set. Each path plays the tablets forward and then backward, with noise laid over the prices in memory. A bot with no 5-minute tablet does not run, and its line says why. Each Scrumming bot starts holding its Target Balance in units and no cash, so each buy spends sale money. [The User Directed Back Test](#the-user-directed-back-test) says how. | `src/simulator/user_back_test.py, in run`; `src/simulator/user_back_test.py, in each_seat`; `src/simulator/clone/venue.py, in SeatRun.fund` |
| Portfolio Battery | Walks a named portfolio from history over one period. Then it sets each Harvest-Fold result beside the result of just holding, or HODL. No cash limit holds a fold back, but an exchange's settlement delay can. The budget is the sum of the Target Balances, and the run only reports it. After each fill, a walk removes its bot's oldest Fold Tranches while their dollars add up to more than that budget. A crypto bot walks its own timeframe and 1 day. Any other bot walks 1 day, 1 week and 1 month. | `src/simulator/portfolio_battery.py, in bot_timeframes`; `src/simulator/back_test.py, in apply_fold`; `src/simulator/back_test.py, in walk_spendable_usd` |

Each mode votes at weights of its own, never at Live's or Paper's. Each Scrumming bot of a Back Test votes at the Back Test's TA Weights, under its own weights where its record holds any. A Portfolio Battery walk votes at the Portfolio Battery's. Both sets sit on the Simulator's TA Weights page, as [Settings > Simulator, Paper and Live > TA Weights](settings.md#settings--simulator-paper-and-live--ta-weights) says. A Validation run votes at the TA Weights Live recorded for each bot, as [The values seated at each candle](#the-values-seated-at-each-candle) says.

Code: `src/simulator/back_test.py, in run_weights`; `src/simulator/user_back_test.py, in each_seat`; `src/simulator/portfolio_battery.py, in run_symbol`; `src/simulator/clone/venue.py, in seat_value`

The tab saves the three fleets, their Smart Wires and the mode in force to the sim fleet file each time the fleet changes. Run Portfolio's end figures wait for the next such save. At the next launch, each bot loads idle.

Code: `src/simulator/fleet_source.py, in FleetSource.save`; `src/simulator/fleet_source.py, in loaded_idle`

### The fleet and run buttons

With no fleet loaded, the Get Started card offers the mode's ways in. Validation offers one, Generate From YTD, and Back Test and Portfolio Battery offer two each. With a fleet loaded, a row above the exchange tabs offers Clear Fleet, the mode's ways in and Start Run.

Code: `src/gui/main_tabs/simulator_tab_surface.py, in ROWS_FOR_MODE`; `src/gui/simulator/sim_trading_tab_surface.py, in way_in_buttons`

Under Validation, that row also offers Push to Back Test, after Start Run.

Code: `src/gui/simulator/sim_trading_tab_surface.py, in push_to_back_test_button`

Under Back Test, that row also offers Save Back Test Configuration, after Start Run.

Code: `src/gui/simulator/sim_trading_tab_surface.py, in save_configuration_button`; `src/gui/simulator/sim_trading_tab_surface.py, in AFTER_START_BUTTONS`

| Button | What it does | Code |
| --- | --- | --- |
| Import Live Fleet (Back Test) | Copies the saved live bots of one exchange into this mode's fleet. Each keeps its own id, and each is idle. It reads the live fleet file and writes nothing to it. With two or more exchanges saved, a chooser asks which one. When the live fleet file is sealed and this session holds no key for it, the press finds no bot. Validation shows no Import Live Fleet button in either build, because Validation seats its bots from the History data alone. | `src/simulator/fleet_source.py, in FleetSource.import_live_fleet`; `src/simulator/fleet_source.py, in FleetSource.stored_records`; `src/gui/main_tabs/simulator_tab_surface.py, in VALIDATION_ROWS` |
| Generate From YTD (Validation) | Adds one idle bot for each bot that the History data shows on one exchange, and each bot keeps its own id. Each bot takes its kind, its sector, its market, its exchange and each setting that the record carries, as [The YTD trade files](#the-ytd-trade-files) lists. Every other setting comes from the bot's saved settings in the live fleet file, which the press reads once and does not change. A bot that the live fleet file does not hold takes the value that most saved bots of its kind hold. A setting that no saved bot holds takes the built-in value. The bot's record names the source of each setting. Under Validation, the press first removes every bot that the History data did not seat. A bot with no gate row gets no bot, because its kind is not known. The API Interaction Log entry counts the settings from each source, the bots with no gate row and each market whose fills no bot booked. | `src/simulator/fleet_source.py, in FleetSource.generate_from_ytd`; `src/simulator/fleet_source.py, in history_record`; `src/simulator/fleet_source.py, in read_saved_fleet`; `src/gui/simulator/sim_trading_tab_surface.py, in ytd_api_entry` |
| Create New Bots (Back Test) | Opens the [Bot Wizard](#how-to-use-the-bot-wizard-on-this-tab). | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._create_bot` |
| Run Portfolio (Portfolio Battery) | Opens a chooser for one portfolio, one period and one crypto exchange, then walks that portfolio. Each crypto asset reads its tablets on the chosen exchange and fetches its missing candles there. With No venue chosen, no crypto tablet is read. The loaded fleet walks when it holds a Scrumming bot with a Target Balance for each asset, on that asset's exchange. Otherwise the press makes one bot for each asset, at the size the portfolio records. With no recorded size, each asset gets $500. Where the portfolio names a mix, that mix shares out $500 for each asset. Either way, a loaded bot that is not part of the run leaves the fleet. | `src/simulator/portfolio_battery.py, in plan_run`; `src/simulator/portfolio_battery.py, in symbol_targets`; `src/simulator/fleet_source.py, in FleetSource.hold_battery_fleet` |
| Run Every Portfolio (Portfolio Battery) | Opens the chooser with only the period and the exchange. The press empties the loaded fleet. The run then loads one portfolio's bots, walks them, writes their report and clears them. Then it takes the next portfolio. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._run_battery`; `src/simulator/portfolio_battery.py, in run_battery` |
| Clear Fleet | Asks Yes or No. Yes empties this mode's fleet and its Smart Wires. The other two fleets stay. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._clear_fleet` |
| Start Run | Runs the mode in force. Under Portfolio Battery, it opens Run Portfolio's chooser. Under Back Test, it first opens the price paths chooser, and Cancel there starts nothing. Validation covers the Scrumming bots of one exchange, and Back Test covers every bot of it. The Qt build takes the exchange shown on the Crypto tab bar, whatever class is on show. With no exchange there, it writes one line and starts nothing. The React build takes the last exchange pressed, else the first one shown. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._start_run_pressed`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._run_bots`; `src/gui/simulator/sim_react_trading_tab.py, in SimTradingTabReact._current_venue_id` |
| Push to Back Test (Validation) | Opens a chooser over the proposals that the Simulator keeps from the last finished Validation run. OK starts a Validation Directed Back Test of the picked proposal, as [The Validation Directed Back Test](#the-validation-directed-back-test) says. With no kept proposal, the press writes one line and starts nothing. It does the same while a run is in flight. The proposals stay when the program closes, until the next Validation run ends, as [The kept proposals](#the-kept-proposals) says. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._push_proposal_pressed`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._push_proposal`; `src/simulator/directed_back_test.py, in read_kept` |
| Save Back Test Configuration (Back Test) | Opens the price paths chooser with a Name box, over the bots of the exchange on show. OK saves those bots as a Back Test Configuration under that name, with their Smart Wires, the count of price paths, the noise range and the Back Test's TA Weights, as [Saved Back Test Configurations](#saved-back-test-configurations) says. OK also keeps the price paths in the Simulator's options file. Cancel writes one line and saves nothing. With no bot on the exchange on show, the press writes one line and saves nothing. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._save_configuration_pressed`; `src/gui/simulator/sim_react_trading_tab.py, in SimTradingTabReact._save_configuration_pressed`; `src/gui/simulator/sim_price_paths_choice.py, in ask_save` |
| Push to Sim, on the Inspector tab | Adds one bot for each pushed market to the Back Test fleet, adds the pushed Smart Wires, and shows Back Test. The whole push is refused when a market has no Stone Tablet or no usable Target Balance. It is also refused when a wire cannot be delivered, or while a run is in flight. One line says why. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.push_to_back_test` |

While a Validation or Back Test run is in flight, four controls write one line and do nothing. They are the mode buttons, Clear Fleet, Start Run and the command bar. The one exception is Stop on a bot of that run. While a Portfolio Battery walks, the mode buttons, Clear Fleet and Start Run do the same.

Code: `src/gui/simulator/sim_trading_tab_surface.py, in run_in_flight_line`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._on_bot_command`

While a run is in flight, Save Back Test Configuration also writes one line and saves nothing.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._save_configuration_pressed`

### The choosers

| Row | What it does | Code |
| --- | --- | --- |
| Exchange (the exchanges that the live fleet file or the History data name; the first) | Picks the exchange for Import Live Fleet or Generate From YTD. The chooser shows only when there are two or more to pick from. | `src/gui/simulator/sim_exchange_choice.py, in SimExchangeChoiceDialog`; `src/simulator/fleet_source.py, in exchange_choice` |
| Portfolio (35 portfolios by name; the first) | Picks the portfolio. Each entry shows its number of assets and its description. Run Every Portfolio draws no such row. | `src/gui/simulator/sim_exchange_choice.py, in SimPortfolioChoiceDialog`; `src/simulator/portfolios.py, in PORTFOLIOS` |
| Span (All and seven periods; All) | Picks the candles a walk covers. The periods are the years 2020, 2021 and 2022, three years from April to April between 2023 and 2026, and the 2026 test run up to today. | `src/simulator/portfolio_battery.py, in SPANS`; `src/simulator/portfolios.py, in PERIODS` |
| Venue (No venue, then each exchange that serves crypto; the exchange where most loaded crypto bots sit, else No venue) | Picks the exchange where each crypto asset reads its tablets and fetches its missing candles. | `src/gui/simulator/sim_trading_tab_surface.py, in battery_venue_options`; `src/gui/simulator/sim_trading_tab_surface.py, in held_venue` |
| Proposal (each kept proposal of the last finished Validation run; the first) | Picks the proposal that Push to Back Test runs. Each entry names the bot, the missed trade and its candle. Under the row, the chooser shows the changes of the picked proposal. | `src/gui/simulator/sim_proposal_choice.py, in SimProposalChoiceDialog`; `src/gui/simulator/sim_proposal_choice.py, in option_text` |
| Cost line | Before OK, states what the choice would fetch, by exchange and candle size: the candles, the calls and their size. Or it says that nothing needs fetching. With No venue, it says that no crypto tablet is read. | `src/simulator/portfolio_battery.py, in cost_line` |
| Configuration (the bots on show, then each saved Back Test Configuration; the bots on show) | Picks what Start Run under Back Test runs. Each saved entry names who made it, its bots, its exchange, its price paths and its noise. A saved pick shows its count of price paths and its noise range in boxes that do not change, and the cost line reads its bots. With no bot on the exchange on show, the row lists the saved configurations only and opens on the first. With no configuration saved, the row does not show. | `src/gui/simulator/sim_price_paths_choice.py, in SimPricePathsChoiceDialog._pick`; `src/simulator/back_test_configurations.py, in choice_text` |
| Side by side with (None, then each other entry of the Configuration list; None) | Picks a second configuration to run beside the first, over the same price paths. The row shows on Start Run's chooser when the Configuration list holds two or more entries. A change of the first pick sets the row back to None. With a second pick, the cost line reads the bots of both. | `src/gui/simulator/sim_price_paths_choice.py, in SimPricePathsChoiceDialog._fill_second`; `src/gui/simulator/sim_price_paths_choice.py, in SimPricePathsChoiceDialog.picked_second` |
| Name (Back Test Configuration and the first number that no saved configuration takes) | Shows only when Save Back Test Configuration opens the chooser, and names the configuration. OK stays off while the name is empty. When a configuration of that name is saved, a line under the boxes says that OK replaces it. | `src/gui/simulator/sim_price_paths_choice.py, in SimPricePathsChoiceDialog._name_changed`; `src/simulator/back_test_configurations.py, in free_name` |
| Price paths (1 to 100,000; the number last used, else 1) | Sets how many price paths a Back Test makes. Start Run under Back Test opens this chooser. | `src/gui/simulator/sim_price_paths_choice.py, in SimPricePathsChoiceDialog`; `src/simulator/price_paths.py, in MOST_PATHS` |
| Noise from, Noise to (0 to 99 percent each; the range last used, else 10 to 25 percent) | Set the two ends of the noise range of a Back Test. A low end that you raise above the high end raises the high end with it. A high end that you lower under the low end lowers the low end with it. | `src/gui/simulator/sim_price_paths_choice.py, in SimPricePathsChoiceDialog._lift_high`; `src/simulator/price_paths.py, in path_setting` |
| Price paths cost line | Before OK, states how many candles the paths play in all: the paths, times the 5-minute candles that the seated Scrumming bots read, forward and then backward. | `src/gui/simulator/sim_price_paths_choice.py, in cost_text`; `src/simulator/user_back_test.py, in tape_cost` |
| OK, Cancel | OK takes the pick. Cancel writes one line and changes nothing. OK on the price paths chooser also keeps the pick in the Simulator's options file. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._import_live_fleet`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._run_battery`; `src/gui/simulator/sim_price_paths_choice.py, in ask_price_paths` |

### The Get Started card

| Part | What it does | Code |
| --- | --- | --- |
| Get Started tab | Shows on an asset class page that shows no exchange. The title reads No Crypto Fleet Loaded, and the hint reads Load a Crypto fleet to begin a run. Each names the class on show. Under Validation, the card draws no hint, in both builds. See [Live's row](../06-trading-tab.md#one-sub-tab-per-exchange). | `src/gui/simulator/sim_trading_tab_surface.py, in placeholder_title_text`; `src/gui/simulator/sim_trading_tab_surface.py, in placeholder_hint_text` |
| Validation, Back Test, Portfolio Battery (the saved mode, else Validation) | The same three mode buttons as an exchange page has, so you can leave an empty mode. | `src/gui/simulator/sim_trading_tab_surface.py, in placeholder_mode_buttons` |
| Clear Fleet and the ways in | The buttons of the row above the exchange tabs, drawn at the card's size. Clear Fleet shows while this mode holds a bot. | `src/gui/simulator/sim_trading_tab_surface.py, in placeholder_way_in_buttons` |

### The venue page

Each exchange sub-tab holds one exchange's page. Live's page has a Privacy Mode button, a news line, an Add Exchange button and a DATA POOL STOPPED banner. This tab has none of them.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.add_exchange_tab`

Yahoo serves no asset class, so it gets no sub-tab. Portfolio Battery files a bot that is not crypto under Yahoo. The exception is a bot whose tablet sits only on other exchanges; it goes to the first of those by name. A bot under Yahoo walks with no sub-tab and no row. So a run of such bots alone shows no Stop button.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.add_exchange_tab`; `src/simulator/portfolio_battery.py, in plan_venue`; `src/simulator/portfolio_battery.py, in exchange_for`

| Control | What it does | Code |
| --- | --- | --- |
| Venue sub-tabs (the exchanges the fleet names; the first shown) | A press shows that exchange, in both builds. On the React page that can be an empty page, as [the asset class group](#the-asset-class-group-on-this-tab) says. The Qt build shows an exchange on one class page: Stock for a broker, and Crypto for the rest. The React build shows it on each class page it serves, so Coinbase shows on all six. See [Live's row](../06-trading-tab.md#one-sub-tab-per-exchange). | `src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES`; `src/gui/main_tabs/trading_tab_surface.py, in layer_exchanges` |
| Validation, Back Test, Portfolio Battery (the saved mode, else Validation) | Pick the run mode. The lit button names the mode in force. | `src/gui/simulator/sim_exchange_tab_surface.py, in mode_style` |
| + New Bot | Opens the [Bot Wizard](#how-to-use-the-bot-wizard-on-this-tab) in any mode, in both builds. Finish adds one idle record to this mode's fleet. Under Validation, Finish adds nothing and writes one line, because Validation seats its bots from the History data alone. Neither of [Live's refusals](../06-trading-tab.md#one-sub-tab-per-exchange) applies here. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._create_bot`; `src/simulator/fleet_source.py, in FleetSource.create` |
| Data pool row | Holds nothing. It keeps the height of [Live's line](../06-trading-tab.md#one-sub-tab-per-exchange). | `src/gui/simulator/sim_exchange_tab_surface.py, in DATA_POOL_ROW_TEXT` |
| Splitter handles | A drag shares the space between two panes, in both builds. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._build`; `src/gui/web/sim_trading_tab.js, in Splitter` |

### The asset class group on this tab

A class press moves the tab to that class's page and keeps only that class's rows. While the class has no row, the tab draws a note that reads No Crypto simulated bot to show, with the class's name.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.set_asset_class`; `src/gui/main_tabs/class_filter_tab.py, in ClassFilterTabMixin._draw_class_notes`

In the Qt build, the kept rows go to the exchange's own page, on the Crypto page or the Stock page. A Stock pair on an exchange of the Crypto page lands on a page that is not on show. The Commodities, Forex, Indices and Futures / Perps pages show no exchange, so they draw no row.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.refresh_bots`

In the React build, each class page shows one exchange. An exchange's page fills on the first class page that shows it. A later class page that shows the same exchange has an empty page.

Code: `src/gui/web/sim_trading_tab.js, in renderExchangePane`

A row has no class of its own, so its class comes from its exchange. Either [the market record](../06-trading-tab.md#the-market-record) names the pair, or the exchange serves one class only. A pair that the record does not name, on an exchange that serves more than one class, draws no row. The bot stays in the fleet, and a Scrumming bot stays in the panel's bot list. An Extractor's symbol is `*/` and its base currency, which no record names. So an Extractor on such an exchange draws no row.

Code: `src/gui/main_tabs/class_filter_surface.py, in bot_class`; `src/gui/main_tabs/asset_class_surface.py, in symbol_class`

### The bot tables

Both bot tables are Live's tables. The Scrumming table is Live's own table with three readings changed.

Code: `src/gui/simulator/sim_bot_status_table.py, in SimBotStatusTable`

| Scrumming Bots column | What is different from Live | Code |
| --- | --- | --- |
| Row press, column sort | A row press that changes the panel's bot also moves the Tablet chooser to that bot's tablet. On the React page, the sort mark sits at the top of the column title, where Live's sits at the bottom. On the React page, a scroll keeps the highlight on a row out of view, where Live's drops it. See [The bot tables](../06-trading-tab.md#the-bot-tables). | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._follow_bot_tablet`; `src/gui/web/sim_bot_status_table.js, in SortMark` |
| Round header dots | Nothing. See [The bot tables](../06-trading-tab.md#the-bot-tables). | `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel.on_privacy_toggled` |
| Asset, Symbol | Nothing. In both builds, a press opens the web page that [Live's rows](../06-trading-tab.md#the-bot-tables) name. | `src/gui/main_tabs/bot_status_table_surface.py, in open_in_browser`; `src/gui/simulator/sim_react_trading_tab.py, in SimVenue.answer` |
| Trades / Fills, Target | Nothing. See [The bot tables](../06-trading-tab.md#the-bot-tables). | `src/gui/simulator/sim_bot_status_table.py, in SimBotStatusTable` |
| Value | The units held, at the row's own last price, which a walk writes. No check on the age of the price applies. See [The bot tables](../06-trading-tab.md#the-bot-tables). | `src/gui/simulator/sim_bot_status_table.py, in SimBotStatusTable._display_price` |
| Target A15, Target A14 | The target, priced at the rate of the A15 or A14 row in this table, with no 24-hour change. It reads pending while there is no such row, or no price on that row. It never shows Live's unlisted dash. See [The bot tables](../06-trading-tab.md#the-bot-tables). | `src/gui/simulator/sim_bot_status_table_surface.py, in sim_target_denom_cell` |
| Ammo | Live's cell, worked out at the row's own last price. See [The bot tables](../06-trading-tab.md#the-bot-tables). | `src/gui/main_tabs/table_cells_surface.py, in TableCellsModel.ammo_cell` |
| Fire | A press on a running or paused bot writes one refusal line on the Trading Gate Activity and changes nothing. The button glows solid at each walk step that fills a trade, while the header counts that bot in TRADE NOW. A saved record has no armed gate, so Live's dashed and ceiling looks do not draw. See [The Fire button](../06-trading-tab.md#the-fire-button). | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._on_bot_fire`; `src/simulator/fleet_source.py, in row_status`; `src/trading/zone_phase.py, in with_counts` |
| Detail button | Opens the [Bot Settings window](#how-to-use-the-bot-settings-window-on-this-tab). See [The bot tables](../06-trading-tab.md#the-bot-tables). | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._on_bot_detail` |

| Extractor Bots column | What is different from Live | Code |
| --- | --- | --- |
| Bot ID, Symbol, Mode, Trades, Pool, Liquid, Fire | Nothing, and a run walks no Extractor. See [The bot tables](../06-trading-tab.md#the-bot-tables). | `src/gui/simulator/sim_extractor_bot_table.py, in SimExtractorBotTable`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._run_bots` |
| Row press | Nothing. Both builds select the row for the command bar, as [Live's](../06-trading-tab.md#the-bot-tables) does. A Scrumming row press moves the command bar back to that row. | `src/gui/simulator/sim_react_trading_tab.py, in SimVenue._select_extractor` |
| Detail button | Opens the [Bot Settings window](#how-to-use-the-bot-settings-window-on-this-tab) and selects the row for the command bar, in both builds. See [The bot tables](../06-trading-tab.md#the-bot-tables). | `src/gui/widgets/extractor_bot_table.py, in ExtractorBotTable._on_detail`; `src/gui/web/sim_extractor_bot_table.js, in ActionButton` |

### The command bar

Each command acts on the selected row, as on [The command bar](../06-trading-tab.md#the-command-bar). With no row selected, it logs "Select a bot first." This bar has no SHIFT form. It connects to no exchange and walks nothing. Each button's mouse-over says there is no all-bots form here.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._on_bot_command`; `src/gui/main_tabs/exchange_tab_surface.py, in SIM_COMMAND_TOOLTIPS`

On the React page, the bar sends its press to the exchange that the page drew last. That is the exchange of the last class page drawn. When the shown exchanges serve different classes, that can be another exchange than the one on show.

Code: `src/gui/web/sim_exchange_tab.js, in sendCommand`; `src/gui/web/sim_trading_tab.js, in mountExchanges`

| Button | What is different from Live | Code |
| --- | --- | --- |
| Start | Moves the record to running, which lets the panel read its tablet. See [Live's row](../06-trading-tab.md#the-command-bar). | `src/simulator/sim_bot_manager.py, in SimBotManager.start` |
| Pause | Moves the record to paused. See [Live's row](../06-trading-tab.md#the-command-bar). | `src/simulator/sim_bot_manager.py, in SimBotManager.pause` |
| Stop | Moves the record to stopped. On a bot of the run in flight, it ends the run. A walk ends at the candle it reached, and the report reads as stopped. A Validation run ends at the 5-minute block it reached, and its list reads each later candle as not reached. See [Live's row](../06-trading-tab.md#the-command-bar). | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._stop_run`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._stop_battery` |
| Restart | Moves the record to stopped, then to running. See [Live's row](../06-trading-tab.md#the-command-bar). | `src/simulator/sim_bot_manager.py, in SimBotManager.restart` |
| Delete | Asks Yes or No, as [Live's row](../06-trading-tab.md#the-command-bar) does. Yes drops the record from this mode's fleet. | `src/simulator/sim_bot_manager.py, in SimBotManager.unregister` |

### One running sim bot per coin on each exchange

A coin runs at most one sim bot on one exchange, by Live's rule on [the Live page](../06-trading-tab.md#one-running-bot-per-coin-on-each-exchange). The same market on another exchange can run a sim bot of its own.

Code: `src/simulator/fleet_source.py, in FleetSource.held_lines`; `src/trading/coin_holder.py, in running_holder`

Create New Bots, Import Live Fleet, Generate From YTD and Push to Sim make no sim bot on a coin that a running sim bot holds on that exchange. Import Live Fleet and Generate From YTD leave that bot out and add the rest. A push that names such a coin is refused whole, and the run mode stays as it is.

Code: `src/simulator/fleet_source.py, in FleetSource.create`; `src/simulator/fleet_source.py, in FleetSource.import_live_fleet`; `src/simulator/fleet_source.py, in FleetSource.generate_from_ytd`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.push_to_back_test`

Start and Restart start no sim bot on such a coin, and the refused bot keeps its state. Push to Back Test is refused when another sim bot runs the proposal bot's coin on its exchange.

Code: `src/simulator/sim_bot_manager.py, in SimBotManager.start`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._push_proposal`

Start Run seats one Scrumming bot for each coin on the exchange, and one Extractor for each base currency. A bot that already runs keeps its coin, and each later bot on that coin is left out of the run. A saved Back Test Configuration runs the same way.

Code: `src/simulator/fleet_source.py, in FleetSource.seated`; `src/simulator/back_test_configurations.py, in seated_setup`; `src/trading/coin_holder.py, in split_starts`

Each refusal writes one line in the log, and one pop-up over the tab lists every refusal of the press.

Code: `src/simulator/fleet_source.py, in FleetSource.note_held`; `src/gui/widgets/coin_held_box.py, in CoinHeldBox`

### The Indicator Voting Panel on this tab

The panel is a copy of Live's panel. Given the same reading, the two panels fill the same cells. It draws its header, Timing row, bars, pillars and figures as [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab) does, in both builds.

Code: `src/gui/simulator/sim_indicator_panel.py, in SimIndicatorVotingPanel`

| Control | What is different from Live | Code |
| --- | --- | --- |
| Layer buttons: Indicators, Replay | Live's panel has no such buttons. Each button shows the layer it names: Indicators shows this panel, and Replay shows the replay layer. The button of the layer on show reads pressed. The two buttons sit first in the header on both layers, in both builds. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.show_layer`; `src/gui/simulator/sim_trading_tab_surface.py, in layer_buttons` |
| Bot selector (the fleet's Scrumming bots; the first) | Lists the Scrumming bots of the mode's fleet. A pick also moves the Tablet chooser. In the Qt build, a pick also selects the bot's table row; on the React page it does not. No Previous or Next button draws. A Bot: label stands before the list, in the size and colour of the rest of the header. See [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab). | `src/gui/simulator/sim_indicator_panel.py, in SimIndicatorVotingPanel.update_bot_list` |
| Timing row | Names the phase in the strategy's terms, as Live's does, with one bar filled to its printed percent. In a Back Test, it reads the copy bot's own zone state and ZONE count, which the bot's worker sends with its figures. In a walk, it measures from the walk's previous trade. It reads the band and the price of the walk's newest step, from the figures each step sends to the tab. Before a walk, it has no reading. It redraws with the bot rows after each step, so it follows the walk with no press on a bot. A walk arms no Minimum Opposing Trade Distance, so MOTD + BBEx turns green once the Scrumming Interval passes. A touch of the band, the step's own wick included, fires or holds as Live's touch does. Its trade now words follow the zone count in those figures. A bot the walk stopped shows none. See [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab). | `src/simulator/back_test.py, in tape_meter`; `src/simulator/back_test.py, in stats_snapshot`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._take_bot_stats`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._redraw_stats`; `src/trading/zone_phase.py, in bot_count`; `src/simulator/bot_workers.py, in copy_stats` |
| Votes | A bot of a run shows the votes its run sent last, as [The panel and the replay layer during a run](#the-panel-and-the-replay-layer-during-a-run) says. Otherwise, while the bot is running or paused, the votes read the last 300 candles of a tablet at the bot's own timeframe. They use the TA Weights of the mode in force. Under Back Test they are the Back Test's, and under Portfolio Battery the Portfolio Battery's. Under Validation they are the newest that Live recorded for the bot by the tablet's last candle. With no such record, they are the weights your settings hold now, and the label says so. Every voter but the Z-Score reads the newest 100 of those candles. The Z-Score also reads the turns of the whole tablet, found once for each tablet. The tablets that come with the program are 5-minute tablets, so a bot at the wizard's opening value of 1h reads none. | `src/gui/simulator/sim_trading_tab_surface.py, in ivp_feed`; `src/gui/main_tabs/simulator_tab_surface.py, in mode_weighting`; `src/gui/main_tabs/simulator_tab_surface.py, in tablet_turns` |
| TF column, Comp | A Phantom Bot's row needs a tablet at the phantom's timeframe. With 5-minute tablets, the bot's own row draws alone, and Comp reads no phantom. See [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab). | `src/gui/simulator/sim_trading_tab_surface.py, in ivp_feed` |
| Bars | Each voter's bar, and the Net and Comp pillars, draw from a centre line across the middle of their space. The Conf pillar fills up from its base. Both builds draw them as Live's panel does. Each takes the colour of its own reading. See [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab). | `src/gui/simulator/sim_indicator_panel.py, in CollatedPillarsWidget`; `src/gui/web/sim_indicator_panel.js, in Pillar` |
| Staleness label | Names the age of the votes, the tablet's last day and the note on the weights. Over a run's votes, it names the run's mode and the time on the run's clock. With no votes, both builds name the cause on it. See [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab). | `src/gui/simulator/sim_indicator_panel.py, in SimIndicatorVotingPanel.show_no_data`; `src/gui/simulator/sim_indicator_panel.py, in SimIndicatorVotingPanel.show_run` |
| Rate strip | The A15 and A14 rates, read from the fleet's own rows, and a dash with no such row. See [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab). | `src/gui/simulator/sim_trading_tab_surface.py, in rate_snapshot` |
| Privacy dot | The Qt build hides the bot list's text as Live's does. Its dot shows the state by colour, where Live's shows a symbol. On the React page, the press reaches nothing. See [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab). | `src/gui/simulator/sim_indicator_panel.py, in SimIndicatorVotingPanel._apply_privacy_mask`; `src/gui/web/sim_indicator_panel.js, in renderPanel` |
| BB, VTX, MACD, SRsi, Ichi, Vol, Sling, ADX, STrd, ZSc, KER, RSI, Net, Conf, Locks line | Nothing. See [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab). | `src/gui/simulator/sim_indicator_panel.py, in SimIndicatorVotingPanel` |

The pillars take the top and bottom of each fill from the function that Live's panel also uses. A fill leaves the centre line, upward while the reading is positive.

Code: `src/gui/simulator/sim_indicator_panel.py, in CollatedPillarsWidget`; `src/gui/main_tabs/indicator_panel_surface.py, in fill_edges_px`

```python
fill_top, fill_bottom = ivp.fill_edges_px(
    one.get("signed_share"), one.get("line_share"), top, base
)
```

### The replay layer

The Replay button shows the replay layer, and the Indicators button shows the panel again. While a run goes, the layer draws that run, as [The panel and the replay layer during a run](#the-panel-and-the-replay-layer-during-a-run) says.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.show_layer`; `src/gui/simulator/sim_react_trading_tab.py, in SimTradingTabReact.show_layer`

| Control | What it does | Code |
| --- | --- | --- |
| Tablet chooser (the tablets the mode reads; the selected bot's tablet, else the newest) | Lists every tablet the mode reads. Then it lists each loaded market that has no tablet at the size its bot reads, marked no tablet. Each exchange's items sit under their own heading, which cannot be picked, in both builds. A bot that names no exchange adds no market. Picking a bot moves the chooser to that bot's tablet. After a run, it takes the tablet of the bot with the run's last fill. With no such bot, it takes the selected bot's tablet, else the newest. | `src/gui/main_tabs/simulator_tab_surface.py, in tablet_choices`; `src/gui/main_tabs/simulator_tab_surface.py, in default_tablet_key` |
| Retrieve Tablet, Update Tablet | Reads Retrieve for a market with no tablet, and Update for a market with one. A press fetches the chosen item's missing candles from that market's own exchange and adds them to the tablet. It reads the exchange's public candles with no key, Robinhood's minute record of its own prices, or a broker through its signed-in connection. Three cases refuse before any request, and the line names why. They are a candle size the exchange does not document, a broker with no signed-in connection, and an exchange the program cannot read candles from. Each read draws a block naming its exchange on the API Interaction Log. Robinhood's minute record makes no call. The first refusal ends the fetch. With no item chosen, the Qt button greys out, and on the React page a press writes one line. | `src/simulator/back_test.py, in adapter_for`; `src/trading/stone_tablets/fetcher.py, in adapter_builder` |
| Figures line | Names the bot shown, its pairs of a scrum and a fold, and their mean and median distance. After a Portfolio Battery, it adds the bot's gain over just holding. Once a run has reached the bot shown, it adds the time on the run's clock, and it says when that bot has no fill yet. It reads no run while no fill of that bot matches the tablet's timeframe and no run has reached it. So after a walk, a 1h bot over a 5-minute tablet reads no run. So does the view after Run Every Portfolio, which holds no bot. | `src/gui/main_tabs/simulator_tab_surface.py, in fills_for`; `src/gui/main_tabs/simulator_tab_surface.py, in trade_pairs`; `src/gui/simulator/sim_trading_tab_surface.py, in replay_figures_text` |
| Refusal line | Under the figures line, names why the two windows draw nothing: no tablet on disk, or too few candles. During a run, too few candles means too few up to the time the run reached. The line hides while the windows draw, in both builds. | `src/gui/main_tabs/simulator_tab_surface.py, in replay_feed`; `src/gui/main_tabs/simulator_tab_surface.py, in RUN_SHORT_FORMAT` |
| VWAP window | Draws the close and the VWAP, the average price weighted by volume. Once a run has reached the bot shown, it draws the 100 candles up to the time that run reached. Otherwise it draws the tablet's last 100 candles. | `src/gui/main_tabs/simulator_tab_surface.py, in vwap_payload`; `src/gui/main_tabs/simulator_tab_surface.py, in rows_until` |
| Replay chart | Draws the tablet's 300 candles up to the time the run reached, or its last 300, with the indicators the Charts tab draws. The Simulator's own copy of the Charts tab's painter draws it. It marks two sets of trades for the bot shown. That bot is the one with the run's last fill, else the selected bot, else the bot with the lowest id on that market. The bot's YTD trades from the History data take the Charts tab's Scrum and Fold marks. The run's fills take the buy and sell mark colours, one mark below their price. A fill is marked when its timeframe matches the tablet's. A fill of a Validation run, a Validation Directed Back Test or a Back Test is marked on the 5-minute candle it filled in. A chart taller than its window scrolls, in both builds. | `src/gui/simulator/sim_trading_tab_surface.py, in chart_payload`; `src/gui/simulator/sim_replay_chart.py, in paint_run_marks`; `src/gui/simulator/sim_replay_chart.py, in chart_image` |
| Cycle Map box (clear) | Sits in a row under the Replay chart, with the name and the description of the Charts tab's Cycle Map box, in both builds. A tick draws the Cycle Trace over the chart's candles, as the Charts tab draws it: the zig-zag through each band contact in the zone, a solid line for each cycle of three points, and the count check. The zone is the BB Tolerance of the bot shown, else the default. The count check gives the cycles and the points, and the chart's own marks show the YTD's trades. The trace reads the candles on show, so a bot on 1h over a 5-minute tablet shows 5-minute cycles. The trace and a Validation run's misses read one cycle rule. | `src/gui/simulator/sim_replay_chart.py, in apply_chart`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._build_chart_pane`; `src/gui/web/sim_trading_tab.js, in ReplayLayer`; `src/gui/main_tabs/simulator_tab_surface.py, in replay_feed`; `src/simulator/clone/gui/native_chart.py, in ChartPainter._read_cycles` |

### The two log panes

| Control | What is different from Live | Code |
| --- | --- | --- |
| Trading Gate Activity | The same pane as [Live's](../06-trading-tab.md#the-two-log-panes), with no gate lights. A run's trade line carries its candle's time, in every mode. Each fill of a Validation run writes its line as the copy makes it. Each run adds its own lines. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.log_trade`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._take_copy_fill`; `src/gui/simulator/sim_status_log.py, in SimStatusLog.log` |
| Pause Console, Resume Console | A pause holds new lines until Resume Console, as on [Live's](../06-trading-tab.md#the-two-log-panes). Both presses work in both builds. On the React page, a trade line held during the pause stops Resume Console at that line. That line and the held lines after it are lost. | `src/gui/simulator/sim_status_log.py, in SimStatusLogModel.log_at`; `src/gui/main_tabs/status_log_surface.py, in StatusLogModel.resume` |
| API Interaction Log | The same block as [Live's](../06-trading-tab.md#the-two-log-panes). It takes two kinds of entry: one for each Stone Tablet call, and one for each Generate From YTD read. It refuses any other entry. | `src/simulator/sim_api_log.py, in SimApiLog.record` |
| Pause API Log, Resume API Log | Both presses work in both builds. The Qt build holds lines as [Live's](../06-trading-tab.md#the-two-log-panes) does. When the held lines reach their limit, it drops the oldest line. On the React page, it drops the newest line. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._on_api_event`; `src/gui/main_tabs/trading_tab_surface.py, in ApiPauseBuffer.hold` |

### The header strip with Sim in front

With the Sim tab in front, the header strip reads the fleet of the mode in force. It repaints as [Live's strip](../06-trading-tab.md#the-header-strip) does. No walk gives a record an exchange's reading. So the cells that need one show a dash, until a loaded record brings its reading from Live.

Code: `src/gui/main_window.py, in MainWindow._refresh_header_strip`

| Cell | What it reads with Sim in front | Code |
| --- | --- | --- |
| SPENDABLE | Under Validation and Portfolio Battery, the sum of the loaded bots' Target Balances. Under Back Test, the highest cash that a loaded record holds; a Back Test writes each copy bot's saved figures into its record. A dash until cash or positions read above zero, as on Live. | `src/gui/main_tabs/simulator_tab_surface.py, in fleet_aggregate`; `src/gui/main_tabs/header_strip_surface.py, in profits_payload` |
| LOCKED | Each bot's units at its own price, else its saved position value, added up. A dash until cash or positions read above zero, as on Live. | `src/simulator/fleet_source.py, in aggregate_stats`; `src/gui/main_tabs/header_strip_surface.py, in profits_payload` |
| MATURE | A dash until a loaded record carries an exchange's reading. | `src/simulator/fleet_source.py, in aggregate_stats` |
| AMMO TOTAL, BUYERS, SELLERS | A dash in both builds, because the strip reads no fleet rows from this tab. | `src/gui/main_window.py, in MainWindow._fleet_rows` |
| QUINT | A dash with no dot, as on Live, until the Quint chain and its token are live. | `src/gui/main_tabs/header_strip_surface.py, in KPI_COLUMNS` |
| FOLD TRANCHES, STACK TRANCHES, TOTAL TRANCHE BUDGET | The three budgets over the saved Fold Tranches and Stack Tranches of the loaded records. Each is priced at its record's rate for its quote currency. FOLD TRANCHES draws red while it is over the cash that SPENDABLE reads here. | `src/simulator/fleet_source.py, in aggregate_stats` |
| TOTAL A15, TOTAL A14 | SPENDABLE plus LOCKED as read here, divided by the price a loaded record gives that coin. That is the rate this tab's Target columns divide by. A dash while no loaded record holds that coin. | `src/gui/main_tabs/simulator_tab_surface.py, in fleet_aggregate` |
| TOTAL and a currency's code | The Settings currency alone, because the sim fleet reads no portfolio scan. A currency other than the dollar draws a dash, and the mouse-over says so. | `src/gui/main_tabs/header_strip_surface.py, in local_rate` |
| P/L 1 HOUR, P/L 1 DAY, P/L 1 WEEK, P/L 1 MONTH, P/L 1 YEAR, P/L YTD | A dash, because the sim fleet publishes no profit and loss by period. The mouse-over says so. | `src/gui/main_tabs/header_strip_surface.py, in pnl_notes` |
| SCRUMMED, FOLDED | The fleet's total of this year's dollars, and the total of lifetime dollars while that reads zero. A walk writes lifetime dollars. | `src/simulator/fleet_source.py, in aggregate_stats` |
| ACCUMULATED | A dash. The sim fleet publishes no such figure. | `src/gui/main_tabs/header_strip_surface.py, in COUNTER_CARDS` |
| TRADE NOW, WAITING, OUTSIDE | The walk's running Scrumming bots, each counted by the zone count of its newest step, as Live counts its own. The walk's end stops each bot, so none counts after it. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.aggregate` |
| TRADES | The total over the loaded records. | `src/simulator/fleet_source.py, in aggregate_stats` |
| EXCHANGES | The exchanges shown on the Crypto page. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.exchange_count` |
| ERRORS | The total over the loaded records. A press opens the Error Log over the live fleet, not this one. | `src/simulator/fleet_source.py, in aggregate_stats`; `src/gui/main_window.py, in MainWindow._build_error_log_dialog` |
| BOTS | The loaded bots that read running. | `src/simulator/fleet_source.py, in aggregate_stats` |
| Round cell dots | Live's dots. See [Live's strip](../06-trading-tab.md#the-header-strip). | `src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_header_strip` |

## How to read a run

### The Validation baseline

A Validation run checks that the Simulator's copy of each bot answers each recorded trade's candle as the Live bot that made the trade did. That candle is the 5-minute candle of the bot's tablet that holds the trade's time. Profit plays no part.

Code: `src/simulator/validation.py, in bot_baseline`

A recorded trade is one order that the History data books to the bot, from the piece lines of its market's file. Each bot opens at its first recorded trade on its tablet. The copy's bot starts when the candle of that trade closes. Then it holds its Target Balance in units at that trade's price, and the run's budget in cash. The budget is the sum of the Target Balances of the run's bots whose markets open. The list shows that candle as the opening of the run.

Code: `src/simulator/validation.py, in trade_plan`; `src/simulator/run_process.py, in worker_jobs`; `src/simulator/clone/venue.py, in SeatRun.fund`

A Validation run's first line states how many of the History data's fills since 12 April 2026 name a bot, out of all its fills since that day, and the first and last of those named fills in UTC. The span runs to the moment the run starts, across years, and nothing restarts on 1 January. The line also states how many of those fills have no bot, and how many that no piece names read as the bot of their market. Each fill's bot comes from the one function that History's Bot column reads, as [Where the cell values come from](history.md#where-the-cell-values-come-from) says. So the line and History's read line give each fill the same bot. Each count comes from the store's one fill count, as [How many fills the record holds](history.md#how-many-fills-the-record-holds) says. Only a fill that names a bot is in the run. Live names the bot behind older fills once, at launch, as [Where the trade record is kept](history.md#where-the-trade-record-is-kept) says.

Code: `src/simulator/run_process.py, in run_validation`; `src/simulator/ytd_trade_source.py, in YtdTradeSource.named_span`; `src/simulator/ytd_trade_source.py, in span_line`; `src/simulator/clone/exchange/history_store.py, in order_bot`; `src/exchange/history_store.py, in RECORD_START_S`

The run's process moves its own log folder to a temporary folder before the run starts. Before that move, it holds Live's trade folder, so every History reader of the run reads Live's trade record and gate logs.

Code: `src/simulator/run_process.py, in run_copy`; `src/simulator/ytd_trade_source.py, in held_trade_dir`

After the opening, the History data's fills for the bot are laid over its run. The copy's bot ticks and decides on its own. Each order that it sends is its answer, and the venue keeps the order before it answers. An order in the candle of a recorded fill, on that fill's side, fills at the recorded price. The venue refuses each other order, so a decision that the record holds no fill for moves nothing. When the candle of a recorded fill closes with no matching order, the venue re-zeroes the bot's holding to its Target Balance at the recorded price.

Code: `src/simulator/clone/venue.py, in TabletVenue._record_match`; `src/simulator/clone/venue.py, in TabletAccount.book_record`

```python
for index, fill in enumerate(self.record):
    if index in self._taken or fill.side != ask.side:
        continue
    if fill.candle_ms <= ask.at_ms < fill.candle_ms + step_ms:
        return index
return None
```

So before each recorded trade's candle, the copy holds the position that the record gives it. Its answer in that candle comes from the tablet, its settings and that position. Nothing in the answer comes from the recorded trade in that candle.

A candle agrees when the copy's first order in it is on the recorded side. A candle differs when that order is on the other side, or when the copy sends no order in it. A candle after the 5-minute block where Stop ended the run shows not reached. A bot that does not run shows each of its candles as not run, with the reason.

Code: `src/simulator/validation.py, in answer_candles`

For a candle that differs with no order, the run names the first difference that it finds, in this order:

| Difference | What the run reads | Code |
| --- | --- | --- |
| A setting | A setting that Live's gate row at the fill holds, and that the seated bot holds differently. The run reads the five TA flags, Profit Folding, the Target Balance anchor and Max Growth Per Cycle. | `src/simulator/validation.py, in setting_difference` |
| An indicator vote | The copy's first blocker on that side is the TA gate. The line names the blocker, the copy's vote and the vote in Live's row. | `src/simulator/validation.py, in missing_order_difference` |
| A gate | The first gate that the copy's own gate row names as the blocker on that side, in the order of the gate chain. | `src/simulator/validation.py, in first_blocker` |
| An armed side | The copy's side was armed and it sent no order. The line names the copy's newest refusal line in the candle. | `src/simulator/validation.py, in missing_order_difference` |

The copy's gate row is the newest row that the copy wrote for the bot before the candle closed. Live's gate row is the row that Live wrote within five minutes of the fill, in the History data's gate logs. A fill older than those logs has no row from Live, so the run names no setting for it.

Code: `src/simulator/validation.py, in CopyRows.row_in_force`; `src/simulator/validation.py, in live_fire_rows`

The tablet holds 5-minute candles. While a candle forms, the copy reads a price that moves through the candle's open, high, low and close. [The price inside a candle](#the-price-inside-a-candle) says how. A sale or a buy whose price the candle reached happens in that candle. A recorded fill that no order took moves the holding, and leaves the copy's own record of its last trade as it was.

Code: `src/simulator/clone/venue.py, in TabletMarket.price`

The Trading Gate Activity shows one line for each bot, and each line names the run. It counts the recorded trade candles, the candles that agree and differ, and the other candles where the copy sent an order that the record holds no fill for. A second line names the first candle that differs, the recorded trade, the first difference and Live's build there. [Live's build at each difference](#lives-build-at-each-difference) says how the run reads that build. A third line counts the bot's differences by what the run reads of Live's code at each one. The last line says that each candle's row is in the Simulator's own log.

Code: `src/simulator/validation.py, in BotBaseline.lines`; `src/simulator/validation.py, in BotBaseline.code_line`; `src/simulator/validation.py, in ValidationRun.lines`

The run writes those lines and the list to the Simulator's own log, one row on each line. Each row names the run, the bot and the kind of row. A bot has one row of its own, one row for each recorded trade's candle, and one row for each other candle where the copy sent an order that the record holds no fill for. A row holds its figures as JSON. A candle's row holds the copy's answer, the venue's answer, the difference and Live's build there. The row of an unmatched candle also holds Live's build there. The bot's row holds the counts, the first difference and the count of each reading of Live's code.

Code: `src/simulator/validation.py, in log_list`; `src/simulator/validation.py, in unmatched_candles`

```python
ROW_LOG_FORMAT = "Validation baseline (run %s): %s %s %s"
BOT_ROW = "bot"
CANDLE_ROW = "candle"
UNMATCHED_ROW = "unmatched"
CODE_FIELD = "live_code"
```

### Live's build at each difference

The run names the build that Live ran at each candle that differs. It does the same at each candle where the copy sent an order that the record holds no fill for. Then it says whether that build's gate and indicator code differs from the copy's, is the copy's, or is not known.

Code: `src/simulator/validation.py, in marked`; `src/simulator/live_code.py, in LiveCode.mark`

The run reads three records of the builds that Live ran. The facts of a recorded fill name the build that placed its order. The launch line of Live's trading variables log names the build at each launch. Live's console launch logs are one file for each launch, in Live's log folder. The first line of each names the launch moment, in the computer's own time, and the program file, whose name carries the build. The newest record at or before the candle names the build that Live ran there.

Code: `src/simulator/live_code.py, in console_launches`; `src/simulator/live_code.py, in snapshot_launches`; `src/simulator/live_code.py, in LiveCode.launch_at`

The program carries a record of code changes, so the run needs no git. Each build writes the record. For each commit that the building clone holds, on every branch, the record keeps a digest of the gate and indicator code at that commit. It also keeps the digest of the code that the build itself holds. The run compares the digest of Live's build with the build's own digest.

Code: `tools/spec_common.py, in code_record`; `tools/spec_common.py, in bake_code_record_datas`; `src/simulator/live_code.py, in CodeRecord.digest_of`

The gate and indicator code is the gate chain, the vote, the indicators and the tick that feeds them:

```python
GATE_CODE_PATHS: tuple[str, ...] = (
    "src/trading/indicators",
    "src/trading/gate_chain.py",
    "src/trading/ta_engine.py",
    "src/trading/ta_signal_provider.py",
    "src/trading/vote_floor.py",
    "src/trading/vote_boost.py",
    "src/trading/band_touch.py",
    "src/trading/candle_feed.py",
    "src/trading/otd_math.py",
    "src/trading/target_bands.py",
    "src/trading/zone_phase.py",
    "src/trading/scrumming_bot.py",
    "src/trading/scrumming/tick_phases.py",
    "src/trading/scrumming/sizing.py",
    "src/trading/scrumming/reentry.py",
    "src/trading/scrumming/target_ramp.py",
)
```

The build keeps no digest of its own code when its files held changes to that code that no commit holds. It also keeps none when the Simulator's copy was not rewritten from the build's code. Then every candle reads not known, with that reason.

Code: `tools/spec_common.py, in own_unknown`; `tools/spec_common.py, in stale_copy`

The run never says that Live ran the copy's code where the record cannot show it. A candle reads not known when no launch record before it names a build, or when that launch names no build. It also reads not known when the build was made from changes that no commit holds. It reads not known as well when the record does not hold the build, or when the program carries no record. A run started from the source files carries no record.

Code: `src/simulator/live_code.py, in UNKNOWN_FORMAT`; `src/simulator/live_code.py, in record_path`

### The re-zero misses

After the baseline, a Validation run looks for potential re-zero misses. It reads them only for a bot whose baseline holds: the bot ran, no recorded trade candle differs, and none is left not reached. Any other bot gets one line that says its misses are not read, with the reason.

Code: `src/simulator/rezero_misses.py, in seat_misses`; `src/simulator/rezero_misses.py, in not_held_reason`

The run reads cycles by the rule that the Charts tab's Cycle Map draws, through the Simulator's own copy of that code. It reads them at the bot's TA Timeframe, so it joins the tablet's 5-minute candles into candles of that size. [The Trading page](../06-trading-tab.md) says what a cycle is. The count starts at the candle where the copy's bot starts, at the bot's BB Tolerance. A cycle that holds none of the copy's fills is a missed cycle. The copy reads 1m and 1w candles from tablets of their own, and the run holds only 5-minute rows. So a bot on 1m or 1w, or on a size the copy does not read, gets one line that says its misses are not read.

Code: `src/simulator/rezero_misses.py, in bot_misses`; `src/simulator/rezero_misses.py, in read_cycles`; `src/simulator/clone/trading/market_cycles.py, in timeframe_rows`; `src/simulator/clone/trading/market_cycles.py, in window_points`; `src/simulator/clone/trading/market_cycles.py, in missed_spans`

Each cycle has three points, and its Lower Extent and Upper Extent come from those points. The Lower Extent is the low of the candle at the cycle's lowest lower-band point. The Upper Extent is the high of the candle at its highest upper-band point. These are the prices where the Cycle Map draws those points. Each extent names its price and the candle that set it.

Code: `src/simulator/rezero_misses.py, in cycle_of`; `src/simulator/clone/gui/native_chart.py, in ChartPainter._draw_cycle_map`

A missed cycle has band points, the candles where its zig-zag turned. A point that ends one missed cycle and begins the next is read once. A point at the upper band is a possible Scrum, and a point at the lower band is a possible Fold. The run reads the copy's gate row in force when the point's candle closed. The point is a potential re-zero miss when two things hold. First, that row holds a Target Delta on the point's side: above zero for a Scrum, below zero for a Fold. Second, the candle's high or low is at least the Minimum Opposing Trade Distance from the copy's last fill on the other side. For a Scrum before the copy's first buy, that fill is the opening.

Code: `src/simulator/rezero_misses.py, in read_point`; `src/simulator/rezero_misses.py, in outside_distance`

```python
TRADE_AT_BAND = {
    BAND_UPPER: (SELL, SCRUM, SignalDirection.BULLISH),
    BAND_LOWER: (BUY, FOLD, SignalDirection.BEARISH),
}
```

For each miss, the run proposes changes by the gates that held the trade in that row:

| The gate that held the trade | What the run proposes | Code |
| --- | --- | --- |
| TA, where the row says that the vote did not carry the side | Lower weights for the indicators that voted against the trade. The run multiplies those weights by one factor below 1, the largest factor at which the vote carries the trade. Each new weight holds three decimals, as the row's weights do. | `src/simulator/rezero_misses.py, in opposing_scale`; `src/simulator/rezero_misses.py, in weight_changes` |
| INT, the Scrumming Interval | The Scrumming Interval set to the Target Delta that the row recorded, as a percent of the row's Target Balance. A Target Delta under one trading fee gets no proposal. | `src/simulator/rezero_misses.py, in propose` |
| TRND or HTF, where the row's own flag is on | That flag turned off: Hold in Uptrend for a Scrum, or the side's higher-timeframe flag. | `src/simulator/rezero_misses.py, in FLAG_OF_GATE` |
| OTD, the Minimum Opposing Trade Distance | Nothing. No change moves a trade past that distance. | `src/simulator/rezero_misses.py, in HELD_BY_DISTANCE` |
| Any other gate | Nothing. The miss names the gate. | `src/simulator/rezero_misses.py, in NO_CHANGE_FOR_GATE` |

Two limits hold every proposal. At the proposed weights, at least three indicators with a weight above zero vote the trade's direction. The tally reads that direction, and its confidence is above the most that two indicators reach. A change that moves one gate while another gate still holds the trade is not written. A miss with no proposal keeps its name and says why.

Code: `src/simulator/rezero_misses.py, in vote_carries`; `src/simulator/clone/trading/ta_engine.py, in three_agree`

An indicator that abstained is no vote. The copy's gate row marks it, as Live's gate row does. The run counts neither that indicator nor its weight, and it proposes no weight for it.

Code: `src/simulator/rezero_misses.py, in panel_signals`; `src/simulator/rezero_misses.py, in carriers`; `src/simulator/clone/trading/scrumming/snapshots.py, in _build_panel_snapshot`

```python
ABSTAINED_KEY = "abstained"
```

Each proposed figure names its record: the time of the copy's gate row, and the field that the run read in it.

Code: `src/simulator/rezero_misses.py, in RECORD_FORMAT`

The Trading Gate Activity shows one line for each bot, and each line names the run. It names the bot's market and TA Timeframe. It counts the bot's market cycles, the cycles with no fill, their band points, the potential misses and the misses with a proposal. A second line names the bot's first miss. It gives the trade, the candle and its size, and the cycle's start and end. It gives the Lower Extent and the Upper Extent, each with its candle. Then it gives the gate and the proposal. The next line says that each miss's row is in the Simulator's own log. The last line names the report file.

Code: `src/simulator/rezero_misses.py, in BotMisses.lines`; `src/simulator/rezero_misses.py, in run_lines`; `src/simulator/rezero_misses.py, in REPORT_LINE_FORMAT`

The run writes one row for each bot and one row for each miss to the Simulator's own log, after the baseline's rows. Each row names the run, the bot and the kind of row, and holds its figures as JSON. Each row holds the bot's TA Timeframe. A miss's row holds the candle, the cycle, the cycle's three points and its extents. It holds the candle's price, the Target Delta and the last fill on the other side. It also holds the gate row's blockers and each proposed change with its record, or why no change is proposed. Last, it holds Live's build at that candle, as [Live's build at each difference](#lives-build-at-each-difference) says.

Code: `src/simulator/rezero_misses.py, in log_rows`; `src/simulator/rezero_misses.py, in Miss.row`; `src/simulator/rezero_misses.py, in code_row`

```python
ROW_LOG_FORMAT = "Re-zero misses (run %s): %s %s %s"
BOT_ROW = "bot"
MISS_ROW = "miss"
```

At the end of each Validation run, after Stop as well, the run's process writes one report of the run's re-zero misses. The report is a Markdown file in the `simulator` folder of the Simulator's logs, and its name carries the run's name. The process writes the file whole, as the one writer of the set. The Trading Gate Activity names the file, or says that it was not written.

Code: `src/simulator/run_process.py, in write_miss_report`; `src/simulator/rezero_misses.py, in report_place`

The report names the run and the moment that it was written. It says what a cycle is and how its extents are read. A table gives each bot's TA Timeframe, its cycles, its cycles with no fill, its band points, its misses and its misses with a proposal. For a bot whose misses are not read, the table gives the reason. Then each miss has a part of its own. The part gives the candle and its size, the trade, its side and its price, and the cycle's start and end. It gives the cycle's three points, each with its band and its candle. It gives the Lower Extent and the Upper Extent, each with its candle. It gives the gate that held the trade, the Target Delta and the last fill on the other side. It gives the Minimum Opposing Trade Distance and the time of the copy's gate row. Last, it gives each proposed change with its record, or why none is proposed, and Live's build at that candle.

Code: `src/simulator/rezero_misses.py, in report_text`; `src/simulator/rezero_misses.py, in bot_table`; `src/simulator/rezero_misses.py, in miss_section`

```python
REPORT_NAME_FORMAT = "rezero_misses-{run_id}.md"
```

### The Validation Directed Back Test

A Validation Directed Back Test runs a proposal of a finished Validation run. It is a Back Test, and it starts only from Validation. The push takes only a proposal that the Simulator keeps from the last finished Validation run, and only while the tab shows Validation. The run's process refuses a job that holds no Experimental Configuration.

Code: `src/simulator/directed_back_test.py, in configuration_of`; `src/simulator/run_process.py, in run_directed`

The push makes an Experimental Configuration. It is the bot's seated settings with the proposal's changes, and nothing else. A setting change puts the proposed value under the setting's own name. A weight change goes into the bot's own indicator weights, over the weights that the bot already holds. A weight change that names no indicator of the copy stops the run before the bot starts.

Code: `src/simulator/directed_back_test.py, in changed_settings`; `src/simulator/directed_back_test.py, in ExperimentalConfiguration`

Each configuration gets the next number, written as ID and at least four digits. The Simulator keeps the last number in a file of its own folder, so no two pushes share a number.

Code: `src/simulator/directed_back_test.py, in next_number`

```python
NAME_FORMAT = "Experimental Configuration ID{number:04d}"
REGISTER_FILE = "experimental_configurations.json"
LAST_NUMBER_KEY = "last_number"
```

The push also saves the Experimental Configuration as a Back Test Configuration, under the same name, as [Saved Back Test Configurations](#saved-back-test-configurations) says. It saves the bot's record with the proposal's changes in it. Its count of price paths and its noise range are the Back Test's last used, and its TA Weights are the Back Test's. The span, the budget and the tablet folder stay with the Directed run. One line on the Trading Gate Activity names the saved configuration and its file.

Code: `src/simulator/back_test_configurations.py, in injected_setup`; `src/simulator/back_test_configurations.py, in inject`

The run reads what the Validation run read. It reads the same Stone Tablets in the Simulator's tablet folder. The bot opens at the same recorded fill, runs over the same span and holds the same budget. The run checks no tablet and adds no candle. Only the bot that the proposal names runs.

Code: `src/simulator/run_process.py, in run_tapes`; `src/simulator/directed_back_test.py, in run`

After the opening, the fills that the History data books to the bot are laid over the run as its baseline, as in Validation. The copy's bot ticks and decides on its own, with the configuration's settings. In a candle that holds a recorded fill, the venue answers from the record, as [The Validation baseline](#the-validation-baseline) says. An order on the recorded side fills at the recorded price, and the venue refuses each other order in that candle. When that candle closes with no matching order, the venue re-zeroes the holding to the bot's Target Balance at the recorded price. In a candle that holds no recorded fill, the venue fills the bot's order from the tablet under the market's rules. [The Simulator's venue and the run's clock](#the-simulators-venue-and-the-runs-clock) says how. So the configuration can take a re-zero that the YTD missed, and no result is forced.

Code: `src/simulator/bot_workers.py, in run_worker`; `src/simulator/clone/venue.py, in TabletVenue.place_order`; `src/simulator/clone/venue.py, in TabletVenue._answers_from_record`

```python
def _answers_from_record(self, market: TabletMarket) -> bool:
    if not self.fills_beyond_record:
        return bool(self.record)
    now_ms = market.now_ms()
    return any(
        fill.candle_ms <= now_ms < fill.candle_ms + market.step_ms
        for fill in self.record
    )
```

Only the Directed Back Test turns on the worker's switch for this. A Validation run leaves it off, so its venue answers every order from the record and refuses each order that the record does not hold.

Code: `src/simulator/directed_back_test.py, in run`; `src/simulator/run_process.py, in worker_jobs`; `src/simulator/bot_workers.py, in WorkerJob`

The run has a process of its own, and its bot runs in a worker process below normal priority, as [Each run in its own process](#each-run-in-its-own-process) says. The run's process is the one writer of the Simulator's logs. Each line names the run, and the run's name starts with the Back Test's mode.

Code: `src/simulator/run_process.py, in run_copy`; `src/simulator/bot_workers.py, in run_side_by_side`

While the run goes, the bot's row reads running where the Validation fleet still holds that bot. Stop on that row ends the run at the 5-minute block that it reached. The mode buttons, Clear Fleet, Start Run and the command bar write one line and do nothing until the run ends.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._push_proposal`; `src/gui/simulator/sim_react_trading_tab.py, in SimTradingTabReact._push_proposal`

The Trading Gate Activity shows the run's lines. Each line of the run names the run and the configuration:

| Line | When it shows | Code |
| --- | --- | --- |
| The configuration's name, the Validation run and the proposal | At the press | `src/simulator/directed_back_test.py, in pushed_line` |
| The Validation run and the proposal, then the tablet folder, the span and the budget | At the start | `src/simulator/directed_back_test.py, in START_FORMAT`; `src/simulator/directed_back_test.py, in TAPES_FORMAT` |
| The bot's clock and the fills so far | Once a minute, by the computer's clock | `src/simulator/bot_workers.py, in SideProgress` |
| The copy's span, sales, buys and refused orders | At the end | `src/simulator/run_process.py, in copy_end_lines` |
| The copy's sales and buys, how many of them fell where the record holds none, and the units that it holds at its end, beside the History data's sales and buys for that bot over the same span and the units that the YTD holds with them | At the end | `src/simulator/directed_back_test.py, in result_row`; `src/simulator/directed_back_test.py, in TRADES_FORMAT` |
| Each re-zero that the copy took where the record holds none, with its side, units, price and time | At the end | `src/simulator/directed_back_test.py, in taken_line`; `src/simulator/directed_back_test.py, in TAKEN_FORMAT` |
| The fills that the copy made in the proposal's missed cycle, with the first one | At the end | `src/simulator/directed_back_test.py, in cycle_line` |
| The market cycles, the cycles with no fill and the potential re-zero misses, beside the same counts of the Validation run | At the end | `src/simulator/directed_back_test.py, in misses_line` |
| Where the rows are | At the end | `src/simulator/directed_back_test.py, in ROWS_LINE_FORMAT` |
| Why the bot did not run to its end | In place of the end lines | `src/simulator/directed_back_test.py, in UNFINISHED_FORMAT` |

The sales and buys line counts each fill of the bot's account: the bot's own fills and the recorded fills that the venue booked. The copy's span line counts only the bot's own fills. The units that the YTD holds are the bot's units at its opening, moved by the recorded fills over the span.

Code: `src/simulator/clone/venue.py, in TabletVenue.units_held`; `src/simulator/directed_back_test.py, in result_row`

The run reads its potential re-zero misses from the fills of the bot's account and the copy's gate rows. [The re-zero misses](#the-re-zero-misses) says how. The run lists no baseline of candles.

Code: `src/simulator/rezero_misses.py, in free_misses`

The run writes its rows to the Simulator's own log. A configuration row holds the number, the Validation run, the proposal's changes and each setting of the configuration. A result row holds the figures of the sales and buys line. A taken row follows for each re-zero that the copy took where the record holds none. Then one row for the bot and one row for each potential re-zero miss follow, in the form of the re-zero miss rows. Each row names the run.

Code: `src/simulator/directed_back_test.py, in log_row`; `src/simulator/directed_back_test.py, in configuration_row`; `src/simulator/directed_back_test.py, in taken_row`

```python
ROW_LOG_FORMAT = "Validation Directed Back Test (run %s): %s %s %s"
CONFIGURATION_ROW = "configuration"
RESULT_ROW = "result"
TAKEN_ROW = "taken"
```

The sales and buys line sets the copy beside Live. The trades of the History data are Live's. The run's trades take the record's prices in each candle that holds a recorded fill, and the tablet's prices elsewhere. So the two sides differ by the configuration, and also by each difference between the copy and Live. A run that sets two configurations side by side on the copy is in development.

### The kept proposals

The Simulator keeps the proposals of the last finished Validation run in a file of its own folder. Each Validation run writes the file again at its end, Stop included, after its re-zero miss report. A run with no proposal leaves the file with none. A run that fails, or whose process is lost, writes nothing, and the kept proposals stay.

Code: `src/simulator/run_process.py, in run_on_copy`; `src/simulator/directed_back_test.py, in keep`

```python
KEPT_FILE = "validation_proposals.json"
RUN_ID_KEY = "run_id"
PROPOSALS_KEY = "proposals"
TAPES_KEY = "tapes"
```

The file names the run. It holds each proposal with its bot, its missed trade, its candle, its cycle and its changes. With a proposal, it also holds what a push reads: the tablet folder, the start of the run's clock and the budget. For each proposed bot, it holds the seated record, the span and the re-zero miss row.

Code: `src/simulator/directed_back_test.py, in kept_bytes`; `src/simulator/directed_back_test.py, in RunTapes`

The Sim tab reads the file when it opens, in both builds. It reads the file again when a Validation run's end reaches it. So a push before the program closes and a push after it read the same file. Push to Back Test offers the proposals that the tab read.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._read_kept_proposals`; `src/gui/simulator/sim_react_trading_tab.py, in SimTradingTabReact._read_kept_proposals`; `src/simulator/directed_back_test.py, in read_kept`

| Line | When it shows | Code |
| --- | --- | --- |
| The run, its count of proposals and the file | At a Validation run's end | `src/simulator/directed_back_test.py, in KEPT_FORMAT` |
| Why the file was not written, and whether an earlier set stays in it | In place of that line | `src/simulator/directed_back_test.py, in UNKEPT_FORMAT`; `src/simulator/directed_back_test.py, in STALE_FORMAT` |
| The count of proposals that the tab read, their run and the file | When the tab opens, and at a Validation run's end | `src/simulator/directed_back_test.py, in READ_FORMAT` |
| That the file keeps no proposal | When the tab finds no file | `src/simulator/directed_back_test.py, in ABSENT_FORMAT` |
| Why the file could not be read | When the file does not parse, or a field is missing or of the wrong kind | `src/simulator/directed_back_test.py, in UNREAD_FORMAT`; `src/simulator/directed_back_test.py, in kept_of` |
| That the file names another run | At a Validation run's end, when the file still names an earlier run | `src/simulator/directed_back_test.py, in OTHER_RUN_FORMAT` |

Each line shows on the Trading Gate Activity and goes to the Simulator's own log. The tab adds its line to the end of that log and rotates nothing. So each run's process stays the writer that rotates the Simulator's logs.

Code: `src/simulator/directed_back_test.py, in logged_line`; `src/simulator/run_process.py, in logged`

The file holds each proposed bot's seated record, so a push reads no bot from the sim fleet file. A bot that the Validation fleet no longer holds still runs, and no row reads running for it. A push reads the Stone Tablets in the tablet folder that the file names. Where the bot's tablet is gone, the run ends with one line that names the missing tablet. A run adds candles to a tablet and changes none that it holds. So a tablet still on disk gives the push the same candles.

Code: `src/simulator/run_process.py, in copy_seats`; `src/simulator/run_process.py, in NO_COPY_TABLET_FORMAT`

Where the file is missing or cannot be read, the tab holds no proposal. Push to Back Test then writes its one line and starts nothing. A file that cannot be read stays until the next Validation run writes the file again.

### The User Directed Back Test

Start Run under Back Test starts a User Directed Back Test. It runs the bots that you configure: every bot row of the exchange on show, Scrumming, Extractor and each variant. No History trade is laid over the run, so the venue fills each order from the tablet.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._run_bots`; `src/simulator/run_process.py, in run_back_test`; `src/simulator/user_back_test.py, in run`

Start Run first opens the price paths chooser, as [The choosers](#the-choosers) says. You set the number of price paths and the noise range there. The chooser opens on the values last used. The first time, it opens on 1 path and on a noise range of 10 to 25 percent. The values are kept in the Simulator's own options file, apart from Live's settings. Cancel starts nothing.

Code: `src/gui/simulator/sim_price_paths_choice.py, in ask_price_paths`; `src/simulator/sim_options.py, in back_test_paths`; `src/simulator/price_paths.py, in path_setting`

A price path is one play of the tablets through every bot of the run, from a fresh start of each bot. The path plays each tablet forward to its last candle. Then it plays the candles backward: in reverse order, each with its open and its close exchanged. The run's clock does not go back. The backward candles carry clock times after the tablets' end, so a path's clock ends after the tablets' last candle. Every market of a run turns back at the same moment, the latest close that the run's tablets hold. The backward candles keep no weekday and no time of day of the tablet's candles.

Code: `src/simulator/price_paths.py, in path_rows`; `src/simulator/user_back_test.py, in path_plan`; `src/simulator/price_paths.py, in path_end_ms`

The noise changes each candle's move. A candle's move is its change from the close before it. The path makes that move larger or smaller by a share between the two ends of the noise range. It draws the share and the direction again for each candle. Each candle starts from the path's own close before it, so each path is a different price path with the tablet's shape. A candle's high stays its highest price, and its low stays its lowest. Volumes stay as the tablet holds them. A noise range of 0 to 0 plays the tablet's own prices.

```python
DEFAULT_NOISE_LOW_PCT = 10.0
DEFAULT_NOISE_HIGH_PCT = 25.0
MOST_NOISE_PCT = 99.0
```

Code: `src/simulator/price_paths.py, in factors`; `src/simulator/price_paths.py, in path_rows`

A price path takes a noise range from 0 to 99 percent only, with its low end at or under its high end. A range outside that is refused when the path is made. So each candle's move keeps its direction, and the candle's high and low still bound its open and its close.

Code: `src/simulator/price_paths.py, in PricePath`; `src/simulator/price_paths.py, in noise_range`

Every bot of one path reads the same prices. One function makes the rows of each market, for a Scrumming bot's own market and for each market that an Extractor's account lists. The draws of one market on one path come from four values alone: the run's seed, the path's number, the exchange and the asset. So two bots on one path read the same prices, in one worker or in two. The run's seed comes from the run's name, and a line at the start names it.

Code: `src/simulator/user_back_test.py, in market_rows`; `src/simulator/price_paths.py, in market_seed`; `src/simulator/price_paths.py, in run_seed`

The noise enters in the worker, before any bot of the path starts. The first reader after it is the Simulator's venue, and each bot reads the path's candles only through that venue: its indicators, its gate chain, its Phantom Bots, its ticker and order book, and its fills. In one worker, all the bots of one market read one list of the path's candles. A market that an Extractor lists opens only on candles whose times, closes and volumes equal what its listing read. Otherwise it does not open.

Code: `src/simulator/clone/venue.py, in TabletMarket`; `src/simulator/clone/venue.py, in TabletAccount.market_of`; `src/simulator/clone/venue.py, in ListedMarket.holds`

The noise stays in the worker's memory. A run opens each Stone Tablet to read only, and it writes no tablet. The run also takes the sha256 of each tablet file that it reads, before its workers start and after they end. One line then says that every file reads the same, or names each file that does not. A tablet whose 5-minute file holds a price at or under zero makes no price path, and its bot's line says so.

Code: `src/simulator/clone/trading/stone_tablets/storage.py, in read_tablet`; `src/simulator/price_paths.py, in tablet_digests`; `src/simulator/user_back_test.py, in tablets_line`

Each bot is the Simulator's own copy of Live's bot, built from the bot's saved record. A Scrumming bot runs over the 5-minute tablets of its own market, from the first candle's close to the close of the path's last backward candle. It starts holding its Target Balance in units and no cash, so each buy spends sale money. It votes at the Back Test's TA Weights, and its own weights stand over them where its record holds any.

Code: `src/simulator/user_back_test.py, in each_seat`; `src/simulator/user_back_test.py, in seat_terms`; `src/simulator/clone/venue.py, in SeatRun.fund`

An Extractor starts holding its pool, the Chunk size, in its base currency. Its account lists each market that has a 5-minute tablet on its exchange, quoted in that base currency. The Extractor ranks those markets by 24-hour volume and trades them, as Live's does. Its base currency must be one that the tablets are quoted in. Otherwise the bot does not run, and its line says why.

Code: `src/simulator/user_back_test.py, in extractor_seat`; `src/simulator/clone/venue.py, in ListedMarket`; `src/simulator/clone/venue.py, in pool_units`

Each bot runs alone in a worker process of its own, with a clock and an account of its own, below Live's priority. Two kinds of bots run together in one worker, on one account and one clock, as on Live. They are bots that a Smart Wire joins, and an Extractor with a Scrumming bot that holds its base currency. Those bots register with the copy's own bot manager, which restores the fleet's Smart Wires. So each sale routes its profit through the copy's own wire code. At the run's end, the wire rows and the wire ledgers of path 1 go back to the Sim tab, which saves them.

Code: `src/simulator/user_back_test.py, in worker_groups`; `src/simulator/user_back_test.py, in join_bots`; `src/simulator/user_back_test.py, in merged_wires`

Each path has workers of its own. The paths run one after another or side by side, and the workers of path 1 start first. The run never holds more workers than the number of Simulator bots that run at once, as [Each run in its own process](#each-run-in-its-own-process) says. Pause Live During Simulations holds for the whole run, as [Live paused during a run](#live-paused-during-a-run) says. The workers of a path write their log lines under the run's name with the path's number after it.

Code: `src/simulator/user_back_test.py, in worker_jobs`; `src/simulator/bot_workers.py, in run_side_by_side`; `src/simulator/user_back_test.py, in PATH_RUN_FORMAT`

The Sim tab draws path 1. Each worker of path 1 sends its bots' fills as the copy makes them, and its bots' newest votes once a second. It sends each bot's saved figures at most once every two seconds. A bot's row reads running when its first figures arrive. It reads stopped at its end, and with two or more paths it reads stopped when the whole run ends. The workers of every other path send no fill, no vote and no figure to the tab. They write to the Simulator's logs, and they send each bot's end figures to the run.

Code: `src/simulator/bot_workers.py, in run_back_test_worker`; `src/simulator/bot_workers.py, in CopyFeed.send_stats`; `src/simulator/user_back_test.py, in ShownRelay`

Each worker of path 1 also sends the Sim tab the candles of each market that its bots read, as each closes, once a second and at its end. It sends at most the newest 300 of a market at a time. While the tab holds a run's candles for a market, the Replay chart and the VWAP window draw them in place of the tablet's candles, in both builds. So path 1's fills are marked on the candles that made them. The tab keeps the candles until the next run starts.

Code: `src/simulator/bot_workers.py, in CopyFeed.send_candles`; `src/gui/main_tabs/simulator_tab_surface.py, in run_candles_of`; `src/simulator/run_feed.py, in CHART_CANDLES`

At each worker's end, the worker reads the candles that its venue holds for each market, beside the tablet's candles played the same way with no noise. For each candle, it reads the share by which the noise made the candle's move larger or smaller, and whether the candle's high and low still bound its open and its close. It also finds the newest candle the bots read, the candle of the last fill and the newest candle sent to the chart, and whether each differs from the tablet's candle at its place.

Code: `src/simulator/user_back_test.py, in market_readings`; `src/simulator/price_paths.py, in read_noise`; `src/simulator/user_back_test.py, in opened_reading`

The run then joins the readings of each path. Path 1 gets a line on the Trading Gate Activity, and every path gets a row in the report and in the Simulator's own log. The line and the row name the lowest and the highest noise applied in percent, the candles noised, the candles moved outside the range set, and the noised candles whose high or low no longer bounds the open and the close. For each market of path 1, a line names the sha256 of its candles and the three candles above, each against the tablet's candle. With two or more paths, one more line joins every path. A path with a candle outside the range, a broken candle, or two sets of candles for one market writes its line as a warning.

Code: `src/simulator/user_back_test.py, in path_reading`; `src/simulator/user_back_test.py, in reading_lines`; `src/simulator/user_back_test.py, in run_readings`

| Line on the Trading Gate Activity | When | Code |
| --- | --- | --- |
| The bots, the tablet folder, the span and the funding | At the start | `src/simulator/user_back_test.py, in START_FORMAT` |
| The count of price paths, the moment the tablets turn back, the run clock's end, the noise range and the seed | At the start | `src/simulator/user_back_test.py, in PATHS_FORMAT` |
| The count of TA Weights, and how many differ from the built-in figures | At the start | `src/simulator/user_back_test.py, in WEIGHTS_FORMAT` |
| Why a bot does not run: no settings, no 5-minute tablet, or a market that the venue does not open | At the start | `src/simulator/run_process.py, in COPY_UNSEATED_FORMAT`; `src/simulator/market_rules_reader.py, in UNOPENED_FORMAT` |
| The bots that run together in one worker | At the start | `src/simulator/user_back_test.py, in JOINED_FORMAT` |
| Whether each tablet file that the run read holds the same sha256 as at the start | At the end | `src/simulator/user_back_test.py, in tablets_line` |
| On path 1, the noise applied: its lowest and highest share, the candles noised, those outside the range set and the broken candles | At the end | `src/simulator/user_back_test.py, in NOISE_FORMAT`; `src/simulator/user_back_test.py, in SPLIT_FORMAT`; `src/simulator/user_back_test.py, in UNLINED_FORMAT` |
| On path 1, for each market, the sha256 of its candles and the newest candle the bots read, the candle of the last fill and the newest candle sent to the chart, each against the tablet's candle | At the end | `src/simulator/user_back_test.py, in READERS_FORMAT`; `src/simulator/user_back_test.py, in LISTED_FORMAT` |
| With two or more paths, the noise of every path joined | At the end | `src/simulator/user_back_test.py, in ALL_PATHS_FORMAT` |
| On path 1, each bot's span, sales, buys and refused orders | At the end | `src/simulator/run_process.py, in COPY_END_FORMAT`; `src/simulator/user_back_test.py, in end_lines` |
| On path 1, each bot's units sold and bought, the cash that its trades moved, and its fees | At the end | `src/simulator/user_back_test.py, in FIGURES_FORMAT`; `src/simulator/user_back_test.py, in EXTRACTOR_FIGURES_FORMAT` |
| On path 1, each reason that the venue refused an order, with its count | At the end | `src/simulator/user_back_test.py, in REFUSALS_FORMAT` |
| Why a bot did not run to its end: on path 1 each time, and on every other path unless Stop ended the run | At the end | `src/simulator/run_process.py, in COPY_UNFINISHED_FORMAT` |
| How many bot runs over the paths reached their end, each one that Stop cut short, and how many did not start | At the end, after Stop | `src/simulator/user_back_test.py, in stopped_line` |
| Each bot's lowest, middle and highest units held at a path's end, with how many paths ended, the noise range and the tablets' stretch | At the end | `src/simulator/user_back_test.py, in SPREAD_FORMAT`; `src/simulator/user_back_test.py, in NO_SPREAD_FORMAT` |
| The bots that ran, with the sales and buys of all paths | At the end | `src/simulator/user_back_test.py, in SUMMARY_FORMAT` |
| The Smart Wires and wire ledgers that go back to the fleet | At the end | `src/simulator/user_back_test.py, in WIRES_FORMAT` |
| The report's file | At the end | `src/simulator/user_back_test.py, in write_report` |

At the run's end, the run reads each bot's units held at the end of each path. A Scrumming bot's units are the units that it opened with, plus each unit that it bought, less each unit that it sold. An Extractor's units are its pool in its base currency, plus its sales, less its buys and its fees. For each bot, the run writes the lowest, the middle and the highest of those figures. With an even count of paths, the middle is halfway between the two middle figures. Only a path that ran to its end counts, so a Stop leaves out the paths that it cut short. A bot that ended no path gets a line that says so.

Code: `src/simulator/user_back_test.py, in run_spreads`; `src/simulator/price_paths.py, in spread`; `src/simulator/bot_workers.py, in bot_end`

The run writes one report file. Its head names the count of price paths, the noise range, the seed and the stretch of the tablets. Its first table holds one row for each bot of each path. Its second table holds one row for each bot, with its lowest, middle and highest units. The run also writes rows to the Simulator's own log, each naming the run: one for the run, one for each bot of each path, and one for each bot's lowest, middle and highest units.

Code: `src/simulator/user_back_test.py, in report_text`; `src/simulator/user_back_test.py, in spread_rows`; `src/simulator/user_back_test.py, in log_row`

The report's third table holds one row for each path's noise. Its fourth table holds one row for each market of each path, with the candles that its readers read. The Simulator's own log gets one noise row for each path and one reader row for each market of each path.

Code: `src/simulator/user_back_test.py, in noise_rows`; `src/simulator/user_back_test.py, in reader_rows`; `src/simulator/user_back_test.py, in NOISE_ROW`

```
ROW_LOG_FORMAT = "User Directed Back Test (run %s): %s %s"
```

### Saved Back Test Configurations

A Back Test Configuration is a saved Back Test setup, kept so that it can run again. It holds a name, who made it, the exchange, each bot's saved record, the Smart Wires and their ledgers, the count of price paths, the noise range and the TA Weights. It holds no date. Each run plays the tablets that the Simulator's tablet folder holds at that time, and each path turns back at the latest close that they hold.

Code: `src/simulator/back_test_configurations.py, in BackTestConfiguration`; `src/simulator/user_back_test.py, in path_plan`

A configuration refuses a wrong value when it is made. Its name must be text, and its source must be the user or Validation. Its exchange must be named, and each bot's record must hold its bot id and its settings. Its count of price paths and its noise range must be ones that a price path takes, and each TA Weight must be a finite number.

Code: `src/simulator/back_test_configurations.py, in field_fault`; `src/simulator/price_paths.py, in path_setting`

The Simulator keeps every configuration in one file of its own folder, apart from Live's files. One function writes the file, and one function reads it. A name saved again replaces the earlier configuration of that name. Saving writes no Stone Tablet and no file of Live.

Code: `src/simulator/back_test_configurations.py, in save_configuration`; `src/simulator/back_test_configurations.py, in read_configurations`

```python
CONFIGURATIONS_FILE = "back_test_configurations.json"
CONFIGURATIONS_KEY = "configurations"
USER_SOURCE = "user"
VALIDATION_SOURCE = "validation"
```

Two things save a configuration. Save Back Test Configuration saves the bots on show, as [The fleet and run buttons](#the-fleet-and-run-buttons) says. A push from Validation saves its Experimental Configuration under the same name, as [The Validation Directed Back Test](#the-validation-directed-back-test) says. The user's setup and the Validator's take the same shape.

Code: `src/simulator/back_test_configurations.py, in fleet_setup`; `src/simulator/back_test_configurations.py, in injected_setup`

A saved entry that cannot be read, or that has a blank name, is left out of the list, and one line names it. While any entry cannot be read, a save writes one line and changes nothing, so no saved configuration is lost.

Code: `src/simulator/back_test_configurations.py, in setup_of`; `src/simulator/back_test_configurations.py, in UNREAD_ROWS_FORMAT`

Start Run under Back Test lists the bots on show and each saved configuration, as [The choosers](#the-choosers) says. With no bot on the exchange on show, it lists the saved configurations only. A saved configuration runs its own bots, Smart Wires, TA Weights, price paths and noise, on its own exchange. In every other way, its run is the User Directed Back Test above.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._start_back_test`; `src/gui/simulator/sim_react_trading_tab.py, in SimTradingTabReact._start_back_test`

The bots on show take the same shape, with no name. So a saved setup and an unsaved one reach the run through one function.

Code: `src/simulator/back_test_configurations.py, in run_job`; `src/simulator/back_test_configurations.py, in setup_bots`

The run's first line names the saved configuration. The report's head names it too, and the run's row in the Simulator's own log holds its name. For the bots on show, the report's head says that no configuration was saved.

Code: `src/simulator/user_back_test.py, in CONFIGURATION_FORMAT`; `src/simulator/user_back_test.py, in UNSAVED_SETUP_TEXT`

After a saved configuration's run, its wire rows go back to no fleet. So the fleet's Smart Wires and the saved configuration stay as they were.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._hold_run_wires`; `src/gui/simulator/sim_react_trading_tab.py, in SimTradingTabReact._hold_run_wires`

| Line on the Trading Gate Activity | When | Code |
| --- | --- | --- |
| The configuration's name, who made it, the file, its bots, its price paths and its noise | At a save | `src/simulator/back_test_configurations.py, in SAVED_FORMAT` |
| Why a configuration was not saved | In place of that line | `src/simulator/back_test_configurations.py, in UNSAVED_FORMAT` |
| Why the saved configurations could not be read | At Save Back Test Configuration, and at Start Run under Back Test | `src/simulator/back_test_configurations.py, in UNREAD_FORMAT`; `src/simulator/back_test_configurations.py, in UNREAD_ROWS_FORMAT` |
| That no bot is on the exchange on show, so nothing is saved | At Save Back Test Configuration | `src/simulator/back_test_configurations.py, in NO_BOT_FORMAT` |
| That the save was cancelled | At Cancel on the chooser | `src/simulator/back_test_configurations.py, in SAVE_CANCELLED_TEXT` |
| The saved configuration that the run runs | At the start of its run | `src/simulator/user_back_test.py, in CONFIGURATION_FORMAT` |

### Two configurations side by side

Start Run under Back Test can set two configurations side by side in one run. The Side by side with row of the chooser picks the second, as [The choosers](#the-choosers) says. With None on that row, the run is a run of one configuration, as above.

Code: `src/gui/simulator/sim_price_paths_choice.py, in SimPricePathsChoiceDialog.picked_second`; `src/simulator/back_test_configurations.py, in run_setups`

Both configurations play the same price paths. The run makes one path plan over the bots of both, so both turn back at the same moment, the latest close that the tablets of either hold. It draws the paths once, from one seed, and it hands the same paths to the workers of both. The noise of one market on one path comes from the seed, the path's number, the exchange and the asset. So on each path, both configurations read the same noised candles of a market.

Code: `src/simulator/user_back_test.py, in run`; `src/simulator/user_back_test.py, in path_plan`; `src/simulator/price_paths.py, in run_paths`

The count of price paths and the noise range are the first pick's. The price paths and the noise that the second configuration was saved with are not used in this run. Each configuration keeps its own bots, Smart Wires, TA Weights and exchange.

Code: `src/simulator/back_test_configurations.py, in run_job`; `src/simulator/run_process.py, in RunJob`

The first configuration runs first, and then the second. Each configuration's bots run in workers of their own, as in a run of one. The second's workers write their log lines under the run's name, with the word second and the path's number after it. The Sim tab draws path 1 of the first configuration. The second's workers send no fill, no vote and no figure to the tab, and the second's wire rows go back to no fleet.

Code: `src/simulator/user_back_test.py, in run_side`; `src/simulator/configuration_pair.py, in SECOND_RUN_FORMAT`

One function reads the units that each bot held at the end of each path that it ran to its end. The lowest, middle and highest figures read that function, and so does the comparison, for both configurations. So the two configurations are measured one way.

Code: `src/simulator/user_back_test.py, in ended_units`; `src/simulator/user_back_test.py, in side_coin_units`

The comparison is by coin. A coin is one currency on one exchange: a Scrumming bot's asset, or an Extractor's base currency. A configuration's units of a coin on a path are the sum of the units of its bots that hold that coin. For each path and each coin that either configuration holds, the run states the units of each configuration, which holds more and by how many units.

Code: `src/simulator/configuration_pair.py, in coin_units`; `src/simulator/configuration_pair.py, in pair_rows`; `src/simulator/configuration_pair.py, in verdict`

A coin that only one configuration trades reads none for the other, and its row says that only the one configuration trades it. Where a bot of the coin did not end the path, its configuration reads not ended, and the row is not compared. Where both hold the same units, the row says so.

```python
NONE_STATE = "none"
UNENDED_STATE = "not ended"
SAME_TEXT = "the same"
PAIR_ROW = "side_by_side"
```

Code: `src/simulator/configuration_pair.py, in side_units`; `src/simulator/configuration_pair.py, in PairRow`

The report file holds the first configuration's tables, then the second's tables under a heading of their own. Its last table holds one row for each path and each coin. The Simulator's own log gets one row for each of those rows. In that log, the run's row names the second configuration, and each bot, spread, noise and reader row names its configuration.

Code: `src/simulator/user_back_test.py, in pair_report`; `src/simulator/configuration_pair.py, in pair_table`; `src/simulator/user_back_test.py, in close_run`

| Line on the Trading Gate Activity | When | Code |
| --- | --- | --- |
| That two configurations run side by side, with their price paths and noise | At Start Run | `src/simulator/back_test_configurations.py, in SIDE_BY_SIDE_FORMAT` |
| The two configurations, the seed, the moment the tablets turn back and the noise range | At the start | `src/simulator/configuration_pair.py, in PAIR_FORMAT` |
| Each line of a run of one, for each configuration, with the configuration's name after the run's | As in a run of one | `src/simulator/configuration_pair.py, in SIDE_HEAD_FORMAT` |
| For each coin, the paths on which each configuration ended with more units, and the units of each on path 1 | At the end | `src/simulator/configuration_pair.py, in COIN_FORMAT` |

### The replay with a holding

The replay runs from the command line, as below. It reads each bot's tablet at each candle close, and at each read it runs the bot's own scrum and fold chains.

Code: `src/simulator/holding_replay.py, in replay_bot`

The replay carries a holding. At the first read, the holding is worth the bot's Target Balance. The bot's last recorded scrum or fold before that read sets the side and the pivot price. At each read, the Target Delta picks the chain. The Scrumming Interval holds a delta under it. The Minimum Opposing Trade Distance holds a trade until price moves far enough from the pivot. A chain that fires fills at the candle's close and re-zeroes the holding there.

Code: `src/simulator/holding_replay.py, in Holding.fill`

```python
self.units = self.target_usd / float(price)
self.last_side, self.pivot_price = side, float(price)
```

Each read judges the vote against the floor a live bot reads on each side, eased by that side's position boost and by the holding's hunger count. The count reads the Minimum Opposing Trade Distance as Live's count does, and each fill sets it to zero.

Code: `src/simulator/holding_replay.py, in holding_read`

The replay runs over a window from the command line, `python -m src.simulator.holding_replay`. It takes each bot's Target Balance from the gate log reading nearest the window's start. It takes the Scrumming Interval and the fee from the same gate log, and the trades from the trade log. A run with `--stood-down` adds a pass that reads each chain with the interval and the opposing distance passed. A run with `--changes` adds the TA report's seven changes, two holds, and one change that leaves the chains as they are. Each runs over the same reads.

Code: `src/simulator/holding_replay.py, in variants_for`

The first hold keeps a Scrum waiting while three or more of the four trend indicators point up. It keeps a Fold waiting while three or more point down. The second does the same with the 15-minute trend, which the replay builds from the five-minute candles and weighs as Live weighs a Phantom Bot's. Neither the band zone nor the band touch releases either hold.

Code: `src/simulator/holding_replay.py, in ReadingHold`; `src/simulator/holding_replay.py, in tape_reads`

The command line run also reads the bots' own records at each real fill from 26 November. For each automatic Scrum and Fold, it counts whether the trend indicators and the 15-minute trend pointed against it or with it. It also counts the trades after which the price kept going one more Bollinger band width within the hour.

Code: `src/simulator/holding_replay.py, in trade_readings`; `src/simulator/holding_replay.py, in readings_summary`

A run with `--twins` also adds the `--stood-down` pass. It adds four changes to the gate chains, each replayed in every pass. For each change, it counts the reads whose decision moved on each side. It also counts the reads where another gate's holds moved. Last, it counts the bots that end the window holding fewer or more units.

Code: `src/simulator/holding_replay.py, in TWIN_CHANGES`; `src/simulator/holding_replay.py, in bot_variants`; `src/simulator/holding_replay.py, in variants_for`

### Which markets a run can walk

Each bot trades under a unit rule: in parts of a unit, or in whole units only. One table gives the rule for each asset class and exchange. A bot with no row in that table walks nothing. Portfolio Battery names it in `diagnostics.log` and counts its asset on one Trading Gate Activity line. A Back Test walks nothing. Its bots trade on the Simulator's venue, which opens a market only from its own record of market rules, as [The Simulator's venue and the run's clock](#the-simulators-venue-and-the-runs-clock) says.

Code: `src/simulator/back_test.py, in cited_rule_for`; `src/trading/scrumming/sizing.py, in CITED_UNIT_RULES`

A size step is the smallest change in amount that an exchange accepts for a pair. Where the market record holds the pair's size step, a walk rounds each order down to that step. A recorded minimum amount refuses an order under it. A whole-unit rule overrides a step in parts of a unit. A recorded minimum with no step leaves the sizing to the unit rule. With neither one recorded, the unit rule sizes the order.

Code: `src/trading/scrumming/sizing.py, in sized_order`

A walk needs at least 30 candles. A bot with no candle at its timeframe walks nothing.

Code: `src/simulator/back_test.py, in walk`

A recorded minimum cost refuses no order in a walk. Live refuses a sale or a fold under that cost before it calls the exchange.

Code: `src/trading/bot_container.py, in BotContainer.guarded_place_order`

### What a run writes

| Output | What it holds | Code |
| --- | --- | --- |
| Trading Gate Activity | One line for each fill that a walk makes, and the run's start and end lines. A walk adds progress lines. A Validation adds the lines of the copy's run, as [The copy's run in Validation](#the-copys-run-in-validation) says, and its end adds the baseline's lines for each bot, as [The Validation baseline](#the-validation-baseline) says, then the lines of [The re-zero misses](#the-re-zero-misses). A Validation Directed Back Test adds its own lines, as [The Validation Directed Back Test](#the-validation-directed-back-test) says. A Back Test adds its own lines, as [The User Directed Back Test](#the-user-directed-back-test) says. | `src/gui/simulator/sim_trading_tab_surface.py, in trade_line`; `src/simulator/run_process.py, in run_on_copy`; `src/simulator/validation.py, in ValidationRun.lines`; `src/simulator/directed_back_test.py, in result_lines`; `src/simulator/user_back_test.py, in run` |
| The bot rows | A walk writes each bot's figures into its record. Each worker of a Back Test's path 1 does the same, from the copy's bot. The screen redraws them once every two seconds. Validation and Back Test leave their bots stopped. Under Portfolio Battery, a walk's end stops its bot, and a bot that walked nothing keeps its state. Run Every Portfolio clears each fleet. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._take_bot_stats`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._battery_portfolio_finished` |
| Trade parity report | One Markdown file and one JSON file in the `simulator` folder of the Simulator's logs. Their names give the mode, the subject, the period and the time. The Trading Gate Activity names the report. Run Every Portfolio writes one pair for each portfolio and one summary pair. A run that fails part way writes a partial report where it can. Then the Trading Gate Activity shows the failed line in place of the report's name. A Validation run writes no trade parity report. It writes its baseline list to the Simulator's own log, and its re-zero misses to a report of their own. A Back Test writes no trade parity report either. It writes the report in the next row. | `src/simulator/parity_report.py, in reports_dir`; `src/simulator/parity_report.py, in write_partial`; `src/simulator/validation.py, in log_list` |
| Back Test report | One Markdown file in the `simulator` folder of the Simulator's logs for each Back Test, named for the run. It holds one row for each bot of each price path, and one row for each bot's lowest, middle and highest units. The Trading Gate Activity names the file. | `src/simulator/user_back_test.py, in write_report`; `src/simulator/user_back_test.py, in report_text` |
| Re-zero miss report | One Markdown file in the `simulator` folder of the Simulator's logs for each Validation run, named for the run, as [The re-zero misses](#the-re-zero-misses) says. The Trading Gate Activity names the file. | `src/simulator/run_process.py, in write_miss_report`; `src/simulator/rezero_misses.py, in report_text` |
| The Simulator's logs | One set of logs for every run, laid out as Live lays out its logs. Each run adds its lines to the same files, and each line names the run. The Trading Gate Activity names the folder and the run at the run's start. In a Validation run and in a Back Test, the run's process is the one writer of the set. | `src/simulator/sim_bus.py, in held_run`; `src/simulator/sim_bus.py, in LOGS_LINE_FORMAT`; `src/simulator/bot_workers.py, in SetWriter` |
| The signal file | `signals/session.jsonl` in the Simulator's logs. Each run sends its signals here. | `src/simulator/sim_bus.py, in held_run`; `src/simulator/run_process.py, in run_job` |
| The Simulator's own log | `simulator/run.log` in the Simulator's logs. It holds each line a run sends to the Trading Gate Activity, each exchange call of a Portfolio Battery fetch, the Simulator's own log lines, a Validation run's baseline rows and re-zero miss rows, a Validation Directed Back Test's rows and a Back Test's rows, each naming the run. It also holds the Sim tab's line each time the tab reads the kept proposals, naming their run. | `src/simulator/run_process.py, in logged`; `src/simulator/sim_bus.py, in RUN_LOG_FILE`; `src/simulator/validation.py, in log_list`; `src/simulator/rezero_misses.py, in log_rows`; `src/simulator/directed_back_test.py, in log_row`; `src/simulator/user_back_test.py, in log_row`; `src/simulator/directed_back_test.py, in logged_line` |
| The Simulator's tablets | Each tablet a Validation run reads, with its own MANIFEST, under `sim/clone/stone_tablets`. A run adds candles to a tablet and changes none it holds. | `src/simulator/tablet_check.py, in bring_current` |
| The YTD snapshot | `ytd_snapshot.jsonl` under `sim`. Each Validation run writes it again before its bots run, as [The YTD snapshot](#the-ytd-snapshot) says. | `src/simulator/ytd_snapshot.py, in snapshot_path`; `src/simulator/ytd_snapshot.py, in snapshot_bytes` |
| The kept proposals | `validation_proposals.json` under `sim`. Each Validation run writes it again at its end, as [The kept proposals](#the-kept-proposals) says. | `src/simulator/directed_back_test.py, in kept_path`; `src/simulator/directed_back_test.py, in keep` |
| The sim fleet file | `sim_fleet.json` under `sim`. It holds each mode's fleet, Smart Wires and wire records. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._hold_run_wires`; `src/simulator/fleet_source.py, in FleetSource.save` |

### The Simulator's logs

The Simulator keeps one set of logs for every run. The set is the folder `.acervator_logs/sim/clone/.acervator_logs` in your home folder. That folder is the log folder of the copy's home folder, as Live's log folder sits in yours. Each run adds its lines to the set, and no run makes a folder of its own in it. No run writes into Live's folders.

Code: `src/simulator/sim_bus.py, in held_run`; `src/simulator/clone/core/log_paths.py, in resolve_log_root`

The copy's own log writers lay out Live's files in the set, with each line in Live's form. The Simulator's own logs sit beside them, in the set's `simulator` folder.

```
console/system.log                        Live's system log
trade/trade.log                           one row for each fill
trade/orders.log                          one row for each step of an order
trade/voting.log                          one row for each vote a run records
trade/diagnostics.log                     one row for each bot line
trade/gate/<exchange>/<sector>/gate.log   one row for each gate decision
trade/pnl/daily/<day>.ndjson              the profit and loss rows of one day
trade/history/<exchange>/<market>.jsonl   the fills the copy's bots book
signals/session.jsonl                     the runs' signals
simulator/run.log                         the runs' own lines, Validation's baseline rows and its re-zero miss rows, a Directed Back Test's rows
simulator/<report>.md and <report>.json   the trade parity report of one run
simulator/rezero_misses-<run>.md          the re-zero miss report of one Validation run
```

Code: `src/simulator/sim_bus.py, in held_run`; `tools/simulator_clone.py, in home_edits`

Each line names the run that wrote it. A JSON row carries the run's name as `run_id`, beside Live's fields. A line of the system log or of the Simulator's own log ends with the run's name in brackets. The Trading Gate Activity names the folder and the run at the run's start.

Code: `src/simulator/clone/bubble.py, in run_stamped`; `src/simulator/clone/bubble.py, in run_named`; `tools/simulator_clone.py, in RUN_WRITERS`

```python
RUN_KEY = "run_id"
RUN_SUFFIX = " (run {name})"
```

The run's name is its mode and the moment it started. A run reads back only its own rows of the copy's trade record. A second run over the same candles writes the same rows as the first.

Code: `src/simulator/sim_bus.py, in new_run_id`; `src/simulator/clone/bubble.py, in run_seen`; `tools/simulator_clone.py, in RUN_READERS`

Each row that names a candle carries that candle's time, which is the run's clock. A line written between two rows carries the time of the newer row. A line written before the run's first row carries the first candle of the tablets the run reads. The Simulator's own log carries the computer's time, because each of its lines records when the process did something.

Code: `src/simulator/sim_bus.py, in RunEmitter._hold_moment`; `src/simulator/run_process.py, in tape_start_s`

A walk makes no order steps and no profit and loss events. A Portfolio Battery run adds no row to `orders.log` and no daily profit and loss row. In a Validation run and in a Back Test, the copy's bots write both, and the fills they book. The copy refuses each exchange call, so no run writes Live's exchange call log.

Code: `src/simulator/sim_bus.py, in RunEmitter`; `src/simulator/run_process.py, in run_on_copy`; `tools/simulator_clone.py, in REFUSALS`

Each log in the set rotates at the size and the backup count of Live's same file, because the copy's writers are Live's. The Simulator's own log rotates as Live's system log does.

```
each gate.log, trade/trade.log, trade/voting.log                       50 MiB, every backup kept
console/system.log, the other trade/*.log, signals/session.jsonl       50 MiB, 5 backups
signals/session.digest.jsonl                                           16 MiB, 5 backups
simulator/run.log                                                      50 MiB, 5 backups
```

Code: `src/simulator/clone/core/logging_engine.py, in backups_kept`; `src/simulator/clone/core/logging_engine.py, in rotate_log`; `src/simulator/clone/core/signal_contract.py, in SignalSink`

The signal files also remove a backup older than 14 days, as Live's do. The copy reads those days on the run's clock, so a run over older candles removes none. The trade record, the daily profit and loss files and the reports do not rotate, as Live's do not, and nothing removes them.

Code: `src/simulator/clone/core/signal_contract.py, in SignalSink._retire_aged`; `src/simulator/clone/exchange/history_store.py, in HistoryStore`

A Validation run and a Back Test each have one writer of the set: the run's process. It and each of its worker processes write their logs into a temporary folder of their own, outside the set. While the bots run, each of those processes reads the whole lines its folder gained, once a second. A worker sends its lines to the run's process. The run's process adds each line to the same file in the set.

Code: `src/simulator/run_process.py, in run_validation`; `src/simulator/run_process.py, in run_back_test`; `src/simulator/bot_workers.py, in LogShipper`

The run's process rotates each file of the set at the size and the backup count of Live's writer of that file. It uses the copy's own rotation for each file, so the backups match Live's. Where a writer rewrites a file whole, such as a market's whole reads in the trade record, the run's process replaces that file whole. The run's process removes each temporary folder when that folder's process ends.

Code: `src/simulator/bot_workers.py, in SetWriter`; `src/simulator/bot_workers.py, in ladders`

### Each run in its own process

In both builds, Start Run and Run Portfolio start each run in an operating-system process of its own. The process runs the mode's run, so no bot of a run works in the program that draws the tab.

Code: `src/simulator/run_process.py, in RunProcess.start`

The process starts with no environment setting whose name begins with ACERVATOR_. A setting that moves one of Live's folders, such as the log root, therefore does not reach it.

Code: `src/simulator/run_process.py, in run_environment`

The process builds its own Stone Tablet reader and its own bus, and it writes into the Simulator's logs. It sends each line, fill, portfolio start and end, tablet call and the run's end back to the tab. It sends a bot's figures and a bot's newest votes at most once every two seconds, and each walk's start and end at once.

Code: `src/simulator/run_process.py, in run_job`; `src/simulator/run_process.py, in StatsRelay`; `src/simulator/run_process.py, in VotesRelay`

The process of a Validation run or a Back Test loads none of Live's modules, and none of its workers does. Its job carries each bot as its id, symbol, exchange and asset alone, beside the bot's saved record. Only a Portfolio Battery walk, which runs Live's modules, hands its signals, its bots' figures and its bots' votes to the tab through them.

Code: `src/simulator/run_process.py, in sendable`; `src/simulator/run_process.py, in live_routes`; `src/simulator/run_process.py, in validate`; `src/simulator/run_process.py, in run_back_test`

A Validation run's process starts one worker process for each bot of the run whose market opens. Each worker runs below normal priority, so Live's program comes first for the processor. The workers start with the bot whose span is longest. A further worker starts only once each running worker has begun its bot's run. It starts only while the computer's memory stays under 75% with one more worker as large as the largest one running. A line at the start of the copy's run names how many bots run at once.

Code: `src/simulator/bot_workers.py, in run_side_by_side`; `src/simulator/bot_workers.py, in room_for_one`; `src/simulator/run_process.py, in launch`

How many bots run at once is the number in the Simulator's own options. It is never more than the bots that open, and never less than one. The options are the file `sim_options.json` in the Simulator's folder, `.acervator_logs/sim` in your home folder, apart from Live's settings. The Options page under the Simulator section of the Settings window sets the number, as [Settings > Simulator > Options](settings.md#settings--simulator--options) says. With no number stored, it reads 1, and the bots run one after another, each in its own worker.

```python
OPTIONS_FILE = "sim_options.json"
SIMULTANEOUS_BOTS_KEY = "simultaneous_bots"
DEFAULT_SIMULTANEOUS_BOTS = 1
MEMORY_CEILING = 0.75
```

Code: `src/simulator/bot_workers.py, in worker_count`; `src/simulator/sim_options.py, in simultaneous_bots`; `src/simulator/sim_options.py, in store_simultaneous_bots`

Stop on a bot of the run tells the process to stop. The walk ends at the candle it reached, and the process sends its report and ends. In a Validation run, the process tells each running worker to stop, and starts no other worker. When the program that started it closes, the process stops in the same way, and so does each worker.

Code: `src/simulator/run_process.py, in RunProcess.stop`; `src/simulator/run_process.py, in serve`; `src/simulator/bot_workers.py, in serve_worker`

The process holds no signed-in connection. A Portfolio Battery fetch from a broker that needs one therefore refuses, and its line says why.

Code: `src/simulator/run_process.py, in run_job`; `src/simulator/read_only_connector.py, in ReadOnlyConnector`

In a downloaded build, the process and each worker are the same program, each started with one argument of its own. A start-up hook reads that argument before the program's main file runs, and runs the process's or the worker's work in its place.

Code: `src/simulator/frozen_run_hook.py`; `tools/spec_common.py, in runtime_hooks_for`

### Live paused during a run

With Pause Live During Simulations ticked on the Options page, each run that starts pauses each Live bot that is running. Start Run, Run Portfolio, Run Every Portfolio and Push to Back Test all do this, in both builds. With the box clear, a run changes no Live bot.

Code: `src/simulator/run_process.py, in RunProcess.start`; `src/simulator/live_pause.py, in LivePause.began`; `src/simulator/sim_options.py, in pause_live`

The run uses Live's own pause, the one a press of Pause on a bot row uses. A paused bot places no order and makes no Scrum or Fold. Its orders that rest at the venue stay there, and its fills and its cycles are still read.

Code: `src/trading/bot_container.py, in BotContainer.pause`; `src/gui/main_tabs/simulator_tab.py, in SimulatorTabMixin._pause_live_bot`

When the run ends, the bots it paused resume. This is so for the run's own end, a Stop, a failure and a lost process. When two runs that paused Live go at once, the bots resume when the last of them ends. Only a bot that is still paused resumes. A bot that was paused before the run was not running, so the run never resumes it.

Code: `src/simulator/run_process.py, in RunProcess._read`; `src/simulator/live_pause.py, in LivePause._resume`

If you pause or start one of those bots yourself during the run, the run lets it go and does not resume it at the end.

Code: `src/gui/main_tabs/simulator_tab.py, in SimulatorTabMixin._release_live_bot`; `src/simulator/live_pause.py, in LivePause.release`

A bot paused this way shows as paused wherever a bot's state shows, the same as after a press of Pause. That is the bot list, the header's BOTS count, the Swarm and the bot's status window. One line in Live's Activity log and in the system log names the run and each bot it paused. One more line names each bot it resumed.

```python
PAUSED_FORMAT = "Pause Live During Simulations: the {run} run paused Live bots {bots}."
RESUMED_FORMAT = (
    "Pause Live During Simulations: the {run} run ended, and Live bots {bots} resumed."
)
```

Code: `src/simulator/live_pause.py, in LivePause._report`; `src/gui/main_tabs/simulator_tab.py, in SimulatorTabMixin._tell_live_pause`

If the program closes or fails during a run, no bot stays paused. At the next launch, Live restores every bot as idle and starts the bots as it starts every bot.

Code: `src/trading/container/restore.py, in StateRestoreMixin.restore_bots_from_state`; `src/gui/main_window.py, in MainWindow.run_fleet_sequence`

### The panel and the replay layer during a run

While a run goes, the Indicators layer and the Replay layer draw that run, in both builds and in every mode.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._take_run_votes`; `src/gui/simulator/sim_react_trading_tab.py, in SimTradingTabReact._take_run_votes`

Each running bot's newest votes reach the tab. In a Validation run, a Validation Directed Back Test and a Back Test, each worker reads them off the copy's bot once a second, and once more at the bot's end. Of a Back Test's paths, only the workers of path 1 send them. In a Portfolio Battery, the run's process reads the votes of each walk step off the run's bus.

Code: `src/simulator/bot_workers.py, in copy_votes`; `src/simulator/bot_workers.py, in CopyFeed`; `src/simulator/run_process.py, in walk_votes`

Each fill of a Validation run, a Validation Directed Back Test or a Back Test reaches the tab as the copy makes it. It is read from the copy's own fill notice, and its worker sends it on. Of a Back Test's paths, only path 1 sends its fills.

Code: `src/simulator/run_feed.py, in fill_of`; `src/simulator/bot_workers.py, in run_side_by_side`

The panel draws the selected bot's votes from its run. The band above them names the mode and the time on the run's clock. Before the bot's run sends its first votes, the band says so. After the run ends, the panel keeps each bot's last votes, and the band says the run ended, until the next run starts.

Code: `src/gui/simulator/sim_trading_tab_surface.py, in run_panel_feed`; `src/gui/simulator/sim_trading_tab_surface.py, in merged_reading`

While the Replay layer is on show, its two windows redraw at most once every two seconds while the run's votes and fills arrive. They end at the time the shown bot's run reached, so each new fill's mark shows at the right edge. With the Cycle Map box ticked, each redraw reads the Cycle Trace again over the candles on show.

Code: `src/gui/main_tabs/simulator_tab_surface.py, in replay_feed`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._arm_replay_redraw`

In a Back Test, the two windows and the Replay chart read the candles that path 1's workers send, in place of the tablet's candles, once they arrive. Those are the noised candles that path 1's bots read, as [The User Directed Back Test](#the-user-directed-back-test) says.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._take_run_candles`; `src/gui/simulator/sim_react_trading_tab.py, in SimTradingTabReact._take_run_candles`; `src/simulator/run_feed.py, in held_candles`

```python
VOTES = "votes"
COPY_FILL = "copy_fill"
RUN_CANDLES = "run_candles"
FEED_KINDS = (VOTES, COPY_FILL, RUN_CANDLES)
```

Code: `src/simulator/run_feed.py, in FEED_KINDS`

### The tablets checked before a Validation run

Before a Validation run reads its first candle, its process checks each tablet the run reads against the History data. Then the run starts. The run reads the Simulator's own copy of each tablet, in `.acervator_logs/sim/clone/stone_tablets` in your home folder. A downloaded build keeps them in `.acervator_logs/sim/clone/.acervator/stone_tablets` instead.

Code: `src/simulator/run_process.py, in validate`; `src/simulator/tablet_check.py, in bring_current`

A tablet that the Simulator does not hold yet is copied, byte for byte, from the Stone Tablets that come with the program. Candles that those tablets hold after the copy's last candle are added to the copy. The check writes no file of Live's.

Code: `src/simulator/tablet_check.py, in copy_missing`; `src/simulator/tablet_check.py, in take_newer`

A tablet is current when its last candle reaches the 5-minute candle that holds the market's last fill in the History data. A current tablet sends no request. A tablet that falls short gains every candle closed since its last one, from Coinbase's public candles, with no key. Each request asks for up to 350 candles, and two requests are at least half a second apart, as in Live's catch-up. No candle is added before a tablet's first one, and no recorded candle changes.

Code: `src/simulator/tablet_check.py, in CoinbasePublicCandles`; `src/simulator/clone/trading/stone_tablets/catch_up.py, in PublicCandleAdapter`

The check uses the copy's tablet code, which reads the run's clock. While the check runs, that clock is the wall clock, so the newest closed candle and the time between requests are real.

Code: `src/simulator/tablet_check.py, in WallClock`; `src/simulator/tablet_check.py, in bring_current`

The Trading Gate Activity shows one line for each tablet. The line says that the tablet is current, that it was brought current, or that it was not brought current and why. A closing line counts the tablets and names each one that is not current. A tablet on an exchange other than Coinbase is not brought current, and its line says so. Stop on a bot of the run ends the check before its next tablet or request, and the run ends as stopped.

Code: `src/simulator/tablet_check.py, in TabletCheck.line`; `src/simulator/tablet_check.py, in CheckedTablets.end_line`

The Tablet chooser and the two replay windows still read the Stone Tablets that come with the program.

Code: `src/gui/main_tabs/simulator_tab_surface.py, in TABLET_ROOT`

### The copy's run in Validation

After the tablet check, the run's process reads each market's rules once. Then it runs each bot that Start Run covers in a worker process of its own. Each worker runs its bot on the Simulator's own copy of Live's bots, with the fills that the History data books to that bot laid over its run. Each worker sends back its bot's end line and baseline. Then the run's process builds the list, as [The Validation baseline](#the-validation-baseline) says.

Code: `src/simulator/run_process.py, in validate`; `src/simulator/run_process.py, in run_on_copy`

Start Run hands the process the record that Generate From YTD made for each bot. The copy's own restore reads each record, as Live's restore reads a saved bot. The bot keeps its own id and the phantom settings of its record.

Code: `src/simulator/run_process.py, in copy_seats`; `src/simulator/clone/trading/container/restore.py, in restored_config`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._start_run`

Each bot reads the 5-minute tablets of its own market in the Simulator's tablet folder, after the check. Each bot runs on a clock of its own, in its worker. Each bot starts when the candle of its first recorded fill closes, and stops when the candle of its last recorded fill closes. The copy's venue answers its orders, as [The Simulator's venue and the run's clock](#the-simulators-venue-and-the-runs-clock) says. Stop on a bot of the run ends each worker's run at the 5-minute block that it reached.

Code: `src/simulator/bot_workers.py, in run_worker`; `src/simulator/clone/venue.py, in run_window`; `src/simulator/run_process.py, in copy_seats`

Each worker's bot claims capital against a registry of its own. It holds the claims in memory for the run and writes no file, so a run leaves no claim for the next one.

Code: `src/simulator/bot_workers.py, in run_worker`; `src/simulator/clone/trading/capital_reservation.py, in CapitalReservationRegistry`

The Trading Gate Activity shows the lines of the copy's run:

| Line | When it shows | Code |
| --- | --- | --- |
| How many of the History data's fills since 12 April 2026 name a bot, out of all its fills since that day, and the first and last of the named fills | First, before every other line of the run | `src/simulator/ytd_trade_source.py, in span_line` |
| The YTD snapshot's report | After the tablet check, before the copy's run starts | `src/simulator/ytd_snapshot.py, in report_lines` |
| The bots, the tablet folder and the span | At the start of the copy's run | `src/simulator/run_process.py, in COPY_START_FORMAT` |
| A market that does not open, and why | For each market whose rules the exchange does not answer. That bot does not run. | `src/simulator/market_rules_reader.py, in fill_record` |
| A bot that does not run, and why | For a record that the copy's restore cannot read, a market with no tablet, or a bot that the History data books no fill after the candle of its first fill | `src/simulator/run_process.py, in copy_seats` |
| How many bots run side by side | At the start, after the lines above | `src/simulator/run_process.py, in COPY_WORKERS_FORMAT` |
| The bots done and running, their clocks and the fills so far | Once a minute, by the computer's clock | `src/simulator/bot_workers.py, in SideProgress` |
| Each bot's span, sales, buys and refused orders | At the end, one line for each bot. A bot whose tablet starts after the run ended says so. A bot whose worker did not start, or ended before its run did, says why. | `src/simulator/run_process.py, in copy_end_lines`; `src/simulator/run_process.py, in COPY_UNFINISHED_FORMAT` |
| Each bot's baseline | At the end: the counts and the first candle that differs, with Live's build there, the count of each reading of Live's code, then the line that says where the list's rows are, each line naming the run | `src/simulator/validation.py, in ValidationRun.lines` |
| Each bot's seat | At the end, after the bot's baseline lines: the stretches of each value with a record and without one, and the first stretch with none, each line naming the run | `src/simulator/validation.py, in BotBaseline.seat_lines` |
| Each bot's re-zero misses | At the end, after the baseline's lines: the counts and the first miss, or why the bot's misses are not read, each line naming the run | `src/simulator/rezero_misses.py, in run_lines` |
| The re-zero miss report | Last: the file that the report went to, or that it was not written | `src/simulator/run_process.py, in write_miss_report` |

The copy's rows sit in the Simulator's logs in Live's layout, and each row names the run.

Code: `src/simulator/clone/venue.py, in run_window`; `src/simulator/clone/bubble.py, in run_stamped`

### The YTD snapshot

After the tablet check, a Validation run's process makes the YTD snapshot. The snapshot holds each record of Live's that a seat takes, for each bot of the run, over the whole History data. Its file is `ytd_snapshot.jsonl` in the Simulator's folder, `.acervator_logs/sim` in your home folder. Each run writes it again. The run writes nothing into Live's folders.

Code: `src/simulator/run_process.py, in validate`; `src/simulator/ytd_snapshot.py, in collate`; `src/simulator/ytd_snapshot.py, in snapshot_path`

The snapshot reads four kinds of record. The first is the facts that a piece line of the History store holds for its fill. The second is each row of the bot in Live's gate logs. The third is each line of Live's trading variables log and of each file that the log keeps. The fourth is the settings history that Generate From YTD copied onto the bot's seated record. The snapshot keeps the facts of every fill, every gate row written at a fill, every line of the log, and every set of the history. Of the other gate rows, it keeps each one that changes a value.

Code: `src/simulator/ytd_snapshot.py, in fill_values`; `src/simulator/ytd_snapshot.py, in gate_values`; `src/simulator/ytd_snapshot.py, in read_variables`; `src/simulator/ytd_snapshot.py, in squeezed`

The snapshot reads the log through the Simulator's own copy of Live's writer, so it imports nothing from Live's folders.

Code: `src/simulator/clone/core/trading_variables.py, in VariablesLog`; `src/simulator/clone/trading/container/fleet_changes.py, in SETTINGS_HISTORY_KEY`

| Value | Where Live's records hold it | Code |
| --- | --- | --- |
| Settings | The fill's saved settings, written when its order was placed. The five TA flags in the scrum and fold records, Max Growth Per Cycle and Profit Folding in the compounding snapshot, and the Scrumming Interval in a quiet row's tick exit. Each set of Live's settings history, A, B and C, with the moment it took effect, on the seated record and on each loaded line and settings line of the log. The phantom settings are part of each full set. The bot's market, kind and anchor and its own indicator weights are not taken as settings. | `src/simulator/ytd_snapshot.py, in settings_of`; `src/simulator/ytd_snapshot.py, in UNSEATED_SETTINGS`; `src/simulator/ytd_snapshot.py, in BotSets` |
| The grown Target Balance | The Target Balance of the compounding snapshot, with its anchor and the growth that the cycle used, on each gate row and in the facts of each fill. The same three figures on each ledger line of the log. | `src/simulator/ytd_snapshot.py, in target_of`; `src/simulator/ytd_snapshot.py, in ledger_values` |
| TA Weights | The weight of each indicator in the voting panel, on each gate row and in the facts of each fill. The fleet's weights on each ta_weights line, for each bot whose settings in force hold no weights of its own. | `src/simulator/ytd_snapshot.py, in weights_of`; `src/simulator/ytd_snapshot.py, in weights_values` |
| Stack and Fold Tranches | The Fold Tranches and Stack Tranches in the facts of a fill, written when its order was placed. The two lists on each ledger line. | `src/simulator/ytd_snapshot.py, in tranches_of` |
| Wire credits | The waiting wire credits and their ledger in the facts of a fill, written when its order was placed. The same two on each ledger line. | `src/simulator/ytd_snapshot.py, in wire_of` |
| The rest of the ledger | Each other field of a ledger line: the units held, the entry price, the first buy mark, the surplus past the cap, the hedge balance, the ramp mode and side, the breaker marks, the detonation signal, the opposing anchor and fill price, and the resting orders. | `src/simulator/ytd_snapshot.py, in ledger_values` |
| The run state | Each run_state line: running, paused, stopped, idle or removed. | `src/simulator/ytd_snapshot.py, in bot_line_values` |
| The venue rules | Each rules line of the bot's own market. | `src/simulator/ytd_snapshot.py, in bot_line_values` |
| The build | The build that placed the order, in the facts of a fill, and the build on each launch line of the log. The snapshot carries it, and no seat takes it. The run reads it to name the build that Live ran at each difference. | `src/simulator/ytd_snapshot.py, in build_of`; `src/simulator/ytd_snapshot.py, in fleet_line_values` |
| The slippage guard | The book spread that the slippage guard read, on each gate row written at a fill and in the facts of each fill. The snapshot carries it, and no seat takes it. | `src/simulator/ytd_snapshot.py, in slippage_of`; `src/simulator/ytd_snapshot.py, in FILL_ONLY_VALUES` |
| The balances | Each balance line of the bot's two currencies on its exchange: the free, used and total figures. The snapshot carries them, and no seat takes them. | `src/simulator/ytd_snapshot.py, in fleet_line_values` |
| The Smart Wires and wire ledgers | Each wires line, on the snapshot's fleet line. The snapshot carries them, and no seat takes them. | `src/simulator/ytd_snapshot.py, in FLEET_VALUES` |
| The Dynamic ReWire group | The group on each launch line and rewire line, on the snapshot's fleet line. The snapshot carries it, and no seat takes it. | `src/simulator/ytd_snapshot.py, in fleet_line_values` |

A Validation run's cash is the total of its bots' Target Balances, so no seat takes the balances. The units a bot holds, its entry price and its first buy mark stay the copy's own, so the run's units are what its own trades leave. A resting order on a ledger line rests on Live's venue, so the copy does not place it. Each bot runs in a worker of its own, so no Smart Wire joins two bots of a run. Each bot takes its waiting wire credits from its own ledger.

Code: `src/simulator/ytd_snapshot.py, in NOT_SEATED`; `src/simulator/ytd_snapshot.py, in UNSEATED_LEDGER`

The Trading Gate Activity shows the report of the snapshot. A first line names the log's lines, its files, and its first and last moment, or says that the log holds no line. A line counts the bots whose seated record carries a settings history. For each value, a line names the fields it reads, the number of bots with a record of it, and its first and last record. The line also says that no record of the value is held before the first. A value with no record says so. Lines then count the bots with no recorded settings, the bots with one set and no change, and the bots with a change. A bot with no recorded settings, or with one set and no change, runs its current settings for the whole span. Last, a line names each value that the snapshot carries and no seat takes, and why.

Code: `src/simulator/ytd_snapshot.py, in report_lines`; `src/simulator/ytd_snapshot.py, in LABELS`

```python
SNAPSHOT_FILE = "ytd_snapshot.jsonl"
CARRIED_VALUES = SEAT_VALUES + (BUILD_VALUE, SLIPPAGE_VALUE, BALANCE_VALUE)
FLEET_VALUES = (SMART_WIRES_VALUE, REWIRE_VALUE)
UNSEATED_LEDGER = ("main_lots", "entry_price", "first_buy_made", "resting_orders")
```

### The values seated at each candle

Each worker reads the records of its bot from the snapshot. For each value, it takes the newest record at or before the bot's opening, then each later record up to the bot's close. Where an older record from the settings history or the log is not the newest, the opening takes it first, so the stretch it covers stays recorded. For settings, the opening takes every settings record at or before it, the oldest first. Where two records share one moment, the run seats the facts of the fill last, so the fill's own record holds.

Code: `src/simulator/bot_workers.py, in run_worker`; `src/simulator/ytd_snapshot.py, in window_points`; `src/simulator/ytd_snapshot.py, in opening_values`; `src/simulator/ytd_snapshot.py, in SOURCE_ORDER`

Each set of Live's settings history holds from the moment it took effect: A after A's date, B between B's date and A's, and C before B's. A loaded line also records the bot's A at the moment of that launch. Before the first dated set, the oldest set holds as the fall back. A bot with one set and no change runs that set for the whole span.

Code: `src/simulator/ytd_snapshot.py, in BotSets`; `src/simulator/ytd_snapshot.py, in OLDEST_SOURCE`

At the opening, the copy's bot takes the values in force, and then the venue funds its holding. The holding thus opens at the grown Target Balance, in units. Then the bot takes each later record when the run's clock reaches the moment of that record. Between two records, the copy keeps the earlier one, and only its own trades move it.

Code: `src/simulator/clone/venue.py, in _ticked`; `src/simulator/clone/venue.py, in SeatRun.seat_due`; `src/simulator/clone/venue.py, in SeatRun.fund`

While the run state in force is idle, paused, stopped or removed, the copy's bot is paused, because Live's bot sent nothing then. When a later run state is running, the bot resumes.

Code: `src/simulator/clone/venue.py, in SeatRun.hold_state`; `src/simulator/clone/venue.py, in held_states`

| Value | How the copy's bot takes it | Code |
| --- | --- | --- |
| Settings | The run writes each setting onto the bot's settings, as Live's Bot Settings window writes a setting that it does not route. The phantom settings go through the copy's own live update of them. | `src/simulator/clone/venue.py, in seat_value`; `src/simulator/clone/venue.py, in seat_phantoms` |
| The grown Target Balance | The bot's Target Balance, its anchor and the growth that the cycle used. The anchor is also the bot's Target Balance setting. | `src/simulator/clone/venue.py, in TARGET_ATTRIBUTES` |
| TA Weights | The route that Live's Settings Save uses, in the copy. | `src/simulator/clone/trading/scrumming_bot.py, in ScrummingBot.set_ta_weights` |
| Stack and Fold Tranches | The two tranche lists of the bot. A Stack rung whose order rests on Live's exchange is not taken. When that order fills, the History data books the fill, and the run lays it over the copy's run. | `src/simulator/clone/venue.py, in TRANCHE_ATTRIBUTES`; `src/simulator/clone/trading/stack_math.py, in holds_live_order` |
| Wire credits | The waiting wire credits of the bot and their ledger. | `src/simulator/clone/venue.py, in WIRE_ATTRIBUTES` |
| The rest of the ledger | The surplus past the cap, the hedge balance, the ramp mode and side, the breaker marks, the detonation signal, and the opposing anchor and fill price, each onto the field of the bot that Live's restore fills. | `src/simulator/clone/venue.py, in seat_value`; `src/simulator/clone/venue.py, in LEDGER_ATTRIBUTE_PREFIX` |
| The run state | The bot's pause and its resume. | `src/simulator/clone/venue.py, in SeatRun.hold_state` |
| The venue rules | The rules of the copy's market, and the bot's own held copy of them. | `src/simulator/clone/venue.py, in SeatRun.seat_point`; `src/simulator/clone/venue.py, in line_rules` |

The setting difference of [the baseline](#the-validation-baseline) reads the settings in force at the candle. The run writes each setting seated before the candle's close over the bot's record.

Code: `src/simulator/validation.py, in Seated.config_at`

At the end, the Trading Gate Activity shows a seat line for each bot that ran, after its baseline lines. For each value, it counts the stretches of the bot's span with a record and the stretches without one. A second line names the first stretch with no record, and what holds there. That is the earlier record, the oldest set in Live's settings history, the value of the seated record, the copy's own value, or the rules of the Simulator's own record. A record from the settings history or the log covers its value until the next one from those two, because Live writes them at each change. A gate row or a fill's facts covers one day from its moment. The seat row in the Simulator's own log lists every stretch, its sources, and what holds in each stretch with no record.

Code: `src/simulator/validation.py, in BotBaseline.seat_lines`; `src/simulator/validation.py, in BotBaseline.seat_row`; `src/simulator/validation.py, in held_text`; `src/simulator/ytd_snapshot.py, in record_reach`

```python
RECORD_GAP_MS = 86_400_000
SEAT_ROW = "seat"
```

The Validation Directed Back Test reads no snapshot, and its bot takes no value from one.

Code: `src/simulator/bot_workers.py, in run_worker`; `src/simulator/directed_back_test.py, in run`

### Where the data comes from

| Source | What it is | Code |
| --- | --- | --- |
| Stone Tablets | Stored candles, filed by asset, candle size, year and exchange, in the `stone_tablets` folder that comes with the program. The 5-minute tablets make every candle size from 5 minutes to 1 day. 1-minute and 1-week candles keep tablets of their own. A downloaded build reads `.acervator/stone_tablets` in your home folder instead. Back Test reads these. Validation reads its own copies of them, as [The tablets checked before a Validation run](#the-tablets-checked-before-a-validation-run) says. | `src/trading/stone_tablets/storage.py, in _tablet_root`; `src/trading/stone_tablets/registry.py, in OWN_TIMEFRAMES` |
| RA-StoneTablets | The portfolios' own history, in `.acervator_ra_tablets` in your home folder: 5-minute candles for crypto and daily candles for the rest. Portfolio Battery reads these. First it fetches missing crypto candles from the chosen exchange. | `src/trading/stone_tablets/ra_paths.py, in RA_STONE_TABLETS_DIR`; `src/simulator/portfolio_battery.py, in retrieve_tablets` |
| The History data | Live's trade record, one file for each market, and Live's gate logs, read only. Generate From YTD seats Validation's bots from them. A Validation run lays each bot's recorded fills over its run, and reads the gate row that Live wrote at each fill. Each Validation run first collates them into the YTD snapshot, and seats each bot from it at each candle. | `src/simulator/ytd_trade_source.py, in YtdTradeSource`; `src/simulator/validation.py, in bot_trades`; `src/simulator/validation.py, in live_fire_rows`; `src/simulator/ytd_snapshot.py, in collate` |
| The recorded gate log | Live's gate rows, read only. The command line replay reads them. | `src/simulator/gate_log_source.py, in GateLogSource` |
| Live's trading variables log | Live's line for each change to a value its bots trade by: settings A, B and C, TA Weights, balances, ledgers, Smart Wires, run states and market rules, as [the History tab](history.md#the-trading-variables-log) says. Each Validation run reads it, with each file it keeps, into the YTD snapshot. | `src/core/trading_variables.py, in VariablesLog`; `src/trading/container/fleet_changes.py, in FleetChanges`; `src/simulator/ytd_snapshot.py, in read_variables` |
| Live's console launch logs | One file for each launch of Live, in Live's log folder, read only. The first line of each names the launch moment and the program file, whose name carries the build. Each Validation run reads those first lines to name the build that Live ran at each difference. | `src/simulator/live_code.py, in console_launches` |
| The record of code changes | The digest of the gate and indicator code at each commit, which each build writes and carries beside the Simulator's code. Each Validation run reads it to tell whether Live's build ran the copy's code. | `tools/spec_common.py, in bake_code_record_datas`; `src/simulator/live_code.py, in read_record` |
| The recorded trade log | Live's trade log, read only. The command line replay takes each bot's recorded trades from it. | `src/simulator/holding_replay.py, in recorded_trades` |
| Saved live fleet | The live fleet file, read only, for Import Live Fleet. | `src/simulator/fleet_source.py, in FleetSource.stored_records` |
| Public product data | Each market's size step, price step and minimum order value, read from the exchange's public page for that product with no key. A run of the copy reads it into the Simulator's own record of market rules before its first candle. | `src/simulator/market_rules_reader.py, in fill_record` |

### The Simulator's own copy of all Live's bots and variants

The Simulator holds its own copy of all Live's bots and variants, of the Charts tab's chart painter, and of each module they import, in the clone folder of the Simulator's section. The folder is laid out as the program's source folder is. Validation runs the copy, as [The copy's run in Validation](#the-copys-run-in-validation) says. No other run mode runs it yet. The Replay chart draws through the copy's painter.

Code: `src/simulator/clone/trading/scrumming_bot.py, in ScrummingBot`; `src/simulator/clone/trading/extractor_bot.py, in ExtractorBot`

One command makes the copy from Live's files. After a change to Live, the same command makes the copy again. Its check mode exits 1 while the copy is behind Live.

```
python -m tools.simulator_clone            writes the copy
python -m tools.simulator_clone --check    exits 0 when the copy is current, 1 when it is not
```

Code: `tools/simulator_clone.py, in main`

The command starts from a list of entry modules and copies each module they import, in turn. The list holds Live's Scrumming bot, Live's Extractor bot, the bot variants' module and the Charts tab's chart painter. A later run with more entries on the list copies what those entries import as well.

Code: `tools/simulator_clone.py, in ENTRY_MODULES`

Most files in the copy are Live's files with only their imports changed, so that each import names the copy. The command also changes some files, so that the copy stays inside the Simulator:

```
home folder   each home folder the copy names is .acervator_logs/sim/clone in
              your home folder, so each file the copy writes lies there, its logs
              in the .acervator_logs folder there
logs          each line the copy writes in a run names the run, and a run reads
              back only its own rows of the copy's trade record
clock         each clock the copy reads is the run's clock, each id it draws
              comes from the run, and each system log line carries the run's time
exchanges     the calls that reach an exchange refuse
messages      the calls that send a text message, an email or a Telegram message refuse
sounds        the calls that write or play a sound refuse
credentials   the calls that read the credentials or the system key store refuse
browser       the call that opens a browser refuses
```

A refused call raises the Simulator's refusal, which names what it refuses. The command refuses to write a copy that reads a clock in a way it does not change.

Code: `tools/simulator_clone.py, in REFUSALS`; `src/simulator/clone/bubble.py, in SimulatorRefusal`

Two files in the clone folder are the Simulator's own, and the command keeps them when it runs. The bubble module holds the refusal, the run's name and the run's clock. The venue module holds the venue.

Code: `tools/simulator_clone.py, in OWN_FILES`; `src/simulator/clone/bubble.py, in RunClock`

### The Simulator's venue and the run's clock

The venue answers the copy's bots as an exchange does. It serves each 5-minute candle of a Stone Tablet once the run's clock passes the candle's close. It makes each larger candle size from the 5-minute candles. It fills each order at its price at the run's clock, as [The price inside a candle](#the-price-inside-a-candle) says. It refuses an amount off the market's size step, under its minimum or under its minimum cost. Each fill pays the bot's own trading fee, as a share of the fill's cost.

Code: `src/simulator/clone/venue.py, in TabletVenue`; `src/simulator/clone/venue.py, in TabletMarket`

The venue reads each market's size step and minimum from the Simulator's own record of market rules. The record is `.acervator_logs/sim/clone/.acervator/market_rules.json` in your home folder. The venue opens no market that the record holds no row for.

Code: `src/simulator/clone/venue.py, in TabletAccount.open_market`

An account can also list a market before it opens it. A listed market answers a ticker from each candle's close and from the volume of the 24 hours before it. The venue reads the market's candles when a bot first asks for its candles, its order book or an order. An Extractor's account lists its markets this way in a Back Test.

Code: `src/simulator/clone/venue.py, in ListedMarket`; `src/simulator/clone/venue.py, in TabletAccount.list_market`; `src/simulator/clone/venue.py, in TabletAccount.market_of`

Before a run's first candle, the run fills the record from the exchange's public product data. For each market that the run needs and the record does not hold, it asks the exchange for that one product's public page. It asks with no key, and it sends no order. A market that the record already holds sends no request. Only Coinbase has a public product source, the host that the Stone Tablets read their candles from. The exchange takes 10 requests a second from one address, and the reader waits at least a tenth of a second between two requests.

Code: `src/simulator/market_rules_reader.py, in fill_record`; `src/simulator/market_rules_reader.py, in ProductReader`

Each new row holds three figures from the exchange's answer, and the exchange's product id. The exchange publishes no minimum amount, so the row holds none.

| The row's rule | The exchange's figure |
| --- | --- |
| Size step | `base_increment`, in units of the asset |
| Price step | `quote_increment`, in units of the quote currency |
| Minimum cost | `min_market_funds`, in units of the quote currency |

Code: `src/simulator/market_rules_reader.py, in product_rules`

A market that the exchange does not answer gets no row, and it does not open. The run writes a line to its system log that names the market and what the exchange answered. The rest of the run goes on. The run also hands that line to the program that started it. A market on an exchange with no public product source does not open either, and the run names it in the same way.

Code: `src/simulator/run_process.py, in run_on_copy`; `src/simulator/market_rules_reader.py, in read_product`

The copy's bots check on the run's clock. Each bot checks once in each 5-second block of the run's clock, as Live's bot checks once in each 5-second block of the wall clock. Each wait passes in run time, so a run does not wait on the wall clock. In a Validation run, each bot runs in a worker of its own, with a clock and an account of its own.

Code: `src/simulator/clone/venue.py, in RunLoop`; `src/simulator/clone/venue.py, in run_window`; `src/simulator/bot_workers.py, in run_worker`

Each bot's market opens with the candles of its own tablet. A bot starts when the candle of its first recorded fill closes, as [The Validation baseline](#the-validation-baseline) says. At that close, its account gains the bot's Target Balance in units of the asset, at that fill's price. It also gains the run's budget in the quote currency. A bot stops when the candle of its last recorded fill closes. A worker's clock starts when its bot starts. Its run ends when its bot stops, or at the 5-minute block where Stop ends the run.

Code: `src/simulator/clone/venue.py, in Seat`; `src/simulator/clone/venue.py, in SeatRun.fund`; `src/simulator/clone/venue.py, in tick_window`

In a Back Test, no recorded fill sets a bot's start. A Scrumming bot starts when the first candle of its tablets closes, and it stops when the last backward candle of its price path closes. At its start, its account gains its Target Balance in units at the price then, and no cash. An Extractor's account gains its pool, the Chunk size, in its base currency.

Code: `src/simulator/user_back_test.py, in each_seat`; `src/simulator/clone/venue.py, in opening_cash`; `src/simulator/clone/venue.py, in pool_units`

Each bot's venue answers each order from the bot's recorded fills, and it keeps each such order before it answers. It re-zeroes the holding at each recorded fill that no order took. [The Validation baseline](#the-validation-baseline) says how. In a Validation Directed Back Test, the venue answers this way only in a candle that holds a recorded fill. [The Validation Directed Back Test](#the-validation-directed-back-test) says how.

Code: `src/simulator/clone/venue.py, in TabletVenue._place_on_record`; `src/simulator/clone/venue.py, in TabletVenue._book_closed_record`; `src/simulator/clone/venue.py, in TabletVenue._answers_from_record`

The copy's bot carries the id that its seat names. A Scrumming bot takes the phantom settings of its seat, as Live's restore passes them from a saved bot.

Code: `src/simulator/clone/venue.py, in copy_bot`

In a run, the copy's bots write Live's logs into the Simulator's logs, as [The Simulator's logs](#the-simulators-logs) says.

### The price inside a candle

While a 5-minute candle forms, the venue's price moves through the candle's open, high, low and close. The price moves once in each 5-second block of the run's clock, the block in which each bot checks. The ticker, the order book and each fill read that price. A resting order fills at the first block whose price passes its own price. No price comes from the History data's trades.

Code: `src/simulator/clone/venue.py, in TabletMarket.price`; `src/simulator/clone/venue.py, in TabletAccount.settle`

A 5-minute candle does not record whether its high or its low came first. The venue goes first to the extreme nearer the open, then to the other extreme, then to the close. TradingView's broker emulator uses this order for a bar of open, high, low and close. Sometimes the open is as far from the high as from the low. Then the venue goes first to the high if the candle closes below its open. If not, the venue goes first to the low. The MetaTrader 5 strategy tester uses this order for a falling candle and a rising candle.

Code: `src/simulator/clone/venue.py, in candle_path`

```python
rise, fall = high - open_, open_ - low
if rise < fall or (rise == fall and close < open_):
    return open_, high, low, close
return open_, low, high, close
```

The candle's four prices sit at even steps of its 60 blocks. The open is at the first block, the two extremes are at the 21st and the 40th, and the close is at the last. Between two of them, the price moves in a straight line, one step in each block. This path passes every value from the candle's low to its high, and each bot reads the high and the low at a check.

Code: `src/simulator/clone/venue.py, in path_price`

The order of the high and the low is an assumption. In a candle that went first to its far extreme, the copy reads the two extremes in the other order. A price that crossed one level many times inside a candle crosses it at most three times here. The venue reads the 5-minute tablet only, so no 1-minute candle sets the order.

Code: `src/simulator/clone/venue.py, in TabletMarket._step_price`

### The Stone Tablets kept current

At the end of every start-up, each 5-minute tablet gains every closed candle that its own exchange holds and the tablet lacks. This catch-up starts when the fleet start reads done or cancelled. It also starts when the step after the splash screen starts no fleet.

Code: `src/trading/stone_tablets/catch_up.py, in catch_up_after_boot`; `main.py, in main`

```python
_splash._on_finished_callback = catch_up_after_boot(
    _splash._on_finished_callback,
    bus,
    _start_all.TOPIC,
    _start_all.BEGIN,
    (_start_all.DONE, _start_all.CANCELLED),
    _trading_connectors,
)
```

The catch-up takes the exchanges one at a time. Each exchange's tablets read that exchange's own candles. It reads the public candles with no key, Robinhood's minute record, or a broker through its signed-in connection.

Code: `src/trading/stone_tablets/catch_up.py, in TabletKeeper._catch_up_each`; `src/trading/stone_tablets/catch_up.py, in venue_adapter`

The first pass brings every tablet to the newest closed candle. Coinbase and Robinhood's minute record answer every step of a window. On those two, a second pass fills the holes inside each tablet and the stretch back to 1 April 2026.

Code: `src/trading/stone_tablets/catch_up.py, in WINDOW_ANSWER_VENUES`; `src/trading/stone_tablets/catch_up.py, in PublicCandleAdapter`

A market the fleet trades, quoted in US dollars or in a dollar stablecoin, gains a tablet when its exchange holds none. The new tablet fills from 1 April 2026. The header's CYCLES count from these tablets.

Code: `src/trading/stone_tablets/catch_up.py, in TABLET_QUOTES`; `src/trading/stone_tablets/fetcher.py, in YTD_START_MS`

A 1-minute or 1-week tablet gains candles only when a back test or a Retrieve press asks for them.

Code: `src/trading/stone_tablets/registry.py, in OWN_TIMEFRAMES`; `src/simulator/back_test.py, in adapter_for`

On each exchange, the catch-up waits five times the exchange's own pace between two requests. On Coinbase, that is one request each half second at most. It sends a request only while no trading call waits or runs. It sends each request apart from the trading calls, so no trading call waits for it.

Code: `src/trading/stone_tablets/catch_up.py, in CATCH_UP_SHARE`; `src/trading/stone_tablets/catch_up.py, in PublicCandleAdapter._wait_turn`

```python
while True:
    wait_s = self._last_sent + self.spacing_s - time.monotonic()
    if wait_s > 0.0:
        await asyncio.sleep(wait_s)
        continue
    if self._ready():
        break
    await asyncio.sleep(READY_POLL_S)
```

The first refusal, a reply asking it to slow down, or a request with no answer ends that exchange's catch-up until the next start-up. The next exchange still runs. A market the exchange does not list answers 404, and a request the exchange calls bad answers 400. Then the catch-up goes on to the next tablet.

Code: `src/trading/stone_tablets/catch_up.py, in PASSED_STATUSES`; `src/trading/stone_tablets/catch_up.py, in TabletKeeper._catch_up_each`

While the program runs, the tablet of each market the fleet trades gains each 5-minute candle as it closes. The candle comes from the fetch the bot already makes, so the tablet makes no call to the exchange for it.

Code: `src/exchange/data_pool.py, in MarketDataPool.get_or_fetch_ohlcv`

```python
note_closed_candles(
    exchange_id, symbol, timeframe, candles or [], time.time()
)
```

No recorded candle changes. A write copies the stored bytes of every row and adds the new rows beside them. The file `ANSWERED.json`, beside the MANIFEST, keeps each span that Coinbase or Robinhood's minute record answered. A step inside an answered span with no candle is a gap where the exchange holds no candle. No catch-up asks for it again.

Code: `src/trading/stone_tablets/registry.py, in ANSWERED_FILE`

Run from its source files, the program keeps the `stone_tablets` folder that comes with it current. A downloaded build keeps the folder in your home folder current. The Console tab shows the start of each catch-up, its outcome, and each failed request.

Code: `src/trading/stone_tablets/storage.py, in _tablet_root`

The command `python -m src.trading.stone_tablets.fetcher catch-up` runs the same catch-up once over the program's own `stone_tablets` folder, one exchange at a time. It prints how far each tablet reaches, and each exchange's requests.

Code: `src/trading/stone_tablets/fetcher.py, in main`

The manual's candle fetch, `python -m tools.build_product_manual --fetch-candles`, runs the catch-up before it fills its candle cache. It runs it only over the tablets of the markets the manual's charts read. Those tablets reach the newest closed candle each time the evidence is rebuilt. Every other tablet keeps the candles it holds, so the stored tablets grow only by the charted markets' candles.

Code: `tools/build_product_manual.py, in catch_up_charted`

```python
_, labels = labelled_exports(evidence_dir)
return run_catch_up(TABLETS_DIR, frozenset(labels))
```

### The YTD trade files

YTD is the History data: Live's trade record, one file for each market, and Live's gate logs. The Sim tab reads both through one reader of its own, which writes no file. [Where the trade record is kept](history.md#where-the-trade-record-is-kept) describes the trade record.

Code: `src/simulator/ytd_trade_source.py, in YtdTradeSource`; `src/simulator/ytd_trade_source.py, in live_trade_dir`

The reader parses the files with the Simulator's own copy of Live's code. So it imports nothing from Live's folders.

Code: `src/simulator/clone/exchange/history_store.py, in read_lines`; `src/simulator/clone/core/log_paths.py, in gate_log_files`

A piece line names the bot that booked it, its market and its exchange. Generate From YTD seats one bot for each bot that the piece lines name. Only the Scrumming bot writes gate rows. So a bot with gate rows is a Scrumming bot, and a bot with none is not seated. A piece that Live wrote at launch for an older fill names its bot in the same way, so that bot is seated too.

Code: `src/simulator/ytd_trade_source.py, in YtdTradeSource.recorded_bots`; `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin`

The API Interaction Log entry of a Generate From YTD press counts the fills in the exchange's market files since 12 April 2026, across years.

Code: `src/simulator/ytd_trade_source.py, in YtdTradeSource.recorded_bots`; `src/gui/simulator/sim_trading_tab_surface.py, in ytd_api_entry`

Each setting below takes its value from the newest gate row that carries it.

| Setting | Where the History data holds it | Code |
| --- | --- | --- |
| Exchange, market | The piece line's exchange and market. | `src/simulator/ytd_trade_source.py, in row_settings` |
| Sector | The gate row's asset class. | `src/simulator/ytd_trade_source.py, in row_settings` |
| Kind | A gate row, which makes the bot a Scrumming bot. | `src/simulator/ytd_trade_source.py, in SCRUMMING_KIND` |
| Target Balance, the growth cap, Profit Folding | The gate row's compounding snapshot: its anchor target, its growth cap and its Profit Folding flag. | `src/simulator/ytd_trade_source.py, in ROW_FIGURES`; `src/simulator/ytd_trade_source.py, in ROW_FLAGS` |
| The five TA flags of the scrum and fold chains | The gate row's scrum and fold records. | `src/simulator/ytd_trade_source.py, in ROW_FLAGS` |
| Scrumming Interval | The interval in a quiet tick's below-interval exit. | `src/simulator/ytd_trade_source.py, in INTERVAL_TEXT` |

A piece line also holds the facts of the tick that placed its order, as [Where the trade record is kept](history.md#where-the-trade-record-is-kept) says. Generate From YTD does not read them. A Validation run reads them through the YTD snapshot, as [The YTD snapshot](#the-ytd-snapshot) says, and seats each bot from them at each candle.

Code: `src/exchange/history_store.py, in FACTS_KEY`; `src/simulator/ytd_trade_source.py, in row_settings`; `src/simulator/ytd_snapshot.py, in fill_values`

Every other setting takes the value that the same bot holds in the live fleet file. The press reads that file once, with the read that Import Live Fleet uses, and writes nothing to it. The Simulator's own copy of Live's restore reads each saved bot.

Code: `src/simulator/fleet_source.py, in saved_settings`; `src/simulator/clone/trading/container/restore.py, in restored_config`

A bot that the live fleet file does not hold takes, for each such setting, the value that most saved bots of its kind hold. This is the rule of [Ekthelius's Prototyping Baseline](../06-trading-tab.md#presets), written again in the Simulator's own code. A tie that holds the built-in value takes the built-in value. Any other tie takes the tied value that the file lists first.

Code: `src/simulator/fleet_source.py, in read_saved_fleet`; `src/simulator/fleet_source.py, in SavedVote`

A setting that no saved bot holds takes the built-in value. With no live fleet file, every such setting takes the built-in value. The bot's record names the source of each setting: the field of the History data, the bot's saved settings, the value that most saved bots hold, or the built-in value.

Code: `src/simulator/fleet_source.py, in history_record`; `src/simulator/fleet_source.py, in HISTORY_SEAT_KEY`

Where the live fleet file holds the same bot, of the same kind, the record also carries that bot's settings history, A, B and C, with the moment each took effect. A Validation run reads it into the YTD snapshot, as [The YTD snapshot](#the-ytd-snapshot) says.

Code: `src/simulator/fleet_source.py, in read_saved_fleet`; `src/simulator/clone/trading/container/fleet_changes.py, in SETTINGS_HISTORY_KEY`

Each seated bot's row carries the sector from its record, so the row shows on that sector's page.

Code: `src/simulator/fleet_source.py, in row_status`; `src/gui/main_tabs/class_filter_surface.py, in bot_class`

The exchange history folder keeps an older format, one file for each exchange, market and year. An import kept outside the running program fills it from an exchange's transactions export. The Sim tab reads none of those files.

Code: `src/exchange/ytd_trade_store.py, in YtdTrade`; `unreached/exchange/ytd_csv_import.py, in import_ytd_csv`

## How to use the Bot Wizard on this tab

The wizard's title reads Create Auto Trader. Each build draws its own copy of the Simulator's wizard. Finish adds a record to the fleet, and the bot stays idle. Its pages follow [Live's walk](../06-trading-tab.md#the-walk-through-the-wizard), apart from the rows below.

Code: `src/gui/simulator/sim_bot_wizard.py, in SimBotCreationWizard`; `src/gui/simulator/sim_react_bot_wizard.py, in SimBotWizardReactDialog`; `src/gui/variant_surface.py, in surface_class`

### What differs from Live's wizard

| Part | What is different from Live | Code |
| --- | --- | --- |
| Trading Mode page | Both builds offer the variants of the class that the square of the Sim tab holds, and list them under the Scrumming row, as Live's page does. See [Live's page](../06-trading-tab.md#trading-mode-page). | `src/gui/simulator/sim_bot_wizard.py, in SimModeSelectionPage`; `src/gui/simulator/sim_bot_wizard_surface.py, in view_model`; `src/gui/main_tabs/bot_wizard_surface.py, in mode_offer` |
| Select Asset Pair page: grids | Both builds ask in Live's grids, and each grid pages as Live's does. See [Live's page](../06-trading-tab.md#select-asset-pair-page). | `src/gui/simulator/sim_bot_wizard.py, in SimAssetSelectionPage`; `src/gui/pick_grid.py, in PickGridsMixin` |
| Select Asset Pair page: Exchange | Lists the exchanges shown on the Crypto page, then each other exchange a tablet names. The exchange whose + New Bot you pressed comes first. Each of them shows, because the Simulator reaches no venue whose API could drop. See [Live's row](../06-trading-tab.md#select-asset-pair-page). | `src/gui/simulator/sim_bot_wizard_surface.py, in wizard_exchanges`; `src/gui/main_tabs/bot_wizard_surface.py, in asked_venue_first`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._create_bot` |
| Select Asset Pair page: Sector | Opens on the class that the square of the Sim tab holds. For another class, the page lists no market, because the tab hands in its markets for the class it holds. | `src/gui/simulator/sim_bot_wizard.py, in SimAssetSelectionPage._fetch_markets`; `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.fetch_rows` |
| Select Asset Pair page: Sub-sector | For a sector with groups, both builds draw this grid. It offers the groups of the sector active in the square, and it opens on the group pressed there. See [Live's row](../06-trading-tab.md#select-asset-pair-page). | `src/gui/simulator/sim_bot_wizard.py, in SimAssetSelectionPage`; `src/gui/simulator/sim_bot_wizard_surface.py, in view_model` |
| Select Asset Pair page: Base Currency | Both builds list seven fixed currencies. For an exchange with no tablet, the React build adds every other currency that the exchange's recorded crypto markets are quoted in. See [Live's row](../06-trading-tab.md#select-asset-pair-page). | `src/gui/simulator/sim_bot_wizard.py, in SimAssetSelectionPage`; `src/gui/web/sim_bot_wizard.js, in comboItems`; `src/gui/main_tabs/bot_wizard_surface.py, in base_items_for` |
| Select Asset Pair page: Target Asset | Lists each tablet's asset under every base currency, and asks no exchange. An exchange with no tablet lists nothing in the Qt build. In the React build, it lists the crypto markets that [the market record](../06-trading-tab.md#the-market-record) holds for it. A tablet row carries no volume, so the list keeps the tablets' order, with no volume label. The Qt list marks no market as one that no bot can trade. With no pair, it reads No pairs found. See [Live's row](../06-trading-tab.md#select-asset-pair-page). | `src/gui/simulator/sim_bot_wizard_surface.py, in tablet_markets`; `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.on_exchange_changed` |
| Select Asset Pair page: Status line | The Qt line counts the pairs, where Live's also counts the pairs that cannot carry a bot. See [Live's row](../06-trading-tab.md#select-asset-pair-page). | `src/gui/simulator/sim_bot_wizard.py, in SimAssetSelectionPage._filter_assets` |
| Information button | Nothing. See [Live's row](../06-trading-tab.md#select-asset-pair-page). | `src/gui/simulator/sim_bot_wizard.py, in SimAssetSelectionPage._show_info` |
| Extractor Pool page: Exchange, Pool Base Currency, Alternate pair list | The same exchange list. The alternate pair list reads the tablets' markets. In the React build, an exchange with no tablet lists the crypto markets that the market record holds for it. See [Extractor rows](../06-trading-tab.md#extractor-rows). | `src/gui/simulator/sim_bot_wizard.py, in SimExtractorPoolPage`; `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.on_pool_exchange_changed` |
| Extractor Pool page: Status line | Counts the alternate pairs. | `src/gui/simulator/sim_bot_wizard.py, in SimExtractorPoolPage` |
| Extractor group: Trading Fee % | The Qt build draws no such row. The React build draws it first in the group, as Live's does. See [Extractor rows](../06-trading-tab.md#extractor-rows). | `src/gui/simulator/sim_bot_wizard.py, in SimTradingParamsPage`; `src/gui/main_tabs/bot_wizard_surface.py, in NUMBER_FIELDS` |
| Cartridge Boost | The Qt build draws no such row. The React build draws it, as Live's does. See [Circuit Breakers rows](../06-trading-tab.md#circuit-breakers-rows). | `src/gui/simulator/sim_bot_wizard.py, in SimTradingParamsPage`; `src/gui/main_tabs/bot_wizard_surface.py, in NUMBER_FIELDS` |
| Profit Folding Active, Tranche Despawn Timer, Hunger, Hunger Pace, Accumulation Shadow | Neither build draws them, where Live's wizard does. | `src/gui/simulator/sim_bot_wizard_surface.py, in view_model`; `src/gui/simulator/sim_bot_wizard.py, in SimTradingParamsPage` |
| Whole-Unit Market group, Contract Expiry group: Open Position At, Expiry Close, Expiry Lead Mode, Lead Fraction, Lead Days, Expiry Horizon | The Qt build draws neither group. The React build draws each one on Live's rule. Finish stores their values, and no walk reads them. See [Live's rows](../06-trading-tab.md#whole-unit-market-and-contract-expiry-rows). | `src/gui/simulator/sim_bot_wizard.py, in SimTradingParamsPage`; `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.set_market_groups` |
| Unit lines | Neither build draws them. See [Live's row](../06-trading-tab.md#scrumming-settings-rows). | `src/gui/simulator/sim_bot_wizard.py, in SimTradingParamsPage` |
| Finish on a market no bot can trade | The Qt build takes the market, and refuses only a market whose variant its class does not offer. The React build keeps the wizard open, and its line shows the bare word `market_untradeable`. See [Live's row](../06-trading-tab.md#the-walk-through-the-wizard). | `src/gui/simulator/sim_bot_wizard.py, in SimBotCreationWizard`; `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.finish` |
| Phantom Bots page, Next | The Qt build shows no API load box. | `src/gui/simulator/sim_bot_wizard.py, in SimPhantomConfigPage.validatePage` |
| Pre-flight check | None runs. See [Live's row](../06-trading-tab.md#the-walk-through-the-wizard). | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._create_bot` |
| Parent check | Live's rule, over this mode's fleet. See [Live's row](../06-trading-tab.md#the-walk-through-the-wizard). | `src/gui/simulator/sim_bot_wizard_surface.py, in extractor_parent_refusal` |

### What a run reads from the wizard's rows

Each row below gives its range and opening value, which match Live's, and links to Live's rows. Two rows open on the default you stored in Settings: Order Visibility and Target Balance.

Code: `src/gui/simulator/sim_bot_wizard.py, in SimTradingParamsPage`; `src/gui/main_tabs/bot_wizard_surface.py, in NUMBER_FIELDS`

Enable Phantom Bots, the ticked phantom timeframe and Candles to lock open on the Simulator's own Phantom Bots set. The Phantom Bots page under the Simulator section of the Settings window sets it, as [Settings > Simulator, Paper and Live > Phantom Bots](settings.md#settings--simulator-paper-and-live--phantom-bots) says. Neither Live's set nor Paper's reaches this wizard.

Code: `src/gui/simulator/sim_bot_wizard.py, in SimPhantomConfigPage`; `src/gui/simulator/sim_bot_wizard_surface.py, in stored_defaults`

A Back Test runs the Simulator's copy of Live's bot on the bot's whole saved record. So the copy's bot reads each row below as Live's bot reads it, and each link names Live's row.

Code: `src/simulator/user_back_test.py, in each_seat`; `src/simulator/clone/venue.py, in copy_bot`

A Portfolio Battery walk reads a loaded bot's record through a shorter list of settings than a live bot reads. So most rows store a value that no walk reads. The table says what a walk reads of each row.

Code: `src/simulator/fleet_source.py, in SimBot`; `src/simulator/back_test.py, in tape_context`

| Rows | In a Portfolio Battery walk | Code |
| --- | --- | --- |
| Target Balance ($1 to $1,000,000, $200), TA Timeframe (the exchange's documented sizes, 1h), Opposing Trade Interval (0.1 to 20%, 1%), Trading Fee % (0 to 5%, 0.6%). See [Scrumming Settings rows](../06-trading-tab.md#scrumming-settings-rows). | Read. The interval sets the Target Delta a scrum needs. With the fee, it also sets the buy-back distance, which leaves out Band Travel. The opposing-distance gates pass on each candle, so a scrum has no such distance. The fee is the box's figure, and a box of 0 reads as 0.6. | `src/simulator/back_test.py, in apply_fold`; `src/simulator/back_test.py, in tape_context` |
| Landing Strip Candles (2 to 10, 3), BB Tolerance (0.25 to 5%, 1%). See [Scrumming Settings rows](../06-trading-tab.md#scrumming-settings-rows). | Read for the band reading. | `src/simulator/back_test.py, in bb_reading` |
| BB Proximity Boost (0 to 500%, 0%), Landing Strip Boost (0 to 500%, 0.13%). See [Scrumming Settings rows](../06-trading-tab.md#scrumming-settings-rows). | Read for the wait inside the zone. Each one raises the bar that the vote must reach to hold a trade inside the zone. | `src/simulator/back_test.py, in tape_context`; `src/trading/vote_boost.py, in boost_figures` |
| Cartridge Boost (0 to 500%, 0%), React build only. See [Circuit Breakers rows](../06-trading-tab.md#circuit-breakers-rows). | Stored and not read. A walk reads it as 0. | `src/simulator/fleet_source.py, in SimBot`; `src/trading/vote_boost.py, in boost_figures` |
| Max Target Growth % (0 to 100%, 1%). See [Scrumming Settings rows](../06-trading-tab.md#scrumming-settings-rows). | Read for the cycle cap. It caps the share of each fold's Surplus that the Fold Tranches below the walk's VWAP pay. The walk's VWAP starts at its first fill. A buy moves it, and a sale keeps it. | `src/simulator/back_test.py, in grow_target` |
| The BB Tolerance zone. See [Advanced Scrumming rows](../06-trading-tab.md#advanced-scrumming-rows). | Read for the band gate and the gates the zone releases. Detect Threshold and BB Midline Gate are retired. | `src/simulator/back_test.py, in tape_context` |
| SCRUM requires bullish TA (on), SCRUM holds in sustained uptrend (on), SCRUM defers to higher-TF bullish (on), FOLD requires bearish TA (on), FOLD defers to higher-TF bearish (on). See [Strategy Gate Flags rows](../06-trading-tab.md#strategy-gate-flags-rows). | Read. | `src/simulator/back_test.py, in tape_context` |
| Enable Position Ceiling (off), Ceiling Multiple (1 to 10x, 5x). See [Risk Controls rows](../06-trading-tab.md#risk-controls-rows). | Read for the fold taper. | `src/simulator/back_test.py, in fold_taper` |
| Enable Phantom Bots (on), Timeframe boxes (one box; the stored phantom timeframe, 1d, opens ticked when the exchange serves it above the bot's TA Timeframe). See [Phantom Bots rows](../06-trading-tab.md#phantom-bots-rows). | Read. A walk runs one phantom at most, on the highest stored timeframe, as a live bot does. With none stored, it runs one on the next length above its own. The phantom is the walk's own candles joined to that length. A length the walk cannot join to, such as 1w or one that is not a whole multiple, builds no phantom. Then the gates read no bias from it. | `src/simulator/back_test.py, in phantom_timeframes_for`; `src/simulator/back_test.py, in phantom_tapes`; `src/gui/simulator/sim_bot_wizard.py, in SimPhantomConfigPage.set_parent_timeframe` |
| Order Visibility (Order Book or Internal, Order Book), Split Distance (0.1 to 20%, 1%), Tranche Count (2 to 20, 3), Spacing (Linear, Quadratic or Exponential, Linear). See [Trading Parameters rows](../06-trading-tab.md#trading-parameters-rows). | Stored and not read. A walk sells in one piece, with no ladder. | `src/simulator/back_test.py, in apply_scrum` |
| Stack Mode (on). See [Trading Parameters rows](../06-trading-tab.md#trading-parameters-rows). | Read for one bot line. A walk opens no Stack Tranche. Each fold of a bot whose record holds Stack Mode on writes FOLD STACK NOT OPENED, which says so. | `src/simulator/back_test.py, in walk` |
| Max Entry Price ($0 to $10,000,000, $0 off), Min Entry Price ($0 to $10,000,000, $0 off). See [Scrumming Settings rows](../06-trading-tab.md#scrumming-settings-rows). | Stored and not read. A walk's sale queues one Fold Tranche for each lot it sells from. Each one carries every dollar the sale leaves after the fee and the Smart Wires. | `src/simulator/back_test.py, in apply_scrum` |
| Read Rate (one size the TA Timeframe sets, 30m under 1h), Band Travel (0 to 100%, 70%). See [Advanced Scrumming rows](../06-trading-tab.md#advanced-scrumming-rows). | Stored and not read. Fire Threshold is retired. A walk checks each candle from the 30th on. | `src/simulator/back_test.py, in evaluations_expected` |
| Hedge Rebalance Active (on), Hedge Balance ($0 to $999,999,999, $200). See [Hedge Rebalance rows](../06-trading-tab.md#hedge-rebalance-rows). | Stored and not read. | `src/simulator/fleet_source.py, in SimBot` |
| Soft CB Threshold (0 to 100%, 25%, 0 off), Hard CB Threshold (0 to 100%, 35%, 0 off), Soft CB Cooldown (1 to 100, 3). See [Circuit Breakers rows](../06-trading-tab.md#circuit-breakers-rows). | Stored and not read. Neither breaker blocks a gate in a walk. | `src/simulator/back_test.py, in tape_context` |
| Max Cartridge Size (0 to 200%, 10%, 0 off), Smart Cartridge (on), Smart Ceiling (1 to 100%, 30%). See [Circuit Breakers rows](../06-trading-tab.md#circuit-breakers-rows). | Stored and not read. No walk reads a cartridge size. | `src/simulator/fleet_source.py, in SimBot` |
| Enable Detonation (off), Detonation TF (1d or 1w, 1d), Min Confidence (0 to 1, 0.75). See [Risk Controls rows](../06-trading-tab.md#risk-controls-rows). | No walk reads them. While Enable Detonation is on, the Fire button's mouse-over can name them. | `src/simulator/fleet_source.py, in row_status`; `src/gui/main_tabs/bot_status_table_surface.py, in risk_lines` |
| Candles to lock (1 to 10, 2). See [Phantom Bots rows](../06-trading-tab.md#phantom-bots-rows). | Stored and not read. | `src/simulator/sim_bot_view.py, in PhantomLock` |
| Trading Fee % (0 to 5%, 0.6%), React build only; Chunk size, in US dollars ($10 to $10,000,000, $100); Artillery size, in US dollars ($0.50 to $100,000, $5); Watch list top-N (5 to 10, 8); Watch list refresh (10 to 240 candles, 60); Exit % (10 to 100%, 100%). See [Extractor rows](../06-trading-tab.md#extractor-rows). | Stored, and no walk runs an Extractor. A Back Test runs it on the copy, as [The User Directed Back Test](#the-user-directed-back-test) says. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._run_bots`; `src/simulator/user_back_test.py, in extractor_seat` |

The wizard and the Settings tab offer no Scrum Fold Ratio, BB Bullseye Check or Aggressive Trading row. A saved bot that holds one of them loads without it.

Code: `src/trading/container/config.py, in _sanitize_deprecated_kwargs`

A bot that the Battery makes walks on the built-in values. A bot that is not crypto walks 1 day, 1 week and 1 month, whatever its TA Timeframe.

Code: `src/simulator/portfolio_battery.py, in generated_bot`; `src/simulator/portfolio_battery.py, in bot_timeframes`

## How to use the Bot Settings window on this tab

The Detail button opens this window over one saved record. A Scrumming bot's window has seven tabs: Status, Settings, Fold Tranches, Stack Tranches, Bot Swarm, Market Inspector and Phantom Bots. An Extractor's window has three: Status, Settings and Positions Held. Both match [Live's window](../06-trading-tab.md#how-to-use-a-running-bot).

Code: `src/gui/simulator/sim_bot_detail.py, in SimBotDetailDialog`

The window shows the record and changes nothing. It refuses every change you try.

Code: `src/simulator/sim_bot_view.py, in SimBotView`

| Control | What it does | Code |
| --- | --- | --- |
| Apply Changes | Greys out until a row moves. A press refuses each waiting change, and the record keeps its values. See [Live's row](../06-trading-tab.md#the-windows-own-buttons). | `src/gui/simulator/sim_bot_detail.py, in SimBotDetailDialog._apply_changes` |
| Pending line | Names the fields waiting for Apply, then reads Refused, with the count. See [Live's row](../06-trading-tab.md#the-windows-own-buttons). | `src/gui/simulator/sim_bot_detail.py, in SimBotDetailDialog._mark_changed` |
| Close | Closes the window and drops the edits you have not applied, as [Live's](../06-trading-tab.md#the-windows-own-buttons) does. | `src/gui/simulator/sim_bot_detail.py, in SimBotDetailDialog._setup_ui` |
| Prev, Next | Step through the bots of the same exchange, and keep the open tab. [Live's](../06-trading-tab.md#the-windows-own-buttons) step through every bot. Ctrl+Left and Ctrl+Right do the same, in the Qt build only. On the React page, Fold Tranches, Stack Tranches and Phantom Bots open empty after Prev or Next, until a tab press redraws them. | `src/gui/simulator/sim_trading_tab.py, in SimTradingTab._on_bot_detail`; `src/gui/simulator/sim_bot_detail.py, in SimBotDetailDialog._setup_ui`; `src/gui/web/sim_bot_live_settings.js, in mountPage` |
| Status tab | Read only: the record's trades, open orders, price, uptime and last error. Realised P/L shows a pending dash until the record brings an exchange's figure from Live. Unrealised P/L, Avg Entry, Cost Basis Total and Fees Paid draw only then. See [Live's row](../06-trading-tab.md#the-windows-other-tabs). | `src/gui/simulator/sim_bot_detail.py, in SimBotDetailDialog._create_status_tab` |
| Settings tab, the wizard's rows | Show the record's values, and Apply refuses a change. A stored Trading Fee % of 0 shows 0.60. In both builds, the TA Timeframe box lists the exchange's own candle sizes. On the React page, a stored size outside them shows 1h. After a refused Apply, a box keeps the typed figure until the window opens again. Neither build draws the Expiry rows. The note that changes take effect at Apply is Live's text. | `src/gui/simulator/sim_settings_tab.py, in SimSettingsTabMixin`; `src/gui/main_tabs/live_settings_tab_surface.py, in timeframe_index`; `src/gui/main_tabs/live_settings_tab_surface.py, in bot_market_expires` |
| Live target, Surplus past the Cap Room, Cycle growth budget, Over-cap tranches, Target A15, Target A14 | Show the record's figures, as [Live's rows](../06-trading-tab.md#rows-only-a-running-bot-shows) do. A record with no saved anchor reads anchor $0.00, with the whole target counted as growth. The two target rows read the fleet's own rates. They show no 24-hour change, and they do not refresh every 5 seconds. | `src/gui/simulator/sim_settings_tab.py, in SimSettingsTabMixin._refresh_target_denom_rows` |
| Profit Folding Active (on) | Shows the stored value. A walk reads it, and Apply refuses a change. See [Live's row](../06-trading-tab.md#rows-only-a-running-bot-shows). | `src/simulator/back_test.py, in grow_target` |
| Tranche Despawn Timer (0 to 365 days, Off) | Shows the stored value. No walk reads it. See [Live's row](../06-trading-tab.md#rows-only-a-running-bot-shows). | `src/simulator/fleet_source.py, in SimBot` |
| TA Timeframe notice | In both builds, as on Live's screens. On this tab and in the wizard, a line names the candle size the box shows when the exchange does not serve the size chosen. Where the exchange serves no candle, the line says that the bot reads none. | `src/gui/simulator/sim_settings_tab.py, in SimSettingsTabMixin._create_settings_tab`; `src/gui/simulator/sim_bot_wizard.py, in SimTradingParamsPage.set_exchange_id`; `src/gui/main_tabs/live_settings_tab_surface.py, in LiveSettingsTabModel._timeframe_notice`; `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.set_exchange_id` |
| Hunger (off), Hunger Pace (0 to 2,147,483,647 candles, 0) | Show the stored values in both builds, as [Live's rows](../06-trading-tab.md#rows-only-a-running-bot-shows) do. Each walk and the Validation replay read them, and Apply refuses a change. | `src/gui/simulator/sim_settings_tab.py, in SimSettingsTabMixin._create_settings_tab`; `src/simulator/back_test.py, in tape_hunger` |
| Accumulation Shadow (off) | Not drawn on this window. No walk reads it. See [Live's row](../06-trading-tab.md#rows-only-a-running-bot-shows). | `src/gui/simulator/sim_live_settings_tab_surface.py, in SimLiveSettingsTabModel` |
| Reset All Breakers | Changes nothing. The Qt button reads Reset failed for two seconds. On the React page, the line under the buttons names the refusal. See [Live's row](../06-trading-tab.md#rows-only-a-running-bot-shows). | `src/gui/simulator/sim_react_bot_detail.py, in press_method` |
| Self-Destruct | The Qt build asks for the typed word, then a box reads Nothing was sold and nothing was paused. The React page refuses at once, and the line under the buttons names the refusal. See [Live's row](../06-trading-tab.md#rows-only-a-running-bot-shows). | `src/gui/simulator/sim_settings_tab.py, in SimSettingsTabMixin._on_self_destruct_clicked`; `src/gui/simulator/sim_react_bot_detail.py, in press_method` |
| Fold Tranches tab | Lists the record's queued Fold Tranches, their counters, the despawn timer and the cycle's fold budget. It also lists the three tranche budgets, with their check against the Simulator's SPENDABLE. Its Arbiter column shows a dash. Fire, Delete, each Clear button and Clear Wire Credits end in a refusal. See [Live's row](../06-trading-tab.md#the-windows-other-tabs). | `src/gui/simulator/sim_fold_tranches_tab.py, in SimFoldTranchesTabMixin` |
| Fold Tranches: Order, Filter | Qt build only. They sort and hide rows, as [Live's](../06-trading-tab.md#the-windows-other-tabs) do. | `src/gui/live_settings/fold_chrome.py, in build_fold_row_controls` |
| Stack Tranches tab | Lists the record's Stack Tranches and their counters, the three tranche budgets and the Extractor Credits row. Its Clear buttons and each row's Fire and Delete end in a refusal, and a walk opens no Stack Tranche. Neither build draws Live's Shadow Tranches rows. See [Live's row](../06-trading-tab.md#the-windows-other-tabs). | `src/gui/simulator/sim_stack_tranches_tab.py, in SimStackTranchesTabMixin` |
| Bot Swarm tab | Reads Bot Swarm not active, because the Sim tab gives the window no Smart Wires to show. See [Live's row](../06-trading-tab.md#the-windows-other-tabs). | `src/simulator/sim_bot_view.py, in SimBotView` |
| Market Inspector tab | Reads No Market Inspector scan yet, because a saved record holds no scan. See [Live's row](../06-trading-tab.md#the-windows-other-tabs). | `src/gui/simulator/sim_market_inspector_tab_surface.py, in per_bot_view` |
| Phantom Bots tab | Enable Phantom Bots, Timeframe and Candles to lock show the stored set. In the Qt build, Apply refuses a change, and a line under Timeframe names a refused pick. On the React page, these controls take no edit, and Apply stays grey. Phantoms started reads NO, Dropped by the venue reads none, and SCRUM lock state reads UNLOCKED, whatever the record holds. The other status rows follow the record. With phantoms on, a line reads Phantoms enabled but not yet started, whatever a run did. See [Live's row](../06-trading-tab.md#the-windows-other-tabs). | `src/gui/simulator/sim_phantom_bots_tab.py, in SimPhantomBotsTabMixin`; `src/gui/web/sim_phantom_bots_tab.js, in renderTab` |
| Positions Held tab | Lists an Extractor's stored positions, and each Fire is refused. Pool color, Chunk size, Chunk free and Lifetime extracted read the record. See [Live's section](../06-trading-tab.md#a-running-extractor). | `src/gui/simulator/sim_positions_held_tab.py, in SimPositionsHeldTabMixin` |
