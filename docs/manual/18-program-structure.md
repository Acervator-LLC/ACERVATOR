# Program Structure Maps

Reference. A butterfly chart for every module of the program, drawn from the code as it stands.
In the Simulator's copy, only the files the copy owns have a chart.
Each chart puts one module in the middle.
The modules that import it are on its left, and the modules it imports are on its right.
An arrow from A to B means that A imports B.
An arrow marked loads comes from a module that builds the name of the module it loads.
An arrow marked runs comes from a command the manual documents, from a deploy script, or from the frozen build's list of start-up hooks.
It also comes from an import of any module inside a package, because Python runs the package's own file first.

`main.py` starts the program and `desktop/main.js` starts its Electron shell. Neither has a chart of its own: each stands on the charts of the files it reaches.

This command, run from the repository root, draws every page below:

```
python -m tools.butterfly_charts
```

If pydeps reads no arrow from a file outside `src/` that imports `src`, the command stops.
It names that file and writes no page.

The Python charts come from pydeps v3.0.9, the call-graph tool in the `dev` extra of `pyproject.toml`.
pydeps reads every import line, at the top of a file or inside a function.
It does not read a module that another loads by a name built while the program runs.

pydeps also counts an import of a module as an import of each package above it. A package's chart keeps only the files whose import line names that package, as `tools/spec_common.py, in _src_import_names` reads each line.

A module loaded by a name built in code gets a loads arrow from the module that builds the name, as `tools/spec_common.py, in _dynamic_src_names` reads it.

| Page | Charts |
| ---- | ------ |
| [src-core.md](18-program-structure/src-core.md) | 29 modules |
| [src-exchange.md](18-program-structure/src-exchange.md) | 37 modules |
| [src-gui-live_settings.md](18-program-structure/src-gui-live_settings.md) | 12 modules |
| [src-gui-main_tabs.md](18-program-structure/src-gui-main_tabs.md) | 90 modules |
| [src-gui-paper.md](18-program-structure/src-gui-paper.md) | 32 modules |
| [src-gui-simulator.md](18-program-structure/src-gui-simulator.md) | 36 modules |
| [src-gui-visualizer.md](18-program-structure/src-gui-visualizer.md) | 8 modules |
| [src-gui-widgets.md](18-program-structure/src-gui-widgets.md) | 20 modules |
| [src-gui.md](18-program-structure/src-gui.md) | 68 modules |
| [src-paper.md](18-program-structure/src-paper.md) | 12 modules |
| [src-simulator-clone.md](18-program-structure/src-simulator-clone.md) | 2 modules |
| [src-simulator.md](18-program-structure/src-simulator.md) | 34 modules |
| [src-stocks.md](18-program-structure/src-stocks.md) | 12 modules |
| [src-trading-container.md](18-program-structure/src-trading-container.md) | 9 modules |
| [src-trading-indicators.md](18-program-structure/src-trading-indicators.md) | 22 modules |
| [src-trading-scrumming.md](18-program-structure/src-trading-scrumming.md) | 16 modules |
| [src-trading-stone_tablets.md](18-program-structure/src-trading-stone_tablets.md) | 7 modules |
| [src-trading.md](18-program-structure/src-trading.md) | 55 modules |
| [src.md](18-program-structure/src.md) | 3 modules |
| [scripts.md](18-program-structure/scripts.md) | 95 scripts |

The pages draw 503 Python modules and 95 scripts.

## Cycle Groups

A cycle group is two or more modules that import each other round a loop.
pydeps reads 13 of them among the charted modules.
Each group is drawn as one chart of the folders directly under src that its modules sit in.
A box names such a folder, the count of the group's modules in it, and the count of arrows between those modules inside it.
An arrow between two boxes carries the count of module arrows from the one folder to the other.
Under each chart, a list names every module arrow of the group under the two folders it joins, where A -> B means that A imports B.

### Group 1, 87 Modules

```mermaid
flowchart LR
    n_src_core["src/core: 8 modules, 5 arrows inside"]
    n_src_exchange["src/exchange: 13 modules, 29 arrows inside"]
    n_src_gui["src/gui: 4 modules, 4 arrows inside"]
    n_src_stocks["src/stocks: 8 modules, 7 arrows inside"]
    n_src_trading["src/trading: 54 modules, 216 arrows inside"]
    n_src_core -->|4| n_src_exchange
    n_src_core -->|1| n_src_trading
    n_src_exchange -->|6| n_src_core
    n_src_exchange -->|1| n_src_stocks
    n_src_exchange -->|13| n_src_trading
    n_src_gui -->|1| n_src_core
    n_src_gui -->|5| n_src_trading
    n_src_stocks -->|6| n_src_exchange
    n_src_stocks -->|12| n_src_trading
    n_src_trading -->|14| n_src_core
    n_src_trading -->|26| n_src_exchange
    n_src_trading -->|2| n_src_gui
    n_src_trading -->|2| n_src_stocks
```

