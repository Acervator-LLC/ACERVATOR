# Structure Map of src/stocks

Reference. One chart for each of the 12 Python modules in `src/stocks/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/stocks/__init__.py

Imported by 12. Imports 0.

```mermaid
flowchart LR
    n_src_stocks___init___py["src/stocks/__init__.py"]
    n_src_exchange_api_access_py["src/exchange/api_access.py"] --> n_src_stocks___init___py
    n_src_exchange_chart_data_py["src/exchange/chart_data.py"] --> n_src_stocks___init___py
    n_src_exchange_market_record_py["src/exchange/market_record.py"] --> n_src_stocks___init___py
    n_src_exchange_public_market_py["src/exchange/public_market.py"] --> n_src_stocks___init___py
    n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"] --> n_src_stocks___init___py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_stocks___init___py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_stocks___init___py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_stocks___init___py
    n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"] --> n_src_stocks___init___py
    n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"] --> n_src_stocks___init___py
    n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"] --> n_src_stocks___init___py
    n_unreached_gui_stock_main_window_py["unreached/gui/stock_main_window.py"] --> n_src_stocks___init___py
```

### src/stocks/alpaca_connector.py

Imported by 8. Imports 15.

```mermaid
flowchart LR
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"]
    n_src_exchange_api_access_py["src/exchange/api_access.py"] --> n_src_stocks_alpaca_connector_py
    n_src_exchange_market_record_py["src/exchange/market_record.py"] --> n_src_stocks_alpaca_connector_py
    n_src_exchange_public_market_py["src/exchange/public_market.py"] --> n_src_stocks_alpaca_connector_py
    n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"] --> n_src_stocks_alpaca_connector_py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_stocks_alpaca_connector_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_stocks_alpaca_connector_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_stocks_alpaca_connector_py
    n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"] --> n_src_stocks_alpaca_connector_py
    n_src_stocks_alpaca_connector_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_stocks_alpaca_connector_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_stocks_alpaca_connector_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_alpaca_connector_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_stocks_alpaca_connector_py --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_stocks_alpaca_connector_py --> n_src_stocks_etrade_connector_py["src/stocks/etrade_connector.py"]
    n_src_stocks_alpaca_connector_py --> n_src_stocks_fidelity_connector_py["src/stocks/fidelity_connector.py"]
    n_src_stocks_alpaca_connector_py --> n_src_stocks_ibkr_connector_py["src/stocks/ibkr_connector.py"]
    n_src_stocks_alpaca_connector_py --> n_src_stocks_robinhood_broker_py["src/stocks/robinhood_broker.py"]
    n_src_stocks_alpaca_connector_py --> n_src_stocks_schwab_connector_py["src/stocks/schwab_connector.py"]
    n_src_stocks_alpaca_connector_py --> n_src_stocks_tastytrade_connector_py["src/stocks/tastytrade_connector.py"]
    n_src_stocks_alpaca_connector_py --> n_src_stocks_webull_connector_py["src/stocks/webull_connector.py"]
    n_src_stocks_alpaca_connector_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_stocks_alpaca_connector_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_stocks_alpaca_connector_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/stocks/broker_base.py

Imported by 11. Imports 3.

```mermaid
flowchart LR
    n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_exchange_chart_data_py["src/exchange/chart_data.py"] --> n_src_stocks_broker_base_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_stocks_broker_base_py
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_stocks_broker_base_py
    n_src_stocks_broker_exchange_py["src/stocks/broker_exchange.py"] --> n_src_stocks_broker_base_py
    n_src_stocks_etrade_connector_py["src/stocks/etrade_connector.py"] --> n_src_stocks_broker_base_py
    n_src_stocks_fidelity_connector_py["src/stocks/fidelity_connector.py"] --> n_src_stocks_broker_base_py
    n_src_stocks_ibkr_connector_py["src/stocks/ibkr_connector.py"] --> n_src_stocks_broker_base_py
    n_src_stocks_robinhood_broker_py["src/stocks/robinhood_broker.py"] --> n_src_stocks_broker_base_py
    n_src_stocks_schwab_connector_py["src/stocks/schwab_connector.py"] --> n_src_stocks_broker_base_py
    n_src_stocks_tastytrade_connector_py["src/stocks/tastytrade_connector.py"] --> n_src_stocks_broker_base_py
    n_src_stocks_webull_connector_py["src/stocks/webull_connector.py"] --> n_src_stocks_broker_base_py
    n_src_stocks_broker_base_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_stocks_broker_base_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_broker_base_py --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
```

### src/stocks/broker_exchange.py

Imported by 2. Imports 6.

```mermaid
flowchart LR
    n_src_stocks_broker_exchange_py["src/stocks/broker_exchange.py"]
    n_src_exchange_chart_data_py["src/exchange/chart_data.py"] --> n_src_stocks_broker_exchange_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_stocks_broker_exchange_py
    n_src_stocks_broker_exchange_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_stocks_broker_exchange_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_broker_exchange_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_stocks_broker_exchange_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_stocks_broker_exchange_py --> n_src_exchange_venue_totals_py["src/exchange/venue_totals.py"]
    n_src_stocks_broker_exchange_py --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
```

