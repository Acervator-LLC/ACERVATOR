# Structure Map of src/trading/scrumming

Reference. One chart for each of the 16 Python modules in `src/trading/scrumming/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/trading/scrumming/__init__.py

Imported by 45. Imports 10.

```mermaid
flowchart LR
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_exchange_api_access_py["src/exchange/api_access.py"] --> n_src_trading_scrumming___init___py
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_trading_scrumming___init___py
    n_src_exchange_robinhood_connector_py["src/exchange/robinhood_connector.py"] --> n_src_trading_scrumming___init___py
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_trading_scrumming___init___py
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_trading_scrumming___init___py
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"] --> n_src_trading_scrumming___init___py
    n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"] --> n_src_trading_scrumming___init___py
    n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"] --> n_src_trading_scrumming___init___py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_trading_scrumming___init___py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_trading_scrumming___init___py
    n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"] --> n_src_trading_scrumming___init___py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_trading_scrumming___init___py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_trading_scrumming___init___py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_trading_scrumming___init___py
    n_src_paper_fake_balance_py["src/paper/fake_balance.py"] --> n_src_trading_scrumming___init___py
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_trading_scrumming___init___py
    n_src_paper_paper_bot_view_py["src/paper/paper_bot_view.py"] --> n_src_trading_scrumming___init___py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_trading_scrumming___init___py
    n_src_paper_paper_wire_py["src/paper/paper_wire.py"] --> n_src_trading_scrumming___init___py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_scrumming___init___py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_trading_scrumming___init___py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_trading_scrumming___init___py
    n_src_simulator_portfolios_py["src/simulator/portfolios.py"] --> n_src_trading_scrumming___init___py
    n_src_simulator_sim_bot_view_py["src/simulator/sim_bot_view.py"] --> n_src_trading_scrumming___init___py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_trading_scrumming___init___py
    n_src_simulator_sim_wire_py["src/simulator/sim_wire.py"] --> n_src_trading_scrumming___init___py
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_trading_scrumming___init___py
    n_src_stocks_etrade_connector_py["src/stocks/etrade_connector.py"] --> n_src_trading_scrumming___init___py
    n_src_stocks_fidelity_connector_py["src/stocks/fidelity_connector.py"] --> n_src_trading_scrumming___init___py
    n_src_stocks_ibkr_connector_py["src/stocks/ibkr_connector.py"] --> n_src_trading_scrumming___init___py
    n_src_stocks_schwab_connector_py["src/stocks/schwab_connector.py"] --> n_src_trading_scrumming___init___py
    n_src_stocks_tastytrade_connector_py["src/stocks/tastytrade_connector.py"] --> n_src_trading_scrumming___init___py
    n_src_stocks_webull_connector_py["src/stocks/webull_connector.py"] --> n_src_trading_scrumming___init___py
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_scrumming___init___py
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_trading_scrumming___init___py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_scrumming___init___py
    n_src_trading_bot_variants_py["src/trading/bot_variants.py"] --> n_src_trading_scrumming___init___py
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_scrumming___init___py
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_scrumming___init___py
    n_src_trading_order_pairing_py["src/trading/order_pairing.py"] --> n_src_trading_scrumming___init___py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_scrumming___init___py
    n_src_trading_trade_calculator_py["src/trading/trade_calculator.py"] --> n_src_trading_scrumming___init___py
    n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"] --> n_src_trading_scrumming___init___py
    n_src_trading_zone_phase_py["src/trading/zone_phase.py"] --> n_src_trading_scrumming___init___py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src_trading_scrumming___init___py
    n_src_trading_scrumming___init___py --> n_src_trading_scrumming_capital_reservation_mixin_py["src/trading/scrumming/capital_reservation_mixin.py"]
    n_src_trading_scrumming___init___py --> n_src_trading_scrumming_circuit_breakers_py["src/trading/scrumming/circuit_breakers.py"]
    n_src_trading_scrumming___init___py --> n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"]
    n_src_trading_scrumming___init___py --> n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"]
    n_src_trading_scrumming___init___py --> n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"]
    n_src_trading_scrumming___init___py --> n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"]
    n_src_trading_scrumming___init___py --> n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"]
    n_src_trading_scrumming___init___py --> n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"]
    n_src_trading_scrumming___init___py --> n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"]
    n_src_trading_scrumming___init___py --> n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"]
