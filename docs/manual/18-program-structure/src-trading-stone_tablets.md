# Structure Map of src/trading/stone_tablets

Reference. One chart for each of the 7 Python modules in `src/trading/stone_tablets/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/trading/stone_tablets/__init__.py

Imported by 21. Imports 1.

```mermaid
flowchart LR
    n_src_trading_stone_tablets___init___py["src/trading/stone_tablets/__init__.py"]
    n_dev_harness_harness_decision_diff_py["dev_harness/harness/decision_diff.py"] --> n_src_trading_stone_tablets___init___py
    n_main_py["main.py"] --> n_src_trading_stone_tablets___init___py
    n_src_exchange_data_pool_py["src/exchange/data_pool.py"] --> n_src_trading_stone_tablets___init___py
    n_src_exchange_market_inspector_fetcher_py["src/exchange/market_inspector_fetcher.py"] --> n_src_trading_stone_tablets___init___py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_trading_stone_tablets___init___py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_trading_stone_tablets___init___py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_trading_stone_tablets___init___py
    n_src_paper_paper_exchange_py["src/paper/paper_exchange.py"] --> n_src_trading_stone_tablets___init___py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_stone_tablets___init___py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_trading_stone_tablets___init___py
    n_src_simulator_live_run_py["src/simulator/live_run.py"] --> n_src_trading_stone_tablets___init___py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_trading_stone_tablets___init___py
    n_src_simulator_read_only_connector_py["src/simulator/read_only_connector.py"] --> n_src_trading_stone_tablets___init___py
    n_src_simulator_tablet_retrieval_py["src/simulator/tablet_retrieval.py"] --> n_src_trading_stone_tablets___init___py
    n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"] --> n_src_trading_stone_tablets___init___py
    n_src_simulator_tablet_venue_py["src/simulator/tablet_venue.py"] --> n_src_trading_stone_tablets___init___py
    n_src_trading_ata_asset_maps_py["src/trading/ata_asset_maps.py"] --> n_src_trading_stone_tablets___init___py
    n_src_trading_market_cycles_py["src/trading/market_cycles.py"] --> n_src_trading_stone_tablets___init___py
    n_tests_conftest_py["tests/conftest.py"] --> n_src_trading_stone_tablets___init___py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src_trading_stone_tablets___init___py
    n_unreached_trading_stone_tablets_ra_import_py["unreached/trading/stone_tablets/ra_import.py"] --> n_src_trading_stone_tablets___init___py
    n_src_trading_stone_tablets___init___py --> n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"]
```

### src/trading/stone_tablets/catch_up.py

Imported by 5. Imports 5.

```mermaid
flowchart LR
    n_src_trading_stone_tablets_catch_up_py["src/trading/stone_tablets/catch_up.py"]
    n_main_py["main.py"] --> n_src_trading_stone_tablets_catch_up_py
    n_src_exchange_data_pool_py["src/exchange/data_pool.py"] --> n_src_trading_stone_tablets_catch_up_py
    n_src_trading_market_cycles_py["src/trading/market_cycles.py"] --> n_src_trading_stone_tablets_catch_up_py
    n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"] --> n_src_trading_stone_tablets_catch_up_py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src_trading_stone_tablets_catch_up_py
    n_src_trading_stone_tablets_catch_up_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_stone_tablets_catch_up_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_stone_tablets_catch_up_py --> n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"]
    n_src_trading_stone_tablets_catch_up_py --> n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"]
    n_src_trading_stone_tablets_catch_up_py --> n_src_trading_stone_tablets_storage_py["src/trading/stone_tablets/storage.py"]
