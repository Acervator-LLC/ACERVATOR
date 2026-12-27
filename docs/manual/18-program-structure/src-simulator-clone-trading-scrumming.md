# Structure Map of src/simulator/clone/trading/scrumming

Reference. One chart for each of the 15 Python modules in `src/simulator/clone/trading/scrumming/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/simulator/clone/trading/scrumming/__init__.py

Imported by 11. Imports 10.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"]
    n_src_simulator_clone_exchange_ccxt_connector_py["src/simulator/clone/exchange/ccxt_connector.py"] --> n_src_simulator_clone_trading_scrumming___init___py
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone_trading_scrumming___init___py
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src_simulator_clone_trading_scrumming___init___py
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_scrumming___init___py
    n_src_simulator_clone_trading_bot_variants_py["src/simulator/clone/trading/bot_variants.py"] --> n_src_simulator_clone_trading_scrumming___init___py
    n_src_simulator_clone_trading_container_aggregation_py["src/simulator/clone/trading/container/aggregation.py"] --> n_src_simulator_clone_trading_scrumming___init___py
    n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"] --> n_src_simulator_clone_trading_scrumming___init___py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_scrumming___init___py
    n_src_simulator_clone_trading_tranche_budget_py["src/simulator/clone/trading/tranche_budget.py"] --> n_src_simulator_clone_trading_scrumming___init___py
    n_src_simulator_clone_trading_zone_phase_py["src/simulator/clone/trading/zone_phase.py"] --> n_src_simulator_clone_trading_scrumming___init___py
    n_src_simulator_clone_venue_py["src/simulator/clone/venue.py"] --> n_src_simulator_clone_trading_scrumming___init___py
    n_src_simulator_clone_trading_scrumming___init___py --> n_src_simulator_clone_trading_scrumming_capital_reservation_mixin_py["src/simulator/clone/trading/scrumming/capital_reservation_mixin.py"]
    n_src_simulator_clone_trading_scrumming___init___py --> n_src_simulator_clone_trading_scrumming_circuit_breakers_py["src/simulator/clone/trading/scrumming/circuit_breakers.py"]
    n_src_simulator_clone_trading_scrumming___init___py --> n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"]
    n_src_simulator_clone_trading_scrumming___init___py --> n_src_simulator_clone_trading_scrumming_fold_tranches_py["src/simulator/clone/trading/scrumming/fold_tranches.py"]
    n_src_simulator_clone_trading_scrumming___init___py --> n_src_simulator_clone_trading_scrumming_reconciliation_py["src/simulator/clone/trading/scrumming/reconciliation.py"]
    n_src_simulator_clone_trading_scrumming___init___py --> n_src_simulator_clone_trading_scrumming_shadow_py["src/simulator/clone/trading/scrumming/shadow.py"]
    n_src_simulator_clone_trading_scrumming___init___py --> n_src_simulator_clone_trading_scrumming_snapshots_py["src/simulator/clone/trading/scrumming/snapshots.py"]
    n_src_simulator_clone_trading_scrumming___init___py --> n_src_simulator_clone_trading_scrumming_state_io_py["src/simulator/clone/trading/scrumming/state_io.py"]
    n_src_simulator_clone_trading_scrumming___init___py --> n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"]
    n_src_simulator_clone_trading_scrumming___init___py --> n_src_simulator_clone_trading_scrumming_wire_routing_py["src/simulator/clone/trading/scrumming/wire_routing.py"]
```

### src/simulator/clone/trading/scrumming/capital_reservation_mixin.py

Imported by 1. Imports 4.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_scrumming_capital_reservation_mixin_py["src/simulator/clone/trading/scrumming/capital_reservation_mixin.py"]
    n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"] --> n_src_simulator_clone_trading_scrumming_capital_reservation_mixin_py
    n_src_simulator_clone_trading_scrumming_capital_reservation_mixin_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_scrumming_capital_reservation_mixin_py --> n_src_simulator_clone_core_signal_contract_py["src/simulator/clone/core/signal_contract.py"]
    n_src_simulator_clone_trading_scrumming_capital_reservation_mixin_py --> n_src_simulator_clone_trading_capital_reservation_py["src/simulator/clone/trading/capital_reservation.py"]
    n_src_simulator_clone_trading_scrumming_capital_reservation_mixin_py --> n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"]
