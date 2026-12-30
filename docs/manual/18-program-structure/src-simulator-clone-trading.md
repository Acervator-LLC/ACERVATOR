# Structure Map of src/simulator/clone/trading

Reference. One chart for each of the 35 Python modules in `src/simulator/clone/trading/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/simulator/clone/trading/__init__.py

Imported by 23. Imports 0.

```mermaid
flowchart LR
    n_src_simulator_clone_trading___init___py["src/simulator/clone/trading/__init__.py"]
    n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_core_logging_engine_py["src/simulator/clone/core/logging_engine.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_core_notifications_py["src/simulator/clone/core/notifications.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_exchange_ccxt_connector_py["src/simulator/clone/exchange/ccxt_connector.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_exchange_data_pool_py["src/simulator/clone/exchange/data_pool.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_exchange_history_helpers_py["src/simulator/clone/exchange/history_helpers.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_exchange_history_read_contract_py["src/simulator/clone/exchange/history_read_contract.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_exchange_market_inspector_fetcher_py["src/simulator/clone/exchange/market_inspector_fetcher.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_exchange_venue_totals_py["src/simulator/clone/exchange/venue_totals.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py["src/simulator/clone/gui/main_tabs/native_chart_surface.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_gui_native_chart_py["src/simulator/clone/gui/native_chart.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_trading_ata_spm_push_py["src/simulator/clone/trading/ata_spm_push.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_trading_ata_venue_folders_py["src/simulator/clone/trading/ata_venue_folders.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_trading_container_restore_py["src/simulator/clone/trading/container/restore.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_clone_venue_py["src/simulator/clone/venue.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_tablet_check_py["src/simulator/tablet_check.py"] --> n_src_simulator_clone_trading___init___py
    n_src_simulator_validation_py["src/simulator/validation.py"] --> n_src_simulator_clone_trading___init___py
```

### src/simulator/clone/trading/ata_gate_scan.py

Imported by 2. Imports 20.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"]
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src_simulator_clone_trading_ata_gate_scan_py
    n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"] --> n_src_simulator_clone_trading_ata_gate_scan_py
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone_trading___init___py["src/simulator/clone/trading/__init__.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone_trading_gate_chain_py["src/simulator/clone/trading/gate_chain.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone_trading_gate_vocabulary_py["src/simulator/clone/trading/gate_vocabulary.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone_trading_indicators_bb_proximity_py["src/simulator/clone/trading/indicators/bb_proximity.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone_trading_otd_math_py["src/simulator/clone/trading/otd_math.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone_trading_scrumming_circuit_breakers_py["src/simulator/clone/trading/scrumming/circuit_breakers.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone_trading_scrumming_target_ramp_py["src/simulator/clone/trading/scrumming/target_ramp.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py --> n_src_simulator_clone_trading_vote_floor_py["src/simulator/clone/trading/vote_floor.py"]
```

### src/simulator/clone/trading/ata_post_paths.py

Imported by 3. Imports 4.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_ata_post_paths_py["src/simulator/clone/trading/ata_post_paths.py"]
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src_simulator_clone_trading_ata_post_paths_py
    n_src_simulator_clone_trading_ata_spm_push_py["src/simulator/clone/trading/ata_spm_push.py"] --> n_src_simulator_clone_trading_ata_post_paths_py
    n_src_simulator_clone_trading_ata_venue_folders_py["src/simulator/clone/trading/ata_venue_folders.py"] --> n_src_simulator_clone_trading_ata_post_paths_py
    n_src_simulator_clone_trading_ata_post_paths_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_ata_post_paths_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_ata_post_paths_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_ata_post_paths_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
```

### src/simulator/clone/trading/ata_spm.py

Imported by 5. Imports 20.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"]
    n_src_simulator_clone_exchange_ccxt_connector_py["src/simulator/clone/exchange/ccxt_connector.py"] --> n_src_simulator_clone_trading_ata_spm_py
    n_src_simulator_clone_trading_ata_spm_push_py["src/simulator/clone/trading/ata_spm_push.py"] --> n_src_simulator_clone_trading_ata_spm_py
    n_src_simulator_clone_trading_ata_venue_folders_py["src/simulator/clone/trading/ata_venue_folders.py"] --> n_src_simulator_clone_trading_ata_spm_py
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_ata_spm_py
    n_src_simulator_clone_trading_pnl_periods_py["src/simulator/clone/trading/pnl_periods.py"] --> n_src_simulator_clone_trading_ata_spm_py
    n_src_simulator_clone_trading_ata_spm_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone_core_signal_contract_py["src/simulator/clone/core/signal_contract.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone_gui___init___py["src/simulator/clone/gui/__init__.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone_gui_native_chart_py["src/simulator/clone/gui/native_chart.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone_trading___init___py["src/simulator/clone/trading/__init__.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone_trading_ata_post_paths_py["src/simulator/clone/trading/ata_post_paths.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone_trading_ata_spm_push_py["src/simulator/clone/trading/ata_spm_push.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone_trading_ata_venue_folders_py["src/simulator/clone/trading/ata_venue_folders.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone_trading_indicators_bollinger_py["src/simulator/clone/trading/indicators/bollinger.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone_trading_otd_math_py["src/simulator/clone/trading/otd_math.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
    n_src_simulator_clone_trading_ata_spm_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
```

### src/simulator/clone/trading/ata_spm_push.py

Imported by 2. Imports 9.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_ata_spm_push_py["src/simulator/clone/trading/ata_spm_push.py"]
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src_simulator_clone_trading_ata_spm_push_py
    n_src_simulator_clone_trading_ata_venue_folders_py["src/simulator/clone/trading/ata_venue_folders.py"] --> n_src_simulator_clone_trading_ata_spm_push_py
    n_src_simulator_clone_trading_ata_spm_push_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_ata_spm_push_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_ata_spm_push_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_ata_spm_push_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_ata_spm_push_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_ata_spm_push_py --> n_src_simulator_clone_core_signal_contract_py["src/simulator/clone/core/signal_contract.py"]
    n_src_simulator_clone_trading_ata_spm_push_py --> n_src_simulator_clone_trading___init___py["src/simulator/clone/trading/__init__.py"]
    n_src_simulator_clone_trading_ata_spm_push_py --> n_src_simulator_clone_trading_ata_post_paths_py["src/simulator/clone/trading/ata_post_paths.py"]
    n_src_simulator_clone_trading_ata_spm_push_py --> n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"]
```

### src/simulator/clone/trading/ata_venue_folders.py

Imported by 1. Imports 11.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_ata_venue_folders_py["src/simulator/clone/trading/ata_venue_folders.py"]
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src_simulator_clone_trading_ata_venue_folders_py
    n_src_simulator_clone_trading_ata_venue_folders_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_ata_venue_folders_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_ata_venue_folders_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_ata_venue_folders_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_ata_venue_folders_py --> n_src_simulator_clone_core_signal_contract_py["src/simulator/clone/core/signal_contract.py"]
    n_src_simulator_clone_trading_ata_venue_folders_py --> n_src_simulator_clone_gui___init___py["src/simulator/clone/gui/__init__.py"]
    n_src_simulator_clone_trading_ata_venue_folders_py --> n_src_simulator_clone_gui_native_chart_py["src/simulator/clone/gui/native_chart.py"]
    n_src_simulator_clone_trading_ata_venue_folders_py --> n_src_simulator_clone_trading___init___py["src/simulator/clone/trading/__init__.py"]
    n_src_simulator_clone_trading_ata_venue_folders_py --> n_src_simulator_clone_trading_ata_post_paths_py["src/simulator/clone/trading/ata_post_paths.py"]
    n_src_simulator_clone_trading_ata_venue_folders_py --> n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"]
    n_src_simulator_clone_trading_ata_venue_folders_py --> n_src_simulator_clone_trading_ata_spm_push_py["src/simulator/clone/trading/ata_spm_push.py"]
```

### src/simulator/clone/trading/band_touch.py

Imported by 7. Imports 7.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_band_touch_py["src/simulator/clone/trading/band_touch.py"]
    n_src_simulator_clone_gui_native_chart_py["src/simulator/clone/gui/native_chart.py"] --> n_src_simulator_clone_trading_band_touch_py
    n_src_simulator_clone_trading_candle_feed_py["src/simulator/clone/trading/candle_feed.py"] --> n_src_simulator_clone_trading_band_touch_py
    n_src_simulator_clone_trading_gate_chain_py["src/simulator/clone/trading/gate_chain.py"] --> n_src_simulator_clone_trading_band_touch_py
    n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"] --> n_src_simulator_clone_trading_band_touch_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_band_touch_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_band_touch_py
    n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"] --> n_src_simulator_clone_trading_band_touch_py
    n_src_simulator_clone_trading_band_touch_py --> n_src_simulator_clone_trading_candle_feed_py["src/simulator/clone/trading/candle_feed.py"]
    n_src_simulator_clone_trading_band_touch_py --> n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"]
    n_src_simulator_clone_trading_band_touch_py --> n_src_simulator_clone_trading_indicators_bb_proximity_py["src/simulator/clone/trading/indicators/bb_proximity.py"]
    n_src_simulator_clone_trading_band_touch_py --> n_src_simulator_clone_trading_indicators_bollinger_py["src/simulator/clone/trading/indicators/bollinger.py"]
    n_src_simulator_clone_trading_band_touch_py --> n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"]
    n_src_simulator_clone_trading_band_touch_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
    n_src_simulator_clone_trading_band_touch_py --> n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"]
```

### src/simulator/clone/trading/bot_container.py

Imported by 14. Imports 39.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"]
    n_src_simulator_clone_trading_candle_feed_py["src/simulator/clone/trading/candle_feed.py"] --> n_src_simulator_clone_trading_bot_container_py
    n_src_simulator_clone_trading_container_registry_py["src/simulator/clone/trading/container/registry.py"] --> n_src_simulator_clone_trading_bot_container_py
    n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"] --> n_src_simulator_clone_trading_bot_container_py
    n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"] --> n_src_simulator_clone_trading_bot_container_py
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py["src/simulator/clone/trading/scrumming/circuit_breakers.py"] --> n_src_simulator_clone_trading_bot_container_py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone_trading_bot_container_py
    n_src_simulator_clone_trading_scrumming_fold_tranches_py["src/simulator/clone/trading/scrumming/fold_tranches.py"] --> n_src_simulator_clone_trading_bot_container_py
    n_src_simulator_clone_trading_scrumming_reconciliation_py["src/simulator/clone/trading/scrumming/reconciliation.py"] --> n_src_simulator_clone_trading_bot_container_py
    n_src_simulator_clone_trading_scrumming_restart_restore_py["src/simulator/clone/trading/scrumming/restart_restore.py"] --> n_src_simulator_clone_trading_bot_container_py
    n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"] --> n_src_simulator_clone_trading_bot_container_py
    n_src_simulator_clone_trading_scrumming_state_io_py["src/simulator/clone/trading/scrumming/state_io.py"] --> n_src_simulator_clone_trading_bot_container_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_bot_container_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_bot_container_py
    n_src_simulator_clone_trading_ta_signal_provider_py["src/simulator/clone/trading/ta_signal_provider.py"] --> n_src_simulator_clone_trading_bot_container_py
    n_src_simulator_clone_trading_bot_container_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_core_emit_contracts_py["src/simulator/clone/core/emit_contracts.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_core_event_bus_py["src/simulator/clone/core/event_bus.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_core_notifications_py["src/simulator/clone/core/notifications.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_core_price_age_py["src/simulator/clone/core/price_age.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_exchange_api_logger_py["src/simulator/clone/exchange/api_logger.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_exchange_base_py["src/simulator/clone/exchange/base.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_exchange_ccxt_connector_py["src/simulator/clone/exchange/ccxt_connector.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_exchange_fleet_clock_py["src/simulator/clone/exchange/fleet_clock.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_exchange_history_helpers_py["src/simulator/clone/exchange/history_helpers.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_exchange_history_start_py["src/simulator/clone/exchange/history_start.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_exchange_history_store_py["src/simulator/clone/exchange/history_store.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_exchange_idempotency_py["src/simulator/clone/exchange/idempotency.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_exchange_market_rules_store_py["src/simulator/clone/exchange/market_rules_store.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_exchange_timeframes_py["src/simulator/clone/exchange/timeframes.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_bot_variants_py["src/simulator/clone/trading/bot_variants.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_container_order_path_py["src/simulator/clone/trading/container/order_path.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_container_order_watch_py["src/simulator/clone/trading/container/order_watch.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_container_press_outcome_py["src/simulator/clone/trading/container/press_outcome.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_gate_vocabulary_py["src/simulator/clone/trading/gate_vocabulary.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_live_monitor_py["src/simulator/clone/trading/live_monitor.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_market_cycles_py["src/simulator/clone/trading/market_cycles.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_pnl_periods_py["src/simulator/clone/trading/pnl_periods.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_scrumming_reconciliation_py["src/simulator/clone/trading/scrumming/reconciliation.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_smart_wire_py["src/simulator/clone/trading/smart_wire.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_target_bands_py["src/simulator/clone/trading/target_bands.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_wallet_reservations_py["src/simulator/clone/trading/wallet_reservations.py"]
    n_src_simulator_clone_trading_bot_container_py --> n_src_simulator_clone_trading_zone_phase_py["src/simulator/clone/trading/zone_phase.py"]
```

### src/simulator/clone/trading/bot_variants.py

Imported by 5. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_bot_variants_py["src/simulator/clone/trading/bot_variants.py"]
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_bot_variants_py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone_trading_bot_variants_py
    n_src_simulator_clone_trading_scrumming_fold_tranches_py["src/simulator/clone/trading/scrumming/fold_tranches.py"] --> n_src_simulator_clone_trading_bot_variants_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_bot_variants_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_bot_variants_py
    n_src_simulator_clone_trading_bot_variants_py --> n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"]
    n_src_simulator_clone_trading_bot_variants_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
```

### src/simulator/clone/trading/buy_safety.py

Imported by 2. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_buy_safety_py["src/simulator/clone/trading/buy_safety.py"]
    n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"] --> n_src_simulator_clone_trading_buy_safety_py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone_trading_buy_safety_py
    n_src_simulator_clone_trading_buy_safety_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_trading_buy_safety_py --> n_src_simulator_clone_exchange_api_logger_py["src/simulator/clone/exchange/api_logger.py"]
```

### src/simulator/clone/trading/candle_feed.py

Imported by 7. Imports 14.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_candle_feed_py["src/simulator/clone/trading/candle_feed.py"]
    n_src_simulator_clone_exchange_data_pool_py["src/simulator/clone/exchange/data_pool.py"] --> n_src_simulator_clone_trading_candle_feed_py
    n_src_simulator_clone_trading_band_touch_py["src/simulator/clone/trading/band_touch.py"] --> n_src_simulator_clone_trading_candle_feed_py
    n_src_simulator_clone_trading_market_cycles_py["src/simulator/clone/trading/market_cycles.py"] --> n_src_simulator_clone_trading_candle_feed_py
    n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"] --> n_src_simulator_clone_trading_candle_feed_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_candle_feed_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_candle_feed_py
    n_src_simulator_clone_trading_ta_signal_provider_py["src/simulator/clone/trading/ta_signal_provider.py"] --> n_src_simulator_clone_trading_candle_feed_py
    n_src_simulator_clone_trading_candle_feed_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_candle_feed_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_candle_feed_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_candle_feed_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_candle_feed_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_trading_candle_feed_py --> n_src_simulator_clone_exchange_api_logger_py["src/simulator/clone/exchange/api_logger.py"]
    n_src_simulator_clone_trading_candle_feed_py --> n_src_simulator_clone_exchange_data_pool_py["src/simulator/clone/exchange/data_pool.py"]
    n_src_simulator_clone_trading_candle_feed_py --> n_src_simulator_clone_trading_band_touch_py["src/simulator/clone/trading/band_touch.py"]
    n_src_simulator_clone_trading_candle_feed_py --> n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"]
    n_src_simulator_clone_trading_candle_feed_py --> n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"]
    n_src_simulator_clone_trading_candle_feed_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
    n_src_simulator_clone_trading_candle_feed_py --> n_src_simulator_clone_trading_indicators_zscore_py["src/simulator/clone/trading/indicators/zscore.py"]
    n_src_simulator_clone_trading_candle_feed_py --> n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"]
    n_src_simulator_clone_trading_candle_feed_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
```

### src/simulator/clone/trading/capital_reservation.py

Imported by 4. Imports 6.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_capital_reservation_py["src/simulator/clone/trading/capital_reservation.py"]
    n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"] --> n_src_simulator_clone_trading_capital_reservation_py
    n_src_simulator_clone_trading_container_restore_py["src/simulator/clone/trading/container/restore.py"] --> n_src_simulator_clone_trading_capital_reservation_py
    n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"] --> n_src_simulator_clone_trading_capital_reservation_py
    n_src_simulator_clone_trading_scrumming_capital_reservation_mixin_py["src/simulator/clone/trading/scrumming/capital_reservation_mixin.py"] --> n_src_simulator_clone_trading_capital_reservation_py
    n_src_simulator_clone_trading_capital_reservation_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_capital_reservation_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_capital_reservation_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_capital_reservation_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_capital_reservation_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_capital_reservation_py --> n_src_simulator_clone_core_io_utils_py["src/simulator/clone/core/io_utils.py"]
```

### src/simulator/clone/trading/extractor_bot.py

Imported by 3. Imports 23.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"]
    n_src_simulator_clone_trading_container_registry_py["src/simulator/clone/trading/container/registry.py"] --> n_src_simulator_clone_trading_extractor_bot_py
    n_src_simulator_clone_trading_container_restore_py["src/simulator/clone/trading/container/restore.py"] --> n_src_simulator_clone_trading_extractor_bot_py
    n_src_simulator_clone_venue_py["src/simulator/clone/venue.py"] --> n_src_simulator_clone_trading_extractor_bot_py
    n_src_simulator_clone_trading_extractor_bot_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_core_emit_contracts_py["src/simulator/clone/core/emit_contracts.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_exchange_api_logger_py["src/simulator/clone/exchange/api_logger.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_exchange_base_py["src/simulator/clone/exchange/base.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_exchange_market_rules_store_py["src/simulator/clone/exchange/market_rules_store.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_trading_buy_safety_py["src/simulator/clone/trading/buy_safety.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_trading_capital_reservation_py["src/simulator/clone/trading/capital_reservation.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_trading_container_order_watch_py["src/simulator/clone/trading/container/order_watch.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_trading_indicators_zscore_py["src/simulator/clone/trading/indicators/zscore.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
    n_src_simulator_clone_trading_extractor_bot_py --> n_src_simulator_clone_trading_ta_signal_provider_py["src/simulator/clone/trading/ta_signal_provider.py"]
```

### src/simulator/clone/trading/gate_chain.py

Imported by 5. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_gate_chain_py["src/simulator/clone/trading/gate_chain.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone_trading_gate_chain_py
    n_src_simulator_clone_trading_gate_vocabulary_py["src/simulator/clone/trading/gate_vocabulary.py"] --> n_src_simulator_clone_trading_gate_chain_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_gate_chain_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_gate_chain_py
    n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"] --> n_src_simulator_clone_trading_gate_chain_py
    n_src_simulator_clone_trading_gate_chain_py --> n_src_simulator_clone_trading_band_touch_py["src/simulator/clone/trading/band_touch.py"]
    n_src_simulator_clone_trading_gate_chain_py --> n_src_simulator_clone_trading_otd_math_py["src/simulator/clone/trading/otd_math.py"]
```

### src/simulator/clone/trading/gate_vocabulary.py

Imported by 8. Imports 4.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_gate_vocabulary_py["src/simulator/clone/trading/gate_vocabulary.py"]
    n_src_simulator_clone_exchange_history_read_contract_py["src/simulator/clone/exchange/history_read_contract.py"] --> n_src_simulator_clone_trading_gate_vocabulary_py
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone_trading_gate_vocabulary_py
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_gate_vocabulary_py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone_trading_gate_vocabulary_py
    n_src_simulator_clone_trading_scrumming_snapshots_py["src/simulator/clone/trading/scrumming/snapshots.py"] --> n_src_simulator_clone_trading_gate_vocabulary_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_gate_vocabulary_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_gate_vocabulary_py
    n_src_simulator_validation_py["src/simulator/validation.py"] --> n_src_simulator_clone_trading_gate_vocabulary_py
    n_src_simulator_clone_trading_gate_vocabulary_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_gate_vocabulary_py --> n_src_simulator_clone_trading_container_order_path_py["src/simulator/clone/trading/container/order_path.py"]
    n_src_simulator_clone_trading_gate_vocabulary_py --> n_src_simulator_clone_trading_container_press_outcome_py["src/simulator/clone/trading/container/press_outcome.py"]
    n_src_simulator_clone_trading_gate_vocabulary_py --> n_src_simulator_clone_trading_gate_chain_py["src/simulator/clone/trading/gate_chain.py"]
```

### src/simulator/clone/trading/live_log_reader.py

Imported by 1. Imports 6.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_live_log_reader_py["src/simulator/clone/trading/live_log_reader.py"]
    n_src_simulator_clone_exchange_history_helpers_py["src/simulator/clone/exchange/history_helpers.py"] --> n_src_simulator_clone_trading_live_log_reader_py
    n_src_simulator_clone_trading_live_log_reader_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_live_log_reader_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_live_log_reader_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_live_log_reader_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_live_log_reader_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_live_log_reader_py --> n_src_simulator_clone_core_log_paths_py["src/simulator/clone/core/log_paths.py"]
```

### src/simulator/clone/trading/live_monitor.py

Imported by 1. Imports 6.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_live_monitor_py["src/simulator/clone/trading/live_monitor.py"]
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_live_monitor_py
    n_src_simulator_clone_trading_live_monitor_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_live_monitor_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_live_monitor_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_live_monitor_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_live_monitor_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_live_monitor_py --> n_src_simulator_clone_core_settings_py["src/simulator/clone/core/settings.py"]
```

### src/simulator/clone/trading/market_cycles.py

Imported by 2. Imports 17.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_market_cycles_py["src/simulator/clone/trading/market_cycles.py"]
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_market_cycles_py
    n_src_simulator_clone_trading_container_aggregation_py["src/simulator/clone/trading/container/aggregation.py"] --> n_src_simulator_clone_trading_market_cycles_py
    n_src_simulator_clone_trading_market_cycles_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_market_cycles_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_market_cycles_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_market_cycles_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_market_cycles_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_market_cycles_py --> n_src_simulator_clone_core_event_bus_py["src/simulator/clone/core/event_bus.py"]
    n_src_simulator_clone_trading_market_cycles_py --> n_src_simulator_clone_trading_candle_feed_py["src/simulator/clone/trading/candle_feed.py"]
    n_src_simulator_clone_trading_market_cycles_py --> n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"]
    n_src_simulator_clone_trading_market_cycles_py --> n_src_simulator_clone_trading_indicators_bb_proximity_py["src/simulator/clone/trading/indicators/bb_proximity.py"]
    n_src_simulator_clone_trading_market_cycles_py --> n_src_simulator_clone_trading_indicators_bollinger_py["src/simulator/clone/trading/indicators/bollinger.py"]
    n_src_simulator_clone_trading_market_cycles_py --> n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"]
    n_src_simulator_clone_trading_market_cycles_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
    n_src_simulator_clone_trading_market_cycles_py --> n_src_simulator_clone_trading_stone_tablets___init___py["src/simulator/clone/trading/stone_tablets/__init__.py"]
    n_src_simulator_clone_trading_market_cycles_py --> n_src_simulator_clone_trading_stone_tablets_catch_up_py["src/simulator/clone/trading/stone_tablets/catch_up.py"]
    n_src_simulator_clone_trading_market_cycles_py --> n_src_simulator_clone_trading_stone_tablets_fetcher_py["src/simulator/clone/trading/stone_tablets/fetcher.py"]
    n_src_simulator_clone_trading_market_cycles_py --> n_src_simulator_clone_trading_stone_tablets_registry_py["src/simulator/clone/trading/stone_tablets/registry.py"]
    n_src_simulator_clone_trading_market_cycles_py --> n_src_simulator_clone_trading_stone_tablets_storage_py["src/simulator/clone/trading/stone_tablets/storage.py"]
```

### src/simulator/clone/trading/otd_math.py

Imported by 14. Imports 0.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_otd_math_py["src/simulator/clone/trading/otd_math.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone_trading_otd_math_py
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src_simulator_clone_trading_otd_math_py
    n_src_simulator_clone_trading_gate_chain_py["src/simulator/clone/trading/gate_chain.py"] --> n_src_simulator_clone_trading_otd_math_py
    n_src_simulator_clone_trading_scrumming_distribution_py["src/simulator/clone/trading/scrumming/distribution.py"] --> n_src_simulator_clone_trading_otd_math_py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone_trading_otd_math_py
    n_src_simulator_clone_trading_scrumming_fold_tranches_py["src/simulator/clone/trading/scrumming/fold_tranches.py"] --> n_src_simulator_clone_trading_otd_math_py
    n_src_simulator_clone_trading_scrumming_shadow_py["src/simulator/clone/trading/scrumming/shadow.py"] --> n_src_simulator_clone_trading_otd_math_py
    n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"] --> n_src_simulator_clone_trading_otd_math_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_otd_math_py
    n_src_simulator_clone_trading_scrumming_wire_routing_py["src/simulator/clone/trading/scrumming/wire_routing.py"] --> n_src_simulator_clone_trading_otd_math_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_otd_math_py
    n_src_simulator_clone_trading_smart_wire_py["src/simulator/clone/trading/smart_wire.py"] --> n_src_simulator_clone_trading_otd_math_py
    n_src_simulator_clone_trading_zone_phase_py["src/simulator/clone/trading/zone_phase.py"] --> n_src_simulator_clone_trading_otd_math_py
    n_src_simulator_clone_venue_py["src/simulator/clone/venue.py"] --> n_src_simulator_clone_trading_otd_math_py
```

### src/simulator/clone/trading/phantom_balance.py

Imported by 5. Imports 19.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone_trading_phantom_balance_py
    n_src_simulator_clone_trading_candle_feed_py["src/simulator/clone/trading/candle_feed.py"] --> n_src_simulator_clone_trading_phantom_balance_py
    n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"] --> n_src_simulator_clone_trading_phantom_balance_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_phantom_balance_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_phantom_balance_py
    n_src_simulator_clone_trading_phantom_balance_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator_clone_core_event_bus_py["src/simulator/clone/core/event_bus.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator_clone_core_settings_py["src/simulator/clone/core/settings.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator_clone_exchange_fleet_clock_py["src/simulator/clone/exchange/fleet_clock.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator_clone_exchange_timeframes_py["src/simulator/clone/exchange/timeframes.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator_clone_trading_band_touch_py["src/simulator/clone/trading/band_touch.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator_clone_trading_candle_feed_py["src/simulator/clone/trading/candle_feed.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator_clone_trading_indicators_zscore_py["src/simulator/clone/trading/indicators/zscore.py"]
    n_src_simulator_clone_trading_phantom_balance_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
```

### src/simulator/clone/trading/pnl_periods.py

Imported by 2. Imports 11.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_pnl_periods_py["src/simulator/clone/trading/pnl_periods.py"]
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_pnl_periods_py
    n_src_simulator_clone_trading_container_aggregation_py["src/simulator/clone/trading/container/aggregation.py"] --> n_src_simulator_clone_trading_pnl_periods_py
    n_src_simulator_clone_trading_pnl_periods_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_pnl_periods_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_pnl_periods_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_pnl_periods_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_pnl_periods_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_trading_pnl_periods_py --> n_src_simulator_clone_exchange_ccxt_connector_py["src/simulator/clone/exchange/ccxt_connector.py"]
    n_src_simulator_clone_trading_pnl_periods_py --> n_src_simulator_clone_exchange_history_store_py["src/simulator/clone/exchange/history_store.py"]
    n_src_simulator_clone_trading_pnl_periods_py --> n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"]
    n_src_simulator_clone_trading_pnl_periods_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_pnl_periods_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_pnl_periods_py --> n_src_simulator_clone_trading_value_record_py["src/simulator/clone/trading/value_record.py"]
```

### src/simulator/clone/trading/scrumming_bot.py

Imported by 8. Imports 50.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone_trading_scrumming_bot_py
    n_src_simulator_clone_trading_container_registry_py["src/simulator/clone/trading/container/registry.py"] --> n_src_simulator_clone_trading_scrumming_bot_py
    n_src_simulator_clone_trading_container_restore_py["src/simulator/clone/trading/container/restore.py"] --> n_src_simulator_clone_trading_scrumming_bot_py
    n_src_simulator_clone_trading_scrumming_capital_reservation_mixin_py["src/simulator/clone/trading/scrumming/capital_reservation_mixin.py"] --> n_src_simulator_clone_trading_scrumming_bot_py
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py["src/simulator/clone/trading/scrumming/circuit_breakers.py"] --> n_src_simulator_clone_trading_scrumming_bot_py
    n_src_simulator_clone_trading_scrumming_snapshots_py["src/simulator/clone/trading/scrumming/snapshots.py"] --> n_src_simulator_clone_trading_scrumming_bot_py
    n_src_simulator_clone_trading_scrumming_wire_routing_py["src/simulator/clone/trading/scrumming/wire_routing.py"] --> n_src_simulator_clone_trading_scrumming_bot_py
    n_src_simulator_clone_venue_py["src/simulator/clone/venue.py"] --> n_src_simulator_clone_trading_scrumming_bot_py
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_core_emit_contracts_py["src/simulator/clone/core/emit_contracts.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_core_event_bus_py["src/simulator/clone/core/event_bus.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_core_notifications_py["src/simulator/clone/core/notifications.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_core_price_age_py["src/simulator/clone/core/price_age.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_core_settings_py["src/simulator/clone/core/settings.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_core_signal_contract_py["src/simulator/clone/core/signal_contract.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_exchange_api_logger_py["src/simulator/clone/exchange/api_logger.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_exchange_base_py["src/simulator/clone/exchange/base.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_exchange_ccxt_connector_py["src/simulator/clone/exchange/ccxt_connector.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_exchange_data_pool_py["src/simulator/clone/exchange/data_pool.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_exchange_fleet_clock_py["src/simulator/clone/exchange/fleet_clock.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_exchange_idempotency_py["src/simulator/clone/exchange/idempotency.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_exchange_timeframes_py["src/simulator/clone/exchange/timeframes.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading___init___py["src/simulator/clone/trading/__init__.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_band_touch_py["src/simulator/clone/trading/band_touch.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_bot_variants_py["src/simulator/clone/trading/bot_variants.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_candle_feed_py["src/simulator/clone/trading/candle_feed.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_container_order_path_py["src/simulator/clone/trading/container/order_path.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_container_order_watch_py["src/simulator/clone/trading/container/order_watch.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_container_press_outcome_py["src/simulator/clone/trading/container/press_outcome.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_gate_chain_py["src/simulator/clone/trading/gate_chain.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_gate_vocabulary_py["src/simulator/clone/trading/gate_vocabulary.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_indicators_bb_proximity_py["src/simulator/clone/trading/indicators/bb_proximity.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_indicators_zscore_py["src/simulator/clone/trading/indicators/zscore.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_otd_math_py["src/simulator/clone/trading/otd_math.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_scrumming_fold_tranches_py["src/simulator/clone/trading/scrumming/fold_tranches.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_scrumming_shadow_py["src/simulator/clone/trading/scrumming/shadow.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_scrumming_snapshots_py["src/simulator/clone/trading/scrumming/snapshots.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_stack_math_py["src/simulator/clone/trading/stack_math.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_target_bands_py["src/simulator/clone/trading/target_bands.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_tranche_budget_py["src/simulator/clone/trading/tranche_budget.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_vote_floor_py["src/simulator/clone/trading/vote_floor.py"]
    n_src_simulator_clone_trading_scrumming_bot_py --> n_src_simulator_clone_trading_zone_phase_py["src/simulator/clone/trading/zone_phase.py"]
```

### src/simulator/clone/trading/smart_wire.py

Imported by 4. Imports 9.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_smart_wire_py["src/simulator/clone/trading/smart_wire.py"]
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_smart_wire_py
    n_src_simulator_clone_trading_container_aggregation_py["src/simulator/clone/trading/container/aggregation.py"] --> n_src_simulator_clone_trading_smart_wire_py
    n_src_simulator_clone_trading_container_restore_py["src/simulator/clone/trading/container/restore.py"] --> n_src_simulator_clone_trading_smart_wire_py
    n_src_simulator_clone_trading_scrumming_wire_routing_py["src/simulator/clone/trading/scrumming/wire_routing.py"] --> n_src_simulator_clone_trading_smart_wire_py
    n_src_simulator_clone_trading_smart_wire_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_smart_wire_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_smart_wire_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_smart_wire_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_smart_wire_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_smart_wire_py --> n_src_simulator_clone_core_signal_contract_py["src/simulator/clone/core/signal_contract.py"]
    n_src_simulator_clone_trading_smart_wire_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_smart_wire_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_smart_wire_py --> n_src_simulator_clone_trading_otd_math_py["src/simulator/clone/trading/otd_math.py"]
```

### src/simulator/clone/trading/stack_math.py

Imported by 10. Imports 0.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_stack_math_py["src/simulator/clone/trading/stack_math.py"]
    n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"] --> n_src_simulator_clone_trading_stack_math_py
    n_src_simulator_clone_trading_container_registry_py["src/simulator/clone/trading/container/registry.py"] --> n_src_simulator_clone_trading_stack_math_py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone_trading_stack_math_py
    n_src_simulator_clone_trading_scrumming_fold_tranches_py["src/simulator/clone/trading/scrumming/fold_tranches.py"] --> n_src_simulator_clone_trading_stack_math_py
    n_src_simulator_clone_trading_scrumming_restart_restore_py["src/simulator/clone/trading/scrumming/restart_restore.py"] --> n_src_simulator_clone_trading_stack_math_py
    n_src_simulator_clone_trading_scrumming_shadow_py["src/simulator/clone/trading/scrumming/shadow.py"] --> n_src_simulator_clone_trading_stack_math_py
    n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"] --> n_src_simulator_clone_trading_stack_math_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_stack_math_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_stack_math_py
    n_src_simulator_clone_trading_tranche_budget_py["src/simulator/clone/trading/tranche_budget.py"] --> n_src_simulator_clone_trading_stack_math_py
```

### src/simulator/clone/trading/ta_engine.py

Imported by 16. Imports 31.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
    n_src_simulator_clone_exchange_ccxt_connector_py["src/simulator/clone/exchange/ccxt_connector.py"] --> n_src_simulator_clone_trading_ta_engine_py
    n_src_simulator_clone_exchange_data_pool_py["src/simulator/clone/exchange/data_pool.py"] --> n_src_simulator_clone_trading_ta_engine_py
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py["src/simulator/clone/gui/main_tabs/native_chart_surface.py"] --> n_src_simulator_clone_trading_ta_engine_py
    n_src_simulator_clone_gui_native_chart_py["src/simulator/clone/gui/native_chart.py"] --> n_src_simulator_clone_trading_ta_engine_py
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone_trading_ta_engine_py
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src_simulator_clone_trading_ta_engine_py
    n_src_simulator_clone_trading_candle_feed_py["src/simulator/clone/trading/candle_feed.py"] --> n_src_simulator_clone_trading_ta_engine_py
    n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"] --> n_src_simulator_clone_trading_ta_engine_py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone_trading_ta_engine_py
    n_src_simulator_clone_trading_scrumming_shadow_py["src/simulator/clone/trading/scrumming/shadow.py"] --> n_src_simulator_clone_trading_ta_engine_py
    n_src_simulator_clone_trading_scrumming_snapshots_py["src/simulator/clone/trading/scrumming/snapshots.py"] --> n_src_simulator_clone_trading_ta_engine_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_ta_engine_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_ta_engine_py
    n_src_simulator_clone_trading_ta_signal_provider_py["src/simulator/clone/trading/ta_signal_provider.py"] --> n_src_simulator_clone_trading_ta_engine_py
    n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"] --> n_src_simulator_clone_trading_ta_engine_py
    n_src_simulator_clone_trading_vote_floor_py["src/simulator/clone/trading/vote_floor.py"] --> n_src_simulator_clone_trading_ta_engine_py
    n_src_simulator_clone_trading_ta_engine_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_core_settings_py["src/simulator/clone/core/settings.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_core_signal_contract_py["src/simulator/clone/core/signal_contract.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading___init___py["src/simulator/clone/trading/__init__.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_adx_py["src/simulator/clone/trading/indicators/adx.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_atr_py["src/simulator/clone/trading/indicators/atr.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_bb_proximity_py["src/simulator/clone/trading/indicators/bb_proximity.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_bollinger_py["src/simulator/clone/trading/indicators/bollinger.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_fvg_py["src/simulator/clone/trading/indicators/fvg.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_heikin_ashi_py["src/simulator/clone/trading/indicators/heikin_ashi.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_ichimoku_py["src/simulator/clone/trading/indicators/ichimoku.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_kaufman_er_py["src/simulator/clone/trading/indicators/kaufman_er.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_landing_strip_py["src/simulator/clone/trading/indicators/landing_strip.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_macd_py["src/simulator/clone/trading/indicators/macd.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_macd_taper_py["src/simulator/clone/trading/indicators/macd_taper.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_rsi_py["src/simulator/clone/trading/indicators/rsi.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_slingshot_py["src/simulator/clone/trading/indicators/slingshot.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_stochastic_rsi_py["src/simulator/clone/trading/indicators/stochastic_rsi.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_supertrend_py["src/simulator/clone/trading/indicators/supertrend.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_volume_py["src/simulator/clone/trading/indicators/volume.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_vortex_py["src/simulator/clone/trading/indicators/vortex.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_indicators_zscore_py["src/simulator/clone/trading/indicators/zscore.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_ta_invariants_py["src/simulator/clone/trading/ta_invariants.py"]
    n_src_simulator_clone_trading_ta_engine_py --> n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"]
```

### src/simulator/clone/trading/ta_invariants.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_ta_invariants_py["src/simulator/clone/trading/ta_invariants.py"]
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_ta_invariants_py
```

### src/simulator/clone/trading/ta_signal_provider.py

Imported by 1. Imports 5.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_ta_signal_provider_py["src/simulator/clone/trading/ta_signal_provider.py"]
    n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"] --> n_src_simulator_clone_trading_ta_signal_provider_py
    n_src_simulator_clone_trading_ta_signal_provider_py --> n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"]
    n_src_simulator_clone_trading_ta_signal_provider_py --> n_src_simulator_clone_trading_candle_feed_py["src/simulator/clone/trading/candle_feed.py"]
    n_src_simulator_clone_trading_ta_signal_provider_py --> n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"]
    n_src_simulator_clone_trading_ta_signal_provider_py --> n_src_simulator_clone_trading_indicators_zscore_py["src/simulator/clone/trading/indicators/zscore.py"]
    n_src_simulator_clone_trading_ta_signal_provider_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
```

### src/simulator/clone/trading/target_bands.py

Imported by 7. Imports 0.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_target_bands_py["src/simulator/clone/trading/target_bands.py"]
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_target_bands_py
    n_src_simulator_clone_trading_container_aggregation_py["src/simulator/clone/trading/container/aggregation.py"] --> n_src_simulator_clone_trading_target_bands_py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone_trading_target_bands_py
    n_src_simulator_clone_trading_scrumming_state_io_py["src/simulator/clone/trading/scrumming/state_io.py"] --> n_src_simulator_clone_trading_target_bands_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_target_bands_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_target_bands_py
    n_src_simulator_clone_trading_vote_floor_py["src/simulator/clone/trading/vote_floor.py"] --> n_src_simulator_clone_trading_target_bands_py
```

### src/simulator/clone/trading/trade_grader.py

Imported by 1. Imports 4.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_trade_grader_py["src/simulator/clone/trading/trade_grader.py"]
    n_src_simulator_clone_exchange_history_read_contract_py["src/simulator/clone/exchange/history_read_contract.py"] --> n_src_simulator_clone_trading_trade_grader_py
    n_src_simulator_clone_trading_trade_grader_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_trade_grader_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_trade_grader_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_trade_grader_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
```

### src/simulator/clone/trading/tranche_budget.py

Imported by 6. Imports 5.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_tranche_budget_py["src/simulator/clone/trading/tranche_budget.py"]
    n_src_simulator_clone_trading_container_aggregation_py["src/simulator/clone/trading/container/aggregation.py"] --> n_src_simulator_clone_trading_tranche_budget_py
    n_src_simulator_clone_trading_scrumming_fold_tranches_py["src/simulator/clone/trading/scrumming/fold_tranches.py"] --> n_src_simulator_clone_trading_tranche_budget_py
    n_src_simulator_clone_trading_scrumming_snapshots_py["src/simulator/clone/trading/scrumming/snapshots.py"] --> n_src_simulator_clone_trading_tranche_budget_py
    n_src_simulator_clone_trading_scrumming_state_io_py["src/simulator/clone/trading/scrumming/state_io.py"] --> n_src_simulator_clone_trading_tranche_budget_py
    n_src_simulator_clone_trading_scrumming_wire_routing_py["src/simulator/clone/trading/scrumming/wire_routing.py"] --> n_src_simulator_clone_trading_tranche_budget_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_tranche_budget_py
    n_src_simulator_clone_trading_tranche_budget_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_tranche_budget_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_tranche_budget_py --> n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"]
    n_src_simulator_clone_trading_tranche_budget_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
    n_src_simulator_clone_trading_tranche_budget_py --> n_src_simulator_clone_trading_stack_math_py["src/simulator/clone/trading/stack_math.py"]
```

### src/simulator/clone/trading/value_record.py

Imported by 1. Imports 5.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_value_record_py["src/simulator/clone/trading/value_record.py"]
    n_src_simulator_clone_trading_pnl_periods_py["src/simulator/clone/trading/pnl_periods.py"] --> n_src_simulator_clone_trading_value_record_py
    n_src_simulator_clone_trading_value_record_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_value_record_py --> n_src_simulator_clone_core_io_utils_py["src/simulator/clone/core/io_utils.py"]
    n_src_simulator_clone_trading_value_record_py --> n_src_simulator_clone_core_log_paths_py["src/simulator/clone/core/log_paths.py"]
    n_src_simulator_clone_trading_value_record_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_value_record_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
```

### src/simulator/clone/trading/vote_boost.py

Imported by 11. Imports 14.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone_trading_vote_boost_py
    n_src_simulator_clone_trading_band_touch_py["src/simulator/clone/trading/band_touch.py"] --> n_src_simulator_clone_trading_vote_boost_py
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_vote_boost_py
    n_src_simulator_clone_trading_container_aggregation_py["src/simulator/clone/trading/container/aggregation.py"] --> n_src_simulator_clone_trading_vote_boost_py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone_trading_vote_boost_py
    n_src_simulator_clone_trading_scrumming_shadow_py["src/simulator/clone/trading/scrumming/shadow.py"] --> n_src_simulator_clone_trading_vote_boost_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_vote_boost_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_vote_boost_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_vote_boost_py
    n_src_simulator_clone_trading_vote_floor_py["src/simulator/clone/trading/vote_floor.py"] --> n_src_simulator_clone_trading_vote_boost_py
    n_src_simulator_clone_trading_zone_phase_py["src/simulator/clone/trading/zone_phase.py"] --> n_src_simulator_clone_trading_vote_boost_py
    n_src_simulator_clone_trading_vote_boost_py --> n_src_simulator_clone_trading_band_touch_py["src/simulator/clone/trading/band_touch.py"]
    n_src_simulator_clone_trading_vote_boost_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_vote_boost_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_vote_boost_py --> n_src_simulator_clone_trading_gate_chain_py["src/simulator/clone/trading/gate_chain.py"]
    n_src_simulator_clone_trading_vote_boost_py --> n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"]
    n_src_simulator_clone_trading_vote_boost_py --> n_src_simulator_clone_trading_indicators_adx_py["src/simulator/clone/trading/indicators/adx.py"]
    n_src_simulator_clone_trading_vote_boost_py --> n_src_simulator_clone_trading_indicators_bb_proximity_py["src/simulator/clone/trading/indicators/bb_proximity.py"]
    n_src_simulator_clone_trading_vote_boost_py --> n_src_simulator_clone_trading_indicators_bollinger_py["src/simulator/clone/trading/indicators/bollinger.py"]
    n_src_simulator_clone_trading_vote_boost_py --> n_src_simulator_clone_trading_indicators_landing_strip_py["src/simulator/clone/trading/indicators/landing_strip.py"]
    n_src_simulator_clone_trading_vote_boost_py --> n_src_simulator_clone_trading_indicators_macd_py["src/simulator/clone/trading/indicators/macd.py"]
    n_src_simulator_clone_trading_vote_boost_py --> n_src_simulator_clone_trading_indicators_stochastic_rsi_py["src/simulator/clone/trading/indicators/stochastic_rsi.py"]
    n_src_simulator_clone_trading_vote_boost_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
    n_src_simulator_clone_trading_vote_boost_py --> n_src_simulator_clone_trading_indicators_vortex_py["src/simulator/clone/trading/indicators/vortex.py"]
    n_src_simulator_clone_trading_vote_boost_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
```

### src/simulator/clone/trading/vote_floor.py

Imported by 2. Imports 8.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_vote_floor_py["src/simulator/clone/trading/vote_floor.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone_trading_vote_floor_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_vote_floor_py
    n_src_simulator_clone_trading_vote_floor_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_vote_floor_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_vote_floor_py --> n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"]
    n_src_simulator_clone_trading_vote_floor_py --> n_src_simulator_clone_trading_indicators_bb_proximity_py["src/simulator/clone/trading/indicators/bb_proximity.py"]
    n_src_simulator_clone_trading_vote_floor_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
    n_src_simulator_clone_trading_vote_floor_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
    n_src_simulator_clone_trading_vote_floor_py --> n_src_simulator_clone_trading_target_bands_py["src/simulator/clone/trading/target_bands.py"]
    n_src_simulator_clone_trading_vote_floor_py --> n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"]
```

### src/simulator/clone/trading/wallet_reservations.py

Imported by 4. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_wallet_reservations_py["src/simulator/clone/trading/wallet_reservations.py"]
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_wallet_reservations_py
    n_src_simulator_clone_trading_container_registry_py["src/simulator/clone/trading/container/registry.py"] --> n_src_simulator_clone_trading_wallet_reservations_py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone_trading_wallet_reservations_py
    n_src_simulator_clone_trading_scrumming_wire_routing_py["src/simulator/clone/trading/scrumming/wire_routing.py"] --> n_src_simulator_clone_trading_wallet_reservations_py
    n_src_simulator_clone_trading_wallet_reservations_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_trading_wallet_reservations_py --> n_src_simulator_clone_exchange_market_rules_store_py["src/simulator/clone/exchange/market_rules_store.py"]
```

### src/simulator/clone/trading/zone_phase.py

Imported by 2. Imports 8.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_zone_phase_py["src/simulator/clone/trading/zone_phase.py"]
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_zone_phase_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_zone_phase_py
    n_src_simulator_clone_trading_zone_phase_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_trading_zone_phase_py --> n_src_simulator_clone_exchange_idempotency_py["src/simulator/clone/exchange/idempotency.py"]
    n_src_simulator_clone_trading_zone_phase_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_zone_phase_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_zone_phase_py --> n_src_simulator_clone_trading_otd_math_py["src/simulator/clone/trading/otd_math.py"]
    n_src_simulator_clone_trading_zone_phase_py --> n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"]
    n_src_simulator_clone_trading_zone_phase_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
    n_src_simulator_clone_trading_zone_phase_py --> n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"]
```