```

### src/trading/stone_tablets/fetcher.py

Imported by 7. Imports 14. Run by 1.

```mermaid
flowchart LR
    n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"]
    n_python__m_src_trading_stone_tablets_fetcher["python -m src.trading.stone_tablets.fetcher"] -->|runs| n_src_trading_stone_tablets_fetcher_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_stone_tablets_fetcher_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_trading_stone_tablets_fetcher_py
    n_src_simulator_read_only_connector_py["src/simulator/read_only_connector.py"] --> n_src_trading_stone_tablets_fetcher_py
    n_src_simulator_tablet_retrieval_py["src/simulator/tablet_retrieval.py"] --> n_src_trading_stone_tablets_fetcher_py
    n_src_trading_market_cycles_py["src/trading/market_cycles.py"] --> n_src_trading_stone_tablets_fetcher_py
    n_src_trading_stone_tablets_catch_up_py["src/trading/stone_tablets/catch_up.py"] --> n_src_trading_stone_tablets_fetcher_py
    n_src_trading_stone_tablets_ra_fetcher_py["src/trading/stone_tablets/ra_fetcher.py"] --> n_src_trading_stone_tablets_fetcher_py
    n_src_trading_stone_tablets_fetcher_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_stone_tablets_fetcher_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_stone_tablets_fetcher_py --> n_src_core_retry_py["src/core/retry.py"]
    n_src_trading_stone_tablets_fetcher_py --> n_src_core_state_manager_py["src/core/state_manager.py"]
    n_src_trading_stone_tablets_fetcher_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_stone_tablets_fetcher_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_trading_stone_tablets_fetcher_py --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_trading_stone_tablets_fetcher_py --> n_src_exchange_price_minutes_py["src/exchange/price_minutes.py"]
    n_src_trading_stone_tablets_fetcher_py --> n_src_exchange_public_market_py["src/exchange/public_market.py"]
    n_src_trading_stone_tablets_fetcher_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_trading_stone_tablets_fetcher_py --> n_src_stocks___init___py["src/stocks/__init__.py"]
    n_src_trading_stone_tablets_fetcher_py --> n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"]
    n_src_trading_stone_tablets_fetcher_py --> n_src_trading_stone_tablets_catch_up_py["src/trading/stone_tablets/catch_up.py"]
    n_src_trading_stone_tablets_fetcher_py --> n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"]
```

### src/trading/stone_tablets/ra_fetcher.py

Imported by 5. Imports 8.

```mermaid
flowchart LR
    n_src_trading_stone_tablets_ra_fetcher_py["src/trading/stone_tablets/ra_fetcher.py"]
    n_src_exchange_market_inspector_fetcher_py["src/exchange/market_inspector_fetcher.py"] --> n_src_trading_stone_tablets_ra_fetcher_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_trading_stone_tablets_ra_fetcher_py
    n_src_trading_ata_asset_maps_py["src/trading/ata_asset_maps.py"] --> n_src_trading_stone_tablets_ra_fetcher_py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src_trading_stone_tablets_ra_fetcher_py
    n_unreached_trading_stone_tablets_ra_import_py["unreached/trading/stone_tablets/ra_import.py"] --> n_src_trading_stone_tablets_ra_fetcher_py
    n_src_trading_stone_tablets_ra_fetcher_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_stone_tablets_ra_fetcher_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_stone_tablets_ra_fetcher_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_trading_stone_tablets_ra_fetcher_py --> n_src_core_retry_py["src/core/retry.py"]
    n_src_trading_stone_tablets_ra_fetcher_py --> n_src_core_safe_url_py["src/core/safe_url.py"]
    n_src_trading_stone_tablets_ra_fetcher_py --> n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"]
    n_src_trading_stone_tablets_ra_fetcher_py --> n_src_trading_stone_tablets_ra_paths_py["src/trading/stone_tablets/ra_paths.py"]
    n_src_trading_stone_tablets_ra_fetcher_py --> n_src_trading_stone_tablets_storage_py["src/trading/stone_tablets/storage.py"]
