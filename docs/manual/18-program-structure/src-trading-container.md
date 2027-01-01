# Structure Map of src/trading/container

Reference. One chart for each of the 9 Python modules in `src/trading/container/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/trading/container/__init__.py

Imported by 80. Imports 3.

```mermaid
flowchart LR
    n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_quarantine_src_trading_bot_manager_start_all_py["quarantine/src/trading/bot_manager_start_all.py"] --> n_src_trading_container___init___py
    n_src_core_logging_engine_py["src/core/logging_engine.py"] --> n_src_trading_container___init___py
    n_src_exchange_api_access_py["src/exchange/api_access.py"] --> n_src_trading_container___init___py
    n_src_exchange_venue_totals_py["src/exchange/venue_totals.py"] --> n_src_trading_container___init___py
    n_src_gui_bar_gradient_py["src/gui/bar_gradient.py"] --> n_src_trading_container___init___py
    n_src_gui_boost_box_py["src/gui/boost_box.py"] --> n_src_trading_container___init___py
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_trading_container___init___py
    n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"] --> n_src_trading_container___init___py
    n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"] --> n_src_trading_container___init___py
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src_trading_container___init___py
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_trading_container___init___py
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"] --> n_src_trading_container___init___py
    n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"] --> n_src_trading_container___init___py
    n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"] --> n_src_trading_container___init___py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_trading_container___init___py
    n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"] --> n_src_trading_container___init___py
    n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"] --> n_src_trading_container___init___py
    n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"] --> n_src_trading_container___init___py
    n_src_gui_main_tabs_phantom_bots_tab_surface_py["src/gui/main_tabs/phantom_bots_tab_surface.py"] --> n_src_trading_container___init___py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_trading_container___init___py
    n_src_gui_main_tabs_simulator_tab_py["src/gui/main_tabs/simulator_tab.py"] --> n_src_trading_container___init___py
    n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"] --> n_src_trading_container___init___py
    n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"] --> n_src_trading_container___init___py
    n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"] --> n_src_trading_container___init___py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_container___init___py
    n_src_gui_paper_paper_bot_swarm_tab_py["src/gui/paper/paper_bot_swarm_tab.py"] --> n_src_trading_container___init___py
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src_trading_container___init___py
    n_src_gui_paper_paper_bot_wizard_surface_py["src/gui/paper/paper_bot_wizard_surface.py"] --> n_src_trading_container___init___py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_trading_container___init___py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_trading_container___init___py
    n_src_gui_paper_paper_settings_tab_py["src/gui/paper/paper_settings_tab.py"] --> n_src_trading_container___init___py
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"] --> n_src_trading_container___init___py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_trading_container___init___py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_trading_container___init___py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_trading_container___init___py
    n_src_gui_simulator_sim_bot_swarm_tab_py["src/gui/simulator/sim_bot_swarm_tab.py"] --> n_src_trading_container___init___py
    n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"] --> n_src_trading_container___init___py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_trading_container___init___py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_trading_container___init___py
    n_src_gui_simulator_sim_settings_tab_py["src/gui/simulator/sim_settings_tab.py"] --> n_src_trading_container___init___py
    n_src_gui_simulator_sim_stack_tranches_tab_py["src/gui/simulator/sim_stack_tranches_tab.py"] --> n_src_trading_container___init___py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_trading_container___init___py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_trading_container___init___py
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_trading_container___init___py
    n_src_paper_paper_bot_manager_py["src/paper/paper_bot_manager.py"] --> n_src_trading_container___init___py
    n_src_paper_paper_bot_view_py["src/paper/paper_bot_view.py"] --> n_src_trading_container___init___py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_trading_container___init___py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_container___init___py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_trading_container___init___py
    n_src_simulator_sim_bot_manager_py["src/simulator/sim_bot_manager.py"] --> n_src_trading_container___init___py
    n_src_simulator_sim_bot_view_py["src/simulator/sim_bot_view.py"] --> n_src_trading_container___init___py
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_container___init___py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_container___init___py
    n_src_trading_bot_presets_py["src/trading/bot_presets.py"] --> n_src_trading_container___init___py
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_container___init___py
    n_src_trading_gate_row_facts_py["src/trading/gate_row_facts.py"] --> n_src_trading_container___init___py
    n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"] --> n_src_trading_container___init___py
    n_src_trading_market_cycles_py["src/trading/market_cycles.py"] --> n_src_trading_container___init___py
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_trading_container___init___py
    n_src_trading_pnl_periods_py["src/trading/pnl_periods.py"] --> n_src_trading_container___init___py
    n_src_trading_scrumming_circuit_breakers_py["src/trading/scrumming/circuit_breakers.py"] --> n_src_trading_container___init___py
    n_src_trading_scrumming_distribution_py["src/trading/scrumming/distribution.py"] --> n_src_trading_container___init___py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_container___init___py
    n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"] --> n_src_trading_container___init___py
    n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"] --> n_src_trading_container___init___py
    n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"] --> n_src_trading_container___init___py
    n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"] --> n_src_trading_container___init___py
    n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"] --> n_src_trading_container___init___py
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_container___init___py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_container___init___py
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"] --> n_src_trading_container___init___py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_container___init___py
    n_src_trading_smart_wire_py["src/trading/smart_wire.py"] --> n_src_trading_container___init___py
    n_src_trading_trade_calculator_py["src/trading/trade_calculator.py"] --> n_src_trading_container___init___py
    n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"] --> n_src_trading_container___init___py
    n_src_trading_value_record_py["src/trading/value_record.py"] --> n_src_trading_container___init___py
    n_src_trading_vote_boost_py["src/trading/vote_boost.py"] --> n_src_trading_container___init___py
    n_src_trading_vote_floor_py["src/trading/vote_floor.py"] --> n_src_trading_container___init___py
    n_src_trading_zone_phase_py["src/trading/zone_phase.py"] --> n_src_trading_container___init___py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src_trading_container___init___py
    n_src_trading_container___init___py --> n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"]
    n_src_trading_container___init___py --> n_src_trading_container_registry_py["src/trading/container/registry.py"]
    n_src_trading_container___init___py --> n_src_trading_container_restore_py["src/trading/container/restore.py"]
