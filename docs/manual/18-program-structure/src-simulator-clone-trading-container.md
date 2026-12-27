# Structure Map of src/simulator/clone/trading/container

Reference. One chart for each of the 8 Python modules in `src/simulator/clone/trading/container/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/simulator/clone/trading/container/__init__.py

Imported by 30. Imports 3.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_core_logging_engine_py["src/simulator/clone/core/logging_engine.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_exchange_venue_totals_py["src/simulator/clone/exchange/venue_totals.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py["src/simulator/clone/gui/main_tabs/native_chart_surface.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_gate_vocabulary_py["src/simulator/clone/trading/gate_vocabulary.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_pnl_periods_py["src/simulator/clone/trading/pnl_periods.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py["src/simulator/clone/trading/scrumming/circuit_breakers.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_scrumming_distribution_py["src/simulator/clone/trading/scrumming/distribution.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_scrumming_fold_tranches_py["src/simulator/clone/trading/scrumming/fold_tranches.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_scrumming_reconciliation_py["src/simulator/clone/trading/scrumming/reconciliation.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_scrumming_shadow_py["src/simulator/clone/trading/scrumming/shadow.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_scrumming_snapshots_py["src/simulator/clone/trading/scrumming/snapshots.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_scrumming_state_io_py["src/simulator/clone/trading/scrumming/state_io.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_scrumming_wire_routing_py["src/simulator/clone/trading/scrumming/wire_routing.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_smart_wire_py["src/simulator/clone/trading/smart_wire.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_tranche_budget_py["src/simulator/clone/trading/tranche_budget.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_value_record_py["src/simulator/clone/trading/value_record.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_vote_floor_py["src/simulator/clone/trading/vote_floor.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_zone_phase_py["src/simulator/clone/trading/zone_phase.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_venue_py["src/simulator/clone/venue.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_clone_trading_container___init___py
    n_src_simulator_clone_trading_container___init___py --> n_src_simulator_clone_trading_container_aggregation_py["src/simulator/clone/trading/container/aggregation.py"]
    n_src_simulator_clone_trading_container___init___py --> n_src_simulator_clone_trading_container_registry_py["src/simulator/clone/trading/container/registry.py"]
    n_src_simulator_clone_trading_container___init___py --> n_src_simulator_clone_trading_container_restore_py["src/simulator/clone/trading/container/restore.py"]
```

### src/simulator/clone/trading/container/aggregation.py

