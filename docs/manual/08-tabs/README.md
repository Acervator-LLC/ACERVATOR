# Subsystem Detail

Reference. One file per subsystem tab, written from the source. Each file
names the module that implements the screen, the symbols inside it, the
bridge method that serves its renderer, and the screen's current state.

The parent part is [08-tabs.md](../08-tabs.md), which points here for every
screen but Main Window, Market Inspector and Asset Charts, and carries the
manual's own text for those three. The rows below run in the
order the tab list in [04-manual-parts.md](../04-manual-parts.md) sets,
which is the order [08-tabs.md](../08-tabs.md) runs its sections in.

## How an update is written down

Each tab has one section, and that section is its file below. An update to a
tab takes a dated subsection under that one heading and never a second section
named for the tab.

```
    ## 2026-09-08 14:20 - #407, #442 - the six zones and their arrows
       date       time    issues addressed   what the update did
```

The date leads so the subsections sort, and they run forward down the page.
An update with no issue behind it writes `no issue recorded` in that field
rather than a number nothing supports. `.claude/rules/documentation.md` bans
an issue number in documentation, and the operator's directive of 2026-09-08
amends it for this header alone; version names stay banned everywhere.

`dev_harness/harness/docs_archetype.py` refuses both halves

```python
rule_id="DOC011"   # two contents sections naming one tab
rule_id="DOC012"   # a dated update that runs backwards
```

## Contents

| File | Covers | State |
| ---- | ------ | ----- |
| [portfolio-panels.md](portfolio-panels.md) | The header strip: spendable columns, five counter cards, privacy dots | Live |
| [simulator.md](simulator.md) | Live's tab forked over Stone Tablets: Validation, Back Test, Portfolio Battery, the gate-latch criterion, the replay layer | Live, rebuilt under issue #117 |
| [paper-trader.md](paper-trader.md) | The live feed, the fake balance, the paper log | Live — issue #19 |
| [proof-of-accumulation.md](proof-of-accumulation.md) | The Proof of Accumulation design and the PoA and Quint tabs | Drawn on the bar, does not open; no code |
| [market-inspector.md](market-inspector.md) | Higher-timeframe scanner, opposing pairs, topology proposals, adopt | Live |
| [bot-swarm.md](bot-swarm.md) | Nodes, Smart Wires, wire credits, the fold-tranche book | Live |
| [asset-charts.md](asset-charts.md) | One candlestick panel per traded symbol | Live |
| [history.md](history.md) | Venue trade history, grading, gate analysis | Live |
| [console.md](console.md) | Python log tail and the emitter signal stream | Live |
| [system-status.md](system-status.md) | Emitter Network and Watchdog, the two halves that run today | Skeleton tab — issue #34 |
| [settings.md](settings.md) | Every control on the nine Settings pages, and what each page stores | Live |
| [alerts.md](alerts.md) | The two channel forms, the Event Routing table, the notification history | Both builds complete, the window opens neither |
| [promotion-pipeline.md](promotion-pipeline.md) | How a strategy earns its way to real money | Four of four steps built |

## The live tab set

One list names the eleven tabs the bar draws, and each one is moved into that
position after the builders run. Status is empty. PoA and Quint are drawn
between Swarm and History, and no click, key or drag opens either one.

`src/gui/main_tabs/main_window_surface.py` — `CANONICAL_TAB_ORDER`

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

The Live tab has its own section: [06-trading-tab.md](../06-trading-tab.md).
The Indicator Voting Panel has [07-indicators.md](../07-indicators.md).

Every screen the window does not build gets a sentinel instead of a widget, so
a legacy reader gets that sentinel rather than an error. The list covers the
analytics, risk, journal, alerts and audio pages.

`src/gui/main_tabs/retired_tabs.py` — `RetiredTabsMixin._install_retired_tab_sentinels`

```python
def _install_retired_tab_sentinels(self) -> None:
    """Assign None to ``_audio_suite``, ``_analytics_tab`` and the rest.

    ``main_window`` tests ``_risk_tab`` and ``_alerts_tab`` before
    refreshing them.
    """
```

The underlying engines behind several of those keep running; only the surface
is gone.

Read on the current tree, the engines that ran for nothing are stopped. Of the
engines behind those pages, the window builds two: the risk engine and the
notification manager. The risk engine still runs every 2 seconds, and its
drawdown alerts still reach the Console and SMS. The audio suite's chime still
plays from the Market Inspector.

**The words "The risk engine still runs every 2 seconds" above are overtaken.** They are not edited and not removed.

Now: the window redraws once each exchange's 5-second fleet block lands and every bot's check of it is done, 4 seconds at most, so every figure moves at the same moment (`src/gui/main_window.py, in MainWindow._on_fleet_refreshed`). The 2-second timer redraws only while no block landed in the last 10 seconds, as with no live bot running (`src/gui/main_window.py, in MainWindow._refresh_unfed_dashboard`).

