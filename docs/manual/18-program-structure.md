# Program Structure Maps

Reference. A butterfly chart for every module of the program, drawn from the code as it stands.
In the Simulator's copy, only the files the copy owns have a chart.
Each chart puts one module in the middle.
The modules that import it are on its left, and the modules it imports are on its right.
An arrow from A to B means that A imports B.
An arrow marked runs comes from a command the manual documents, or from a deploy script.

This command, run from the repository root, draws every page below:

```
python -m tools.butterfly_charts
```

If pydeps reads no arrow from a file outside `src/` that imports `src`, the command stops.
It names that file and writes no page.

The Python charts come from pydeps v3.0.9, the call-graph tool in the `dev` extra of `pyproject.toml`.
pydeps reads every import line, at the top of a file or inside a function.
It does not read a module that another loads by a name built while the program runs.

| Page | Charts |
| ---- | ------ |
| [src-core.md](18-program-structure/src-core.md) | 28 modules |
| [src-exchange.md](18-program-structure/src-exchange.md) | 36 modules |
| [src-gui-live_settings.md](18-program-structure/src-gui-live_settings.md) | 12 modules |
| [src-gui-main_tabs.md](18-program-structure/src-gui-main_tabs.md) | 90 modules |
| [src-gui-paper.md](18-program-structure/src-gui-paper.md) | 33 modules |
| [src-gui-simulator.md](18-program-structure/src-gui-simulator.md) | 33 modules |
| [src-gui-visualizer.md](18-program-structure/src-gui-visualizer.md) | 8 modules |
| [src-gui-widgets.md](18-program-structure/src-gui-widgets.md) | 19 modules |
| [src-gui.md](18-program-structure/src-gui.md) | 67 modules |
| [src-paper.md](18-program-structure/src-paper.md) | 11 modules |
| [src-simulator-clone.md](18-program-structure/src-simulator-clone.md) | 2 modules |
| [src-simulator.md](18-program-structure/src-simulator.md) | 24 modules |
| [src-stocks.md](18-program-structure/src-stocks.md) | 12 modules |
| [src-trading-container.md](18-program-structure/src-trading-container.md) | 8 modules |
| [src-trading-indicators.md](18-program-structure/src-trading-indicators.md) | 22 modules |
| [src-trading-scrumming.md](18-program-structure/src-trading-scrumming.md) | 16 modules |
| [src-trading-stone_tablets.md](18-program-structure/src-trading-stone_tablets.md) | 7 modules |
| [src-trading.md](18-program-structure/src-trading.md) | 49 modules |
| [src.md](18-program-structure/src.md) | 3 modules |
| [scripts.md](18-program-structure/scripts.md) | 95 scripts |

The pages draw 480 Python modules and 95 scripts.

## Cycle Groups

A cycle group is two or more modules that import each other round a loop.
pydeps reads 14 of them among the charted modules.

### Group 1, 91 Modules