```
inside src/core, 5 arrows
    src/core/encryption.py -> src/core/settings.py
    src/core/notifications.py -> src/core/sms_engine.py
    src/core/settings.py -> src/core/sms_engine.py
    src/core/state_manager.py -> src/core/encryption.py
    src/core/trading_variables.py -> src/core/logging_engine.py
src/core to src/exchange, 4 arrows
    src/core/sms_engine.py -> src/exchange/data_pool.py
    src/core/trade_historian.py -> src/exchange/api_logger.py
    src/core/trade_historian.py -> src/exchange/ccxt_connector.py
    src/core/trade_historian.py -> src/exchange/history_helpers.py
src/core to src/trading, 1 arrow
    src/core/logging_engine.py -> src/trading/container/config.py
src/exchange to src/core, 6 arrows
    src/exchange/api_logger.py -> src/core/logging_engine.py
    src/exchange/api_logger.py -> src/core/notifications.py
    src/exchange/ccxt_connector.py -> src/core/encryption.py
    src/exchange/ccxt_connector.py -> src/core/notifications.py
    src/exchange/ccxt_connector.py -> src/core/trade_historian.py
    src/exchange/data_pool.py -> src/core/trading_variables.py
inside src/exchange, 29 arrows
    src/exchange/api_load_monitor.py -> src/exchange/api_logger.py
    src/exchange/api_load_monitor.py -> src/exchange/data_pool.py
    src/exchange/ccxt_connector.py -> src/exchange/api_load_monitor.py
    src/exchange/ccxt_connector.py -> src/exchange/api_logger.py
    src/exchange/ccxt_connector.py -> src/exchange/history_helpers.py
    src/exchange/ccxt_connector.py -> src/exchange/market_inspector_fetcher.py
    src/exchange/ccxt_connector.py -> src/exchange/market_pairs_scout.py
    src/exchange/ccxt_connector.py -> src/exchange/venue_totals.py
    src/exchange/currency_rate_monitor.py -> src/exchange/api_logger.py
    src/exchange/currency_rate_monitor.py -> src/exchange/data_pool.py
    src/exchange/data_pool.py -> src/exchange/api_load_monitor.py
    src/exchange/data_pool.py -> src/exchange/api_logger.py
    src/exchange/data_pool.py -> src/exchange/ccxt_connector.py
    src/exchange/data_pool.py -> src/exchange/market_pairs_scout.py
    src/exchange/history_helpers.py -> src/exchange/ccxt_connector.py
    src/exchange/history_read_contract.py -> src/exchange/history_helpers.py
    src/exchange/market_inspector_fetcher.py -> src/exchange/api_logger.py
    src/exchange/market_inspector_fetcher.py -> src/exchange/ccxt_connector.py
    src/exchange/market_inspector_fetcher.py -> src/exchange/data_pool.py
    src/exchange/market_inspector_fetcher.py -> src/exchange/market_pairs_scout.py
    src/exchange/market_pairs_scout.py -> src/exchange/api_logger.py
    src/exchange/market_pairs_scout.py -> src/exchange/ccxt_connector.py
    src/exchange/market_pairs_scout.py -> src/exchange/market_inspector_fetcher.py
    src/exchange/price_minutes.py -> src/exchange/data_pool.py
    src/exchange/public_market.py -> src/exchange/ccxt_connector.py
    src/exchange/public_market.py -> src/exchange/market_inspector_fetcher.py
    src/exchange/public_market.py -> src/exchange/robinhood_connector.py
    src/exchange/robinhood_connector.py -> src/exchange/api_logger.py
    src/exchange/robinhood_connector.py -> src/exchange/price_minutes.py
src/exchange to src/stocks, 1 arrow
    src/exchange/public_market.py -> src/stocks/alpaca_connector.py
src/exchange to src/trading, 13 arrows
    src/exchange/ccxt_connector.py -> src/trading/ata_spm.py
    src/exchange/ccxt_connector.py -> src/trading/scrumming/sizing.py
    src/exchange/ccxt_connector.py -> src/trading/ta_engine.py
    src/exchange/data_pool.py -> src/trading/candle_feed.py
    src/exchange/data_pool.py -> src/trading/stone_tablets/catch_up.py
    src/exchange/data_pool.py -> src/trading/ta_engine.py
    src/exchange/history_helpers.py -> src/trading/gate_vocabulary.py
    src/exchange/history_read_contract.py -> src/trading/gate_vocabulary.py
    src/exchange/market_inspector_fetcher.py -> src/trading/band_touch.py
    src/exchange/market_inspector_fetcher.py -> src/trading/stone_tablets/ra_fetcher.py
    src/exchange/price_minutes.py -> src/trading/candle_feed.py
    src/exchange/robinhood_connector.py -> src/trading/scrumming/sizing.py
    src/exchange/venue_totals.py -> src/trading/container/config.py
src/gui to src/core, 1 arrow
    src/gui/theme_engine.py -> src/core/settings.py
inside src/gui, 4 arrows
    src/gui/native_chart.py -> src/gui/main_tabs/native_chart_surface.py
    src/gui/native_chart.py -> src/gui/theme_engine.py
    src/gui/native_chart.py -> src/gui/tooltips.py
    src/gui/tooltips.py -> src/gui/theme_engine.py
src/gui to src/trading, 5 arrows
    src/gui/main_tabs/native_chart_surface.py -> src/trading/container/config.py
    src/gui/main_tabs/native_chart_surface.py -> src/trading/ta_engine.py
    src/gui/native_chart.py -> src/trading/band_touch.py
    src/gui/native_chart.py -> src/trading/market_cycles.py
    src/gui/native_chart.py -> src/trading/ta_engine.py
src/stocks to src/exchange, 6 arrows
    src/stocks/alpaca_connector.py -> src/exchange/api_logger.py
    src/stocks/etrade_connector.py -> src/exchange/api_logger.py
    src/stocks/ibkr_connector.py -> src/exchange/api_logger.py
    src/stocks/robinhood_broker.py -> src/exchange/api_logger.py
    src/stocks/tastytrade_connector.py -> src/exchange/api_logger.py
    src/stocks/webull_connector.py -> src/exchange/api_logger.py
inside src/stocks, 7 arrows
    src/stocks/alpaca_connector.py -> src/stocks/etrade_connector.py
    src/stocks/alpaca_connector.py -> src/stocks/fidelity_connector.py
    src/stocks/alpaca_connector.py -> src/stocks/ibkr_connector.py
    src/stocks/alpaca_connector.py -> src/stocks/robinhood_broker.py
    src/stocks/alpaca_connector.py -> src/stocks/schwab_connector.py
    src/stocks/alpaca_connector.py -> src/stocks/tastytrade_connector.py
    src/stocks/alpaca_connector.py -> src/stocks/webull_connector.py
src/stocks to src/trading, 12 arrows
    src/stocks/alpaca_connector.py -> src/trading/scrumming/sizing.py
    src/stocks/etrade_connector.py -> src/trading/scrumming/sizing.py
    src/stocks/fidelity_connector.py -> src/trading/scrumming/sizing.py
    src/stocks/ibkr_connector.py -> src/trading/ata_spm.py
    src/stocks/ibkr_connector.py -> src/trading/scrumming/sizing.py
    src/stocks/robinhood_broker.py -> src/trading/ata_spm_signin.py
    src/stocks/schwab_connector.py -> src/trading/ata_spm.py
    src/stocks/schwab_connector.py -> src/trading/scrumming/sizing.py
    src/stocks/tastytrade_connector.py -> src/trading/ata_spm.py
    src/stocks/tastytrade_connector.py -> src/trading/scrumming/sizing.py
    src/stocks/webull_connector.py -> src/trading/ata_spm.py
    src/stocks/webull_connector.py -> src/trading/scrumming/sizing.py
src/trading to src/core, 14 arrows
    src/trading/bot_container.py -> src/core/notifications.py
    src/trading/bot_container.py -> src/core/trading_variables.py
    src/trading/container/config.py -> src/core/settings.py
    src/trading/container/fleet_changes.py -> src/core/trading_variables.py
    src/trading/container/restore.py -> src/core/state_manager.py
    src/trading/live_monitor.py -> src/core/settings.py
    src/trading/phantom_balance.py -> src/core/settings.py
    src/trading/scrumming/circuit_breakers.py -> src/core/notifications.py
    src/trading/scrumming/execution.py -> src/core/notifications.py
    src/trading/scrumming/tick_phases.py -> src/core/notifications.py
    src/trading/scrumming_bot.py -> src/core/notifications.py
    src/trading/scrumming_bot.py -> src/core/settings.py
    src/trading/stone_tablets/fetcher.py -> src/core/state_manager.py
    src/trading/ta_engine.py -> src/core/settings.py
src/trading to src/exchange, 26 arrows
    src/trading/ata_spm_send.py -> src/exchange/api_logger.py
    src/trading/bot_container.py -> src/exchange/api_logger.py
    src/trading/bot_container.py -> src/exchange/ccxt_connector.py
    src/trading/bot_container.py -> src/exchange/history_helpers.py
    src/trading/buy_safety.py -> src/exchange/api_logger.py
    src/trading/candle_feed.py -> src/exchange/api_logger.py
    src/trading/candle_feed.py -> src/exchange/data_pool.py
    src/trading/container/aggregation.py -> src/exchange/currency_rate_monitor.py
    src/trading/container/aggregation.py -> src/exchange/history_helpers.py
    src/trading/container/aggregation.py -> src/exchange/history_read_contract.py
    src/trading/container/registry.py -> src/exchange/market_pairs_scout.py
    src/trading/extractor_bot.py -> src/exchange/api_logger.py
    src/trading/pnl_periods.py -> src/exchange/ccxt_connector.py
    src/trading/scrumming/execution.py -> src/exchange/api_logger.py
    src/trading/scrumming/execution.py -> src/exchange/ccxt_connector.py
    src/trading/scrumming/reconciliation.py -> src/exchange/api_logger.py
    src/trading/scrumming/reconciliation.py -> src/exchange/ccxt_connector.py
    src/trading/scrumming/reconciliation.py -> src/exchange/history_helpers.py
    src/trading/scrumming_bot.py -> src/exchange/api_logger.py
    src/trading/scrumming_bot.py -> src/exchange/ccxt_connector.py
    src/trading/scrumming_bot.py -> src/exchange/data_pool.py
    src/trading/stone_tablets/catch_up.py -> src/exchange/api_logger.py
    src/trading/stone_tablets/fetcher.py -> src/exchange/ccxt_connector.py
    src/trading/stone_tablets/fetcher.py -> src/exchange/data_pool.py
    src/trading/stone_tablets/fetcher.py -> src/exchange/price_minutes.py
    src/trading/stone_tablets/fetcher.py -> src/exchange/public_market.py
src/trading to src/gui, 2 arrows
    src/trading/ata_spm.py -> src/gui/native_chart.py
    src/trading/ata_venue_folders.py -> src/gui/native_chart.py
src/trading to src/stocks, 2 arrows
    src/trading/ata_spm_signin.py -> src/stocks/robinhood_broker.py
    src/trading/stone_tablets/fetcher.py -> src/stocks/alpaca_connector.py
inside src/trading, 216 arrows
    src/trading/ata_gate_scan.py -> src/trading/container/config.py
    src/trading/ata_gate_scan.py -> src/trading/gate_chain.py
    src/trading/ata_gate_scan.py -> src/trading/gate_vocabulary.py
    src/trading/ata_gate_scan.py -> src/trading/phantom_balance.py
    src/trading/ata_gate_scan.py -> src/trading/scrumming/circuit_breakers.py
    src/trading/ata_gate_scan.py -> src/trading/scrumming_bot.py
    src/trading/ata_gate_scan.py -> src/trading/ta_engine.py
    src/trading/ata_gate_scan.py -> src/trading/vote_boost.py
    src/trading/ata_gate_scan.py -> src/trading/vote_floor.py
    src/trading/ata_spm.py -> src/trading/ata_gate_scan.py
    src/trading/ata_spm.py -> src/trading/ata_spm_push.py
    src/trading/ata_spm.py -> src/trading/ata_venue_folders.py
    src/trading/ata_spm.py -> src/trading/scrumming/__init__.py
    src/trading/ata_spm.py -> src/trading/scrumming/sizing.py
    src/trading/ata_spm.py -> src/trading/ta_engine.py
    src/trading/ata_spm_push.py -> src/trading/ata_spm.py
    src/trading/ata_spm_send.py -> src/trading/ata_spm.py
    src/trading/ata_spm_send.py -> src/trading/ata_spm_push.py
    src/trading/ata_spm_send.py -> src/trading/ata_spm_signin.py
    src/trading/ata_spm_signin.py -> src/trading/ata_spm_push.py
    src/trading/ata_spm_signin.py -> src/trading/ata_spm_send.py
    src/trading/ata_venue_folders.py -> src/trading/ata_spm.py
    src/trading/ata_venue_folders.py -> src/trading/ata_spm_push.py
    src/trading/band_touch.py -> src/trading/candle_feed.py
    src/trading/band_touch.py -> src/trading/vote_boost.py
    src/trading/bot_container.py -> src/trading/ata_spm.py
    src/trading/bot_container.py -> src/trading/bot_variants.py
    src/trading/bot_container.py -> src/trading/container/__init__.py
    src/trading/bot_container.py -> src/trading/container/config.py
    src/trading/bot_container.py -> src/trading/container/fleet_changes.py
    src/trading/bot_container.py -> src/trading/container/order_watch.py
    src/trading/bot_container.py -> src/trading/gate_vocabulary.py
    src/trading/bot_container.py -> src/trading/live_monitor.py
    src/trading/bot_container.py -> src/trading/market_cycles.py
    src/trading/bot_container.py -> src/trading/pnl_periods.py
    src/trading/bot_container.py -> src/trading/scrumming/reconciliation.py
    src/trading/bot_container.py -> src/trading/scrumming/sizing.py
    src/trading/bot_container.py -> src/trading/smart_wire.py
    src/trading/bot_container.py -> src/trading/ta_engine.py
    src/trading/bot_container.py -> src/trading/vote_boost.py
    src/trading/bot_container.py -> src/trading/zone_phase.py
    src/trading/bot_variants.py -> src/trading/scrumming/sizing.py
    src/trading/candle_feed.py -> src/trading/band_touch.py
    src/trading/candle_feed.py -> src/trading/bot_container.py
    src/trading/candle_feed.py -> src/trading/phantom_balance.py
    src/trading/candle_feed.py -> src/trading/ta_engine.py
    src/trading/coin_holder.py -> src/trading/container/config.py
    src/trading/container/__init__.py -> src/trading/container/aggregation.py
    src/trading/container/__init__.py -> src/trading/container/registry.py
    src/trading/container/__init__.py -> src/trading/container/restore.py
    src/trading/container/aggregation.py -> src/trading/container/config.py
    src/trading/container/aggregation.py -> src/trading/market_cycles.py
    src/trading/container/aggregation.py -> src/trading/pnl_periods.py
    src/trading/container/aggregation.py -> src/trading/scrumming/reconciliation.py
    src/trading/container/aggregation.py -> src/trading/scrumming/sizing.py
    src/trading/container/aggregation.py -> src/trading/smart_wire.py
    src/trading/container/aggregation.py -> src/trading/tranche_budget.py
    src/trading/container/aggregation.py -> src/trading/vote_boost.py
    src/trading/container/config.py -> src/trading/extractor_credits.py
    src/trading/container/fleet_changes.py -> src/trading/container/config.py
    src/trading/container/order_watch.py -> src/trading/container/config.py
    src/trading/container/registry.py -> src/trading/bot_container.py
    src/trading/container/registry.py -> src/trading/container/config.py
    src/trading/container/registry.py -> src/trading/extractor_bot.py
    src/trading/container/registry.py -> src/trading/scrumming_bot.py
    src/trading/container/restore.py -> src/trading/container/config.py
    src/trading/container/restore.py -> src/trading/extractor_bot.py
    src/trading/container/restore.py -> src/trading/scrumming_bot.py
    src/trading/container/restore.py -> src/trading/smart_wire.py
    src/trading/extractor_bot.py -> src/trading/bot_container.py
    src/trading/extractor_bot.py -> src/trading/buy_safety.py
    src/trading/extractor_bot.py -> src/trading/coin_holder.py
    src/trading/extractor_bot.py -> src/trading/container/config.py
    src/trading/extractor_bot.py -> src/trading/container/order_watch.py
    src/trading/extractor_bot.py -> src/trading/extractor_credits.py
    src/trading/extractor_bot.py -> src/trading/phantom_balance.py
    src/trading/extractor_bot.py -> src/trading/scrumming/execution.py
    src/trading/extractor_bot.py -> src/trading/scrumming/sizing.py
    src/trading/extractor_bot.py -> src/trading/ta_signal_provider.py
    src/trading/extractor_credits.py -> src/trading/container/config.py
    src/trading/gate_chain.py -> src/trading/band_touch.py
    src/trading/gate_vocabulary.py -> src/trading/gate_chain.py
    src/trading/market_cycles.py -> src/trading/candle_feed.py
    src/trading/market_cycles.py -> src/trading/container/config.py
    src/trading/market_cycles.py -> src/trading/stone_tablets/catch_up.py
    src/trading/market_cycles.py -> src/trading/stone_tablets/fetcher.py
    src/trading/phantom_balance.py -> src/trading/ata_gate_scan.py
    src/trading/phantom_balance.py -> src/trading/band_touch.py
    src/trading/phantom_balance.py -> src/trading/bot_container.py
    src/trading/phantom_balance.py -> src/trading/candle_feed.py
    src/trading/phantom_balance.py -> src/trading/container/config.py
    src/trading/phantom_balance.py -> src/trading/ta_engine.py
    src/trading/pnl_periods.py -> src/trading/ata_spm.py
    src/trading/pnl_periods.py -> src/trading/container/config.py
    src/trading/pnl_periods.py -> src/trading/value_record.py
    src/trading/scrumming/__init__.py -> src/trading/scrumming/capital_reservation_mixin.py
    src/trading/scrumming/__init__.py -> src/trading/scrumming/circuit_breakers.py
    src/trading/scrumming/__init__.py -> src/trading/scrumming/execution.py
    src/trading/scrumming/__init__.py -> src/trading/scrumming/fold_tranches.py
    src/trading/scrumming/__init__.py -> src/trading/scrumming/reconciliation.py
    src/trading/scrumming/__init__.py -> src/trading/scrumming/shadow.py
    src/trading/scrumming/__init__.py -> src/trading/scrumming/snapshots.py
    src/trading/scrumming/__init__.py -> src/trading/scrumming/state_io.py
    src/trading/scrumming/__init__.py -> src/trading/scrumming/tick_phases.py
    src/trading/scrumming/__init__.py -> src/trading/scrumming/wire_routing.py
    src/trading/scrumming/capital_reservation_mixin.py -> src/trading/scrumming_bot.py
    src/trading/scrumming/circuit_breakers.py -> src/trading/bot_container.py
    src/trading/scrumming/circuit_breakers.py -> src/trading/container/config.py
    src/trading/scrumming/circuit_breakers.py -> src/trading/scrumming_bot.py
    src/trading/scrumming/distribution.py -> src/trading/container/config.py
    src/trading/scrumming/distribution.py -> src/trading/scrumming/sizing.py
    src/trading/scrumming/execution.py -> src/trading/bot_container.py
    src/trading/scrumming/execution.py -> src/trading/bot_variants.py
    src/trading/scrumming/execution.py -> src/trading/buy_safety.py
    src/trading/scrumming/execution.py -> src/trading/container/config.py
    src/trading/scrumming/execution.py -> src/trading/container/order_watch.py
    src/trading/scrumming/execution.py -> src/trading/gate_vocabulary.py
    src/trading/scrumming/execution.py -> src/trading/scrumming/shadow.py
    src/trading/scrumming/execution.py -> src/trading/scrumming/sizing.py
    src/trading/scrumming/execution.py -> src/trading/ta_engine.py
    src/trading/scrumming/execution.py -> src/trading/vote_boost.py
    src/trading/scrumming/fold_tranches.py -> src/trading/bot_container.py
    src/trading/scrumming/fold_tranches.py -> src/trading/bot_variants.py
    src/trading/scrumming/fold_tranches.py -> src/trading/container/config.py
    src/trading/scrumming/fold_tranches.py -> src/trading/scrumming/sizing.py
    src/trading/scrumming/fold_tranches.py -> src/trading/tranche_budget.py
    src/trading/scrumming/reconciliation.py -> src/trading/bot_container.py
    src/trading/scrumming/reconciliation.py -> src/trading/container/config.py
    src/trading/scrumming/reconciliation.py -> src/trading/scrumming/sizing.py
    src/trading/scrumming/reentry.py -> src/trading/scrumming/sizing.py
    src/trading/scrumming/restart_restore.py -> src/trading/bot_container.py
    src/trading/scrumming/restart_restore.py -> src/trading/scrumming/sizing.py
    src/trading/scrumming/shadow.py -> src/trading/container/config.py
    src/trading/scrumming/shadow.py -> src/trading/scrumming/sizing.py
    src/trading/scrumming/shadow.py -> src/trading/ta_engine.py
    src/trading/scrumming/shadow.py -> src/trading/vote_boost.py
    src/trading/scrumming/sizing.py -> src/trading/bot_container.py
    src/trading/scrumming/sizing.py -> src/trading/container/config.py
    src/trading/scrumming/snapshots.py -> src/trading/container/config.py
    src/trading/scrumming/snapshots.py -> src/trading/gate_vocabulary.py
    src/trading/scrumming/snapshots.py -> src/trading/scrumming_bot.py
    src/trading/scrumming/snapshots.py -> src/trading/ta_engine.py
    src/trading/scrumming/snapshots.py -> src/trading/tranche_budget.py
    src/trading/scrumming/state_io.py -> src/trading/bot_container.py
    src/trading/scrumming/state_io.py -> src/trading/container/config.py
    src/trading/scrumming/state_io.py -> src/trading/scrumming/distribution.py
    src/trading/scrumming/state_io.py -> src/trading/scrumming/reconciliation.py
    src/trading/scrumming/state_io.py -> src/trading/scrumming/restart_restore.py
    src/trading/scrumming/state_io.py -> src/trading/scrumming/shadow.py
    src/trading/scrumming/state_io.py -> src/trading/scrumming/sizing.py
    src/trading/scrumming/state_io.py -> src/trading/tranche_budget.py
    src/trading/scrumming/tick_phases.py -> src/trading/band_touch.py
    src/trading/scrumming/tick_phases.py -> src/trading/bot_container.py
    src/trading/scrumming/tick_phases.py -> src/trading/bot_variants.py
    src/trading/scrumming/tick_phases.py -> src/trading/candle_feed.py
    src/trading/scrumming/tick_phases.py -> src/trading/container/config.py
    src/trading/scrumming/tick_phases.py -> src/trading/container/order_watch.py
    src/trading/scrumming/tick_phases.py -> src/trading/gate_chain.py
    src/trading/scrumming/tick_phases.py -> src/trading/gate_vocabulary.py
    src/trading/scrumming/tick_phases.py -> src/trading/phantom_balance.py
    src/trading/scrumming/tick_phases.py -> src/trading/scrumming/distribution.py
    src/trading/scrumming/tick_phases.py -> src/trading/scrumming/reentry.py
    src/trading/scrumming/tick_phases.py -> src/trading/scrumming/restart_restore.py
    src/trading/scrumming/tick_phases.py -> src/trading/scrumming/sizing.py
    src/trading/scrumming/tick_phases.py -> src/trading/scrumming/snapshots.py
    src/trading/scrumming/tick_phases.py -> src/trading/ta_engine.py
    src/trading/scrumming/tick_phases.py -> src/trading/vote_boost.py
    src/trading/scrumming/wire_routing.py -> src/trading/container/config.py
    src/trading/scrumming/wire_routing.py -> src/trading/scrumming/sizing.py
    src/trading/scrumming/wire_routing.py -> src/trading/scrumming_bot.py
    src/trading/scrumming/wire_routing.py -> src/trading/smart_wire.py
    src/trading/scrumming/wire_routing.py -> src/trading/tranche_budget.py
    src/trading/scrumming_bot.py -> src/trading/band_touch.py
    src/trading/scrumming_bot.py -> src/trading/bot_container.py
    src/trading/scrumming_bot.py -> src/trading/bot_variants.py
    src/trading/scrumming_bot.py -> src/trading/candle_feed.py
    src/trading/scrumming_bot.py -> src/trading/container/config.py
    src/trading/scrumming_bot.py -> src/trading/container/order_watch.py
    src/trading/scrumming_bot.py -> src/trading/extractor_credits.py
    src/trading/scrumming_bot.py -> src/trading/gate_chain.py
    src/trading/scrumming_bot.py -> src/trading/gate_vocabulary.py
    src/trading/scrumming_bot.py -> src/trading/phantom_balance.py
    src/trading/scrumming_bot.py -> src/trading/scrumming/__init__.py
    src/trading/scrumming_bot.py -> src/trading/scrumming/execution.py
    src/trading/scrumming_bot.py -> src/trading/scrumming/fold_tranches.py
    src/trading/scrumming_bot.py -> src/trading/scrumming/reentry.py
    src/trading/scrumming_bot.py -> src/trading/scrumming/shadow.py
    src/trading/scrumming_bot.py -> src/trading/scrumming/sizing.py
    src/trading/scrumming_bot.py -> src/trading/scrumming/snapshots.py
    src/trading/scrumming_bot.py -> src/trading/scrumming/tick_phases.py
    src/trading/scrumming_bot.py -> src/trading/ta_engine.py
    src/trading/scrumming_bot.py -> src/trading/tranche_budget.py
    src/trading/scrumming_bot.py -> src/trading/vote_boost.py
    src/trading/scrumming_bot.py -> src/trading/vote_floor.py
    src/trading/scrumming_bot.py -> src/trading/zone_phase.py
    src/trading/smart_wire.py -> src/trading/container/config.py
    src/trading/stone_tablets/catch_up.py -> src/trading/stone_tablets/fetcher.py
    src/trading/stone_tablets/fetcher.py -> src/trading/stone_tablets/catch_up.py
    src/trading/stone_tablets/ra_fetcher.py -> src/trading/stone_tablets/fetcher.py
    src/trading/ta_engine.py -> src/trading/vote_boost.py
    src/trading/ta_signal_provider.py -> src/trading/bot_container.py
    src/trading/ta_signal_provider.py -> src/trading/candle_feed.py
    src/trading/ta_signal_provider.py -> src/trading/ta_engine.py
    src/trading/tranche_budget.py -> src/trading/container/config.py
    src/trading/tranche_budget.py -> src/trading/scrumming/sizing.py
    src/trading/value_record.py -> src/trading/container/config.py
    src/trading/vote_boost.py -> src/trading/band_touch.py
    src/trading/vote_boost.py -> src/trading/container/config.py
    src/trading/vote_boost.py -> src/trading/gate_chain.py
    src/trading/vote_boost.py -> src/trading/ta_engine.py
    src/trading/vote_floor.py -> src/trading/container/config.py
    src/trading/vote_floor.py -> src/trading/ta_engine.py
    src/trading/vote_floor.py -> src/trading/vote_boost.py
    src/trading/zone_phase.py -> src/trading/container/config.py
    src/trading/zone_phase.py -> src/trading/scrumming/sizing.py
    src/trading/zone_phase.py -> src/trading/vote_boost.py
```

