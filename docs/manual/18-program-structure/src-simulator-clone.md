# Structure Map of src/simulator/clone

Reference. One chart for each of the 4 Python modules in `src/simulator/clone/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/simulator/clone/__init__.py

Imported by 30. Imports 1.

```mermaid
flowchart LR
    n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone__variant_py["src/simulator/clone/_variant.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_encryption_py["src/simulator/clone/core/encryption.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_feature_telemetry_py["src/simulator/clone/core/feature_telemetry.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_log_paths_py["src/simulator/clone/core/log_paths.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_notifications_py["src/simulator/clone/core/notifications.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_safe_url_py["src/simulator/clone/core/safe_url.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_settings_py["src/simulator/clone/core/settings.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_sms_engine_py["src/simulator/clone/core/sms_engine.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_sound_engine_py["src/simulator/clone/core/sound_engine.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_api_load_monitor_py["src/simulator/clone/exchange/api_load_monitor.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_api_logger_py["src/simulator/clone/exchange/api_logger.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_ccxt_connector_py["src/simulator/clone/exchange/ccxt_connector.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_credential_state_py["src/simulator/clone/exchange/credential_state.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_data_pool_py["src/simulator/clone/exchange/data_pool.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_market_pairs_scout_py["src/simulator/clone/exchange/market_pairs_scout.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_market_rules_store_py["src/simulator/clone/exchange/market_rules_store.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py["src/simulator/clone/gui/main_tabs/native_chart_surface.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_ata_post_paths_py["src/simulator/clone/trading/ata_post_paths.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_ata_spm_push_py["src/simulator/clone/trading/ata_spm_push.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_ata_venue_folders_py["src/simulator/clone/trading/ata_venue_folders.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_capital_reservation_py["src/simulator/clone/trading/capital_reservation.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_live_monitor_py["src/simulator/clone/trading/live_monitor.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_stone_tablets_fetcher_py["src/simulator/clone/trading/stone_tablets/fetcher.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_stone_tablets_ra_paths_py["src/simulator/clone/trading/stone_tablets/ra_paths.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_stone_tablets_storage_py["src/simulator/clone/trading/stone_tablets/storage.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_ytd_trade_source_py["src/simulator/ytd_trade_source.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone___init___py --> n_src_simulator_clone__version_py["src/simulator/clone/_version.py"]
```

### src/simulator/clone/_variant.py

Imported by 1. Imports 5.

```mermaid
flowchart LR
    n_src_simulator_clone__variant_py["src/simulator/clone/_variant.py"]
    n_src_simulator_clone_gui_native_chart_py["src/simulator/clone/gui/native_chart.py"] --> n_src_simulator_clone__variant_py
    n_src_simulator_clone__variant_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone__variant_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone__variant_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone__variant_py --> n_src_simulator_clone__version_py["src/simulator/clone/_version.py"]
    n_src_simulator_clone__variant_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
```

### src/simulator/clone/_version.py

Imported by 3. Imports 0.

```mermaid
flowchart LR
    n_src_simulator_clone__version_py["src/simulator/clone/_version.py"]
    n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"] --> n_src_simulator_clone__version_py
    n_src_simulator_clone__variant_py["src/simulator/clone/_variant.py"] --> n_src_simulator_clone__version_py
    n_src_simulator_clone_trading_stone_tablets_storage_py["src/simulator/clone/trading/stone_tablets/storage.py"] --> n_src_simulator_clone__version_py
```

### src/simulator/clone/bubble.py

Imported by 23. Imports 0.

```mermaid
flowchart LR
    n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone__variant_py["src/simulator/clone/_variant.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_encryption_py["src/simulator/clone/core/encryption.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_feature_telemetry_py["src/simulator/clone/core/feature_telemetry.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_log_paths_py["src/simulator/clone/core/log_paths.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_notifications_py["src/simulator/clone/core/notifications.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_safe_url_py["src/simulator/clone/core/safe_url.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_settings_py["src/simulator/clone/core/settings.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_sms_engine_py["src/simulator/clone/core/sms_engine.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_sound_engine_py["src/simulator/clone/core/sound_engine.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_api_load_monitor_py["src/simulator/clone/exchange/api_load_monitor.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_api_logger_py["src/simulator/clone/exchange/api_logger.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_ccxt_connector_py["src/simulator/clone/exchange/ccxt_connector.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_credential_state_py["src/simulator/clone/exchange/credential_state.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_data_pool_py["src/simulator/clone/exchange/data_pool.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_market_pairs_scout_py["src/simulator/clone/exchange/market_pairs_scout.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_market_rules_store_py["src/simulator/clone/exchange/market_rules_store.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_ata_post_paths_py["src/simulator/clone/trading/ata_post_paths.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_ata_spm_push_py["src/simulator/clone/trading/ata_spm_push.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_capital_reservation_py["src/simulator/clone/trading/capital_reservation.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_live_monitor_py["src/simulator/clone/trading/live_monitor.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_stone_tablets_fetcher_py["src/simulator/clone/trading/stone_tablets/fetcher.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_stone_tablets_ra_paths_py["src/simulator/clone/trading/stone_tablets/ra_paths.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_stone_tablets_storage_py["src/simulator/clone/trading/stone_tablets/storage.py"] --> n_src_simulator_clone_bubble_py
```