```mermaid
flowchart LR
    n_src_core_encryption_py["src/core/encryption.py"] --> n_src_core_settings_py["src/core/settings.py"]
    n_src_core_logging_engine_py["src/core/logging_engine.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_core_logging_engine_py["src/core/logging_engine.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_core_notifications_py["src/core/notifications.py"] --> n_src_core_sms_engine_py["src/core/sms_engine.py"]
    n_src_core_price_age_py["src/core/price_age.py"] --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_core_price_age_py["src/core/price_age.py"] --> n_src_exchange_fetch_stall_py["src/exchange/fetch_stall.py"]
    n_src_core_settings_py["src/core/settings.py"] --> n_src_core_price_age_py["src/core/price_age.py"]
    n_src_core_settings_py["src/core/settings.py"] --> n_src_core_sms_engine_py["src/core/sms_engine.py"]
    n_src_core_sms_engine_py["src/core/sms_engine.py"] --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_core_state_manager_py["src/core/state_manager.py"] --> n_src_core_encryption_py["src/core/encryption.py"]
    n_src_core_trade_historian_py["src/core/trade_historian.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_core_trade_historian_py["src/core/trade_historian.py"] --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_core_trade_historian_py["src/core/trade_historian.py"] --> n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"]
    n_src_exchange_api_load_monitor_py["src/exchange/api_load_monitor.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_exchange_api_load_monitor_py["src/exchange/api_load_monitor.py"] --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_exchange_api_logger_py["src/exchange/api_logger.py"] --> n_src_core_logging_engine_py["src/core/logging_engine.py"]
    n_src_exchange_api_logger_py["src/exchange/api_logger.py"] --> n_src_core_notifications_py["src/core/notifications.py"]
    n_src_exchange_base_py["src/exchange/base.py"] --> n_src_core_price_age_py["src/core/price_age.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_core_encryption_py["src/core/encryption.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_core_notifications_py["src/core/notifications.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_core_price_age_py["src/core/price_age.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_core_trade_historian_py["src/core/trade_historian.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_exchange_api_load_monitor_py["src/exchange/api_load_monitor.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_exchange_fill_history_py["src/exchange/fill_history.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_exchange_market_inspector_fetcher_py["src/exchange/market_inspector_fetcher.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_exchange_market_pairs_scout_py["src/exchange/market_pairs_scout.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_exchange_venue_totals_py["src/exchange/venue_totals.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_exchange_currency_rate_monitor_py["src/exchange/currency_rate_monitor.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_exchange_currency_rate_monitor_py["src/exchange/currency_rate_monitor.py"] --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_exchange_data_pool_py["src/exchange/data_pool.py"] --> n_src_core_price_age_py["src/core/price_age.py"]
    n_src_exchange_data_pool_py["src/exchange/data_pool.py"] --> n_src_exchange_api_load_monitor_py["src/exchange/api_load_monitor.py"]
    n_src_exchange_data_pool_py["src/exchange/data_pool.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_exchange_data_pool_py["src/exchange/data_pool.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_exchange_data_pool_py["src/exchange/data_pool.py"] --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_exchange_data_pool_py["src/exchange/data_pool.py"] --> n_src_exchange_market_pairs_scout_py["src/exchange/market_pairs_scout.py"]
    n_src_exchange_data_pool_py["src/exchange/data_pool.py"] --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_exchange_data_pool_py["src/exchange/data_pool.py"] --> n_src_trading_stone_tablets_catch_up_py["src/trading/stone_tablets/catch_up.py"]
    n_src_exchange_data_pool_py["src/exchange/data_pool.py"] --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_exchange_fetch_stall_py["src/exchange/fetch_stall.py"] --> n_src_exchange_api_load_monitor_py["src/exchange/api_load_monitor.py"]
    n_src_exchange_fill_history_py["src/exchange/fill_history.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"] --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"] --> n_src_exchange_fill_history_py["src/exchange/fill_history.py"]
    n_src_exchange_history_read_contract_py["src/exchange/history_read_contract.py"] --> n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"]
    n_src_exchange_history_read_contract_py["src/exchange/history_read_contract.py"] --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
    n_src_exchange_market_inspector_fetcher_py["src/exchange/market_inspector_fetcher.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_exchange_market_inspector_fetcher_py["src/exchange/market_inspector_fetcher.py"] --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_exchange_market_inspector_fetcher_py["src/exchange/market_inspector_fetcher.py"] --> n_src_exchange_market_pairs_scout_py["src/exchange/market_pairs_scout.py"]
    n_src_exchange_market_inspector_fetcher_py["src/exchange/market_inspector_fetcher.py"] --> n_src_trading_stone_tablets_ra_fetcher_py["src/trading/stone_tablets/ra_fetcher.py"]
    n_src_exchange_market_pairs_scout_py["src/exchange/market_pairs_scout.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_exchange_market_pairs_scout_py["src/exchange/market_pairs_scout.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_exchange_market_pairs_scout_py["src/exchange/market_pairs_scout.py"] --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_exchange_market_pairs_scout_py["src/exchange/market_pairs_scout.py"] --> n_src_exchange_market_inspector_fetcher_py["src/exchange/market_inspector_fetcher.py"]
    n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_exchange_position_health_py["src/exchange/position_health.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_exchange_price_minutes_py["src/exchange/price_minutes.py"] --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_exchange_price_minutes_py["src/exchange/price_minutes.py"] --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_exchange_public_market_py["src/exchange/public_market.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_exchange_public_market_py["src/exchange/public_market.py"] --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_exchange_public_market_py["src/exchange/public_market.py"] --> n_src_exchange_market_inspector_fetcher_py["src/exchange/market_inspector_fetcher.py"]
    n_src_exchange_public_market_py["src/exchange/public_market.py"] --> n_src_exchange_robinhood_connector_py["src/exchange/robinhood_connector.py"]
    n_src_exchange_public_market_py["src/exchange/public_market.py"] --> n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"]
    n_src_exchange_robinhood_connector_py["src/exchange/robinhood_connector.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_exchange_robinhood_connector_py["src/exchange/robinhood_connector.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_exchange_robinhood_connector_py["src/exchange/robinhood_connector.py"] --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_exchange_robinhood_connector_py["src/exchange/robinhood_connector.py"] --> n_src_exchange_price_minutes_py["src/exchange/price_minutes.py"]
    n_src_exchange_robinhood_connector_py["src/exchange/robinhood_connector.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_exchange_robinhood_connector_py["src/exchange/robinhood_connector.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_exchange_venue_totals_py["src/exchange/venue_totals.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_exchange_venue_totals_py["src/exchange/venue_totals.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"] --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"]
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src_gui_theme_engine_py["src/gui/theme_engine.py"]
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_gui_theme_engine_py["src/gui/theme_engine.py"] --> n_src_core_settings_py["src/core/settings.py"]
    n_src_gui_tooltips_py["src/gui/tooltips.py"] --> n_src_gui_theme_engine_py["src/gui/theme_engine.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_stocks_etrade_connector_py["src/stocks/etrade_connector.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_stocks_fidelity_connector_py["src/stocks/fidelity_connector.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_stocks_ibkr_connector_py["src/stocks/ibkr_connector.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_stocks_robinhood_broker_py["src/stocks/robinhood_broker.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_stocks_schwab_connector_py["src/stocks/schwab_connector.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_stocks_tastytrade_connector_py["src/stocks/tastytrade_connector.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_stocks_webull_connector_py["src/stocks/webull_connector.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_stocks_broker_base_py["src/stocks/broker_base.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_broker_base_py["src/stocks/broker_base.py"] --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_stocks_etrade_connector_py["src/stocks/etrade_connector.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_stocks_etrade_connector_py["src/stocks/etrade_connector.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_etrade_connector_py["src/stocks/etrade_connector.py"] --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_stocks_etrade_connector_py["src/stocks/etrade_connector.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_stocks_etrade_connector_py["src/stocks/etrade_connector.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_stocks_fidelity_connector_py["src/stocks/fidelity_connector.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_fidelity_connector_py["src/stocks/fidelity_connector.py"] --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_stocks_fidelity_connector_py["src/stocks/fidelity_connector.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_stocks_fidelity_connector_py["src/stocks/fidelity_connector.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_stocks_ibkr_connector_py["src/stocks/ibkr_connector.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_stocks_ibkr_connector_py["src/stocks/ibkr_connector.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_ibkr_connector_py["src/stocks/ibkr_connector.py"] --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_stocks_ibkr_connector_py["src/stocks/ibkr_connector.py"] --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_stocks_ibkr_connector_py["src/stocks/ibkr_connector.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_stocks_ibkr_connector_py["src/stocks/ibkr_connector.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_stocks_robinhood_broker_py["src/stocks/robinhood_broker.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_stocks_robinhood_broker_py["src/stocks/robinhood_broker.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_robinhood_broker_py["src/stocks/robinhood_broker.py"] --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_stocks_robinhood_broker_py["src/stocks/robinhood_broker.py"] --> n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"]
    n_src_stocks_schwab_connector_py["src/stocks/schwab_connector.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_schwab_connector_py["src/stocks/schwab_connector.py"] --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_stocks_schwab_connector_py["src/stocks/schwab_connector.py"] --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_stocks_schwab_connector_py["src/stocks/schwab_connector.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_stocks_schwab_connector_py["src/stocks/schwab_connector.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_stocks_tastytrade_connector_py["src/stocks/tastytrade_connector.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_stocks_tastytrade_connector_py["src/stocks/tastytrade_connector.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_tastytrade_connector_py["src/stocks/tastytrade_connector.py"] --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_stocks_tastytrade_connector_py["src/stocks/tastytrade_connector.py"] --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_stocks_tastytrade_connector_py["src/stocks/tastytrade_connector.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_stocks_tastytrade_connector_py["src/stocks/tastytrade_connector.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_stocks_webull_connector_py["src/stocks/webull_connector.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_stocks_webull_connector_py["src/stocks/webull_connector.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_webull_connector_py["src/stocks/webull_connector.py"] --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_stocks_webull_connector_py["src/stocks/webull_connector.py"] --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_stocks_webull_connector_py["src/stocks/webull_connector.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_stocks_webull_connector_py["src/stocks/webull_connector.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_scrumming_circuit_breakers_py["src/trading/scrumming/circuit_breakers.py"]
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"]
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_vote_floor_py["src/trading/vote_floor.py"]
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_gui_native_chart_py["src/gui/native_chart.py"]
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"]
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"]
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_trading_ata_venue_folders_py["src/trading/ata_venue_folders.py"]
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"] --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_trading_ata_spm_send_py["src/trading/ata_spm_send.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_ata_spm_send_py["src/trading/ata_spm_send.py"] --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_trading_ata_spm_send_py["src/trading/ata_spm_send.py"] --> n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"]
    n_src_trading_ata_spm_send_py["src/trading/ata_spm_send.py"] --> n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"]
    n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"] --> n_src_stocks_robinhood_broker_py["src/stocks/robinhood_broker.py"]
    n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"] --> n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"]
    n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"] --> n_src_trading_ata_spm_send_py["src/trading/ata_spm_send.py"]
    n_src_trading_ata_venue_folders_py["src/trading/ata_venue_folders.py"] --> n_src_gui_native_chart_py["src/gui/native_chart.py"]
    n_src_trading_ata_venue_folders_py["src/trading/ata_venue_folders.py"] --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_trading_ata_venue_folders_py["src/trading/ata_venue_folders.py"] --> n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"]
    n_src_trading_band_touch_py["src/trading/band_touch.py"] --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_trading_band_touch_py["src/trading/band_touch.py"] --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_core_notifications_py["src/core/notifications.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_core_price_age_py["src/core/price_age.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_bot_variants_py["src/trading/bot_variants.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_container_order_watch_py["src/trading/container/order_watch.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_live_monitor_py["src/trading/live_monitor.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_market_cycles_py["src/trading/market_cycles.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_pnl_periods_py["src/trading/pnl_periods.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_wallet_reservations_py["src/trading/wallet_reservations.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_zone_phase_py["src/trading/zone_phase.py"]
    n_src_trading_bot_variants_py["src/trading/bot_variants.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_bot_variants_py["src/trading/bot_variants.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_buy_safety_py["src/trading/buy_safety.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_candle_feed_py["src/trading/candle_feed.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_candle_feed_py["src/trading/candle_feed.py"] --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_trading_candle_feed_py["src/trading/candle_feed.py"] --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_trading_candle_feed_py["src/trading/candle_feed.py"] --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_candle_feed_py["src/trading/candle_feed.py"] --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_trading_candle_feed_py["src/trading/candle_feed.py"] --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_container___init___py["src/trading/container/__init__.py"] --> n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"]
    n_src_trading_container___init___py["src/trading/container/__init__.py"] --> n_src_trading_container_registry_py["src/trading/container/registry.py"]
    n_src_trading_container___init___py["src/trading/container/__init__.py"] --> n_src_trading_container_restore_py["src/trading/container/restore.py"]
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_exchange_currency_rate_monitor_py["src/exchange/currency_rate_monitor.py"]
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"]
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_exchange_history_read_contract_py["src/exchange/history_read_contract.py"]
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_market_cycles_py["src/trading/market_cycles.py"]
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_pnl_periods_py["src/trading/pnl_periods.py"]
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"]
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_trading_container_config_py["src/trading/container/config.py"] --> n_src_core_settings_py["src/core/settings.py"]
    n_src_trading_container_config_py["src/trading/container/config.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_trading_container_order_watch_py["src/trading/container/order_watch.py"] --> n_src_core_price_age_py["src/core/price_age.py"]
    n_src_trading_container_order_watch_py["src/trading/container/order_watch.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_container_registry_py["src/trading/container/registry.py"] --> n_src_exchange_market_pairs_scout_py["src/exchange/market_pairs_scout.py"]
    n_src_trading_container_registry_py["src/trading/container/registry.py"] --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_container_registry_py["src/trading/container/registry.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_container_registry_py["src/trading/container/registry.py"] --> n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"]
    n_src_trading_container_registry_py["src/trading/container/registry.py"] --> n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"]
    n_src_trading_container_registry_py["src/trading/container/registry.py"] --> n_src_trading_wallet_reservations_py["src/trading/wallet_reservations.py"]
    n_src_trading_container_restore_py["src/trading/container/restore.py"] --> n_src_core_state_manager_py["src/core/state_manager.py"]
    n_src_trading_container_restore_py["src/trading/container/restore.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_container_restore_py["src/trading/container/restore.py"] --> n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"]
    n_src_trading_container_restore_py["src/trading/container/restore.py"] --> n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"]
    n_src_trading_container_restore_py["src/trading/container/restore.py"] --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_buy_safety_py["src/trading/buy_safety.py"]
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_container_order_watch_py["src/trading/container/order_watch.py"]
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"]
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_ta_signal_provider_py["src/trading/ta_signal_provider.py"]
    n_src_trading_gate_chain_py["src/trading/gate_chain.py"] --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"] --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_trading_live_monitor_py["src/trading/live_monitor.py"] --> n_src_core_settings_py["src/core/settings.py"]
    n_src_trading_market_cycles_py["src/trading/market_cycles.py"] --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_trading_market_cycles_py["src/trading/market_cycles.py"] --> n_src_trading_stone_tablets_catch_up_py["src/trading/stone_tablets/catch_up.py"]
    n_src_trading_market_cycles_py["src/trading/market_cycles.py"] --> n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"]
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_core_settings_py["src/core/settings.py"]
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"]
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_pnl_periods_py["src/trading/pnl_periods.py"] --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_trading_pnl_periods_py["src/trading/pnl_periods.py"] --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_trading_pnl_periods_py["src/trading/pnl_periods.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_pnl_periods_py["src/trading/pnl_periods.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_pnl_periods_py["src/trading/pnl_periods.py"] --> n_src_trading_value_record_py["src/trading/value_record.py"]
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_capital_reservation_mixin_py["src/trading/scrumming/capital_reservation_mixin.py"]
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_circuit_breakers_py["src/trading/scrumming/circuit_breakers.py"]
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"]
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"]
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"]
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"]
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"]
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"]
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"]
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"]
    n_src_trading_scrumming_capital_reservation_mixin_py["src/trading/scrumming/capital_reservation_mixin.py"] --> n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"]
    n_src_trading_scrumming_circuit_breakers_py["src/trading/scrumming/circuit_breakers.py"] --> n_src_core_notifications_py["src/core/notifications.py"]
    n_src_trading_scrumming_circuit_breakers_py["src/trading/scrumming/circuit_breakers.py"] --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_circuit_breakers_py["src/trading/scrumming/circuit_breakers.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_circuit_breakers_py["src/trading/scrumming/circuit_breakers.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_circuit_breakers_py["src/trading/scrumming/circuit_breakers.py"] --> n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"]
    n_src_trading_scrumming_distribution_py["src/trading/scrumming/distribution.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_distribution_py["src/trading/scrumming/distribution.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_distribution_py["src/trading/scrumming/distribution.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_core_notifications_py["src/core/notifications.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_bot_variants_py["src/trading/bot_variants.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_buy_safety_py["src/trading/buy_safety.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_container_order_watch_py["src/trading/container/order_watch.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_wallet_reservations_py["src/trading/wallet_reservations.py"]
    n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"] --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"] --> n_src_trading_bot_variants_py["src/trading/bot_variants.py"]
    n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"] --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
    n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"] --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"] --> n_src_exchange_fill_history_py["src/exchange/fill_history.py"]
    n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"] --> n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"]
    n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"] --> n_src_exchange_position_health_py["src/exchange/position_health.py"]
    n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"] --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_reentry_py["src/trading/scrumming/reentry.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_restart_restore_py["src/trading/scrumming/restart_restore.py"] --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_restart_restore_py["src/trading/scrumming/restart_restore.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"] --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"] --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"] --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"] --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"] --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
    n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"] --> n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"]
    n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"] --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"] --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_scrumming_distribution_py["src/trading/scrumming/distribution.py"]
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"]
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_scrumming_restart_restore_py["src/trading/scrumming/restart_restore.py"]
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"]
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_core_notifications_py["src/core/notifications.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_bot_variants_py["src/trading/bot_variants.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_container_order_watch_py["src/trading/container/order_watch.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_scrumming_distribution_py["src/trading/scrumming/distribution.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_scrumming_reentry_py["src/trading/scrumming/reentry.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_scrumming_restart_restore_py["src/trading/scrumming/restart_restore.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"] --> n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"]
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"] --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"] --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"] --> n_src_trading_wallet_reservations_py["src/trading/wallet_reservations.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_core_notifications_py["src/core/notifications.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_core_price_age_py["src/core/price_age.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_core_settings_py["src/core/settings.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_bot_variants_py["src/trading/bot_variants.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_container_order_watch_py["src/trading/container/order_watch.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_scrumming_reentry_py["src/trading/scrumming/reentry.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_vote_floor_py["src/trading/vote_floor.py"]
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_zone_phase_py["src/trading/zone_phase.py"]
    n_src_trading_smart_wire_py["src/trading/smart_wire.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_smart_wire_py["src/trading/smart_wire.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_stone_tablets_catch_up_py["src/trading/stone_tablets/catch_up.py"] --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_stone_tablets_catch_up_py["src/trading/stone_tablets/catch_up.py"] --> n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"]
    n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"] --> n_src_core_state_manager_py["src/core/state_manager.py"]
    n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"] --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"] --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"] --> n_src_exchange_price_minutes_py["src/exchange/price_minutes.py"]
    n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"] --> n_src_exchange_public_market_py["src/exchange/public_market.py"]
    n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"] --> n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"]
    n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"] --> n_src_trading_stone_tablets_catch_up_py["src/trading/stone_tablets/catch_up.py"]
    n_src_trading_stone_tablets_ra_fetcher_py["src/trading/stone_tablets/ra_fetcher.py"] --> n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"]
    n_src_trading_ta_engine_py["src/trading/ta_engine.py"] --> n_src_core_settings_py["src/core/settings.py"]
    n_src_trading_ta_engine_py["src/trading/ta_engine.py"] --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_trading_ta_signal_provider_py["src/trading/ta_signal_provider.py"] --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_ta_signal_provider_py["src/trading/ta_signal_provider.py"] --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_trading_ta_signal_provider_py["src/trading/ta_signal_provider.py"] --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_value_record_py["src/trading/value_record.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_value_record_py["src/trading/value_record.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_vote_boost_py["src/trading/vote_boost.py"] --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_trading_vote_boost_py["src/trading/vote_boost.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_vote_boost_py["src/trading/vote_boost.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_vote_boost_py["src/trading/vote_boost.py"] --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_trading_vote_boost_py["src/trading/vote_boost.py"] --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_vote_floor_py["src/trading/vote_floor.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_vote_floor_py["src/trading/vote_floor.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_vote_floor_py["src/trading/vote_floor.py"] --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_vote_floor_py["src/trading/vote_floor.py"] --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_trading_wallet_reservations_py["src/trading/wallet_reservations.py"] --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_trading_zone_phase_py["src/trading/zone_phase.py"] --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_zone_phase_py["src/trading/zone_phase.py"] --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_zone_phase_py["src/trading/zone_phase.py"] --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_zone_phase_py["src/trading/zone_phase.py"] --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_zone_phase_py["src/trading/zone_phase.py"] --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
```