### src/stocks/etrade_connector.py

Imported by 2. Imports 8.

```mermaid
flowchart LR
    n_src_stocks_etrade_connector_py["src/stocks/etrade_connector.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_stocks_etrade_connector_py
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_stocks_etrade_connector_py
    n_src_stocks_etrade_connector_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_stocks_etrade_connector_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_stocks_etrade_connector_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_etrade_connector_py --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_stocks_etrade_connector_py --> n_src_stocks_market_hours_py["src/stocks/market_hours.py"]
    n_src_stocks_etrade_connector_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_stocks_etrade_connector_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_stocks_etrade_connector_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/stocks/fidelity_connector.py

Imported by 1. Imports 7.

```mermaid
flowchart LR
    n_src_stocks_fidelity_connector_py["src/stocks/fidelity_connector.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_stocks_fidelity_connector_py
    n_src_stocks_fidelity_connector_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_stocks_fidelity_connector_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_fidelity_connector_py --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_stocks_fidelity_connector_py --> n_src_stocks_market_hours_py["src/stocks/market_hours.py"]
    n_src_stocks_fidelity_connector_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_stocks_fidelity_connector_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_stocks_fidelity_connector_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/stocks/ibkr_connector.py

Imported by 1. Imports 9.

```mermaid
flowchart LR
    n_src_stocks_ibkr_connector_py["src/stocks/ibkr_connector.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_stocks_ibkr_connector_py
    n_src_stocks_ibkr_connector_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_stocks_ibkr_connector_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_stocks_ibkr_connector_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_ibkr_connector_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_stocks_ibkr_connector_py --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_stocks_ibkr_connector_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_stocks_ibkr_connector_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_stocks_ibkr_connector_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_stocks_ibkr_connector_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/stocks/market_hours.py

Imported by 4. Imports 0.

```mermaid
flowchart LR
    n_src_stocks_market_hours_py["src/stocks/market_hours.py"]
    n_src_stocks_etrade_connector_py["src/stocks/etrade_connector.py"] --> n_src_stocks_market_hours_py
    n_src_stocks_fidelity_connector_py["src/stocks/fidelity_connector.py"] --> n_src_stocks_market_hours_py
    n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"] --> n_src_stocks_market_hours_py
    n_unreached_gui_stock_main_window_py["unreached/gui/stock_main_window.py"] --> n_src_stocks_market_hours_py
```

### src/stocks/robinhood_broker.py

Imported by 2. Imports 8.

```mermaid
flowchart LR
    n_src_stocks_robinhood_broker_py["src/stocks/robinhood_broker.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_stocks_robinhood_broker_py
    n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"] --> n_src_stocks_robinhood_broker_py
    n_src_stocks_robinhood_broker_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_stocks_robinhood_broker_py --> n_src_core_safe_url_py["src/core/safe_url.py"]
    n_src_stocks_robinhood_broker_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_stocks_robinhood_broker_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_stocks_robinhood_broker_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_robinhood_broker_py --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_stocks_robinhood_broker_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_stocks_robinhood_broker_py --> n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"]
```

### src/stocks/schwab_connector.py

Imported by 1. Imports 7.

```mermaid
flowchart LR
    n_src_stocks_schwab_connector_py["src/stocks/schwab_connector.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_stocks_schwab_connector_py
    n_src_stocks_schwab_connector_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_stocks_schwab_connector_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_schwab_connector_py --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_stocks_schwab_connector_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_stocks_schwab_connector_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_stocks_schwab_connector_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_stocks_schwab_connector_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/stocks/tastytrade_connector.py

Imported by 1. Imports 8.

```mermaid
flowchart LR
    n_src_stocks_tastytrade_connector_py["src/stocks/tastytrade_connector.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_stocks_tastytrade_connector_py
    n_src_stocks_tastytrade_connector_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_stocks_tastytrade_connector_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_stocks_tastytrade_connector_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_tastytrade_connector_py --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_stocks_tastytrade_connector_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_stocks_tastytrade_connector_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_stocks_tastytrade_connector_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_stocks_tastytrade_connector_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/stocks/webull_connector.py

Imported by 1. Imports 10.

```mermaid
flowchart LR
    n_src_stocks_webull_connector_py["src/stocks/webull_connector.py"]
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_stocks_webull_connector_py
    n_src_stocks_webull_connector_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_stocks_webull_connector_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_stocks_webull_connector_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_stocks_webull_connector_py --> n_src_exchange_product_pages_py["src/exchange/product_pages.py"]
    n_src_stocks_webull_connector_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_stocks_webull_connector_py --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_stocks_webull_connector_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_stocks_webull_connector_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_stocks_webull_connector_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_stocks_webull_connector_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```
