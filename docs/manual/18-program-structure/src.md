# Structure Map of src

Reference. One chart for each of the 3 Python modules in `src/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/__init__.py

Imported by 241. Imports 1.

```mermaid
flowchart LR
    n_src___init___py["src/__init__.py"]
    n_Qt_BUILD_py["Qt_BUILD.py"] --> n_src___init___py
    n_Qt_MAC_BUILD_py["Qt_MAC_BUILD.py"] --> n_src___init___py
    n_React_BUILD_py["React_BUILD.py"] --> n_src___init___py
    n_React_MAC_BUILD_py["React_MAC_BUILD.py"] --> n_src___init___py
    n_acervator_watchdog_py["acervator_watchdog.py"] --> n_src___init___py
    n_dev_harness_harness_check_release_readiness_py["dev_harness/harness/check_release_readiness.py"] --> n_src___init___py
    n_dev_harness_harness_decision_diff_py["dev_harness/harness/decision_diff.py"] --> n_src___init___py
    n_dev_harness_harness_gui_archetype_py["dev_harness/harness/gui_archetype.py"] --> n_src___init___py
    n_main_py["main.py"] --> n_src___init___py
    n_quarantine_src_trading_bot_manager_start_all_py["quarantine/src/trading/bot_manager_start_all.py"] --> n_src___init___py
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src___init___py
    n_src_core_instance_guard_py["src/core/instance_guard.py"] --> n_src___init___py
    n_src_core_logging_engine_py["src/core/logging_engine.py"] --> n_src___init___py
    n_src_core_trade_historian_py["src/core/trade_historian.py"] --> n_src___init___py
    n_src_exchange_api_logger_py["src/exchange/api_logger.py"] --> n_src___init___py
    n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"] --> n_src___init___py
    n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"] --> n_src___init___py
    n_src_exchange_history_read_contract_py["src/exchange/history_read_contract.py"] --> n_src___init___py
    n_src_exchange_history_start_py["src/exchange/history_start.py"] --> n_src___init___py
    n_src_exchange_history_store_py["src/exchange/history_store.py"] --> n_src___init___py
    n_src_exchange_history_surface_py["src/exchange/history_surface.py"] --> n_src___init___py
    n_src_exchange_ytd_trade_store_py["src/exchange/ytd_trade_store.py"] --> n_src___init___py
    n_src_gui_alerts_tab_py["src/gui/alerts_tab.py"] --> n_src___init___py
    n_src_gui_audio_suite_py["src/gui/audio_suite.py"] --> n_src___init___py
    n_src_gui_bar_gradient_py["src/gui/bar_gradient.py"] --> n_src___init___py
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src___init___py
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src___init___py
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src___init___py
    n_src_gui_fleet_import_dialog_py["src/gui/fleet_import_dialog.py"] --> n_src___init___py
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src___init___py
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src___init___py
    n_src_gui_instance_consent_dialog_py["src/gui/instance_consent_dialog.py"] --> n_src___init___py
    n_src_gui_live_settings_bot_swarm_tab_py["src/gui/live_settings/bot_swarm_tab.py"] --> n_src___init___py
    n_src_gui_live_settings_denom_rows_py["src/gui/live_settings/denom_rows.py"] --> n_src___init___py
    n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"] --> n_src___init___py
    n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"] --> n_src___init___py
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src___init___py
    n_src_gui_live_settings_market_inspector_tab_py["src/gui/live_settings/market_inspector_tab.py"] --> n_src___init___py
    n_src_gui_live_settings_phantom_bots_tab_py["src/gui/live_settings/phantom_bots_tab.py"] --> n_src___init___py
    n_src_gui_live_settings_positions_held_tab_py["src/gui/live_settings/positions_held_tab.py"] --> n_src___init___py
    n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"] --> n_src___init___py
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src___init___py
    n_src_gui_live_settings_status_tab_py["src/gui/live_settings/status_tab.py"] --> n_src___init___py
    n_src_gui_main_tabs_alerts_tab_surface_py["src/gui/main_tabs/alerts_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_analytics_tab_surface_py["src/gui/main_tabs/analytics_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_api_tester_tab_surface_py["src/gui/main_tabs/api_tester_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_audio_suite_surface_py["src/gui/main_tabs/audio_suite_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_bot_live_settings_surface_py["src/gui/main_tabs/bot_live_settings_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_bot_swarm_tab_surface_py["src/gui/main_tabs/bot_swarm_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_buy_confirmation_surface_py["src/gui/main_tabs/buy_confirmation_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_class_filter_tab_py["src/gui/main_tabs/class_filter_tab.py"] --> n_src___init___py
    n_src_gui_main_tabs_console_log_handler_py["src/gui/main_tabs/console_log_handler.py"] --> n_src___init___py
    n_src_gui_main_tabs_console_log_surface_py["src/gui/main_tabs/console_log_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_console_tab_py["src/gui/main_tabs/console_tab.py"] --> n_src___init___py
    n_src_gui_main_tabs_console_tab_surface_py["src/gui/main_tabs/console_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_dashboard_stat_card_surface_py["src/gui/main_tabs/dashboard_stat_card_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_design_system_surface_py["src/gui/main_tabs/design_system_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_empty_tabs_py["src/gui/main_tabs/empty_tabs.py"] --> n_src___init___py
    n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_extractor_bot_table_surface_py["src/gui/main_tabs/extractor_bot_table_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_fleet_unlock_surface_py["src/gui/main_tabs/fleet_unlock_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_fold_chrome_surface_py["src/gui/main_tabs/fold_chrome_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_header_strip_py["src/gui/main_tabs/header_strip.py"] --> n_src___init___py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_history_tab_surface_py["src/gui/main_tabs/history_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_instance_consent_surface_py["src/gui/main_tabs/instance_consent_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_journal_tab_surface_py["src/gui/main_tabs/journal_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_launcher_surface_py["src/gui/main_tabs/launcher_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_live_status_tab_surface_py["src/gui/main_tabs/live_status_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_market_inspector_tab_surface_py["src/gui/main_tabs/market_inspector_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_notification_spool_surface_py["src/gui/main_tabs/notification_spool_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_notify_stub_py["src/gui/main_tabs/notify_stub.py"] --> n_src___init___py
    n_src_gui_main_tabs_phantom_bots_tab_surface_py["src/gui/main_tabs/phantom_bots_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_positions_held_surface_py["src/gui/main_tabs/positions_held_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_privacy_dot_surface_py["src/gui/main_tabs/privacy_dot_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_quick_routing_surface_py["src/gui/main_tabs/quick_routing_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_react_history_panel_surface_py["src/gui/main_tabs/react_history_panel_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_risk_tab_surface_py["src/gui/main_tabs/risk_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_simulator_tab_py["src/gui/main_tabs/simulator_tab.py"] --> n_src___init___py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_spendable_profits_surface_py["src/gui/main_tabs/spendable_profits_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_splash_screen_painter_py["src/gui/main_tabs/splash_screen_painter.py"] --> n_src___init___py
    n_src_gui_main_tabs_splash_screen_surface_py["src/gui/main_tabs/splash_screen_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_start_all_progress_surface_py["src/gui/main_tabs/start_all_progress_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_status_log_surface_py["src/gui/main_tabs/status_log_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_stock_main_window_surface_py["src/gui/main_tabs/stock_main_window_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_system_status_tab_surface_py["src/gui/main_tabs/system_status_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_table_cells_surface_py["src/gui/main_tabs/table_cells_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_theme_engine_surface_py["src/gui/main_tabs/theme_engine_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src___init___py
    n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_venue_tree_py["src/gui/main_tabs/venue_tree.py"] --> n_src___init___py
    n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_widgets_package_surface_py["src/gui/main_tabs/widgets_package_surface.py"] --> n_src___init___py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src___init___py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src___init___py
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src___init___py
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src___init___py
    n_src_gui_paper_paper_bot_swarm_tab_py["src/gui/paper/paper_bot_swarm_tab.py"] --> n_src___init___py
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src___init___py
    n_src_gui_paper_paper_exchange_tab_py["src/gui/paper/paper_exchange_tab.py"] --> n_src___init___py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src___init___py
    n_src_gui_paper_paper_indicator_panel_py["src/gui/paper/paper_indicator_panel.py"] --> n_src___init___py
    n_src_gui_paper_paper_market_inspector_tab_py["src/gui/paper/paper_market_inspector_tab.py"] --> n_src___init___py
    n_src_gui_paper_paper_phantom_bots_tab_py["src/gui/paper/paper_phantom_bots_tab.py"] --> n_src___init___py
    n_src_gui_paper_paper_positions_held_tab_py["src/gui/paper/paper_positions_held_tab.py"] --> n_src___init___py
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] --> n_src___init___py
    n_src_gui_paper_paper_react_bot_wizard_py["src/gui/paper/paper_react_bot_wizard.py"] --> n_src___init___py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src___init___py
    n_src_gui_paper_paper_settings_tab_py["src/gui/paper/paper_settings_tab.py"] --> n_src___init___py
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"] --> n_src___init___py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src___init___py
    n_src_gui_qt_system_status_tab_py["src/gui/qt_system_status_tab.py"] --> n_src___init___py
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] --> n_src___init___py
    n_src_gui_react_charts_tab_py["src/gui/react_charts_tab.py"] --> n_src___init___py
    n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"] --> n_src___init___py
    n_src_gui_react_history_tab_py["src/gui/react_history_tab.py"] --> n_src___init___py
    n_src_gui_react_market_inspector_tab_py["src/gui/react_market_inspector_tab.py"] --> n_src___init___py
    n_src_gui_react_system_status_tab_py["src/gui/react_system_status_tab.py"] --> n_src___init___py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src___init___py
    n_src_gui_simulator_sim_bot_detail_py["src/gui/simulator/sim_bot_detail.py"] --> n_src___init___py
    n_src_gui_simulator_sim_bot_swarm_tab_py["src/gui/simulator/sim_bot_swarm_tab.py"] --> n_src___init___py
    n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"] --> n_src___init___py
    n_src_gui_simulator_sim_exchange_tab_py["src/gui/simulator/sim_exchange_tab.py"] --> n_src___init___py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src___init___py
    n_src_gui_simulator_sim_indicator_panel_py["src/gui/simulator/sim_indicator_panel.py"] --> n_src___init___py
    n_src_gui_simulator_sim_market_inspector_tab_py["src/gui/simulator/sim_market_inspector_tab.py"] --> n_src___init___py
    n_src_gui_simulator_sim_phantom_bots_tab_py["src/gui/simulator/sim_phantom_bots_tab.py"] --> n_src___init___py
    n_src_gui_simulator_sim_positions_held_tab_py["src/gui/simulator/sim_positions_held_tab.py"] --> n_src___init___py
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] --> n_src___init___py
    n_src_gui_simulator_sim_react_bot_wizard_py["src/gui/simulator/sim_react_bot_wizard.py"] --> n_src___init___py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src___init___py
    n_src_gui_simulator_sim_settings_tab_py["src/gui/simulator/sim_settings_tab.py"] --> n_src___init___py
    n_src_gui_simulator_sim_stack_tranches_tab_py["src/gui/simulator/sim_stack_tranches_tab.py"] --> n_src___init___py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src___init___py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src___init___py
    n_src_gui_simulator_tab_py["src/gui/simulator_tab.py"] --> n_src___init___py
    n_src_gui_start_all_progress_dialog_py["src/gui/start_all_progress_dialog.py"] --> n_src___init___py
    n_src_gui_table_cells_py["src/gui/table_cells.py"] --> n_src___init___py
    n_src_gui_trade_calculator_dialog_py["src/gui/trade_calculator_dialog.py"] --> n_src___init___py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src___init___py
    n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"] --> n_src___init___py
    n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"] --> n_src___init___py
    n_src_gui_widgets_api_tester_tab_py["src/gui/widgets/api_tester_tab.py"] --> n_src___init___py
    n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"] --> n_src___init___py
    n_src_gui_widgets_conf_cell_bar_py["src/gui/widgets/conf_cell_bar.py"] --> n_src___init___py
    n_src_gui_widgets_dashboard_stat_card_py["src/gui/widgets/dashboard_stat_card.py"] --> n_src___init___py
    n_src_gui_widgets_exchange_tab_py["src/gui/widgets/exchange_tab.py"] --> n_src___init___py
    n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"] --> n_src___init___py
    n_src_gui_widgets_notification_spool_py["src/gui/widgets/notification_spool.py"] --> n_src___init___py
    n_src_gui_widgets_privacy_dot_py["src/gui/widgets/privacy_dot.py"] --> n_src___init___py
    n_src_gui_widgets_status_log_py["src/gui/widgets/status_log.py"] --> n_src___init___py
    n_src_gui_widgets_trade_charts_tab_py["src/gui/widgets/trade_charts_tab.py"] --> n_src___init___py
    n_src_gui_widgets_zone_timing_row_py["src/gui/widgets/zone_timing_row.py"] --> n_src___init___py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src___init___py
    n_src_simulator_clone__variant_py["src/simulator/clone/_variant.py"] --> n_src___init___py
    n_src_simulator_clone_core_encryption_py["src/simulator/clone/core/encryption.py"] --> n_src___init___py
    n_src_simulator_clone_core_feature_telemetry_py["src/simulator/clone/core/feature_telemetry.py"] --> n_src___init___py
    n_src_simulator_clone_core_log_paths_py["src/simulator/clone/core/log_paths.py"] --> n_src___init___py
    n_src_simulator_clone_core_notifications_py["src/simulator/clone/core/notifications.py"] --> n_src___init___py
    n_src_simulator_clone_core_safe_url_py["src/simulator/clone/core/safe_url.py"] --> n_src___init___py
    n_src_simulator_clone_core_settings_py["src/simulator/clone/core/settings.py"] --> n_src___init___py
    n_src_simulator_clone_core_sms_engine_py["src/simulator/clone/core/sms_engine.py"] --> n_src___init___py
    n_src_simulator_clone_core_sound_engine_py["src/simulator/clone/core/sound_engine.py"] --> n_src___init___py
    n_src_simulator_clone_exchange_api_load_monitor_py["src/simulator/clone/exchange/api_load_monitor.py"] --> n_src___init___py
    n_src_simulator_clone_exchange_api_logger_py["src/simulator/clone/exchange/api_logger.py"] --> n_src___init___py
    n_src_simulator_clone_exchange_ccxt_connector_py["src/simulator/clone/exchange/ccxt_connector.py"] --> n_src___init___py
    n_src_simulator_clone_exchange_credential_state_py["src/simulator/clone/exchange/credential_state.py"] --> n_src___init___py
    n_src_simulator_clone_exchange_data_pool_py["src/simulator/clone/exchange/data_pool.py"] --> n_src___init___py
    n_src_simulator_clone_exchange_market_pairs_scout_py["src/simulator/clone/exchange/market_pairs_scout.py"] --> n_src___init___py
    n_src_simulator_clone_exchange_market_rules_store_py["src/simulator/clone/exchange/market_rules_store.py"] --> n_src___init___py
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py["src/simulator/clone/gui/main_tabs/native_chart_surface.py"] --> n_src___init___py
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src___init___py
    n_src_simulator_clone_trading_ata_post_paths_py["src/simulator/clone/trading/ata_post_paths.py"] --> n_src___init___py
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src___init___py
    n_src_simulator_clone_trading_ata_spm_push_py["src/simulator/clone/trading/ata_spm_push.py"] --> n_src___init___py
    n_src_simulator_clone_trading_ata_venue_folders_py["src/simulator/clone/trading/ata_venue_folders.py"] --> n_src___init___py
    n_src_simulator_clone_trading_capital_reservation_py["src/simulator/clone/trading/capital_reservation.py"] --> n_src___init___py
    n_src_simulator_clone_trading_live_monitor_py["src/simulator/clone/trading/live_monitor.py"] --> n_src___init___py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src___init___py
    n_src_simulator_clone_trading_stone_tablets_fetcher_py["src/simulator/clone/trading/stone_tablets/fetcher.py"] --> n_src___init___py
    n_src_simulator_clone_trading_stone_tablets_ra_paths_py["src/simulator/clone/trading/stone_tablets/ra_paths.py"] --> n_src___init___py
    n_src_simulator_clone_trading_stone_tablets_storage_py["src/simulator/clone/trading/stone_tablets/storage.py"] --> n_src___init___py
    n_src_simulator_frozen_run_hook_py["src/simulator/frozen_run_hook.py"] --> n_src___init___py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src___init___py
    n_src_simulator_run_process_py["src/simulator/run_process.py"] --> n_src___init___py
    n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"] --> n_src___init___py
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src___init___py
    n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"] --> n_src___init___py
    n_src_trading_ata_spm_send_py["src/trading/ata_spm_send.py"] --> n_src___init___py
    n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"] --> n_src___init___py
    n_src_trading_ata_venue_folders_py["src/trading/ata_venue_folders.py"] --> n_src___init___py
    n_src_trading_container_restore_py["src/trading/container/restore.py"] --> n_src___init___py
    n_src_trading_live_log_reader_py["src/trading/live_log_reader.py"] --> n_src___init___py
    n_src_trading_live_monitor_py["src/trading/live_monitor.py"] --> n_src___init___py
    n_src_trading_order_pairing_py["src/trading/order_pairing.py"] --> n_src___init___py
    n_src_trading_scrumming_capital_reservation_mixin_py["src/trading/scrumming/capital_reservation_mixin.py"] --> n_src___init___py
    n_src_trading_scrumming_tick_phases_py["src/trading/scrumming/tick_phases.py"] --> n_src___init___py
    n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"] --> n_src___init___py
    n_src_trading_smart_wire_py["src/trading/smart_wire.py"] --> n_src___init___py
    n_src_trading_stone_tablets_fetcher_py["src/trading/stone_tablets/fetcher.py"] --> n_src___init___py
    n_src_trading_stone_tablets_ra_fetcher_py["src/trading/stone_tablets/ra_fetcher.py"] --> n_src___init___py
    n_src_trading_ta_engine_py["src/trading/ta_engine.py"] --> n_src___init___py
    n_src_trading_trade_calculator_py["src/trading/trade_calculator.py"] --> n_src___init___py
    n_tests_conftest_py["tests/conftest.py"] --> n_src___init___py
    n_tools_build_launcher_py["tools/build_launcher.py"] --> n_src___init___py
    n_tools_build_product_manual_py["tools/build_product_manual.py"] --> n_src___init___py
    n_tools_build_release_zip_py["tools/build_release_zip.py"] --> n_src___init___py
    n_tools_build_variants_py["tools/build_variants.py"] --> n_src___init___py
    n_tools_capture_live_baseline_py["tools/capture_live_baseline.py"] --> n_src___init___py
    n_tools_capture_screen_figure_py["tools/capture_screen_figure.py"] --> n_src___init___py
    n_tools_design_system_py["tools/design_system.py"] --> n_src___init___py
    n_tools_exchange_diagnostic_py["tools/exchange_diagnostic.py"] --> n_src___init___py
    n_tools_gate_py["tools/gate.py"] --> n_src___init___py
    n_tools_scrumming_v3_sim_py["tools/scrumming_v3_sim.py"] --> n_src___init___py
    n_tools_spec_common_py["tools/spec_common.py"] --> n_src___init___py
    n_unreached_core_version_sweep_py["unreached/core/version_sweep.py"] --> n_src___init___py
    n_unreached_exchange_market_data_py["unreached/exchange/market_data.py"] --> n_src___init___py
    n_unreached_exchange_ytd_csv_import_py["unreached/exchange/ytd_csv_import.py"] --> n_src___init___py
    n_unreached_gui_init_wizard_py["unreached/gui/init_wizard.py"] --> n_src___init___py
    n_unreached_gui_launcher_py["unreached/gui/launcher.py"] --> n_src___init___py
    n_unreached_gui_live_bot_window_py["unreached/gui/live_bot_window.py"] --> n_src___init___py
    n_unreached_gui_react_crypto_news_ticker_py["unreached/gui/react_crypto_news_ticker.py"] --> n_src___init___py
    n_unreached_gui_react_simulator_tab_py["unreached/gui/react_simulator_tab.py"] --> n_src___init___py
    n_unreached_gui_react_status_log_py["unreached/gui/react_status_log.py"] --> n_src___init___py
    n_unreached_gui_stock_main_window_py["unreached/gui/stock_main_window.py"] --> n_src___init___py
    n_unreached_gui_usb_auth_widget_py["unreached/gui/usb_auth_widget.py"] --> n_src___init___py
    n_unreached_trading_indicators_spring_py["unreached/trading/indicators/spring.py"] --> n_src___init___py
    n_unreached_trading_stone_tablets_ra_import_py["unreached/trading/stone_tablets/ra_import.py"] --> n_src___init___py
    n_src___init___py --> n_src__version_py["src/_version.py"]
```

### src/_variant.py

Imported by 10. Imports 1.

```mermaid
flowchart LR
    n_src__variant_py["src/_variant.py"]
    n_Qt_BUILD_py["Qt_BUILD.py"] --> n_src__variant_py
    n_Qt_MAC_BUILD_py["Qt_MAC_BUILD.py"] --> n_src__variant_py
    n_React_BUILD_py["React_BUILD.py"] --> n_src__variant_py
    n_React_MAC_BUILD_py["React_MAC_BUILD.py"] --> n_src__variant_py
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src__variant_py
    n_src_gui_react_charts_tab_py["src/gui/react_charts_tab.py"] --> n_src__variant_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src__variant_py
    n_tools_build_variants_py["tools/build_variants.py"] --> n_src__variant_py
    n_tools_capture_screen_figure_py["tools/capture_screen_figure.py"] --> n_src__variant_py
    n_tools_spec_common_py["tools/spec_common.py"] --> n_src__variant_py
    n_src__variant_py --> n_src__version_py["src/_version.py"]
```

### src/_version.py

Imported by 11. Imports 0.

```mermaid
flowchart LR
    n_src__version_py["src/_version.py"]
    n_dev_harness_harness_check_release_readiness_py["dev_harness/harness/check_release_readiness.py"] --> n_src__version_py
    n_main_py["main.py"] --> n_src__version_py
    n_src___init___py["src/__init__.py"] --> n_src__version_py
    n_src__variant_py["src/_variant.py"] --> n_src__version_py
    n_src_trading_stone_tablets_storage_py["src/trading/stone_tablets/storage.py"] --> n_src__version_py
    n_tools_build_launcher_py["tools/build_launcher.py"] --> n_src__version_py
    n_tools_build_release_zip_py["tools/build_release_zip.py"] --> n_src__version_py
    n_tools_capture_live_baseline_py["tools/capture_live_baseline.py"] --> n_src__version_py
    n_tools_gate_py["tools/gate.py"] --> n_src__version_py
    n_tools_spec_common_py["tools/spec_common.py"] --> n_src__version_py
    n_unreached_core_version_sweep_py["unreached/core/version_sweep.py"] --> n_src__version_py
```