### Group 2, 13 Modules

```mermaid
flowchart LR
    n_src_gui_buy_confirmation_dialog_py["src/gui/buy_confirmation_dialog.py"] --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src_gui_history_table_variant_py["src/gui/history_table_variant.py"]
    n_src_gui_history_table_variant_py["src/gui/history_table_variant.py"] --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
    n_src_gui_main_tabs_empty_tabs_py["src/gui/main_tabs/empty_tabs.py"] --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
    n_src_gui_main_tabs_header_strip_py["src/gui/main_tabs/header_strip.py"] --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_main_tabs_header_strip_py["src/gui/main_tabs/header_strip.py"]
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
    n_src_gui_react_buy_confirmation_py["src/gui/react_buy_confirmation.py"] --> n_src_gui_buy_confirmation_dialog_py["src/gui/buy_confirmation_dialog.py"]
    n_src_gui_react_empty_tab_py["src/gui/react_empty_tab.py"] --> n_src_gui_main_tabs_empty_tabs_py["src/gui/main_tabs/empty_tabs.py"]
    n_src_gui_react_history_tab_py["src/gui/react_history_tab.py"] --> n_src_gui_history_tab_py["src/gui/history_tab.py"]
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_buy_confirmation_dialog_py["src/gui/buy_confirmation_dialog.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_history_tab_py["src/gui/history_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_main_tabs_empty_tabs_py["src/gui/main_tabs/empty_tabs.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_buy_confirmation_py["src/gui/react_buy_confirmation.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_empty_tab_py["src/gui/react_empty_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_history_tab_py["src/gui/react_history_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"]
```

