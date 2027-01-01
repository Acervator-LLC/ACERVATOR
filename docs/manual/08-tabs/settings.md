# Settings

The Settings window sets who you are, which venues the app can reach, how new bots start and how the Simulator runs. A venue is an exchange or a broker.

Code: `src/gui/settings_dialog.py, in SettingsDialog`

The top row of the window holds eight tabs. Three of them are sections: Simulator, Paper and Live. A section draws its own row of sub-tabs under the top row, in the same style. Under the pages sit one Cancel button and one Save button.

Code: `src/gui/settings_dialog.py, in SettingsDialog._setup_ui`; `src/gui/main_tabs/settings_dialog_surface.py, in TOP_TABS`

The window opens wide enough to show the whole top row on one line, with no scroll arrows. The Qt build reads the width from its own tab bar, and the React build reads it from the drawn page. Neither build opens wider than the free width of the screen.

Code: `src/gui/settings_dialog.py, in SettingsDialog._fit_tab_row`; `src/gui/react_settings_dialog.py, in SettingsDialogReact._fit_top_row`

Each opening writes one log line that begins SETTINGS TOP ROW. It names the width the row needs, the free width of the screen and the width of the window.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in TOP_ROW_FIT_FORMAT`

Each sub-tab opens one page. The Simulator section holds the Options page, a TA Weights page and a Phantom Bots page. The Paper section and the Live section each hold the Exchanges page, a TA Weights page and a Phantom Bots page.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in SECTION_PAGES`

This page is for lookup. Each table row names one control or one group of controls, and says what it does. Where a control holds a value, the first column gives its range and its opening value in brackets.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in CONTROL_SPECS`

Where a control keeps its value on disk, its row names the stored key after the word Reads.

Code: `src/core/settings.py, in AppSettings`

## The pages

| Tab | What it sets | Code |
| --- | --- | --- |
| User | Your name, the Fleet Lock password and the currency of the header's local total. | `src/gui/settings_dialog.py, in SettingsDialog._create_user_tab` |
| Simulator | A section. Its Options page sets how many Simulator bots run at once and whether a Simulator run pauses Live's bots. Its TA Weights page sets the weights of the Back Test and of the Portfolio Battery. Its Phantom Bots page sets the phantom choices a new Simulator bot's wizard opens on. | `src/gui/settings_dialog.py, in SettingsDialog._create_sim_options_tab`; `src/gui/settings_dialog.py, in SettingsDialog._create_ta_tab`; `src/gui/settings_dialog.py, in SettingsDialog._create_phantom_tab` |
| Paper | A section. Its Exchanges page holds each venue's keys, for one asset class. Its TA Weights page sets the weights Paper's bots vote at. Its Phantom Bots page sets the phantom choices a new Paper bot's wizard opens on. | `src/gui/settings_dialog.py, in SettingsDialog._create_exchange_tab`; `src/gui/settings_dialog.py, in SettingsDialog._create_ta_tab`; `src/gui/settings_dialog.py, in SettingsDialog._create_phantom_tab` |
| Live | A section. Its Exchanges page is the one Paper shows. Its TA Weights page sets the weights Live's bots vote at. Its Phantom Bots page sets the phantom choices a new Live bot's wizard opens on. | `src/gui/settings_dialog.py, in SettingsDialog._create_exchange_tab`; `src/gui/settings_dialog.py, in SettingsDialog._create_ta_tab`; `src/gui/settings_dialog.py, in SettingsDialog._create_phantom_tab` |
| Theme | The colour theme and the accent colour. | `src/gui/settings_dialog.py, in SettingsDialog._create_theme_tab` |
| Sound | Which events play a sound, and how loud. | `src/gui/settings_dialog.py, in SettingsDialog._create_sound_tab` |
| SMS | Text message alerts: how they go, which events send them, and how often. | `src/gui/settings_dialog.py, in SettingsDialog._create_sms_tab` |
| AI Monitor | The API key, the handshake phrases and how the monitor behaves. | `src/gui/settings_dialog.py, in SettingsDialog._create_ai_monitor_tab` |

Each tab and sub-tab shows a short description when the pointer rests on it. The description says what the tab holds.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in TAB_TOOLTIPS`

Paper's Exchanges and Live's Exchanges are one page with one set of controls. A key added under one shows under the other. In the Qt build, the page moves into the section you open. In the React build, the page draws again for that section.

Code: `src/gui/settings_dialog.py, in SettingsDialog._seat_section_pages`; `src/gui/react_settings_dialog.py, in SettingsDialogReact.show_tab`

The three TA Weights pages are not one page. Each section draws its own sliders and keeps them in its own file, so a change under one section changes no other section's weights.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in SECTION_OWN_PAGES`; `src/gui/settings_dialog.py, in SettingsDialog._weight_set_stores`

The three Phantom Bots pages are not one page either. Each section draws its own three controls and keeps them in its own store. A change under one section changes no other section's phantom choices.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in SECTION_PHANTOM_SETS`; `src/gui/settings_dialog.py, in SettingsDialog._phantom_set_stores`

Only the Exchanges page changes with the asset class. It shows the venues of the class that was active when the window opened. When a Start opens the window, it shows the bot's own class instead.

Code: `src/gui/settings_dialog.py, in SettingsDialog.__init__`; `src/gui/main_window.py, in MainWindow._ask_for_venue_connection`

In the Qt build, the title bar reads "Settings — Crypto Wing" on the Crypto class. On every other class it reads "Settings".

Code: `src/gui/settings_dialog.py, in SettingsDialog.__init__`

The React build also draws a title line inside the window. It reads "Settings — Crypto Wing" on Crypto and "Settings — Stock Wing" on Stock. On every other class it reads "Settings — Crypto Wing".

Code: `src/gui/main_tabs/settings_dialog_surface.py, in wing_or_default`; `src/gui/main_tabs/settings_dialog_surface.py, in title_for`

### How the window opens

Six presses open the window. Each press opens it on one page.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in ROUTE_PAGES`

| Press | The page it opens | Code |
| --- | --- | --- |
| File > Settings | User | `src/gui/main_window.py, in MainWindow._open_settings` |
| Exchange > Add Exchange | Exchanges, under Live | `src/gui/main_window.py, in MainWindow._setup_menu` |
| +Exchange on a venue row of the Live tab | Exchanges, under Live | `src/gui/main_window.py, in MainWindow.add_exchange_tab` |
| Add on the Get Started tab | Exchanges, under Live | `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._build_trading_tab` |
| Add on the React Live page | Exchanges, under Live | `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._live_window_presses` |
| Start or Restart on a bot whose venue stores no key | Exchanges, under Live, with that venue pressed | `src/gui/main_window.py, in MainWindow._ask_for_missing_credential` |

A press that names the Exchanges page opens it under Live. A page that only one section holds opens under that section.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in PAGE_HOME_SECTION`; `src/gui/main_tabs/settings_dialog_surface.py, in page_place`

The four Add presses open nothing on a class that no venue serves. The Trading Gate Activity pane says why instead.

Code: `src/gui/main_window.py, in MainWindow._add_exchange`

A Start or Restart opens the window only for a broker, or for Robinhood on the Crypto class.

Code: `src/gui/main_window.py, in MainWindow._ask_for_missing_credential`; `src/exchange/api_access.py, in start_transport`

The page opens on the bot's own asset class. When that class does not list the venue, it opens on the first class that does.

Code: `src/gui/main_window.py, in MainWindow._ask_for_venue_connection`; `src/gui/main_tabs/settings_dialog_surface.py, in wing_showing_venue`

A venue that no class lists stays unpressed, unless the settings file holds it. A stored venue of that kind is pressed on its not-offered row. In both cases the feedback line says why.

Code: `src/gui/settings_dialog.py, in SettingsDialog.bind_venue`; `src/gui/main_tabs/settings_dialog_surface.py, in venue_row_at`

When the window closes, the Start or Restart goes on.

Code: `src/gui/main_window.py, in MainWindow._on_bot_command`

One method builds the window for every press. A Save reaches the running window at once.

Code: `src/gui/main_window.py, in MainWindow._run_settings_window`; `src/gui/main_window.py, in MainWindow._on_settings_changed`

When the window shows, the system log gets a SETTINGS OPENED line. It names the press, the asset class, the page on show and the page the press opens.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in settings_opened_line`

A window that shows a different page writes SETTINGS OPENED ON THE WRONG PAGE instead. On a Start, the line also names the venue asked for and the venue pressed.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in SETTINGS_WRONG_PAGE`; `src/gui/main_tabs/settings_dialog_surface.py, in settings_opened_line`

