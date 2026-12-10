# Subsystem Detail

Reference. One file per subsystem tab, written from the source. Each file
names the module that implements the screen, the symbols inside it, the
bridge method that serves its renderer, and the screen's current state.

The parent part is [08-tabs.md](../08-tabs.md), which points here for every
screen but Main Window, Market Inspector and Asset Charts, and carries the
manual's own text for those three. The rows below run in the
order the tab list in [04-manual-parts.md](../04-manual-parts.md) sets,
which is the order [08-tabs.md](../08-tabs.md) runs its sections in.

## How a tab's file is kept

Each tab has one section, and that section is its file below. A change to a tab
updates that file's current entry for the subject in place, and the file holds
no dated heading.

## Contents

| File | Covers | State |
| ---- | ------ | ----- |
| [portfolio-panels.md](portfolio-panels.md) | The header strip: the money strip, the grey counters panel, the asset class square and the privacy dots | Live |
| [simulator.md](simulator.md) | Live's tab forked over Stone Tablets: Validation, Back Test, Portfolio Battery, the gate-latch criterion, the replay layer | Live |
| [paper-trader.md](paper-trader.md) | The live feed, the fake balance, the paper log | Live |
| [proof-of-accumulation.md](proof-of-accumulation.md) | The Proof of Accumulation design and the PoA and Quint tabs | Drawn on the bar, does not open; no code |
| [market-inspector.md](market-inspector.md) | Higher-timeframe scanner, opposing pairs, topology proposals, adopt | Live |
| [bot-swarm.md](bot-swarm.md) | Nodes, Smart Wires, wire credits, the Fold Tranche queue | Live |
| [asset-charts.md](asset-charts.md) | One candlestick chart, stepped between the markets the bots trade and the markets ATA-SMP has called | Live |
| [history.md](history.md) | Venue trade history, grading, gate analysis | Live |
| [console.md](console.md) | Python log tail and the emitter signal stream | Live |
| [system-status.md](system-status.md) | The Emitter Network and the Watchdog; the tab draws the Emitter Network | Live |
| [settings.md](settings.md) | Every control on the nine Settings pages, and what each page stores | Live |
| [alerts.md](alerts.md) | The two channel forms, the Event Routing table, the notification history | Both builds complete, the window opens neither |
| [promotion-pipeline.md](promotion-pipeline.md) | How a strategy earns its way to real money | Four of four steps built |

## The tab bar

