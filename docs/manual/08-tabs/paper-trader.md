# Paper Trader Tab (To Be Built)

Now: the tab is built and named Paper on the bar. `src/gui/paper/paper_trading_tab.py, in PaperTradingTab` draws it in Qt, and `src/gui/paper/paper_react_trading_tab.py, in PaperTradingTabReact` draws it in React.

Real-time, API-fed trades against a fake budget. This is designed as the second tier of strategy validation within the platform.

Reference. The Paper tab is the third step of [the promotion pipeline](promotion-pipeline.md). That page states how Live, Paper and the Simulator share one body of trading logic and differ only in where the data comes from.

## What the step is

Real time is the step's defining property. The Simulator replays stored candles as fast as the machine allows. Paper takes the live feed at the speed the market delivers it.

The paper budget is fake and unbounded. Paper Spendable and Paper Locked each open at the sum of the fleet's Target Balances (`src/paper/fake_balance.py, in opening_ledger`). No fold is refused for cash, so Paper Spendable can read below zero. One limit holds: while the venue has not settled a sale's cash, a fold spends at most the cash less that unsettled amount (`src/paper/paper_run.py, in apply_fold`).

## Where the tab sits

The window asks the variant registry for the Qt class or the React class and inserts the tab. Paper sits second on the bar, after Sim: the bar reads Sim, Paper, Live, Charts, Inspector, Swarm, PoA, Quint, History, Status and Console (`src/gui/main_tabs/main_window_surface.py, in CANONICAL_TAB_ORDER`).

The tab's name and its bridge method are declared once. The main window reads both there, and the builder reads the name (`src/gui/paper/paper_trading_tab_surface.py, in HEADING`).

The Electron shell's bridge serves the tab's page model in one call that holds no host, so no venue is seated and the Get Started card shows (`src/core/desktop_bridge.py, in build_registry`).

The window opens no narrower than 1400 pixels, or the width the header strip's own slots need where that is wider, and no shorter than 900 pixels (`src/gui/main_window.py, in window_min_w_px`).

The builder catches every error. A build that raises writes one warning line, leaves the tab off the bar and leaves the window's Paper attribute unset. The header strip, the Inspector's push and the sector filter then read the tab as absent. The Sim tab differs: it seats a note in its slot that names the caught build (`src/gui/main_tabs/simulator_tab.py, in BuildFailureNote`).

`src/gui/main_tabs/paper_trader_tab.py, in PaperTraderTabMixin._build_paper_trader_tab`

```python
def _build_paper_trader_tab(self) -> None:
    """Insert the Paper tab at ``PAPER_BUILD_INDEX``."""
    try:
        from ..variant_surface import PAPER_TRADER, surface_class

        self._paper_trader_tab = surface_class(PAPER_TRADER)()
        self._main_tabs.insertTab(
            PAPER_BUILD_INDEX, self._paper_trader_tab, HEADING
        )
    except Exception as exc:  # noqa: BLE001 - a missing tab is not a crash
        logger.warning("Paper tab unavailable: %s", exc)
        self._paper_trader_tab = None
```

## Live's tab code under Paper names

Both builds of the Paper tab are Live's tab code, forked under Paper names. Where a Simulator fork changes only the feed, Paper copies that fork once more. The copies keep Live's layout, titles, sizes and design tokens.

### The Qt fork

The Qt tab is Live's tab body as a widget of its own, and the registry's Qt loader answers it (`src/gui/variant_surface.py, in _qt_paper_trader`).

| Paper module | Forked from |
|---|---|
| `src/gui/paper/paper_trading_tab.py` `PaperTradingTab` | `src/gui/main_tabs/trading_tab.py` `_build_trading_tab`, and the window's `add_exchange_tab` |
| `src/gui/paper/paper_exchange_tab.py` `PaperExchangeTab` | `src/gui/widgets/exchange_tab.py` `ExchangeTab` |
| `src/gui/paper/paper_bot_status_table.py` `PaperBotStatusTable` | `src/gui/widgets/bot_status_table.py` `BotStatusTable`, as a subclass |
| `src/gui/paper/paper_extractor_bot_table.py` `PaperExtractorBotTable` | `src/gui/widgets/extractor_bot_table.py` `ExtractorBotTable`, as a subclass |
| `src/gui/paper/paper_indicator_panel.py` `PaperIndicatorVotingPanel` | `src/gui/indicator_panel.py` |
| `src/gui/paper/paper_status_log.py` `PaperStatusLog` | `src/gui/widgets/status_log.py` `StatusLog` |
| `src/gui/paper/paper_bot_detail.py` `PaperBotDetailDialog` and its seven tab mixins | `src/gui/bot_live_settings.py` |
| `src/gui/paper/paper_exchange_choice.py` `PaperExchangeChoiceDialog` | `src/gui/simulator/sim_exchange_choice.py` `SimExchangeChoiceDialog` |
| `src/paper/fleet_source.py` `PaperFleetSource`, `PaperBot` | `src/simulator/fleet_source.py` `FleetSource`, `SimBot`, with one fleet and no run mode |
| `src/paper/paper_bot_manager.py` `PaperBotManager` | `src/simulator/sim_bot_manager.py` `SimBotManager` |

`src/gui/variant_surface.py, in _qt_paper_trader`

```python
def _qt_paper_trader() -> type:
    """Import and return the Qt Paper tab, ``PaperTradingTab``."""
    from .paper.paper_trading_tab import PaperTradingTab

    return PaperTradingTab
```

### The React fork

The React tab is Live's React host forked under the Paper Trader's name, and the registry's React loader answers it (`src/gui/variant_surface.py, in _react_paper_trader`). The Electron renderer's module list names the same seven page modules (`desktop/renderer/module_manifest.js, in ACERVATOR_MODULES`).

| Paper module | Forked from |
|---|---|
| `src/gui/web/paper_trading_tab.js` | `src/gui/web/trading_tab.js` |
| `src/gui/web/paper_exchange_tab.js` | `src/gui/web/exchange_tab.js` |
| `src/gui/web/paper_indicator_panel.js` | `src/gui/web/indicator_panel.js` |
| `src/gui/web/paper_status_log.js` | `src/gui/web/status_log.js` |
| `src/gui/web/paper_bot_status_table.js` | `src/gui/web/bot_status_table.js` |
| `src/gui/web/paper_extractor_bot_table.js` | `src/gui/web/extractor_bot_table.js` |
| `src/gui/web/paper_table_cells.js` | `src/gui/web/table_cells.js` |
| `src/gui/paper/paper_react_trading_tab.py` `PaperTradingTabReact` | `src/gui/react_trading_tab.py` `TradingTabReact` |
| `src/gui/paper/paper_trading_tab_surface.py` | `src/gui/main_tabs/trading_tab_surface.py`, the payload builder |
| `src/gui/paper/paper_exchange_tab_surface.py` | `src/gui/main_tabs/exchange_tab_surface.py`, the payload builder |
| `src/gui/paper/paper_react_bot_detail.py` `PaperBotDetailReactDialog` | `src/gui/react_bot_live_settings.py` |

`src/gui/variant_surface.py, in _react_paper_trader`

```python
def _react_paper_trader() -> type:
    """Import and return the React Paper tab, ``PaperTradingTabReact``."""
    from .paper.paper_react_trading_tab import PaperTradingTabReact

    return PaperTradingTabReact
```

### What the tab draws

Both builds draw Live's four splitters at Live's sizes. The exchange layer stack sits beside the Indicator Voting Panel on top, and the Trading Gate Activity sits beside the API Interaction Log below. Every module carries Live's title.

Each venue page holds Privacy Mode at the left of its header row, plain space where Live draws its news line, and the + New Bot button at the right. Below them sit the data-pool row at Live's height holding nothing, the Scrumming Bots and Extractor Bots tables, and the command bar of Start, Pause, Stop, Restart and Delete (`src/gui/paper/paper_exchange_tab.py, in PaperExchangeTab`). In the Qt build each table stays hidden until a row arrives.

