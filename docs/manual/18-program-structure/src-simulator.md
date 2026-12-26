# Structure Map of src/simulator

Reference. One chart for each of the 20 Python modules in `src/simulator/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/simulator/__init__.py

Imported by 19. Imports 0.

```mermaid
flowchart LR
    n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_simulator___init___py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_simulator___init___py
    n_src_gui_simulator_sim_bot_detail_py["src/gui/simulator/sim_bot_detail.py"] --> n_src_simulator___init___py
    n_src_gui_simulator_sim_bot_wizard_surface_py["src/gui/simulator/sim_bot_wizard_surface.py"] --> n_src_simulator___init___py
    n_src_gui_simulator_sim_exchange_choice_py["src/gui/simulator/sim_exchange_choice.py"] --> n_src_simulator___init___py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_simulator___init___py
    n_src_gui_simulator_sim_positions_held_tab_py["src/gui/simulator/sim_positions_held_tab.py"] --> n_src_simulator___init___py
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] --> n_src_simulator___init___py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator___init___py
    n_src_gui_simulator_sim_settings_tab_py["src/gui/simulator/sim_settings_tab.py"] --> n_src_simulator___init___py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator___init___py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator___init___py
    n_src_gui_simulator_tab_py["src/gui/simulator_tab.py"] --> n_src_simulator___init___py
    n_src_paper_paper_bot_view_py["src/paper/paper_bot_view.py"] --> n_src_simulator___init___py
    n_src_paper_paper_log_py["src/paper/paper_log.py"] --> n_src_simulator___init___py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_simulator___init___py
    n_src_trading_ata_asset_maps_py["src/trading/ata_asset_maps.py"] --> n_src_simulator___init___py
    n_unreached_gui_react_simulator_tab_py["unreached/gui/react_simulator_tab.py"] --> n_src_simulator___init___py
    n_unreached_trading_stone_tablets_ra_import_py["unreached/trading/stone_tablets/ra_import.py"] --> n_src_simulator___init___py
```

### src/simulator/back_test.py

Imported by 15. Imports 35.

```mermaid
flowchart LR
    n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_simulator_back_test_py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_simulator_back_test_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_back_test_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_back_test_py
    n_src_paper_paper_bot_view_py["src/paper/paper_bot_view.py"] --> n_src_simulator_back_test_py
    n_src_paper_paper_log_py["src/paper/paper_log.py"] --> n_src_simulator_back_test_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_simulator_back_test_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_simulator_back_test_py
    n_src_simulator_live_run_py["src/simulator/live_run.py"] --> n_src_simulator_back_test_py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_simulator_back_test_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_back_test_py
    n_src_simulator_sim_bot_view_py["src/simulator/sim_bot_view.py"] --> n_src_simulator_back_test_py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_simulator_back_test_py
    n_src_simulator_tablet_retrieval_py["src/simulator/tablet_retrieval.py"] --> n_src_simulator_back_test_py
    n_src_simulator_validation_py["src/simulator/validation.py"] --> n_src_simulator_back_test_py
    n_src_simulator_back_test_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_simulator_back_test_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_simulator_back_test_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_simulator_back_test_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_simulator_back_test_py --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_simulator_back_test_py --> n_src_exchange_position_health_py["src/exchange/position_health.py"]
    n_src_simulator_back_test_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_simulator_back_test_py --> n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_simulator_back_test_py --> n_src_simulator_live_run_py["src/simulator/live_run.py"]
    n_src_simulator_back_test_py --> n_src_simulator_parity_report_py["src/simulator/parity_report.py"]
    n_src_simulator_back_test_py --> n_src_simulator_portfolios_py["src/simulator/portfolios.py"]
    n_src_simulator_back_test_py --> n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_simulator_back_test_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_simulator_back_test_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_simulator_back_test_py --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_simulator_back_test_py --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_simulator_back_test_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_simulator_back_test_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_simulator_back_test_py --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_simulator_back_test_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_simulator_back_test_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_simulator_back_test_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
    n_src_simulator_back_test_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_simulator_back_test_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_simulator_back_test_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_simulator_back_test_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_simulator_back_test_py --> n_src_trading_stack_math_py["src/trading/stack_math.py"]
    n_src_simulator_back_test_py --> n_src_trading_stone_tablets___init___py["src/trading/stone_tablets/__init__.py"]
    n_src_simulator_back_test_py --> n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"]
    n_src_simulator_back_test_py --> n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"]
    n_src_simulator_back_test_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_simulator_back_test_py --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
    n_src_simulator_back_test_py --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_simulator_back_test_py --> n_src_trading_vote_floor_py["src/trading/vote_floor.py"]
    n_src_simulator_back_test_py --> n_src_trading_zone_phase_py["src/trading/zone_phase.py"]