```

### src/trading/container/aggregation.py

Imported by 7. Imports 17.

```mermaid
flowchart LR
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"]
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_trading_container_aggregation_py
    n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"] --> n_src_trading_container_aggregation_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_trading_container_aggregation_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_trading_container_aggregation_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_trading_container_aggregation_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_trading_container_aggregation_py
    n_src_trading_container___init___py["src/trading/container/__init__.py"] --> n_src_trading_container_aggregation_py
    n_src_trading_container_aggregation_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_container_aggregation_py --> n_src_exchange_currency_rate_monitor_py["src/exchange/currency_rate_monitor.py"]
    n_src_trading_container_aggregation_py --> n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"]
    n_src_trading_container_aggregation_py --> n_src_exchange_history_read_contract_py["src/exchange/history_read_contract.py"]
    n_src_trading_container_aggregation_py --> n_src_exchange_history_start_py["src/exchange/history_start.py"]
    n_src_trading_container_aggregation_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_trading_container_aggregation_py --> n_src_exchange_idempotency_py["src/exchange/idempotency.py"]
    n_src_trading_container_aggregation_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_container_aggregation_py --> n_src_trading_market_cycles_py["src/trading/market_cycles.py"]
    n_src_trading_container_aggregation_py --> n_src_trading_pnl_periods_py["src/trading/pnl_periods.py"]
    n_src_trading_container_aggregation_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_container_aggregation_py --> n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"]
    n_src_trading_container_aggregation_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_container_aggregation_py --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
    n_src_trading_container_aggregation_py --> n_src_trading_target_bands_py["src/trading/target_bands.py"]
    n_src_trading_container_aggregation_py --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
    n_src_trading_container_aggregation_py --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