```python
if time.monotonic() - self._fleet_refreshed_s > FLEET_REFRESH_LAPSE_S:
    self._refresh_dashboard()
```

`src/gui/main_window.py` — `MainWindow.__init__`, the two engines the window builds

```python
            from ..trading.risk_manager import RiskManager
            from ..core.notifications import get_notification_manager

            self._risk_manager = RiskManager(bot_manager)
            self._notif_manager = get_notification_manager()
```

| engine | before | now |
| --- | --- | --- |
| analytics | built at launch, a snapshot about every 10 s | not built |
| testnet bridge | installed at launch, a 250 ms timer for the whole session | not installed |
| trade journal | built at launch, three day files read | built only when an AI note is written |
| reconciliation engine | built at launch, never called | not built |
| crash snapshot | a whole-fleet file written every 30 s | not built |
| risk engine | two fleet sweeps every 2 s | one sweep |

### When a risk rule raises its alert

Each of the seven risk rules raises its alert only for a reading strictly
beyond its limit. A reading exactly on the limit raises none. Every alert text
says the reading "exceeds" the limit, and every alert's reading does. The one
test sits on the rule, and every rule calls it.

`src/trading/risk_manager.py` — `RiskRule.exceeded_by`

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

Driven on constructed fleets in a redirected home, with every send stopped at
its import. One step is 0.0001 of P/L, the place each bot's status rounds to,
or one cent of target balance.

```
rule                     one step below   on the limit   one step above
max_drawdown             no alert         no alert       warning
critical_drawdown        no alert         no alert       critical, to SMS
per_bot_loss             no alert         no alert       warning
asset_concentration      no alert         no alert       warning
exchange_concentration   no alert         no alert       warning
correlated_exposure      no alert         no alert       warning
rapid_loss               no alert         no alert       critical, to SMS
```

A rule that alerts waits out its cooldown before it alerts again: 300 s, and
600 s for `rapid_loss`. A reading on the limit raises nothing, so it starts no
cooldown. Another asset beyond the limit in the same sweep then raises the
alert for that rule.

## How a screen reaches its renderer

One registry maps a method name to a view-model function. A surface is a plain
function that takes the request's parameters and returns a serialisable result,
and a screen is reachable exactly when its method appears in that registry.

`src/core/desktop_bridge.py` — `build_registry`

```python
def build_registry() -> Dict[str, Handler]:
    """Return the methods the frontend may call, keyed by method name.

    This is the wiring point for the whole frontend: a surface is
    reachable exactly when it appears here. Surfaces are imported inside
    the function so that the transport above carries no dependency on any
    one domain package.
    """
```

The seven surfaces behind the retired tabs are in that registry, and building
the registry imports none of them. Each one is imported on the first request
for its own method, so a session that never asks for a retired page never
loads its surface.

`src/gui/main_tabs/retired_surfaces.py` — `on_demand_handlers`

```python
def on_demand_handlers() -> dict[str, Callable[[dict], dict]]:
    """Return one handler per ``SURFACE_MODULES`` method, unimported until called."""
    return {method: _handler(module) for method, module in SURFACE_MODULES.items()}
```

Read on the current tree, a packaged build carries none of the seven surfaces.
`src/gui/main_tabs/retired_surfaces.py, in on_demand_handlers` registers a page
only when the running program can find its surface, so a packaged build's
registry holds none of the seven methods. A request for one gets the bridge's
`UnknownMethod` refusal, and no import runs. A run from the source folder still
answers all seven.

`src/gui/main_tabs/retired_surfaces.py` — `on_demand_handlers` and `_is_carried`, as they read now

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

The rule that leaves the seven out of the build is on
[17-what-the-build-includes.md](../../reference/17-what-the-build-includes.md), under "A
screen the window never builds".

The transport is one JSON object per line over the pipe the parent process
already owns: no socket and no port.

Each surface module holds the screen as data. Nothing in one imports Qt, which
is why the same view model serves the Qt tab and the renderer without a second
description of the screen existing.

Thirty-three surface modules wrote their values out a second time rather than
reading them from the module that declares them. Four of them now read that one
declaration. The design system table and the theme engine import no Qt, so a
surface that imports none can read either.

`src/gui/main_tabs/design_system_surface.py`, in the module body

```python
TOKENS: dict[str, Any] = {
    name: getattr(design_system, name) for name in TOKEN_NAMES
}
```

The rest keep their own copy. Each names a Qt source, and a surface reaches no
Qt source, so no read of the one declaration is available to them. Their
docstrings state what the module does instead: nothing compares the two copies.

Back to [the manual index](../README.md).
