# Unreached modules

Working Python that nothing in this repository reaches. The files are kept, not
deleted, and a revert of the commit that moved them puts each one back where it
was.

This directory is **tracked**. It is not `quarantine/`, which `.gitignore`
reserves for files held one release before deletion.

`core/` names where each file came from: `src/core/`. The depth is load-bearing.
Both files derive the repository root as
`Path(__file__).resolve().parent.parent.parent`, so a file two levels below the
root still resolves it correctly.

## What is here

| file | what it was for |
|---|---|
| `core/version_sweep.py` | A pre-version-bump sweep. It registers seventeen checks over the tree and prints one line per check. Five of the seventeen read a path no commit has ever added. |
| `core/rule_registry.py` | The rule registry of a retired rules protocol. It declares 35 rule ids in four states and saves them to `sadp/RULE_REGISTRY.json`. |
| `core/system_load_oscillator.py` | A tick-rate and per-tick workload oscillator for the retired Nuclear Mode. |
| `exchange/market_data.py` | 24-hour volume and price change from CoinGecko's public API, for asset dropdowns. |
| `exchange/tablet_backend.py` | A ccxt-shaped exchange read from Stone Tablets instead of the network. |
| `exchange/ytd_csv_import.py` | An exchange's transactions export, imported into the YTD trade files. |
| `gui/init_wizard.py` | A first-run setup wizard. |
| `gui/journal_tab.py` | A trade journal and recovery tab. |
| `gui/launcher.py` | A launcher that opened a crypto or a stocks main window. |
| `gui/live_bot_window.py` | A single window that ran one `ScrummingBot` live. |
| `gui/react_crypto_news_ticker.py` | The exchange header's news strip, drawn by React in a web view. |
| `gui/react_simulator_tab.py` | The Sim tab, drawn by React in a web view. |
| `gui/react_status_log.py` | The Trading Gate Activity pane, drawn by React in a web view. |
| `gui/stock_main_window.py` | The equities main window: dashboard, charts and stock bot management. |
| `gui/usb_auth_widget.py` | The USB hardware key panel: detect a drive, export credentials to it. |
| `stocks/stock_assets.py` | Stock lists by sector, market cap and index, for the bot wizard. |
| `stocks/stock_bot.py` | A stock bot driven by TradingView signals or a DCA schedule. |
| `stocks/tradingview_bridge.py` | TradingView webhook intake and chart address construction. |
| `trading/analytics_engine.py` | Equity curves, win rates, Sharpe ratio and profit factor per bot. |
| `trading/arbitrage.py` | Cross-exchange price awareness: best-price routing and spread alerts. |
| `trading/stone_tablets/addressing.py` | Stable per-candle addresses for Stone Tablets. |
| `trading/stone_tablets/parity_harness.py` | Simulator replay fills, measured against the live trades they should reproduce. |
| `trading/stone_tablets/ra_import.py` | Every Portfolio Battery symbol imported as an RA Stone Tablet, with a coverage report. |

[The reversal detectors](#the-reversal-detectors) under `trading/indicators/` have a table of their own.

## The modules the butterfly audit moved

The 21 rows from `core/system_load_oscillator.py` down left `src/` together. No
file under `src/` imports any of them, and neither does `main.py`. Each one that
imports a `src/` module is drawn as a caller on that module's chart in
[the program structure maps](../docs/manual/18-program-structure.md).

Each relative import in them was rewritten to the absolute name it named, so
each one still imports from the repository root:

```
python -m unreached.trading.stone_tablets.ra_import
```

`src/trading/logo_library.py` stays in `src/`: the manual starts it by hand with
`python -m src.trading.logo_library`. `src/core/usb_auth.py` stays too: the
kiosk preflight imports it.

## The reversal detectors

The three files under `trading/indicators/` left `src/trading/indicators/`
together. The indicator package and the TA engine imported them and named them
in their export lists, and no gate, voter, chain or screen called them.

| file | what it was for |
|---|---|
| `trading/indicators/w_bottom.py` | Two dips with a band position under 0.10, the second higher in price, and no break of the high between them. |
| `trading/indicators/m_top.py` | The same test at the upper band: two peaks over 0.90, the second lower in price, and no break of the low between them. |
| `trading/indicators/spring.py` | A band position under 0.20, a lower Landing Strip and a bullish On-Balance Volume divergence, read off the vote. Wyckoff's spring holds none of the three. |

Before the move, each pair was built in its published form and replayed against
the shipped chains: Bollinger's W-bottom with his M-top, and Wyckoff's spring
with his upthrust. Each released its own side of the chain. Neither pair left any
bot holding other units than the shipped chains leave it, in either window, so
neither reaches a chain. The files here keep the code they held in `src/`, and
the spring's two relative imports name their modules from the repository root.

## The Paper tab's copies of Live's page

The Paper tab now draws Live's own page modules, so its older copies of them
left `src/gui/` together. No page the program builds loads them.

| file | what it was for |
|---|---|
| `gui/web/paper_trading_tab.js` | The Paper tab's frame: its layers, its corner buttons and its two log panes. |
| `gui/web/paper_exchange_tab.js` | One Paper venue page. |
| `gui/web/paper_bot_status_table.js` | The Paper Scrumming Bots table. |
| `gui/web/paper_table_cells.js` | The Paper Scrumming Bots table's cells. |
| `gui/web/paper_extractor_bot_table.js` | The Paper Extractor Bots table. |
| `gui/web/paper_indicator_panel.js` | The Paper Indicator Voting Panel. |
| `gui/web/paper_status_log.js` | The Paper Trading Gate Activity pane. |
| `gui/paper/paper_exchange_tab_surface.py` | The Paper venue page's payload, built from Live's with its own fields. |

[The Paper tab's page](../docs/manual/08-tabs/paper-trader.md) describes what
draws the tab now.

## Why they are here

Nothing imported either one. Measured by parsing all 616 tracked Python files
and reading their import nodes: `version_sweep` 0 importers, `rule_registry` 0
importers, and `src/core/log_paths.py` 15 importers in the same pass, which is
the control saying the count reports an importer where one exists.

No workflow, build spec, `.spec` file or `BUILD.py` step named either module.
One shell step did: `deploy/kiosk/install.sh` ran `rule_registry.py` and
captured its output. That step never produced anything. The module saves to
`sadp/`, a directory no commit has ever added, so it raised `FileNotFoundError`
before printing a line, and the step's `2>/dev/null || true` discarded the error
and the exit code. It wrote a 0-byte file on every install, and nothing read
that file. The step is gone.

The operator ruled the quarantine on issue #403.

## Running either one

`version_sweep` imports `src.core.log_paths` and `src._version`, so it needs the
repository root on `sys.path`. Run it as a module from the repository root:

```
python -m unreached.core.version_sweep
python -m unreached.core.version_sweep --report
```

A plain script path does not work, and did not work before the move either:
`sys.path[0]` becomes the script's own directory, and `src` is not under it.

`rule_registry` imports the standard library only, so it runs from any path. It
raises `FileNotFoundError` unless `sadp/` exists beside the repository root,
because `_save` writes the file without creating the directory first.

```
python unreached/core/rule_registry.py
```

## What this directory is outside of

The lint and format lanes read `src tests tools *.py`, so nothing here is
checked by black, flake8 or mypy. Both `.spec` files ship `src/` as a data tree,
so neither file reaches a bundle any more. Nothing in a bundle imported them.