### Group 2, 17 Modules

```mermaid
flowchart LR
    n_src_gui["src/gui: 17 modules, 46 arrows inside"]
```

```
inside src/gui, 46 arrows
    src/gui/main_tabs/asset_class_surface.py -> src/gui/main_tabs/market_inspector_surface.py
    src/gui/main_tabs/bot_wizard_surface.py -> src/gui/main_tabs/asset_class_surface.py
    src/gui/main_tabs/bot_wizard_surface.py -> src/gui/main_tabs/class_filter_surface.py
    src/gui/main_tabs/bot_wizard_surface.py -> src/gui/main_tabs/indicator_panel_surface.py
    src/gui/main_tabs/bot_wizard_surface.py -> src/gui/main_tabs/live_settings_tab_surface.py
    src/gui/main_tabs/bot_wizard_surface.py -> src/gui/main_tabs/settings_dialog_surface.py
    src/gui/main_tabs/class_filter_surface.py -> src/gui/main_tabs/asset_class_surface.py
    src/gui/main_tabs/exchange_tab_surface.py -> src/gui/main_tabs/asset_class_surface.py
    src/gui/main_tabs/indicator_panel_surface.py -> src/gui/main_tabs/exchange_tab_surface.py
    src/gui/main_tabs/init_wizard_surface.py -> src/gui/main_tabs/asset_class_surface.py
    src/gui/main_tabs/live_settings_tab_surface.py -> src/gui/main_tabs/indicator_panel_surface.py
    src/gui/main_tabs/main_window_surface.py -> src/gui/main_tabs/asset_class_surface.py
    src/gui/main_tabs/main_window_surface.py -> src/gui/main_tabs/market_inspector_surface.py
    src/gui/main_tabs/main_window_surface.py -> src/gui/main_tabs/settings_dialog_surface.py
    src/gui/main_tabs/main_window_surface.py -> src/gui/main_tabs/simulator_tab_surface.py
    src/gui/main_tabs/main_window_surface.py -> src/gui/main_tabs/system_status_tab_surface.py
    src/gui/main_tabs/main_window_surface.py -> src/gui/main_tabs/trade_charts_tab_surface.py
    src/gui/main_tabs/main_window_surface.py -> src/gui/main_tabs/trading_tab_surface.py
    src/gui/main_tabs/main_window_surface.py -> src/gui/paper/paper_trading_tab_surface.py
    src/gui/main_tabs/market_inspector_surface.py -> src/gui/main_tabs/asset_class_surface.py
    src/gui/main_tabs/market_inspector_surface.py -> src/gui/main_tabs/bot_wizard_surface.py
    src/gui/main_tabs/market_inspector_surface.py -> src/gui/main_tabs/class_filter_surface.py
    src/gui/main_tabs/market_inspector_surface.py -> src/gui/main_tabs/indicator_panel_surface.py
    src/gui/main_tabs/market_inspector_surface.py -> src/gui/main_tabs/phantom_bots_tab_surface.py
    src/gui/main_tabs/market_inspector_surface.py -> src/gui/main_tabs/trade_charts_tab_surface.py
    src/gui/main_tabs/phantom_bots_tab_surface.py -> src/gui/main_tabs/indicator_panel_surface.py
    src/gui/main_tabs/settings_dialog_surface.py -> src/gui/main_tabs/asset_class_surface.py
    src/gui/main_tabs/settings_dialog_surface.py -> src/gui/main_tabs/indicator_panel_surface.py
    src/gui/main_tabs/settings_dialog_surface.py -> src/gui/main_tabs/init_wizard_surface.py
    src/gui/main_tabs/settings_dialog_surface.py -> src/gui/main_tabs/main_window_surface.py
    src/gui/main_tabs/simulator_tab_surface.py -> src/gui/main_tabs/bot_wizard_surface.py
    src/gui/main_tabs/simulator_tab_surface.py -> src/gui/main_tabs/indicator_panel_surface.py
    src/gui/main_tabs/simulator_tab_surface.py -> src/gui/main_tabs/trading_tab_surface.py
    src/gui/main_tabs/status_log_surface.py -> src/gui/main_tabs/trade_charts_tab_surface.py
    src/gui/main_tabs/system_status_tab_surface.py -> src/gui/main_tabs/main_window_surface.py
    src/gui/main_tabs/trade_charts_tab_surface.py -> src/gui/main_tabs/market_inspector_surface.py
    src/gui/main_tabs/trading_tab_surface.py -> src/gui/main_tabs/asset_class_surface.py
    src/gui/main_tabs/trading_tab_surface.py -> src/gui/main_tabs/exchange_tab_surface.py
    src/gui/main_tabs/trading_tab_surface.py -> src/gui/main_tabs/indicator_panel_surface.py
    src/gui/main_tabs/trading_tab_surface.py -> src/gui/main_tabs/main_window_surface.py
    src/gui/paper/paper_trading_tab_surface.py -> src/gui/main_tabs/asset_class_surface.py
    src/gui/paper/paper_trading_tab_surface.py -> src/gui/main_tabs/indicator_panel_surface.py
    src/gui/paper/paper_trading_tab_surface.py -> src/gui/main_tabs/main_window_surface.py
    src/gui/paper/paper_trading_tab_surface.py -> src/gui/main_tabs/status_log_surface.py
    src/gui/paper/paper_trading_tab_surface.py -> src/gui/main_tabs/trade_charts_tab_surface.py
    src/gui/paper/paper_trading_tab_surface.py -> src/gui/main_tabs/trading_tab_surface.py
```