When the window closes, a SETTINGS CLOSED line names the Saves pressed and the Saves that reached the running window.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in settings_closed_line`

### When the window closes

The app then takes four steps, in this order.

Code: `src/gui/main_window.py, in MainWindow._run_settings_window`

| Step | What happens | Code |
| --- | --- | --- |
| 1 | Each venue whose key changed lets go of its connection. | `src/gui/main_window.py, in MainWindow._release_changed_keys` |
| 2 | The exchange tabs follow the venues the settings file lists, on both builds. | `src/gui/main_window.py, in MainWindow._sync_exchange_tabs` |
| 3 | The app reads the market list of each venue you added. | `src/gui/main_window.py, in MainWindow._read_added_venues` |
| 4 | A box offers to start the bots that waited for a venue's keys. | `src/gui/main_window.py, in MainWindow._offer_released_starts` |

The next Start on a released venue connects with the new key. A live bot keeps its connection, and the Trading Gate Activity says the new key takes effect at its next Start.

Code: `src/gui/main_window.py, in MainWindow._release_changed_keys`

A new exchange tab draws its bot table at once.

Code: `src/gui/main_window.py, in MainWindow._sync_exchange_tabs`; `src/gui/main_window.py, in MainWindow._refresh_dashboard`

A removed venue leaves the tab bars, the React Live page and the list of open connections.

Code: `src/gui/main_window.py, in MainWindow._drop_unlisted_exchange_tabs`; `src/gui/main_window.py, in MainWindow._forget_venue`

A removed venue that a saved bot still names keeps its tab. Its connection closes, and its bots wait, labelled API Access Required.

Code: `src/gui/main_window.py, in MainWindow._fleet_venues`; `src/gui/main_window.py, in MainWindow._drop_unlisted_exchange_tabs`; `src/exchange/api_access.py, in mark_api_access`

A removed venue keeps its tab and its connection while a bot on it is neither idle nor stopped. It also keeps them while the Fleet Lock holds the fleet locked. At each close, the Trading Gate Activity names the venue and says why.

Code: `src/gui/main_window.py, in MainWindow._keep_unlisted_venues`; `src/gui/main_tabs/settings_dialog_surface.py, in remove_refusal`

Start refuses a broker the settings file does not hold, even while its connection is open.

Code: `src/gui/main_window.py, in MainWindow._open_broker_session`

At each close, the system log gets VENUE KEPT AT CLOSE for each venue kept this way. It gets VENUE DROPPED AT CLOSE for each venue that leaves, with the open orders there.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in VENUE_CLOSE_KEPT_LINE_FORMAT`; `src/gui/main_tabs/settings_dialog_surface.py, in venue_dropped_line`

The market list of a new venue goes into the market record. The +Bot list shows each class's markets from that record.

Code: `src/gui/main_window.py, in MainWindow.read_market_record`; `src/exchange/market_record.py, in VenueRead`