### Group 3, 6 Modules

```mermaid
flowchart LR
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"]
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"]
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_main_tabs_system_status_tab_surface_py["src/gui/main_tabs/system_status_tab_surface.py"]
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_src_gui_main_tabs_system_status_tab_surface_py["src/gui/main_tabs/system_status_tab_surface.py"] --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"] --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"]
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
```

### Group 4, 5 Modules

```mermaid
flowchart LR
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_simulator_parity_report_py["src/simulator/parity_report.py"]
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"]
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_parity_report_py["src/simulator/parity_report.py"]
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_tablet_retrieval_py["src/simulator/tablet_retrieval.py"]
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_tablet_retrieval_py["src/simulator/tablet_retrieval.py"] --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
```

### Group 5, 4 Modules

```mermaid
flowchart LR
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"]
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"]
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"]
    n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"] --> n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"]
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"]
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"]
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"]
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"]
```

### Group 6, 3 Modules

```mermaid
flowchart LR
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"]
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_gui_visualizer_wire_canvas_py["src/gui/visualizer/wire_canvas.py"]
    n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"] --> n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"]
    n_src_gui_visualizer_wire_canvas_py["src/gui/visualizer/wire_canvas.py"] --> n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"]
```

### Group 7, 3 Modules

```mermaid
flowchart LR
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"]
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"]
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"] --> n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"]
```

