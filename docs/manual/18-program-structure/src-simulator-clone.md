# Structure Map of src/simulator/clone

Reference. One chart for each of the 5 Python modules in `src/simulator/clone/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/simulator/clone/__init__.py

Imported by 86. Imports 1.

```mermaid
flowchart LR
    n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone__variant_py["src/simulator/clone/_variant.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone__version_py["src/simulator/clone/_version.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_emit_contracts_py["src/simulator/clone/core/emit_contracts.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_encryption_py["src/simulator/clone/core/encryption.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_event_bus_py["src/simulator/clone/core/event_bus.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_feature_telemetry_py["src/simulator/clone/core/feature_telemetry.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_log_paths_py["src/simulator/clone/core/log_paths.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_logging_engine_py["src/simulator/clone/core/logging_engine.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_notifications_py["src/simulator/clone/core/notifications.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_price_age_py["src/simulator/clone/core/price_age.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_retry_py["src/simulator/clone/core/retry.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_safe_url_py["src/simulator/clone/core/safe_url.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_settings_py["src/simulator/clone/core/settings.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_signal_contract_py["src/simulator/clone/core/signal_contract.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_sms_engine_py["src/simulator/clone/core/sms_engine.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_sound_engine_py["src/simulator/clone/core/sound_engine.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_state_manager_py["src/simulator/clone/core/state_manager.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_tick_driver_py["src/simulator/clone/core/tick_driver.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_core_trade_historian_py["src/simulator/clone/core/trade_historian.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_api_load_monitor_py["src/simulator/clone/exchange/api_load_monitor.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_api_logger_py["src/simulator/clone/exchange/api_logger.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_ccxt_connector_py["src/simulator/clone/exchange/ccxt_connector.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_circuit_breaker_py["src/simulator/clone/exchange/circuit_breaker.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_credential_state_py["src/simulator/clone/exchange/credential_state.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_currency_rate_monitor_py["src/simulator/clone/exchange/currency_rate_monitor.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_data_pool_py["src/simulator/clone/exchange/data_pool.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_fetch_stall_py["src/simulator/clone/exchange/fetch_stall.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_fill_history_py["src/simulator/clone/exchange/fill_history.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_fleet_clock_py["src/simulator/clone/exchange/fleet_clock.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_history_helpers_py["src/simulator/clone/exchange/history_helpers.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_history_read_contract_py["src/simulator/clone/exchange/history_read_contract.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_history_start_py["src/simulator/clone/exchange/history_start.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_history_store_py["src/simulator/clone/exchange/history_store.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_idempotency_py["src/simulator/clone/exchange/idempotency.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_lazy_singleton_py["src/simulator/clone/exchange/lazy_singleton.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_market_inspector_fetcher_py["src/simulator/clone/exchange/market_inspector_fetcher.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_market_pairs_scout_py["src/simulator/clone/exchange/market_pairs_scout.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_exchange_market_rules_store_py["src/simulator/clone/exchange/market_rules_store.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py["src/simulator/clone/gui/main_tabs/native_chart_surface.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_gui_native_chart_py["src/simulator/clone/gui/native_chart.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_stocks_market_hours_py["src/simulator/clone/stocks/market_hours.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_ata_post_paths_py["src/simulator/clone/trading/ata_post_paths.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_ata_spm_push_py["src/simulator/clone/trading/ata_spm_push.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_ata_venue_folders_py["src/simulator/clone/trading/ata_venue_folders.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_candle_feed_py["src/simulator/clone/trading/candle_feed.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_capital_reservation_py["src/simulator/clone/trading/capital_reservation.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_container_aggregation_py["src/simulator/clone/trading/container/aggregation.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_live_log_reader_py["src/simulator/clone/trading/live_log_reader.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_live_monitor_py["src/simulator/clone/trading/live_monitor.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_market_cycles_py["src/simulator/clone/trading/market_cycles.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_pnl_periods_py["src/simulator/clone/trading/pnl_periods.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py["src/simulator/clone/trading/scrumming/circuit_breakers.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_scrumming_fold_tranches_py["src/simulator/clone/trading/scrumming/fold_tranches.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_scrumming_reconciliation_py["src/simulator/clone/trading/scrumming/reconciliation.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_scrumming_restart_restore_py["src/simulator/clone/trading/scrumming/restart_restore.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_scrumming_shadow_py["src/simulator/clone/trading/scrumming/shadow.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_scrumming_state_io_py["src/simulator/clone/trading/scrumming/state_io.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_scrumming_wire_routing_py["src/simulator/clone/trading/scrumming/wire_routing.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_smart_wire_py["src/simulator/clone/trading/smart_wire.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_stone_tablets_catch_up_py["src/simulator/clone/trading/stone_tablets/catch_up.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_stone_tablets_fetcher_py["src/simulator/clone/trading/stone_tablets/fetcher.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_stone_tablets_ra_fetcher_py["src/simulator/clone/trading/stone_tablets/ra_fetcher.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_stone_tablets_ra_paths_py["src/simulator/clone/trading/stone_tablets/ra_paths.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_stone_tablets_registry_py["src/simulator/clone/trading/stone_tablets/registry.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_stone_tablets_storage_py["src/simulator/clone/trading/stone_tablets/storage.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_clone_trading_trade_grader_py["src/simulator/clone/trading/trade_grader.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_market_rules_reader_py["src/simulator/market_rules_reader.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_sim_options_py["src/simulator/sim_options.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_tablet_check_py["src/simulator/tablet_check.py"] --> n_src_simulator_clone___init___py
    n_src_simulator_validation_py["src/simulator/validation.py"] --> n_src_simulator_clone___init___py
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

Imported by 3. Imports 4.

```mermaid
flowchart LR
    n_src_simulator_clone__version_py["src/simulator/clone/_version.py"]
    n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"] --> n_src_simulator_clone__version_py
    n_src_simulator_clone__variant_py["src/simulator/clone/_variant.py"] --> n_src_simulator_clone__version_py
    n_src_simulator_clone_trading_stone_tablets_storage_py["src/simulator/clone/trading/stone_tablets/storage.py"] --> n_src_simulator_clone__version_py
    n_src_simulator_clone__version_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone__version_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone__version_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone__version_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
```

### src/simulator/clone/bubble.py

Imported by 81. Imports 0.

```mermaid
flowchart LR
    n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone__variant_py["src/simulator/clone/_variant.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone__version_py["src/simulator/clone/_version.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_emit_contracts_py["src/simulator/clone/core/emit_contracts.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_encryption_py["src/simulator/clone/core/encryption.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_event_bus_py["src/simulator/clone/core/event_bus.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_feature_telemetry_py["src/simulator/clone/core/feature_telemetry.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_log_paths_py["src/simulator/clone/core/log_paths.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_logging_engine_py["src/simulator/clone/core/logging_engine.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_notifications_py["src/simulator/clone/core/notifications.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_price_age_py["src/simulator/clone/core/price_age.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_retry_py["src/simulator/clone/core/retry.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_safe_url_py["src/simulator/clone/core/safe_url.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_settings_py["src/simulator/clone/core/settings.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_signal_contract_py["src/simulator/clone/core/signal_contract.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_sms_engine_py["src/simulator/clone/core/sms_engine.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_sound_engine_py["src/simulator/clone/core/sound_engine.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_state_manager_py["src/simulator/clone/core/state_manager.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_tick_driver_py["src/simulator/clone/core/tick_driver.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_core_trade_historian_py["src/simulator/clone/core/trade_historian.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_api_load_monitor_py["src/simulator/clone/exchange/api_load_monitor.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_api_logger_py["src/simulator/clone/exchange/api_logger.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_ccxt_connector_py["src/simulator/clone/exchange/ccxt_connector.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_circuit_breaker_py["src/simulator/clone/exchange/circuit_breaker.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_credential_state_py["src/simulator/clone/exchange/credential_state.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_currency_rate_monitor_py["src/simulator/clone/exchange/currency_rate_monitor.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_data_pool_py["src/simulator/clone/exchange/data_pool.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_fetch_stall_py["src/simulator/clone/exchange/fetch_stall.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_fill_history_py["src/simulator/clone/exchange/fill_history.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_fleet_clock_py["src/simulator/clone/exchange/fleet_clock.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_history_helpers_py["src/simulator/clone/exchange/history_helpers.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_history_read_contract_py["src/simulator/clone/exchange/history_read_contract.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_history_start_py["src/simulator/clone/exchange/history_start.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_history_store_py["src/simulator/clone/exchange/history_store.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_idempotency_py["src/simulator/clone/exchange/idempotency.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_lazy_singleton_py["src/simulator/clone/exchange/lazy_singleton.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_market_inspector_fetcher_py["src/simulator/clone/exchange/market_inspector_fetcher.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_market_pairs_scout_py["src/simulator/clone/exchange/market_pairs_scout.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_exchange_market_rules_store_py["src/simulator/clone/exchange/market_rules_store.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py["src/simulator/clone/gui/main_tabs/native_chart_surface.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_gui_native_chart_py["src/simulator/clone/gui/native_chart.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_stocks_market_hours_py["src/simulator/clone/stocks/market_hours.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_ata_post_paths_py["src/simulator/clone/trading/ata_post_paths.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_ata_spm_push_py["src/simulator/clone/trading/ata_spm_push.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_candle_feed_py["src/simulator/clone/trading/candle_feed.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_capital_reservation_py["src/simulator/clone/trading/capital_reservation.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_container_aggregation_py["src/simulator/clone/trading/container/aggregation.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_live_log_reader_py["src/simulator/clone/trading/live_log_reader.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_live_monitor_py["src/simulator/clone/trading/live_monitor.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_market_cycles_py["src/simulator/clone/trading/market_cycles.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_pnl_periods_py["src/simulator/clone/trading/pnl_periods.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py["src/simulator/clone/trading/scrumming/circuit_breakers.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_scrumming_fold_tranches_py["src/simulator/clone/trading/scrumming/fold_tranches.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_scrumming_reconciliation_py["src/simulator/clone/trading/scrumming/reconciliation.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_scrumming_restart_restore_py["src/simulator/clone/trading/scrumming/restart_restore.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_scrumming_shadow_py["src/simulator/clone/trading/scrumming/shadow.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_scrumming_state_io_py["src/simulator/clone/trading/scrumming/state_io.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_scrumming_wire_routing_py["src/simulator/clone/trading/scrumming/wire_routing.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_smart_wire_py["src/simulator/clone/trading/smart_wire.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_stone_tablets_catch_up_py["src/simulator/clone/trading/stone_tablets/catch_up.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_stone_tablets_fetcher_py["src/simulator/clone/trading/stone_tablets/fetcher.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_stone_tablets_ra_fetcher_py["src/simulator/clone/trading/stone_tablets/ra_fetcher.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_stone_tablets_ra_paths_py["src/simulator/clone/trading/stone_tablets/ra_paths.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_stone_tablets_registry_py["src/simulator/clone/trading/stone_tablets/registry.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_stone_tablets_storage_py["src/simulator/clone/trading/stone_tablets/storage.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_trading_trade_grader_py["src/simulator/clone/trading/trade_grader.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_clone_venue_py["src/simulator/clone/venue.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_market_rules_reader_py["src/simulator/market_rules_reader.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_sim_options_py["src/simulator/sim_options.py"] --> n_src_simulator_clone_bubble_py
    n_src_simulator_tablet_check_py["src/simulator/tablet_check.py"] --> n_src_simulator_clone_bubble_py
```

### src/simulator/clone/venue.py

Imported by 2. Imports 24.

```mermaid
flowchart LR
    n_src_simulator_clone_venue_py["src/simulator/clone/venue.py"]
    n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"] --> n_src_simulator_clone_venue_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_clone_venue_py
    n_src_simulator_clone_venue_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_core_event_bus_py["src/simulator/clone/core/event_bus.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_core_logging_engine_py["src/simulator/clone/core/logging_engine.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_core_price_age_py["src/simulator/clone/core/price_age.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_exchange_base_py["src/simulator/clone/exchange/base.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_exchange_fleet_clock_py["src/simulator/clone/exchange/fleet_clock.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_exchange_market_rules_store_py["src/simulator/clone/exchange/market_rules_store.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_exchange_timeframes_py["src/simulator/clone/exchange/timeframes.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_trading___init___py["src/simulator/clone/trading/__init__.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_trading_otd_math_py["src/simulator/clone/trading/otd_math.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_trading_stone_tablets___init___py["src/simulator/clone/trading/stone_tablets/__init__.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_trading_stone_tablets_registry_py["src/simulator/clone/trading/stone_tablets/registry.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_clone_trading_stone_tablets_storage_py["src/simulator/clone/trading/stone_tablets/storage.py"]
    n_src_simulator_clone_venue_py --> n_src_simulator_market_rules_reader_py["src/simulator/market_rules_reader.py"]
```