Imported by 1. Imports 21.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_container_aggregation_py["src/simulator/clone/trading/container/aggregation.py"]
    n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"] --> n_src_simulator_clone_trading_container_aggregation_py
    n_src_simulator_clone_trading_container_aggregation_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_exchange_currency_rate_monitor_py["src/simulator/clone/exchange/currency_rate_monitor.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_exchange_history_helpers_py["src/simulator/clone/exchange/history_helpers.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_exchange_history_read_contract_py["src/simulator/clone/exchange/history_read_contract.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_exchange_history_start_py["src/simulator/clone/exchange/history_start.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_exchange_history_store_py["src/simulator/clone/exchange/history_store.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_exchange_idempotency_py["src/simulator/clone/exchange/idempotency.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_trading_market_cycles_py["src/simulator/clone/trading/market_cycles.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_trading_pnl_periods_py["src/simulator/clone/trading/pnl_periods.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_trading_scrumming_reconciliation_py["src/simulator/clone/trading/scrumming/reconciliation.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_trading_smart_wire_py["src/simulator/clone/trading/smart_wire.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_trading_target_bands_py["src/simulator/clone/trading/target_bands.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_trading_tranche_budget_py["src/simulator/clone/trading/tranche_budget.py"]
    n_src_simulator_clone_trading_container_aggregation_py --> n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"]
```

### src/simulator/clone/trading/container/config.py

Imported by 33. Imports 6.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_core_logging_engine_py["src/simulator/clone/core/logging_engine.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_exchange_venue_totals_py["src/simulator/clone/exchange/venue_totals.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py["src/simulator/clone/gui/main_tabs/native_chart_surface.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_container_aggregation_py["src/simulator/clone/trading/container/aggregation.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_container_order_watch_py["src/simulator/clone/trading/container/order_watch.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_container_registry_py["src/simulator/clone/trading/container/registry.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_container_restore_py["src/simulator/clone/trading/container/restore.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_pnl_periods_py["src/simulator/clone/trading/pnl_periods.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py["src/simulator/clone/trading/scrumming/circuit_breakers.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_scrumming_distribution_py["src/simulator/clone/trading/scrumming/distribution.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_scrumming_fold_tranches_py["src/simulator/clone/trading/scrumming/fold_tranches.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_scrumming_reconciliation_py["src/simulator/clone/trading/scrumming/reconciliation.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_scrumming_shadow_py["src/simulator/clone/trading/scrumming/shadow.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_scrumming_snapshots_py["src/simulator/clone/trading/scrumming/snapshots.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_scrumming_state_io_py["src/simulator/clone/trading/scrumming/state_io.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_scrumming_wire_routing_py["src/simulator/clone/trading/scrumming/wire_routing.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_smart_wire_py["src/simulator/clone/trading/smart_wire.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_tranche_budget_py["src/simulator/clone/trading/tranche_budget.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_value_record_py["src/simulator/clone/trading/value_record.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_vote_floor_py["src/simulator/clone/trading/vote_floor.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_zone_phase_py["src/simulator/clone/trading/zone_phase.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_venue_py["src/simulator/clone/venue.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_clone_trading_container_config_py
    n_src_simulator_clone_trading_container_config_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_container_config_py --> n_src_simulator_clone_core_settings_py["src/simulator/clone/core/settings.py"]
    n_src_simulator_clone_trading_container_config_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_trading_container_config_py --> n_src_simulator_clone_exchange_base_py["src/simulator/clone/exchange/base.py"]
    n_src_simulator_clone_trading_container_config_py --> n_src_simulator_clone_exchange_timeframes_py["src/simulator/clone/exchange/timeframes.py"]
    n_src_simulator_clone_trading_container_config_py --> n_src_simulator_clone_trading_stack_math_py["src/simulator/clone/trading/stack_math.py"]
```

### src/simulator/clone/trading/container/order_path.py

Imported by 4. Imports 1.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_container_order_path_py["src/simulator/clone/trading/container/order_path.py"]
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_container_order_path_py
    n_src_simulator_clone_trading_gate_vocabulary_py["src/simulator/clone/trading/gate_vocabulary.py"] --> n_src_simulator_clone_trading_container_order_path_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_container_order_path_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_container_order_path_py
    n_src_simulator_clone_trading_container_order_path_py --> n_src_simulator_clone_trading_container_press_outcome_py["src/simulator/clone/trading/container/press_outcome.py"]
```

### src/simulator/clone/trading/container/order_watch.py

Imported by 5. Imports 4.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_container_order_watch_py["src/simulator/clone/trading/container/order_watch.py"]
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_container_order_watch_py
    n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"] --> n_src_simulator_clone_trading_container_order_watch_py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone_trading_container_order_watch_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_container_order_watch_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_container_order_watch_py
    n_src_simulator_clone_trading_container_order_watch_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_container_order_watch_py --> n_src_simulator_clone_core_price_age_py["src/simulator/clone/core/price_age.py"]
    n_src_simulator_clone_trading_container_order_watch_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_container_order_watch_py --> n_src_simulator_clone_trading_container_press_outcome_py["src/simulator/clone/trading/container/press_outcome.py"]
```

### src/simulator/clone/trading/container/press_outcome.py

Imported by 8. Imports 0.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_container_press_outcome_py["src/simulator/clone/trading/container/press_outcome.py"]
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_container_press_outcome_py
    n_src_simulator_clone_trading_container_order_path_py["src/simulator/clone/trading/container/order_path.py"] --> n_src_simulator_clone_trading_container_press_outcome_py
    n_src_simulator_clone_trading_container_order_watch_py["src/simulator/clone/trading/container/order_watch.py"] --> n_src_simulator_clone_trading_container_press_outcome_py
    n_src_simulator_clone_trading_gate_vocabulary_py["src/simulator/clone/trading/gate_vocabulary.py"] --> n_src_simulator_clone_trading_container_press_outcome_py
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py["src/simulator/clone/trading/scrumming/circuit_breakers.py"] --> n_src_simulator_clone_trading_container_press_outcome_py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone_trading_container_press_outcome_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_container_press_outcome_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_container_press_outcome_py
```

### src/simulator/clone/trading/container/registry.py

Imported by 1. Imports 8.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_container_registry_py["src/simulator/clone/trading/container/registry.py"]
    n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"] --> n_src_simulator_clone_trading_container_registry_py
    n_src_simulator_clone_trading_container_registry_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_trading_container_registry_py --> n_src_simulator_clone_exchange_market_pairs_scout_py["src/simulator/clone/exchange/market_pairs_scout.py"]
    n_src_simulator_clone_trading_container_registry_py --> n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"]
    n_src_simulator_clone_trading_container_registry_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_container_registry_py --> n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"]
    n_src_simulator_clone_trading_container_registry_py --> n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"]
    n_src_simulator_clone_trading_container_registry_py --> n_src_simulator_clone_trading_stack_math_py["src/simulator/clone/trading/stack_math.py"]
    n_src_simulator_clone_trading_container_registry_py --> n_src_simulator_clone_trading_wallet_reservations_py["src/simulator/clone/trading/wallet_reservations.py"]
```

### src/simulator/clone/trading/container/restore.py

Imported by 3. Imports 8.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_container_restore_py["src/simulator/clone/trading/container/restore.py"]
    n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"] --> n_src_simulator_clone_trading_container_restore_py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_simulator_clone_trading_container_restore_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_clone_trading_container_restore_py
    n_src_simulator_clone_trading_container_restore_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_container_restore_py --> n_src_simulator_clone_core_state_manager_py["src/simulator/clone/core/state_manager.py"]
    n_src_simulator_clone_trading_container_restore_py --> n_src_simulator_clone_trading___init___py["src/simulator/clone/trading/__init__.py"]
    n_src_simulator_clone_trading_container_restore_py --> n_src_simulator_clone_trading_capital_reservation_py["src/simulator/clone/trading/capital_reservation.py"]
    n_src_simulator_clone_trading_container_restore_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_container_restore_py --> n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"]
    n_src_simulator_clone_trading_container_restore_py --> n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"]
    n_src_simulator_clone_trading_container_restore_py --> n_src_simulator_clone_trading_smart_wire_py["src/simulator/clone/trading/smart_wire.py"]
```
