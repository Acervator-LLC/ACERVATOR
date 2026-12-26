# Structure Map of src/core

Reference. One chart for each of the 29 Python modules in `src/core/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/core/__init__.py

Imported by 158. Imports 0.

```mermaid
flowchart LR
    n_src_core___init___py["src/core/__init__.py"]
    n_acervator_watchdog_py["acervator_watchdog.py"] --> n_src_core___init___py
    n_dev_harness_harness_gui_archetype_py["dev_harness/harness/gui_archetype.py"] --> n_src_core___init___py
    n_main_py["main.py"] --> n_src_core___init___py
    n_quarantine_src_trading_bot_manager_start_all_py["quarantine/src/trading/bot_manager_start_all.py"] --> n_src_core___init___py
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_core___init___py
    n_src_core_instance_guard_py["src/core/instance_guard.py"] --> n_src_core___init___py
    n_src_core_logging_engine_py["src/core/logging_engine.py"] --> n_src_core___init___py
    n_src_core_notifications_py["src/core/notifications.py"] --> n_src_core___init___py
    n_src_core_trade_historian_py["src/core/trade_historian.py"] --> n_src_core___init___py
    n_src_exchange_api_logger_py["src/exchange/api_logger.py"] --> n_src_core___init___py
    n_src_exchange_base_py["src/exchange/base.py"] --> n_src_core___init___py
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_core___init___py
    n_src_exchange_crypto_assets_py["src/exchange/crypto_assets.py"] --> n_src_core___init___py
    n_src_exchange_data_pool_py["src/exchange/data_pool.py"] --> n_src_core___init___py
    n_src_exchange_fleet_clock_py["src/exchange/fleet_clock.py"] --> n_src_core___init___py
    n_src_exchange_history_start_py["src/exchange/history_start.py"] --> n_src_core___init___py
    n_src_exchange_history_store_py["src/exchange/history_store.py"] --> n_src_core___init___py
    n_src_exchange_idempotency_py["src/exchange/idempotency.py"] --> n_src_core___init___py
    n_src_exchange_market_pairs_scout_py["src/exchange/market_pairs_scout.py"] --> n_src_core___init___py
    n_src_exchange_price_minutes_py["src/exchange/price_minutes.py"] --> n_src_core___init___py
    n_src_exchange_public_market_py["src/exchange/public_market.py"] --> n_src_core___init___py
    n_src_exchange_ytd_trade_store_py["src/exchange/ytd_trade_store.py"] --> n_src_core___init___py
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_core___init___py
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_core___init___py
    n_src_gui_crypto_news_ticker_py["src/gui/crypto_news_ticker.py"] --> n_src_core___init___py
    n_src_gui_fleet_import_dialog_py["src/gui/fleet_import_dialog.py"] --> n_src_core___init___py
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src_core___init___py
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_core___init___py
    n_src_gui_instance_consent_dialog_py["src/gui/instance_consent_dialog.py"] --> n_src_core___init___py
    n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"] --> n_src_core___init___py
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_core___init___py
    n_src_gui_live_settings_phantom_bots_tab_py["src/gui/live_settings/phantom_bots_tab.py"] --> n_src_core___init___py
    n_src_gui_live_settings_status_tab_py["src/gui/live_settings/status_tab.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_bot_node_surface_py["src/gui/main_tabs/bot_node_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_dashboard_stat_card_surface_py["src/gui/main_tabs/dashboard_stat_card_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_live_status_tab_surface_py["src/gui/main_tabs/live_status_tab_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_notify_stub_py["src/gui/main_tabs/notify_stub.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_privacy_dot_surface_py["src/gui/main_tabs/privacy_dot_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_privacy_slot_py["src/gui/main_tabs/privacy_slot.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_quick_routing_surface_py["src/gui/main_tabs/quick_routing_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_spendable_profits_surface_py["src/gui/main_tabs/spendable_profits_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_status_log_surface_py["src/gui/main_tabs/status_log_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_system_status_tab_surface_py["src/gui/main_tabs/system_status_tab_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_table_cells_surface_py["src/gui/main_tabs/table_cells_surface.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_core___init___py
    n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"] --> n_src_core___init___py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_core___init___py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_core___init___py
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src_core___init___py
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_core___init___py
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src_core___init___py
    n_src_gui_paper_paper_bot_wizard_surface_py["src/gui/paper/paper_bot_wizard_surface.py"] --> n_src_core___init___py
    n_src_gui_paper_paper_exchange_tab_py["src/gui/paper/paper_exchange_tab.py"] --> n_src_core___init___py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_core___init___py
    n_src_gui_paper_paper_indicator_panel_py["src/gui/paper/paper_indicator_panel.py"] --> n_src_core___init___py
    n_src_gui_paper_paper_phantom_bots_tab_py["src/gui/paper/paper_phantom_bots_tab.py"] --> n_src_core___init___py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_core___init___py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_core___init___py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_core___init___py
    n_src_gui_qt_system_status_tab_py["src/gui/qt_system_status_tab.py"] --> n_src_core___init___py
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] --> n_src_core___init___py
    n_src_gui_react_charts_tab_py["src/gui/react_charts_tab.py"] --> n_src_core___init___py
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] --> n_src_core___init___py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_core___init___py
    n_src_gui_simulator_sim_bot_detail_py["src/gui/simulator/sim_bot_detail.py"] --> n_src_core___init___py
    n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"] --> n_src_core___init___py
    n_src_gui_simulator_sim_bot_wizard_surface_py["src/gui/simulator/sim_bot_wizard_surface.py"] --> n_src_core___init___py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_core___init___py
    n_src_gui_simulator_sim_indicator_panel_py["src/gui/simulator/sim_indicator_panel.py"] --> n_src_core___init___py
    n_src_gui_simulator_sim_phantom_bots_tab_py["src/gui/simulator/sim_phantom_bots_tab.py"] --> n_src_core___init___py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_core___init___py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_core___init___py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_core___init___py
    n_src_gui_start_all_progress_dialog_py["src/gui/start_all_progress_dialog.py"] --> n_src_core___init___py
    n_src_gui_table_cells_py["src/gui/table_cells.py"] --> n_src_core___init___py
    n_src_gui_theme_engine_py["src/gui/theme_engine.py"] --> n_src_core___init___py
    n_src_gui_visualizer_bot_node_py["src/gui/visualizer/bot_node.py"] --> n_src_core___init___py
    n_src_gui_visualizer_privacy_py["src/gui/visualizer/privacy.py"] --> n_src_core___init___py
    n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"] --> n_src_core___init___py
    n_src_gui_widgets_api_tester_tab_py["src/gui/widgets/api_tester_tab.py"] --> n_src_core___init___py
    n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"] --> n_src_core___init___py
    n_src_gui_widgets_dashboard_stat_card_py["src/gui/widgets/dashboard_stat_card.py"] --> n_src_core___init___py
    n_src_gui_widgets_exchange_tab_py["src/gui/widgets/exchange_tab.py"] --> n_src_core___init___py
    n_src_gui_widgets_privacy_dot_py["src/gui/widgets/privacy_dot.py"] --> n_src_core___init___py
    n_src_gui_widgets_status_log_py["src/gui/widgets/status_log.py"] --> n_src_core___init___py
    n_src_gui_widgets_trade_charts_tab_py["src/gui/widgets/trade_charts_tab.py"] --> n_src_core___init___py
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_core___init___py
    n_src_paper_paper_exchange_py["src/paper/paper_exchange.py"] --> n_src_core___init___py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_core___init___py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_core___init___py
    n_src_simulator_gate_log_source_py["src/simulator/gate_log_source.py"] --> n_src_core___init___py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_core___init___py
    n_src_simulator_live_run_py["src/simulator/live_run.py"] --> n_src_core___init___py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_core___init___py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_core___init___py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_core___init___py
    n_src_simulator_tablet_venue_py["src/simulator/tablet_venue.py"] --> n_src_core___init___py
    n_src_simulator_ytd_trade_source_py["src/simulator/ytd_trade_source.py"] --> n_src_core___init___py
    n_src_stocks_robinhood_broker_py["src/stocks/robinhood_broker.py"] --> n_src_core___init___py
    n_src_trading_ata_asset_maps_py["src/trading/ata_asset_maps.py"] --> n_src_core___init___py
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_core___init___py
    n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"] --> n_src_core___init___py
    n_src_trading_ata_spm_send_py["src/trading/ata_spm_send.py"] --> n_src_core___init___py
    n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"] --> n_src_core___init___py
    n_src_trading_ata_venue_folders_py["src/trading/ata_venue_folders.py"] --> n_src_core___init___py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_core___init___py
    n_src_trading_bot_presets_py["src/trading/bot_presets.py"] --> n_src_core___init___py
    n_src_trading_capital_reservation_py["src/trading/capital_reservation.py"] --> n_src_core___init___py
    n_src_trading_container_config_py["src/trading/container/config.py"] --> n_src_core___init___py
    n_src_trading_container_order_watch_py["src/trading/container/order_watch.py"] --> n_src_core___init___py
    n_src_trading_container_restore_py["src/trading/container/restore.py"] --> n_src_core___init___py
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_core___init___py
    n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"] --> n_src_core___init___py
    n_src_trading_live_log_reader_py["src/trading/live_log_reader.py"] --> n_src_core___init___py
    n_src_trading_live_monitor_py["src/trading/live_monitor.py"] --> n_src_core___init___py
    n_src_trading_logo_library_py["src/trading/logo_library.py"] --> n_src_core___init___py
    n_src_trading_market_cycles_py["src/trading/market_cycles.py"] --> n_src_core___init___py
    n_src_trading_market_inspector_py["src/trading/market_inspector.py"] --> n_src_core___init___py
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_core___init___py
    n_src_trading_scrumming_capital_reservation_mixin_py["src/trading/scrumming/capital_reservation_mixin.py"] --> n_src_core___init___py
    n_src_trading_scrumming_circuit_breakers_py["src/trading/scrumming/circuit_breakers.py"] --> n_src_core___init___py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_core___init___py
    n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"] --> n_src_core___init___py
    n_src_trading_scrumming_restart_restore_py["src/trading/scrumming/restart_restore.py"] --> n_src_core___init___py
    n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"] --> n_src_core___init___py
    n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"] --> n_src_core___init___py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_core___init___py
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"] --> n_src_core___init___py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_core___init___py
    n_src_trading_smart_wire_py["src/trading/smart_wire.py"] --> n_src_core___init___py
    n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"] --> n_src_core___init___py
    n_src_trading_stone_tablets_ra_fetcher_py["src/trading/stone_tablets/ra_fetcher.py"] --> n_src_core___init___py
    n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"] --> n_src_core___init___py
    n_src_trading_stone_tablets_storage_py["src/trading/stone_tablets/storage.py"] --> n_src_core___init___py
    n_src_trading_ta_engine_py["src/trading/ta_engine.py"] --> n_src_core___init___py
    n_src_trading_trade_calculator_py["src/trading/trade_calculator.py"] --> n_src_core___init___py
    n_src_trading_value_record_py["src/trading/value_record.py"] --> n_src_core___init___py
    n_src_trading_wallet_reservations_py["src/trading/wallet_reservations.py"] --> n_src_core___init___py
    n_tests_conftest_py["tests/conftest.py"] --> n_src_core___init___py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src_core___init___py
    n_tools_capture_live_baseline_py["tools/capture_live_baseline.py"] --> n_src_core___init___py
    n_tools_capture_screen_figure_py["tools/capture_screen_figure.py"] --> n_src_core___init___py
    n_tools_design_system_py["tools/design_system.py"] --> n_src_core___init___py
    n_tools_exchange_diagnostic_py["tools/exchange_diagnostic.py"] --> n_src_core___init___py
    n_unreached_core_version_sweep_py["unreached/core/version_sweep.py"] --> n_src_core___init___py
    n_unreached_exchange_market_data_py["unreached/exchange/market_data.py"] --> n_src_core___init___py
    n_unreached_gui_live_bot_window_py["unreached/gui/live_bot_window.py"] --> n_src_core___init___py
    n_unreached_gui_react_crypto_news_ticker_py["unreached/gui/react_crypto_news_ticker.py"] --> n_src_core___init___py
    n_unreached_gui_usb_auth_widget_py["unreached/gui/usb_auth_widget.py"] --> n_src_core___init___py
```

### src/core/asset_logos.py

Imported by 5. Imports 1.

```mermaid
flowchart LR
    n_src_core_asset_logos_py["src/core/asset_logos.py"]
    n_src_exchange_crypto_assets_py["src/exchange/crypto_assets.py"] --> n_src_core_asset_logos_py
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_core_asset_logos_py
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_core_asset_logos_py
    n_src_trading_ata_asset_maps_py["src/trading/ata_asset_maps.py"] --> n_src_core_asset_logos_py
    n_src_trading_logo_library_py["src/trading/logo_library.py"] --> n_src_core_asset_logos_py
    n_src_core_asset_logos_py --> n_src_core_safe_url_py["src/core/safe_url.py"]
```

### src/core/contrast.py

Imported by 2. Imports 0.

```mermaid
flowchart LR
    n_src_core_contrast_py["src/core/contrast.py"]
    n_src_gui_theme_engine_py["src/gui/theme_engine.py"] --> n_src_core_contrast_py
    n_tools_design_system_py["tools/design_system.py"] --> n_src_core_contrast_py
```

### src/core/desktop_bridge.py

Imported by 4. Imports 73.

```mermaid
flowchart LR
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"]
    n_dev_harness_harness_gui_archetype_py["dev_harness/harness/gui_archetype.py"] --> n_src_core_desktop_bridge_py
    n_main_py["main.py"] --> n_src_core_desktop_bridge_py
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_core_desktop_bridge_py
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] --> n_src_core_desktop_bridge_py
    n_src_core_desktop_bridge_py --> n_src___init___py["src/__init__.py"]
    n_src_core_desktop_bridge_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_core_desktop_bridge_py --> n_src_core_emit_contracts_py["src/core/emit_contracts.py"]
    n_src_core_desktop_bridge_py --> n_src_core_safe_url_py["src/core/safe_url.py"]
    n_src_core_desktop_bridge_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_core_desktop_bridge_py --> n_src_exchange_history_surface_py["src/exchange/history_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_api_tester_tab_surface_py["src/gui/main_tabs/api_tester_tab_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_bot_live_settings_surface_py["src/gui/main_tabs/bot_live_settings_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_bot_node_surface_py["src/gui/main_tabs/bot_node_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_bot_selection_surface_py["src/gui/main_tabs/bot_selection_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_bot_swarm_tab_surface_py["src/gui/main_tabs/bot_swarm_tab_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_buy_confirmation_surface_py["src/gui/main_tabs/buy_confirmation_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_console_log_surface_py["src/gui/main_tabs/console_log_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_console_tab_surface_py["src/gui/main_tabs/console_tab_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_crypto_news_ticker_surface_py["src/gui/main_tabs/crypto_news_ticker_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_dashboard_stat_card_surface_py["src/gui/main_tabs/dashboard_stat_card_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_design_system_surface_py["src/gui/main_tabs/design_system_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_extractor_bot_table_surface_py["src/gui/main_tabs/extractor_bot_table_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_fleet_menu_surface_py["src/gui/main_tabs/fleet_menu_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_fleet_unlock_surface_py["src/gui/main_tabs/fleet_unlock_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_fold_chrome_surface_py["src/gui/main_tabs/fold_chrome_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_fold_tokens_surface_py["src/gui/main_tabs/fold_tokens_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_history_tab_surface_py["src/gui/main_tabs/history_tab_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_init_wizard_surface_py["src/gui/main_tabs/init_wizard_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_instance_consent_surface_py["src/gui/main_tabs/instance_consent_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_launcher_surface_py["src/gui/main_tabs/launcher_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_live_bot_window_surface_py["src/gui/main_tabs/live_bot_window_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_live_status_tab_surface_py["src/gui/main_tabs/live_status_tab_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_market_inspector_tab_surface_py["src/gui/main_tabs/market_inspector_tab_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_market_inspector_topologies_surface_py["src/gui/main_tabs/market_inspector_topologies_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_notification_spool_surface_py["src/gui/main_tabs/notification_spool_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_phantom_bots_tab_surface_py["src/gui/main_tabs/phantom_bots_tab_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_positions_held_surface_py["src/gui/main_tabs/positions_held_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_preflight_check_surface_py["src/gui/main_tabs/preflight_check_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_privacy_dot_surface_py["src/gui/main_tabs/privacy_dot_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_pulse_manager_surface_py["src/gui/main_tabs/pulse_manager_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_qt_safe_events_surface_py["src/gui/main_tabs/qt_safe_events_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_quick_routing_surface_py["src/gui/main_tabs/quick_routing_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_react_history_panel_surface_py["src/gui/main_tabs/react_history_panel_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_retired_surfaces_py["src/gui/main_tabs/retired_surfaces.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_spendable_profits_surface_py["src/gui/main_tabs/spendable_profits_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_splash_screen_surface_py["src/gui/main_tabs/splash_screen_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_start_all_progress_surface_py["src/gui/main_tabs/start_all_progress_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_status_log_surface_py["src/gui/main_tabs/status_log_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_stock_main_window_surface_py["src/gui/main_tabs/stock_main_window_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_system_status_tab_surface_py["src/gui/main_tabs/system_status_tab_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_table_cells_surface_py["src/gui/main_tabs/table_cells_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_theme_engine_surface_py["src/gui/main_tabs/theme_engine_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_tradingview_chart_surface_py["src/gui/main_tabs/tradingview_chart_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_usb_auth_widget_surface_py["src/gui/main_tabs/usb_auth_widget_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_visualizer_themes_surface_py["src/gui/main_tabs/visualizer_themes_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_widgets_package_surface_py["src/gui/main_tabs/widgets_package_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_main_tabs_wire_canvas_surface_py["src/gui/main_tabs/wire_canvas_surface.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_paper___init___py["src/gui/paper/__init__.py"]
    n_src_core_desktop_bridge_py --> n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"]
```

### src/core/emit_contracts.py

Imported by 13. Imports 1.

```mermaid
flowchart LR
    n_src_core_emit_contracts_py["src/core/emit_contracts.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_core_emit_contracts_py
    n_src_core_logging_engine_py["src/core/logging_engine.py"] --> n_src_core_emit_contracts_py
    n_src_core_notifications_py["src/core/notifications.py"] --> n_src_core_emit_contracts_py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_core_emit_contracts_py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_core_emit_contracts_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_core_emit_contracts_py
    n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"] --> n_src_core_emit_contracts_py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_core_emit_contracts_py
    n_src_trading_scrumming_reconciliation_py["src/trading/scrumming/reconciliation.py"] --> n_src_core_emit_contracts_py
    n_src_trading_scrumming_shadow_py["src/trading/scrumming/shadow.py"] --> n_src_core_emit_contracts_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_core_emit_contracts_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_core_emit_contracts_py
    n_src_trading_trade_calculator_py["src/trading/trade_calculator.py"] --> n_src_core_emit_contracts_py
    n_src_core_emit_contracts_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
```

### src/core/encryption.py

Imported by 11. Imports 3.

```mermaid
flowchart LR
    n_src_core_encryption_py["src/core/encryption.py"]
    n_main_py["main.py"] --> n_src_core_encryption_py
    n_src_core_fleet_import_py["src/core/fleet_import.py"] --> n_src_core_encryption_py
    n_src_core_state_manager_py["src/core/state_manager.py"] --> n_src_core_encryption_py
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_core_encryption_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_core_encryption_py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_core_encryption_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_core_encryption_py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_core_encryption_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_core_encryption_py
    n_src_gui_widgets_api_tester_tab_py["src/gui/widgets/api_tester_tab.py"] --> n_src_core_encryption_py
    n_tools_exchange_diagnostic_py["tools/exchange_diagnostic.py"] --> n_src_core_encryption_py
    n_src_core_encryption_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_core_encryption_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_core_encryption_py --> n_src_core_settings_py["src/core/settings.py"]
```

### src/core/event_bus.py

Imported by 21. Imports 1.

```mermaid
flowchart LR
    n_src_core_event_bus_py["src/core/event_bus.py"]
    n_main_py["main.py"] --> n_src_core_event_bus_py
    n_quarantine_src_trading_bot_manager_start_all_py["quarantine/src/trading/bot_manager_start_all.py"] --> n_src_core_event_bus_py
    n_src_core_notifications_py["src/core/notifications.py"] --> n_src_core_event_bus_py
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_core_event_bus_py
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_core_event_bus_py
    n_src_gui_main_tabs_quick_routing_surface_py["src/gui/main_tabs/quick_routing_surface.py"] --> n_src_core_event_bus_py
    n_src_gui_main_tabs_status_log_surface_py["src/gui/main_tabs/status_log_surface.py"] --> n_src_core_event_bus_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_core_event_bus_py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_core_event_bus_py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_core_event_bus_py
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] --> n_src_core_event_bus_py
    n_src_gui_start_all_progress_dialog_py["src/gui/start_all_progress_dialog.py"] --> n_src_core_event_bus_py
    n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"] --> n_src_core_event_bus_py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_core_event_bus_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_core_event_bus_py
    n_src_trading_market_cycles_py["src/trading/market_cycles.py"] --> n_src_core_event_bus_py
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_core_event_bus_py
    n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"] --> n_src_core_event_bus_py
    n_src_trading_scrumming_wire_routing_py["src/trading/scrumming/wire_routing.py"] --> n_src_core_event_bus_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_core_event_bus_py
    n_unreached_gui_live_bot_window_py["unreached/gui/live_bot_window.py"] --> n_src_core_event_bus_py
    n_src_core_event_bus_py --> n_src_core_sim_run_py["src/core/sim_run.py"]
```

### src/core/execution_discipline.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_core_execution_discipline_py["src/core/execution_discipline.py"]
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_core_execution_discipline_py
```

### src/core/feature_telemetry.py

Imported by 2. Imports 2.

```mermaid
flowchart LR
    n_src_core_feature_telemetry_py["src/core/feature_telemetry.py"]
    n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"] --> n_src_core_feature_telemetry_py
    n_tests_conftest_py["tests/conftest.py"] --> n_src_core_feature_telemetry_py
    n_src_core_feature_telemetry_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_core_feature_telemetry_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
```

### src/core/fleet_import.py

Imported by 2. Imports 4.

```mermaid
flowchart LR
    n_src_core_fleet_import_py["src/core/fleet_import.py"]
    n_main_py["main.py"] --> n_src_core_fleet_import_py
    n_src_gui_fleet_import_dialog_py["src/gui/fleet_import_dialog.py"] --> n_src_core_fleet_import_py
    n_src_core_fleet_import_py --> n_src_core_encryption_py["src/core/encryption.py"]
    n_src_core_fleet_import_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_core_fleet_import_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_core_fleet_import_py --> n_src_core_state_manager_py["src/core/state_manager.py"]
```

### src/core/fmt.py

Imported by 9. Imports 0.

```mermaid
flowchart LR
    n_src_core_fmt_py["src/core/fmt.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_core_fmt_py
    n_src_gui_live_settings_status_tab_py["src/gui/live_settings/status_tab.py"] --> n_src_core_fmt_py
    n_src_gui_main_tabs_bot_node_surface_py["src/gui/main_tabs/bot_node_surface.py"] --> n_src_core_fmt_py
    n_src_gui_main_tabs_live_status_tab_surface_py["src/gui/main_tabs/live_status_tab_surface.py"] --> n_src_core_fmt_py
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_core_fmt_py
    n_src_gui_simulator_sim_bot_detail_py["src/gui/simulator/sim_bot_detail.py"] --> n_src_core_fmt_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_core_fmt_py
    n_src_gui_visualizer_bot_node_py["src/gui/visualizer/bot_node.py"] --> n_src_core_fmt_py
    n_src_paper_paper_exchange_py["src/paper/paper_exchange.py"] --> n_src_core_fmt_py
```

### src/core/instance_guard.py

Imported by 3. Imports 4.

```mermaid
flowchart LR
    n_src_core_instance_guard_py["src/core/instance_guard.py"]
    n_main_py["main.py"] --> n_src_core_instance_guard_py
    n_src_gui_instance_consent_dialog_py["src/gui/instance_consent_dialog.py"] --> n_src_core_instance_guard_py
    n_src_trading_logo_library_py["src/trading/logo_library.py"] --> n_src_core_instance_guard_py
    n_src_core_instance_guard_py --> n_src___init___py["src/__init__.py"]
    n_src_core_instance_guard_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_core_instance_guard_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_core_instance_guard_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
```

### src/core/io_utils.py

Imported by 21. Imports 0.

```mermaid
flowchart LR
    n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_core_encryption_py["src/core/encryption.py"] --> n_src_core_io_utils_py
    n_src_core_feature_telemetry_py["src/core/feature_telemetry.py"] --> n_src_core_io_utils_py
    n_src_core_fleet_import_py["src/core/fleet_import.py"] --> n_src_core_io_utils_py
    n_src_core_instance_guard_py["src/core/instance_guard.py"] --> n_src_core_io_utils_py
    n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"] --> n_src_core_io_utils_py
    n_src_core_state_manager_py["src/core/state_manager.py"] --> n_src_core_io_utils_py
    n_src_exchange_history_start_py["src/exchange/history_start.py"] --> n_src_core_io_utils_py
    n_src_exchange_history_store_py["src/exchange/history_store.py"] --> n_src_core_io_utils_py
    n_src_exchange_price_minutes_py["src/exchange/price_minutes.py"] --> n_src_core_io_utils_py
    n_src_exchange_ytd_trade_store_py["src/exchange/ytd_trade_store.py"] --> n_src_core_io_utils_py
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_core_io_utils_py
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_core_io_utils_py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_core_io_utils_py
    n_src_trading_bot_presets_py["src/trading/bot_presets.py"] --> n_src_core_io_utils_py
    n_src_trading_capital_reservation_py["src/trading/capital_reservation.py"] --> n_src_core_io_utils_py
    n_src_trading_logo_library_py["src/trading/logo_library.py"] --> n_src_core_io_utils_py
    n_src_trading_stone_tablets_ra_fetcher_py["src/trading/stone_tablets/ra_fetcher.py"] --> n_src_core_io_utils_py
    n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"] --> n_src_core_io_utils_py
    n_src_trading_stone_tablets_storage_py["src/trading/stone_tablets/storage.py"] --> n_src_core_io_utils_py
    n_src_trading_value_record_py["src/trading/value_record.py"] --> n_src_core_io_utils_py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src_core_io_utils_py
```

### src/core/log_paths.py

Imported by 34. Imports 0.

```mermaid
flowchart LR
    n_src_core_log_paths_py["src/core/log_paths.py"]
    n_acervator_watchdog_py["acervator_watchdog.py"] --> n_src_core_log_paths_py
    n_main_py["main.py"] --> n_src_core_log_paths_py
    n_src_core_encryption_py["src/core/encryption.py"] --> n_src_core_log_paths_py
    n_src_core_feature_telemetry_py["src/core/feature_telemetry.py"] --> n_src_core_log_paths_py
    n_src_core_fleet_import_py["src/core/fleet_import.py"] --> n_src_core_log_paths_py
    n_src_core_logging_engine_py["src/core/logging_engine.py"] --> n_src_core_log_paths_py
    n_src_core_signal_contract_py["src/core/signal_contract.py"] --> n_src_core_log_paths_py
    n_src_core_state_manager_py["src/core/state_manager.py"] --> n_src_core_log_paths_py
    n_src_exchange_api_logger_py["src/exchange/api_logger.py"] --> n_src_core_log_paths_py
    n_src_exchange_history_start_py["src/exchange/history_start.py"] --> n_src_core_log_paths_py
    n_src_exchange_history_store_py["src/exchange/history_store.py"] --> n_src_core_log_paths_py
    n_src_exchange_price_minutes_py["src/exchange/price_minutes.py"] --> n_src_core_log_paths_py
    n_src_exchange_ytd_trade_store_py["src/exchange/ytd_trade_store.py"] --> n_src_core_log_paths_py
    n_src_gui_fleet_import_dialog_py["src/gui/fleet_import_dialog.py"] --> n_src_core_log_paths_py
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src_core_log_paths_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_core_log_paths_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_core_log_paths_py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_core_log_paths_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_core_log_paths_py
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_core_log_paths_py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_core_log_paths_py
    n_src_simulator_gate_log_source_py["src/simulator/gate_log_source.py"] --> n_src_core_log_paths_py
    n_src_simulator_holding_replay_py["src/simulator/holding_replay.py"] --> n_src_core_log_paths_py
    n_src_simulator_live_run_py["src/simulator/live_run.py"] --> n_src_core_log_paths_py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src_core_log_paths_py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_core_log_paths_py
    n_src_simulator_ytd_trade_source_py["src/simulator/ytd_trade_source.py"] --> n_src_core_log_paths_py
    n_src_trading_bot_presets_py["src/trading/bot_presets.py"] --> n_src_core_log_paths_py
    n_src_trading_live_log_reader_py["src/trading/live_log_reader.py"] --> n_src_core_log_paths_py
    n_src_trading_scrumming_restart_restore_py["src/trading/scrumming/restart_restore.py"] --> n_src_core_log_paths_py
    n_src_trading_value_record_py["src/trading/value_record.py"] --> n_src_core_log_paths_py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src_core_log_paths_py
    n_tools_capture_live_baseline_py["tools/capture_live_baseline.py"] --> n_src_core_log_paths_py
    n_unreached_core_version_sweep_py["unreached/core/version_sweep.py"] --> n_src_core_log_paths_py
```

### src/core/logging_engine.py

Imported by 4. Imports 8.

```mermaid
flowchart LR
    n_src_core_logging_engine_py["src/core/logging_engine.py"]
    n_main_py["main.py"] --> n_src_core_logging_engine_py
    n_src_exchange_api_logger_py["src/exchange/api_logger.py"] --> n_src_core_logging_engine_py
    n_src_simulator_live_run_py["src/simulator/live_run.py"] --> n_src_core_logging_engine_py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_core_logging_engine_py
    n_src_core_logging_engine_py --> n_src___init___py["src/__init__.py"]
    n_src_core_logging_engine_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_core_logging_engine_py --> n_src_core_emit_contracts_py["src/core/emit_contracts.py"]
    n_src_core_logging_engine_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_core_logging_engine_py --> n_src_core_sim_run_py["src/core/sim_run.py"]
    n_src_core_logging_engine_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_core_logging_engine_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_core_logging_engine_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
```

### src/core/notifications.py

Imported by 11. Imports 10.

```mermaid
flowchart LR
    n_src_core_notifications_py["src/core/notifications.py"]
    n_main_py["main.py"] --> n_src_core_notifications_py
    n_src_exchange_api_logger_py["src/exchange/api_logger.py"] --> n_src_core_notifications_py
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_core_notifications_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_core_notifications_py
    n_src_simulator_live_run_py["src/simulator/live_run.py"] --> n_src_core_notifications_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_core_notifications_py
    n_src_trading_market_inspector_py["src/trading/market_inspector.py"] --> n_src_core_notifications_py
    n_src_trading_scrumming_circuit_breakers_py["src/trading/scrumming/circuit_breakers.py"] --> n_src_core_notifications_py
    n_src_trading_scrumming_execution_py["src/trading/scrumming/execution.py"] --> n_src_core_notifications_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_core_notifications_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_core_notifications_py
    n_src_core_notifications_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_core_notifications_py --> n_src_core_emit_contracts_py["src/core/emit_contracts.py"]
    n_src_core_notifications_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_core_notifications_py --> n_src_core_safe_url_py["src/core/safe_url.py"]
    n_src_core_notifications_py --> n_src_core_sim_run_py["src/core/sim_run.py"]
    n_src_core_notifications_py --> n_src_core_sms_engine_py["src/core/sms_engine.py"]
    n_src_core_notifications_py --> n_src_core_sound_engine_py["src/core/sound_engine.py"]
    n_src_core_notifications_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_core_notifications_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_core_notifications_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
```

### src/core/price_age.py

Imported by 14. Imports 3.

```mermaid
flowchart LR
    n_src_core_price_age_py["src/core/price_age.py"]
    n_main_py["main.py"] --> n_src_core_price_age_py
    n_src_core_settings_py["src/core/settings.py"] --> n_src_core_price_age_py
    n_src_exchange_base_py["src/exchange/base.py"] --> n_src_core_price_age_py
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_core_price_age_py
    n_src_exchange_data_pool_py["src/exchange/data_pool.py"] --> n_src_core_price_age_py
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_core_price_age_py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_core_price_age_py
    n_src_gui_main_tabs_table_cells_surface_py["src/gui/main_tabs/table_cells_surface.py"] --> n_src_core_price_age_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_core_price_age_py
    n_src_gui_table_cells_py["src/gui/table_cells.py"] --> n_src_core_price_age_py
    n_src_simulator_tablet_venue_py["src/simulator/tablet_venue.py"] --> n_src_core_price_age_py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src_core_price_age_py
    n_src_trading_container_order_watch_py["src/trading/container/order_watch.py"] --> n_src_core_price_age_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_core_price_age_py
    n_src_core_price_age_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_core_price_age_py --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_core_price_age_py --> n_src_exchange_fetch_stall_py["src/exchange/fetch_stall.py"]
```

### src/core/privacy_mask_registry.py

Imported by 20. Imports 1.

```mermaid
flowchart LR
    n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_main_tabs_dashboard_stat_card_surface_py["src/gui/main_tabs/dashboard_stat_card_surface.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_main_tabs_privacy_dot_surface_py["src/gui/main_tabs/privacy_dot_surface.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_main_tabs_privacy_slot_py["src/gui/main_tabs/privacy_slot.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_main_tabs_spendable_profits_surface_py["src/gui/main_tabs/spendable_profits_surface.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_paper_paper_exchange_tab_py["src/gui/paper/paper_exchange_tab.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_paper_paper_indicator_panel_py["src/gui/paper/paper_indicator_panel.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_simulator_sim_indicator_panel_py["src/gui/simulator/sim_indicator_panel.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_visualizer_privacy_py["src/gui/visualizer/privacy.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_widgets_dashboard_stat_card_py["src/gui/widgets/dashboard_stat_card.py"] --> n_src_core_privacy_mask_registry_py
    n_src_gui_widgets_privacy_dot_py["src/gui/widgets/privacy_dot.py"] --> n_src_core_privacy_mask_registry_py
    n_tests_conftest_py["tests/conftest.py"] --> n_src_core_privacy_mask_registry_py
    n_src_core_privacy_mask_registry_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
```

### src/core/retry.py

Imported by 5. Imports 0.

```mermaid
flowchart LR
    n_src_core_retry_py["src/core/retry.py"]
    n_src_core_trade_historian_py["src/core/trade_historian.py"] --> n_src_core_retry_py
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_core_retry_py
    n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"] --> n_src_core_retry_py
    n_src_trading_stone_tablets_ra_fetcher_py["src/trading/stone_tablets/ra_fetcher.py"] --> n_src_core_retry_py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src_core_retry_py
```

### src/core/safe_url.py

Imported by 21. Imports 0.

```mermaid
flowchart LR
    n_src_core_safe_url_py["src/core/safe_url.py"]
    n_src_core_asset_logos_py["src/core/asset_logos.py"] --> n_src_core_safe_url_py
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_core_safe_url_py
    n_src_core_notifications_py["src/core/notifications.py"] --> n_src_core_safe_url_py
    n_src_core_sms_engine_py["src/core/sms_engine.py"] --> n_src_core_safe_url_py
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_core_safe_url_py
    n_src_exchange_crypto_assets_py["src/exchange/crypto_assets.py"] --> n_src_core_safe_url_py
    n_src_exchange_public_market_py["src/exchange/public_market.py"] --> n_src_core_safe_url_py
    n_src_gui_crypto_news_ticker_py["src/gui/crypto_news_ticker.py"] --> n_src_core_safe_url_py
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_core_safe_url_py
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] --> n_src_core_safe_url_py
    n_src_gui_widgets_api_tester_tab_py["src/gui/widgets/api_tester_tab.py"] --> n_src_core_safe_url_py
    n_src_stocks_robinhood_broker_py["src/stocks/robinhood_broker.py"] --> n_src_core_safe_url_py
    n_src_trading_ata_asset_maps_py["src/trading/ata_asset_maps.py"] --> n_src_core_safe_url_py
    n_src_trading_ata_spm_send_py["src/trading/ata_spm_send.py"] --> n_src_core_safe_url_py
    n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"] --> n_src_core_safe_url_py
    n_src_trading_logo_library_py["src/trading/logo_library.py"] --> n_src_core_safe_url_py
    n_src_trading_stone_tablets_ra_fetcher_py["src/trading/stone_tablets/ra_fetcher.py"] --> n_src_core_safe_url_py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src_core_safe_url_py
    n_tools_exchange_diagnostic_py["tools/exchange_diagnostic.py"] --> n_src_core_safe_url_py
    n_unreached_exchange_market_data_py["unreached/exchange/market_data.py"] --> n_src_core_safe_url_py
    n_unreached_gui_react_crypto_news_ticker_py["unreached/gui/react_crypto_news_ticker.py"] --> n_src_core_safe_url_py
```

### src/core/settings.py

Imported by 24. Imports 3.

```mermaid
flowchart LR
    n_src_core_settings_py["src/core/settings.py"]
    n_main_py["main.py"] --> n_src_core_settings_py
    n_src_core_encryption_py["src/core/encryption.py"] --> n_src_core_settings_py
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_core_settings_py
    n_src_gui_live_settings_phantom_bots_tab_py["src/gui/live_settings/phantom_bots_tab.py"] --> n_src_core_settings_py
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"] --> n_src_core_settings_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_core_settings_py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_core_settings_py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_core_settings_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_core_settings_py
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src_core_settings_py
    n_src_gui_paper_paper_bot_wizard_surface_py["src/gui/paper/paper_bot_wizard_surface.py"] --> n_src_core_settings_py
    n_src_gui_paper_paper_phantom_bots_tab_py["src/gui/paper/paper_phantom_bots_tab.py"] --> n_src_core_settings_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_core_settings_py
    n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"] --> n_src_core_settings_py
    n_src_gui_simulator_sim_bot_wizard_surface_py["src/gui/simulator/sim_bot_wizard_surface.py"] --> n_src_core_settings_py
    n_src_gui_simulator_sim_phantom_bots_tab_py["src/gui/simulator/sim_phantom_bots_tab.py"] --> n_src_core_settings_py
    n_src_gui_theme_engine_py["src/gui/theme_engine.py"] --> n_src_core_settings_py
    n_src_trading_bot_presets_py["src/trading/bot_presets.py"] --> n_src_core_settings_py
    n_src_trading_container_config_py["src/trading/container/config.py"] --> n_src_core_settings_py
    n_src_trading_live_monitor_py["src/trading/live_monitor.py"] --> n_src_core_settings_py
    n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"] --> n_src_core_settings_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_core_settings_py
    n_src_trading_ta_engine_py["src/trading/ta_engine.py"] --> n_src_core_settings_py
    n_tools_capture_screen_figure_py["tools/capture_screen_figure.py"] --> n_src_core_settings_py
    n_src_core_settings_py --> n_src_core_price_age_py["src/core/price_age.py"]
    n_src_core_settings_py --> n_src_core_sms_engine_py["src/core/sms_engine.py"]
    n_src_core_settings_py --> n_src_core_sound_engine_py["src/core/sound_engine.py"]
```

### src/core/signal_contract.py

Imported by 39. Imports 1.

```mermaid
flowchart LR
    n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_main_py["main.py"] --> n_src_core_signal_contract_py
    n_src_core_emit_contracts_py["src/core/emit_contracts.py"] --> n_src_core_signal_contract_py
    n_src_core_instance_guard_py["src/core/instance_guard.py"] --> n_src_core_signal_contract_py
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_core_signal_contract_py
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_core_signal_contract_py
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src_core_signal_contract_py
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_core_signal_contract_py
    n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"] --> n_src_core_signal_contract_py
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_core_signal_contract_py
    n_src_gui_main_tabs_notify_stub_py["src/gui/main_tabs/notify_stub.py"] --> n_src_core_signal_contract_py
    n_src_gui_main_tabs_privacy_slot_py["src/gui/main_tabs/privacy_slot.py"] --> n_src_core_signal_contract_py
    n_src_gui_main_tabs_system_status_tab_surface_py["src/gui/main_tabs/system_status_tab_surface.py"] --> n_src_core_signal_contract_py
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_core_signal_contract_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_core_signal_contract_py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_core_signal_contract_py
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src_core_signal_contract_py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_core_signal_contract_py
    n_src_gui_qt_system_status_tab_py["src/gui/qt_system_status_tab.py"] --> n_src_core_signal_contract_py
    n_src_gui_react_charts_tab_py["src/gui/react_charts_tab.py"] --> n_src_core_signal_contract_py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_core_signal_contract_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_core_signal_contract_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_core_signal_contract_py
    n_src_gui_widgets_api_tester_tab_py["src/gui/widgets/api_tester_tab.py"] --> n_src_core_signal_contract_py
    n_src_gui_widgets_exchange_tab_py["src/gui/widgets/exchange_tab.py"] --> n_src_core_signal_contract_py
    n_src_gui_widgets_status_log_py["src/gui/widgets/status_log.py"] --> n_src_core_signal_contract_py
    n_src_gui_widgets_trade_charts_tab_py["src/gui/widgets/trade_charts_tab.py"] --> n_src_core_signal_contract_py
    n_src_simulator_back_test_py["src/simulator/back_test.py"] --> n_src_core_signal_contract_py
    n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"] --> n_src_core_signal_contract_py
    n_src_simulator_sim_bus_py["src/simulator/sim_bus.py"] --> n_src_core_signal_contract_py
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_core_signal_contract_py
    n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"] --> n_src_core_signal_contract_py
    n_src_trading_ata_spm_send_py["src/trading/ata_spm_send.py"] --> n_src_core_signal_contract_py
    n_src_trading_ata_venue_folders_py["src/trading/ata_venue_folders.py"] --> n_src_core_signal_contract_py
    n_src_trading_scrumming_capital_reservation_mixin_py["src/trading/scrumming/capital_reservation_mixin.py"] --> n_src_core_signal_contract_py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src_core_signal_contract_py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src_core_signal_contract_py
    n_src_trading_smart_wire_py["src/trading/smart_wire.py"] --> n_src_core_signal_contract_py
    n_src_trading_ta_engine_py["src/trading/ta_engine.py"] --> n_src_core_signal_contract_py
    n_tools_capture_live_baseline_py["tools/capture_live_baseline.py"] --> n_src_core_signal_contract_py
    n_src_core_signal_contract_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
```

### src/core/sim_run.py

Imported by 11. Imports 0.

```mermaid
flowchart LR
    n_src_core_sim_run_py["src/core/sim_run.py"]
    n_src_core_event_bus_py["src/core/event_bus.py"] --> n_src_core_sim_run_py
    n_src_core_logging_engine_py["src/core/logging_engine.py"] --> n_src_core_sim_run_py
    n_src_core_notifications_py["src/core/notifications.py"] --> n_src_core_sim_run_py
    n_src_exchange_fleet_clock_py["src/exchange/fleet_clock.py"] --> n_src_core_sim_run_py
    n_src_exchange_history_store_py["src/exchange/history_store.py"] --> n_src_core_sim_run_py
    n_src_exchange_idempotency_py["src/exchange/idempotency.py"] --> n_src_core_sim_run_py
    n_src_exchange_market_pairs_scout_py["src/exchange/market_pairs_scout.py"] --> n_src_core_sim_run_py
    n_src_simulator_live_run_py["src/simulator/live_run.py"] --> n_src_core_sim_run_py
    n_src_trading_capital_reservation_py["src/trading/capital_reservation.py"] --> n_src_core_sim_run_py
    n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"] --> n_src_core_sim_run_py
    n_src_trading_wallet_reservations_py["src/trading/wallet_reservations.py"] --> n_src_core_sim_run_py
```

### src/core/sms_engine.py

Imported by 6. Imports 5.

```mermaid
flowchart LR
    n_src_core_sms_engine_py["src/core/sms_engine.py"]
    n_main_py["main.py"] --> n_src_core_sms_engine_py
    n_src_core_notifications_py["src/core/notifications.py"] --> n_src_core_sms_engine_py
    n_src_core_settings_py["src/core/settings.py"] --> n_src_core_sms_engine_py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_core_sms_engine_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_core_sms_engine_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_core_sms_engine_py
    n_src_core_sms_engine_py --> n_src_core_safe_url_py["src/core/safe_url.py"]
    n_src_core_sms_engine_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_core_sms_engine_py --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_core_sms_engine_py --> n_src_exchange_fleet_clock_py["src/exchange/fleet_clock.py"]
    n_src_core_sms_engine_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
```

### src/core/sound_engine.py

Imported by 9. Imports 0.

```mermaid
flowchart LR
    n_src_core_sound_engine_py["src/core/sound_engine.py"]
    n_main_py["main.py"] --> n_src_core_sound_engine_py
    n_src_core_notifications_py["src/core/notifications.py"] --> n_src_core_sound_engine_py
    n_src_core_settings_py["src/core/settings.py"] --> n_src_core_sound_engine_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_core_sound_engine_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_core_sound_engine_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_core_sound_engine_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_core_sound_engine_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_core_sound_engine_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_core_sound_engine_py
```

### src/core/state_manager.py

Imported by 14. Imports 3.

```mermaid
flowchart LR
    n_src_core_state_manager_py["src/core/state_manager.py"]
    n_main_py["main.py"] --> n_src_core_state_manager_py
    n_src_core_fleet_import_py["src/core/fleet_import.py"] --> n_src_core_state_manager_py
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_core_state_manager_py
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_core_state_manager_py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_core_state_manager_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_core_state_manager_py
    n_src_gui_main_tabs_quick_routing_surface_py["src/gui/main_tabs/quick_routing_surface.py"] --> n_src_core_state_manager_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_core_state_manager_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_core_state_manager_py
    n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"] --> n_src_core_state_manager_py
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_core_state_manager_py
    n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"] --> n_src_core_state_manager_py
    n_src_trading_container_restore_py["src/trading/container/restore.py"] --> n_src_core_state_manager_py
    n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"] --> n_src_core_state_manager_py
    n_src_core_state_manager_py --> n_src_core_encryption_py["src/core/encryption.py"]
    n_src_core_state_manager_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_core_state_manager_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
```

### src/core/tick_driver.py

Imported by 2. Imports 0.

```mermaid
flowchart LR
    n_src_core_tick_driver_py["src/core/tick_driver.py"]
    n_main_py["main.py"] --> n_src_core_tick_driver_py
    n_src_exchange_data_pool_py["src/exchange/data_pool.py"] --> n_src_core_tick_driver_py
```

### src/core/trade_historian.py

Imported by 2. Imports 8.

```mermaid
flowchart LR
    n_src_core_trade_historian_py["src/core/trade_historian.py"]
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src_core_trade_historian_py
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src_core_trade_historian_py
    n_src_core_trade_historian_py --> n_src___init___py["src/__init__.py"]
    n_src_core_trade_historian_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_core_trade_historian_py --> n_src_core_retry_py["src/core/retry.py"]
    n_src_core_trade_historian_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_core_trade_historian_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_core_trade_historian_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_core_trade_historian_py --> n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"]
    n_src_core_trade_historian_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
```

### src/core/usb_auth.py

Imported by 1. Imports 0. Run by 1.

```mermaid
flowchart LR
    n_src_core_usb_auth_py["src/core/usb_auth.py"]
    n_deploy_kiosk_systemd_acervator_preflight_sh["deploy/kiosk/systemd/acervator-preflight.sh"] -->|runs| n_src_core_usb_auth_py
    n_unreached_gui_usb_auth_widget_py["unreached/gui/usb_auth_widget.py"] --> n_src_core_usb_auth_py
```