### Group 8, 3 Modules

```mermaid
flowchart LR
    n_src_gui_simulator_sim_bot_detail_py["src/gui/simulator/sim_bot_detail.py"] --> n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"]
    n_src_gui_simulator_sim_bot_detail_py["src/gui/simulator/sim_bot_detail.py"] --> n_src_gui_simulator_sim_stack_tranches_tab_py["src/gui/simulator/sim_stack_tranches_tab.py"]
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_gui_simulator_sim_bot_detail_py["src/gui/simulator/sim_bot_detail.py"]
    n_src_gui_simulator_sim_stack_tranches_tab_py["src/gui/simulator/sim_stack_tranches_tab.py"] --> n_src_gui_simulator_sim_bot_detail_py["src/gui/simulator/sim_bot_detail.py"]
```

### Group 9, 3 Modules

```mermaid
flowchart LR
    n_src_gui_widgets_bot_selection_py["src/gui/widgets/bot_selection.py"] --> n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"]
    n_src_gui_widgets_bot_selection_py["src/gui/widgets/bot_selection.py"] --> n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"]
    n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"] --> n_src_gui_widgets_bot_selection_py["src/gui/widgets/bot_selection.py"]
    n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"] --> n_src_gui_widgets_bot_selection_py["src/gui/widgets/bot_selection.py"]
    n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"] --> n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"]
```

### Group 10, 2 Modules

```mermaid
flowchart LR
    n_src_gui_fleet_creation_py["src/gui/fleet_creation.py"] --> n_src_gui_main_window_py["src/gui/main_window.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_fleet_creation_py["src/gui/fleet_creation.py"]
```

### Group 11, 2 Modules

```mermaid
flowchart LR
    n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"] --> n_src_gui_main_tabs_quick_routing_surface_py["src/gui/main_tabs/quick_routing_surface.py"]
    n_src_gui_main_tabs_quick_routing_surface_py["src/gui/main_tabs/quick_routing_surface.py"] --> n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"]
```

### Group 12, 2 Modules

```mermaid
flowchart LR
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"]
    n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"] --> n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"]
```

### Group 13, 2 Modules

```mermaid
flowchart LR
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_gui_market_inspector_topologies_py["src/gui/market_inspector_topologies.py"]
    n_src_gui_market_inspector_topologies_py["src/gui/market_inspector_topologies.py"] --> n_src_gui_market_inspector_py["src/gui/market_inspector.py"]
```

### Group 14, 2 Modules

```mermaid
flowchart LR
    n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"] --> n_src_simulator_run_process_py["src/simulator/run_process.py"]
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"]
```