```

### src/simulator/clone/trading/scrumming/circuit_breakers.py

Imported by 2. Imports 11.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py["src/simulator/clone/trading/scrumming/circuit_breakers.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone_trading_scrumming_circuit_breakers_py
    n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"] --> n_src_simulator_clone_trading_scrumming_circuit_breakers_py
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py --> n_src_simulator_clone_core_notifications_py["src/simulator/clone/core/notifications.py"]
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py --> n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"]
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py --> n_src_simulator_clone_trading_container_press_outcome_py["src/simulator/clone/trading/container/press_outcome.py"]
    n_src_simulator_clone_trading_scrumming_circuit_breakers_py --> n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"]
```

### src/simulator/clone/trading/scrumming/distribution.py

Imported by 2. Imports 4.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_scrumming_distribution_py["src/simulator/clone/trading/scrumming/distribution.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py["src/simulator/clone/trading/scrumming/state_io.py"] --> n_src_simulator_clone_trading_scrumming_distribution_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_scrumming_distribution_py
    n_src_simulator_clone_trading_scrumming_distribution_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_scrumming_distribution_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_scrumming_distribution_py --> n_src_simulator_clone_trading_otd_math_py["src/simulator/clone/trading/otd_math.py"]
    n_src_simulator_clone_trading_scrumming_distribution_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
```

### src/simulator/clone/trading/scrumming/execution.py

Imported by 3. Imports 30.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"]
    n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"] --> n_src_simulator_clone_trading_scrumming_execution_py
    n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"] --> n_src_simulator_clone_trading_scrumming_execution_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_scrumming_execution_py
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_core_emit_contracts_py["src/simulator/clone/core/emit_contracts.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_core_execution_discipline_py["src/simulator/clone/core/execution_discipline.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_core_notifications_py["src/simulator/clone/core/notifications.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_exchange_api_logger_py["src/simulator/clone/exchange/api_logger.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_exchange_base_py["src/simulator/clone/exchange/base.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_exchange_ccxt_connector_py["src/simulator/clone/exchange/ccxt_connector.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_exchange_idempotency_py["src/simulator/clone/exchange/idempotency.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_exchange_market_rules_store_py["src/simulator/clone/exchange/market_rules_store.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_trading_bot_variants_py["src/simulator/clone/trading/bot_variants.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_trading_buy_safety_py["src/simulator/clone/trading/buy_safety.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_trading_container_order_watch_py["src/simulator/clone/trading/container/order_watch.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_trading_container_press_outcome_py["src/simulator/clone/trading/container/press_outcome.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_trading_gate_vocabulary_py["src/simulator/clone/trading/gate_vocabulary.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_trading_otd_math_py["src/simulator/clone/trading/otd_math.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_trading_scrumming_shadow_py["src/simulator/clone/trading/scrumming/shadow.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_trading_stack_math_py["src/simulator/clone/trading/stack_math.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_trading_target_bands_py["src/simulator/clone/trading/target_bands.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"]
    n_src_simulator_clone_trading_scrumming_execution_py --> n_src_simulator_clone_trading_wallet_reservations_py["src/simulator/clone/trading/wallet_reservations.py"]
```

### src/simulator/clone/trading/scrumming/fold_tranches.py

Imported by 2. Imports 12.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_scrumming_fold_tranches_py["src/simulator/clone/trading/scrumming/fold_tranches.py"]
    n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"] --> n_src_simulator_clone_trading_scrumming_fold_tranches_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_scrumming_fold_tranches_py
    n_src_simulator_clone_trading_scrumming_fold_tranches_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_scrumming_fold_tranches_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_scrumming_fold_tranches_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_scrumming_fold_tranches_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_scrumming_fold_tranches_py --> n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"]
    n_src_simulator_clone_trading_scrumming_fold_tranches_py --> n_src_simulator_clone_trading_bot_variants_py["src/simulator/clone/trading/bot_variants.py"]
    n_src_simulator_clone_trading_scrumming_fold_tranches_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_scrumming_fold_tranches_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_scrumming_fold_tranches_py --> n_src_simulator_clone_trading_otd_math_py["src/simulator/clone/trading/otd_math.py"]
    n_src_simulator_clone_trading_scrumming_fold_tranches_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
    n_src_simulator_clone_trading_scrumming_fold_tranches_py --> n_src_simulator_clone_trading_stack_math_py["src/simulator/clone/trading/stack_math.py"]
    n_src_simulator_clone_trading_scrumming_fold_tranches_py --> n_src_simulator_clone_trading_tranche_budget_py["src/simulator/clone/trading/tranche_budget.py"]
```

### src/simulator/clone/trading/scrumming/reconciliation.py

Imported by 4. Imports 19.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_scrumming_reconciliation_py["src/simulator/clone/trading/scrumming/reconciliation.py"]
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_scrumming_reconciliation_py
    n_src_simulator_clone_trading_container_aggregation_py["src/simulator/clone/trading/container/aggregation.py"] --> n_src_simulator_clone_trading_scrumming_reconciliation_py
    n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"] --> n_src_simulator_clone_trading_scrumming_reconciliation_py
    n_src_simulator_clone_trading_scrumming_state_io_py["src/simulator/clone/trading/scrumming/state_io.py"] --> n_src_simulator_clone_trading_scrumming_reconciliation_py
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator_clone_core_emit_contracts_py["src/simulator/clone/core/emit_contracts.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator_clone_exchange_api_logger_py["src/simulator/clone/exchange/api_logger.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator_clone_exchange_base_py["src/simulator/clone/exchange/base.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator_clone_exchange_ccxt_connector_py["src/simulator/clone/exchange/ccxt_connector.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator_clone_exchange_fill_history_py["src/simulator/clone/exchange/fill_history.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator_clone_exchange_history_helpers_py["src/simulator/clone/exchange/history_helpers.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator_clone_exchange_history_store_py["src/simulator/clone/exchange/history_store.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator_clone_exchange_idempotency_py["src/simulator/clone/exchange/idempotency.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator_clone_exchange_position_health_py["src/simulator/clone/exchange/position_health.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_scrumming_reconciliation_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
```

### src/simulator/clone/trading/scrumming/restart_restore.py

Imported by 2. Imports 9.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_scrumming_restart_restore_py["src/simulator/clone/trading/scrumming/restart_restore.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py["src/simulator/clone/trading/scrumming/state_io.py"] --> n_src_simulator_clone_trading_scrumming_restart_restore_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_scrumming_restart_restore_py
    n_src_simulator_clone_trading_scrumming_restart_restore_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_scrumming_restart_restore_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_scrumming_restart_restore_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_scrumming_restart_restore_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_scrumming_restart_restore_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_scrumming_restart_restore_py --> n_src_simulator_clone_core_log_paths_py["src/simulator/clone/core/log_paths.py"]
    n_src_simulator_clone_trading_scrumming_restart_restore_py --> n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"]
    n_src_simulator_clone_trading_scrumming_restart_restore_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
    n_src_simulator_clone_trading_scrumming_restart_restore_py --> n_src_simulator_clone_trading_stack_math_py["src/simulator/clone/trading/stack_math.py"]
```

### src/simulator/clone/trading/scrumming/shadow.py

Imported by 4. Imports 15.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_scrumming_shadow_py["src/simulator/clone/trading/scrumming/shadow.py"]
    n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"] --> n_src_simulator_clone_trading_scrumming_shadow_py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone_trading_scrumming_shadow_py
    n_src_simulator_clone_trading_scrumming_state_io_py["src/simulator/clone/trading/scrumming/state_io.py"] --> n_src_simulator_clone_trading_scrumming_shadow_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_scrumming_shadow_py
    n_src_simulator_clone_trading_scrumming_shadow_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_scrumming_shadow_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_scrumming_shadow_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_scrumming_shadow_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_scrumming_shadow_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_scrumming_shadow_py --> n_src_simulator_clone_core_emit_contracts_py["src/simulator/clone/core/emit_contracts.py"]
    n_src_simulator_clone_trading_scrumming_shadow_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_scrumming_shadow_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_scrumming_shadow_py --> n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"]
    n_src_simulator_clone_trading_scrumming_shadow_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
    n_src_simulator_clone_trading_scrumming_shadow_py --> n_src_simulator_clone_trading_otd_math_py["src/simulator/clone/trading/otd_math.py"]
    n_src_simulator_clone_trading_scrumming_shadow_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
    n_src_simulator_clone_trading_scrumming_shadow_py --> n_src_simulator_clone_trading_stack_math_py["src/simulator/clone/trading/stack_math.py"]
    n_src_simulator_clone_trading_scrumming_shadow_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
    n_src_simulator_clone_trading_scrumming_shadow_py --> n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"]
```

### src/simulator/clone/trading/scrumming/sizing.py

Imported by 19. Imports 10.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
    n_src_simulator_clone_exchange_ccxt_connector_py["src/simulator/clone/exchange/ccxt_connector.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_bot_variants_py["src/simulator/clone/trading/bot_variants.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_container_aggregation_py["src/simulator/clone/trading/container/aggregation.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_scrumming_distribution_py["src/simulator/clone/trading/scrumming/distribution.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_scrumming_execution_py["src/simulator/clone/trading/scrumming/execution.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_scrumming_fold_tranches_py["src/simulator/clone/trading/scrumming/fold_tranches.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_scrumming_reconciliation_py["src/simulator/clone/trading/scrumming/reconciliation.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_scrumming_restart_restore_py["src/simulator/clone/trading/scrumming/restart_restore.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_scrumming_shadow_py["src/simulator/clone/trading/scrumming/shadow.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_scrumming_state_io_py["src/simulator/clone/trading/scrumming/state_io.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_scrumming_wire_routing_py["src/simulator/clone/trading/scrumming/wire_routing.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_tranche_budget_py["src/simulator/clone/trading/tranche_budget.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_zone_phase_py["src/simulator/clone/trading/zone_phase.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_venue_py["src/simulator/clone/venue.py"] --> n_src_simulator_clone_trading_scrumming_sizing_py
    n_src_simulator_clone_trading_scrumming_sizing_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_trading_scrumming_sizing_py --> n_src_simulator_clone_exchange_base_py["src/simulator/clone/exchange/base.py"]
    n_src_simulator_clone_trading_scrumming_sizing_py --> n_src_simulator_clone_exchange_market_rules_store_py["src/simulator/clone/exchange/market_rules_store.py"]
    n_src_simulator_clone_trading_scrumming_sizing_py --> n_src_simulator_clone_stocks___init___py["src/simulator/clone/stocks/__init__.py"]
    n_src_simulator_clone_trading_scrumming_sizing_py --> n_src_simulator_clone_stocks_market_hours_py["src/simulator/clone/stocks/market_hours.py"]
    n_src_simulator_clone_trading_scrumming_sizing_py --> n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"]
    n_src_simulator_clone_trading_scrumming_sizing_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_scrumming_sizing_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_scrumming_sizing_py --> n_src_simulator_clone_trading_otd_math_py["src/simulator/clone/trading/otd_math.py"]
    n_src_simulator_clone_trading_scrumming_sizing_py --> n_src_simulator_clone_trading_stack_math_py["src/simulator/clone/trading/stack_math.py"]
```

### src/simulator/clone/trading/scrumming/snapshots.py

Imported by 3. Imports 9.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_scrumming_snapshots_py["src/simulator/clone/trading/scrumming/snapshots.py"]
    n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"] --> n_src_simulator_clone_trading_scrumming_snapshots_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_scrumming_snapshots_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_scrumming_snapshots_py
    n_src_simulator_clone_trading_scrumming_snapshots_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_scrumming_snapshots_py --> n_src_simulator_clone_core_event_bus_py["src/simulator/clone/core/event_bus.py"]
    n_src_simulator_clone_trading_scrumming_snapshots_py --> n_src_simulator_clone_core_feature_telemetry_py["src/simulator/clone/core/feature_telemetry.py"]
    n_src_simulator_clone_trading_scrumming_snapshots_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_scrumming_snapshots_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_scrumming_snapshots_py --> n_src_simulator_clone_trading_gate_vocabulary_py["src/simulator/clone/trading/gate_vocabulary.py"]
    n_src_simulator_clone_trading_scrumming_snapshots_py --> n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"]
    n_src_simulator_clone_trading_scrumming_snapshots_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
    n_src_simulator_clone_trading_scrumming_snapshots_py --> n_src_simulator_clone_trading_tranche_budget_py["src/simulator/clone/trading/tranche_budget.py"]
```

### src/simulator/clone/trading/scrumming/state_io.py

Imported by 1. Imports 17.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_scrumming_state_io_py["src/simulator/clone/trading/scrumming/state_io.py"]
    n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"] --> n_src_simulator_clone_trading_scrumming_state_io_py
    n_src_simulator_clone_trading_scrumming_state_io_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py --> n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py --> n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py --> n_src_simulator_clone_trading_indicators_zscore_py["src/simulator/clone/trading/indicators/zscore.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py --> n_src_simulator_clone_trading_scrumming_distribution_py["src/simulator/clone/trading/scrumming/distribution.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py --> n_src_simulator_clone_trading_scrumming_reconciliation_py["src/simulator/clone/trading/scrumming/reconciliation.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py --> n_src_simulator_clone_trading_scrumming_restart_restore_py["src/simulator/clone/trading/scrumming/restart_restore.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py --> n_src_simulator_clone_trading_scrumming_shadow_py["src/simulator/clone/trading/scrumming/shadow.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py --> n_src_simulator_clone_trading_scrumming_target_ramp_py["src/simulator/clone/trading/scrumming/target_ramp.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py --> n_src_simulator_clone_trading_target_bands_py["src/simulator/clone/trading/target_bands.py"]
    n_src_simulator_clone_trading_scrumming_state_io_py --> n_src_simulator_clone_trading_tranche_budget_py["src/simulator/clone/trading/tranche_budget.py"]
```

### src/simulator/clone/trading/scrumming/target_ramp.py

Imported by 3. Imports 0.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_scrumming_target_ramp_py["src/simulator/clone/trading/scrumming/target_ramp.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone_trading_scrumming_target_ramp_py
    n_src_simulator_clone_trading_scrumming_state_io_py["src/simulator/clone/trading/scrumming/state_io.py"] --> n_src_simulator_clone_trading_scrumming_target_ramp_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_scrumming_target_ramp_py
```

### src/simulator/clone/trading/scrumming/tick_phases.py

Imported by 2. Imports 34.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"]
    n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"] --> n_src_simulator_clone_trading_scrumming_tick_phases_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_scrumming_tick_phases_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_core_emit_contracts_py["src/simulator/clone/core/emit_contracts.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_core_notifications_py["src/simulator/clone/core/notifications.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_core_signal_contract_py["src/simulator/clone/core/signal_contract.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_exchange_base_py["src/simulator/clone/exchange/base.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_band_touch_py["src/simulator/clone/trading/band_touch.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_bot_variants_py["src/simulator/clone/trading/bot_variants.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_candle_feed_py["src/simulator/clone/trading/candle_feed.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_container_order_path_py["src/simulator/clone/trading/container/order_path.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_container_order_watch_py["src/simulator/clone/trading/container/order_watch.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_container_press_outcome_py["src/simulator/clone/trading/container/press_outcome.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_gate_chain_py["src/simulator/clone/trading/gate_chain.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_gate_vocabulary_py["src/simulator/clone/trading/gate_vocabulary.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_indicators_zscore_py["src/simulator/clone/trading/indicators/zscore.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_otd_math_py["src/simulator/clone/trading/otd_math.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_scrumming_distribution_py["src/simulator/clone/trading/scrumming/distribution.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_scrumming_restart_restore_py["src/simulator/clone/trading/scrumming/restart_restore.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_scrumming_snapshots_py["src/simulator/clone/trading/scrumming/snapshots.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_scrumming_target_ramp_py["src/simulator/clone/trading/scrumming/target_ramp.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_stack_math_py["src/simulator/clone/trading/stack_math.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_target_bands_py["src/simulator/clone/trading/target_bands.py"]
    n_src_simulator_clone_trading_scrumming_tick_phases_py --> n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"]
```

### src/simulator/clone/trading/scrumming/wire_routing.py

Imported by 1. Imports 14.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_scrumming_wire_routing_py["src/simulator/clone/trading/scrumming/wire_routing.py"]
    n_src_simulator_clone_trading_scrumming___init___py["src/simulator/clone/trading/scrumming/__init__.py"] --> n_src_simulator_clone_trading_scrumming_wire_routing_py
    n_src_simulator_clone_trading_scrumming_wire_routing_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_scrumming_wire_routing_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_scrumming_wire_routing_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_scrumming_wire_routing_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_trading_scrumming_wire_routing_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_trading_scrumming_wire_routing_py --> n_src_simulator_clone_core_event_bus_py["src/simulator/clone/core/event_bus.py"]
    n_src_simulator_clone_trading_scrumming_wire_routing_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_trading_scrumming_wire_routing_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_trading_scrumming_wire_routing_py --> n_src_simulator_clone_trading_otd_math_py["src/simulator/clone/trading/otd_math.py"]
    n_src_simulator_clone_trading_scrumming_wire_routing_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
    n_src_simulator_clone_trading_scrumming_wire_routing_py --> n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"]
    n_src_simulator_clone_trading_scrumming_wire_routing_py --> n_src_simulator_clone_trading_smart_wire_py["src/simulator/clone/trading/smart_wire.py"]
    n_src_simulator_clone_trading_scrumming_wire_routing_py --> n_src_simulator_clone_trading_tranche_budget_py["src/simulator/clone/trading/tranche_budget.py"]
    n_src_simulator_clone_trading_scrumming_wire_routing_py --> n_src_simulator_clone_trading_wallet_reservations_py["src/simulator/clone/trading/wallet_reservations.py"]
```