### Group 3, 14 Modules

```mermaid
flowchart LR
    n_src_gui["src/gui: 14 modules, 26 arrows inside"]
```

```
inside src/gui, 26 arrows
    src/gui/buy_confirmation_dialog.py -> src/gui/variant_surface.py
    src/gui/history_tab.py -> src/gui/history_table_variant.py
    src/gui/history_table_variant.py -> src/gui/variant_surface.py
    src/gui/main_tabs/empty_tabs.py -> src/gui/variant_surface.py
    src/gui/main_tabs/header_strip.py -> src/gui/main_tabs/trading_tab.py
    src/gui/main_tabs/header_strip.py -> src/gui/variant_surface.py
    src/gui/main_tabs/trading_tab.py -> src/gui/variant_surface.py
    src/gui/paper/paper_react_trading_tab.py -> src/gui/variant_surface.py
    src/gui/paper/paper_trading_tab.py -> src/gui/main_tabs/header_strip.py
    src/gui/paper/paper_trading_tab.py -> src/gui/main_tabs/trading_tab.py
    src/gui/paper/paper_trading_tab.py -> src/gui/variant_surface.py
    src/gui/react_buy_confirmation.py -> src/gui/buy_confirmation_dialog.py
    src/gui/react_empty_tab.py -> src/gui/main_tabs/empty_tabs.py
    src/gui/react_history_tab.py -> src/gui/history_tab.py
    src/gui/simulator/sim_react_trading_tab.py -> src/gui/variant_surface.py
    src/gui/simulator/sim_trading_tab.py -> src/gui/variant_surface.py
    src/gui/variant_surface.py -> src/gui/buy_confirmation_dialog.py
    src/gui/variant_surface.py -> src/gui/history_tab.py
    src/gui/variant_surface.py -> src/gui/main_tabs/empty_tabs.py
    src/gui/variant_surface.py -> src/gui/paper/paper_react_trading_tab.py
    src/gui/variant_surface.py -> src/gui/paper/paper_trading_tab.py
    src/gui/variant_surface.py -> src/gui/react_buy_confirmation.py
    src/gui/variant_surface.py -> src/gui/react_empty_tab.py
    src/gui/variant_surface.py -> src/gui/react_history_tab.py
    src/gui/variant_surface.py -> src/gui/simulator/sim_react_trading_tab.py
    src/gui/variant_surface.py -> src/gui/simulator/sim_trading_tab.py
```

