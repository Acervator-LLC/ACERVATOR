# Structure Map of src/simulator

Reference. One chart for each of the 34 Python modules in `src/simulator/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/simulator/__init__.py

Imported by 13. Imports 0. Run by 1.

```mermaid
flowchart LR
    n_src_simulator___init___py["src/simulator/__init__.py"]
    n_an_import_of_any_module_in_src_simulator_["an import of any module in src/simulator/"] -->|runs| n_src_simulator___init___py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_simulator___init___py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_simulator___init___py
    n_src_gui_simulator_sim_bot_wizard_surface_py["src/gui/simulator/sim_bot_wizard_surface.py"] --> n_src_simulator___init___py
    n_src_gui_simulator_sim_exchange_choice_py["src/gui/simulator/sim_exchange_choice.py"] --> n_src_simulator___init___py
    n_src_gui_simulator_sim_price_paths_choice_py["src/gui/simulator/sim_price_paths_choice.py"] --> n_src_simulator___init___py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator___init___py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator___init___py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator___init___py
    n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"] --> n_src_simulator___init___py
    n_src_simulator_directed_back_test_py["src/simulator/directed_back_test.py"] --> n_src_simulator___init___py
    n_src_simulator_frozen_run_hook_py["src/simulator/frozen_run_hook.py"] --> n_src_simulator___init___py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator___init___py
    n_src_simulator_user_back_test_py["src/simulator/user_back_test.py"] --> n_src_simulator___init___py
```

### src/simulator/back_test.py

Imported by 16. Imports 31.

```mermaid
flowchart LR
    n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_simulator_back_test_py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_simulator_back_test_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_back_test_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_back_test_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator_back_test_py
    n_src_paper_paper_bot_view_py["src/paper/paper_bot_view.py"] --> n_src_simulator_back_test_py
    n_src_paper_paper_log_py["src/paper/paper_log.py"] --> n_src_simulator_back_test_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_simulator_back_test_py
    n_src_simulator_back_test_configurations_py["src/simulator/back_test_configurations.py"] --> n_src_simulator_back_test_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_simulator_back_test_py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_simulator_back_test_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_back_test_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_back_test_py
    n_src_simulator_sim_bot_view_py["src/simulator/sim_bot_view.py"] --> n_src_simulator_back_test_py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_simulator_back_test_py
    n_src_simulator_tablet_retrieval_py["src/simulator/tablet_retrieval.py"] --> n_src_simulator_back_test_py
    n_src_simulator_back_test_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_simulator_back_test_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_simulator_back_test_py --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_simulator_back_test_py --> n_src_exchange_position_health_py["src/exchange/position_health.py"]
    n_src_simulator_back_test_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_simulator_back_test_py --> n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_simulator_back_test_py --> n_src_simulator_parity_report_py["src/simulator/parity_report.py"]
    n_src_simulator_back_test_py --> n_src_simulator_portfolios_py["src/simulator/portfolios.py"]
    n_src_simulator_back_test_py --> n_src_simulator_run_process_py["src/simulator/run_process.py"]
    n_src_simulator_back_test_py --> n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_simulator_back_test_py --> n_src_simulator_sim_options_py["src/simulator/sim_options.py"]
    n_src_simulator_back_test_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_simulator_back_test_py --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_simulator_back_test_py --> n_src_trading_bot_variants_py["src/trading/bot_variants.py"]
    n_src_simulator_back_test_py --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_simulator_back_test_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_simulator_back_test_py --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_simulator_back_test_py --> n_src_trading_indicators_bb_proximity_py["src/trading/indicators/bb_proximity.py"]
    n_src_simulator_back_test_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_simulator_back_test_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
    n_src_simulator_back_test_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_simulator_back_test_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_simulator_back_test_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_simulator_back_test_py --> n_src_trading_stack_math_py["src/trading/stack_math.py"]
    n_src_simulator_back_test_py --> n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"]
    n_src_simulator_back_test_py --> n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"]
    n_src_simulator_back_test_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_simulator_back_test_py --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
    n_src_simulator_back_test_py --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_simulator_back_test_py --> n_src_trading_vote_floor_py["src/trading/vote_floor.py"]
    n_src_simulator_back_test_py --> n_src_trading_zone_phase_py["src/trading/zone_phase.py"]
```

### src/simulator/back_test_configurations.py

Imported by 4. Imports 10.

```mermaid
flowchart LR
    n_src_simulator_back_test_configurations_py["src/simulator/back_test_configurations.py"]
    n_src_gui_simulator_sim_price_paths_choice_py["src/gui/simulator/sim_price_paths_choice.py"] --> n_src_simulator_back_test_configurations_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_back_test_configurations_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_back_test_configurations_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator_back_test_configurations_py
    n_src_simulator_back_test_configurations_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_back_test_configurations_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_back_test_configurations_py --> n_src_simulator_configuration_pair_py["src/simulator/configuration_pair.py"]
    n_src_simulator_back_test_configurations_py --> n_src_simulator_directed_back_test_py["src/simulator/directed_back_test.py"]
    n_src_simulator_back_test_configurations_py --> n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_simulator_back_test_configurations_py --> n_src_simulator_price_paths_py["src/simulator/price_paths.py"]
    n_src_simulator_back_test_configurations_py --> n_src_simulator_run_process_py["src/simulator/run_process.py"]
    n_src_simulator_back_test_configurations_py --> n_src_simulator_sim_options_py["src/simulator/sim_options.py"]
    n_src_simulator_back_test_configurations_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_simulator_back_test_configurations_py --> n_src_trading_coin_holder_py["src/trading/coin_holder.py"]