```

### src/trading/scrumming/capital_reservation_mixin.py

Imported by 1. Imports 5.

```mermaid
flowchart LR
    n_src_trading_scrumming_capital_reservation_mixin_py["src/trading/scrumming/capital_reservation_mixin.py"]
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_capital_reservation_mixin_py
    n_src_trading_scrumming_capital_reservation_mixin_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_scrumming_capital_reservation_mixin_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_scrumming_capital_reservation_mixin_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_trading_scrumming_capital_reservation_mixin_py --> n_src_trading_capital_reservation_py["src/trading/capital_reservation.py"]
    n_src_trading_scrumming_capital_reservation_mixin_py --> n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"]
```

### src/trading/scrumming/circuit_breakers.py

Imported by 2. Imports 7.

```mermaid
flowchart LR
    n_src_trading_scrumming_circuit_breakers_py["src/trading/scrumming/circuit_breakers.py"]
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_scrumming_circuit_breakers_py
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_circuit_breakers_py
    n_src_trading_scrumming_circuit_breakers_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_scrumming_circuit_breakers_py --> n_src_core_notifications_py["src/core/notifications.py"]
    n_src_trading_scrumming_circuit_breakers_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_circuit_breakers_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_circuit_breakers_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_circuit_breakers_py --> n_src_trading_container_press_outcome_py["src/trading/container/press_outcome.py"]
    n_src_trading_scrumming_circuit_breakers_py --> n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"]
```

### src/trading/scrumming/distribution.py

Imported by 2. Imports 4.

```mermaid
flowchart LR
    n_src_trading_scrumming_distribution_py["src/trading/scrumming/distribution.py"]
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_scrumming_distribution_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_scrumming_distribution_py
    n_src_trading_scrumming_distribution_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_distribution_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_distribution_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_trading_scrumming_distribution_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/trading/scrumming/execution.py

Imported by 5. Imports 26.

```mermaid
flowchart LR
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"]
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_scrumming_execution_py
    n_src_trading_order_pairing_py["src/trading/order_pairing.py"] --> n_src_trading_scrumming_execution_py
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_execution_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_scrumming_execution_py
    n_src_trading_trade_calculator_py["src/trading/trade_calculator.py"] --> n_src_trading_scrumming_execution_py
    n_src_trading_scrumming_execution_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_scrumming_execution_py --> n_src_core_emit_contracts_py["src/core/emit_contracts.py"]
    n_src_trading_scrumming_execution_py --> n_src_core_execution_discipline_py["src/core/execution_discipline.py"]
    n_src_trading_scrumming_execution_py --> n_src_core_notifications_py["src/core/notifications.py"]
    n_src_trading_scrumming_execution_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_scrumming_execution_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_scrumming_execution_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_trading_scrumming_execution_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_trading_scrumming_execution_py --> n_src_exchange_idempotency_py["src/exchange/idempotency.py"]
    n_src_trading_scrumming_execution_py --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_trading_scrumming_execution_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_execution_py --> n_src_trading_bot_variants_py["src/trading/bot_variants.py"]
    n_src_trading_scrumming_execution_py --> n_src_trading_buy_safety_py["src/trading/buy_safety.py"]
    n_src_trading_scrumming_execution_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_execution_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_execution_py --> n_src_trading_container_order_watch_py["src/trading/container/order_watch.py"]
    n_src_trading_scrumming_execution_py --> n_src_trading_container_press_outcome_py["src/trading/container/press_outcome.py"]
    n_src_trading_scrumming_execution_py --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
    n_src_trading_scrumming_execution_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_trading_scrumming_execution_py --> n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"]
    n_src_trading_scrumming_execution_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_execution_py --> n_src_trading_stack_math_py["src/trading/stack_math.py"]
    n_src_trading_scrumming_execution_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_scrumming_execution_py --> n_src_trading_target_bands_py["src/trading/target_bands.py"]
    n_src_trading_scrumming_execution_py --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_trading_scrumming_execution_py --> n_src_trading_wallet_reservations_py["src/trading/wallet_reservations.py"]
```