### Group 4, 10 Modules

```mermaid
flowchart LR
    n_src_simulator["src/simulator: 10 modules, 32 arrows inside"]
```

```
inside src/simulator, 32 arrows
    src/simulator/back_test.py -> src/simulator/parity_report.py
    src/simulator/back_test.py -> src/simulator/run_process.py
    src/simulator/back_test.py -> src/simulator/sim_bus.py
    src/simulator/bot_workers.py -> src/simulator/rezero_misses.py
    src/simulator/bot_workers.py -> src/simulator/run_process.py
    src/simulator/bot_workers.py -> src/simulator/sim_bus.py
    src/simulator/bot_workers.py -> src/simulator/user_back_test.py
    src/simulator/directed_back_test.py -> src/simulator/bot_workers.py
    src/simulator/directed_back_test.py -> src/simulator/rezero_misses.py
    src/simulator/directed_back_test.py -> src/simulator/run_process.py
    src/simulator/directed_back_test.py -> src/simulator/sim_bus.py
    src/simulator/parity_report.py -> src/simulator/back_test.py
    src/simulator/parity_report.py -> src/simulator/portfolio_battery.py
    src/simulator/parity_report.py -> src/simulator/sim_bus.py
    src/simulator/portfolio_battery.py -> src/simulator/back_test.py
    src/simulator/portfolio_battery.py -> src/simulator/parity_report.py
    src/simulator/portfolio_battery.py -> src/simulator/sim_bus.py
    src/simulator/portfolio_battery.py -> src/simulator/tablet_retrieval.py
    src/simulator/rezero_misses.py -> src/simulator/directed_back_test.py
    src/simulator/rezero_misses.py -> src/simulator/sim_bus.py
    src/simulator/run_process.py -> src/simulator/back_test.py
    src/simulator/run_process.py -> src/simulator/bot_workers.py
    src/simulator/run_process.py -> src/simulator/directed_back_test.py
    src/simulator/run_process.py -> src/simulator/portfolio_battery.py
    src/simulator/run_process.py -> src/simulator/rezero_misses.py
    src/simulator/run_process.py -> src/simulator/sim_bus.py
    src/simulator/run_process.py -> src/simulator/user_back_test.py
    src/simulator/sim_bus.py -> src/simulator/back_test.py
    src/simulator/tablet_retrieval.py -> src/simulator/back_test.py
    src/simulator/user_back_test.py -> src/simulator/bot_workers.py
    src/simulator/user_back_test.py -> src/simulator/run_process.py
    src/simulator/user_back_test.py -> src/simulator/sim_bus.py
```