```

### src/trading/container/config.py

Imported by 78. Imports 6.

```mermaid
flowchart LR
    n_src_trading_container_config_py["src/trading/container/config.py"]
    n_quarantine_src_trading_bot_manager_start_all_py["quarantine/src/trading/bot_manager_start_all.py"] --> n_src_trading_container_config_py
    n_src_core_logging_engine_py["src/core/logging_engine.py"] --> n_src_trading_container_config_py
    n_src_exchange_api_access_py["src/exchange/api_access.py"] --> n_src_trading_container_config_py
    n_src_exchange_venue_totals_py["src/exchange/venue_totals.py"] --> n_src_trading_container_config_py
    n_src_gui_bar_gradient_py["src/gui/bar_gradient.py"] --> n_src_trading_container_config_py
    n_src_gui_boost_box_py["src/gui/boost_box.py"] --> n_src_trading_container_config_py
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_trading_container_config_py
    n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"] --> n_src_trading_container_config_py
    n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"] --> n_src_trading_container_config_py
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src_trading_container_config_py
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_trading_container_config_py
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"] --> n_src_trading_container_config_py
    n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"] --> n_src_trading_container_config_py
    n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"] --> n_src_trading_container_config_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_trading_container_config_py
    n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"] --> n_src_trading_container_config_py
    n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"] --> n_src_trading_container_config_py
    n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"] --> n_src_trading_container_config_py
    n_src_gui_main_tabs_phantom_bots_tab_surface_py["src/gui/main_tabs/phantom_bots_tab_surface.py"] --> n_src_trading_container_config_py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_trading_container_config_py
    n_src_gui_main_tabs_simulator_tab_py["src/gui/main_tabs/simulator_tab.py"] --> n_src_trading_container_config_py
    n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"] --> n_src_trading_container_config_py
    n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"] --> n_src_trading_container_config_py
    n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"] --> n_src_trading_container_config_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_container_config_py
    n_src_gui_paper_paper_bot_swarm_tab_py["src/gui/paper/paper_bot_swarm_tab.py"] --> n_src_trading_container_config_py
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src_trading_container_config_py
    n_src_gui_paper_paper_bot_wizard_surface_py["src/gui/paper/paper_bot_wizard_surface.py"] --> n_src_trading_container_config_py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_trading_container_config_py
    n_src_gui_paper_paper_settings_tab_py["src/gui/paper/paper_settings_tab.py"] --> n_src_trading_container_config_py
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"] --> n_src_trading_container_config_py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_trading_container_config_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_trading_container_config_py
    n_src_gui_simulator_sim_bot_swarm_tab_py["src/gui/simulator/sim_bot_swarm_tab.py"] --> n_src_trading_container_config_py
    n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"] --> n_src_trading_container_config_py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_trading_container_config_py
    n_src_gui_simulator_sim_settings_tab_py["src/gui/simulator/sim_settings_tab.py"] --> n_src_trading_container_config_py
    n_src_gui_simulator_sim_stack_tranches_tab_py["src/gui/simulator/sim_stack_tranches_tab.py"] --> n_src_trading_container_config_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_trading_container_config_py
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_trading_container_config_py
    n_src_paper_paper_bot_manager_py["src/paper/paper_bot_manager.py"] --> n_src_trading_container_config_py
    n_src_paper_paper_bot_view_py["src/paper/paper_bot_view.py"] --> n_src_trading_container_config_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_trading_container_config_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_container_config_py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_trading_container_config_py
    n_src_simulator_sim_bot_manager_py["src/simulator/sim_bot_manager.py"] --> n_src_trading_container_config_py
    n_src_simulator_sim_bot_view_py["src/simulator/sim_bot_view.py"] --> n_src_trading_container_config_py
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_container_config_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_container_config_py
    n_src_trading_bot_presets_py["src/trading/bot_presets.py"] --> n_src_trading_container_config_py
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_container_config_py
    n_src_trading_container_fleet_changes_py["src/trading/container/fleet_changes.py"] --> n_src_trading_container_config_py
    n_src_trading_container_order_watch_py["src/trading/container/order_watch.py"] --> n_src_trading_container_config_py
    n_src_trading_container_registry_py["src/trading/container/registry.py"] --> n_src_trading_container_config_py
    n_src_trading_container_restore_py["src/trading/container/restore.py"] --> n_src_trading_container_config_py
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_container_config_py
    n_src_trading_market_cycles_py["src/trading/market_cycles.py"] --> n_src_trading_container_config_py
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_trading_container_config_py
    n_src_trading_pnl_periods_py["src/trading/pnl_periods.py"] --> n_src_trading_container_config_py
    n_src_trading_scrumming_circuit_breakers_py["src/trading/scrumming/circuit_breakers.py"] --> n_src_trading_container_config_py
    n_src_trading_scrumming_distribution_py["src/trading/scrumming/distribution.py"] --> n_src_trading_container_config_py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_container_config_py
    n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"] --> n_src_trading_container_config_py
    n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"] --> n_src_trading_container_config_py
    n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"] --> n_src_trading_container_config_py
    n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"] --> n_src_trading_container_config_py
    n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"] --> n_src_trading_container_config_py
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_container_config_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_container_config_py
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"] --> n_src_trading_container_config_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_container_config_py
    n_src_trading_smart_wire_py["src/trading/smart_wire.py"] --> n_src_trading_container_config_py
    n_src_trading_trade_calculator_py["src/trading/trade_calculator.py"] --> n_src_trading_container_config_py
    n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"] --> n_src_trading_container_config_py
    n_src_trading_value_record_py["src/trading/value_record.py"] --> n_src_trading_container_config_py
    n_src_trading_vote_boost_py["src/trading/vote_boost.py"] --> n_src_trading_container_config_py
    n_src_trading_vote_floor_py["src/trading/vote_floor.py"] --> n_src_trading_container_config_py
    n_src_trading_zone_phase_py["src/trading/zone_phase.py"] --> n_src_trading_container_config_py
    n_src_trading_container_config_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_container_config_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_trading_container_config_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_container_config_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_trading_container_config_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_trading_container_config_py --> n_src_trading_stack_math_py["src/trading/stack_math.py"]