```

### src/trading/stone_tablets/ra_paths.py

Imported by 3. Imports 0.

```mermaid
flowchart LR
    n_src_trading_stone_tablets_ra_paths_py["src/trading/stone_tablets/ra_paths.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_trading_stone_tablets_ra_paths_py
    n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"] --> n_src_trading_stone_tablets_ra_paths_py
    n_src_trading_stone_tablets_ra_fetcher_py["src/trading/stone_tablets/ra_fetcher.py"] --> n_src_trading_stone_tablets_ra_paths_py
```

### src/trading/stone_tablets/registry.py

Imported by 13. Imports 3.

```mermaid
flowchart LR
    n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"]
    n_src_exchange_market_inspector_fetcher_py["src/exchange/market_inspector_fetcher.py"] --> n_src_trading_stone_tablets_registry_py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_trading_stone_tablets_registry_py
    n_src_paper_paper_exchange_py["src/paper/paper_exchange.py"] --> n_src_trading_stone_tablets_registry_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_stone_tablets_registry_py
    n_src_simulator_live_run_py["src/simulator/live_run.py"] --> n_src_trading_stone_tablets_registry_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_trading_stone_tablets_registry_py
    n_src_simulator_read_only_connector_py["src/simulator/read_only_connector.py"] --> n_src_trading_stone_tablets_registry_py
    n_src_simulator_tablet_retrieval_py["src/simulator/tablet_retrieval.py"] --> n_src_trading_stone_tablets_registry_py
    n_src_simulator_tablet_venue_py["src/simulator/tablet_venue.py"] --> n_src_trading_stone_tablets_registry_py
    n_src_trading_market_cycles_py["src/trading/market_cycles.py"] --> n_src_trading_stone_tablets_registry_py
    n_src_trading_stone_tablets___init___py["src/trading/stone_tablets/__init__.py"] --> n_src_trading_stone_tablets_registry_py
    n_src_trading_stone_tablets_catch_up_py["src/trading/stone_tablets/catch_up.py"] --> n_src_trading_stone_tablets_registry_py
    n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"] --> n_src_trading_stone_tablets_registry_py
    n_src_trading_stone_tablets_registry_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_stone_tablets_registry_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_trading_stone_tablets_registry_py --> n_src_trading_stone_tablets_storage_py["src/trading/stone_tablets/storage.py"]
```

### src/trading/stone_tablets/storage.py

Imported by 13. Imports 3.

```mermaid
flowchart LR
    n_src_trading_stone_tablets_storage_py["src/trading/stone_tablets/storage.py"]
    n_dev_harness_harness_decision_diff_py["dev_harness/harness/decision_diff.py"] --> n_src_trading_stone_tablets_storage_py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_trading_stone_tablets_storage_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_trading_stone_tablets_storage_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_trading_stone_tablets_storage_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_trading_stone_tablets_storage_py
    n_src_simulator_tablet_retrieval_py["src/simulator/tablet_retrieval.py"] --> n_src_trading_stone_tablets_storage_py
    n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"] --> n_src_trading_stone_tablets_storage_py
    n_src_trading_market_cycles_py["src/trading/market_cycles.py"] --> n_src_trading_stone_tablets_storage_py
    n_src_trading_stone_tablets_catch_up_py["src/trading/stone_tablets/catch_up.py"] --> n_src_trading_stone_tablets_storage_py
    n_src_trading_stone_tablets_ra_fetcher_py["src/trading/stone_tablets/ra_fetcher.py"] --> n_src_trading_stone_tablets_storage_py
    n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"] --> n_src_trading_stone_tablets_storage_py
    n_tests_conftest_py["tests/conftest.py"] --> n_src_trading_stone_tablets_storage_py
    n_unreached_trading_stone_tablets_ra_import_py["unreached/trading/stone_tablets/ra_import.py"] --> n_src_trading_stone_tablets_storage_py
    n_src_trading_stone_tablets_storage_py --> n_src__version_py["src/_version.py"]
    n_src_trading_stone_tablets_storage_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_stone_tablets_storage_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
```