### Group 5, 4 Modules

```mermaid
flowchart LR
    n_src_gui["src/gui: 4 modules, 8 arrows inside"]
```

```
inside src/gui, 8 arrows
    src/gui/bot_live_settings.py -> src/gui/live_settings/fold_chrome.py
    src/gui/bot_live_settings.py -> src/gui/live_settings/fold_tranches_tab.py
    src/gui/bot_live_settings.py -> src/gui/live_settings/stack_tranches_tab.py
    src/gui/live_settings/fold_chrome.py -> src/gui/bot_live_settings.py
    src/gui/live_settings/fold_tranches_tab.py -> src/gui/bot_live_settings.py
    src/gui/live_settings/fold_tranches_tab.py -> src/gui/live_settings/fold_chrome.py
    src/gui/live_settings/stack_tranches_tab.py -> src/gui/bot_live_settings.py
    src/gui/live_settings/stack_tranches_tab.py -> src/gui/live_settings/fold_chrome.py
```

### Group 6, 3 Modules

```mermaid
flowchart LR
    n_src_gui["src/gui: 3 modules, 4 arrows inside"]
```

```
inside src/gui, 4 arrows
    src/gui/bot_visualizer.py -> src/gui/visualizer/quick_routing.py
    src/gui/bot_visualizer.py -> src/gui/visualizer/wire_canvas.py
    src/gui/visualizer/quick_routing.py -> src/gui/bot_visualizer.py
    src/gui/visualizer/wire_canvas.py -> src/gui/bot_visualizer.py
```