The panel holds its title, the Bot selector and its privacy dot, the currency rate strip, both indicator tables, both confidence bar graphs, the timeframe-lock line and the staleness banner. It draws its header, bars, pillars and figures as [Live's panel](../06-trading-tab.md#the-indicator-voting-panel-on-this-tab) does, in both builds, and every bar takes its colour from the one gradient (`src/gui/paper/paper_indicator_panel.py, in PaperIndicatorVotingPanel`).

The panel draws no votes. For the selected bot it names why: no bot selected, the bot not running, a bot error, the reason the run refused the bot's last check, no price yet, or too few candles (`src/gui/paper/paper_trading_tab_surface.py, in ivp_feed`). A refused check also writes one Trading Gate Activity line each time the bot's reason changes (`src/paper/paper_run.py, in REFUSAL_LINE_FORMAT`).

The Timing row beside the title names the phase in the strategy's terms, as Live's does, and shows one bar filled to its printed percent. It reads the state the selected bot's newest Paper tick acted on (`src/gui/paper/paper_trading_tab_surface.py, in zone_state_for`). Its trade now words and its phase follow the ZONE count that tick carries, as the header and the solid Fire button do (`src/trading/zone_phase.py, in bot_count`).

The row redraws with the bot rows after each Paper tick, so the selected bot's Timing row follows the run with no press on a bot, in both builds (`src/gui/paper/paper_trading_tab.py, in PaperTradingTab._redraw_stats`, `src/gui/paper/paper_react_trading_tab.py, in PaperTradingTabReact._redraw_stats`).

The row measures from the bot's previous Paper trade. A Paper tick arms no Minimum Opposing Trade Distance and takes no late turn, so MOTD + BBEx turns green once the Scrumming Interval passes. A touch of the band, the forming candle's wick included, fires or holds as Live's touch does, and the row reads the band and the price its zone test read (`src/simulator/back_test.py, in tape_meter`).

The Bot: label draws at the header's 10 pixels (`src/gui/main_tabs/indicator_panel_surface.py, in BOT_LABEL_STYLE_SHEET`). The selector shows its words on one line at 10 pixels, or at 9 pixels where they need 9 to fit (`src/gui/widgets/header_parts.py, in WrappedComboBox._refit`).

The privacy dot, the Bot: label and the selector sit under the Market Sector square only while the square lies wholly over the header, as on Live's panel. Elsewhere Paper lays the header out as it does with no anchors.

`src/gui/main_tabs/indicator_panel_surface.py, in header_spans`

```python
    if not anchors or not square_over_header(width_px, anchors, lead_px):
```

### The corner and the Get Started card

The corner where Live puts its add button holds three buttons, each at Live's corner-button width: Add Exchange, Import Live Fleet and Start Paper Run (`src/gui/paper/paper_trading_tab_surface.py, in corner_buttons`). The Get Started card holds the same three at Live's card-button size. While a run is up, the third button in each seat reads Stop Paper Run.

`src/gui/paper/paper_trading_tab_surface.py, in CORNER_BUTTONS`

```python
CORNER_BUTTONS = (
    (IMPORT_LIVE_FLEET_ACTION, IMPORT_LIVE_FLEET_TEXT),
    (START_RUN_ACTION, START_RUN_TEXT),
)
```

### The React page's console line

The React host builds one payload per bridge method from state it owns: the tab payload, the Trading Gate Activity, the panel, and each seated venue's page and two tables (`src/gui/paper/paper_react_trading_tab.py, in PaperVenue`). Every ask the page makes is written to the console line the host reads, and the host answers it there. Nothing is sent anywhere else.

`src/gui/paper/paper_react_trading_tab.py, in ACTION_PREFIX`

```python
ACTION_PREFIX = "acervator-paper:"
```

### What the fork does not carry

The copies hold no live bot manager and no event bus. Every send the Live code makes is cut, not stubbed: the signal-contract emits, the event-bus emit behind the bot selector, the API-log listener on the process-wide log, the watchdog over the live bot manager, the TA snapshot store, the data-pool read behind the display price, and the demo readings the Live panel invents from a random walk. No Paper module imports a live bot, a bot manager, a credential loader or the ccxt library.

The window hands the tab the connectors it holds signed in. The tab reads a Robinhood or broker paper bot's prices through them and sends nothing through them (`src/gui/main_tabs/paper_trader_tab.py, in PaperTraderTabMixin._build_paper_trader_tab`).

The Simulator's run modes, way-in row, replay layer, Stone Tablet source, Portfolio Battery, retrieval and darkened colours are not carried.

Asked for a send by name, the fleet source raises a send refusal. A row's Fire button reaches it, and the refusal lands on the Trading Gate Activity (`src/gui/paper/paper_trading_tab.py, in PaperTradingTab._on_bot_fire`).

`src/paper/fleet_source.py, in PaperFleetSource.__getattr__`

```python
    def __getattr__(self, name: str):
        """Refuse every name outside ``READ_NAMES``."""
        raise SendRefused(
            f"PaperFleetSource answers {READ_NAMES} and cannot {name!r}. "
            "The Paper Trader receives and asks; it sends nothing."
        )
```

### The style sheets the page loads

The React page carries Live's two style sheets, and one function writes them into the page's head (`src/gui/react_history_panel.py, in page_html`).

`src/gui/paper/paper_react_trading_tab.py, in STYLE_ASSETS`

```python
STYLE_ASSETS: tuple[str, ...] = ("trading_tab.css", "exchange_tab.css")
```

## The paper fleet

### Import Live Fleet

Import Live Fleet copies the stored bots of one exchange out of the live fleet file into the paper fleet, in both builds (`src/gui/paper/paper_trading_tab.py, in PaperTradingTab._import_live_fleet`). A press reads which exchanges the live file names. With more than one it opens the chooser, with one it takes that one, and with none it writes one Trading Gate Activity line and moves nothing. A sealed live fleet file reads as holding no bot.

Each stored bot on the chosen exchange is copied whole, every key of the record, under its own bot id. The paper fleet file is written, the venue seats, and the two tables draw one row per imported bot. One line names the count, the file and the exchange (`src/gui/paper/paper_trading_tab_surface.py, in IMPORTED_FORMAT`). The live fleet file is only read, never written.

`src/paper/fleet_source.py, in PaperFleetSource.import_live_fleet`

```python
    def import_live_fleet(self, exchange_id: str) -> list[PaperBot]:
```

### The paper fleet file

The paper fleet file holds the paper records in the shape `bot_state.json` holds the live ones. The tab starts empty: the fleet source answers the records this file holds and nothing else, so with no paper fleet there is no venue, no row and no figure. At each launch the tab reads the file once and draws its rows from it. Every fleet change writes the file (`src/paper/fleet_source.py, in PaperFleetSource.save`).

`src/paper/paper_paths.py, in PAPER_FLEET_NAME`

```python
#: The paper fleet file under ``PAPER_ROOT``, in ``bot_state.json``'s shape.
PAPER_FLEET_NAME = "paper_fleet.json"
```

### The wires in the paper fleet file

Beside the bots, the paper fleet file carries the wire rows and the wire ledger rows under the two keys the live fleet file uses (`src/paper/fleet_source.py, in WIRES_KEY`). The Paper tab holds one fleet and no run mode, so both keys sit at the file's top level, where the Simulator nests them inside a mode's entry.

The fleet source builds a run's wire manager from those rows and takes the manager back for the next save, so a paper wire survives a restart as a live one does (`src/paper/fleet_source.py, in PaperFleetSource.hold_wire_manager`). When a run ends, the host takes the run's manager back and saves the file, so what a wire carried during the run is on disk before the tab closes.

A file that carries neither key reads as a fleet with no wire. Deleting a paper bot drops its ledger row and every wire row naming it, as the live state file drops a removed bot's, so no route points at a bot the fleet does not hold (`src/paper/fleet_source.py, in PaperFleetSource.remove`).

`src/paper/fleet_source.py, in PaperFleetSource.save`

```python
        payload = {
            "saved_at": time.time(),
            "saved_at_human": datetime.now().strftime(SAVED_AT_HUMAN_FORMAT),
            "bot_count": len(self._records),
            "bots": dict(self._records),
            WIRES_KEY: [dict(one) for one in self._wires],
            WIRE_LEDGERS_KEY: [dict(one) for one in self._wire_ledgers],
        }
```

### A loaded bot reads IDLE

Import Live Fleet writes each copied record's state idle, whatever the live file saved. The paper fleet file's records read idle when the fleet source loads them. That is the live restore's own rule, and the Simulator's.

The Scrumming Bots table holds no Bot ID column. A row's state is the Symbol cell's colour and that cell's tooltip's State: line. The Extractor Bots table keeps its own Bot ID column.

The command bar moves a record's state through the paper bot manager. Start writes running and Live's RUNNING line. Pause writes paused, Stop writes stopped and Restart writes running. Delete opens Live's Delete box. With SHIFT held, Pause pauses every running paper bot, and Start, Stop and Restart act on every paper bot, on every exchange and class. Each button's mouse-over says so. Detail opens the seven Bot Settings tabs over the record.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab._on_bot_command`; `src/trading/container/config.py, in PAPER_FLEET_STATES`; `src/gui/main_tabs/exchange_tab_surface.py, in PAPER_COMMAND_TOOLTIPS`

`src/paper/fleet_source.py, in loaded_idle`

```python
def loaded_idle(record: dict) -> dict:
    """``record`` with its ``state_when_saved`` written ``BotState.IDLE``, as
    ``restore_bots_from_state`` recreates every persisted bot in IDLE until
    the operator starts it; a loaded bot never reads ``running`` with no run."""
    record["state_when_saved"] = BotState.IDLE.value
    return record
```

### A paper bot's settings reach its record

The Bot Settings window draws every field a live bot's window draws. Apply Changes writes each pending field into the bot's own record, and the paper fleet file keeps it (`src/paper/fleet_source.py, in PaperFleetSource.set_config_field`). A variant is made either way: by changing an imported bot's settings, or with the Bot Creation Wizard on a pair no live bot trades.

The write takes every field the bot config declares, plus three the record holds outside it: the phantom switch, its timeframes and the lock count. Any other name is refused. A window holding no writer refuses every change, and says so on the line it uses for an applied change (`src/gui/paper/paper_bot_live_settings_surface.py, in CHANGE_APPLIED_FORMAT`).

`src/paper/fleet_source.py, in RECORD_FIELDS`

```python
RECORD_FIELDS = {
    "enable_phantoms": "phantoms_enabled",
    "phantom_timeframes": "phantom_timeframes",
    "lock_candle_count": "lock_candle_count",
}
```

### A stored figure no box can hold draws a dash

The Bot Settings tab and the creation wizard read every stored dollar figure through one admission before the box sees it (`src/trading/container/config.py, in as_box_figure`). It refuses six kinds: a stored flag, a text number, a not-a-number, an endless number, an integer too large for a decimal, and a finite figure outside the box's own span.

A refused figure leaves the box at the bottom of its span, drawing the dash the indicator panel draws for a cell it cannot read. The log names the field. The dash clears the first time the operator moves the box. It never reads as zero.

The Paper settings tab takes its two box readers from Live's own settings tab, so Target Balance and Hedge Balance draw what Live's boxes draw, and all six kinds build the tab (`src/gui/paper/paper_settings_tab.py, in PaperSettingsTabMixin`). The two Target-denomination rows read the same admission, so a target the box draws as a dash reaches neither row as money (`src/gui/paper/paper_settings_tab.py, in PaperSettingsTabMixin._refresh_target_denom_rows`).

The wizard's Trading Parameters page shows the stored default target through the same rule (`src/gui/paper/paper_bot_wizard.py, in PaperTradingParamsPage`). Finish stays dark while that dash is drawn, so no paper bot is built on a target nobody chose.

Apply writes nothing for a refused box. The view's field writer is the only write path, and only a control the operator moved reaches it (`src/paper/paper_bot_view.py, in PaperBotView.set_config_field`).

The React build reads the same figures. Its wizard loads Live's own wizard page, and its Bot Settings window loads Live's own settings page over a subclass of Live's settings model, so the page draws the dash inside the box as Qt draws it (`src/gui/paper/paper_live_settings_tab_surface.py, in PaperLiveSettingsTabModel`).

### The Bot Creation Wizard

A press on a venue page's + New Bot button opens the Paper Trader's Bot Creation Wizard, in both builds (`src/gui/paper/paper_trading_tab.py, in PaperTradingTab._create_bot`). The Qt tab opens it at once. The React tab opens it one turn later, because a web view opened inside another page's console callback never finishes loading (`src/gui/paper/paper_react_trading_tab.py, in PaperTradingTabReact._create_bot`).

One registry line names both loaders. The Qt loader answers a five-page window. The React loader answers the dialog that draws those pages from Live's own wizard page, under its own bridge method (`src/gui/paper/paper_react_bot_wizard.py, in PaperBotWizardReactDialog`).

The wizard lists the seated venues, and the asset page offers each venue's own product list, read from that venue and ordered by name (`src/gui/paper/paper_bot_wizard_surface.py, in venue_markets`). A product carries a last price where its venue answers one, and no volume or volatility. Each row shows that price in the currency the pair prices in: two decimal places at one unit or more, else up to eight with the trailing zeros cut. A row the venue priced at nothing shows no price (`src/gui/paper/paper_bot_wizard_surface.py, in price_label`).

`src/gui/variant_surface.py, in register`

```python
register(PAPER_BOT_WIZARD, _qt_paper_bot_wizard, _react_paper_bot_wizard)
```

### The record a wizard bot gets

Finish hands one settings map to the paper fleet source. The record it builds takes the stored shape of a live record, its state idle, and its own mark naming the wizard as its source rather than a copy. Every reader of that mark answers for a made bot as for a copied one, and the command bar starts and stops it the same way. A made bot is a way into the paper fleet of its own, beside Import Live Fleet.

`src/paper/fleet_source.py, in PaperFleetSource.create`

```python
    def create(self, config: dict) -> PaperBot:
        """Hold one record built from the bot wizard's config through
        ``wizard_record`` and answer its ``PaperBot``, its ``bot_id`` the first
        ``BOT_ID_LENGTH`` characters of a ``uuid4`` as a live bot draws its own.
        """
```

### Phantom and Hedge Balance figures in the paper wizard

The phantom page opens its tick box and its lock duration from the two declarations the Live wizard reads, and the paper host types neither figure (`src/gui/paper/paper_bot_wizard.py, in PaperPhantomConfigPage`). With nothing stored, the box opens ticked and the lock at 2. A figure set in Settings wins, and a paper bot's own saved record wins over that.

The record keeps the wizard's Candles-to-lock figure beside the two phantom keys, clamped at 1, the clamp the live bot's constructor applies (`src/paper/fleet_source.py, in wizard_record`). The bot view builds the bot's lock from that key, and the Phantom Bots tab's Candles-to-lock box reads it. A record holding no such key leaves the box on the declared 2.

The Hedge Balance box opens on the bot's own declaration, $200, the one the Live, Simulator and Electron wizards read (`src/trading/container/config.py, in BotConfig`). The despawn box reads the one whole-days rule, which the Paper Fold Tranches panel reads through the parts it shares with Live (`src/trading/container/config.py, in whole_despawn_days`).

`src/paper/fleet_source.py, in wizard_record`

```python
    lock_candles = collected.get("lock_candle_count") if scrumming else None
    if isinstance(lock_candles, (int, float)) and not isinstance(lock_candles, bool):
        record["lock_candle_count"] = max(1, int(lock_candles))
```

## Push to Paper

The Market Inspector draws a Push to Paper button beside Push to Sim, on an open Opposing Trades entry and in the topology preview. One press spawns one paper scrumming bot per market the candidate names and registers the wires between them (`src/gui/paper/paper_trading_tab.py, in PaperTradingTab.push_to_paper`).

### The venue and timeframe a pushed bot takes

Paper has no run mode, and a push adds none. A pushed bot is held idle, as a wizard bot is held, and Start Paper Run works it against the venue's own data. Paper reads the venue live, so a push needs no Stone Tablet. A candidate carries the venue of the Market Inspector's Refresh scan, and every pushed bot takes that venue (`src/trading/ata_spm.py, in candidate_venue`). A candidate naming no venue is refused whole, and no venue is read (`src/paper/fleet_source.py, in PUSH_NO_VENUE_TEXT`). A pushed bot takes the timeframe the bot config declares as its own default (`src/paper/fleet_source.py, in PUSHED_TIMEFRAME_DEFAULT`).

A pushed market keeps the quote its symbol names. A symbol naming no pair spawns nothing, and one market named twice spawns one bot.

`src/paper/fleet_source.py, in PaperFleetSource.push_candidate`

```python
def push_candidate(
    self,
    candidate: Any,
    exchange_id: str = "",
    ta_timeframe: str = "",
) -> dict:
```

### The Target Balance a pushed bot takes

A proposal that names no dollar figure, or names zero, takes the 200 the Bot Wizard offers, read off the bot config. Every other unusable figure refuses the whole push rather than hold a bot that cannot trade: a flag in place of a dollar amount, an infinity, a not-a-number, a negative figure, and any value that reads as no number (`src/trading/container/config.py, in pushed_target_usd`). Push to Paper and Push to Sim read this one rule.

### The wires a push carries

Each wire is registered on the fleet's own paper wire manager between the bot ids the push created. The fleet holds the rows, so the next save carries them in the paper fleet file.

A wire that cannot travel refuses the whole push, and the push spawns nothing and registers nothing. Five gaps do it: a wire end naming no market, both ends naming the one market, an end naming a market the push did not create, one pair named twice, and a rate outside the range a wire takes (`src/paper/fleet_source.py, in undeliverable_wires`). A wire row the push cannot read counts as naming no market. A pair holds one rate, so the count the push reports is the count the fleet holds.

A pushed bot is a paper record and nothing else. It reaches the paper fleet file alone: no live bot is created, no order is placed, and the live engine and the live logs see nothing of it. A pushed wire is registered on the paper wire manager and never on the live one.

`src/paper/fleet_source.py, in register_pushed_wires`

```python
def register_pushed_wires(manager: Any, wires: Any, bot_ids: Any) -> list:
```

### The lines a push writes

A push that lands writes one line naming the bots it spawned, and one line naming the wires when the candidate carried any. A refusal writes its own line and nothing else moves. No line names a run mode. A press that reaches no Paper tab is refused by the window, which names the missing tab and spawns nothing.

`src/gui/paper/paper_trading_tab_surface.py, in PUSH_NO_PAPER_TAB_TEXT`

```python
PUSH_NO_PAPER_TAB_TEXT = (
    "Push to Paper refused: the Paper tab did not build, so no paper bot was "
    "spawned."
)
```

## The exchange adapter

The tab holds one paper exchange adapter, its only data path (`src/paper/paper_exchange.py, in PaperExchange`). Each read names the paper bot's own venue and goes to that venue. The adapter answers no write.

The venue layer gives each venue one reader of its public market (`src/exchange/public_market.py, in public_market`). Coinbase reads its Advanced Trade public market endpoints, which carry no key and no signature. Each other ccxt venue reads through a ccxt instance of its own id that holds no key. Robinhood and each broker read through the connector the window holds signed in for that venue. With none signed in, the read is refused and names that. A venue no reader serves refuses every read, and no other venue answers for it.

### What the adapter answers

The product read keeps the products the venue trades. On Coinbase that is online, with trading not disabled, by the rule the Market Inspector states (`src/exchange/market_inspector_fetcher.py, in _product_trades`). On a ccxt venue it is each spot market the venue still lists. The prices read asks each venue once for its named markets: Coinbase's product list, a ccxt venue's read of many tickers, or one ticker read per market through a connector.

The ticker read answers the last trade's price, with the book's best bid and best ask from the same answer. The last price is empty when the venue answers no trade (`src/paper/paper_exchange.py, in PaperExchange.ticker`).

On Coinbase the candle read takes the nine granularity names Live's own record holds, 4h among them, at most 350 bars a call (`src/exchange/timeframes.py, in VENUE_CANDLE_WORDS`). A name outside the nine is sent as spelled, so the venue's own 400 answers it and lands on the pane as an error block.

On a ccxt venue the candle read takes the candle sizes ccxt declares for the venue id, at most the bars ccxt declares one read returns. A larger ask is read in pages, newest page first. Every candle read answers time, open, high, low, close and volume rows, oldest first.

A venue that publishes no candle read is asked for none. The bot's check is refused with that reason, and no other venue's candle stands in. A Robinhood paper bot reads the candles of Robinhood's minute record through the signed-in connector, as [Robinhood's candles](../06-trading-tab.md#robinhoods-candles) sets out (`src/exchange/robinhood_connector.py, in RobinhoodCryptoConnector.get_ohlcv`).

`src/paper/paper_exchange.py, in READ_NAMES`

```python
READ_NAMES = (
    "set_connector_source",
    "publishes_candles",
    "products",
    "prices",
    "ticker",
    "candles",
    "calls",
)
```

### The weekly rollup

Where a venue lists no weekly candle size, as Coinbase does, a 1w ask reads daily bars in pages of at most its candle cap, newest page first, until seven days per week asked are held. It rolls them through the one rollup every derived Stone Tablet timeframe reads. Each timestamp moves back by the Monday offset before the rollup and forward after it, the shift the Market Inspector's weekly rollup makes, so every weekly bucket starts on Monday 00:00 UTC (`src/exchange/market_inspector_fetcher.py, in weekly_from_daily`). A 100-bar weekly window on Coinbase needs 700 daily bars, two calls.

`src/paper/paper_exchange.py, in weekly_rows`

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

### Cached and paced as Live

The adapter holds each ticker answer and each candle window in the two slot types Live's market data pool holds, one slot per venue and market. A ticker asked again within 5 seconds is served from its slot with no call and no block (`src/exchange/data_pool.py, in TICKER_TTL_SECONDS`). A candle window is served from its slot until the next candle of its timeframe opens, while the slot holds enough rows, as Live's is (`src/exchange/data_pool.py, in CacheEntry.can_serve`).

Each venue's calls wait that venue's own pace after its call before. Coinbase waits 0.1 seconds, the interval the Market Inspector's public route keeps (`src/exchange/market_inspector_fetcher.py, in PUBLIC_MIN_INTERVAL_S`). A ccxt venue waits the request interval ccxt declares for its id. One lock per venue holds that venue's calls in order, so two threads asking at once are spaced. A 429 is recorded as a warning block, waited out for the venue's Retry-After seconds where the answer carries them and one interval otherwise, and asked once more (`src/paper/paper_exchange.py, in PaperExchange._call`).

`src/paper/paper_exchange.py, in PaperExchange._wait`

```python
    def _wait(self, venue: str, interval_s: float) -> None:
        """Sleep until ``interval_s`` has passed since ``venue``'s last call."""
        gap = interval_s - (time.monotonic() - self._last_call_mono.get(venue, 0.0))
        if gap > 0:
            time.sleep(gap)
```

### Every read is a block on the API Interaction Log

The adapter records one entry per venue call on the tab's own API log, never on the process-wide log Live's connector records on (`src/paper/paper_exchange.py, in PaperExchange._record`). A read through a signed-in connector is also recorded by that connector, on the log the Live tab's pane draws. The entry carries Live's fields: the exchange, which is the bot's own venue, the action, the reason, the venue path, the params, the result, the response time, the level and the data usage. The action is FETCH_MARKETS, FETCH_TICKERS, FETCH_TICKER or FETCH_OHLCV, the words Live's connector records. Each entry's reason names what the read feeds and why it is asked now.

Each host carries one signal and one receiver beside its API writer, the crossing the main window carries for Live. An entry recorded on a worker thread lands in the writer on the GUI thread through Qt's queued connection and draws as Live's block.

`src/gui/paper/paper_trading_tab.py, in PaperTradingTab._cross_api_event`

```python
    def _cross_api_event(self, entry: dict) -> None:
        """The ``api_log()`` listener: emit ``apiEntryLogged``, which Qt queues
        onto the GUI thread for ``_on_api_event`` from any other thread."""
        self.apiEntryLogged.emit(entry)
```

### Import Live Fleet reads the venue once

After Import Live Fleet copies the records, each host starts one worker thread that reads the imported venue: one product read, then one ticker read per imported record (`src/paper/paper_exchange.py, in read_fleet`). Each read lands on the pane as it completes, and the GUI thread never waits on one. A push to Paper reads the venue the same way for the pushed markets.

When the reads end, one line lands on the Trading Gate Activity. It names how many products the venue trades, how many of the fleet's products are among them, how many tickers answered and how many calls it took. A fleet product the venue does not trade is named on the line, and a product list the venue did not answer is said so (`src/gui/paper/paper_trading_tab_surface.py, in feed_line`).

`src/gui/paper/paper_trading_tab_surface.py, in FEED_LINE_FORMAT`

```python
FEED_LINE_FORMAT = (
    "Feed: {products} product(s) trade on {exchange}; {traded} of {records} fleet "
    "product(s) among them; {answered} of {records} ticker(s) answered in {calls} call(s)."
)
FEED_NO_PRODUCTS_FORMAT = (
    "Feed: {exchange} answered no product list; {answered} of {records} ticker(s) "
    "answered in {calls} call(s)."
)
FEED_UNTRADED_FORMAT = " Not traded: {symbols}."
FEED_THREAD_NAME = "paper-feed-import"
```

### Every write name is refused

The adapter raises a send refusal for every public name outside its read names, before any attribute is read, and for any name the class does not define. Order placement, cancellation and every other write have no spelling on it. A method added to the class without its name in the read names is refused too (`src/paper/paper_exchange.py, in PaperExchange.__getattribute__`).

`src/paper/paper_exchange.py, in PaperExchange.__getattribute__`

```python
    def __getattribute__(self, name: str):
        """Answer a private name or one of ``READ_NAMES``; refuse the rest."""
        if not name.startswith("_") and name not in READ_NAMES:
            raise SendRefused(REFUSED_FORMAT.format(read_names=READ_NAMES, name=name))
        return object.__getattribute__(self, name)
```

## The paper run

### Start Paper Run and Stop Paper Run

Start Paper Run opens a run over the held fleet and starts one runner on its own worker thread (`src/gui/paper/paper_trading_tab.py, in PaperTradingTab._start_paper_run`). It writes the started line and turns the run button to Stop Paper Run, at the corner and on the Get Started card. A fleet holding no record writes one line and starts nothing.

While the run is up, a press on the same seat writes the stopping line and sets the event the runner reads. The loop ends at the tick reached. The host then holds the final figures, saves the run's wires to the paper fleet file, writes the ended line and turns the button back to Start Paper Run (`src/gui/paper/paper_trading_tab.py, in PaperTradingTab._take_paper_run`). The balances, the ledger and the trades stay readable after the end. The Qt host relabels its run buttons, and the React host redraws the page with the run marked up.

The command bar moves one record's state, and the runner reads that state each pass. Start Paper Run starts the runner whatever the records read, so a bot started on the bar during a run is checked from the next pass.

`src/gui/paper/paper_trading_tab_surface.py, in run_buttons`

```python
def run_buttons(running: bool = False) -> tuple:
    """``CORNER_BUTTONS`` with the second seat reading ``STOP_RUN_BUTTON``
    while ``running``."""
    if not running:
        return CORNER_BUTTONS
    return (CORNER_BUTTONS[0], STOP_RUN_BUTTON)
```

### Who runs a paper bot

One worker thread runs each started run (`src/paper/paper_run.py, in PaperRunner`). Its loop checks the fleet once per 5-second block on the UTC clock, as each Live bot checks, and then waits for the next block. It reads the stop event before each pass.

Each pass reads every held record's state from a map the host rebuilds on the GUI thread. A record whose state reads running is checked. A paused, stopped or idle record is skipped, and the pass after the command bar moves it picks it up.

A running bot runs its full check at its first check, at each new candle of its Read Rate, and at each block while the price sits in its band zone. Only the full check reads the ticker and the candles, each from the bot's own venue. One prices read per venue in each block prices every running bot on that venue that runs no full check (`src/paper/paper_run.py, in PaperRunner.advance`).

A bot's Read Rate is the refresh size its venue serves for its TA timeframe, read when its record loads (`src/paper/fleet_source.py, in paper_bot_from_record`). Every read runs on the runner's thread, never on the GUI thread.

`src/paper/paper_run.py, in PaperRunner.advance`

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

### What a check evaluates

A check builds the same gate context a live bot builds and evaluates the shipped scrum and fold chains on it. The paper side adds no gate and changes none (`src/paper/paper_run.py, in tick`).

The context prices the position at the ticker's last trade, as Live's check does. That price sets the last price, the Target Delta against the balance's grown target, and the position value. The candle window drives the band position, every indicator and the trend reading (`src/paper/paper_run.py, in paper_tape_context`). The Simulator prices a position at the newest bar's close, the only price a Stone Tablet carries.

The higher-timeframe bias is empty, so the two defer flags block nothing. Each check first runs the growth-cycle test over the bar's band position, so the growth cycle and the gates read the same bar. A cycle opened on the lower side zeroes its consumed cap when the band position reaches 0.75, and one opened on the upper side when it reaches 0.25 (`src/simulator/back_test.py, in reset_growth_cycle`).

`src/paper/paper_run.py, in paper_tape_context`

```python
    last = float(ticker_last)
    ...
    position_usd = balance.value_usd(last)
    delta = target_delta_usd(position_usd, target_usd)
```

### The fill price and the fee

A scrum fills at the tick's best bid and a fold at its best ask, both from the one ticker read of that check, moved onto the market's price step. Neither fills at the last price, and a fold reads which Fold Tranches it reaches at the last price (`src/paper/paper_run.py, in tick`).

The fee is the record's trading fee where set, else 0.6 percent, Coinbase Advanced Trade's taker fee at its default tier, on every venue (`src/paper/paper_run.py, in taker_fee_pct`). Each fill carries the bid, the ask and the last price of its read, the inputs its size came from, and the bot's target after the fill, so the paper log can replay it through the same functions. Each fill is stamped with the clock's time at its check.

### A scrum

A scrum sizes its sale through one sizing rule: the market's own recorded size step and minimum where the venue published them, else the unit rule cited for its class and the bot's own venue, fractional on Coinbase (`src/trading/scrumming/sizing.py, in sized_order`). Each full check reads that rule for the bot's venue. A bot whose market holds no recorded size rule, on a venue with no cited rule, opens no balance and names the reason on its screen (`src/paper/paper_run.py, in refusal_for`).

The sale takes units from the highest-priced lot first. Each wire takes its share of the sale's Profit, and the scrum's cash gains the proceeds net of the fee and of those shares. The sale then queues one Fold Tranche per lot it sold from, carrying that lot's share of the proceeds (`src/paper/paper_run.py, in apply_scrum`).

### A fold

A fold buys the Target Delta times the Position Ceiling taper, as Live's calibrating fold buys (`src/paper/paper_run.py, in apply_fold`). The taper is one while the bot's ceiling is off, else the size taper of the position's ratio to its ceiling (`src/paper/paper_run.py, in fold_taper`). The cash pays the spend plus the fee, and a fold whose units fall under the venue's position minimum is refused.

The fold pays each Fold Tranche its price reaches, read at the tick's last price. The Surplus of those Fold Tranches is their dollars less what the fold's units cost at the fill with the buy fee, the one rule Live, Paper and the Simulator read (`src/trading/scrumming/sizing.py, in tranche_surplus_usd`).

The Surplus grows the target through the Simulator's own growth step, imported and not forked (`src/simulator/back_test.py, in grow_target`). The step first sends the share that Standing Tranches hold to Standing Profits, then keeps only the share that the Fold Tranches below the position's VWAP pay, as [Growth below the venue VWAP](../05-novel-concepts.md#growth-below-the-venue-vwap) states. Paper's VWAP opens at the opening fill, and a Paper buy moves it and a Paper sale keeps it. The step holds the Surplus to what the cycle cap leaves, adds the applied figure to the target and to the cycle's consumed cap, keeps the rest for a later fold, and records the step on the target path. The cap is the bot's growth percent of the target per cycle. A record with profit folding off grows nothing.

`src/paper/paper_run.py, in apply_fold`

```python
    realized = (
        tranche_surplus_usd(eligible_usd, units, float(price), fee_pct) if plan else 0.0
    )
    if plan:
        grow_target(bot, balance, realized, int(candle_ts_ms))
```

### Who holds the money

Each paper bot's balance is a fork of the Simulator's position. It holds the units and the lots they sit in, the cash, the Fold Tranches in Live's dict shape, the target and the growth-cycle figures, and the trade counters a live bot carries (`src/paper/fake_balance.py, in FakeBalance`). The balances live in memory on the run.

A balance opens on the bot's first full check. It holds the units its Target Balance buys at the read's last price as one lot, sized by the one sizing rule, plus cash equal to the target, the bot's share of the unbounded budget (`src/paper/paper_run.py, in opening_balance`).

### What crosses to the GUI thread

Each host carries five queued signals in the Simulator's shape: one for each runner line, one for each fill, one for the run at the thread's end, one for the ledger's figures, and one for each bot's stats. The runner computes the ledger's figures on its thread after each pass that priced or worked a bot, and the host holds the last set. The strip reads that set, never the runner's balances (`src/gui/paper/paper_trading_tab.py, in PaperTradingTab.aggregate`).

`src/gui/paper/paper_trading_tab.py, in PaperTradingTab._start_paper_run`

```python
        self._runner = PaperRunner(
            run,
            self._exchange,
            self._read_states,
            on_trade=self.run_trade.emit,
            on_figures=self.run_figures.emit,
            on_finished=self.run_finished.emit,
            on_stats=self.bot_stats.emit,
            say=lambda line: self.run_line.emit(line, "info"),
            wires=self._fleet_source.wire_manager(),
        )
```

### The run writes the record

The runner hands the host one stats snapshot per bot at three moments: when the bot's balance opens, after each full check, and when the loop ends. The snapshot comes from the Simulator's own builder, so a paper row and a simulated row carry the same keys (`src/paper/paper_run.py, in PaperRunner.post_stats`).

The host writes each snapshot into the held record on the GUI thread and redraws the rows at most once per 2000 milliseconds, Live's dashboard interval (`src/gui/paper/paper_trading_tab_surface.py, in STATS_REDRAW_MS`). A snapshot for a record the fleet does not hold is dropped. The row reads the record, so one write moves its Current Position Value, Trades and Target, and the counter cards read the same records.

A snapshot marked running moves the record to running and redraws at once, with Live's RUNNING line and one line naming the units, the price and the target. One marked stopped moves it to stopped the same way, with one line naming the fills and the target's two figures (`src/gui/paper/paper_trading_tab.py, in PaperTradingTab._take_bot_stats`).

Detail's Fold Tranches tab draws the Fold Tranches the record carries, so a Bot Settings window opened during a run draws the run's open Fold Tranches. Live refreshes no open Bot Settings window on a timer, and Paper adds none: the window draws what the record held when it opened.

`src/gui/paper/paper_trading_tab.py, in PaperTradingTab._take_bot_stats`

```python
            self._fleet_source.write_stats(
                bot_id, snapshot.stats, snapshot.scrumming_state
            )
```

## The paper ledger

The fake balance is one figure for the whole fleet, not one figure per bot. Every press of Start Paper Run builds the ledger from the fleet it is handed, so both opening figures move on the next press, never inside a run. Five paper bots with a $200 target open Paper Spendable at $1000 and Paper Locked at $1000.

`src/paper/fake_balance.py, in opening_ledger`

```python
def opening_ledger(bots: Sequence[Any]) -> PaperLedger:
    """A ``PaperLedger`` opening Paper Spendable and Paper Locked at the fleet total.

    Every press of Start rebuilds it from ``bots``; adding or removing a paper
    bot moves both opening figures on the next press, never inside a run.
    """
    total = fleet_target_usd(bots)
    return PaperLedger(
        fleet_target_usd=total,
        opening_spendable_usd=total,
        opening_locked_usd=total,
    )
```

### The four figures

Paper Spendable is the cash the fleet holds, and Paper Locked is what its units are worth at the last price the feed answered. Each open balance replaces its own target's share of the opening with its cash for Spendable and its value for Locked, so a bot the runner has not opened counts its target (`src/paper/fake_balance.py, in PaperLedger.figures`).

After each bot's check, the Paper Trader removes the oldest Fold Tranches of its fleet while their Fold Tranche Budget is over Paper Spendable. Each removal writes one line on the paper log (`src/paper/paper_run.py, in PaperRunner.fit_fold_budget`). While Paper Spendable reads below zero, it removes none, and it writes FOLD TRANCHE BUDGET FIT HELD on the paper log once.

Paper Realized Profits sums each fold's Surplus over the Fold Tranches it paid. Paper Mature Profits is the profit on positions past 200 percent growth, the figure the live wing reads (`src/trading/smart_wire.py, in MATURE_GROWTH_PCT`).

The four figures live in memory on the run. No paper figure is written into the live fleet file, and the header strip shows them only while Paper is in front.

`src/paper/fake_balance.py, in FIGURE_LABELS`

```python
FIGURE_LABELS = (
    ("spendable_usd", SPENDABLE_LABEL),
    ("locked_usd", LOCKED_LABEL),
    ("realized_profit_usd", REALIZED_LABEL),
    ("mature_profit_usd", MATURE_LABEL),
)
```

## The header strip with Paper in front

The header strip stays on screen with Paper in front, because no tab hides it (`src/gui/main_tabs/main_window_surface.py, in ISOLATED_TABS`). While Paper is in front the strip reads the Paper Trader's figures: the four money columns from the paper ledger, the three tranche budgets from the held records' saved tranches, EXCHANGES from the seated venues, and the counter cards from the held records (`src/gui/main_tabs/main_window_surface.py, in header_strip_reads_paper`). With Sim in front it reads the Simulator's fleet, and on every other tab the live fleet. No paper figure appears on either.

The tab's aggregate is Live's arithmetic over the held records, with the ledger's four money figures laid over the four money keys (`src/paper/fleet_source.py, in strip_aggregate`). Before a run the four money keys read zero, so the four money columns read an em dash, as Live's read with no bot. The strip repaints when the window redraws, as [the header strip](../06-trading-tab.md#the-header-strip) states.

The six P/L windows draw a dash, because the paper fleet publishes no P/L by window, and their mouse-over says so (`src/gui/main_tabs/header_strip_surface.py, in pnl_notes`).

TOTAL A15 and TOTAL A14 divide Paper Spendable plus Paper Locked by the price a held record gives that coin, the rate the Paper Target columns divide by (`src/gui/paper/paper_bot_status_table_surface.py, in fleet_coin_rates`). The local total holds the Settings currency alone, because the paper fleet reads no portfolio scan, and a currency other than the dollar draws a dash (`src/gui/main_tabs/header_strip_surface.py, in local_rate`).

`src/paper/fleet_source.py, in LEDGER_TO_AGGREGATE`

```python
LEDGER_TO_AGGREGATE = (
    ("spendable_usd", "wallet_cash_usd"),
    ("locked_usd", "crypto_position_value_usd"),
    ("realized_profit_usd", "total_realized_exchange"),
    ("mature_profit_usd", "total_mature_exchange"),
)
```

With Paper in front, TRADE NOW, WAITING and OUTSIDE count the run's running Scrumming bots, each by the ZONE count its newest Paper tick carries, as Live's figures count. A bot's Fire button glows solid on the same count (`src/gui/paper/paper_trading_tab.py, in PaperTradingTab.aggregate`).

### BUYERS and SELLERS with Paper in front

With Paper in front, AMMO TOTAL, BUYERS and SELLERS read a dash in both builds. The strip reads no fleet rows from this tab, so neither side holds a bot (`src/gui/main_window.py, in MainWindow._fleet_rows`). The fleet source publishes the paper fleet's total and its two bot counts, and those three cells do not read them.

One call sums those three figures for every fleet source, so the Paper Trader's total, the Simulator's and Live's cannot be worked out differently (`src/trading/target_bands.py, in fleet_ammo`). A reading takes the grown target wherever a paper bot carries one, the target that bot's own Ammo cell is measured against. The fleet source's total is the sum of the paper bots' Ammo cells, and a paper bot with no target adds nothing to either figure.

`src/paper/fleet_source.py, in aggregate_stats`

```python
ammo_readings.append((position_value, bot.live_target_usd, bot.target_usd))
...
"total_target_delta_usd": ammo["total_target_delta_usd"],
"bots_scrum_territory": ammo["bots_scrum_territory"],
"bots_fold_territory": ammo["bots_fold_territory"],
```

## Wires between paper bots

A paper sale sends each wire its share of the sale's Profit, as a live sale does, in whole cents with the rest carried on the wire. Those dollars leave the source's cash for the target's. A paper fold sends no wire (`src/paper/paper_run.py, in route_sale_profit`).

The share raises the dollars of the target's queued Fold Tranches below its VWAP, and joins the target's cash. It lands by the rule a wire credit lands by on a live bot, so a Standing Tranche takes none. A share parks on the target's ledger when it finds no Fold Tranche below the VWAP. It also parks when it arrives before the target's balance opens on its first full check. A parked share leaves the source's cash at the sale. It lands when the target opens, or after the target's own scrum or fold, each time only on Fold Tranches below the VWAP (`src/paper/paper_wire.py, in PaperWireManager.land_parked_credits`). A share to a target that trades another wallet books nothing.

The wire manager owns the topology and one ledger per paper bot. A ledger carries the lifetime sent, the lifetime received, the source of each credit and the parked pool.

| Verb | What it does |
|---|---|
| `register_wire` | sets the source-to-target percentage, from 0 up to 100 |
| `unregister_wire` | drops one route |
| `attach_bot` | holds the fake balance of an open paper bot a share can reach |
| `release_bot` | gives that balance back when the run ends |
| `distribute_sale_profit` | moves each wire's share of one sale's Profit, in whole cents with the rest carried |
| `land_parked_credits` | spreads a parked pool over the Fold Tranches a balance holds |
| `export_wires`, `import_wires` | the routes the paper fleet file carries |
| `export_ledgers`, `import_ledgers` | the ledgers the paper fleet file carries |

A paper wire reaches paper money only. The manager delivers nothing to an id it holds no ledger for, so a wire pointed at a live bot or a simulated bot books no transfer and reports that the target has no ledger.

## The bot table

### Live's table with Paper's readings

The window's Scrumming Bots table is Live's table with three Paper readings over it: the row's own price, the Target-denomination cell over the fleet's own rates, and the sort lookups over those two (`src/gui/paper/paper_bot_status_table.py, in PaperBotStatusTable`). The page's table carries the same relationship to Live's page module.

It sorts on a heading press and draws its captions and its privacy dots as [Live's bot tables](../06-trading-tab.md#the-bot-tables) do, in both builds. It orders by the row's own reading, never by Live's price pool. With no paper bot the header draws, and a heading press changes nothing.

Each row carries its bot's detonation confidence minimum, so the Fire tooltip names the figure a vote has to clear (`src/paper/fleet_source.py, in row_status`).

`src/gui/paper/paper_bot_status_table.py, in PaperBotStatusTable._display_price`

```python
        def _display_price(self, status: dict, stats: dict) -> tuple:
            """The row's own ``current_price``, at ``PAPER_PRICE_AGE_S``."""
            del status
            return float(stats.get("current_price", 0.0) or 0.0), PAPER_PRICE_AGE_S
```

### The Asset column

The table's first column is Asset, in both builds. Where the logo library keeps a file for the asset, the cell draws that image at 32 pixels and holds no text. Where none is kept, the cell draws the asset's ticker. Where the asset database knows the asset's organisation, the address rides on the cell and a press opens it. Neither build fetches anything while a row draws.

The page checks the payload it is handed and lists any cell field it misses, so a payload that stops carrying the mark's fields is reported rather than drawn as a blank square (`src/gui/web/paper_bot_status_table.js, in CELL_FIELDS`).

`src/gui/web/paper_bot_status_table.js, in AssetLogo`

```javascript
logoProps[PART_ATTR] = LOGO_PART;
logoProps[LOGO_PATH_ATTR] = text(found[LOGO_PATH]);
logoProps[LOGO_SIZE_ATTR] = text(found[LOGO_SIZE]);
```

### A row press moves the Paper panel

A press on a row draws that bot on the Paper Trader's own panel, never Live's. A second press on the same row takes the panel to its empty state, and a press on another row moves the panel to that bot. The panel's own selector picks a bot too, and the row it names highlights itself in the list (`src/gui/widgets/bot_selection.py, in BotListPanelLink`).

`src/gui/paper/paper_trading_tab.py, in PaperTradingTab.__init__`

```python
        self._bot_list_link = BotListPanelLink(
            self._indicator_panel, self._bot_list_hosts
        )
        self._indicator_panel.bot_selected.connect(self._bot_list_link.panel_moved)
```

### The Extractor Bots table

This table is Live's Extractor Bots table, in both builds, and its column labels sort as [Live's bot tables](../06-trading-tab.md#the-bot-tables) do. A press on an Extractor row selects it for the command bar and lets the Scrumming row go. A press on a Scrumming row moves the bar back (`src/gui/paper/paper_react_trading_tab.py, in PaperVenue._select_scrum`).

`src/gui/paper/paper_react_trading_tab.py, in PaperVenue._select_scrum`

```python
        if not bot_id:
            return
        self.extractor.clear_selection()
        self.screen.hold_scrum_bot(bot_id)
        self.screen.on_scrum_selection_changed()
```

## Sectors on the Paper tab

### The class group and Add Exchange

The asset class group belongs to the header strip, not to one tab. It stays on screen with Paper in front, and a press reaches the Paper tab like every other. The window keeps the one active class, the settings file stores it for the next launch, and the Paper tab holds no class of its own. The window hands the sector to the tab's own class setter, which narrows the rows the tab lists (`src/gui/main_tabs/class_filter_tab.py, in SELF_COUNTING_TABS`).

Add Exchange, the first button of [the corner and the Get Started card](#the-corner-and-the-get-started-card), reads the active class. Its words, its tooltip and whether it can act come from one place, so the Qt widget and the page cannot drift. A class with no venue names that state, its tooltip names what is missing, and the press is refused. It never offers another class's venue list.

Paper never opens the live venue settings. A venue page exists on Paper once the paper fleet holds a bot on that venue, so the press imports the live fleet over the venues of the active class that the live fleet file names (`src/gui/paper/paper_trading_tab.py, in PaperTradingTab._add_exchange`). A served class the file names no venue for writes one line naming the file and the class.

The broker ids that route a venue to the stock layer come from the one name the venue map declares, as on the Live tab (`src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES`).

`src/gui/paper/paper_trading_tab_surface.py, in add_exchange_seat`

```python
def add_exchange_seat(asset_class: Any = None) -> dict:
    """The Add Exchange button's text, tooltip and enabled mark for one class.

    ``asset_class_surface`` owns all three, so Paper's button reads the words
    Live's reads and a class no venue serves names that state here too.
    """
    from ..main_tabs import asset_class_surface as acs

    key = acs.normalise(asset_class)
    return {
        "action": ADD_EXCHANGE_ACTION,
        "text": acs.add_exchange_label(key),
        "tooltip": acs.add_exchange_tooltip(key),
        "enabled": acs.add_exchange_enabled(key),
    }
```

### One page per sector

The tab holds one stack page per sector the taxonomy layers, six, in both builds, and holds no sector list of its own (`src/gui/main_tabs/asset_class_surface.py, in layered_classes`). The React page reads the declared list each time the page is asked for, and writes the page list and the page on show from that one call. The Qt tab adds one stack page per name on the same list while it builds, so the two builds cannot hold different sets of pages.

The page on show follows the active sector, and a name no layer carries shows the Crypto page. The [Simulator page](simulator.md#the-asset-class-group-on-this-tab) says what a sector press does on its tab.

`src/gui/paper/paper_trading_tab_surface.py, in build_view_model`

```python
    key = live.layer_named(layer)
    order = live.layer_order()
```

### The sector a Paper row answers

A Paper row carries no declared sector, so its sector comes from its venue and its symbol. The venue's own recording names the pair's sector, else the one sector the venue serves answers. Where the venue serves several sectors and the recording holds no row for the pair, the row answers no sector and appears under no sector button (`src/gui/main_tabs/asset_class_surface.py, in symbol_class`).

Every recorded sector answers itself, and the recording files a perpetual under Futures / Perps. A retired derivatives name resolves onto Futures / Perps (`src/gui/main_tabs/asset_class_surface.py, in retired_onto`).

`src/gui/main_tabs/class_filter_tab.py, in ClassFilterTabMixin._apply_asset_class`

```mermaid
flowchart LR
    A[the class group press] --> B[set_active]
    B --> C[bots_of_class]
    C --> D[bot_class]
    D --> E[market_class]
    E --> F[symbol_class]
    F --> G[the venue recording's asset_class]
```

### A note while a sector holds no paper bot

No sector replaces, hides or disables the Paper tab. A sector Paper holds no venue for draws the same page with its Get Started card, and the Add Exchange button on that card names the sector. While the tab keeps no row of the active sector, a note at the top of its page reads No Crypto paper bot to show, with that sector's name (`src/gui/main_tabs/class_filter_tab.py, in ClassFilterTabMixin._draw_class_notes`).

## The Paper Trader log

Every full check is written to one file. Each line carries the gate decision that check produced, the book it read and the ledger's figures. When one filled, it also carries the pretend trade in the shape a Coinbase fill is stored in, and every field of the fill. The gate half takes the shape the Simulator's gate-log reader reads (`src/paper/paper_log.py, in paper_row`).

A trade is never invented. A line carries a trade only where the gate chain latched and a fake balance took the fill, and the run's record step is the only writer (`src/paper/paper_run.py, in record`).

`src/paper/paper_log.py, in paper_row`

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

### The gate row and its overrides

A check's gate row lists, per side, each refusal a release rule or an override lifted, and keeps the refusal's own text beside the rule's name. A row that passed outright and a row a release passed read apart (`src/paper/paper_log.py, in scrum_fixture`). The key is spelled once for all three data sources, so Live's gate log, the Paper Trader's gate row and the Simulator's gate event record a release the same way (`src/trading/gate_chain.py, in OVERRIDES_APPLIED_KEY`).

No override gate sits in either shipped chain, so no gate has a covering override (`src/trading/gate_chain.py, in GateChain.covering_overrides`). The zone release is recorded under the rule name band_zone, and a band touch under band_touch. Which gate each release covers is on [the indicators page](../07-indicators.md).

Gate names come from one place. The row records the blocker phrases the chain produced and the gate labels those phrases map to, and spells no gate name of its own (`src/trading/gate_vocabulary.py, in gate_for_blocker`). The armed verdict and the refusal list are the chain's own.

### A fill's Trading Gate Activity line

A fill draws its own line on the Paper Trading Gate Activity the moment it happens, on both hosts (`src/gui/paper/paper_trading_tab.py, in PaperTradingTab._take_trade`). The line takes the trade shape Live's Trading Gate Activity uses: the side, the market, the size to six decimals and the price to eight. Its stamp is the fill's own time, never the moment the pane drew it (`src/gui/paper/paper_trading_tab_surface.py, in fill_stamp`).

One fill leaves two records, and each names the side in its reader's words. The pane line says SCRUM or FOLD, from the table the line's glyph reads, so a line's role and its glyph cannot disagree (`src/gui/paper/paper_trading_tab_surface.py, in FILL_ROLES`).

The stored row says SELL or BUY, the words the stored-fill reader reads, so Validation reads a paper row through the reader it reads a live row through (`src/paper/paper_log.py, in SIDE_FOR`).

`src/gui/paper/paper_trading_tab_surface.py, in FILL_LINE_FORMAT`

```python
FILL_LINE_FORMAT = (
    "{prefix} {role}{split}{symbol}{split}{stage}"
    "{extra_split}{units:.6f} @ ${price:.8f}"
)
```

### Where the log lives

The log has a home of its own, a sibling of the live folders that never sits inside one, so nothing a paper run writes can land in a live tree. The file is paper_trader.log under that root (`src/paper/paper_paths.py, in paper_trader_log_path`).

`src/paper/paper_paths.py, in PAPER_ROOT`

```python
PAPER_ROOT: Path = Path.home() / ".acervator_paper"
```

## The Paper Swarm sub-tab

The Swarm tab's third sub-tab, Paper Swarm, draws rows that run nothing. Its Start button flips a flag and relabels itself. No bot is constructed, no feed is attached and no order is recorded (`src/gui/bot_visualizer.py, in BotVisualizationTab._create_paper_bot_row`). Its caption is an empty string, so the sub-tab promises nothing (`src/gui/main_tabs/bot_visualizer_surface.py, in PAPER_DESCRIPTION_TEXT`).

`src/gui/bot_visualizer.py, in BotVisualizationTab._create_paper_bot_row`

```python
def _toggle():
    if bot_data["running"]:
        bot_data["running"] = False
        start_btn.setText("▶ Start")
```

## Paper Trade History

[The part list](../04-manual-parts.md) names a Paper History tab that reads the paper trade log. No such screen exists. The History tab reads live venue history alone (`src/gui/history_tab.py, in HistoryTab`). Every full check lands in the file [the Paper Trader log](#the-paper-trader-log) names, and no screen reads that file.

In development.

Back to [the subsystem index](README.md).