### src/trading/scrumming/fold_tranches.py

Imported by 3. Imports 8.

```mermaid
flowchart LR
    n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"]
    n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"] --> n_src_trading_scrumming_fold_tranches_py
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_fold_tranches_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_scrumming_fold_tranches_py
    n_src_trading_scrumming_fold_tranches_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_fold_tranches_py --> n_src_trading_bot_variants_py["src/trading/bot_variants.py"]
    n_src_trading_scrumming_fold_tranches_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_fold_tranches_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_fold_tranches_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_trading_scrumming_fold_tranches_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_fold_tranches_py --> n_src_trading_stack_math_py["src/trading/stack_math.py"]
    n_src_trading_scrumming_fold_tranches_py --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
```

### src/trading/scrumming/reconciliation.py

Imported by 4. Imports 15.

```mermaid
flowchart LR
    n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_scrumming_reconciliation_py
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_scrumming_reconciliation_py
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_reconciliation_py
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_scrumming_reconciliation_py
    n_src_trading_scrumming_reconciliation_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_scrumming_reconciliation_py --> n_src_core_emit_contracts_py["src/core/emit_contracts.py"]
    n_src_trading_scrumming_reconciliation_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_scrumming_reconciliation_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_scrumming_reconciliation_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_trading_scrumming_reconciliation_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_trading_scrumming_reconciliation_py --> n_src_exchange_fill_history_py["src/exchange/fill_history.py"]
    n_src_trading_scrumming_reconciliation_py --> n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"]
    n_src_trading_scrumming_reconciliation_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_trading_scrumming_reconciliation_py --> n_src_exchange_idempotency_py["src/exchange/idempotency.py"]
    n_src_trading_scrumming_reconciliation_py --> n_src_exchange_position_health_py["src/exchange/position_health.py"]
    n_src_trading_scrumming_reconciliation_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_reconciliation_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_reconciliation_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_reconciliation_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/trading/scrumming/reentry.py

Imported by 2. Imports 2.

```mermaid
flowchart LR
    n_src_trading_scrumming_reentry_py["src/trading/scrumming/reentry.py"]
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_scrumming_reentry_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_scrumming_reentry_py
    n_src_trading_scrumming_reentry_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_trading_scrumming_reentry_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/trading/scrumming/restart_restore.py

Imported by 3. Imports 5.

```mermaid
flowchart LR
    n_src_trading_scrumming_restart_restore_py["src/trading/scrumming/restart_restore.py"]
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_scrumming_restart_restore_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_scrumming_restart_restore_py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src_trading_scrumming_restart_restore_py
    n_src_trading_scrumming_restart_restore_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_scrumming_restart_restore_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_trading_scrumming_restart_restore_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_restart_restore_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_restart_restore_py --> n_src_trading_stack_math_py["src/trading/stack_math.py"]
```

### src/trading/scrumming/shadow.py

Imported by 4. Imports 11.

```mermaid
flowchart LR
    n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"]
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_shadow_py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_scrumming_shadow_py
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_scrumming_shadow_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_scrumming_shadow_py
    n_src_trading_scrumming_shadow_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_scrumming_shadow_py --> n_src_core_emit_contracts_py["src/core/emit_contracts.py"]
    n_src_trading_scrumming_shadow_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_shadow_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_shadow_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_trading_scrumming_shadow_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_trading_scrumming_shadow_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_trading_scrumming_shadow_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_shadow_py --> n_src_trading_stack_math_py["src/trading/stack_math.py"]
    n_src_trading_scrumming_shadow_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_scrumming_shadow_py --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
```