```

### src/trading/container/fleet_changes.py

Imported by 2. Imports 5.

```mermaid
flowchart LR
    n_src_trading_container_fleet_changes_py["src/trading/container/fleet_changes.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_container_fleet_changes_py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src_trading_container_fleet_changes_py
    n_src_trading_container_fleet_changes_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_container_fleet_changes_py --> n_src_core_trading_variables_py["src/core/trading_variables.py"]
    n_src_trading_container_fleet_changes_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_container_fleet_changes_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_trading_container_fleet_changes_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
```

### src/trading/container/order_path.py

Imported by 6. Imports 1.

```mermaid
flowchart LR
    n_src_trading_container_order_path_py["src/trading/container/order_path.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_trading_container_order_path_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_container_order_path_py
    n_src_trading_gate_row_facts_py["src/trading/gate_row_facts.py"] --> n_src_trading_container_order_path_py
    n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"] --> n_src_trading_container_order_path_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_container_order_path_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_container_order_path_py
    n_src_trading_container_order_path_py --> n_src_trading_container_press_outcome_py["src/trading/container/press_outcome.py"]
```

### src/trading/container/order_watch.py

Imported by 5. Imports 4.

```mermaid
flowchart LR
    n_src_trading_container_order_watch_py["src/trading/container/order_watch.py"]
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_container_order_watch_py
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_container_order_watch_py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_container_order_watch_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_container_order_watch_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_container_order_watch_py
    n_src_trading_container_order_watch_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_container_order_watch_py --> n_src_core_price_age_py["src/core/price_age.py"]
    n_src_trading_container_order_watch_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_container_order_watch_py --> n_src_trading_container_press_outcome_py["src/trading/container/press_outcome.py"]
```

### src/trading/container/press_outcome.py

Imported by 9. Imports 0.

```mermaid
flowchart LR
    n_src_trading_container_press_outcome_py["src/trading/container/press_outcome.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_trading_container_press_outcome_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_container_press_outcome_py
    n_src_trading_container_order_path_py["src/trading/container/order_path.py"] --> n_src_trading_container_press_outcome_py
    n_src_trading_container_order_watch_py["src/trading/container/order_watch.py"] --> n_src_trading_container_press_outcome_py
    n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"] --> n_src_trading_container_press_outcome_py
    n_src_trading_scrumming_circuit_breakers_py["src/trading/scrumming/circuit_breakers.py"] --> n_src_trading_container_press_outcome_py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_container_press_outcome_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_container_press_outcome_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_container_press_outcome_py
```

### src/trading/container/registry.py

Imported by 1. Imports 8.

```mermaid
flowchart LR
    n_src_trading_container_registry_py["src/trading/container/registry.py"]
    n_src_trading_container___init___py["src/trading/container/__init__.py"] --> n_src_trading_container_registry_py
    n_src_trading_container_registry_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_container_registry_py --> n_src_exchange_market_pairs_scout_py["src/exchange/market_pairs_scout.py"]
    n_src_trading_container_registry_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_container_registry_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_container_registry_py --> n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"]
    n_src_trading_container_registry_py --> n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"]
    n_src_trading_container_registry_py --> n_src_trading_stack_math_py["src/trading/stack_math.py"]
    n_src_trading_container_registry_py --> n_src_trading_wallet_reservations_py["src/trading/wallet_reservations.py"]
```

### src/trading/container/restore.py

Imported by 2. Imports 9.

```mermaid
flowchart LR
    n_src_trading_container_restore_py["src/trading/container/restore.py"]
    n_src_trading_bot_presets_py["src/trading/bot_presets.py"] --> n_src_trading_container_restore_py
    n_src_trading_container___init___py["src/trading/container/__init__.py"] --> n_src_trading_container_restore_py
    n_src_trading_container_restore_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_container_restore_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_container_restore_py --> n_src_core_state_manager_py["src/core/state_manager.py"]
    n_src_trading_container_restore_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_trading_container_restore_py --> n_src_trading_capital_reservation_py["src/trading/capital_reservation.py"]
    n_src_trading_container_restore_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_container_restore_py --> n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"]
    n_src_trading_container_restore_py --> n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"]
    n_src_trading_container_restore_py --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
```