The box in step 4 is the one [A bot whose exchange has no keys](../06-trading-tab.md#a-bot-whose-exchange-has-no-keys) describes. Start hands the chosen bots to the same sequence the launch runs.

Code: `src/gui/main_window.py, in MainWindow._offer_released_starts`; `src/gui/main_window.py, in MainWindow.run_fleet_sequence`

### Two builds of this window

[Converting the Interface to React](../08-tabs.md#converting-the-interface-to-react) says which build the app draws.

Code: `src/gui/variant_surface.py, in surface_class`

The React window takes Save, Test, Add, Remove and Fleet Lock from the Qt window. It replaces only the parts that draw.

Code: `src/gui/react_settings_dialog.py, in SettingsDialogReact`; `src/gui/react_settings_dialog.py, in SettingsDialogReact._setup_ui`

Seven things differ on screen.

Code: `src/gui/web/settings_dialog.js, in Dialog`

| What differs | Code |
| --- | --- |
| The React build hides what you type in API Key and API Secret. The Qt build shows it. | `src/gui/main_tabs/settings_dialog_surface.py, in CONTROL_SPECS`; `src/gui/settings_dialog.py, in SettingsDialog._create_exchange_tab` |
| A form row the page hides loses its box in React and keeps its words. | `src/gui/web/settings_dialog.js, in ControlRow` |
| React draws no dash for a stored value a control cannot hold. | `src/gui/settings_dialog.py, in SettingsDialog._mark_refused` |
| A typed accent colour paints the Qt window only. | `src/gui/theme_engine.py, in accented` |
| React draws a title line inside the page. | `src/gui/web/settings_dialog.js, in Dialog` |
| The React SFX Volume figure reads 70% until the slider moves, whatever value is stored. | `src/gui/react_settings_dialog.py, in SettingsDialogReact.apply_edit` |
| React number boxes print no fixed number of decimal places. | `src/gui/web/settings_dialog.js, in Control` |

## What each page persists

Save writes the settings file in the .acervator folder of your home folder. The Exchanges page writes at each press instead.

Code: `src/core/settings.py, in SettingsManager._save`; `src/core/settings.py, in SettingsManager.add_exchange`

The Options page writes the Simulator's own file, never the settings file. Save puts its number in the file `sim_options.json`, in the .acervator_logs/sim folder of your home folder. Save keeps every other key that file holds.

Code: `src/gui/settings_dialog.py, in SettingsDialog._sim_option_rows`; `src/simulator/sim_options.py, in store_simultaneous_bots`

Save puts the Pause Live During Simulations box in the same file, under its own key.

Code: `src/simulator/sim_options.py, in store_pause_live`

The Simulator's TA Weights page writes the same file. Save puts the Back Test's twelve weights under one key and the Portfolio Battery's under another.

Code: `src/gui/settings_dialog.py, in SettingsDialog._weight_set_stores`; `src/simulator/sim_options.py, in store_ta_weights`

Paper's TA Weights page writes Paper's own file, `paper_options.json`, in the .acervator_paper folder of your home folder.

Code: `src/paper/paper_options.py, in store_ta_weights`; `src/paper/paper_paths.py, in paper_options_path`

The settings file refuses a key it does not declare. It also refuses a value of the wrong type.

Code: `src/core/settings.py, in SettingsManager.set`

At load, the app reads only the keys the settings file declares. It drops every other key the file holds.

Code: `src/core/settings.py, in SettingsManager._apply_dict`

The Twilio Auth Token, SMTP Password and Anthropic API Key rows hide what you type on screen only. Those three go into the file as plain text.

Code: `src/gui/settings_dialog.py, in SettingsDialog._stored_groups`

The SEC Contact row shows what you type, and it goes into the file as plain text. It stays on this computer and goes only to the SEC.

Code: `src/gui/settings_dialog.py, in SettingsDialog._stored_rows`; `src/trading/stock_groups.py, in sec_contact`

The FRED API Key row hides what you type on screen only, and the key goes into the file as plain text. It stays on this computer and goes only to the FRED API. The code holds no key, and no log writes one.

Code: `src/gui/settings_dialog.py, in SettingsDialog._stored_rows`; `src/trading/ata_asset_maps.py, in fred_api_key`

The passphrase and the venue keys go in encrypted. The two Fleet Lock rows and Verification Code are never stored.

Code: `src/gui/settings_dialog.py, in SettingsDialog._store_exchange`; `src/gui/settings_dialog.py, in SettingsDialog._stored_rows`

| Stored key | Page | Takes effect | Code |
| --- | --- | --- | --- |
| `username` | User | At Save. | `src/gui/settings_dialog.py, in SettingsDialog._stored_rows` |
| `local_currency` | User | At Save. | `src/gui/main_tabs/header_strip_surface.py, in settings_currency` |
| `sec_contact` | User | At the next read of the Stocks list. | `src/trading/stock_groups.py, in sec_contact` |
| `fred_api_key` | User | At the next read of the indices list. | `src/trading/ata_asset_maps.py, in fred_api_key` |
| `exchanges` | Exchanges | At each press, with no Save. | `src/core/settings.py, in SettingsManager.add_exchange`; `src/core/settings.py, in SettingsManager.remove_exchange` |
| `default_target_balance` | No page writes it. | At the next bot wizard. | `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel._apply_stored_target_balance` |
| `bot_visibility` | No page writes it. | At the next bot wizard. | `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel._apply_stored_visibility` |
| `ta_indicator_weights` | TA Weights, under Live | At Save, on every Live Scrumming bot. | `src/trading/bot_container.py, in BotManager.push_ta_weights` |
| `default_enable_phantoms` | Phantom Bots, under Live | At the next Live bot wizard. | `src/gui/bot_wizard.py, in PhantomConfigPage` |
| `default_phantom_timeframe` | Phantom Bots, under Live | At the next Live bot wizard. | `src/gui/bot_wizard.py, in PhantomConfigPage` |
| `default_lock_candle_count` | Phantom Bots, under Live | At the next Live bot wizard. | `src/gui/bot_wizard.py, in PhantomConfigPage` |
| `theme` | Theme | At Save. | `src/gui/main_window.py, in MainWindow._switch_theme` |
| `accent_color` | Theme | At Save. | `src/gui/theme_engine.py, in accented` |
| `sound` | Sound | At each tick of a box. Save keeps it. | `src/gui/settings_dialog.py, in SettingsDialog._push_sound_config` |
| `message_channels` | SMS | At Save. | `src/gui/main_window.py, in MainWindow._on_settings_changed` |
| `ai_monitor` | AI Monitor | At Save. | `src/trading/bot_container.py, in BotManager.configure_live_monitor` |
| `simultaneous_bots`, in `sim_options.json` | Options, under Simulator | At the start of the next Validation run. | `src/simulator/bot_workers.py, in worker_count` |
| `pause_live`, in `sim_options.json` | Options, under Simulator | At the start of the next Simulator run. | `src/simulator/live_pause.py, in LivePause.began` |
| `back_test_ta_weights`, in `sim_options.json` | TA Weights, under Simulator | At the start of the next Back Test. | `src/simulator/back_test.py, in run_weights` |
| `portfolio_battery_ta_weights`, in `sim_options.json` | TA Weights, under Simulator | At the start of the next Portfolio Battery walk. | `src/simulator/portfolio_battery.py, in run_symbol` |
| `ta_indicator_weights`, in `paper_options.json` | TA Weights, under Paper | At the next vote of each Paper bot. | `src/paper/paper_run.py, in PaperRunner.take_weights` |
| `phantom_defaults`, in `sim_options.json` | Phantom Bots, under Simulator | At the next Simulator bot wizard. | `src/gui/simulator/sim_bot_wizard_surface.py, in stored_defaults` |
| `phantom_defaults`, in `paper_options.json` | Phantom Bots, under Paper | At the next Paper bot wizard. | `src/gui/paper/paper_bot_wizard_surface.py, in stored_defaults` |

The Fleet Lock group writes its own key file, not the settings file.

Code: `src/gui/settings_dialog.py, in SettingsDialog._settle_fleet_lock`

### Controls on every page

| Control | What it does | Code |
| --- | --- | --- |
| Tabs and sub-tabs | Move between sections and pages. Your edits stay held until Save, Cancel or a passing Add. | `src/gui/settings_dialog.py, in SettingsDialog._setup_ui` |
| Save | Asks the Username and Fleet Lock questions first. Then it writes every page but Exchanges and closes the window. | `src/gui/settings_dialog.py, in SettingsDialog._save` |
| Cancel | Closes the window and writes nothing. | `src/gui/settings_dialog.py, in SettingsDialog._setup_ui` |

A passing Add closes the window and drops every edit you have not saved.

Code: `src/gui/settings_dialog.py, in SettingsDialog._store_exchange`; `src/gui/main_tabs/settings_dialog_surface.py, in ADD_CLOSES_WINDOW`

A key you typed without pressing Add is dropped at Save.

Code: `src/gui/settings_dialog.py, in SettingsDialog._save`

When the settings file refuses a group, a box names it, and the rest still save.

Code: `src/gui/settings_dialog.py, in SettingsDialog._save`

A Sound box you ticked has already reached the sound engine, even after Cancel.

Code: `src/gui/settings_dialog.py, in SettingsDialog._push_sound_config`

### A stored value a control cannot hold

| Case | What you see | Code |
| --- | --- | --- |
| A stored figure a Qt number box cannot hold | The box shows a dash. Save keeps the stored figure until you set another. | `src/gui/settings_dialog.py, in SettingsDialog._mark_refused`; `src/gui/settings_dialog.py, in SettingsDialog._untouched_since_refusal` |
| A stored value a Qt slider or any React control cannot hold | The control keeps a figure, and its mouse-over says the stored value is unusable. Save keeps the stored value. | `src/gui/settings_dialog.py, in SettingsDialog._mark_refused` |
| A top-level stored value of the wrong type | The app takes the default at load and shows no mark. Save writes the default over it. | `src/core/settings.py, in SettingsManager._apply_dict` |
| A stored Carrier the list does not hold | The Carrier list shows AT&T with no mark, and Save writes AT&T. | `src/gui/settings_dialog.py, in SettingsDialog._sms_rows` |
| A stored theme name no theme holds | The window opens on Cyberpunk Dark, and Save writes that name over it. | `src/gui/main_window.py, in MainWindow._remember_theme` |

## How to use each page

Every page below but Options carries a figure from an earlier build. Ten of the eleven figures show a tab row with a Profit Folding or a Logging page. No figure shows the Simulator, Paper and Live sections.

Code: `src/gui/settings_dialog.py, in SettingsDialog._setup_ui`; `src/gui/main_tabs/settings_dialog_surface.py, in TAB_TITLES`

The window draws neither of those pages. Only the Phantom Bots figure matches a page the window draws today: the Phantom Bots page under Paper or under Live.

Code: `src/gui/settings_dialog.py, in SettingsDialog._setup_ui`; `src/gui/settings_dialog.py, in SettingsDialog._create_phantom_tab`

### Settings > User Tab

This tab needs to be built out to accept and contain individual end-user credentials. This tab will also be where a license is entered or a keyfile is imported, depending on how we design the authentication piece.

Now: this tab holds the Username row, the Local Currency row, the SEC Contact row, the FRED API Key row with the FRED notice under it, and the Fleet Lock group. Venue keys go on the Exchanges page. No row takes a license or a keyfile.

Code: `src/gui/settings_dialog.py, in SettingsDialog._create_user_tab`; `src/gui/settings_dialog.py, in SettingsDialog._create_fleet_lock_group`

![Settings, the User page.](p34-i1.png)

The figure shows the Username row alone. The drawn page adds the Local Currency row, the SEC Contact row, the FRED API Key row, the FRED notice and the Fleet Lock group under it.

Code: `src/gui/settings_dialog.py, in SettingsDialog._create_user_tab`

| Row | What it does and what it reads | Code |
| --- | --- | --- |
| Username (text, empty) | Names you. Reads `username`. | `src/gui/settings_dialog.py, in SettingsDialog._create_user_tab` |
| Local Currency (list, the dollar) | Sets the currency the header's local total starts at. The list holds the 170 fiat currency codes the app knows. Reads `local_currency`. | `src/gui/main_tabs/settings_dialog_surface.py, in LOCAL_CURRENCY_ITEMS`; `src/gui/main_tabs/header_strip_surface.py, in settings_currency` |
| SEC Contact (text, empty) | Your name and email address. The SEC asks each program that reads its company data to send one, and the Stocks list reads each company's industry code there. While the row is empty, no request goes to the SEC. Reads `sec_contact`. | `src/gui/settings_dialog.py, in SettingsDialog._create_user_tab`; `src/trading/stock_groups.py, in sec_contact` |
| FRED API Key (hidden, empty) | Your key from a free account on the St. Louis Fed's FRED site. Scan All's indices list reads the FRED index category with it. While the row is empty, no request goes to FRED, and the order line names the FRED API as waiting for a key. Reads `fred_api_key`. | `src/gui/settings_dialog.py, in SettingsDialog._create_user_tab`; `src/trading/ata_asset_maps.py, in fred_api_key` |
| FRED notice line | Shows the notice the FRED API terms ask each program to show. | `src/gui/main_tabs/settings_dialog_surface.py, in FRED_NOTICE_NAME`; `src/exchange/market_lists.py, in FRED_NOTICE` |
| Fleet Lock state line | Says whether a password is set, read off the key file. While Clear the lock is pressed in, it shows the clear question. | `src/gui/settings_dialog.py, in SettingsDialog._show_fleet_lock_state` |
| Password (hidden, empty) | Sets a lock, or changes one this run has opened. | `src/gui/main_tabs/settings_dialog_surface.py, in fleet_lock_intent` |
| Confirm Password (hidden, empty) | Must match Password, or Save takes neither and logs why. It greys while Clear the lock is pressed in. | `src/gui/main_tabs/settings_dialog_surface.py, in fleet_lock_intent`; `src/gui/settings_dialog.py, in SettingsDialog._show_fleet_lock_state` |
| Unlock the fleet now | Opens the unlock screen. It works only while a lock is set and this run has not opened it. | `src/gui/fleet_unlock_dialog.py, in ask_for_unlock`; `src/gui/settings_dialog.py, in SettingsDialog._show_fleet_lock_state` |
| Clear the lock | Greys with no lock set. It stays pressed in until you press it again or Save. | `src/gui/settings_dialog.py, in SettingsDialog._clear_fleet_lock` |

A new Username asks Yes or No at Save, while the Exchanges page holds keys.

Code: `src/gui/settings_dialog.py, in SettingsDialog._settle_username_rename`

With no Fleet Lock set, those keys are sealed under your Username. So Yes reseals them under the new name, and No puts the old name back.

Code: `src/gui/settings_dialog.py, in SettingsDialog._settle_username_rename`; `src/gui/main_tabs/settings_dialog_surface.py, in username_rename_consequence`

With a lock set, Yes changes the name alone.

Code: `src/gui/settings_dialog.py, in SettingsDialog._settle_username_rename`; `src/core/encryption.py, in vault_phrase`

With no key on the Exchanges page, no question comes and nothing is resealed. Market Inspector sign-ins saved under the old name then stop opening.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in username_rename_consequence`; `src/core/encryption.py, in rekey_credential_stores`

A Save that changes the Local Currency starts the header's local total again in that currency. Each press on the total then steps through the other currencies the portfolio scans find.

Code: `src/gui/main_tabs/header_strip_surface.py, in settings_currency`

A set password locks the saved fleet and the stored keys. At launch, no bot starts until you give the password.

Code: `src/gui/settings_dialog.py, in SettingsDialog._show_fleet_lock_state`; `src/gui/main_window.py, in MainWindow.unlock_fleet`

A password change made before you unlock is refused, and the log says why. With both rows empty, nothing changes.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in fleet_lock_intent`

Save asks Yes or No before it sets a lock, because nothing can recover a lost password.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in fleet_lock_intent`; `src/gui/settings_dialog.py, in SettingsDialog._settle_fleet_lock`

On the unlock screen, the right password loads the locked fleet and runs the launch check. Then it starts every idle or stopped bot.

Code: `src/gui/main_window.py, in MainWindow.unlock_fleet`

Press Unlock the fleet now before you add a venue key. A key added first does not open afterwards.

Code: `src/gui/fleet_unlock_dialog.py, in ask_for_unlock`; `src/gui/main_window.py, in MainWindow.unlock_fleet`

To clear the lock, Save needs the current password in the Password row, and asks Yes or No.

Code: `src/gui/settings_dialog.py, in SettingsDialog._clear_fleet_lock`

With the right password, Yes writes the saved fleet back as plain text. It reseals the stored keys under your Username and deletes the key file.

Code: `src/gui/settings_dialog.py, in SettingsDialog._clear_fleet_lock`

A wrong password logs a refusal and keeps the lock. The question on screen says the keys are lost, but the code keeps them.

Code: `src/gui/settings_dialog.py, in SettingsDialog._clear_fleet_lock`; `src/gui/main_tabs/settings_dialog_surface.py, in FLEET_LOCK_CLEAR_QUESTION`

Change the Username and the lock in separate Saves. One Save that renames and also sets or clears the lock leaves stored keys that do not open.

Code: `src/gui/settings_dialog.py, in SettingsDialog._username_phrase`

### Settings > Simulator > Options

The Options page sits under the Simulator section. It holds the Simulator's own settings, apart from Live's.

Code: `src/gui/settings_dialog.py, in SettingsDialog._create_sim_options_tab`

| Row | What it does and what it reads | Code |
| --- | --- | --- |
| Simulator bots at once (1 to this computer's processor count, 1) | Sets how many Simulator bots a Validation run runs side by side. A run never runs more than the bots that open. Reads `simultaneous_bots` in `sim_options.json`. | `src/simulator/sim_options.py, in simultaneous_bots`; `src/simulator/bot_workers.py, in worker_count` |
| Pause Live During Simulations (ticked or clear, clear) | While it is ticked, each Simulator run that starts pauses each Live bot that is running. When the run ends, exactly those bots resume. [Live paused during a run](simulator.md#live-paused-during-a-run) says more. Reads `pause_live` in `sim_options.json`. | `src/simulator/sim_options.py, in pause_live`; `src/simulator/live_pause.py, in LivePause.began` |

The highest number is the count of logical processors this computer reports, because each Simulator bot runs in a worker process of its own.

Code: `src/simulator/sim_options.py, in most_simultaneous_bots`; `src/gui/main_tabs/settings_dialog_surface.py, in SIM_BOTS_RANGE`

In the Qt build, a stored number above that count shows the dash. Save keeps the stored number until you set another.

Code: `src/gui/settings_dialog.py, in SettingsDialog._mark_refused`; `src/gui/settings_dialog.py, in SettingsDialog._untouched_since_refusal`

### Settings > Exchanges

The Exchanges page sits under the Paper section and under the Live section. Both draw this one page.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in SECTION_PAGES`

![Settings, the Exchanges page.](p35-i0.png)

The figure shows a drop-down and a list of stored exchanges. The drawn page has Exchange Status buttons where the figure shows the list. Its Exchange row is plain words you cannot type in.

Code: `src/gui/settings_dialog.py, in SettingsDialog._create_exchange_tab`

| Row | What it does and what it reads | Code |
| --- | --- | --- |
| Stock banner | Shows on the Stock class only. It names the brokers the app has a connector for, and says how each one signs in. | `src/gui/main_tabs/settings_dialog_surface.py, in stock_banner_text` |
| Exchange Status buttons | One button for each venue the class serves, 16 to a page and four across. | `src/gui/main_tabs/settings_dialog_surface.py, in exchange_status_page`; `src/gui/main_tabs/settings_dialog_surface.py, in VENUE_PAGE_HOLDS` |
| Button colour | Green: the venue answered a signed-in call. Red: the connection is lost. Grey: nothing asked the venue, the venue refused a key, or the app checked the key's shape only. Amber: stored, and listed under no class. | `src/gui/main_tabs/settings_dialog_surface.py, in VENUE_STATE_COLOURS` |
| Page button | Shows when the class serves more than 16 venues. A press moves to the next page, and the last page wraps to the first. | `src/gui/main_tabs/settings_dialog_surface.py, in venue_pages_button` |
| Exchange row | Names the pressed venue. You cannot type in it. | `src/gui/main_tabs/settings_dialog_surface.py, in chosen_venue_text` |
| API Key (text, empty) | The venue's key. The hint text and the mouse-over follow what the app records for the pressed venue. | `src/exchange/ccxt_connector.py, in credential_hints`; `src/gui/settings_dialog.py, in SettingsDialog._sync_credential_kind` |
| API Secret (text, empty) | The venue's secret or private key. Escaped line breaks in a pasted PEM key turn into real ones. | `src/exchange/ccxt_connector.py, in credential_hints`; `src/gui/settings_dialog.py, in SettingsDialog._typed_secret` |
| This exchange uses an API passphrase (off) | Shows the Passphrase row. A press on a venue that needs a passphrase ticks it for you. | `src/gui/settings_dialog.py, in SettingsDialog._on_exchange_changed` |
| Passphrase (hidden, empty) | The passphrase set on the API key. Test refuses a venue that needs one while this row is empty. | `src/exchange/api_validator.py, in validate_credentials` |
| Verification Code (hidden, empty) | Shows for a venue that grants access only on a code you paste back. The code is used once and never stored. | `src/gui/main_tabs/settings_dialog_surface.py, in connect_verification_code_venue` |
| Test Connection | Checks the typed key and secret, and shows the balances. It stores no key. | `src/gui/settings_dialog.py, in SettingsDialog._test_api_connection` |
| Test and Add Exchange | Stores the venue and its keys. | `src/gui/settings_dialog.py, in SettingsDialog._add_exchange`; `src/gui/settings_dialog.py, in SettingsDialog._store_exchange` |
| Connect with a Browser | Takes the place of Test and Add for a venue that signs in at a browser. | `src/gui/settings_dialog.py, in SettingsDialog._connect_browser_venue` |
| Feedback line | Shows the last answer: blue for a note, green for success, amber for a warning and red for an error. | `src/gui/settings_dialog.py, in SettingsDialog._set_feedback` |
| Remove Selected | Removes the pressed venue's stored entry and its colour at once, with no Save. | `src/gui/settings_dialog.py, in SettingsDialog._remove_exchange` |

A connector is the part of the app that talks to one venue.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector`; `src/stocks/alpaca_connector.py, in broker_connector_class`

A stored venue that no class lists follows the other buttons, in amber.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in exchange_status_page`

A press on a button sets the form below the buttons to that venue. The button's mouse-over names the venue's state.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in exchange_status_page`; `src/gui/settings_dialog.py, in SettingsDialog._open_credentials_for_row`

The feedback line then asks for the parts the app records for that venue. The parts are an API key and an API secret, a passphrase as well, or an API key name and a PEM private key.

Code: `src/exchange/ccxt_connector.py, in credential_parts`; `src/gui/main_tabs/settings_dialog_surface.py, in venue_form_bound`

A press on an amber button greys Test and Add and hides the key rows. Only Remove Selected then acts.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in exchange_status_page`

A redraw of the buttons reads the settings file and calls no venue.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in exchange_status_page`; `src/gui/settings_dialog.py, in SettingsDialog._refresh_exchange_status`

A venue recorded with a key name asks for it in the form its own web page gives. Every other venue asks for an API key.

Code: `src/exchange/ccxt_connector.py, in credential_hints`

On a venue recorded with a PEM private key, the API Secret hint asks for one. Every other venue asks for an API secret.

Code: `src/exchange/ccxt_connector.py, in credential_hints`

For a Verification Code venue, the first Add press returns a web address. Open it, approve the access, paste the code here and press Add again.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in connect_verification_code_venue`

The window keeps working while a sign-in or a check waits for the venue.

Code: `src/gui/settings_dialog.py, in SettingsDialog._connect_verification_code_venue`; `src/gui/venue_wait.py, in VenueWait`

Test colours the venue's button by the venue's answer.

Code: `src/gui/settings_dialog.py, in SettingsDialog._tested`; `src/gui/settings_dialog.py, in SettingsDialog._refresh_exchange_status`

For a venue with a hand-written connector, Test checks only the key's shape and asks no venue.

Code: `src/exchange/api_validator.py, in validate_credentials`

Test greys for a venue with no check path. It refuses when no venue is pressed or a key row is blank.

Code: `src/gui/settings_dialog.py, in SettingsDialog._sync_credential_kind`; `src/gui/settings_dialog.py, in SettingsDialog._start_test`

While the check waits, the feedback line says each second what it waits for.

Code: `src/gui/venue_wait.py, in VenueWait`; `src/gui/settings_dialog.py, in SettingsDialog._start_test`

A venue that gives no answer in 332.2 seconds ends the check as Test failed.

Code: `src/gui/venue_wait.py, in VENUE_ASK_LIMIT_SEC`; `src/gui/settings_dialog.py, in SettingsDialog._test_failed`

When a check fails, the feedback line names the venue's own web address to open in a browser. Where no address is recorded, it says so.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector._format_exchange_error`

A key the venue refuses names the parts the app records for that venue. A blank row names them too.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector._format_exchange_error`; `src/gui/main_tabs/settings_dialog_surface.py, in missing_credentials_feedback`

Add greys for a venue the app has no connector for, and it stores nothing for that venue.

Code: `src/gui/settings_dialog.py, in SettingsDialog._sync_credential_kind`; `src/gui/main_tabs/settings_dialog_surface.py, in connector_held`

A typed key and secret on a venue Test can check must pass that check first, or nothing is stored.

Code: `src/gui/settings_dialog.py, in SettingsDialog._add_exchange`

A second press while the check waits writes one line. Closing the window while it waits stores nothing.

Code: `src/gui/settings_dialog.py, in SettingsDialog._venue_wait_on_way`; `src/gui/settings_dialog.py, in SettingsDialog._end_venue_waits`

A venue with a connector and no check path stores the keys unchecked. E*TRADE stores them only after the venue accepts the pasted code.

Code: `src/gui/settings_dialog.py, in SettingsDialog._add_exchange`; `src/gui/settings_dialog.py, in SettingsDialog._connect_verification_code_venue`

With either key row blank, Add runs no check and stores no typed key. A venue already stored keeps its key.

Code: `src/gui/settings_dialog.py, in SettingsDialog._store_exchange`; `src/core/settings.py, in SettingsManager.add_exchange`

A Verification Code venue refuses a blank row and stores nothing.

Code: `src/gui/settings_dialog.py, in SettingsDialog._add_exchange`

Keys are stored encrypted.

Code: `src/gui/settings_dialog.py, in SettingsDialog._store_exchange`

A passing Add shows the Exchange Added box and closes the window.

Code: `src/gui/settings_dialog.py, in SettingsDialog._store_exchange`; `src/gui/main_tabs/settings_dialog_surface.py, in ADDED_BOX_TITLE`

For a venue the settings file did not hold and no saved bot names, the box says the tab will appear. For any other venue, it says the tab is already in the main window.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in added_box_text`; `src/gui/settings_dialog.py, in SettingsDialog._store_exchange`

Connect with a Browser shows on the classes that sign in that way. The key rows hide and Test greys.

Code: `src/gui/settings_dialog.py, in SettingsDialog._sync_credential_kind`; `src/gui/main_tabs/settings_dialog_surface.py, in venue_form_bound`

Approve the access on the venue's page. The feedback line names the venue's trade-approval setting.

Code: `src/gui/settings_dialog.py, in SettingsDialog._connect_browser_venue`

This window waits up to 180 seconds for the venue's answer. Meanwhile the main window and every bot go on, and this window stays open afterwards.

Code: `src/trading/ata_spm_signin.py, in LoopbackReceiver.wait`; `src/gui/settings_dialog.py, in SettingsDialog._connect_browser_venue`

On Robinhood's Crypto class the key rows show, and the feedback line asks for the API key and the API secret.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in venue_form_bound`

After a press on Remove Selected, the form lets go of the venue and returns to its opening shape, on both builds. With no venue pressed, Remove asks you to press one.

Code: `src/gui/settings_dialog.py, in SettingsDialog._remove_exchange`

Remove refuses while a bot on that venue is neither idle nor stopped. It also refuses while a Start takes a bot there through its connect, and while the fleet is locked.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in remove_refusal`

The refusal line names each bot, or says to unlock first.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in remove_refusal`

With open orders of a stopped bot at the venue, Remove asks Yes or No. The orders of that bot's Stack Tranches count among them.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in remove_question`

The box names how many orders are open. It says they stay at the venue and that nothing will read their fills.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in remove_question`

Yes reads the fleet again and then removes the venue. No keeps it.

Code: `src/gui/settings_dialog.py, in SettingsDialog._remove_exchange`

Each press on a venue writes VENUE KEPT or VENUE REMOVED to the system log. The line names the refusal, or the Yes or No and the open orders there.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in venue_line`

### Settings > Trading

![Settings, the Trading page.](p36-i0.png)

The window draws no Trading page. Each bot sets its target and its order visibility in its own wizard.

Code: `src/gui/settings_dialog.py, in SettingsDialog._setup_ui`; `src/gui/main_tabs/settings_dialog_surface.py, in TOP_TABS`

The wizard opens on the target and the order visibility the settings file holds. No page of this window writes either value, and a running bot keeps its own.

Code: `src/gui/main_window.py, in MainWindow._create_bot`; `src/gui/bot_wizard.py, in TradingParamsPage`

| Stored value | Where the wizard opens | Code |
| --- | --- | --- |
| Target ($200 where the file holds none) | Opens the wizard's Target Balance. Reads `default_target_balance`. | `src/gui/bot_wizard.py, in _show_stored_target`; `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel._apply_stored_target_balance` |
| Order visibility (orderbook or internal, orderbook where the file holds none) | Opens the wizard's Order Visibility. Reads `bot_visibility`. | `src/gui/bot_wizard.py, in TradingParamsPage`; `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel._apply_stored_visibility` |

A wizard opened by a topology Adopt press on the Market Inspector opens on the proposal's suggested target instead.

Code: `src/gui/main_window.py, in MainWindow._adopt_topology_proposal`

No page of this window holds leverage or a margin mode. Each contract bot's own Settings tab sets both, or names the venue's own setting where the venue fixes one, as [Contract Leverage rows](../06-trading-tab.md#contract-leverage-rows) states.

Code: `src/gui/main_tabs/live_settings_tab_surface.py, in CONTRACT_CONTROL_NAMES`

No setting moves the age limit of a price. An order starts only on a price at most 20 seconds old, as [An order and the age of its price](../06-trading-tab.md#an-order-and-the-age-of-its-price) says.

Code: `src/core/price_age.py, in DEFAULT_PRICE_AGE_LIMIT_S`

A settings file that still holds the old price age key loads with no error, and every other value in it loads. The next Save writes the file without that key.

Code: `src/core/settings.py, in SettingsManager._apply_dict`; `src/core/settings.py, in SettingsManager._save`

### Settings > Profit Folding

![Settings, the Profit Folding page.](p37-i0.png)

The window draws no Profit Folding page. No row in Settings sets profit folding or distribution.

Code: `src/gui/settings_dialog.py, in SettingsDialog._setup_ui`; `src/gui/main_tabs/settings_dialog_surface.py, in TAB_TITLES`

Each bot carries its own Profit Folding Active box, as [Rows only a running bot shows](../06-trading-tab.md#rows-only-a-running-bot-shows) says.

Code: `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._create_settings_tab`

### Settings > Simulator, Paper and Live > TA Weights

![Settings, the TA Indicators page.](p38-i0.png)

Each of the three sections holds its own TA Weights page. Each set of twelve sliders on it is read by that section's bots alone.

Code: `src/gui/settings_dialog.py, in SettingsDialog._create_ta_tab`; `src/gui/main_tabs/settings_dialog_surface.py, in SECTION_WEIGHT_SETS`

| Page | What it holds | Code |
| --- | --- | --- |
| Live | One set: the weights Live's bots vote at. Reads `ta_indicator_weights`. | `src/gui/settings_dialog.py, in SettingsDialog._stored_groups` |
| Paper | One set: the weights every Paper bot votes at. Reads `ta_indicator_weights` in `paper_options.json`. | `src/paper/paper_options.py, in ta_weights` |
| Simulator | Three headings, one for each run mode. Validation shows words and no slider. Back Test and Portfolio Battery each hold one set. Reads `back_test_ta_weights` and `portfolio_battery_ta_weights` in `sim_options.json`. | `src/simulator/sim_options.py, in ta_weights` |

Under Validation the page reads: "Validation reads no set from this page. Each bot votes at the TA Weights Live recorded for it, which the YTD snapshot seats at each candle." A Validation run seats each bot's TA Weights from Live's own records, so no slider sets them.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in READ_ONLY_WEIGHT_NOTES`; `src/simulator/clone/venue.py, in seat_value`

The first time Paper's set, the Back Test's set or the Portfolio Battery's set is read, it takes the twelve weights Live's bots vote at, once, and keeps them in its own file. After that, a change on Live's page leaves it as it is.

Code: `src/paper/paper_options.py, in ta_weights`; `src/simulator/sim_options.py, in ta_weights`

The page scrolls, because the Simulator's two sets of sliders are taller than the window.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in SCROLLING_TABS`

Each slider runs from 0.00 to 2.00 and sets how much that indicator's vote counts. The first column gives each slider's opening value in brackets.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in TA_SLIDER_RANGE`; `src/trading/ta_engine.py, in DEFAULT_WEIGHTS`

On Live's page, Save hands all twelve to every Live Scrumming bot at once. A bot at its target shows its old reading until the next candle.

Code: `src/trading/bot_container.py, in BotManager.push_ta_weights`

| Slider (opening value) | What it weighs | Code |
| --- | --- | --- |
| Bollinger Bands (1.00) | The Bollinger Bands vote. | `src/trading/indicators/bollinger.py, in BollingerBands` |
| Vortex (0.90) | The Vortex vote. | `src/trading/indicators/vortex.py, in VortexIndicator` |
| Macd (1.20) | The MACD vote. | `src/trading/indicators/macd.py, in MACD` |
| Stochastic Rsi (1.00) | The Stochastic RSI vote. | `src/trading/indicators/stochastic_rsi.py, in StochasticRSI` |
| Ichimoku (1.10) | The Ichimoku Cloud vote. | `src/trading/indicators/ichimoku.py, in IchimokuCloud` |
| Volume (0.80) | The volume vote. | `src/trading/indicators/volume.py, in VolumeAnalysis` |
| Slingshot (1.00) | The Slingshot vote. | `src/trading/indicators/slingshot.py, in SlingshotIndicator` |
| Adx (1.00) | The ADX vote. | `src/trading/indicators/adx.py, in ADXIndicator` |
| Kaufman Er (1.00) | The Kaufman Efficiency Ratio vote. | `src/trading/indicators/kaufman_er.py, in KaufmanERIndicator` |
| Supertrend (1.00) | The Supertrend vote. | `src/trading/indicators/supertrend.py, in SupertrendIndicator` |
| Zscore (0.90) | The Z-Score vote. | `src/trading/indicators/zscore.py, in ZScoreIndicator` |
| Rsi (0.80) | The RSI vote. | `src/trading/indicators/rsi.py, in RSIIndicator` |

Not every vote reads these sliders. The table names the figures each vote reads.

Code: `src/trading/ta_engine.py, in VotingEngine`

| Vote | Which figures it reads | Code |
| --- | --- | --- |
| A running Live Scrumming bot | Live's sliders. | `src/trading/scrumming_bot.py, in ScrummingBot.set_ta_weights` |
| A new Scrumming bot from the Live wizard | Twelve zeros, until the next Save on this window. | `src/gui/main_tabs/bot_wizard_surface.py, in with_new_bot_weights` |
| A running phantom | The figures its set carried when it started. | `src/trading/scrumming_bot.py, in ScrummingBot.set_ta_weights` |
| A bot's first-entry check | Live's sliders, through the same vote as its later trades, at every Max Cartridge Size. | `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._first_buy_read` |
| A Scrumming bot of a Back Test | The Back Test's sliders, read at Start Run, under the bot's own weights where its record holds any. | `src/simulator/back_test.py, in run_weights`; `src/simulator/user_back_test.py, in each_seat` |
| A Portfolio Battery walk | The Portfolio Battery's sliders, read when the walk starts. | `src/simulator/portfolio_battery.py, in run_symbol` |
| A Validation run | The TA Weights Live recorded for the bot, seated from the YTD snapshot at each candle. | `src/simulator/clone/venue.py, in seat_value`; `src/simulator/ytd_snapshot.py, in weights_of` |
| A Paper run | Paper's sliders, read before each vote. | `src/paper/paper_run.py, in PaperRunner.take_weights` |
| An Extractor | The opening values. | `src/trading/extractor_bot.py, in ExtractorBot.__init__` |
| A Market Inspector scan | The opening values. | `src/trading/ata_spm.py, in evaluate` |

A wizard bot with twelve zeros has no vote, so it makes no first buy. If it holds a position, a landing strip still sets its side.

Code: `src/gui/main_tabs/bot_wizard_surface.py, in with_new_bot_weights`

A phantom of a wizard bot started before that Save keeps twelve zeros until it stops.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.set_ta_weights`

[The first buy](../05-novel-concepts.md#the-first-buy) names what holds that buy and what clears it.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._first_buy_read`

The indicator formulae are on [the Indicators page](../07-indicators.md).

Code: `src/trading/ta_engine.py, in VotingEngine`

### Settings > Simulator, Paper and Live > Phantom Bots

![Settings, the Phantom Bots page.](p39-i0.png)

Each of the three sections holds its own Phantom Bots page with the same three rows. Each row sets where a new bot's wizard in that section opens its phantom choices.

Code: `src/gui/settings_dialog.py, in SettingsDialog._create_phantom_tab`; `src/gui/bot_wizard.py, in PhantomConfigPage`

| Row | What it does and what it reads | Code |
| --- | --- | --- |
| Enable Phantom Bots for Scrumming (on) | Opens the wizard's Enable Phantom Bots box. Reads `default_enable_phantoms`. | `src/gui/bot_wizard.py, in PhantomConfigPage` |
| Default Phantom Timeframes (1m to 1w, 1d) | Names the one timeframe the wizard ticks. Reads `default_phantom_timeframe`. | `src/gui/bot_wizard.py, in PhantomConfigPage._timeframe_refusal`; `src/trading/phantom_balance.py, in default_phantom_timeframes` |
| Lock duration (candles) (1 to 10, 2) | Opens the wizard's Candles to lock. Nothing creates a lock, so nothing uses this figure. Reads `default_lock_candle_count`. | `src/trading/phantom_balance.py, in TimeframeCoordinator` |

On Live's page each row reads its key from the settings file. On Paper's page and on the Simulator's page, the three keys sit inside `phantom_defaults` in that section's own file.

Code: `src/gui/settings_dialog.py, in SettingsDialog._phantom_rows`

| Page | Where Save keeps it | Which wizard opens on it | Code |
| --- | --- | --- | --- |
| Live's | The three keys in the settings file. | The Live tab's wizard, and the wizard of the Fleet menu. | `src/gui/main_window.py, in MainWindow._create_bot`; `src/gui/fleet_creation.py, in FleetCreationMixin._fleet_menu` |
| Paper's | `phantom_defaults`, in `paper_options.json` in Paper's own folder. | The Paper tab's wizard. | `src/paper/paper_options.py, in phantom_defaults`; `src/gui/paper/paper_bot_wizard_surface.py, in stored_defaults` |
| The Simulator's | `phantom_defaults`, in `sim_options.json` in the Simulator's own folder. | The Sim tab's wizard. | `src/simulator/sim_options.py, in phantom_defaults`; `src/gui/simulator/sim_bot_wizard_surface.py, in stored_defaults` |

The first time Paper's set is read, by this window or by Paper's wizard, it takes Live's three values at that moment and keeps them in Paper's own file. After that it reads only its own file, so a change on Live's page leaves it as it is. The Simulator's set does the same.

Code: `src/paper/paper_options.py, in phantom_defaults`; `src/simulator/sim_options.py, in phantom_defaults`

A Validation run makes no new bot, so it reads no Phantom Bots page. Each bot runs on the phantom values that Live recorded for it, each from the moment it took effect. The Simulator's page says this above its rows.

Code: `src/simulator/run_process.py, in copy_seats`; `src/simulator/clone/venue.py, in seat_phantoms`; `src/gui/main_tabs/settings_dialog_surface.py, in PHANTOM_SET_NOTES`

A timeframe at or below the bot's own stays clear in the wizard. So does a timeframe the venue lacks. Its box says why.

Code: `src/gui/bot_wizard.py, in PhantomConfigPage._timeframe_refusal`

With Enable on and no box ticked, the bot runs one phantom on the next timeframe the venue offers. Where the venue offers none higher, it runs none.

Code: `src/trading/phantom_balance.py, in default_phantom_timeframes`

### Settings > Theme

![Settings, the Theme page.](p40-i0.png)

The figure shows a Font Settings group the page does not draw. It also shows #00ffcc in Accent Color.

Code: `src/gui/settings_dialog.py, in SettingsDialog._create_theme_tab`

The drawn Accent Color box opens empty, and shows #00ffcc only as grey hint text.

Code: `src/gui/settings_dialog.py, in SettingsDialog._create_theme_tab`; `src/gui/main_tabs/settings_dialog_surface.py, in CONTROL_SPECS`

| Row | What it does and what it reads | Code |
| --- | --- | --- |
| Visual Theme (five themes, Cyberpunk Dark) | Picks Cyberpunk Dark, Neon Light, Classic Terminal, Minimal Modern or Glass & Metal. Reads `theme`. | `src/gui/main_window.py, in MainWindow._switch_theme` |
| Accent Color (text, empty) | A hex colour of three or six digits replaces the accent on Qt parts and on the chart. Empty keeps the theme's own accent. Reads `accent_color`. | `src/gui/theme_engine.py, in accented` |

Save repaints the Qt window and the colours of each open React page, but only when the theme or the accent changed. A Save on any other page restyles nothing.

Code: `src/gui/main_window.py, in MainWindow._switch_theme`

The theme goes on each window rather than on the whole application. That keeps Save quick.

Code: `src/gui/theme_engine.py, in ThemeManager.apply_to_windows`

The dialogs, menus and mouse-over boxes a window opens take the theme from that window.

Code: `src/gui/theme_engine.py, in ThemeManager.apply_to_windows`

A window built later with no parent takes the theme before it is first drawn.

Code: `src/gui/theme_watch.py, in ThemeWatch.eventFilter`; `src/gui/theme_watch.py, in watch_windows`

The Theme menu writes the same setting.

Code: `src/gui/main_window.py, in MainWindow._switch_theme`; `src/gui/main_window.py, in MainWindow._remember_theme`

React pages keep the theme's own accent, whatever Accent Color holds.

Code: `src/gui/react_history_panel.py, in _palette`

Accent Color refuses other text. It also refuses a colour with less than 4.5 to 1 contrast against the theme's background. The log names each refusal.

Code: `src/gui/theme_engine.py, in accented`

#### The Simulator's tone, nigredo

On the Sim tab, Qt windows move each theme's seven background colours a quarter of the way to black.

Code: `src/gui/theme_engine.py, in nigredo`

The accent, the text, the borders and the chart colours stay the theme's own. So a Sim screen reads as the same theme, darker.

Code: `src/gui/theme_engine.py, in nigredo`

The React Sim page darkens its two page backgrounds and the design system's backgrounds by the same share. No control sets the tone.

Code: `src/gui/simulator/sim_react_trading_tab.py, in nigredo_design`

### Settings > Logging

![Settings, the Logging page.](p41-i0.png)

The window draws no Logging page. No row in Settings sets logging.

Code: `src/gui/settings_dialog.py, in SettingsDialog._setup_ui`; `src/gui/main_tabs/settings_dialog_surface.py, in TAB_TITLES`

### Settings > Sound

![Settings, the Sound page.](p42-i0.png)

Each box reaches the sound engine the moment you tick it, before Save. Save keeps the page.

Code: `src/gui/settings_dialog.py, in SettingsDialog._push_sound_config`

Cancel writes nothing. The engine holds your tick until the window next opens or the app restarts.

Code: `src/gui/settings_dialog.py, in SettingsDialog._load_current`; `src/gui/settings_dialog.py, in SettingsDialog._push_sound_config`

The clips play on Windows only. Each clip cuts off the one before, so a FOLD fill ends on the drip.

Code: `src/core/sound_engine.py, in SoundEngine.play`

The Market Inspector chime has no switch on this page.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._chime_for`

| Row | What it does and what it reads | Code |
| --- | --- | --- |
| Enable sound notifications (on) | The main switch. Off silences every clip on this page. Reads `enabled`. | `src/core/sound_engine.py, in SoundEngine.play` |
| Buy order fills (on) | Plays a rising tone on a buy fill. Reads `buy_sound`. | `src/gui/main_tabs/main_window_surface.py, in trade_filled_sounds` |
| Sell order fills (on) | Plays a bell tone on a sell fill. Reads `sell_sound`. | `src/gui/main_tabs/main_window_surface.py, in trade_filled_sounds` |
| Errors (on) | Plays an alert tone when Start or Restart fails, and when a hard circuit breaker trips and pauses a bot. Reads `error_sound`. | `src/gui/main_window.py, in MainWindow._on_bot_command`; `src/gui/main_window.py, in MainWindow._finish_start`; `src/trading/scrumming/circuit_breakers.py, in CircuitBreakerMixin._send_hold_alert`; `src/core/notifications.py, in NotificationManager._send_sound` |
| Bot state changes (on) | Plays a click when one bot's Start, Pause, Stop, Restart or Delete works. Reads `bot_state_sound`. | `src/gui/main_window.py, in MainWindow._on_bot_command`; `src/gui/main_window.py, in MainWindow._finish_start` |
| Scrum/Fold Fire (on) | Plays a rifle shot on a SCRUM, FOLD or DIST fill, and on a Manual Fire press the bot takes. Reads `fire_sound`. | `src/gui/main_tabs/main_window_surface.py, in trade_filled_sounds`; `src/gui/main_window.py, in MainWindow._on_bot_fire` |
| Tracking beeps (on) | Beeps once per two-second refresh, for the Scrumming bot of the active class closest to firing. Reads `track_sound`. | `src/gui/main_window.py, in MainWindow._dispatch_tracking_beep` |
| P/L increase (on) | Plays coins when a fill reports a profit above zero. Reads `profit_sound`. | `src/gui/main_tabs/main_window_surface.py, in trade_filled_sounds` |
| Accumulation (on) | Plays a water drip on a FOLD fill. Reads `drip_sound`. | `src/gui/main_tabs/main_window_surface.py, in trade_filled_sounds` |
| SFX Volume (0 to 100%, 70%) | Sets how loud every clip plays. A move reaches the engine at once, and the engine remakes each clip at that level. Reads `volume`. | `src/core/sound_engine.py, in SoundEngine.update_config` |
| Test Buy, Test Sell, Test Fire, Test Track, Test Profit, Test Drip | Each hands the engine the page's boxes, then plays its clip. The main box and that clip's own box still apply. | `src/gui/settings_dialog.py, in SettingsDialog._test_sound` |

The click also plays when a bot is built, when Apply changes a running bot, when a venue connection drops, on the first failed tick of a run of failed ticks, and on a Drawdown Warning. A Risk Warning plays nothing.

Code: `src/gui/main_window.py, in MainWindow._create_from_config`; `src/gui/main_window.py, in MainWindow._on_live_settings_changed`; `src/core/notifications.py, in NotificationManager._send_sound`; `src/core/notifications.py, in NotificationManager.DEFAULT_RULES`

Pause All and Stop All on the Live tab play nothing. On the Paper tab, each of them plays the click.

Code: `src/gui/main_window.py, in MainWindow._global_bot_cmd`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._global_bot_cmd`; `src/gui/paper/paper_react_trading_tab.py, in PaperTradingTabReact._global_bot_cmd`

The tracking beeps sound while that bot is in TRACK or FIRE, running or paused. SEARCH stays silent, and so does a bot the hard breaker holds.

Code: `src/gui/main_window.py, in MainWindow._dispatch_tracking_beep`; `src/gui/main_tabs/main_window_surface.py, in hottest_beep_phase`

The box's label says the beeps speed up as the bot closes on a fire. The rate stays the same in FIRE.

Code: `src/gui/settings_dialog.py, in SettingsDialog._create_sound_tab`; `src/gui/main_window.py, in MainWindow._dispatch_tracking_beep`

A fold, a Manual Fire or a manual tranche fire reports, as its profit, the growth it books on the Target. Only Fold Tranches below the position's venue VWAP grow the Target.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._apply_surplus_growth`; `src/trading/scrumming/sizing.py, in surplus_share_below_vwap`; `src/trading/scrumming_bot.py, in ScrummingBot._book_manual_tranche_fill`

A tranche's gain is its sale dollars less the cost to buy its units back, buy fee included. So a fill whose two trading fees eat the whole gain plays no coins.

Code: `src/trading/scrumming/sizing.py, in tranche_surplus_usd`; `src/trading/scrumming/sizing.py, in gain_after_fees_usd`

### Settings > SMS

![Settings, the SMS page.](p43-i0.png)

The figure shows Twilio API picked, with no Twilio rows and no Mail rows. The page opens on Email-to-SMS Gateway, and draws every row below for both providers.

Code: `src/gui/settings_dialog.py, in SettingsDialog._create_sms_tab`

Save hands the page to the message engine at once.

Code: `src/gui/main_window.py, in MainWindow._on_settings_changed`

A message goes only while the main box and that event's box are ticked. With Delivery on Immediate, a message inside a rate limit is dropped.

Code: `src/core/sms_engine.py, in SMSEngine.send`

Each kind of alert also waits between two messages of its own.

Code: `src/core/notifications.py, in NotificationManager.DEFAULT_RULES`

| Alert | Wait | Code |
| --- | --- | --- |
| A buy fill, or a sell fill | 10 seconds | `src/core/notifications.py, in FILL_COOLDOWN_S` |
| A bot start, stop or error | 60 seconds | `src/core/notifications.py, in AlertRule` |
| A hard circuit breaker pause | None | `src/core/notifications.py, in NotificationManager.DEFAULT_RULES` |
| A connection lost, or restored | 60 seconds | `src/core/notifications.py, in AlertRule` |
| A P/L threshold | One hour | `src/core/notifications.py, in NotificationManager.DEFAULT_RULES` |
| A Drawdown Warning, or a Risk Warning | None. Each breach of a risk rule sends one, when it starts | `src/core/notifications.py, in NotificationManager.DEFAULT_RULES`; `src/trading/risk_manager.py, in RiskManager.evaluate` |
| An API error, or a low balance | One hour | `src/core/notifications.py, in NotificationManager.DEFAULT_RULES`; `src/core/sms_engine.py, in HOURLY_WINDOW_S` |
| A TA consensus flip | Five minutes | `src/core/notifications.py, in NotificationManager.DEFAULT_RULES` |
| A spread detected | Two minutes | `src/core/notifications.py, in NotificationManager.DEFAULT_RULES` |
| A daily summary | One message a day | `src/core/notifications.py, in NotificationManager.check_daily_summary` |

So a venue that fails every call takes one of the hour's messages and leaves the rest.

Code: `src/core/sms_engine.py, in HOURLY_WINDOW_S`

| Row | What it does and what it reads | Code |
| --- | --- | --- |
| Enable SMS notifications (off) | The main switch. Off sends nothing. Reads `enabled`. | `src/core/sms_engine.py, in SMSEngine.send` |
| Provider (Email-to-SMS Gateway or Twilio API, Email-to-SMS Gateway) | Picks how messages go. Reads `provider`. | `src/core/sms_engine.py, in SMSEngine.send` |
| Phone Number (text, empty) | The number Twilio sends to, and the number Carrier builds the gateway address from. Reads `phone_number`. | `src/core/sms_engine.py, in SMSEngine._send_twilio` |
| Twilio Account SID (text, empty) | Your Twilio account. Reads `twilio_sid`. | `src/core/sms_engine.py, in SMSEngine._send_twilio` |
| Twilio Auth Token (hidden, empty) | Your Twilio token. Reads `twilio_auth_token`. | `src/core/sms_engine.py, in SMSEngine._send_twilio` |
| Twilio From Number (text, empty) | The Twilio number messages come from. Reads `twilio_from_number`. | `src/core/sms_engine.py, in SMSEngine._send_twilio` |
| Carrier (ten carriers, AT&T) | Fills Gateway Email from the Phone Number. Reads `carrier`. | `src/core/sms_engine.py, in gateway_address`; `src/gui/settings_dialog.py, in SettingsDialog._fill_gateway_email` |
| Gateway Email (text, empty) | The address the email route sends to. The route sends nothing while it is empty. Reads `gateway_email`. | `src/core/sms_engine.py, in SMSEngine._send_email_gateway` |
| SMTP Username (text, empty) | The email account that sends. The route sends nothing while it is empty. Reads `smtp_username`. | `src/core/sms_engine.py, in SMSEngine._send_email_gateway` |
| SMTP Password (hidden, empty) | That account's app password. Reads `smtp_password`. | `src/core/sms_engine.py, in SMSEngine._send_email_gateway` |
| Mail Server (text, smtp.gmail.com) | The outgoing mail server. Reads `smtp_server`. | `src/core/sms_engine.py, in SMSEngine._send_email_gateway` |
| Mail Port (1 to 65535, 587) | The outgoing mail port. Reads `smtp_port`. | `src/core/sms_engine.py, in SMSEngine._send_email_gateway` |
| Buy fills (on) | Sends a message when a buy fills. Reads `notify_buy_fills`. | `src/core/notifications.py, in NotificationManager._on_trade_filled` |
| Sell fills (on) | Sends a message when a sell fills. Reads `notify_sell_fills`. | `src/core/notifications.py, in NotificationManager._on_trade_filled` |
| Bot state changes (start/stop/error) (on) | Sends a message when a bot starts, when it stops, on the first failed tick of a run of failed ticks, and when a hard circuit breaker trips and pauses it. No risk rule pauses a bot. Reads `notify_bot_state_changes`. | `src/core/notifications.py, in NotificationManager._on_bot_state`; `src/trading/scrumming/circuit_breakers.py, in CircuitBreakerMixin._send_hold_alert` |
| API errors and failures (on) | Sends a message when a venue refuses a call with an answer, such as a rate limit or a rejected key. On a broker or on Robinhood, a call with no answer sends one too. Reads `notify_errors`. | `src/exchange/ccxt_connector.py, in note_venue_refusal`; `src/exchange/api_logger.py, in note_failed_call` |
| P/L threshold alerts (off) | Sends a message when realised profit passes a new multiple of P/L threshold. A Drawdown Warning sends one too. Reads `notify_pl_threshold`. | `src/core/notifications.py, in NotificationManager.check_pnl_milestone`; `src/core/notifications.py, in NotificationManager.send_risk_alerts` |
| P/L threshold ($1 to $100,000, $100) | Sets that multiple. Reads `pl_threshold_amount`. | `src/core/notifications.py, in NotificationManager._pnl_threshold` |
| Low balance warnings (off) | Sends a message when a bot's free cash cannot cover a buy, its first buy or a Manual Fire fold. Reads `notify_balance_warning`. | `src/core/notifications.py, in send_low_balance` |
| Exchange connection status (off) | Sends a message when a venue connection drops and when it returns. Reads `notify_connection_status`. | `src/exchange/ccxt_connector.py, in _alert_venue` |
| Daily summary (off) | Sends one message when a day ends, with that day's CYCLES TODAY and TRADES / FILLS PER DAY as the header shows them. Reads `notify_daily_summary`. | `src/core/notifications.py, in NotificationManager.check_daily_summary` |
| TA consensus flips (off) | Sends a message when a bot's TA vote turns from bullish to bearish, or from bearish to bullish. Reads `notify_consensus_flip`. | `src/core/notifications.py, in NotificationManager.note_consensus` |
| Spread detected (off) | Sends a message when a Market Inspector Refresh keeps an opposing pair, and when a venue book spread is past its asset class tolerance. Reads `notify_spread_detected`. | `src/trading/market_inspector.py, in MarketInspector.scan_universe`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._judged_book_spread` |
| Risk warnings (off) | Sends a message when a bot loss, concentration, correlated asset or rapid loss rule first goes over its limit. Reads `notify_risk_warning`. | `src/core/notifications.py, in NotificationManager.send_risk_alerts`; `src/core/sms_engine.py, in EVENT_SWITCHES` |
| Delivery (Immediate, or Batch every 1m, 5m, 15m, 1h, 4h, 1d or 1w; Immediate) | Immediate sends each message at once. A batch length holds the messages and sends one batch at the end of each interval of that length. Reads `delivery`. | `src/core/sms_engine.py, in SMSEngine.send`; `src/core/sms_engine.py, in DELIVERIES` |
| Max messages per hour (1 to 100, 20) | The most messages sent in one hour. Reads `max_messages_per_hour`. | `src/core/sms_engine.py, in SMSEngine.send` |
| Min time between messages (5 to 300 sec, 30) | The shortest wait between two messages. Reads `cooldown_seconds`. | `src/core/sms_engine.py, in SMSEngine.send` |

A batch interval ends on the UTC clock, as a candle of that length closes.

Code: `src/core/sms_engine.py, in SMSEngine._interval_end`; `src/exchange/fleet_clock.py, in next_boundary`

The batch lengths are the seven lengths the Charts tab's picker offers.

Code: `src/exchange/timeframes.py, in CHART_TIMEFRAMES`; `src/core/sms_engine.py, in BATCH_INTERVALS`

Max messages per hour counts a batch as one message. Min time between messages applies between two batches. A batch that either limit refuses waits whole for the next interval.

Code: `src/core/sms_engine.py, in SMSEngine._send_queue`; `src/core/sms_engine.py, in SMSEngine._retry_due`

With Twilio picked, a batch over 1,600 characters goes as several messages, each split between two notices. Twilio takes no longer message.

Code: `src/core/sms_engine.py, in TWILIO_BODY_LIMIT`; `src/core/sms_engine.py, in batch_messages`

A Save that sets Delivery back to Immediate sends what the batch holds at once. A Save that turns off Enable SMS notifications drops it, and the log names how many notices went.

Code: `src/core/sms_engine.py, in SMSEngine.update_config`

At the program's close, the batch goes at once, inside Max messages per hour.

Code: `main.py, in main`; `src/core/sms_engine.py, in SMSEngine.send_queued`

A Carrier pick fills Gateway Email from a ten-digit number, or eleven digits with a leading 1. So type the number first.

Code: `src/core/sms_engine.py, in gateway_address`; `src/gui/settings_dialog.py, in SettingsDialog._fill_gateway_email`

AT&T shows at the start, so it fills nothing on its own. To use AT&T, pick another carrier and come back, or type Gateway Email yourself.

Code: `src/gui/settings_dialog.py, in SettingsDialog._fill_gateway_email`

Other (Manual) leaves Gateway Email as it is.

Code: `src/gui/settings_dialog.py, in SettingsDialog._fill_gateway_email`

P/L threshold alerts send at most one message an hour. A multiple passed inside that hour never sends.

Code: `src/core/notifications.py, in NotificationManager.check_pnl_milestone`

### Settings > AI Monitor

![Settings, the AI Monitor page.](p44-i0.png)

The figure stops above the Connection Status group.

Code: `src/gui/settings_dialog.py, in SettingsDialog._create_ai_monitor_tab`

The monitor runs only with its Enable box ticked and an API key stored. Save rebuilds it at once.

Code: `src/trading/bot_container.py, in BotManager.configure_live_monitor`

A review sends the fleet total and the bot count. Its trade lines read zero, because nothing writes the monitor's journal.

Code: `src/trading/live_monitor.py, in LiveMonitor.analyze`

| Row | What it does and what it reads | Code |
| --- | --- | --- |
| Anthropic API Key (hidden, empty) | The key the monitor calls Claude with. Reads `api_key`. | `src/trading/live_monitor.py, in LiveMonitor._call` |
| Check interval (0.5 to 24 hours, 4) | Hours between two reviews. Reads `interval_hours`. | `src/trading/live_monitor.py, in LiveMonitor.should_check` |
| Connect phrase (text, empty) | The phrase the prompt carries. Empty uses the built-in phrase. Reads `connect_phrase`. | `src/trading/live_monitor.py, in LiveMonitor.__init__` |
| Confirm phrase (text, empty) | The reply must be this phrase alone to pass the handshake. Empty uses the built-in phrase. Reads `confirm_phrase`. | `src/trading/live_monitor.py, in LiveMonitor.handshake` |
| Enable AI Monitor feedback loop (off) | Turns the monitor on. Reads `enabled`. | `src/trading/bot_container.py, in BotManager.configure_live_monitor` |
| Auto-handshake on first analysis (on) | Stored as `auto_handshake`, and nothing reads it. The monitor always checks the handshake before its first review. | `src/trading/live_monitor.py, in LiveMonitor.analyze` |
| Log AI feedback to trade journal (on) | Writes nothing. Reads `log_feedback`. | `src/gui/main_window.py, in MainWindow._on_ai_feedback`; `src/trading/bot_container.py, in BotManager.check_live_monitor` |
| Status | Reads Not connected. Only Test Handshake writes it. | `src/gui/settings_dialog.py, in SettingsDialog._create_ai_monitor_tab`; `src/gui/settings_dialog.py, in SettingsDialog._test_ai_handshake` |
| Journal hash | Shows a dash. Nothing writes it. | `src/gui/settings_dialog.py, in SettingsDialog._create_ai_monitor_tab` |
| Checks completed | Shows 0. Nothing writes it. | `src/gui/settings_dialog.py, in SettingsDialog._create_ai_monitor_tab` |
| Test Handshake | Calls nothing. It checks that the key and both phrases are filled, then writes one line to Status. | `src/gui/settings_dialog.py, in SettingsDialog._test_ai_handshake` |

The handshake is the check that a reply carries the confirm phrase alone.

Code: `src/trading/live_monitor.py, in LiveMonitor.handshake`

The first review falls due at once, and each Save makes one due. A failed handshake, or a call that raises an error, is tried again every two seconds.

Code: `src/trading/live_monitor.py, in LiveMonitor.should_check`; `src/trading/live_monitor.py, in LiveMonitor.analyze`

An error reply with no text counts as a passing review.

Code: `src/trading/live_monitor.py, in LiveMonitor.analyze`

The monitor's answer reaches the window inside one more layer of the message than the window reads. So the window finds no text to write in the journal.

Code: `src/trading/bot_container.py, in BotManager.check_live_monitor`; `src/gui/main_window.py, in MainWindow._on_ai_feedback`

The status bar's AI label reads the settings, and shows READY. For the same reason, a passing review turns it to UNAUTH. A failed handshake leaves it on READY.

Code: `src/gui/main_window.py, in MainWindow._draw_ai_monitor_pill`; `src/gui/main_window.py, in MainWindow._on_ai_feedback`

The line Test Handshake writes says the settings are saved, though no Save has run.

Code: `src/gui/settings_dialog.py, in SettingsDialog._test_ai_handshake`
