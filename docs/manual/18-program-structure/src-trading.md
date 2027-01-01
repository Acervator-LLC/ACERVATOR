# Structure Map of src/trading

Reference. One chart for each of the 52 Python modules in `src/trading/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/trading/__init__.py

Imported by 135. Imports 0.

```mermaid
flowchart LR
    n_src_trading___init___py["src/trading/__init__.py"]
    n_dev_harness_harness_decision_diff_py["dev_harness/harness/decision_diff.py"] --> n_src_trading___init___py
    n_main_py["main.py"] --> n_src_trading___init___py
    n_quarantine_src_trading_bot_manager_start_all_py["quarantine/src/trading/bot_manager_start_all.py"] --> n_src_trading___init___py
    n_src_core_logging_engine_py["src/core/logging_engine.py"] --> n_src_trading___init___py
    n_src_core_notifications_py["src/core/notifications.py"] --> n_src_trading___init___py
    n_src_exchange_api_access_py["src/exchange/api_access.py"] --> n_src_trading___init___py
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_trading___init___py
    n_src_exchange_chart_data_py["src/exchange/chart_data.py"] --> n_src_trading___init___py
    n_src_exchange_data_pool_py["src/exchange/data_pool.py"] --> n_src_trading___init___py
    n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"] --> n_src_trading___init___py
    n_src_exchange_history_read_contract_py["src/exchange/history_read_contract.py"] --> n_src_trading___init___py
    n_src_exchange_market_inspector_fetcher_py["src/exchange/market_inspector_fetcher.py"] --> n_src_trading___init___py
    n_src_exchange_market_lists_py["src/exchange/market_lists.py"] --> n_src_trading___init___py
    n_src_exchange_price_minutes_py["src/exchange/price_minutes.py"] --> n_src_trading___init___py
    n_src_exchange_robinhood_connector_py["src/exchange/robinhood_connector.py"] --> n_src_trading___init___py
    n_src_exchange_venue_totals_py["src/exchange/venue_totals.py"] --> n_src_trading___init___py
    n_src_gui_bar_gradient_py["src/gui/bar_gradient.py"] --> n_src_trading___init___py
    n_src_gui_boost_box_py["src/gui/boost_box.py"] --> n_src_trading___init___py
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_trading___init___py
    n_src_gui_fleet_creation_py["src/gui/fleet_creation.py"] --> n_src_trading___init___py
    n_src_gui_history_qt_table_py["src/gui/history_qt_table.py"] --> n_src_trading___init___py
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src_trading___init___py
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_trading___init___py
    n_src_gui_live_settings_bot_swarm_tab_py["src/gui/live_settings/bot_swarm_tab.py"] --> n_src_trading___init___py
    n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"] --> n_src_trading___init___py
    n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"] --> n_src_trading___init___py
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_trading___init___py
    n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"] --> n_src_trading___init___py
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_bot_swarm_tab_surface_py["src/gui/main_tabs/bot_swarm_tab_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_class_filter_surface_py["src/gui/main_tabs/class_filter_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_fleet_menu_surface_py["src/gui/main_tabs/fleet_menu_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_launcher_surface_py["src/gui/main_tabs/launcher_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_market_inspector_tab_surface_py["src/gui/main_tabs/market_inspector_tab_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_market_inspector_topologies_surface_py["src/gui/main_tabs/market_inspector_topologies_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_phantom_bots_tab_surface_py["src/gui/main_tabs/phantom_bots_tab_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_quick_routing_surface_py["src/gui/main_tabs/quick_routing_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_simulator_tab_py["src/gui/main_tabs/simulator_tab.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_status_log_surface_py["src/gui/main_tabs/status_log_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_stock_main_window_surface_py["src/gui/main_tabs/stock_main_window_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_table_cells_surface_py["src/gui/main_tabs/table_cells_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"] --> n_src_trading___init___py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading___init___py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_trading___init___py
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src_trading___init___py
    n_src_gui_paper_paper_bot_swarm_tab_py["src/gui/paper/paper_bot_swarm_tab.py"] --> n_src_trading___init___py
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src_trading___init___py
    n_src_gui_paper_paper_bot_wizard_surface_py["src/gui/paper/paper_bot_wizard_surface.py"] --> n_src_trading___init___py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_trading___init___py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_trading___init___py
    n_src_gui_paper_paper_settings_tab_py["src/gui/paper/paper_settings_tab.py"] --> n_src_trading___init___py
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"] --> n_src_trading___init___py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_trading___init___py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_trading___init___py
    n_src_gui_react_market_inspector_tab_py["src/gui/react_market_inspector_tab.py"] --> n_src_trading___init___py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_trading___init___py
    n_src_gui_sign_in_view_py["src/gui/sign_in_view.py"] --> n_src_trading___init___py
    n_src_gui_simulator_sim_bot_swarm_tab_py["src/gui/simulator/sim_bot_swarm_tab.py"] --> n_src_trading___init___py
    n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"] --> n_src_trading___init___py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_trading___init___py
    n_src_gui_simulator_sim_indicator_panel_py["src/gui/simulator/sim_indicator_panel.py"] --> n_src_trading___init___py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_trading___init___py
    n_src_gui_simulator_sim_settings_tab_py["src/gui/simulator/sim_settings_tab.py"] --> n_src_trading___init___py
    n_src_gui_simulator_sim_stack_tranches_tab_py["src/gui/simulator/sim_stack_tranches_tab.py"] --> n_src_trading___init___py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_trading___init___py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_trading___init___py
    n_src_gui_table_cells_py["src/gui/table_cells.py"] --> n_src_trading___init___py
    n_src_gui_trade_calculator_dialog_py["src/gui/trade_calculator_dialog.py"] --> n_src_trading___init___py
    n_src_gui_visualizer_growth_stage_py["src/gui/visualizer/growth_stage.py"] --> n_src_trading___init___py
    n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"] --> n_src_trading___init___py
    n_src_gui_widgets_trade_charts_tab_py["src/gui/widgets/trade_charts_tab.py"] --> n_src_trading___init___py
    n_src_paper_fake_balance_py["src/paper/fake_balance.py"] --> n_src_trading___init___py
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_trading___init___py
    n_src_paper_paper_bot_manager_py["src/paper/paper_bot_manager.py"] --> n_src_trading___init___py
    n_src_paper_paper_bot_view_py["src/paper/paper_bot_view.py"] --> n_src_trading___init___py
    n_src_paper_paper_exchange_py["src/paper/paper_exchange.py"] --> n_src_trading___init___py
    n_src_paper_paper_log_py["src/paper/paper_log.py"] --> n_src_trading___init___py
    n_src_paper_paper_options_py["src/paper/paper_options.py"] --> n_src_trading___init___py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_trading___init___py
    n_src_paper_paper_wire_py["src/paper/paper_wire.py"] --> n_src_trading___init___py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading___init___py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_trading___init___py
    n_src_simulator_gate_log_source_py["src/simulator/gate_log_source.py"] --> n_src_trading___init___py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_trading___init___py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_trading___init___py
    n_src_simulator_portfolios_py["src/simulator/portfolios.py"] --> n_src_trading___init___py
    n_src_simulator_read_only_connector_py["src/simulator/read_only_connector.py"] --> n_src_trading___init___py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_trading___init___py
    n_src_simulator_sim_bot_manager_py["src/simulator/sim_bot_manager.py"] --> n_src_trading___init___py
    n_src_simulator_sim_bot_view_py["src/simulator/sim_bot_view.py"] --> n_src_trading___init___py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_trading___init___py
    n_src_simulator_sim_wire_py["src/simulator/sim_wire.py"] --> n_src_trading___init___py
    n_src_simulator_tablet_retrieval_py["src/simulator/tablet_retrieval.py"] --> n_src_trading___init___py
    n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"] --> n_src_trading___init___py
    n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"] --> n_src_trading___init___py
    n_src_stocks_etrade_connector_py["src/stocks/etrade_connector.py"] --> n_src_trading___init___py
    n_src_stocks_fidelity_connector_py["src/stocks/fidelity_connector.py"] --> n_src_trading___init___py
    n_src_stocks_ibkr_connector_py["src/stocks/ibkr_connector.py"] --> n_src_trading___init___py
    n_src_stocks_robinhood_broker_py["src/stocks/robinhood_broker.py"] --> n_src_trading___init___py
    n_src_stocks_schwab_connector_py["src/stocks/schwab_connector.py"] --> n_src_trading___init___py
    n_src_stocks_tastytrade_connector_py["src/stocks/tastytrade_connector.py"] --> n_src_trading___init___py
    n_src_stocks_webull_connector_py["src/stocks/webull_connector.py"] --> n_src_trading___init___py
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading___init___py
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_trading___init___py
    n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"] --> n_src_trading___init___py
    n_src_trading_ata_spm_send_py["src/trading/ata_spm_send.py"] --> n_src_trading___init___py
    n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"] --> n_src_trading___init___py
    n_src_trading_ata_venue_folders_py["src/trading/ata_venue_folders.py"] --> n_src_trading___init___py
    n_src_trading_container_restore_py["src/trading/container/restore.py"] --> n_src_trading___init___py
    n_src_trading_order_pairing_py["src/trading/order_pairing.py"] --> n_src_trading___init___py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading___init___py
    n_src_trading_ta_engine_py["src/trading/ta_engine.py"] --> n_src_trading___init___py
    n_src_trading_trade_calculator_py["src/trading/trade_calculator.py"] --> n_src_trading___init___py
    n_tests_conftest_py["tests/conftest.py"] --> n_src_trading___init___py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src_trading___init___py
    n_tools_scrumming_v3_sim_py["tools/scrumming_v3_sim.py"] --> n_src_trading___init___py
    n_unreached_gui_live_bot_window_py["unreached/gui/live_bot_window.py"] --> n_src_trading___init___py
    n_unreached_trading_indicators_spring_py["unreached/trading/indicators/spring.py"] --> n_src_trading___init___py
    n_unreached_trading_stone_tablets_ra_import_py["unreached/trading/stone_tablets/ra_import.py"] --> n_src_trading___init___py
```

### src/trading/ata_asset_maps.py

Imported by 5. Imports 22.

```mermaid
flowchart LR
    n_src_trading_ata_asset_maps_py["src/trading/ata_asset_maps.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_trading_ata_asset_maps_py
    n_src_gui_main_tabs_class_filter_surface_py["src/gui/main_tabs/class_filter_surface.py"] --> n_src_trading_ata_asset_maps_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_trading_ata_asset_maps_py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_trading_ata_asset_maps_py
    n_src_trading_logo_library_py["src/trading/logo_library.py"] --> n_src_trading_ata_asset_maps_py
    n_src_trading_ata_asset_maps_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_ata_asset_maps_py --> n_src_core_asset_logos_py["src/core/asset_logos.py"]
    n_src_trading_ata_asset_maps_py --> n_src_core_safe_url_py["src/core/safe_url.py"]
    n_src_trading_ata_asset_maps_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_trading_ata_asset_maps_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_ata_asset_maps_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_ata_asset_maps_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_trading_ata_asset_maps_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_trading_ata_asset_maps_py --> n_src_exchange_crypto_assets_py["src/exchange/crypto_assets.py"]
    n_src_trading_ata_asset_maps_py --> n_src_exchange_market_inspector_fetcher_py["src/exchange/market_inspector_fetcher.py"]
    n_src_trading_ata_asset_maps_py --> n_src_exchange_market_lists_py["src/exchange/market_lists.py"]
    n_src_trading_ata_asset_maps_py --> n_src_exchange_market_pairs_scout_py["src/exchange/market_pairs_scout.py"]
    n_src_trading_ata_asset_maps_py --> n_src_exchange_market_record_py["src/exchange/market_record.py"]
    n_src_trading_ata_asset_maps_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_trading_ata_asset_maps_py --> n_src_simulator_portfolios_py["src/simulator/portfolios.py"]
    n_src_trading_ata_asset_maps_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_trading_ata_asset_maps_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_trading_ata_asset_maps_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_trading_ata_asset_maps_py --> n_src_trading_stock_groups_py["src/trading/stock_groups.py"]
    n_src_trading_ata_asset_maps_py --> n_src_trading_stone_tablets___init___py["src/trading/stone_tablets/__init__.py"]
    n_src_trading_ata_asset_maps_py --> n_src_trading_stone_tablets_ra_fetcher_py["src/trading/stone_tablets/ra_fetcher.py"]
    n_src_trading_ata_asset_maps_py --> n_src_trading_topology_proposals_py["src/trading/topology_proposals.py"]
```

### src/trading/ata_gate_scan.py

Imported by 5. Imports 18.

```mermaid
flowchart LR
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"]
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_trading_ata_gate_scan_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_trading_ata_gate_scan_py
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_trading_ata_gate_scan_py
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_trading_ata_gate_scan_py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src_trading_ata_gate_scan_py
    n_src_trading_ata_gate_scan_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_ata_gate_scan_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_trading_ata_gate_scan_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_ata_gate_scan_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_ata_gate_scan_py --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_trading_ata_gate_scan_py --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
    n_src_trading_ata_gate_scan_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_trading_ata_gate_scan_py --> n_src_trading_indicators_bb_proximity_py["src/trading/indicators/bb_proximity.py"]
    n_src_trading_ata_gate_scan_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_trading_ata_gate_scan_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_trading_ata_gate_scan_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_trading_ata_gate_scan_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_ata_gate_scan_py --> n_src_trading_scrumming_circuit_breakers_py["src/trading/scrumming/circuit_breakers.py"]
    n_src_trading_ata_gate_scan_py --> n_src_trading_scrumming_target_ramp_py["src/trading/scrumming/target_ramp.py"]
    n_src_trading_ata_gate_scan_py --> n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"]
    n_src_trading_ata_gate_scan_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_ata_gate_scan_py --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_trading_ata_gate_scan_py --> n_src_trading_vote_floor_py["src/trading/vote_floor.py"]
```

### src/trading/ata_post_paths.py

Imported by 5. Imports 0.

```mermaid
flowchart LR
    n_src_trading_ata_post_paths_py["src/trading/ata_post_paths.py"]
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_trading_ata_post_paths_py
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_trading_ata_post_paths_py
    n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"] --> n_src_trading_ata_post_paths_py
    n_src_trading_ata_venue_folders_py["src/trading/ata_venue_folders.py"] --> n_src_trading_ata_post_paths_py
    n_tests_conftest_py["tests/conftest.py"] --> n_src_trading_ata_post_paths_py
```

### src/trading/ata_spm.py

Imported by 21. Imports 17.

```mermaid
flowchart LR
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_trading_ata_spm_py
    n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"] --> n_src_trading_ata_spm_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_trading_ata_spm_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_trading_ata_spm_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_ata_spm_py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_trading_ata_spm_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_trading_ata_spm_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_trading_ata_spm_py
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_trading_ata_spm_py
    n_src_stocks_ibkr_connector_py["src/stocks/ibkr_connector.py"] --> n_src_trading_ata_spm_py
    n_src_stocks_schwab_connector_py["src/stocks/schwab_connector.py"] --> n_src_trading_ata_spm_py
    n_src_stocks_tastytrade_connector_py["src/stocks/tastytrade_connector.py"] --> n_src_trading_ata_spm_py
    n_src_stocks_webull_connector_py["src/stocks/webull_connector.py"] --> n_src_trading_ata_spm_py
    n_src_trading_ata_asset_maps_py["src/trading/ata_asset_maps.py"] --> n_src_trading_ata_spm_py
    n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"] --> n_src_trading_ata_spm_py
    n_src_trading_ata_spm_send_py["src/trading/ata_spm_send.py"] --> n_src_trading_ata_spm_py
    n_src_trading_ata_venue_folders_py["src/trading/ata_venue_folders.py"] --> n_src_trading_ata_spm_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_ata_spm_py
    n_src_trading_bot_presets_py["src/trading/bot_presets.py"] --> n_src_trading_ata_spm_py
    n_src_trading_logo_library_py["src/trading/logo_library.py"] --> n_src_trading_ata_spm_py
    n_src_trading_pnl_periods_py["src/trading/pnl_periods.py"] --> n_src_trading_ata_spm_py
    n_src_trading_ata_spm_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_ata_spm_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_ata_spm_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_trading_ata_spm_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_trading_ata_spm_py --> n_src_gui_native_chart_py["src/gui/native_chart.py"]
    n_src_trading_ata_spm_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_trading_ata_spm_py --> n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"]
    n_src_trading_ata_spm_py --> n_src_trading_ata_post_paths_py["src/trading/ata_post_paths.py"]
    n_src_trading_ata_spm_py --> n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"]
    n_src_trading_ata_spm_py --> n_src_trading_ata_venue_folders_py["src/trading/ata_venue_folders.py"]
    n_src_trading_ata_spm_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_trading_ata_spm_py --> n_src_trading_indicators_bollinger_py["src/trading/indicators/bollinger.py"]
    n_src_trading_ata_spm_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_trading_ata_spm_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_trading_ata_spm_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_ata_spm_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_ata_spm_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/trading/ata_spm_push.py

Imported by 7. Imports 6.

```mermaid
flowchart LR
    n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"]
    n_src_exchange_market_lists_py["src/exchange/market_lists.py"] --> n_src_trading_ata_spm_push_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_trading_ata_spm_push_py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_trading_ata_spm_push_py
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_trading_ata_spm_push_py
    n_src_trading_ata_spm_send_py["src/trading/ata_spm_send.py"] --> n_src_trading_ata_spm_push_py
    n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"] --> n_src_trading_ata_spm_push_py
    n_src_trading_ata_venue_folders_py["src/trading/ata_venue_folders.py"] --> n_src_trading_ata_spm_push_py
    n_src_trading_ata_spm_push_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_ata_spm_push_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_ata_spm_push_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_trading_ata_spm_push_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_trading_ata_spm_push_py --> n_src_trading_ata_post_paths_py["src/trading/ata_post_paths.py"]
    n_src_trading_ata_spm_push_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
```

### src/trading/ata_spm_send.py

Imported by 3. Imports 10.

```mermaid
flowchart LR
    n_src_trading_ata_spm_send_py["src/trading/ata_spm_send.py"]
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_trading_ata_spm_send_py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_trading_ata_spm_send_py
    n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"] --> n_src_trading_ata_spm_send_py
    n_src_trading_ata_spm_send_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_ata_spm_send_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_ata_spm_send_py --> n_src_core_safe_url_py["src/core/safe_url.py"]
    n_src_trading_ata_spm_send_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_trading_ata_spm_send_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_ata_spm_send_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_ata_spm_send_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_trading_ata_spm_send_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_trading_ata_spm_send_py --> n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"]
    n_src_trading_ata_spm_send_py --> n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"]
```

### src/trading/ata_spm_signin.py

Imported by 10. Imports 8.

```mermaid
flowchart LR
    n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"]
    n_src_exchange_api_access_py["src/exchange/api_access.py"] --> n_src_trading_ata_spm_signin_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_trading_ata_spm_signin_py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_trading_ata_spm_signin_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_ata_spm_signin_py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_trading_ata_spm_signin_py
    n_src_gui_react_market_inspector_tab_py["src/gui/react_market_inspector_tab.py"] --> n_src_trading_ata_spm_signin_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_trading_ata_spm_signin_py
    n_src_gui_sign_in_view_py["src/gui/sign_in_view.py"] --> n_src_trading_ata_spm_signin_py
    n_src_stocks_robinhood_broker_py["src/stocks/robinhood_broker.py"] --> n_src_trading_ata_spm_signin_py
    n_src_trading_ata_spm_send_py["src/trading/ata_spm_send.py"] --> n_src_trading_ata_spm_signin_py
    n_src_trading_ata_spm_signin_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_ata_spm_signin_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_ata_spm_signin_py --> n_src_core_safe_url_py["src/core/safe_url.py"]
    n_src_trading_ata_spm_signin_py --> n_src_stocks___init___py["src/stocks/__init__.py"]
    n_src_trading_ata_spm_signin_py --> n_src_stocks_robinhood_broker_py["src/stocks/robinhood_broker.py"]
    n_src_trading_ata_spm_signin_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_trading_ata_spm_signin_py --> n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"]
    n_src_trading_ata_spm_signin_py --> n_src_trading_ata_spm_send_py["src/trading/ata_spm_send.py"]
```

### src/trading/ata_venue_folders.py

Imported by 1. Imports 9.

```mermaid
flowchart LR
    n_src_trading_ata_venue_folders_py["src/trading/ata_venue_folders.py"]
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_trading_ata_venue_folders_py
    n_src_trading_ata_venue_folders_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_ata_venue_folders_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_ata_venue_folders_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_trading_ata_venue_folders_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_trading_ata_venue_folders_py --> n_src_gui_native_chart_py["src/gui/native_chart.py"]
    n_src_trading_ata_venue_folders_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_trading_ata_venue_folders_py --> n_src_trading_ata_post_paths_py["src/trading/ata_post_paths.py"]
    n_src_trading_ata_venue_folders_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_trading_ata_venue_folders_py --> n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"]
```

### src/trading/band_touch.py

Imported by 12. Imports 7.

```mermaid
flowchart LR
    n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_exchange_chart_data_py["src/exchange/chart_data.py"] --> n_src_trading_band_touch_py
    n_src_exchange_market_inspector_fetcher_py["src/exchange/market_inspector_fetcher.py"] --> n_src_trading_band_touch_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_band_touch_py
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src_trading_band_touch_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_trading_band_touch_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_band_touch_py
    n_src_trading_candle_feed_py["src/trading/candle_feed.py"] --> n_src_trading_band_touch_py
    n_src_trading_gate_chain_py["src/trading/gate_chain.py"] --> n_src_trading_band_touch_py
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_trading_band_touch_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_band_touch_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_band_touch_py
    n_src_trading_vote_boost_py["src/trading/vote_boost.py"] --> n_src_trading_band_touch_py
    n_src_trading_band_touch_py --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_trading_band_touch_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_trading_band_touch_py --> n_src_trading_indicators_bb_proximity_py["src/trading/indicators/bb_proximity.py"]
    n_src_trading_band_touch_py --> n_src_trading_indicators_bollinger_py["src/trading/indicators/bollinger.py"]
    n_src_trading_band_touch_py --> n_src_trading_indicators_helpers_py["src/trading/indicators/helpers.py"]
    n_src_trading_band_touch_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_trading_band_touch_py --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
```

### src/trading/bot_container.py

Imported by 27. Imports 39.

```mermaid
flowchart LR
    n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_main_py["main.py"] --> n_src_trading_bot_container_py
    n_quarantine_src_trading_bot_manager_start_all_py["quarantine/src/trading/bot_manager_start_all.py"] --> n_src_trading_bot_container_py
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_trading_bot_container_py
    n_src_gui_live_settings_bot_swarm_tab_py["src/gui/live_settings/bot_swarm_tab.py"] --> n_src_trading_bot_container_py
    n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"] --> n_src_trading_bot_container_py
    n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"] --> n_src_trading_bot_container_py
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_trading_bot_container_py
    n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"] --> n_src_trading_bot_container_py
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src_trading_bot_container_py
    n_src_gui_main_tabs_bot_swarm_tab_surface_py["src/gui/main_tabs/bot_swarm_tab_surface.py"] --> n_src_trading_bot_container_py
    n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"] --> n_src_trading_bot_container_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_bot_container_py
    n_src_trading_candle_feed_py["src/trading/candle_feed.py"] --> n_src_trading_bot_container_py
    n_src_trading_container_registry_py["src/trading/container/registry.py"] --> n_src_trading_bot_container_py
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_bot_container_py
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_trading_bot_container_py
    n_src_trading_scrumming_circuit_breakers_py["src/trading/scrumming/circuit_breakers.py"] --> n_src_trading_bot_container_py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_bot_container_py
    n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"] --> n_src_trading_bot_container_py
    n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"] --> n_src_trading_bot_container_py
    n_src_trading_scrumming_restart_restore_py["src/trading/scrumming/restart_restore.py"] --> n_src_trading_bot_container_py
    n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"] --> n_src_trading_bot_container_py
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_bot_container_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_bot_container_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_bot_container_py
    n_src_trading_ta_signal_provider_py["src/trading/ta_signal_provider.py"] --> n_src_trading_bot_container_py
    n_unreached_gui_live_bot_window_py["unreached/gui/live_bot_window.py"] --> n_src_trading_bot_container_py
    n_src_trading_bot_container_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_bot_container_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_bot_container_py --> n_src_core_emit_contracts_py["src/core/emit_contracts.py"]
    n_src_trading_bot_container_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_trading_bot_container_py --> n_src_core_notifications_py["src/core/notifications.py"]
    n_src_trading_bot_container_py --> n_src_core_price_age_py["src/core/price_age.py"]
    n_src_trading_bot_container_py --> n_src_core_trading_variables_py["src/core/trading_variables.py"]
    n_src_trading_bot_container_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_bot_container_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_bot_container_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_trading_bot_container_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_trading_bot_container_py --> n_src_exchange_fleet_clock_py["src/exchange/fleet_clock.py"]
    n_src_trading_bot_container_py --> n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"]
    n_src_trading_bot_container_py --> n_src_exchange_history_start_py["src/exchange/history_start.py"]
    n_src_trading_bot_container_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_trading_bot_container_py --> n_src_exchange_idempotency_py["src/exchange/idempotency.py"]
    n_src_trading_bot_container_py --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_trading_bot_container_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_trading_bot_container_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_trading_bot_container_py --> n_src_trading_bot_variants_py["src/trading/bot_variants.py"]
    n_src_trading_bot_container_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_bot_container_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_bot_container_py --> n_src_trading_container_fleet_changes_py["src/trading/container/fleet_changes.py"]
    n_src_trading_bot_container_py --> n_src_trading_container_order_path_py["src/trading/container/order_path.py"]
    n_src_trading_bot_container_py --> n_src_trading_container_order_watch_py["src/trading/container/order_watch.py"]
    n_src_trading_bot_container_py --> n_src_trading_container_press_outcome_py["src/trading/container/press_outcome.py"]
    n_src_trading_bot_container_py --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
    n_src_trading_bot_container_py --> n_src_trading_live_monitor_py["src/trading/live_monitor.py"]
    n_src_trading_bot_container_py --> n_src_trading_market_cycles_py["src/trading/market_cycles.py"]
    n_src_trading_bot_container_py --> n_src_trading_pnl_periods_py["src/trading/pnl_periods.py"]
    n_src_trading_bot_container_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_bot_container_py --> n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"]
    n_src_trading_bot_container_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_bot_container_py --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
    n_src_trading_bot_container_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_bot_container_py --> n_src_trading_target_bands_py["src/trading/target_bands.py"]
    n_src_trading_bot_container_py --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_trading_bot_container_py --> n_src_trading_wallet_reservations_py["src/trading/wallet_reservations.py"]
    n_src_trading_bot_container_py --> n_src_trading_zone_phase_py["src/trading/zone_phase.py"]
```

### src/trading/bot_presets.py

Imported by 4. Imports 16.

```mermaid
flowchart LR
    n_src_trading_bot_presets_py["src/trading/bot_presets.py"]
    n_src_gui_fleet_creation_py["src/gui/fleet_creation.py"] --> n_src_trading_bot_presets_py
    n_src_gui_main_tabs_fleet_menu_surface_py["src/gui/main_tabs/fleet_menu_surface.py"] --> n_src_trading_bot_presets_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_trading_bot_presets_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_trading_bot_presets_py
    n_src_trading_bot_presets_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_bot_presets_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_trading_bot_presets_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_trading_bot_presets_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_trading_bot_presets_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_bot_presets_py --> n_src_exchange_api_access_py["src/exchange/api_access.py"]
    n_src_trading_bot_presets_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_trading_bot_presets_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_trading_bot_presets_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_trading_bot_presets_py --> n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"]
    n_src_trading_bot_presets_py --> n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"]
    n_src_trading_bot_presets_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_trading_bot_presets_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_bot_presets_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_bot_presets_py --> n_src_trading_container_restore_py["src/trading/container/restore.py"]
    n_src_trading_bot_presets_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/trading/bot_variants.py

Imported by 11. Imports 2.

```mermaid
flowchart LR
    n_src_trading_bot_variants_py["src/trading/bot_variants.py"]
    n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"] --> n_src_trading_bot_variants_py
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"] --> n_src_trading_bot_variants_py
    n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"] --> n_src_trading_bot_variants_py
    n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"] --> n_src_trading_bot_variants_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_trading_bot_variants_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_bot_variants_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_bot_variants_py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_bot_variants_py
    n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"] --> n_src_trading_bot_variants_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_bot_variants_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_bot_variants_py
    n_src_trading_bot_variants_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_bot_variants_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/trading/buy_safety.py

Imported by 2. Imports 2.

```mermaid
flowchart LR
    n_src_trading_buy_safety_py["src/trading/buy_safety.py"]
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_buy_safety_py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_buy_safety_py
    n_src_trading_buy_safety_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_buy_safety_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
```

### src/trading/candle_feed.py

Imported by 14. Imports 10.

```mermaid
flowchart LR
    n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_exchange_data_pool_py["src/exchange/data_pool.py"] --> n_src_trading_candle_feed_py
    n_src_exchange_price_minutes_py["src/exchange/price_minutes.py"] --> n_src_trading_candle_feed_py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_trading_candle_feed_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_candle_feed_py
    n_src_paper_paper_exchange_py["src/paper/paper_exchange.py"] --> n_src_trading_candle_feed_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_trading_candle_feed_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_candle_feed_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_trading_candle_feed_py
    n_src_trading_band_touch_py["src/trading/band_touch.py"] --> n_src_trading_candle_feed_py
    n_src_trading_market_cycles_py["src/trading/market_cycles.py"] --> n_src_trading_candle_feed_py
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_trading_candle_feed_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_candle_feed_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_candle_feed_py
    n_src_trading_ta_signal_provider_py["src/trading/ta_signal_provider.py"] --> n_src_trading_candle_feed_py
    n_src_trading_candle_feed_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_candle_feed_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_candle_feed_py --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_trading_candle_feed_py --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_trading_candle_feed_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_candle_feed_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_trading_candle_feed_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_trading_candle_feed_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
    n_src_trading_candle_feed_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_trading_candle_feed_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/trading/capital_reservation.py

Imported by 4. Imports 2.

```mermaid
flowchart LR
    n_src_trading_capital_reservation_py["src/trading/capital_reservation.py"]
    n_src_trading_container_restore_py["src/trading/container/restore.py"] --> n_src_trading_capital_reservation_py
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_capital_reservation_py
    n_src_trading_scrumming_capital_reservation_mixin_py["src/trading/scrumming/capital_reservation_mixin.py"] --> n_src_trading_capital_reservation_py
    n_tests_conftest_py["tests/conftest.py"] --> n_src_trading_capital_reservation_py
    n_src_trading_capital_reservation_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_capital_reservation_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
```

### src/trading/dynamic_rewire.py

Imported by 3. Imports 4.

```mermaid
flowchart LR
    n_src_trading_dynamic_rewire_py["src/trading/dynamic_rewire.py"]
    n_main_py["main.py"] --> n_src_trading_dynamic_rewire_py
    n_src_gui_main_tabs_quick_routing_surface_py["src/gui/main_tabs/quick_routing_surface.py"] --> n_src_trading_dynamic_rewire_py
    n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"] --> n_src_trading_dynamic_rewire_py
    n_src_trading_dynamic_rewire_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_dynamic_rewire_py --> n_src_core_trading_variables_py["src/core/trading_variables.py"]
    n_src_trading_dynamic_rewire_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_trading_dynamic_rewire_py --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
```

### src/trading/extractor_bot.py

Imported by 4. Imports 19.

```mermaid
flowchart LR
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"]
    n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"] --> n_src_trading_extractor_bot_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_extractor_bot_py
    n_src_trading_container_registry_py["src/trading/container/registry.py"] --> n_src_trading_extractor_bot_py
    n_src_trading_container_restore_py["src/trading/container/restore.py"] --> n_src_trading_extractor_bot_py
    n_src_trading_extractor_bot_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_extractor_bot_py --> n_src_core_emit_contracts_py["src/core/emit_contracts.py"]
    n_src_trading_extractor_bot_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_extractor_bot_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_extractor_bot_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_trading_extractor_bot_py --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_trading_extractor_bot_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_extractor_bot_py --> n_src_trading_buy_safety_py["src/trading/buy_safety.py"]
    n_src_trading_extractor_bot_py --> n_src_trading_capital_reservation_py["src/trading/capital_reservation.py"]
    n_src_trading_extractor_bot_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_extractor_bot_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_extractor_bot_py --> n_src_trading_container_order_watch_py["src/trading/container/order_watch.py"]
    n_src_trading_extractor_bot_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_trading_extractor_bot_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
    n_src_trading_extractor_bot_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_trading_extractor_bot_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_extractor_bot_py --> n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"]
    n_src_trading_extractor_bot_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_extractor_bot_py --> n_src_trading_ta_signal_provider_py["src/trading/ta_signal_provider.py"]
```

### src/trading/gate_chain.py

Imported by 12. Imports 2.

```mermaid
flowchart LR
    n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_dev_harness_harness_decision_diff_py["dev_harness/harness/decision_diff.py"] --> n_src_trading_gate_chain_py
    n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"] --> n_src_trading_gate_chain_py
    n_src_paper_paper_log_py["src/paper/paper_log.py"] --> n_src_trading_gate_chain_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_trading_gate_chain_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_gate_chain_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_trading_gate_chain_py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_trading_gate_chain_py
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_gate_chain_py
    n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"] --> n_src_trading_gate_chain_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_gate_chain_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_gate_chain_py
    n_src_trading_vote_boost_py["src/trading/vote_boost.py"] --> n_src_trading_gate_chain_py
    n_src_trading_gate_chain_py --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_trading_gate_chain_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
```

### src/trading/gate_row_facts.py

Imported by 2. Imports 7.

```mermaid
flowchart LR
    n_src_trading_gate_row_facts_py["src/trading/gate_row_facts.py"]
    n_main_py["main.py"] --> n_src_trading_gate_row_facts_py
    n_src_trading_older_fill_bots_py["src/trading/older_fill_bots.py"] --> n_src_trading_gate_row_facts_py
    n_src_trading_gate_row_facts_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_gate_row_facts_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_trading_gate_row_facts_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_trading_gate_row_facts_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_gate_row_facts_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_trading_gate_row_facts_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_gate_row_facts_py --> n_src_trading_container_order_path_py["src/trading/container/order_path.py"]
```

### src/trading/gate_vocabulary.py

Imported by 12. Imports 4.

```mermaid
flowchart LR
    n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
    n_src_exchange_history_read_contract_py["src/exchange/history_read_contract.py"] --> n_src_trading_gate_vocabulary_py
    n_src_gui_history_qt_table_py["src/gui/history_qt_table.py"] --> n_src_trading_gate_vocabulary_py
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_trading_gate_vocabulary_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_trading_gate_vocabulary_py
    n_src_gui_main_tabs_status_log_surface_py["src/gui/main_tabs/status_log_surface.py"] --> n_src_trading_gate_vocabulary_py
    n_src_paper_paper_log_py["src/paper/paper_log.py"] --> n_src_trading_gate_vocabulary_py
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_gate_vocabulary_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_gate_vocabulary_py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_gate_vocabulary_py
    n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"] --> n_src_trading_gate_vocabulary_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_gate_vocabulary_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_gate_vocabulary_py
    n_src_trading_gate_vocabulary_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_gate_vocabulary_py --> n_src_trading_container_order_path_py["src/trading/container/order_path.py"]
    n_src_trading_gate_vocabulary_py --> n_src_trading_container_press_outcome_py["src/trading/container/press_outcome.py"]
    n_src_trading_gate_vocabulary_py --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
```

### src/trading/live_log_reader.py

Imported by 3. Imports 5.

```mermaid
flowchart LR
    n_src_trading_live_log_reader_py["src/trading/live_log_reader.py"]
    n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"] --> n_src_trading_live_log_reader_py
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src_trading_live_log_reader_py
    n_src_simulator_gate_log_source_py["src/simulator/gate_log_source.py"] --> n_src_trading_live_log_reader_py
    n_src_trading_live_log_reader_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_live_log_reader_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_live_log_reader_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_trading_live_log_reader_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_live_log_reader_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
```

### src/trading/live_monitor.py

Imported by 2. Imports 3.

```mermaid
flowchart LR
    n_src_trading_live_monitor_py["src/trading/live_monitor.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_live_monitor_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_live_monitor_py
    n_src_trading_live_monitor_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_live_monitor_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_live_monitor_py --> n_src_core_settings_py["src/core/settings.py"]
```

### src/trading/logo_library.py

Imported by 0. Imports 11. Run by 1.

```mermaid
flowchart LR
    n_src_trading_logo_library_py["src/trading/logo_library.py"]
    n_python__m_src_trading_logo_library["python -m src.trading.logo_library"] -->|runs| n_src_trading_logo_library_py
    n_src_trading_logo_library_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_logo_library_py --> n_src_core_asset_logos_py["src/core/asset_logos.py"]
    n_src_trading_logo_library_py --> n_src_core_instance_guard_py["src/core/instance_guard.py"]
    n_src_trading_logo_library_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_trading_logo_library_py --> n_src_core_safe_url_py["src/core/safe_url.py"]
    n_src_trading_logo_library_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_logo_library_py --> n_src_exchange_crypto_assets_py["src/exchange/crypto_assets.py"]
    n_src_trading_logo_library_py --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_trading_logo_library_py --> n_src_trading_ata_asset_maps_py["src/trading/ata_asset_maps.py"]
    n_src_trading_logo_library_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_trading_logo_library_py --> n_src_trading_topology_proposals_py["src/trading/topology_proposals.py"]
```

### src/trading/market_cycles.py

Imported by 6. Imports 17.

```mermaid
flowchart LR
    n_src_trading_market_cycles_py["src/trading/market_cycles.py"]
    n_main_py["main.py"] --> n_src_trading_market_cycles_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_trading_market_cycles_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_market_cycles_py
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src_trading_market_cycles_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_market_cycles_py
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_market_cycles_py
    n_src_trading_market_cycles_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_market_cycles_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_trading_market_cycles_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_market_cycles_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_trading_market_cycles_py --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_trading_market_cycles_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_market_cycles_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_market_cycles_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_trading_market_cycles_py --> n_src_trading_indicators_bb_proximity_py["src/trading/indicators/bb_proximity.py"]
    n_src_trading_market_cycles_py --> n_src_trading_indicators_bollinger_py["src/trading/indicators/bollinger.py"]
    n_src_trading_market_cycles_py --> n_src_trading_indicators_helpers_py["src/trading/indicators/helpers.py"]
    n_src_trading_market_cycles_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_trading_market_cycles_py --> n_src_trading_stone_tablets___init___py["src/trading/stone_tablets/__init__.py"]
    n_src_trading_market_cycles_py --> n_src_trading_stone_tablets_catch_up_py["src/trading/stone_tablets/catch_up.py"]
    n_src_trading_market_cycles_py --> n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"]
    n_src_trading_market_cycles_py --> n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"]
    n_src_trading_market_cycles_py --> n_src_trading_stone_tablets_storage_py["src/trading/stone_tablets/storage.py"]
```

### src/trading/market_inspector.py

Imported by 4. Imports 4.

```mermaid
flowchart LR
    n_src_trading_market_inspector_py["src/trading/market_inspector.py"]
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_trading_market_inspector_py
    n_src_gui_main_tabs_market_inspector_tab_surface_py["src/gui/main_tabs/market_inspector_tab_surface.py"] --> n_src_trading_market_inspector_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_market_inspector_py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_trading_market_inspector_py
    n_src_trading_market_inspector_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_market_inspector_py --> n_src_core_notifications_py["src/core/notifications.py"]
    n_src_trading_market_inspector_py --> n_src_trading_pair_selection_py["src/trading/pair_selection.py"]
    n_src_trading_market_inspector_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/trading/older_fill_bots.py

Imported by 1. Imports 6.

```mermaid
flowchart LR
    n_src_trading_older_fill_bots_py["src/trading/older_fill_bots.py"]
    n_main_py["main.py"] --> n_src_trading_older_fill_bots_py
    n_src_trading_older_fill_bots_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_older_fill_bots_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_trading_older_fill_bots_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_trading_older_fill_bots_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_older_fill_bots_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_trading_older_fill_bots_py --> n_src_trading_gate_row_facts_py["src/trading/gate_row_facts.py"]
```

### src/trading/order_pairing.py

Imported by 2. Imports 6.

```mermaid
flowchart LR
    n_src_trading_order_pairing_py["src/trading/order_pairing.py"]
    n_src_trading_trade_calculator_py["src/trading/trade_calculator.py"] --> n_src_trading_order_pairing_py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src_trading_order_pairing_py
    n_src_trading_order_pairing_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_order_pairing_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_trading_order_pairing_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_trading_order_pairing_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_order_pairing_py --> n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"]
    n_src_trading_order_pairing_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/trading/otd_math.py

Imported by 26. Imports 0.

```mermaid
flowchart LR
    n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"] --> n_src_trading_otd_math_py
    n_src_gui_main_tabs_quick_routing_surface_py["src/gui/main_tabs/quick_routing_surface.py"] --> n_src_trading_otd_math_py
    n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"] --> n_src_trading_otd_math_py
    n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"] --> n_src_trading_otd_math_py
    n_src_paper_fake_balance_py["src/paper/fake_balance.py"] --> n_src_trading_otd_math_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_trading_otd_math_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_otd_math_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_trading_otd_math_py
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_otd_math_py
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_trading_otd_math_py
    n_src_trading_dynamic_rewire_py["src/trading/dynamic_rewire.py"] --> n_src_trading_otd_math_py
    n_src_trading_gate_chain_py["src/trading/gate_chain.py"] --> n_src_trading_otd_math_py
    n_src_trading_order_pairing_py["src/trading/order_pairing.py"] --> n_src_trading_otd_math_py
    n_src_trading_scrumming_distribution_py["src/trading/scrumming/distribution.py"] --> n_src_trading_otd_math_py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_otd_math_py
    n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"] --> n_src_trading_otd_math_py
    n_src_trading_scrumming_reentry_py["src/trading/scrumming/reentry.py"] --> n_src_trading_otd_math_py
    n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"] --> n_src_trading_otd_math_py
    n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"] --> n_src_trading_otd_math_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_otd_math_py
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"] --> n_src_trading_otd_math_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_otd_math_py
    n_src_trading_smart_wire_py["src/trading/smart_wire.py"] --> n_src_trading_otd_math_py
    n_src_trading_trade_calculator_py["src/trading/trade_calculator.py"] --> n_src_trading_otd_math_py
    n_src_trading_zone_phase_py["src/trading/zone_phase.py"] --> n_src_trading_otd_math_py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src_trading_otd_math_py
```

### src/trading/pair_selection.py

Imported by 2. Imports 0.

```mermaid
flowchart LR
    n_src_trading_pair_selection_py["src/trading/pair_selection.py"]
    n_src_trading_market_inspector_py["src/trading/market_inspector.py"] --> n_src_trading_pair_selection_py
    n_src_trading_topology_proposals_py["src/trading/topology_proposals.py"] --> n_src_trading_pair_selection_py
```

### src/trading/phantom_balance.py

Imported by 18. Imports 15.

```mermaid
flowchart LR
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_trading_phantom_balance_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_trading_phantom_balance_py
    n_src_gui_main_tabs_phantom_bots_tab_surface_py["src/gui/main_tabs/phantom_bots_tab_surface.py"] --> n_src_trading_phantom_balance_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_phantom_balance_py
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src_trading_phantom_balance_py
    n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"] --> n_src_trading_phantom_balance_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_trading_phantom_balance_py
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_trading_phantom_balance_py
    n_src_paper_paper_exchange_py["src/paper/paper_exchange.py"] --> n_src_trading_phantom_balance_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_trading_phantom_balance_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_phantom_balance_py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_trading_phantom_balance_py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src_trading_phantom_balance_py
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_phantom_balance_py
    n_src_trading_candle_feed_py["src/trading/candle_feed.py"] --> n_src_trading_phantom_balance_py
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_phantom_balance_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_phantom_balance_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_phantom_balance_py
    n_src_trading_phantom_balance_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_phantom_balance_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_trading_phantom_balance_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_trading_phantom_balance_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_phantom_balance_py --> n_src_exchange_fleet_clock_py["src/exchange/fleet_clock.py"]
    n_src_trading_phantom_balance_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_trading_phantom_balance_py --> n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"]
    n_src_trading_phantom_balance_py --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_trading_phantom_balance_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_phantom_balance_py --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_trading_phantom_balance_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_phantom_balance_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_phantom_balance_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_trading_phantom_balance_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
    n_src_trading_phantom_balance_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/trading/pnl_periods.py

Imported by 3. Imports 7.

```mermaid
flowchart LR
    n_src_trading_pnl_periods_py["src/trading/pnl_periods.py"]
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_trading_pnl_periods_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_pnl_periods_py
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_pnl_periods_py
    n_src_trading_pnl_periods_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_pnl_periods_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_trading_pnl_periods_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_trading_pnl_periods_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_trading_pnl_periods_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_pnl_periods_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_pnl_periods_py --> n_src_trading_value_record_py["src/trading/value_record.py"]
```

### src/trading/reconciliation.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_trading_reconciliation_py["src/trading/reconciliation.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_reconciliation_py
```

### src/trading/risk_manager.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_trading_risk_manager_py["src/trading/risk_manager.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_risk_manager_py
```

### src/trading/scrumming_bot.py

Imported by 9. Imports 48.

```mermaid
flowchart LR
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_scrumming_bot_py
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_scrumming_bot_py
    n_src_trading_container_registry_py["src/trading/container/registry.py"] --> n_src_trading_scrumming_bot_py
    n_src_trading_container_restore_py["src/trading/container/restore.py"] --> n_src_trading_scrumming_bot_py
    n_src_trading_scrumming_capital_reservation_mixin_py["src/trading/scrumming/capital_reservation_mixin.py"] --> n_src_trading_scrumming_bot_py
    n_src_trading_scrumming_circuit_breakers_py["src/trading/scrumming/circuit_breakers.py"] --> n_src_trading_scrumming_bot_py
    n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"] --> n_src_trading_scrumming_bot_py
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"] --> n_src_trading_scrumming_bot_py
    n_unreached_gui_live_bot_window_py["unreached/gui/live_bot_window.py"] --> n_src_trading_scrumming_bot_py
    n_src_trading_scrumming_bot_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_scrumming_bot_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_scrumming_bot_py --> n_src_core_emit_contracts_py["src/core/emit_contracts.py"]
    n_src_trading_scrumming_bot_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_trading_scrumming_bot_py --> n_src_core_notifications_py["src/core/notifications.py"]
    n_src_trading_scrumming_bot_py --> n_src_core_price_age_py["src/core/price_age.py"]
    n_src_trading_scrumming_bot_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_trading_scrumming_bot_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_trading_scrumming_bot_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_scrumming_bot_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_scrumming_bot_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_trading_scrumming_bot_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_trading_scrumming_bot_py --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_trading_scrumming_bot_py --> n_src_exchange_fleet_clock_py["src/exchange/fleet_clock.py"]
    n_src_trading_scrumming_bot_py --> n_src_exchange_idempotency_py["src/exchange/idempotency.py"]
    n_src_trading_scrumming_bot_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_bot_variants_py["src/trading/bot_variants.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_container_order_path_py["src/trading/container/order_path.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_container_order_watch_py["src/trading/container/order_watch.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_container_press_outcome_py["src/trading/container/press_outcome.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_indicators_bb_proximity_py["src/trading/indicators/bb_proximity.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_scrumming_reentry_py["src/trading/scrumming/reentry.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_stack_math_py["src/trading/stack_math.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_target_bands_py["src/trading/target_bands.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_vote_floor_py["src/trading/vote_floor.py"]
    n_src_trading_scrumming_bot_py --> n_src_trading_zone_phase_py["src/trading/zone_phase.py"]
```

### src/trading/smart_wire.py

Imported by 13. Imports 6.

```mermaid
flowchart LR
    n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
    n_src_gui_main_tabs_bot_swarm_tab_surface_py["src/gui/main_tabs/bot_swarm_tab_surface.py"] --> n_src_trading_smart_wire_py
    n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"] --> n_src_trading_smart_wire_py
    n_src_gui_visualizer_growth_stage_py["src/gui/visualizer/growth_stage.py"] --> n_src_trading_smart_wire_py
    n_src_paper_fake_balance_py["src/paper/fake_balance.py"] --> n_src_trading_smart_wire_py
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_trading_smart_wire_py
    n_src_paper_paper_wire_py["src/paper/paper_wire.py"] --> n_src_trading_smart_wire_py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_trading_smart_wire_py
    n_src_simulator_sim_wire_py["src/simulator/sim_wire.py"] --> n_src_trading_smart_wire_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_smart_wire_py
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_smart_wire_py
    n_src_trading_container_restore_py["src/trading/container/restore.py"] --> n_src_trading_smart_wire_py
    n_src_trading_dynamic_rewire_py["src/trading/dynamic_rewire.py"] --> n_src_trading_smart_wire_py
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"] --> n_src_trading_smart_wire_py
    n_src_trading_smart_wire_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_smart_wire_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_smart_wire_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_trading_smart_wire_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_smart_wire_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_smart_wire_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
```

### src/trading/stack_math.py

Imported by 16. Imports 0.

```mermaid
flowchart LR
    n_src_trading_stack_math_py["src/trading/stack_math.py"]
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src_trading_stack_math_py
    n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"] --> n_src_trading_stack_math_py
    n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"] --> n_src_trading_stack_math_py
    n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"] --> n_src_trading_stack_math_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_stack_math_py
    n_src_trading_container_config_py["src/trading/container/config.py"] --> n_src_trading_stack_math_py
    n_src_trading_container_registry_py["src/trading/container/registry.py"] --> n_src_trading_stack_math_py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_stack_math_py
    n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"] --> n_src_trading_stack_math_py
    n_src_trading_scrumming_restart_restore_py["src/trading/scrumming/restart_restore.py"] --> n_src_trading_stack_math_py
    n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"] --> n_src_trading_stack_math_py
    n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"] --> n_src_trading_stack_math_py
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_stack_math_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_stack_math_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_stack_math_py
    n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"] --> n_src_trading_stack_math_py
```

### src/trading/start_balance_check.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_trading_start_balance_check_py["src/trading/start_balance_check.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_start_balance_check_py
```

### src/trading/stock_groups.py

Imported by 4. Imports 6.

```mermaid
flowchart LR
    n_src_trading_stock_groups_py["src/trading/stock_groups.py"]
    n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"] --> n_src_trading_stock_groups_py
    n_src_gui_main_tabs_class_filter_surface_py["src/gui/main_tabs/class_filter_surface.py"] --> n_src_trading_stock_groups_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_trading_stock_groups_py
    n_src_trading_ata_asset_maps_py["src/trading/ata_asset_maps.py"] --> n_src_trading_stock_groups_py
    n_src_trading_stock_groups_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_stock_groups_py --> n_src_core_safe_url_py["src/core/safe_url.py"]
    n_src_trading_stock_groups_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_trading_stock_groups_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_stock_groups_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_trading_stock_groups_py --> n_src_exchange_market_record_py["src/exchange/market_record.py"]
```

### src/trading/ta_engine.py

Imported by 35. Imports 28.

```mermaid
flowchart LR
    n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_main_py["main.py"] --> n_src_trading_ta_engine_py
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_trading_ta_engine_py
    n_src_exchange_data_pool_py["src/exchange/data_pool.py"] --> n_src_trading_ta_engine_py
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_trading_ta_engine_py
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"] --> n_src_trading_ta_engine_py
    n_src_gui_main_tabs_launcher_surface_py["src/gui/main_tabs/launcher_surface.py"] --> n_src_trading_ta_engine_py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_trading_ta_engine_py
    n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"] --> n_src_trading_ta_engine_py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_trading_ta_engine_py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_trading_ta_engine_py
    n_src_gui_main_tabs_stock_main_window_surface_py["src/gui/main_tabs/stock_main_window_surface.py"] --> n_src_trading_ta_engine_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_ta_engine_py
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src_trading_ta_engine_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_trading_ta_engine_py
    n_src_gui_simulator_sim_indicator_panel_py["src/gui/simulator/sim_indicator_panel.py"] --> n_src_trading_ta_engine_py
    n_src_paper_paper_options_py["src/paper/paper_options.py"] --> n_src_trading_ta_engine_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_trading_ta_engine_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_ta_engine_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_trading_ta_engine_py
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_ta_engine_py
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_trading_ta_engine_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_ta_engine_py
    n_src_trading_bot_presets_py["src/trading/bot_presets.py"] --> n_src_trading_ta_engine_py
    n_src_trading_candle_feed_py["src/trading/candle_feed.py"] --> n_src_trading_ta_engine_py
    n_src_trading_market_inspector_py["src/trading/market_inspector.py"] --> n_src_trading_ta_engine_py
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_trading_ta_engine_py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_ta_engine_py
    n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"] --> n_src_trading_ta_engine_py
    n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"] --> n_src_trading_ta_engine_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_ta_engine_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_ta_engine_py
    n_src_trading_ta_signal_provider_py["src/trading/ta_signal_provider.py"] --> n_src_trading_ta_engine_py
    n_src_trading_vote_boost_py["src/trading/vote_boost.py"] --> n_src_trading_ta_engine_py
    n_src_trading_vote_floor_py["src/trading/vote_floor.py"] --> n_src_trading_ta_engine_py
    n_tools_scrumming_v3_sim_py["tools/scrumming_v3_sim.py"] --> n_src_trading_ta_engine_py
    n_src_trading_ta_engine_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_ta_engine_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_ta_engine_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_trading_ta_engine_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_trading_ta_engine_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_adx_py["src/trading/indicators/adx.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_atr_py["src/trading/indicators/atr.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_bb_proximity_py["src/trading/indicators/bb_proximity.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_bollinger_py["src/trading/indicators/bollinger.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_fvg_py["src/trading/indicators/fvg.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_heikin_ashi_py["src/trading/indicators/heikin_ashi.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_helpers_py["src/trading/indicators/helpers.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_ichimoku_py["src/trading/indicators/ichimoku.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_kaufman_er_py["src/trading/indicators/kaufman_er.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_landing_strip_py["src/trading/indicators/landing_strip.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_macd_py["src/trading/indicators/macd.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_macd_taper_py["src/trading/indicators/macd_taper.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_rsi_py["src/trading/indicators/rsi.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_slingshot_py["src/trading/indicators/slingshot.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_stochastic_rsi_py["src/trading/indicators/stochastic_rsi.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_supertrend_py["src/trading/indicators/supertrend.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_volume_py["src/trading/indicators/volume.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_vortex_py["src/trading/indicators/vortex.py"]
    n_src_trading_ta_engine_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
    n_src_trading_ta_engine_py --> n_src_trading_ta_invariants_py["src/trading/ta_invariants.py"]
    n_src_trading_ta_engine_py --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
```

### src/trading/ta_invariants.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_trading_ta_invariants_py["src/trading/ta_invariants.py"]
    n_src_trading_ta_engine_py["src/trading/ta_engine.py"] --> n_src_trading_ta_invariants_py
```

### src/trading/ta_signal_provider.py

Imported by 2. Imports 5.

```mermaid
flowchart LR
    n_src_trading_ta_signal_provider_py["src/trading/ta_signal_provider.py"]
    n_dev_harness_harness_decision_diff_py["dev_harness/harness/decision_diff.py"] --> n_src_trading_ta_signal_provider_py
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_trading_ta_signal_provider_py
    n_src_trading_ta_signal_provider_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_trading_ta_signal_provider_py --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_trading_ta_signal_provider_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_trading_ta_signal_provider_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
    n_src_trading_ta_signal_provider_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/trading/target_bands.py

Imported by 13. Imports 0.

```mermaid
flowchart LR
    n_src_trading_target_bands_py["src/trading/target_bands.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_trading_target_bands_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_trading_target_bands_py
    n_src_gui_main_tabs_table_cells_surface_py["src/gui/main_tabs/table_cells_surface.py"] --> n_src_trading_target_bands_py
    n_src_gui_table_cells_py["src/gui/table_cells.py"] --> n_src_trading_target_bands_py
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_trading_target_bands_py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_trading_target_bands_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_target_bands_py
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_target_bands_py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_target_bands_py
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_target_bands_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_target_bands_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_target_bands_py
    n_src_trading_vote_floor_py["src/trading/vote_floor.py"] --> n_src_trading_target_bands_py
```

### src/trading/topology_proposals.py

Imported by 5. Imports 1.

```mermaid
flowchart LR
    n_src_trading_topology_proposals_py["src/trading/topology_proposals.py"]
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_trading_topology_proposals_py
    n_src_gui_main_tabs_market_inspector_topologies_surface_py["src/gui/main_tabs/market_inspector_topologies_surface.py"] --> n_src_trading_topology_proposals_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_topology_proposals_py
    n_src_trading_ata_asset_maps_py["src/trading/ata_asset_maps.py"] --> n_src_trading_topology_proposals_py
    n_src_trading_logo_library_py["src/trading/logo_library.py"] --> n_src_trading_topology_proposals_py
    n_src_trading_topology_proposals_py --> n_src_trading_pair_selection_py["src/trading/pair_selection.py"]
```

### src/trading/trade_calculator.py

Imported by 3. Imports 13.

```mermaid
flowchart LR
    n_src_trading_trade_calculator_py["src/trading/trade_calculator.py"]
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src_trading_trade_calculator_py
    n_src_gui_trade_calculator_dialog_py["src/gui/trade_calculator_dialog.py"] --> n_src_trading_trade_calculator_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_trading_trade_calculator_py
    n_src_trading_trade_calculator_py --> n_src___init___py["src/__init__.py"]
    n_src_trading_trade_calculator_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_trade_calculator_py --> n_src_core_emit_contracts_py["src/core/emit_contracts.py"]
    n_src_trading_trade_calculator_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_trade_calculator_py --> n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"]
    n_src_trading_trade_calculator_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_trading_trade_calculator_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_trade_calculator_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_trade_calculator_py --> n_src_trading_order_pairing_py["src/trading/order_pairing.py"]
    n_src_trading_trade_calculator_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_trading_trade_calculator_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_trade_calculator_py --> n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"]
    n_src_trading_trade_calculator_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/trading/trade_grader.py

Imported by 2. Imports 0.

```mermaid
flowchart LR
    n_src_trading_trade_grader_py["src/trading/trade_grader.py"]
    n_src_exchange_history_read_contract_py["src/exchange/history_read_contract.py"] --> n_src_trading_trade_grader_py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src_trading_trade_grader_py
```

### src/trading/tranche_budget.py

Imported by 13. Imports 5.

```mermaid
flowchart LR
    n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
    n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"] --> n_src_trading_tranche_budget_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_trading_tranche_budget_py
    n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"] --> n_src_trading_tranche_budget_py
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_trading_tranche_budget_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_tranche_budget_py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_trading_tranche_budget_py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_trading_tranche_budget_py
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_tranche_budget_py
    n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"] --> n_src_trading_tranche_budget_py
    n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"] --> n_src_trading_tranche_budget_py
    n_src_trading_scrumming_state_io_py["src/trading/scrumming/state_io.py"] --> n_src_trading_tranche_budget_py
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"] --> n_src_trading_tranche_budget_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_tranche_budget_py
    n_src_trading_tranche_budget_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_tranche_budget_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_tranche_budget_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_tranche_budget_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_tranche_budget_py --> n_src_trading_stack_math_py["src/trading/stack_math.py"]
```

### src/trading/value_record.py

Imported by 1. Imports 5.

```mermaid
flowchart LR
    n_src_trading_value_record_py["src/trading/value_record.py"]
    n_src_trading_pnl_periods_py["src/trading/pnl_periods.py"] --> n_src_trading_value_record_py
    n_src_trading_value_record_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_trading_value_record_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_trading_value_record_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_trading_value_record_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_value_record_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
```

### src/trading/vote_boost.py

Imported by 16. Imports 14.

```mermaid
flowchart LR
    n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_trading_vote_boost_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_trading_vote_boost_py
    n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"] --> n_src_trading_vote_boost_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_trading_vote_boost_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_vote_boost_py
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_vote_boost_py
    n_src_trading_band_touch_py["src/trading/band_touch.py"] --> n_src_trading_vote_boost_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_vote_boost_py
    n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"] --> n_src_trading_vote_boost_py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_vote_boost_py
    n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"] --> n_src_trading_vote_boost_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_trading_vote_boost_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_vote_boost_py
    n_src_trading_ta_engine_py["src/trading/ta_engine.py"] --> n_src_trading_vote_boost_py
    n_src_trading_vote_floor_py["src/trading/vote_floor.py"] --> n_src_trading_vote_boost_py
    n_src_trading_zone_phase_py["src/trading/zone_phase.py"] --> n_src_trading_vote_boost_py
    n_src_trading_vote_boost_py --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_trading_vote_boost_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_vote_boost_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_vote_boost_py --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_trading_vote_boost_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_trading_vote_boost_py --> n_src_trading_indicators_adx_py["src/trading/indicators/adx.py"]
    n_src_trading_vote_boost_py --> n_src_trading_indicators_bb_proximity_py["src/trading/indicators/bb_proximity.py"]
    n_src_trading_vote_boost_py --> n_src_trading_indicators_bollinger_py["src/trading/indicators/bollinger.py"]
    n_src_trading_vote_boost_py --> n_src_trading_indicators_landing_strip_py["src/trading/indicators/landing_strip.py"]
    n_src_trading_vote_boost_py --> n_src_trading_indicators_macd_py["src/trading/indicators/macd.py"]
    n_src_trading_vote_boost_py --> n_src_trading_indicators_stochastic_rsi_py["src/trading/indicators/stochastic_rsi.py"]
    n_src_trading_vote_boost_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_trading_vote_boost_py --> n_src_trading_indicators_vortex_py["src/trading/indicators/vortex.py"]
    n_src_trading_vote_boost_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/trading/vote_floor.py

Imported by 5. Imports 8.

```mermaid
flowchart LR
    n_src_trading_vote_floor_py["src/trading/vote_floor.py"]
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_trading_vote_floor_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_vote_floor_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_trading_vote_floor_py
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src_trading_vote_floor_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_vote_floor_py
    n_src_trading_vote_floor_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_vote_floor_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_vote_floor_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_trading_vote_floor_py --> n_src_trading_indicators_bb_proximity_py["src/trading/indicators/bb_proximity.py"]
    n_src_trading_vote_floor_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_trading_vote_floor_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_trading_vote_floor_py --> n_src_trading_target_bands_py["src/trading/target_bands.py"]
    n_src_trading_vote_floor_py --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
```

### src/trading/wallet_reservations.py

Imported by 6. Imports 2.

```mermaid
flowchart LR
    n_src_trading_wallet_reservations_py["src/trading/wallet_reservations.py"]
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_trading_wallet_reservations_py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_trading_wallet_reservations_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_wallet_reservations_py
    n_src_trading_container_registry_py["src/trading/container/registry.py"] --> n_src_trading_wallet_reservations_py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_trading_wallet_reservations_py
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"] --> n_src_trading_wallet_reservations_py
    n_src_trading_wallet_reservations_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_wallet_reservations_py --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
```

### src/trading/zone_phase.py

Imported by 12. Imports 8.

```mermaid
flowchart LR
    n_src_trading_zone_phase_py["src/trading/zone_phase.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_trading_zone_phase_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_trading_zone_phase_py
    n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"] --> n_src_trading_zone_phase_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_trading_zone_phase_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_trading_zone_phase_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_trading_zone_phase_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_trading_zone_phase_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_trading_zone_phase_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_trading_zone_phase_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_trading_zone_phase_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_trading_zone_phase_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_trading_zone_phase_py
    n_src_trading_zone_phase_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_trading_zone_phase_py --> n_src_exchange_idempotency_py["src/exchange/idempotency.py"]
    n_src_trading_zone_phase_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_trading_zone_phase_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_trading_zone_phase_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_trading_zone_phase_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_trading_zone_phase_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_trading_zone_phase_py --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
```