```

### src/simulator/bot_workers.py

Imported by 4. Imports 23.

```mermaid
flowchart LR
    n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"]
    n_src_simulator_directed_back_test_py["src/simulator/directed_back_test.py"] --> n_src_simulator_bot_workers_py
    n_src_simulator_frozen_run_hook_py["src/simulator/frozen_run_hook.py"] --> n_src_simulator_bot_workers_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_bot_workers_py
    n_src_simulator_user_back_test_py["src/simulator/user_back_test.py"] --> n_src_simulator_bot_workers_py
    n_src_simulator_bot_workers_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_clone_core_emit_contracts_py["src/simulator/clone/core/emit_contracts.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_clone_core_event_bus_py["src/simulator/clone/core/event_bus.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_clone_core_io_utils_py["src/simulator/clone/core/io_utils.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_clone_core_log_paths_py["src/simulator/clone/core/log_paths.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_clone_core_logging_engine_py["src/simulator/clone/core/logging_engine.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_clone_core_signal_contract_py["src/simulator/clone/core/signal_contract.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_clone_exchange_base_py["src/simulator/clone/exchange/base.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_clone_exchange_history_store_py["src/simulator/clone/exchange/history_store.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_clone_trading_capital_reservation_py["src/simulator/clone/trading/capital_reservation.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_clone_venue_py["src/simulator/clone/venue.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_rezero_misses_py["src/simulator/rezero_misses.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_run_feed_py["src/simulator/run_feed.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_run_process_py["src/simulator/run_process.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_sim_options_py["src/simulator/sim_options.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_tablet_check_py["src/simulator/tablet_check.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_user_back_test_py["src/simulator/user_back_test.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_simulator_bot_workers_py --> n_src_simulator_ytd_snapshot_py["src/simulator/ytd_snapshot.py"]
```

### src/simulator/configuration_pair.py

Imported by 2. Imports 1.

```mermaid
flowchart LR
    n_src_simulator_configuration_pair_py["src/simulator/configuration_pair.py"]
    n_src_simulator_back_test_configurations_py["src/simulator/back_test_configurations.py"] --> n_src_simulator_configuration_pair_py
    n_src_simulator_user_back_test_py["src/simulator/user_back_test.py"] --> n_src_simulator_configuration_pair_py
    n_src_simulator_configuration_pair_py --> n_src_simulator_tablet_check_py["src/simulator/tablet_check.py"]
```

### src/simulator/directed_back_test.py

Imported by 7. Imports 10.

```mermaid
flowchart LR
    n_src_simulator_directed_back_test_py["src/simulator/directed_back_test.py"]
    n_src_gui_simulator_sim_proposal_choice_py["src/gui/simulator/sim_proposal_choice.py"] --> n_src_simulator_directed_back_test_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_directed_back_test_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_directed_back_test_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator_directed_back_test_py
    n_src_simulator_back_test_configurations_py["src/simulator/back_test_configurations.py"] --> n_src_simulator_directed_back_test_py
    n_src_simulator_rezero_misses_py["src/simulator/rezero_misses.py"] --> n_src_simulator_directed_back_test_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_directed_back_test_py
    n_src_simulator_directed_back_test_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_directed_back_test_py --> n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"]
    n_src_simulator_directed_back_test_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_directed_back_test_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
    n_src_simulator_directed_back_test_py --> n_src_simulator_rezero_misses_py["src/simulator/rezero_misses.py"]
    n_src_simulator_directed_back_test_py --> n_src_simulator_run_process_py["src/simulator/run_process.py"]
    n_src_simulator_directed_back_test_py --> n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_simulator_directed_back_test_py --> n_src_simulator_tablet_check_py["src/simulator/tablet_check.py"]
    n_src_simulator_directed_back_test_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_simulator_directed_back_test_py --> n_src_simulator_ytd_trade_source_py["src/simulator/ytd_trade_source.py"]
```

### src/simulator/fleet_source.py

Imported by 13. Imports 20.

```mermaid
flowchart LR
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_simulator_fleet_source_py
    n_src_gui_simulator_sim_bot_wizard_surface_py["src/gui/simulator/sim_bot_wizard_surface.py"] --> n_src_simulator_fleet_source_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_fleet_source_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_fleet_source_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_back_test_configurations_py["src/simulator/back_test_configurations.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_sim_bot_manager_py["src/simulator/sim_bot_manager.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_sim_bot_view_py["src/simulator/sim_bot_view.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_fleet_source_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_simulator_fleet_source_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_simulator_fleet_source_py --> n_src_core_state_manager_py["src/core/state_manager.py"]
    n_src_simulator_fleet_source_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_simulator_fleet_source_py --> n_src_simulator_clone_core_settings_py["src/simulator/clone/core/settings.py"]
    n_src_simulator_fleet_source_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_fleet_source_py --> n_src_simulator_clone_trading_container_fleet_changes_py["src/simulator/clone/trading/container/fleet_changes.py"]
    n_src_simulator_fleet_source_py --> n_src_simulator_clone_trading_container_restore_py["src/simulator/clone/trading/container/restore.py"]
    n_src_simulator_fleet_source_py --> n_src_simulator_sim_wire_py["src/simulator/sim_wire.py"]
    n_src_simulator_fleet_source_py --> n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"]
    n_src_simulator_fleet_source_py --> n_src_simulator_ytd_trade_source_py["src/simulator/ytd_trade_source.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_coin_holder_py["src/trading/coin_holder.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_scrumming_target_ramp_py["src/trading/scrumming/target_ramp.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_target_bands_py["src/trading/target_bands.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_wallet_reservations_py["src/trading/wallet_reservations.py"]
```

### src/simulator/frozen_run_hook.py

Imported by 0. Imports 3. Run by 1.

```mermaid
flowchart LR
    n_src_simulator_frozen_run_hook_py["src/simulator/frozen_run_hook.py"]
    n_tools_spec_common_py__in_RUNTIME_HOOK_FILES["tools/spec_common.py, in RUNTIME_HOOK_FILES"] -->|runs| n_src_simulator_frozen_run_hook_py
    n_src_simulator_frozen_run_hook_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_frozen_run_hook_py --> n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"]
    n_src_simulator_frozen_run_hook_py --> n_src_simulator_run_process_py["src/simulator/run_process.py"]
```

### src/simulator/gate_log_source.py

Imported by 1. Imports 3.

```mermaid
flowchart LR
    n_src_simulator_gate_log_source_py["src/simulator/gate_log_source.py"]
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_simulator_gate_log_source_py
    n_src_simulator_gate_log_source_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_simulator_gate_log_source_py --> n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"]
    n_src_simulator_gate_log_source_py --> n_src_trading_live_log_reader_py["src/trading/live_log_reader.py"]
```

### src/simulator/holding_replay.py

Imported by 0. Imports 18. Run by 1.

```mermaid
flowchart LR
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"]
    n_python__m_src_simulator_holding_replay["python -m src.simulator.holding_replay"] -->|runs| n_src_simulator_holding_replay_py
    n_src_simulator_holding_replay_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_simulator_holding_replay_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_holding_replay_py --> n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_simulator_holding_replay_py --> n_src_simulator_gate_log_source_py["src/simulator/gate_log_source.py"]
    n_src_simulator_holding_replay_py --> n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"]
    n_src_simulator_holding_replay_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_indicators_bb_proximity_py["src/trading/indicators/bb_proximity.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_scrumming_target_ramp_py["src/trading/scrumming/target_ramp.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_stone_tablets_storage_py["src/trading/stone_tablets/storage.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_trade_calculator_py["src/trading/trade_calculator.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_vote_floor_py["src/trading/vote_floor.py"]
```

### src/simulator/live_code.py

Imported by 3. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_live_code_py["src/simulator/live_code.py"]
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_live_code_py
    n_src_simulator_validation_py["src/simulator/validation.py"] --> n_src_simulator_live_code_py
    n_tools_spec_common_py["tools/spec_common.py"] --> n_src_simulator_live_code_py
    n_src_simulator_live_code_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_simulator_live_code_py --> n_src_simulator_ytd_snapshot_py["src/simulator/ytd_snapshot.py"]
```

### src/simulator/live_pause.py

Imported by 2. Imports 1.

```mermaid
flowchart LR
    n_src_simulator_live_pause_py["src/simulator/live_pause.py"]
    n_src_gui_main_tabs_simulator_tab_py["src/gui/main_tabs/simulator_tab.py"] --> n_src_simulator_live_pause_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_live_pause_py
    n_src_simulator_live_pause_py --> n_src_simulator_sim_options_py["src/simulator/sim_options.py"]
```

### src/simulator/market_rules_reader.py

Imported by 3. Imports 3.

```mermaid
flowchart LR
    n_src_simulator_market_rules_reader_py["src/simulator/market_rules_reader.py"]
    n_src_simulator_clone_venue_py["src/simulator/clone/venue.py"] --> n_src_simulator_market_rules_reader_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_market_rules_reader_py
    n_src_simulator_user_back_test_py["src/simulator/user_back_test.py"] --> n_src_simulator_market_rules_reader_py
    n_src_simulator_market_rules_reader_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_market_rules_reader_py --> n_src_simulator_clone_exchange_base_py["src/simulator/clone/exchange/base.py"]
    n_src_simulator_market_rules_reader_py --> n_src_simulator_clone_exchange_market_rules_store_py["src/simulator/clone/exchange/market_rules_store.py"]
```

### src/simulator/parity_report.py

Imported by 4. Imports 9.

```mermaid
flowchart LR
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"]
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_parity_report_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_parity_report_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_simulator_parity_report_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_parity_report_py
    n_src_simulator_parity_report_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_parity_report_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_parity_report_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_parity_report_py --> n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_simulator_parity_report_py --> n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"]
    n_src_simulator_parity_report_py --> n_src_simulator_portfolios_py["src/simulator/portfolios.py"]
    n_src_simulator_parity_report_py --> n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_simulator_parity_report_py --> n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"]
    n_src_simulator_parity_report_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
```

### src/simulator/portfolio_battery.py

Imported by 7. Imports 15.

```mermaid
flowchart LR
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_simulator_portfolio_battery_py
    n_src_gui_simulator_sim_exchange_choice_py["src/gui/simulator/sim_exchange_choice.py"] --> n_src_simulator_portfolio_battery_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_portfolio_battery_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_portfolio_battery_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator_portfolio_battery_py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_simulator_portfolio_battery_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_portfolio_battery_py
    n_src_simulator_portfolio_battery_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_simulator_portfolio_battery_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_simulator_portfolio_battery_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_portfolio_battery_py --> n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_simulator_portfolio_battery_py --> n_src_simulator_parity_report_py["src/simulator/parity_report.py"]
    n_src_simulator_portfolio_battery_py --> n_src_simulator_portfolios_py["src/simulator/portfolios.py"]
    n_src_simulator_portfolio_battery_py --> n_src_simulator_read_only_connector_py["src/simulator/read_only_connector.py"]
    n_src_simulator_portfolio_battery_py --> n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_simulator_portfolio_battery_py --> n_src_simulator_sim_options_py["src/simulator/sim_options.py"]
    n_src_simulator_portfolio_battery_py --> n_src_simulator_tablet_retrieval_py["src/simulator/tablet_retrieval.py"]
    n_src_simulator_portfolio_battery_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_simulator_portfolio_battery_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_simulator_portfolio_battery_py --> n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"]
    n_src_simulator_portfolio_battery_py --> n_src_trading_stone_tablets_ra_fetcher_py["src/trading/stone_tablets/ra_fetcher.py"]
    n_src_simulator_portfolio_battery_py --> n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"]
```

### src/simulator/portfolios.py

Imported by 10. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_portfolios_py["src/simulator/portfolios.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_simulator_portfolios_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_portfolios_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_portfolios_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator_portfolios_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_simulator_portfolios_py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_simulator_portfolios_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_portfolios_py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_simulator_portfolios_py
    n_src_trading_ata_asset_maps_py["src/trading/ata_asset_maps.py"] --> n_src_simulator_portfolios_py
    n_unreached_trading_stone_tablets_ra_import_py["unreached/trading/stone_tablets/ra_import.py"] --> n_src_simulator_portfolios_py
    n_src_simulator_portfolios_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_simulator_portfolios_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/simulator/price_paths.py

Imported by 4. Imports 0.

```mermaid
flowchart LR
    n_src_simulator_price_paths_py["src/simulator/price_paths.py"]
    n_src_gui_simulator_sim_price_paths_choice_py["src/gui/simulator/sim_price_paths_choice.py"] --> n_src_simulator_price_paths_py
    n_src_simulator_back_test_configurations_py["src/simulator/back_test_configurations.py"] --> n_src_simulator_price_paths_py
    n_src_simulator_sim_options_py["src/simulator/sim_options.py"] --> n_src_simulator_price_paths_py
    n_src_simulator_user_back_test_py["src/simulator/user_back_test.py"] --> n_src_simulator_price_paths_py
```

### src/simulator/read_only_connector.py

Imported by 4. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_read_only_connector_py["src/simulator/read_only_connector.py"]
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_read_only_connector_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_read_only_connector_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_read_only_connector_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_read_only_connector_py
    n_src_simulator_read_only_connector_py --> n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"]
    n_src_simulator_read_only_connector_py --> n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"]
```

### src/simulator/rezero_misses.py

Imported by 3. Imports 14.

```mermaid
flowchart LR
    n_src_simulator_rezero_misses_py["src/simulator/rezero_misses.py"]
    n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"] --> n_src_simulator_rezero_misses_py
    n_src_simulator_directed_back_test_py["src/simulator/directed_back_test.py"] --> n_src_simulator_rezero_misses_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_rezero_misses_py
    n_src_simulator_rezero_misses_py --> n_src_simulator_clone_trading_gate_vocabulary_py["src/simulator/clone/trading/gate_vocabulary.py"]
    n_src_simulator_rezero_misses_py --> n_src_simulator_clone_trading_indicators_bb_proximity_py["src/simulator/clone/trading/indicators/bb_proximity.py"]
    n_src_simulator_rezero_misses_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
    n_src_simulator_rezero_misses_py --> n_src_simulator_clone_trading_market_cycles_py["src/simulator/clone/trading/market_cycles.py"]
    n_src_simulator_rezero_misses_py --> n_src_simulator_clone_trading_otd_math_py["src/simulator/clone/trading/otd_math.py"]
    n_src_simulator_rezero_misses_py --> n_src_simulator_clone_trading_scrumming_sizing_py["src/simulator/clone/trading/scrumming/sizing.py"]
    n_src_simulator_rezero_misses_py --> n_src_simulator_clone_trading_scrumming_snapshots_py["src/simulator/clone/trading/scrumming/snapshots.py"]
    n_src_simulator_rezero_misses_py --> n_src_simulator_clone_trading_stone_tablets_registry_py["src/simulator/clone/trading/stone_tablets/registry.py"]
    n_src_simulator_rezero_misses_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
    n_src_simulator_rezero_misses_py --> n_src_simulator_clone_venue_py["src/simulator/clone/venue.py"]
    n_src_simulator_rezero_misses_py --> n_src_simulator_directed_back_test_py["src/simulator/directed_back_test.py"]
    n_src_simulator_rezero_misses_py --> n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_simulator_rezero_misses_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_simulator_rezero_misses_py --> n_src_simulator_ytd_trade_source_py["src/simulator/ytd_trade_source.py"]
```

### src/simulator/run_feed.py

Imported by 5. Imports 1.

```mermaid
flowchart LR
    n_src_simulator_run_feed_py["src/simulator/run_feed.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_simulator_run_feed_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_run_feed_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_run_feed_py
    n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"] --> n_src_simulator_run_feed_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_run_feed_py
    n_src_simulator_run_feed_py --> n_src_simulator_clone_core_emit_contracts_py["src/simulator/clone/core/emit_contracts.py"]
```

### src/simulator/run_process.py

Imported by 8. Imports 28.

```mermaid
flowchart LR
    n_src_simulator_run_process_py["src/simulator/run_process.py"]
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_run_process_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_run_process_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_simulator_run_process_py
    n_src_simulator_back_test_configurations_py["src/simulator/back_test_configurations.py"] --> n_src_simulator_run_process_py
    n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"] --> n_src_simulator_run_process_py
    n_src_simulator_directed_back_test_py["src/simulator/directed_back_test.py"] --> n_src_simulator_run_process_py
    n_src_simulator_frozen_run_hook_py["src/simulator/frozen_run_hook.py"] --> n_src_simulator_run_process_py
    n_src_simulator_user_back_test_py["src/simulator/user_back_test.py"] --> n_src_simulator_run_process_py
    n_src_simulator_run_process_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_simulator_run_process_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_run_process_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_run_process_py --> n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"]
    n_src_simulator_run_process_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_run_process_py --> n_src_simulator_clone_core_log_paths_py["src/simulator/clone/core/log_paths.py"]
    n_src_simulator_run_process_py --> n_src_simulator_clone_exchange_base_py["src/simulator/clone/exchange/base.py"]
    n_src_simulator_run_process_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_run_process_py --> n_src_simulator_clone_trading_container_restore_py["src/simulator/clone/trading/container/restore.py"]
    n_src_simulator_run_process_py --> n_src_simulator_clone_trading_stone_tablets_storage_py["src/simulator/clone/trading/stone_tablets/storage.py"]
    n_src_simulator_run_process_py --> n_src_simulator_clone_venue_py["src/simulator/clone/venue.py"]
    n_src_simulator_run_process_py --> n_src_simulator_directed_back_test_py["src/simulator/directed_back_test.py"]
    n_src_simulator_run_process_py --> n_src_simulator_live_code_py["src/simulator/live_code.py"]
    n_src_simulator_run_process_py --> n_src_simulator_live_pause_py["src/simulator/live_pause.py"]
    n_src_simulator_run_process_py --> n_src_simulator_market_rules_reader_py["src/simulator/market_rules_reader.py"]
    n_src_simulator_run_process_py --> n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"]
    n_src_simulator_run_process_py --> n_src_simulator_read_only_connector_py["src/simulator/read_only_connector.py"]
    n_src_simulator_run_process_py --> n_src_simulator_rezero_misses_py["src/simulator/rezero_misses.py"]
    n_src_simulator_run_process_py --> n_src_simulator_run_feed_py["src/simulator/run_feed.py"]
    n_src_simulator_run_process_py --> n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_simulator_run_process_py --> n_src_simulator_tablet_check_py["src/simulator/tablet_check.py"]
    n_src_simulator_run_process_py --> n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"]
    n_src_simulator_run_process_py --> n_src_simulator_user_back_test_py["src/simulator/user_back_test.py"]
    n_src_simulator_run_process_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_simulator_run_process_py --> n_src_simulator_ytd_snapshot_py["src/simulator/ytd_snapshot.py"]
    n_src_simulator_run_process_py --> n_src_simulator_ytd_trade_source_py["src/simulator/ytd_trade_source.py"]
    n_src_simulator_run_process_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_simulator_run_process_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
```

### src/simulator/sim_api_log.py

Imported by 3. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_sim_api_log_py["src/simulator/sim_api_log.py"]
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_sim_api_log_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_sim_api_log_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator_sim_api_log_py
    n_src_simulator_sim_api_log_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_simulator_sim_api_log_py --> n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"]
```

### src/simulator/sim_bot_manager.py

Imported by 2. Imports 3.

```mermaid
flowchart LR
    n_src_simulator_sim_bot_manager_py["src/simulator/sim_bot_manager.py"]
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_sim_bot_manager_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_sim_bot_manager_py
    n_src_simulator_sim_bot_manager_py --> n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_simulator_sim_bot_manager_py --> n_src_trading_coin_holder_py["src/trading/coin_holder.py"]
    n_src_simulator_sim_bot_manager_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
```

### src/simulator/sim_bot_view.py

Imported by 3. Imports 6.

```mermaid
flowchart LR
    n_src_simulator_sim_bot_view_py["src/simulator/sim_bot_view.py"]
    n_src_gui_simulator_sim_bot_detail_py["src/gui/simulator/sim_bot_detail.py"] --> n_src_simulator_sim_bot_view_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_sim_bot_view_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_sim_bot_view_py
    n_src_simulator_sim_bot_view_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_sim_bot_view_py --> n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_simulator_sim_bot_view_py --> n_src_simulator_sim_wire_py["src/simulator/sim_wire.py"]
    n_src_simulator_sim_bot_view_py --> n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"]
    n_src_simulator_sim_bot_view_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_simulator_sim_bot_view_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/simulator/sim_bus.py

Imported by 11. Imports 16.

```mermaid
flowchart LR
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_sim_bus_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_sim_bus_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator_sim_bus_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_simulator_sim_bus_py
    n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"] --> n_src_simulator_sim_bus_py
    n_src_simulator_directed_back_test_py["src/simulator/directed_back_test.py"] --> n_src_simulator_sim_bus_py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_simulator_sim_bus_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_sim_bus_py
    n_src_simulator_rezero_misses_py["src/simulator/rezero_misses.py"] --> n_src_simulator_sim_bus_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_sim_bus_py
    n_src_simulator_user_back_test_py["src/simulator/user_back_test.py"] --> n_src_simulator_sim_bus_py
    n_src_simulator_sim_bus_py --> n_src_core_emit_contracts_py["src/core/emit_contracts.py"]
    n_src_simulator_sim_bus_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_simulator_sim_bus_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_simulator_sim_bus_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_sim_bus_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_sim_bus_py --> n_src_simulator_clone_core_emit_contracts_py["src/simulator/clone/core/emit_contracts.py"]
    n_src_simulator_sim_bus_py --> n_src_simulator_clone_core_event_bus_py["src/simulator/clone/core/event_bus.py"]
    n_src_simulator_sim_bus_py --> n_src_simulator_clone_core_log_paths_py["src/simulator/clone/core/log_paths.py"]
    n_src_simulator_sim_bus_py --> n_src_simulator_clone_core_logging_engine_py["src/simulator/clone/core/logging_engine.py"]
    n_src_simulator_sim_bus_py --> n_src_simulator_clone_core_signal_contract_py["src/simulator/clone/core/signal_contract.py"]
    n_src_simulator_sim_bus_py --> n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_simulator_sim_bus_py --> n_src_simulator_portfolios_py["src/simulator/portfolios.py"]
    n_src_simulator_sim_bus_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_simulator_sim_bus_py --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_simulator_sim_bus_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_simulator_sim_bus_py --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
```

### src/simulator/sim_options.py

Imported by 10. Imports 4.

```mermaid
flowchart LR
    n_src_simulator_sim_options_py["src/simulator/sim_options.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_simulator_sim_options_py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_simulator_sim_options_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_simulator_sim_options_py
    n_src_gui_simulator_sim_bot_wizard_surface_py["src/gui/simulator/sim_bot_wizard_surface.py"] --> n_src_simulator_sim_options_py
    n_src_gui_simulator_sim_price_paths_choice_py["src/gui/simulator/sim_price_paths_choice.py"] --> n_src_simulator_sim_options_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_simulator_sim_options_py
    n_src_simulator_back_test_configurations_py["src/simulator/back_test_configurations.py"] --> n_src_simulator_sim_options_py
    n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"] --> n_src_simulator_sim_options_py
    n_src_simulator_live_pause_py["src/simulator/live_pause.py"] --> n_src_simulator_sim_options_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_sim_options_py
    n_src_simulator_sim_options_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_sim_options_py --> n_src_simulator_clone_core_settings_py["src/simulator/clone/core/settings.py"]
    n_src_simulator_sim_options_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
    n_src_simulator_sim_options_py --> n_src_simulator_price_paths_py["src/simulator/price_paths.py"]
```

### src/simulator/sim_wire.py

Imported by 3. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_sim_wire_py["src/simulator/sim_wire.py"]
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator_sim_wire_py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_simulator_sim_wire_py
    n_src_simulator_sim_bot_view_py["src/simulator/sim_bot_view.py"] --> n_src_simulator_sim_wire_py
    n_src_simulator_sim_wire_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_simulator_sim_wire_py --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
```

### src/simulator/tablet_check.py

Imported by 5. Imports 9.

```mermaid
flowchart LR
    n_src_simulator_tablet_check_py["src/simulator/tablet_check.py"]
    n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"] --> n_src_simulator_tablet_check_py
    n_src_simulator_configuration_pair_py["src/simulator/configuration_pair.py"] --> n_src_simulator_tablet_check_py
    n_src_simulator_directed_back_test_py["src/simulator/directed_back_test.py"] --> n_src_simulator_tablet_check_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_tablet_check_py
    n_src_simulator_user_back_test_py["src/simulator/user_back_test.py"] --> n_src_simulator_tablet_check_py
    n_src_simulator_tablet_check_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_tablet_check_py --> n_src_simulator_clone_core_safe_url_py["src/simulator/clone/core/safe_url.py"]
    n_src_simulator_tablet_check_py --> n_src_simulator_clone_exchange_ccxt_connector_py["src/simulator/clone/exchange/ccxt_connector.py"]
    n_src_simulator_tablet_check_py --> n_src_simulator_clone_exchange_market_inspector_fetcher_py["src/simulator/clone/exchange/market_inspector_fetcher.py"]
    n_src_simulator_tablet_check_py --> n_src_simulator_clone_exchange_timeframes_py["src/simulator/clone/exchange/timeframes.py"]
    n_src_simulator_tablet_check_py --> n_src_simulator_clone_trading_stone_tablets_catch_up_py["src/simulator/clone/trading/stone_tablets/catch_up.py"]
    n_src_simulator_tablet_check_py --> n_src_simulator_clone_trading_stone_tablets_fetcher_py["src/simulator/clone/trading/stone_tablets/fetcher.py"]
    n_src_simulator_tablet_check_py --> n_src_simulator_clone_trading_stone_tablets_registry_py["src/simulator/clone/trading/stone_tablets/registry.py"]
    n_src_simulator_tablet_check_py --> n_src_simulator_clone_trading_stone_tablets_storage_py["src/simulator/clone/trading/stone_tablets/storage.py"]
```

### src/simulator/tablet_retrieval.py

Imported by 3. Imports 4.

```mermaid
flowchart LR
    n_src_simulator_tablet_retrieval_py["src/simulator/tablet_retrieval.py"]
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_tablet_retrieval_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_tablet_retrieval_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_tablet_retrieval_py
    n_src_simulator_tablet_retrieval_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_tablet_retrieval_py --> n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"]
    n_src_simulator_tablet_retrieval_py --> n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"]
    n_src_simulator_tablet_retrieval_py --> n_src_trading_stone_tablets_storage_py["src/trading/stone_tablets/storage.py"]
```

### src/simulator/tablet_source.py

Imported by 17. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_simulator_tablet_source_py
    n_src_gui_simulator_sim_bot_detail_py["src/gui/simulator/sim_bot_detail.py"] --> n_src_simulator_tablet_source_py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_simulator_tablet_source_py
    n_src_gui_simulator_sim_positions_held_tab_py["src/gui/simulator/sim_positions_held_tab.py"] --> n_src_simulator_tablet_source_py
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] --> n_src_simulator_tablet_source_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_tablet_source_py
    n_src_gui_simulator_sim_settings_tab_py["src/gui/simulator/sim_settings_tab.py"] --> n_src_simulator_tablet_source_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_tablet_source_py
    n_src_gui_simulator_tab_py["src/gui/simulator_tab.py"] --> n_src_simulator_tablet_source_py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_simulator_tablet_source_py
    n_src_simulator_gate_log_source_py["src/simulator/gate_log_source.py"] --> n_src_simulator_tablet_source_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_simulator_tablet_source_py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_simulator_tablet_source_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_tablet_source_py
    n_src_simulator_sim_api_log_py["src/simulator/sim_api_log.py"] --> n_src_simulator_tablet_source_py
    n_src_simulator_sim_bot_view_py["src/simulator/sim_bot_view.py"] --> n_src_simulator_tablet_source_py
    n_unreached_gui_react_simulator_tab_py["unreached/gui/react_simulator_tab.py"] --> n_src_simulator_tablet_source_py
    n_src_simulator_tablet_source_py --> n_src_trading_stone_tablets_ra_paths_py["src/trading/stone_tablets/ra_paths.py"]
    n_src_simulator_tablet_source_py --> n_src_trading_stone_tablets_storage_py["src/trading/stone_tablets/storage.py"]
```

### src/simulator/user_back_test.py

Imported by 4. Imports 17.

```mermaid
flowchart LR
    n_src_simulator_user_back_test_py["src/simulator/user_back_test.py"]
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_user_back_test_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_user_back_test_py
    n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"] --> n_src_simulator_user_back_test_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_user_back_test_py
    n_src_simulator_user_back_test_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_user_back_test_py --> n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"]
    n_src_simulator_user_back_test_py --> n_src_simulator_clone_core_event_bus_py["src/simulator/clone/core/event_bus.py"]
    n_src_simulator_user_back_test_py --> n_src_simulator_clone_trading_bot_container_py["src/simulator/clone/trading/bot_container.py"]
    n_src_simulator_user_back_test_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_user_back_test_py --> n_src_simulator_clone_trading_stone_tablets_catch_up_py["src/simulator/clone/trading/stone_tablets/catch_up.py"]
    n_src_simulator_user_back_test_py --> n_src_simulator_clone_trading_stone_tablets_registry_py["src/simulator/clone/trading/stone_tablets/registry.py"]
    n_src_simulator_user_back_test_py --> n_src_simulator_clone_trading_stone_tablets_storage_py["src/simulator/clone/trading/stone_tablets/storage.py"]
    n_src_simulator_user_back_test_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
    n_src_simulator_user_back_test_py --> n_src_simulator_clone_venue_py["src/simulator/clone/venue.py"]
    n_src_simulator_user_back_test_py --> n_src_simulator_configuration_pair_py["src/simulator/configuration_pair.py"]
    n_src_simulator_user_back_test_py --> n_src_simulator_market_rules_reader_py["src/simulator/market_rules_reader.py"]
    n_src_simulator_user_back_test_py --> n_src_simulator_price_paths_py["src/simulator/price_paths.py"]
    n_src_simulator_user_back_test_py --> n_src_simulator_run_process_py["src/simulator/run_process.py"]
    n_src_simulator_user_back_test_py --> n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_simulator_user_back_test_py --> n_src_simulator_tablet_check_py["src/simulator/tablet_check.py"]
    n_src_simulator_user_back_test_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
```

### src/simulator/validation.py

Imported by 18. Imports 7.

```mermaid
flowchart LR
    n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_simulator_validation_py
    n_src_gui_simulator_sim_proposal_choice_py["src/gui/simulator/sim_proposal_choice.py"] --> n_src_simulator_validation_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_validation_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_validation_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator_validation_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_simulator_validation_py
    n_src_simulator_back_test_configurations_py["src/simulator/back_test_configurations.py"] --> n_src_simulator_validation_py
    n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"] --> n_src_simulator_validation_py
    n_src_simulator_directed_back_test_py["src/simulator/directed_back_test.py"] --> n_src_simulator_validation_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_simulator_validation_py
    n_src_simulator_live_code_py["src/simulator/live_code.py"] --> n_src_simulator_validation_py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_simulator_validation_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_validation_py
    n_src_simulator_rezero_misses_py["src/simulator/rezero_misses.py"] --> n_src_simulator_validation_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_validation_py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_simulator_validation_py
    n_src_simulator_user_back_test_py["src/simulator/user_back_test.py"] --> n_src_simulator_validation_py
    n_src_simulator_ytd_snapshot_py["src/simulator/ytd_snapshot.py"] --> n_src_simulator_validation_py
    n_src_simulator_validation_py --> n_src_simulator_clone_core_log_paths_py["src/simulator/clone/core/log_paths.py"]
    n_src_simulator_validation_py --> n_src_simulator_clone_exchange_history_store_py["src/simulator/clone/exchange/history_store.py"]
    n_src_simulator_validation_py --> n_src_simulator_clone_trading_gate_vocabulary_py["src/simulator/clone/trading/gate_vocabulary.py"]
    n_src_simulator_validation_py --> n_src_simulator_clone_trading_stone_tablets_registry_py["src/simulator/clone/trading/stone_tablets/registry.py"]
    n_src_simulator_validation_py --> n_src_simulator_live_code_py["src/simulator/live_code.py"]
    n_src_simulator_validation_py --> n_src_simulator_ytd_snapshot_py["src/simulator/ytd_snapshot.py"]
    n_src_simulator_validation_py --> n_src_simulator_ytd_trade_source_py["src/simulator/ytd_trade_source.py"]
```

### src/simulator/ytd_snapshot.py

Imported by 6. Imports 10.

```mermaid
flowchart LR
    n_src_simulator_ytd_snapshot_py["src/simulator/ytd_snapshot.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_simulator_ytd_snapshot_py
    n_src_simulator_bot_workers_py["src/simulator/bot_workers.py"] --> n_src_simulator_ytd_snapshot_py
    n_src_simulator_clone_venue_py["src/simulator/clone/venue.py"] --> n_src_simulator_ytd_snapshot_py
    n_src_simulator_live_code_py["src/simulator/live_code.py"] --> n_src_simulator_ytd_snapshot_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_ytd_snapshot_py
    n_src_simulator_validation_py["src/simulator/validation.py"] --> n_src_simulator_ytd_snapshot_py
    n_src_simulator_ytd_snapshot_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_ytd_snapshot_py --> n_src_simulator_clone_core_io_utils_py["src/simulator/clone/core/io_utils.py"]
    n_src_simulator_ytd_snapshot_py --> n_src_simulator_clone_core_log_paths_py["src/simulator/clone/core/log_paths.py"]
    n_src_simulator_ytd_snapshot_py --> n_src_simulator_clone_core_logging_engine_py["src/simulator/clone/core/logging_engine.py"]
    n_src_simulator_ytd_snapshot_py --> n_src_simulator_clone_core_trading_variables_py["src/simulator/clone/core/trading_variables.py"]
    n_src_simulator_ytd_snapshot_py --> n_src_simulator_clone_exchange_history_store_py["src/simulator/clone/exchange/history_store.py"]
    n_src_simulator_ytd_snapshot_py --> n_src_simulator_clone_exchange_market_rules_store_py["src/simulator/clone/exchange/market_rules_store.py"]
    n_src_simulator_ytd_snapshot_py --> n_src_simulator_clone_trading_container_fleet_changes_py["src/simulator/clone/trading/container/fleet_changes.py"]
    n_src_simulator_ytd_snapshot_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_simulator_ytd_snapshot_py --> n_src_simulator_ytd_trade_source_py["src/simulator/ytd_trade_source.py"]
```

### src/simulator/ytd_trade_source.py

Imported by 10. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_ytd_trade_source_py["src/simulator/ytd_trade_source.py"]
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_ytd_trade_source_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_ytd_trade_source_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator_ytd_trade_source_py
    n_src_simulator_clone_venue_py["src/simulator/clone/venue.py"] --> n_src_simulator_ytd_trade_source_py
    n_src_simulator_directed_back_test_py["src/simulator/directed_back_test.py"] --> n_src_simulator_ytd_trade_source_py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_simulator_ytd_trade_source_py
    n_src_simulator_rezero_misses_py["src/simulator/rezero_misses.py"] --> n_src_simulator_ytd_trade_source_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_simulator_ytd_trade_source_py
    n_src_simulator_validation_py["src/simulator/validation.py"] --> n_src_simulator_ytd_trade_source_py
    n_src_simulator_ytd_snapshot_py["src/simulator/ytd_snapshot.py"] --> n_src_simulator_ytd_trade_source_py
    n_src_simulator_ytd_trade_source_py --> n_src_simulator_clone_core_log_paths_py["src/simulator/clone/core/log_paths.py"]
    n_src_simulator_ytd_trade_source_py --> n_src_simulator_clone_exchange_history_store_py["src/simulator/clone/exchange/history_store.py"]
```