### src/trading/scrumming/sizing.py

Imported by 53. Imports 10.

```mermaid
flowchart LR
    n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_exchange_api_access_py["src/exchange/api_access.py"] --> n_src_trading_scrumming_sizing_py
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_trading_scrumming_sizing_py
    n_src_exchange_robinhood_connector_py["src/exchange/robinhood_connector.py"] --> n_src_trading_scrumming_sizing_py
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_trading_scrumming_sizing_py
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_trading_scrumming_sizing_py
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"] --> n_src_trading_scrumming_sizing_py
    n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"] --> n_src_trading_scrumming_sizing_py
    n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"] --> n_src_trading_scrumming_sizing_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_trading_scrumming_sizing_py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_trading_scrumming_sizing_py
    n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"] --> n_src_trading_scrumming_sizing_py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_trading_scrumming_sizing_py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_trading_scrumming_sizing_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_trading_scrumming_sizing_py
    n_src_paper_fake_balance_py["src/paper/fake_balance.py"] --> n_src_trading_scrumming_sizing_py
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_trading_scrumming_sizing_py
    n_src_paper_paper_bot_view_py["src/paper/paper_bot_view.py"] --> n_src_trading_scrumming_sizing_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_trading_scrumming_sizing_py
    n_src_paper_paper_wire_py["src/paper/paper_wire.py"] --> n_src_trading_scrumming_sizing_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_scrumming_sizing_py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_trading_scrumming_sizing_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_trading_scrumming_sizing_py
    n_src_simulator_portfolios_py["src/simulator/portfolios.py"] --> n_src_trading_scrumming_sizing_py
    n_src_simulator_sim_bot_view_py["src/simulator/sim_bot_view.py"] --> n_src_trading_scrumming_sizing_py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_trading_scrumming_sizing_py
    n_src_simulator_sim_wire_py["src/simulator/sim_wire.py"] --> n_src_trading_scrumming_sizing_py
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_trading_scrumming_sizing_py
    n_src_stocks_etrade_connector_py["src/stocks/etrade_connector.py"] --> n_src_trading_scrumming_sizing_py
    n_src_stocks_fidelity_connector_py["src/stocks/fidelity_connector.py"] --> n_src_trading_scrumming_sizing_py
    n_src_stocks_ibkr_connector_py["src/stocks/ibkr_connector.py"] --> n_src_trading_scrumming_sizing_py
    n_src_stocks_schwab_connector_py["src/stocks/schwab_connector.py"] --> n_src_trading_scrumming_sizing_py
    n_src_stocks_tastytrade_connector_py["src/stocks/tastytrade_connector.py"] --> n_src_trading_scrumming_sizing_py
    n_src_stocks_webull_connector_py["src/stocks/webull_connector.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_bot_variants_py["src/trading/bot_variants.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_order_pairing_py["src/trading/order_pairing.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_scrumming_distribution_py["src/trading/scrumming/distribution.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_scrumming_reentry_py["src/trading/scrumming/reentry.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_scrumming_restart_restore_py["src/trading/scrumming/restart_restore.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_trade_calculator_py["src/trading/trade_calculator.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_zone_phase_py["src/trading/zone_phase.py"] --> n_src_trading_scrumming_sizing_py
    n_src_trading_scrumming_sizing_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_scrumming_sizing_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_trading_scrumming_sizing_py --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_trading_scrumming_sizing_py --> n_src_stocks___init___py["src/stocks/__init__.py"]
    n_src_trading_scrumming_sizing_py --> n_src_stocks_market_hours_py["src/stocks/market_hours.py"]
    n_src_trading_scrumming_sizing_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_sizing_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_sizing_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_sizing_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_trading_scrumming_sizing_py --> n_src_trading_stack_math_py["src/trading/stack_math.py"]
```

### src/trading/scrumming/snapshots.py

Imported by 4. Imports 11.