### Group 7, 3 Modules

```mermaid
flowchart LR
    n_src_gui["src/gui: 3 modules, 4 arrows inside"]
```

```
inside src/gui, 4 arrows
    src/gui/paper/paper_bot_detail.py -> src/gui/paper/paper_fold_tranches_tab.py
    src/gui/paper/paper_bot_detail.py -> src/gui/paper/paper_stack_tranches_tab.py
    src/gui/paper/paper_fold_tranches_tab.py -> src/gui/paper/paper_bot_detail.py
    src/gui/paper/paper_stack_tranches_tab.py -> src/gui/paper/paper_bot_detail.py
```

### Group 8, 3 Modules

```mermaid
flowchart LR
    n_src_gui["src/gui: 3 modules, 4 arrows inside"]
```

```
inside src/gui, 4 arrows
    src/gui/simulator/sim_bot_detail.py -> src/gui/simulator/sim_fold_tranches_tab.py
    src/gui/simulator/sim_bot_detail.py -> src/gui/simulator/sim_stack_tranches_tab.py
    src/gui/simulator/sim_fold_tranches_tab.py -> src/gui/simulator/sim_bot_detail.py
    src/gui/simulator/sim_stack_tranches_tab.py -> src/gui/simulator/sim_bot_detail.py
```