The bar's eleven tabs, their order and the two tabs that open no screen are on
[08-tabs.md](../08-tabs.md#tab-bar).

The Live tab has its own part, [06-trading-tab.md](../06-trading-tab.md). The
Indicator Voting Panel has [07-indicators.md](../07-indicators.md).

## The screens the window does not build

Every screen the window does not build gets a sentinel instead of a widget, so
a legacy reader gets that sentinel rather than an error. The list covers the
analytics, risk, journal, alerts and audio pages.

`src/gui/main_tabs/retired_tabs.py, in RetiredTabsMixin._install_retired_tab_sentinels`

```python
def _install_retired_tab_sentinels(self) -> None:
    """Assign None to ``_audio_suite``, ``_analytics_tab`` and the rest.

    ``main_window`` tests ``_risk_tab`` and ``_alerts_tab`` before
    refreshing them.
    """
```

### The engines behind those screens

The window builds two of the engines behind those screens: the risk engine and
the notification manager. Each dashboard refresh runs one risk sweep, and a
critical risk alert goes to the notification manager
(`src/gui/main_window.py, in MainWindow._refresh_dashboard`).
[alerts.md](alerts.md#the-state-of-this-screen) states what the refresh hands
the notification manager and when it runs.

The audio suite's chime plays from the Market Inspector
(`src/gui/market_inspector.py, in MarketInspectorTab._chime_for`).

`src/gui/main_window.py, in MainWindow.__init__`

```python
            from ..trading.risk_manager import RiskManager
            from ..core.notifications import get_notification_manager

            self._risk_manager = RiskManager(bot_manager)
            self._notif_manager = get_notification_manager()
```

The window builds none of the other engines behind those screens.

| Engine | In the running window |
| --- | --- |
| analytics | not built |
| testnet bridge | not installed |
| trade journal | built only when an AI note is written (`src/gui/main_window.py, in MainWindow._on_ai_feedback`) |
| reconciliation engine | not built |
| crash snapshot | not built |
| risk engine | one sweep at each dashboard refresh |

### When a risk rule raises its alert

Each of the seven risk rules raises its alert only for a reading strictly
beyond its limit. A reading exactly on the limit raises none. Every alert text
says the reading "exceeds" the limit, and every alert's reading does. The one
test sits on the rule, and every rule calls it.

`src/trading/risk_manager.py, in RiskRule.exceeded_by`

```python
    def exceeded_by(self, reading: float) -> bool:
        """True only for a ``reading`` strictly above ``threshold``; ``evaluate``
        applies this one test to every rule.
        """
        return reading > self.threshold
```

Every alert writes one warning line to the Console and to `system.log`. A
critical alert also goes to the notification manager, which sends it to the
alert sound, Telegram and SMS. SMS sends only while the "P/L threshold alerts"
box on `Settings > SMS` is ticked.

| rule | limit | what it reads | severity |
| --- | --- | --- | --- |
| `max_drawdown` | 10 % | the fall of total P/L from its peak | warning |
| `critical_drawdown` | 25 % | the fall of total P/L from its peak | critical |
| `per_bot_loss` | $50 | one bot's realised loss | warning |
| `asset_concentration` | 40 % | one asset's share of the running target balance | warning |
| `exchange_concentration` | 60 % | one venue's share of the running target balance | warning |
| `correlated_exposure` | 50 % | the combined share of a pair at a correlation of 0.7 or more | warning |
| `rapid_loss` | 5 % | the fall of total P/L inside 300 s | critical |

A rule that alerts waits out its cooldown before it alerts again: 300 s, and
600 s for `rapid_loss`. A reading on the limit raises nothing, so it starts no
cooldown. Another asset beyond the limit in the same sweep then raises the
alert for that rule.

## How a screen reaches its renderer

One registry maps a method name to a view-model function. A surface is a plain
function that takes the request's parameters and returns a serialisable result,
and a screen is reachable exactly when its method appears in that registry.

`src/core/desktop_bridge.py, in build_registry`

```python
def build_registry(live: Any = None) -> Dict[str, Handler]:
    """Return the methods the frontend may call, keyed by method name.

    A ``live`` ``LiveSystem`` rebinds the surfaces that read it; with
    ``live`` omitted every handler reads only its own params.
    """
```

The transport is one JSON object per line over the pipe the parent process
already owns: no socket and no port.

Each surface module holds the screen as data. Nothing in one imports Qt, which
is why the same view model serves the Qt tab and the renderer without a second
description of the screen existing.

### The retired pages in the registry

The five surfaces behind the retired tabs are in that registry, and building
the registry imports none of them. Each one is imported on the first request
for its own method, so a session that never asks for a retired page never
loads its surface.

The registry takes a page only when the running program can find its surface.
So a run from the source folder answers all five pages, and a packaged build,
which carries none of the five surfaces, answers none.
[17-what-the-build-includes.md](../../reference/17-what-the-build-includes.md#what-a-request-for-a-left-out-page-gets)
states what such a request gets, and the rule that leaves the five out of the
build.

`src/gui/main_tabs/retired_surfaces.py, in on_demand_handlers`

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

The design system table and the theme engine import no Qt, so a surface reads
its tokens from them, and the design system surface serves the whole table to a
page. A surface whose values a Qt module declares keeps its own copy, because a
surface reaches no Qt module. Its module docstring says so, and nothing compares
the two copies.

`src/gui/main_tabs/design_system_surface.py, in TOKENS`

```python
TOKENS: dict[str, Any] = {name: getattr(design_system, name) for name in TOKEN_NAMES}
```

Back to [the manual index](../README.md).