```

### src/simulator/fleet_source.py

Imported by 14. Imports 20.

```mermaid
flowchart LR
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_simulator_fleet_source_py
    n_src_gui_simulator_sim_bot_wizard_surface_py["src/gui/simulator/sim_bot_wizard_surface.py"] --> n_src_simulator_fleet_source_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_fleet_source_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_fleet_source_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_live_run_py["src/simulator/live_run.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_sim_bot_manager_py["src/simulator/sim_bot_manager.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_sim_bot_view_py["src/simulator/sim_bot_view.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_validation_py["src/simulator/validation.py"] --> n_src_simulator_fleet_source_py
    n_src_simulator_fleet_source_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_simulator_fleet_source_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_simulator_fleet_source_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_simulator_fleet_source_py --> n_src_core_state_manager_py["src/core/state_manager.py"]
    n_src_simulator_fleet_source_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_simulator_fleet_source_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_simulator_fleet_source_py --> n_src_exchange_ytd_trade_store_py["src/exchange/ytd_trade_store.py"]
    n_src_simulator_fleet_source_py --> n_src_simulator_sim_wire_py["src/simulator/sim_wire.py"]
    n_src_simulator_fleet_source_py --> n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"]
    n_src_simulator_fleet_source_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_scrumming_target_ramp_py["src/trading/scrumming/target_ramp.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_target_bands_py["src/trading/target_bands.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
    n_src_simulator_fleet_source_py --> n_src_trading_wallet_reservations_py["src/trading/wallet_reservations.py"]
```

### src/simulator/gate_log_source.py

Imported by 4. Imports 5.

```mermaid
flowchart LR
    n_src_simulator_gate_log_source_py["src/simulator/gate_log_source.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_simulator_gate_log_source_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_gate_log_source_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_gate_log_source_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_simulator_gate_log_source_py
    n_src_simulator_gate_log_source_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_simulator_gate_log_source_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_simulator_gate_log_source_py --> n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"]
    n_src_simulator_gate_log_source_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_simulator_gate_log_source_py --> n_src_trading_live_log_reader_py["src/trading/live_log_reader.py"]
```

### src/simulator/holding_replay.py

Imported by 1. Imports 23. Run by 1.

```mermaid
flowchart LR
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"]
    n_python__m_src_simulator_holding_replay["python -m src.simulator.holding_replay"] -->|runs| n_src_simulator_holding_replay_py
    n_src_simulator_validation_py["src/simulator/validation.py"] --> n_src_simulator_holding_replay_py
    n_src_simulator_holding_replay_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_simulator_holding_replay_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_simulator_holding_replay_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_holding_replay_py --> n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_simulator_holding_replay_py --> n_src_simulator_gate_log_source_py["src/simulator/gate_log_source.py"]
    n_src_simulator_holding_replay_py --> n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"]
    n_src_simulator_holding_replay_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_simulator_holding_replay_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_indicators_bb_proximity_py["src/trading/indicators/bb_proximity.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_scrumming_target_ramp_py["src/trading/scrumming/target_ramp.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_stone_tablets___init___py["src/trading/stone_tablets/__init__.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_stone_tablets_storage_py["src/trading/stone_tablets/storage.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_trade_calculator_py["src/trading/trade_calculator.py"]
    n_src_simulator_holding_replay_py --> n_src_trading_vote_floor_py["src/trading/vote_floor.py"]
```

### src/simulator/live_run.py

Imported by 1. Imports 30.

```mermaid
flowchart LR
    n_src_simulator_live_run_py["src/simulator/live_run.py"]
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_simulator_live_run_py
    n_src_simulator_live_run_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_simulator_live_run_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_simulator_live_run_py --> n_src_core_logging_engine_py["src/core/logging_engine.py"]
    n_src_simulator_live_run_py --> n_src_core_notifications_py["src/core/notifications.py"]
    n_src_simulator_live_run_py --> n_src_core_sim_run_py["src/core/sim_run.py"]
    n_src_simulator_live_run_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_simulator_live_run_py --> n_src_exchange_api_access_py["src/exchange/api_access.py"]
    n_src_simulator_live_run_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_simulator_live_run_py --> n_src_exchange_fleet_clock_py["src/exchange/fleet_clock.py"]
    n_src_simulator_live_run_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_simulator_live_run_py --> n_src_exchange_idempotency_py["src/exchange/idempotency.py"]
    n_src_simulator_live_run_py --> n_src_exchange_market_pairs_scout_py["src/exchange/market_pairs_scout.py"]
    n_src_simulator_live_run_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_live_run_py --> n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_simulator_live_run_py --> n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_simulator_live_run_py --> n_src_simulator_tablet_venue_py["src/simulator/tablet_venue.py"]
    n_src_simulator_live_run_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_simulator_live_run_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_simulator_live_run_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_simulator_live_run_py --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_simulator_live_run_py --> n_src_trading_capital_reservation_py["src/trading/capital_reservation.py"]
    n_src_simulator_live_run_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_simulator_live_run_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_simulator_live_run_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_simulator_live_run_py --> n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"]
    n_src_simulator_live_run_py --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
    n_src_simulator_live_run_py --> n_src_trading_stone_tablets___init___py["src/trading/stone_tablets/__init__.py"]
    n_src_simulator_live_run_py --> n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"]
    n_src_simulator_live_run_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_simulator_live_run_py --> n_src_trading_wallet_reservations_py["src/trading/wallet_reservations.py"]
```

### src/simulator/parity_report.py

Imported by 5. Imports 10.

```mermaid
flowchart LR
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"]
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_parity_report_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_parity_report_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_simulator_parity_report_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_parity_report_py
    n_src_simulator_validation_py["src/simulator/validation.py"] --> n_src_simulator_parity_report_py
    n_src_simulator_parity_report_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_parity_report_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_simulator_parity_report_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_simulator_parity_report_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_parity_report_py --> n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_simulator_parity_report_py --> n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"]
    n_src_simulator_parity_report_py --> n_src_simulator_portfolios_py["src/simulator/portfolios.py"]
    n_src_simulator_parity_report_py --> n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_simulator_parity_report_py --> n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"]
    n_src_simulator_parity_report_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
```

### src/simulator/portfolio_battery.py

Imported by 6. Imports 19.

```mermaid
flowchart LR
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_simulator_portfolio_battery_py
    n_src_gui_simulator_sim_exchange_choice_py["src/gui/simulator/sim_exchange_choice.py"] --> n_src_simulator_portfolio_battery_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_portfolio_battery_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_portfolio_battery_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator_portfolio_battery_py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_simulator_portfolio_battery_py
    n_src_simulator_portfolio_battery_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_simulator_portfolio_battery_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_simulator_portfolio_battery_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_simulator_portfolio_battery_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_simulator_portfolio_battery_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_portfolio_battery_py --> n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_simulator_portfolio_battery_py --> n_src_simulator_parity_report_py["src/simulator/parity_report.py"]
    n_src_simulator_portfolio_battery_py --> n_src_simulator_portfolios_py["src/simulator/portfolios.py"]
    n_src_simulator_portfolio_battery_py --> n_src_simulator_read_only_connector_py["src/simulator/read_only_connector.py"]
    n_src_simulator_portfolio_battery_py --> n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_simulator_portfolio_battery_py --> n_src_simulator_tablet_retrieval_py["src/simulator/tablet_retrieval.py"]
    n_src_simulator_portfolio_battery_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_simulator_portfolio_battery_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_simulator_portfolio_battery_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_simulator_portfolio_battery_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_simulator_portfolio_battery_py --> n_src_trading_stone_tablets___init___py["src/trading/stone_tablets/__init__.py"]
    n_src_simulator_portfolio_battery_py --> n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"]
    n_src_simulator_portfolio_battery_py --> n_src_trading_stone_tablets_ra_fetcher_py["src/trading/stone_tablets/ra_fetcher.py"]
    n_src_simulator_portfolio_battery_py --> n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"]
```

### src/simulator/portfolios.py

Imported by 10. Imports 5.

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
    n_src_simulator_portfolios_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_simulator_portfolios_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_simulator_portfolios_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_simulator_portfolios_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_simulator_portfolios_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/simulator/read_only_connector.py

Imported by 3. Imports 4.

```mermaid
flowchart LR
    n_src_simulator_read_only_connector_py["src/simulator/read_only_connector.py"]
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_read_only_connector_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_read_only_connector_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_read_only_connector_py
    n_src_simulator_read_only_connector_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_simulator_read_only_connector_py --> n_src_trading_stone_tablets___init___py["src/trading/stone_tablets/__init__.py"]
    n_src_simulator_read_only_connector_py --> n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"]
    n_src_simulator_read_only_connector_py --> n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"]
```

### src/simulator/sim_api_log.py

Imported by 3. Imports 3.

```mermaid
flowchart LR
    n_src_simulator_sim_api_log_py["src/simulator/sim_api_log.py"]
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_sim_api_log_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_sim_api_log_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator_sim_api_log_py
    n_src_simulator_sim_api_log_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_simulator_sim_api_log_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_simulator_sim_api_log_py --> n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"]
```

### src/simulator/sim_bot_manager.py

Imported by 2. Imports 4.

```mermaid
flowchart LR
    n_src_simulator_sim_bot_manager_py["src/simulator/sim_bot_manager.py"]
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_sim_bot_manager_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_sim_bot_manager_py
    n_src_simulator_sim_bot_manager_py --> n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_simulator_sim_bot_manager_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_simulator_sim_bot_manager_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_simulator_sim_bot_manager_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
```

### src/simulator/sim_bot_view.py

Imported by 3. Imports 9.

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
    n_src_simulator_sim_bot_view_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_simulator_sim_bot_view_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_simulator_sim_bot_view_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_simulator_sim_bot_view_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_simulator_sim_bot_view_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/simulator/sim_bus.py

Imported by 8. Imports 15.

```mermaid
flowchart LR
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_sim_bus_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_sim_bus_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator_sim_bus_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_simulator_sim_bus_py
    n_src_simulator_live_run_py["src/simulator/live_run.py"] --> n_src_simulator_sim_bus_py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_simulator_sim_bus_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_sim_bus_py
    n_src_simulator_validation_py["src/simulator/validation.py"] --> n_src_simulator_sim_bus_py
    n_src_simulator_sim_bus_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_simulator_sim_bus_py --> n_src_core_emit_contracts_py["src/core/emit_contracts.py"]
    n_src_simulator_sim_bus_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_simulator_sim_bus_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_simulator_sim_bus_py --> n_src_core_logging_engine_py["src/core/logging_engine.py"]
    n_src_simulator_sim_bus_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_simulator_sim_bus_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_sim_bus_py --> n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_simulator_sim_bus_py --> n_src_simulator_portfolios_py["src/simulator/portfolios.py"]
    n_src_simulator_sim_bus_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_simulator_sim_bus_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_simulator_sim_bus_py --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_simulator_sim_bus_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_simulator_sim_bus_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_simulator_sim_bus_py --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
```

### src/simulator/sim_wire.py

Imported by 2. Imports 4.

```mermaid
flowchart LR
    n_src_simulator_sim_wire_py["src/simulator/sim_wire.py"]
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_simulator_sim_wire_py
    n_src_simulator_sim_bot_view_py["src/simulator/sim_bot_view.py"] --> n_src_simulator_sim_wire_py
    n_src_simulator_sim_wire_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_simulator_sim_wire_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_simulator_sim_wire_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_simulator_sim_wire_py --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
```

### src/simulator/tablet_retrieval.py

Imported by 3. Imports 6.

```mermaid
flowchart LR
    n_src_simulator_tablet_retrieval_py["src/simulator/tablet_retrieval.py"]
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_tablet_retrieval_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_tablet_retrieval_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_tablet_retrieval_py
    n_src_simulator_tablet_retrieval_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_tablet_retrieval_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_simulator_tablet_retrieval_py --> n_src_trading_stone_tablets___init___py["src/trading/stone_tablets/__init__.py"]
    n_src_simulator_tablet_retrieval_py --> n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"]
    n_src_simulator_tablet_retrieval_py --> n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"]
    n_src_simulator_tablet_retrieval_py --> n_src_trading_stone_tablets_storage_py["src/trading/stone_tablets/storage.py"]
```

### src/simulator/tablet_source.py

Imported by 17. Imports 4.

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
    n_src_simulator_sim_api_log_py["src/simulator/sim_api_log.py"] --> n_src_simulator_tablet_source_py
    n_src_simulator_sim_bot_view_py["src/simulator/sim_bot_view.py"] --> n_src_simulator_tablet_source_py
    n_src_simulator_ytd_trade_source_py["src/simulator/ytd_trade_source.py"] --> n_src_simulator_tablet_source_py
    n_unreached_gui_react_simulator_tab_py["unreached/gui/react_simulator_tab.py"] --> n_src_simulator_tablet_source_py
    n_src_simulator_tablet_source_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_simulator_tablet_source_py --> n_src_trading_stone_tablets___init___py["src/trading/stone_tablets/__init__.py"]
    n_src_simulator_tablet_source_py --> n_src_trading_stone_tablets_ra_paths_py["src/trading/stone_tablets/ra_paths.py"]
    n_src_simulator_tablet_source_py --> n_src_trading_stone_tablets_storage_py["src/trading/stone_tablets/storage.py"]
```

### src/simulator/tablet_venue.py

Imported by 1. Imports 11.

```mermaid
flowchart LR
    n_src_simulator_tablet_venue_py["src/simulator/tablet_venue.py"]
    n_src_simulator_live_run_py["src/simulator/live_run.py"] --> n_src_simulator_tablet_venue_py
    n_src_simulator_tablet_venue_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_simulator_tablet_venue_py --> n_src_core_price_age_py["src/core/price_age.py"]
    n_src_simulator_tablet_venue_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_simulator_tablet_venue_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_simulator_tablet_venue_py --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_simulator_tablet_venue_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_simulator_tablet_venue_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_simulator_tablet_venue_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_simulator_tablet_venue_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_simulator_tablet_venue_py --> n_src_trading_stone_tablets___init___py["src/trading/stone_tablets/__init__.py"]
    n_src_simulator_tablet_venue_py --> n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"]
```

### src/simulator/validation.py

Imported by 11. Imports 18.

```mermaid
flowchart LR
    n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_simulator_validation_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_validation_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_validation_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator_validation_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_simulator_validation_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_simulator_validation_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_simulator_validation_py
    n_src_simulator_live_run_py["src/simulator/live_run.py"] --> n_src_simulator_validation_py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_simulator_validation_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_simulator_validation_py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_simulator_validation_py
    n_src_simulator_validation_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_simulator_validation_py --> n_src_exchange_ytd_trade_store_py["src/exchange/ytd_trade_store.py"]
    n_src_simulator_validation_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_simulator_validation_py --> n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_simulator_validation_py --> n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"]
    n_src_simulator_validation_py --> n_src_simulator_parity_report_py["src/simulator/parity_report.py"]
    n_src_simulator_validation_py --> n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"]
    n_src_simulator_validation_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_simulator_validation_py --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_simulator_validation_py --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_simulator_validation_py --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
    n_src_simulator_validation_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_simulator_validation_py --> n_src_trading_indicators_bb_proximity_py["src/trading/indicators/bb_proximity.py"]
    n_src_simulator_validation_py --> n_src_trading_indicators_bollinger_py["src/trading/indicators/bollinger.py"]
    n_src_simulator_validation_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_simulator_validation_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_simulator_validation_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_simulator_validation_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/simulator/ytd_trade_source.py

Imported by 4. Imports 5.

```mermaid
flowchart LR
    n_src_simulator_ytd_trade_source_py["src/simulator/ytd_trade_source.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_simulator_ytd_trade_source_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_simulator_ytd_trade_source_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_simulator_ytd_trade_source_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_simulator_ytd_trade_source_py
    n_src_simulator_ytd_trade_source_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_simulator_ytd_trade_source_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_simulator_ytd_trade_source_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_simulator_ytd_trade_source_py --> n_src_exchange_ytd_trade_store_py["src/exchange/ytd_trade_store.py"]
    n_src_simulator_ytd_trade_source_py --> n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"]
```