### Group 9, 3 Modules

```mermaid
flowchart LR
    n_src_gui["src/gui: 3 modules, 5 arrows inside"]
```

```
inside src/gui, 5 arrows
    src/gui/widgets/bot_selection.py -> src/gui/widgets/bot_status_table.py
    src/gui/widgets/bot_selection.py -> src/gui/widgets/extractor_bot_table.py
    src/gui/widgets/bot_status_table.py -> src/gui/widgets/bot_selection.py
    src/gui/widgets/extractor_bot_table.py -> src/gui/widgets/bot_selection.py
    src/gui/widgets/extractor_bot_table.py -> src/gui/widgets/bot_status_table.py
```

### Group 10, 3 Modules

```mermaid
flowchart LR
    n_src_simulator["src/simulator: 3 modules, 5 arrows inside"]
```

```
inside src/simulator, 5 arrows
    src/simulator/live_code.py -> src/simulator/validation.py
    src/simulator/live_code.py -> src/simulator/ytd_snapshot.py
    src/simulator/validation.py -> src/simulator/live_code.py
    src/simulator/validation.py -> src/simulator/ytd_snapshot.py
    src/simulator/ytd_snapshot.py -> src/simulator/validation.py
```

### Group 11, 2 Modules

```mermaid
flowchart LR
    n_src_gui["src/gui: 2 modules, 2 arrows inside"]
```

```
inside src/gui, 2 arrows
    src/gui/fleet_creation.py -> src/gui/main_window.py
    src/gui/main_window.py -> src/gui/fleet_creation.py
```

### Group 12, 2 Modules

```mermaid
flowchart LR
    n_src_gui["src/gui: 2 modules, 2 arrows inside"]
```

```
inside src/gui, 2 arrows
    src/gui/main_tabs/bot_visualizer_surface.py -> src/gui/main_tabs/quick_routing_surface.py
    src/gui/main_tabs/quick_routing_surface.py -> src/gui/main_tabs/bot_visualizer_surface.py
```

### Group 13, 2 Modules

```mermaid
flowchart LR
    n_src_gui["src/gui: 2 modules, 2 arrows inside"]
```

```
inside src/gui, 2 arrows
    src/gui/market_inspector.py -> src/gui/market_inspector_topologies.py
    src/gui/market_inspector_topologies.py -> src/gui/market_inspector.py
```