```mermaid
flowchart LR
    n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"]
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_trading_scrumming_snapshots_py
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_snapshots_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_scrumming_snapshots_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_scrumming_snapshots_py
    n_src_trading_scrumming_snapshots_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_scrumming_snapshots_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_trading_scrumming_snapshots_py --> n_src_core_feature_telemetry_py["src/core/feature_telemetry.py"]
    n_src_trading_scrumming_snapshots_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_scrumming_snapshots_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_trading_scrumming_snapshots_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_snapshots_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_snapshots_py --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
    n_src_trading_scrumming_snapshots_py --> n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"]
    n_src_trading_scrumming_snapshots_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_scrumming_snapshots_py --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
```

### src/trading/scrumming/state_io.py

Imported by 1. Imports 14.

```mermaid
flowchart LR
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"]
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_state_io_py
    n_src_trading_scrumming_state_io_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_state_io_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_state_io_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_state_io_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_trading_scrumming_state_io_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
    n_src_trading_scrumming_state_io_py --> n_src_trading_scrumming_distribution_py["src/trading/scrumming/distribution.py"]
    n_src_trading_scrumming_state_io_py --> n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"]
    n_src_trading_scrumming_state_io_py --> n_src_trading_scrumming_restart_restore_py["src/trading/scrumming/restart_restore.py"]
    n_src_trading_scrumming_state_io_py --> n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"]
    n_src_trading_scrumming_state_io_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_state_io_py --> n_src_trading_scrumming_target_ramp_py["src/trading/scrumming/target_ramp.py"]
    n_src_trading_scrumming_state_io_py --> n_src_trading_stack_math_py["src/trading/stack_math.py"]
    n_src_trading_scrumming_state_io_py --> n_src_trading_target_bands_py["src/trading/target_bands.py"]
    n_src_trading_scrumming_state_io_py --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
```

### src/trading/scrumming/target_ramp.py

Imported by 6. Imports 0.

```mermaid
flowchart LR
    n_src_trading_scrumming_target_ramp_py["src/trading/scrumming/target_ramp.py"]
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_trading_scrumming_target_ramp_py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_trading_scrumming_target_ramp_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_trading_scrumming_target_ramp_py
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_scrumming_target_ramp_py
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_scrumming_target_ramp_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_scrumming_target_ramp_py
```

### src/trading/scrumming/tick_phases.py

Imported by 2. Imports 32.

```mermaid
flowchart LR
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"]
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_tick_phases_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_scrumming_tick_phases_py
    n_src_trading_scrumming_tick_phases_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_core_emit_contracts_py["src/core/emit_contracts.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_core_notifications_py["src/core/notifications.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_bot_variants_py["src/trading/bot_variants.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_container_order_path_py["src/trading/container/order_path.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_container_order_watch_py["src/trading/container/order_watch.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_container_press_outcome_py["src/trading/container/press_outcome.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_scrumming_distribution_py["src/trading/scrumming/distribution.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_scrumming_reentry_py["src/trading/scrumming/reentry.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_scrumming_restart_restore_py["src/trading/scrumming/restart_restore.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_scrumming_target_ramp_py["src/trading/scrumming/target_ramp.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_stack_math_py["src/trading/stack_math.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_target_bands_py["src/trading/target_bands.py"]
    n_src_trading_scrumming_tick_phases_py --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
```

### src/trading/scrumming/wire_routing.py

Imported by 1. Imports 10.

```mermaid
flowchart LR
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"]
    n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"] --> n_src_trading_scrumming_wire_routing_py
    n_src_trading_scrumming_wire_routing_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_scrumming_wire_routing_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_trading_scrumming_wire_routing_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_wire_routing_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_wire_routing_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_trading_scrumming_wire_routing_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_wire_routing_py --> n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"]
    n_src_trading_scrumming_wire_routing_py --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
    n_src_trading_scrumming_wire_routing_py --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
    n_src_trading_scrumming_wire_routing_py --> n_src_trading_wallet_reservations_py["src/trading/wallet_reservations.py"]
```
