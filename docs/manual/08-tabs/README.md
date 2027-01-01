# Subsystem Detail

This reference page is the index of the tab pages. Each screen of the main window has its own page under this one. A page says what its screen shows and what each control does. It names the code behind each part, and says whether the window draws the screen today.

Code: `src/gui/main_window.py, in MainWindow._setup_ui`

[Subsystem Tabs](../08-tabs.md) is the part above this page. It lists the eleven tabs on the bar, and links the page of each tab that has one. It also holds the manual's own text for the Main Window, the Market Inspector and the Asset Charts.

Code: `src/gui/main_tabs/main_window_surface.py, in CANONICAL_TAB_ORDER`

## Contents

The table lists the pages under this one. They follow the order of the tab list in [the manual's parts](../04-manual-parts.md), and the Alerts and Promotion Pipeline pages come last. The State column says where the window shows each screen today.

Code: `src/gui/main_window.py, in MainWindow._setup_ui`; `src/gui/main_window.py, in MainWindow._open_settings`

| Page | What it covers | State | Code |
| --- | --- | --- | --- |
| [Portfolio Information Panels](portfolio-panels.md) | The header strip above the tab bar: the money strip, the grey counters panel, the asset class square and the privacy dots | Built. It shows above every tab. | `src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_header_strip` |
| [Simulator](simulator.md) | The Sim tab: the Live tab's layout over stored candles, with three run modes, Validation, Back Test and Portfolio Battery | Built. It opens from the tab bar. | `src/gui/main_tabs/simulator_tab.py, in SimulatorTabMixin._build_simulator_tab` |
| [Paper Trader](paper-trader.md) | The Paper tab: paper bots on live prices against a fake budget, and the paper log | Built. It opens from the tab bar. | `src/gui/main_tabs/paper_trader_tab.py, in PaperTraderTabMixin._build_paper_trader_tab` |
| [Proof of Accumulation](proof-of-accumulation.md) | The Proof of Accumulation design, and the PoA and Quint tabs | Both tabs sit on the tab bar, and neither one opens. No code of the design remains. | `src/gui/main_window.py, in MainWindow._add_inactive_tabs`; `src/gui/main_tabs/main_window_surface.py, in INACTIVE_TABS` |
| [Market Inspector](market-inspector.md) | The Inspector tab: the market scan, opposing pairs, Bot Swarm topology proposals, Adopt and ATA-SMP | Built. It opens from the tab bar. | `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._build_market_inspector_tab` |
| [Bot Swarm](bot-swarm.md) | The Swarm tab: the bot cards, the Smart Wires, wire credits and the Fold Tranche queue | Built. It opens from the tab bar. | `src/gui/main_tabs/bot_swarm_tab.py, in BotSwarmTabMixin._build_bot_swarm_tab` |
| [Asset Charts](asset-charts.md) | The Charts tab: one candlestick chart, stepped between the markets the bots trade and the markets ATA-SMP has called | Built. It opens from the tab bar. | `src/gui/main_tabs/charts_tab.py, in ChartsTabMixin._build_charts_tab` |
| [History](history.md) | The History tab: the trades from each exchange, their grades and the gate analysis | Built. It opens from the tab bar. | `src/gui/main_tabs/history_tab.py, in HistoryTabMixin._build_history_tab` |
| [Console](console.md) | The Console tab: the program log above, and the Emitter Network's records below | Built. It opens from the tab bar. | `src/gui/main_tabs/console_tab.py, in ConsoleTabMixin._build_console_tab` |
| [System Status](system-status.md) | The Status tab, which draws the Emitter Network, and the Watchdog, a separate program | Built. It opens from the tab bar. | `src/gui/main_tabs/system_status_tab.py, in SystemStatusTabMixin._build_system_status_tab` |
| [Settings](settings.md) | Every control on the nine Settings pages, and what each page stores | Built. It opens from the File menu. | `src/gui/main_window.py, in MainWindow._open_settings`; `src/gui/main_tabs/settings_dialog_surface.py, in TAB_TITLES` |
| [Notifications and Alerts](alerts.md) | The two channel forms, the Event Routing table and the Notification History table | Both builds are complete. The window opens neither one. | `src/gui/main_tabs/retired_tabs.py, in RetiredTabsMixin._install_retired_tab_sentinels`; `src/gui/variant_surface.py, in ALERTS` |
| [The Promotion Pipeline](promotion-pipeline.md) | The four steps a strategy takes to real money | All four steps are built. Only the Market Inspector hands a strategy on, to each of the other three. | `src/gui/main_window.py, in MainWindow._push_candidate_to_sim`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab.push_to_paper`; `src/gui/main_window.py, in MainWindow._adopt_topology_proposal` |

## The tab bar

The bar shows eleven tabs. Two of them, PoA and Quint, open no screen. [The tab bar](../08-tabs.md#the-tab-bar) gives the order of the tabs, and tells how the bar works.

Code: `src/gui/main_tabs/main_window_surface.py, in CANONICAL_TAB_ORDER`; `src/gui/main_tabs/main_window_surface.py, in INACTIVE_TABS`

The Live tab has its own part, [the Trading tab](../06-trading-tab.md). The Indicator Voting Panel on that tab has its own part too, [Indicators](../07-indicators.md).

Code: `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._build_trading_tab`; `src/gui/indicator_panel.py, in IndicatorVotingPanel`

The asset class square sits in the header above the bar, against its right edge. Its sector sets which bots, venues and trades every tab but Status and Console shows. A press on Stock, Forex, Commodities or Crypto opens a layer of that sector's groups in the same square. A press on a group narrows those tabs to its markets. [The asset class group](../06-trading-tab.md#the-asset-class-group) tells what each press does.

Code: `src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_class_group`; `src/gui/main_tabs/class_filter_tab.py, in ClassFilterTabMixin._apply_asset_class`

## The screens the window does not build

The window does not build five screens: Analytics, Risk, Journal, Alerts and the audio suite. It marks each one as not built. The dashboard refresh asks for the Risk and Alerts screens, finds neither, and skips them. Nothing asks for the other three.

Code: `src/gui/main_tabs/retired_tabs.py, in RetiredTabsMixin._install_retired_tab_sentinels`; `src/gui/main_window.py, in MainWindow._refresh_dashboard`

```python
def _install_retired_tab_sentinels(self) -> None:
    """Assign None to ``_audio_suite``, ``_analytics_tab`` and the rest.

    ``main_window`` tests ``_risk_tab`` and ``_alerts_tab`` before
    refreshing them.
    """
```

### The engines behind those screens

Each of those screens has an engine behind it, the part of the program that does the screen's work. The table gives each engine's state in the running program.

Code: `src/gui/main_tabs/retired_tabs.py, in RetiredTabsMixin._install_retired_tab_sentinels`

| Screen | Engine | In the running program | Code |
| --- | --- | --- | --- |
| Alerts | The notification manager, which sends every alert | Built at launch, before the window opens. The window takes the same one. | `main.py, in main`; `src/core/notifications.py, in get_notification_manager` |
| Risk | The risk engine | Built by the window. It runs one sweep at each dashboard refresh. | `src/gui/main_window.py, in MainWindow.__init__`; `src/trading/risk_manager.py, in RiskManager.evaluate` |
| Journal | The trade journal | Built for each note the AI review sends, while the Log AI feedback to trade journal box on Settings > AI Monitor is ticked | `src/gui/main_window.py, in MainWindow._on_ai_feedback`; `src/trading/reconciliation.py, in TradeJournal` |
| Journal | The reconciliation engine | Not built | `src/trading/reconciliation.py, in ReconciliationEngine` |
| Journal | The crash snapshot | Not built | `src/trading/reconciliation.py, in CrashRecovery` |
| Analytics | The analytics engine | Not built. Its module sits in the unreached folder, outside the program. | `unreached/trading/analytics_engine.py, in AnalyticsEngine` |
| Audio suite | The audio engine | Only its chime plays. The Market Inspector plays it when the ATA-SMP scan finds a new hit, and when a follow-up read confirms a call. | `src/gui/market_inspector.py, in MarketInspectorTab._chime_for`; `src/gui/audio_suite.py, in Chime` |

The window builds the risk engine and takes the notification manager in the same few lines.

Code: `src/gui/main_window.py, in MainWindow.__init__`

```python
            from ..trading.risk_manager import RiskManager
            from ..core.notifications import get_notification_manager

            self._risk_manager = RiskManager(bot_manager)
            self._notif_manager = get_notification_manager()
```

Each dashboard refresh runs one risk sweep, and sends each risk alert to the notification manager. [The state of this screen](alerts.md#the-state-of-this-screen) on the Alerts page says what else the refresh hands over.

Code: `src/gui/main_window.py, in MainWindow._refresh_dashboard`; `src/core/notifications.py, in NotificationManager.send_risk_alerts`

### When a risk rule raises its alert

The risk engine has seven rules. Each one raises its alert only for a reading above its limit. A reading exactly on the limit raises nothing. One test on the rule decides this, and every rule uses it.

Code: `src/trading/risk_manager.py, in RiskRule.exceeded_by`

```python
    def exceeded_by(self, reading: float) -> bool:
        """True only for a ``reading`` strictly above ``threshold``; ``evaluate``
        applies this one test to every rule.
        """
        return reading > self.threshold
```

Total P/L is the realised and unrealised profit of all bots together. The table gives each rule, its limit, what it reads and what it keeps one record for.

Code: `src/trading/risk_manager.py, in RiskManager._build_snapshot`; `src/trading/risk_manager.py, in RiskManager.DEFAULT_RULES`

| Rule | Limit | What it reads | One record for | Code |
| --- | --- | --- | --- | --- |
| `max_drawdown` | 10 % | The fall of total P/L from its highest point | The portfolio | `src/trading/risk_manager.py, in RiskManager._drawdown_readings` |
| `critical_drawdown` | 25 % | The fall of total P/L from its highest point | The portfolio | `src/trading/risk_manager.py, in RiskManager._drawdown_readings` |
| `per_bot_loss` | $50 | One bot's realised loss | Each bot | `src/trading/risk_manager.py, in RiskManager._bot_loss_readings` |
| `asset_concentration` | 40 % | One asset's share of the Target Balance of the running bots | Each asset | `src/trading/risk_manager.py, in RiskManager._asset_readings` |
| `exchange_concentration` | 60 % | One exchange's share of the Target Balance of the running bots | Each exchange | `src/trading/risk_manager.py, in RiskManager._exchange_readings` |
| `correlated_exposure` | 50 % | The joint share of two assets that move together, at a correlation of 0.7 or more | Each pair of assets | `src/trading/risk_manager.py, in RiskManager._correlated_readings`; `src/trading/risk_manager.py, in CRYPTO_CORRELATIONS` |
| `rapid_loss` | 5 % | The fall of total P/L within 300 seconds | The portfolio | `src/trading/risk_manager.py, in RiskManager._rapid_loss_readings` |

The two drawdown rules read nothing until total P/L has once been above zero. The `rapid_loss` rule reads nothing while the oldest reading in its 300 seconds is zero or less.

Code: `src/trading/risk_manager.py, in RiskManager._drawdown_readings`; `src/trading/risk_manager.py, in RiskManager._rapid_loss_readings`

The correlation rule reads a fixed table of 15 asset pairs. A pair that the table does not hold counts as not correlated.

Code: `src/trading/risk_manager.py, in CRYPTO_CORRELATIONS`; `src/trading/risk_manager.py, in get_correlation`

Six of the seven alert texts say that the reading exceeds the limit. The `rapid_loss` text names a possible flash crash instead. Every text ends with the action that the program takes, `(action=warn)`.

Code: `src/trading/risk_manager.py, in RiskManager._readings`; `src/trading/risk_manager.py, in RiskAlert.message`

A reading above the limit starts a breach of that record. The rule raises one alert when the breach starts, and nothing more while the breach stands. The breach clears when the reading is back at or under the limit, or when its bot, asset, exchange or pair is gone. A breach that comes back raises a new alert.

Code: `src/trading/risk_manager.py, in RiskManager.evaluate`; `src/trading/risk_manager.py, in RiskManager._begin`; `src/trading/risk_manager.py, in RiskManager._clear`

```python
        for key in [key for key in self._breaches if key not in readings]:
            self._clear(key)
        return [
            self._begin(reading, now)
            for key, reading in readings.items()
            if key not in self._breaches
        ]
```

A launch starts with no records. So each breach that stands at the first sweep after a launch raises its alert once.

Code: `src/trading/risk_manager.py, in RiskManager.__init__`

When a breach starts, the program log gets one warning line. The line gives the rule's name and the alert text, so it names the action that the program takes. When a breach clears, the log gets one line that gives the rule's name and the bot, asset, exchange, pair or portfolio it cleared for.

Code: `src/trading/risk_manager.py, in RiskManager._begin`; `src/trading/risk_manager.py, in RiskManager._clear`

The program takes one action on every alert: it warns. No rule pauses or stops a bot. One value holds that action, and the alert text, the log line, each message the alert sends and the Risk screen all read it.

Code: `src/trading/risk_manager.py, in ACTION_TAKEN`; `src/trading/risk_manager.py, in RiskAlert.message`

```python
ACTION_TAKEN = RiskAction.WARN
```

```python
    @property
    def message(self) -> str:
        """``breach`` and ``action_taken``, the text each alert reader prints."""
        return f"{self.breach} (action={self.action_taken.value})"
```

Every alert is a warning. No rule declares another action, and no alert is critical.

Code: `src/trading/risk_manager.py, in ALERT_SEVERITY`; `src/trading/risk_manager.py, in RiskAlert.severity`

When the surface of the Risk screen draws from the risk engine, the Action column of each alert row and each rule row shows warn. Its status line reads WARNING while any breach stands, and MONITORING while none does. No window draws that screen today.

Code: `src/gui/main_tabs/risk_tab_surface.py, in RiskTabModel._alert_row`; `src/gui/main_tabs/risk_tab_surface.py, in RiskTabModel._rule_row`; `src/gui/main_tabs/risk_tab_surface.py, in status_state`; `src/trading/risk_manager.py, in RiskManager.get_status`

The Console tab shows the program log, and the file system.log keeps it.

Code: `src/gui/main_tabs/console_tab_surface.py, in HANDLER_LOGGERS`; `src/core/logging_engine.py, in LogManager.__init__`

Each alert also goes to the notification manager. An alert of `max_drawdown` or `critical_drawdown` goes as a Drawdown Warning, to In-App, Sound, Telegram and SMS. An alert of any other rule goes as a Risk Warning, to In-App, Telegram and SMS, and plays no sound. Each title names the rule. Neither kind waits between two alerts, because each breach raises one alert.

Code: `src/gui/main_window.py, in MainWindow._refresh_dashboard`; `src/core/notifications.py, in risk_alert_event`; `src/core/notifications.py, in NotificationManager.DEFAULT_RULES`

Telegram sends nothing while the window builds no Alerts screen, because only that screen sets a bot token. A text message goes only while Enable SMS notifications and the alert's own box on Settings > SMS are ticked. For a Drawdown Warning that box is P/L threshold alerts, and for a Risk Warning it is Risk warnings, which is off until you tick it.

Code: `src/core/notifications.py, in NotificationManager._send_telegram`; `src/core/sms_engine.py, in EVENT_SWITCHES`; `src/core/sms_engine.py, in SMSEngine.send`

## How a screen reaches its renderer

A renderer is a web page that draws a screen. The page asks the Python program for the screen by its method name. One list, the registry, pairs each method name with the surface that answers it. A page can reach a screen only when the screen's method is on that list.

Code: `src/core/desktop_bridge.py, in build_registry`

```python
def build_registry(live: Any = None) -> Dict[str, Handler]:
    """Return the methods the frontend may call, keyed by method name.

    A ``live`` ``LiveSystem`` rebinds the surfaces that read it; with
    ``live`` omitted every handler reads only its own params.
    """
```

A surface is the part of the program that describes one screen as plain data: its values, its labels and its controls. It takes the details of a request, and gives back data that a web page can read.

Code: `src/core/desktop_bridge.py, in Handler`

Both builds of a screen read the same surface. The Swarm tab is one case: its Qt tab and its React page read one surface.

Code: `src/gui/bot_visualizer.py, in BotVisualizationTab`; `src/gui/react_bot_swarm_tab.py, in BotSwarmReactTab.answer_call`

Of the 97 screen surfaces, 95 load nothing from Qt, the toolkit the Qt build draws with. The surfaces of the asset class square and the header strip load it only to measure text. With no Qt window running, they give a fixed width.

Code: `src/gui/main_tabs/asset_class_surface.py, in label_width_px`; `src/gui/main_tabs/header_strip_surface.py, in counter_text_floor_w`

The desktop shell is a separate window program, built with Electron. It starts the trading program with the bridge option. The two then talk through the pipe that the shell opened when it started the program. Each request and each answer is one line of text in JSON form. The bridge opens no network port.

Code: `desktop/main.js, in BRIDGE_FLAG`; `main.py, in start_bridge`; `src/core/desktop_bridge.py, in serve_and_push`

The window you open from the desktop does not start the bridge. In the React build, the Swarm tab reads the same registry inside the program.

Code: `main.py, in bridge_requested`; `src/gui/react_bot_swarm_tab.py, in BotSwarmReactTab._registry`

### The retired pages in the registry

Each of the five screens the window does not build has a method of its own. Building the registry loads none of their surfaces. A surface loads on the first request for its own screen. A session that never asks for a retired page never loads its surface.

Code: `src/gui/main_tabs/retired_surfaces.py, in SURFACE_MODULES`; `src/gui/main_tabs/retired_surfaces.py, in on_demand_handlers`

The registry takes a page only when the program can find that page's surface. A run from the source folder answers all five pages. A packaged build carries none of the five surfaces, so it answers none. [What the Build Includes](../../reference/17-what-the-build-includes.md#what-a-request-for-a-left-out-page-gets) says what such a request gets, and why the build leaves the five out.

Code: `src/gui/main_tabs/retired_surfaces.py, in _is_carried`; `tools/spec_common.py, in retired_src_modules`

```python
def on_demand_handlers() -> dict[str, Callable[[dict], dict]]:
    """Return one handler per ``SURFACE_MODULES`` method, unimported until called.

    A method whose module ``_is_carried`` cannot find gets no handler.
    """
    return {
        method: _handler(module)
        for method, module in SURFACE_MODULES.items()
        if _is_carried(module)
    }


def _is_carried(module_name: str) -> bool:
    """Return True when ``find_spec`` finds ``module_name`` beside this module."""
    return importlib.util.find_spec("." + module_name, __package__) is not None
```

### Where a surface reads its tokens

A token is one named style value, such as a colour, a font or a size. The design system table holds 195 tokens in one place. That table and the theme engine load nothing from Qt, so a surface can read its tokens from them. The design system surface hands the whole table to a web page.

Code: `src/gui/main_tabs/design_system_surface.py, in TOKENS`; `src/gui/main_tabs/design_system_surface.py, in build_view_model`

```python
TOKENS: dict[str, Any] = {name: getattr(design_system, name) for name in TOKEN_NAMES}
```

A surface does not read the Qt code of its screen. Where that Qt code sets a value, such as the size of a widget, the surface keeps its own copy. 29 of the 97 surfaces say so in their opening note, and each note names the Qt module it copies. A change to one copy does not change the other, and 27 of the notes say that nothing compares the two.

Code: `src/gui/main_tabs/bot_visualizer_surface.py, in WireBoard`; `src/gui/main_tabs/market_inspector_surface.py, in MarketInspectorScreenModel`

Back to [the manual index](../README.md).
