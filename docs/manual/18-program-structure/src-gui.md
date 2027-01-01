# Structure Map of src/gui

Reference. One chart for each of the 67 Python modules in `src/gui/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/gui/__init__.py

Imported by 144. Imports 0.

```mermaid
flowchart LR
    n_src_gui___init___py["src/gui/__init__.py"]
    n_dev_harness_harness_gui_archetype_py["dev_harness/harness/gui_archetype.py"] --> n_src_gui___init___py
    n_main_py["main.py"] --> n_src_gui___init___py
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui___init___py
    n_src_gui_alerts_tab_py["src/gui/alerts_tab.py"] --> n_src_gui___init___py
    n_src_gui_audio_suite_py["src/gui/audio_suite.py"] --> n_src_gui___init___py
    n_src_gui_bar_gradient_py["src/gui/bar_gradient.py"] --> n_src_gui___init___py
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui___init___py
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_gui___init___py
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_gui___init___py
    n_src_gui_fleet_import_dialog_py["src/gui/fleet_import_dialog.py"] --> n_src_gui___init___py
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src_gui___init___py
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_gui___init___py
    n_src_gui_instance_consent_dialog_py["src/gui/instance_consent_dialog.py"] --> n_src_gui___init___py
    n_src_gui_live_settings_bot_swarm_tab_py["src/gui/live_settings/bot_swarm_tab.py"] --> n_src_gui___init___py
    n_src_gui_live_settings_denom_rows_py["src/gui/live_settings/denom_rows.py"] --> n_src_gui___init___py
    n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"] --> n_src_gui___init___py
    n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"] --> n_src_gui___init___py
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_gui___init___py
    n_src_gui_live_settings_market_inspector_tab_py["src/gui/live_settings/market_inspector_tab.py"] --> n_src_gui___init___py
    n_src_gui_live_settings_phantom_bots_tab_py["src/gui/live_settings/phantom_bots_tab.py"] --> n_src_gui___init___py
    n_src_gui_live_settings_positions_held_tab_py["src/gui/live_settings/positions_held_tab.py"] --> n_src_gui___init___py
    n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"] --> n_src_gui___init___py
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src_gui___init___py
    n_src_gui_live_settings_status_tab_py["src/gui/live_settings/status_tab.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_alerts_tab_surface_py["src/gui/main_tabs/alerts_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_analytics_tab_surface_py["src/gui/main_tabs/analytics_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_api_tester_tab_surface_py["src/gui/main_tabs/api_tester_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_audio_suite_surface_py["src/gui/main_tabs/audio_suite_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_bot_live_settings_surface_py["src/gui/main_tabs/bot_live_settings_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_bot_swarm_tab_surface_py["src/gui/main_tabs/bot_swarm_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_buy_confirmation_surface_py["src/gui/main_tabs/buy_confirmation_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_class_filter_tab_py["src/gui/main_tabs/class_filter_tab.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_console_log_handler_py["src/gui/main_tabs/console_log_handler.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_console_log_surface_py["src/gui/main_tabs/console_log_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_console_tab_py["src/gui/main_tabs/console_tab.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_console_tab_surface_py["src/gui/main_tabs/console_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_dashboard_stat_card_surface_py["src/gui/main_tabs/dashboard_stat_card_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_design_system_surface_py["src/gui/main_tabs/design_system_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_empty_tabs_py["src/gui/main_tabs/empty_tabs.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_extractor_bot_table_surface_py["src/gui/main_tabs/extractor_bot_table_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_fleet_unlock_surface_py["src/gui/main_tabs/fleet_unlock_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_fold_chrome_surface_py["src/gui/main_tabs/fold_chrome_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_header_strip_py["src/gui/main_tabs/header_strip.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_history_tab_surface_py["src/gui/main_tabs/history_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_instance_consent_surface_py["src/gui/main_tabs/instance_consent_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_journal_tab_surface_py["src/gui/main_tabs/journal_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_launcher_surface_py["src/gui/main_tabs/launcher_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_live_status_tab_surface_py["src/gui/main_tabs/live_status_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_market_inspector_tab_surface_py["src/gui/main_tabs/market_inspector_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_notification_spool_surface_py["src/gui/main_tabs/notification_spool_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_phantom_bots_tab_surface_py["src/gui/main_tabs/phantom_bots_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_positions_held_surface_py["src/gui/main_tabs/positions_held_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_privacy_dot_surface_py["src/gui/main_tabs/privacy_dot_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_quick_routing_surface_py["src/gui/main_tabs/quick_routing_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_risk_tab_surface_py["src/gui/main_tabs/risk_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_simulator_tab_py["src/gui/main_tabs/simulator_tab.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_spendable_profits_surface_py["src/gui/main_tabs/spendable_profits_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_splash_screen_painter_py["src/gui/main_tabs/splash_screen_painter.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_start_all_progress_surface_py["src/gui/main_tabs/start_all_progress_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_status_log_surface_py["src/gui/main_tabs/status_log_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_stock_main_window_surface_py["src/gui/main_tabs/stock_main_window_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_table_cells_surface_py["src/gui/main_tabs/table_cells_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_theme_engine_surface_py["src/gui/main_tabs/theme_engine_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_venue_tree_py["src/gui/main_tabs/venue_tree.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_tabs_widgets_package_surface_py["src/gui/main_tabs/widgets_package_surface.py"] --> n_src_gui___init___py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui___init___py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_gui___init___py
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src_gui___init___py
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_gui___init___py
    n_src_gui_paper_paper_bot_swarm_tab_py["src/gui/paper/paper_bot_swarm_tab.py"] --> n_src_gui___init___py
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src_gui___init___py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_gui___init___py
    n_src_gui_paper_paper_market_inspector_tab_py["src/gui/paper/paper_market_inspector_tab.py"] --> n_src_gui___init___py
    n_src_gui_paper_paper_phantom_bots_tab_py["src/gui/paper/paper_phantom_bots_tab.py"] --> n_src_gui___init___py
    n_src_gui_paper_paper_positions_held_tab_py["src/gui/paper/paper_positions_held_tab.py"] --> n_src_gui___init___py
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] --> n_src_gui___init___py
    n_src_gui_paper_paper_react_bot_wizard_py["src/gui/paper/paper_react_bot_wizard.py"] --> n_src_gui___init___py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui___init___py
    n_src_gui_paper_paper_settings_tab_py["src/gui/paper/paper_settings_tab.py"] --> n_src_gui___init___py
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"] --> n_src_gui___init___py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui___init___py
    n_src_gui_qt_system_status_tab_py["src/gui/qt_system_status_tab.py"] --> n_src_gui___init___py
    n_src_gui_react_market_inspector_tab_py["src/gui/react_market_inspector_tab.py"] --> n_src_gui___init___py
    n_src_gui_react_system_status_tab_py["src/gui/react_system_status_tab.py"] --> n_src_gui___init___py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_gui___init___py
    n_src_gui_simulator_sim_bot_detail_py["src/gui/simulator/sim_bot_detail.py"] --> n_src_gui___init___py
    n_src_gui_simulator_sim_bot_swarm_tab_py["src/gui/simulator/sim_bot_swarm_tab.py"] --> n_src_gui___init___py
    n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"] --> n_src_gui___init___py
    n_src_gui_simulator_sim_exchange_tab_py["src/gui/simulator/sim_exchange_tab.py"] --> n_src_gui___init___py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_gui___init___py
    n_src_gui_simulator_sim_indicator_panel_py["src/gui/simulator/sim_indicator_panel.py"] --> n_src_gui___init___py
    n_src_gui_simulator_sim_market_inspector_tab_py["src/gui/simulator/sim_market_inspector_tab.py"] --> n_src_gui___init___py
    n_src_gui_simulator_sim_phantom_bots_tab_py["src/gui/simulator/sim_phantom_bots_tab.py"] --> n_src_gui___init___py
    n_src_gui_simulator_sim_positions_held_tab_py["src/gui/simulator/sim_positions_held_tab.py"] --> n_src_gui___init___py
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] --> n_src_gui___init___py
    n_src_gui_simulator_sim_react_bot_wizard_py["src/gui/simulator/sim_react_bot_wizard.py"] --> n_src_gui___init___py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui___init___py
    n_src_gui_simulator_sim_settings_tab_py["src/gui/simulator/sim_settings_tab.py"] --> n_src_gui___init___py
    n_src_gui_simulator_sim_stack_tranches_tab_py["src/gui/simulator/sim_stack_tranches_tab.py"] --> n_src_gui___init___py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_gui___init___py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_gui___init___py
    n_src_gui_simulator_tab_py["src/gui/simulator_tab.py"] --> n_src_gui___init___py
    n_src_gui_table_cells_py["src/gui/table_cells.py"] --> n_src_gui___init___py
    n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"] --> n_src_gui___init___py
    n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"] --> n_src_gui___init___py
    n_src_gui_widgets_api_tester_tab_py["src/gui/widgets/api_tester_tab.py"] --> n_src_gui___init___py
    n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"] --> n_src_gui___init___py
    n_src_gui_widgets_conf_cell_bar_py["src/gui/widgets/conf_cell_bar.py"] --> n_src_gui___init___py
    n_src_gui_widgets_dashboard_stat_card_py["src/gui/widgets/dashboard_stat_card.py"] --> n_src_gui___init___py
    n_src_gui_widgets_exchange_tab_py["src/gui/widgets/exchange_tab.py"] --> n_src_gui___init___py
    n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"] --> n_src_gui___init___py
    n_src_gui_widgets_notification_spool_py["src/gui/widgets/notification_spool.py"] --> n_src_gui___init___py
    n_src_gui_widgets_privacy_dot_py["src/gui/widgets/privacy_dot.py"] --> n_src_gui___init___py
    n_src_gui_widgets_trade_charts_tab_py["src/gui/widgets/trade_charts_tab.py"] --> n_src_gui___init___py
    n_src_gui_widgets_zone_timing_row_py["src/gui/widgets/zone_timing_row.py"] --> n_src_gui___init___py
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_gui___init___py
    n_src_trading_ata_venue_folders_py["src/trading/ata_venue_folders.py"] --> n_src_gui___init___py
    n_src_trading_bot_presets_py["src/trading/bot_presets.py"] --> n_src_gui___init___py
    n_tools_capture_screen_figure_py["tools/capture_screen_figure.py"] --> n_src_gui___init___py
    n_unreached_gui_init_wizard_py["unreached/gui/init_wizard.py"] --> n_src_gui___init___py
    n_unreached_gui_launcher_py["unreached/gui/launcher.py"] --> n_src_gui___init___py
    n_unreached_gui_paper_paper_exchange_tab_surface_py["unreached/gui/paper/paper_exchange_tab_surface.py"] --> n_src_gui___init___py
    n_unreached_gui_react_crypto_news_ticker_py["unreached/gui/react_crypto_news_ticker.py"] --> n_src_gui___init___py
    n_unreached_gui_react_simulator_tab_py["unreached/gui/react_simulator_tab.py"] --> n_src_gui___init___py
    n_unreached_gui_react_status_log_py["unreached/gui/react_status_log.py"] --> n_src_gui___init___py
    n_unreached_gui_stock_main_window_py["unreached/gui/stock_main_window.py"] --> n_src_gui___init___py
```

### src/gui/alerts_tab.py

Imported by 2. Imports 6.

```mermaid
flowchart LR
    n_src_gui_alerts_tab_py["src/gui/alerts_tab.py"]
    n_src_gui_react_alerts_tab_py["src/gui/react_alerts_tab.py"] --> n_src_gui_alerts_tab_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_alerts_tab_py
    n_src_gui_alerts_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_alerts_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_alerts_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_alerts_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_alerts_tab_py --> n_src_gui_main_tabs_alerts_tab_surface_py["src/gui/main_tabs/alerts_tab_surface.py"]
    n_src_gui_alerts_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/audio_suite.py

Imported by 1. Imports 4.

```mermaid
flowchart LR
    n_src_gui_audio_suite_py["src/gui/audio_suite.py"]
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_gui_audio_suite_py
    n_src_gui_audio_suite_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_audio_suite_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_audio_suite_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_audio_suite_py --> n_src_gui_qt_safe_events_py["src/gui/qt_safe_events.py"]
```

### src/gui/bar_gradient.py

Imported by 6. Imports 6.

```mermaid
flowchart LR
    n_src_gui_bar_gradient_py["src/gui/bar_gradient.py"]
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_gui_bar_gradient_py
    n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"] --> n_src_gui_bar_gradient_py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_bar_gradient_py
    n_src_gui_simulator_sim_indicator_panel_py["src/gui/simulator/sim_indicator_panel.py"] --> n_src_gui_bar_gradient_py
    n_src_gui_widgets_conf_cell_bar_py["src/gui/widgets/conf_cell_bar.py"] --> n_src_gui_bar_gradient_py
    n_src_gui_widgets_zone_timing_row_py["src/gui/widgets/zone_timing_row.py"] --> n_src_gui_bar_gradient_py
    n_src_gui_bar_gradient_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_bar_gradient_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_bar_gradient_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_bar_gradient_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_bar_gradient_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_bar_gradient_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
```

### src/gui/boost_box.py

Imported by 4. Imports 4.

```mermaid
flowchart LR
    n_src_gui_boost_box_py["src/gui/boost_box.py"]
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_gui_boost_box_py
    n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"] --> n_src_gui_boost_box_py
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src_gui_boost_box_py
    n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"] --> n_src_gui_boost_box_py
    n_src_gui_boost_box_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_boost_box_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_boost_box_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_boost_box_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
```

### src/gui/bot_live_settings.py

Imported by 5. Imports 19.

```mermaid
flowchart LR
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"]
    n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"] --> n_src_gui_bot_live_settings_py
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_gui_bot_live_settings_py
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src_gui_bot_live_settings_py
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] --> n_src_gui_bot_live_settings_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_bot_live_settings_py
    n_src_gui_bot_live_settings_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui_live_settings___init___py["src/gui/live_settings/__init__.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui_live_settings_bot_swarm_tab_py["src/gui/live_settings/bot_swarm_tab.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui_live_settings_denom_rows_py["src/gui/live_settings/denom_rows.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui_live_settings_market_inspector_tab_py["src/gui/live_settings/market_inspector_tab.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui_live_settings_phantom_bots_tab_py["src/gui/live_settings/phantom_bots_tab.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui_live_settings_positions_held_tab_py["src/gui/live_settings/positions_held_tab.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui_live_settings_status_tab_py["src/gui/live_settings/status_tab.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui_main_tabs_bot_live_settings_surface_py["src/gui/main_tabs/bot_live_settings_surface.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui_main_tabs_fold_tokens_surface_py["src/gui/main_tabs/fold_tokens_surface.py"]
    n_src_gui_bot_live_settings_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/bot_visualizer.py

Imported by 4. Imports 18.

```mermaid
flowchart LR
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"]
    n_src_gui_main_tabs_bot_swarm_tab_py["src/gui/main_tabs/bot_swarm_tab.py"] --> n_src_gui_bot_visualizer_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_bot_visualizer_py
    n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"] --> n_src_gui_bot_visualizer_py
    n_src_gui_visualizer_wire_canvas_py["src/gui/visualizer/wire_canvas.py"] --> n_src_gui_bot_visualizer_py
    n_src_gui_bot_visualizer_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_bot_visualizer_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_bot_visualizer_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_gui_bot_visualizer_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_bot_visualizer_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_bot_visualizer_py --> n_src_core_state_manager_py["src/core/state_manager.py"]
    n_src_gui_bot_visualizer_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_bot_visualizer_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_bot_visualizer_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_bot_visualizer_py --> n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"]
    n_src_gui_bot_visualizer_py --> n_src_gui_main_tabs_wire_canvas_surface_py["src/gui/main_tabs/wire_canvas_surface.py"]
    n_src_gui_bot_visualizer_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_bot_visualizer_py --> n_src_gui_visualizer___init___py["src/gui/visualizer/__init__.py"]
    n_src_gui_bot_visualizer_py --> n_src_gui_visualizer_bot_node_py["src/gui/visualizer/bot_node.py"]
    n_src_gui_bot_visualizer_py --> n_src_gui_visualizer_growth_stage_py["src/gui/visualizer/growth_stage.py"]
    n_src_gui_bot_visualizer_py --> n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"]
    n_src_gui_bot_visualizer_py --> n_src_gui_visualizer_themes_py["src/gui/visualizer/themes.py"]
    n_src_gui_bot_visualizer_py --> n_src_gui_visualizer_wire_canvas_py["src/gui/visualizer/wire_canvas.py"]
```

### src/gui/bot_wizard.py

Imported by 6. Imports 28.

```mermaid
flowchart LR
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_bot_wizard_py
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src_gui_bot_wizard_py
    n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"] --> n_src_gui_bot_wizard_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_bot_wizard_py
    n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"] --> n_src_gui_bot_wizard_py
    n_tools_capture_screen_figure_py["tools/capture_screen_figure.py"] --> n_src_gui_bot_wizard_py
    n_src_gui_bot_wizard_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_bot_wizard_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_bot_wizard_py --> n_src_core_asset_logos_py["src/core/asset_logos.py"]
    n_src_gui_bot_wizard_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_gui_bot_wizard_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_bot_wizard_py --> n_src_exchange_api_load_monitor_py["src/exchange/api_load_monitor.py"]
    n_src_gui_bot_wizard_py --> n_src_exchange_crypto_assets_py["src/exchange/crypto_assets.py"]
    n_src_gui_bot_wizard_py --> n_src_exchange_lazy_singleton_py["src/exchange/lazy_singleton.py"]
    n_src_gui_bot_wizard_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_gui_bot_wizard_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_bot_wizard_py --> n_src_gui_boost_box_py["src/gui/boost_box.py"]
    n_src_gui_bot_wizard_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_bot_wizard_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_bot_wizard_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_bot_wizard_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_bot_wizard_py --> n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"]
    n_src_gui_bot_wizard_py --> n_src_gui_main_tabs_class_filter_surface_py["src/gui/main_tabs/class_filter_surface.py"]
    n_src_gui_bot_wizard_py --> n_src_gui_qt_safe_events_py["src/gui/qt_safe_events.py"]
    n_src_gui_bot_wizard_py --> n_src_gui_read_timeframe_combo_py["src/gui/read_timeframe_combo.py"]
    n_src_gui_bot_wizard_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_bot_wizard_py --> n_src_gui_venue_wait_py["src/gui/venue_wait.py"]
    n_src_gui_bot_wizard_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_bot_wizard_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_gui_bot_wizard_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_bot_wizard_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_bot_wizard_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_gui_bot_wizard_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_gui_bot_wizard_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/gui/buy_confirmation_dialog.py

Imported by 3. Imports 4.

```mermaid
flowchart LR
    n_src_gui_buy_confirmation_dialog_py["src/gui/buy_confirmation_dialog.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_buy_confirmation_dialog_py
    n_src_gui_react_buy_confirmation_py["src/gui/react_buy_confirmation.py"] --> n_src_gui_buy_confirmation_dialog_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_buy_confirmation_dialog_py
    n_src_gui_buy_confirmation_dialog_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_buy_confirmation_dialog_py --> n_src_gui_main_tabs_buy_confirmation_surface_py["src/gui/main_tabs/buy_confirmation_surface.py"]
    n_src_gui_buy_confirmation_dialog_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_buy_confirmation_dialog_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
```

### src/gui/color_alpha.py

Imported by 21. Imports 0.

```mermaid
flowchart LR
    n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_gui_color_alpha_py
    n_src_gui_design_system_py["src/gui/design_system.py"] --> n_src_gui_color_alpha_py
    n_src_gui_main_tabs_alerts_tab_surface_py["src/gui/main_tabs/alerts_tab_surface.py"] --> n_src_gui_color_alpha_py
    n_src_gui_main_tabs_analytics_tab_surface_py["src/gui/main_tabs/analytics_tab_surface.py"] --> n_src_gui_color_alpha_py
    n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"] --> n_src_gui_color_alpha_py
    n_src_gui_main_tabs_bot_live_settings_surface_py["src/gui/main_tabs/bot_live_settings_surface.py"] --> n_src_gui_color_alpha_py
    n_src_gui_main_tabs_dashboard_stat_card_surface_py["src/gui/main_tabs/dashboard_stat_card_surface.py"] --> n_src_gui_color_alpha_py
    n_src_gui_main_tabs_design_system_surface_py["src/gui/main_tabs/design_system_surface.py"] --> n_src_gui_color_alpha_py
    n_src_gui_main_tabs_extractor_bot_table_surface_py["src/gui/main_tabs/extractor_bot_table_surface.py"] --> n_src_gui_color_alpha_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_gui_color_alpha_py
    n_src_gui_main_tabs_history_tab_surface_py["src/gui/main_tabs/history_tab_surface.py"] --> n_src_gui_color_alpha_py
    n_src_gui_main_tabs_risk_tab_surface_py["src/gui/main_tabs/risk_tab_surface.py"] --> n_src_gui_color_alpha_py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_gui_color_alpha_py
    n_src_gui_main_tabs_theme_engine_surface_py["src/gui/main_tabs/theme_engine_surface.py"] --> n_src_gui_color_alpha_py
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_gui_color_alpha_py
    n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"] --> n_src_gui_color_alpha_py
    n_src_gui_main_tabs_usb_auth_widget_surface_py["src/gui/main_tabs/usb_auth_widget_surface.py"] --> n_src_gui_color_alpha_py
    n_src_gui_react_alerts_tab_py["src/gui/react_alerts_tab.py"] --> n_src_gui_color_alpha_py
    n_src_gui_react_venue_tree_py["src/gui/react_venue_tree.py"] --> n_src_gui_color_alpha_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_gui_color_alpha_py
    n_src_gui_theme_engine_py["src/gui/theme_engine.py"] --> n_src_gui_color_alpha_py
```

### src/gui/crypto_news_ticker.py

Imported by 2. Imports 5.

```mermaid
flowchart LR
    n_src_gui_crypto_news_ticker_py["src/gui/crypto_news_ticker.py"]
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] --> n_src_gui_crypto_news_ticker_py
    n_src_gui_widgets_exchange_tab_py["src/gui/widgets/exchange_tab.py"] --> n_src_gui_crypto_news_ticker_py
    n_src_gui_crypto_news_ticker_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_crypto_news_ticker_py --> n_src_core_safe_url_py["src/core/safe_url.py"]
    n_src_gui_crypto_news_ticker_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_crypto_news_ticker_py --> n_src_gui_main_tabs_crypto_news_ticker_surface_py["src/gui/main_tabs/crypto_news_ticker_surface.py"]
    n_src_gui_crypto_news_ticker_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/descriptions.py

Imported by 31. Imports 0.

```mermaid
flowchart LR
    n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_gui_descriptions_py
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_gui_descriptions_py
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_gui_descriptions_py
    n_src_gui_live_settings_phantom_bots_tab_py["src/gui/live_settings/phantom_bots_tab.py"] --> n_src_gui_descriptions_py
    n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"] --> n_src_gui_descriptions_py
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src_gui_descriptions_py
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_gui_descriptions_py
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"] --> n_src_gui_descriptions_py
    n_src_gui_main_tabs_fold_tokens_surface_py["src/gui/main_tabs/fold_tokens_surface.py"] --> n_src_gui_descriptions_py
    n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"] --> n_src_gui_descriptions_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_gui_descriptions_py
    n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"] --> n_src_gui_descriptions_py
    n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"] --> n_src_gui_descriptions_py
    n_src_gui_main_tabs_phantom_bots_tab_surface_py["src/gui/main_tabs/phantom_bots_tab_surface.py"] --> n_src_gui_descriptions_py
    n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"] --> n_src_gui_descriptions_py
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_gui_descriptions_py
    n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"] --> n_src_gui_descriptions_py
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src_gui_descriptions_py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_gui_descriptions_py
    n_src_gui_paper_paper_phantom_bots_tab_py["src/gui/paper/paper_phantom_bots_tab.py"] --> n_src_gui_descriptions_py
    n_src_gui_paper_paper_settings_tab_py["src/gui/paper/paper_settings_tab.py"] --> n_src_gui_descriptions_py
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"] --> n_src_gui_descriptions_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_descriptions_py
    n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"] --> n_src_gui_descriptions_py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_gui_descriptions_py
    n_src_gui_simulator_sim_indicator_panel_py["src/gui/simulator/sim_indicator_panel.py"] --> n_src_gui_descriptions_py
    n_src_gui_simulator_sim_phantom_bots_tab_py["src/gui/simulator/sim_phantom_bots_tab.py"] --> n_src_gui_descriptions_py
    n_src_gui_simulator_sim_settings_tab_py["src/gui/simulator/sim_settings_tab.py"] --> n_src_gui_descriptions_py
    n_src_gui_simulator_sim_stack_tranches_tab_py["src/gui/simulator/sim_stack_tranches_tab.py"] --> n_src_gui_descriptions_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_gui_descriptions_py
    n_src_gui_tooltips_py["src/gui/tooltips.py"] --> n_src_gui_descriptions_py
```

### src/gui/design_system.py

Imported by 107. Imports 1.

```mermaid
flowchart LR
    n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_alerts_tab_py["src/gui/alerts_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_audio_suite_py["src/gui/audio_suite.py"] --> n_src_gui_design_system_py
    n_src_gui_bar_gradient_py["src/gui/bar_gradient.py"] --> n_src_gui_design_system_py
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_design_system_py
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_gui_design_system_py
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_gui_design_system_py
    n_src_gui_fleet_import_dialog_py["src/gui/fleet_import_dialog.py"] --> n_src_gui_design_system_py
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_instance_consent_dialog_py["src/gui/instance_consent_dialog.py"] --> n_src_gui_design_system_py
    n_src_gui_live_settings_bot_swarm_tab_py["src/gui/live_settings/bot_swarm_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_live_settings_denom_rows_py["src/gui/live_settings/denom_rows.py"] --> n_src_gui_design_system_py
    n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"] --> n_src_gui_design_system_py
    n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"] --> n_src_gui_design_system_py
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_live_settings_market_inspector_tab_py["src/gui/live_settings/market_inspector_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_live_settings_phantom_bots_tab_py["src/gui/live_settings/phantom_bots_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_live_settings_positions_held_tab_py["src/gui/live_settings/positions_held_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_live_settings_status_tab_py["src/gui/live_settings/status_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_alerts_tab_surface_py["src/gui/main_tabs/alerts_tab_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_analytics_tab_surface_py["src/gui/main_tabs/analytics_tab_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_api_tester_tab_surface_py["src/gui/main_tabs/api_tester_tab_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_bot_live_settings_surface_py["src/gui/main_tabs/bot_live_settings_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_bot_swarm_tab_surface_py["src/gui/main_tabs/bot_swarm_tab_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_buy_confirmation_surface_py["src/gui/main_tabs/buy_confirmation_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_class_filter_tab_py["src/gui/main_tabs/class_filter_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_console_log_handler_py["src/gui/main_tabs/console_log_handler.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_console_log_surface_py["src/gui/main_tabs/console_log_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_console_tab_surface_py["src/gui/main_tabs/console_tab_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_dashboard_stat_card_surface_py["src/gui/main_tabs/dashboard_stat_card_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_design_system_surface_py["src/gui/main_tabs/design_system_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_empty_tabs_py["src/gui/main_tabs/empty_tabs.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_extractor_bot_table_surface_py["src/gui/main_tabs/extractor_bot_table_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_fleet_unlock_surface_py["src/gui/main_tabs/fleet_unlock_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_history_tab_surface_py["src/gui/main_tabs/history_tab_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_instance_consent_surface_py["src/gui/main_tabs/instance_consent_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_launcher_surface_py["src/gui/main_tabs/launcher_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_live_status_tab_surface_py["src/gui/main_tabs/live_status_tab_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_market_inspector_tab_surface_py["src/gui/main_tabs/market_inspector_tab_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_notification_spool_surface_py["src/gui/main_tabs/notification_spool_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_phantom_bots_tab_surface_py["src/gui/main_tabs/phantom_bots_tab_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_positions_held_surface_py["src/gui/main_tabs/positions_held_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_privacy_dot_surface_py["src/gui/main_tabs/privacy_dot_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_risk_tab_surface_py["src/gui/main_tabs/risk_tab_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_simulator_tab_py["src/gui/main_tabs/simulator_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_spendable_profits_surface_py["src/gui/main_tabs/spendable_profits_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_start_all_progress_surface_py["src/gui/main_tabs/start_all_progress_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_status_log_surface_py["src/gui/main_tabs/status_log_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_stock_main_window_surface_py["src/gui/main_tabs/stock_main_window_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_table_cells_surface_py["src/gui/main_tabs/table_cells_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_tabs_widgets_package_surface_py["src/gui/main_tabs/widgets_package_surface.py"] --> n_src_gui_design_system_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_design_system_py
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src_gui_design_system_py
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_gui_design_system_py
    n_src_gui_paper_paper_bot_swarm_tab_py["src/gui/paper/paper_bot_swarm_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src_gui_design_system_py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_paper_paper_market_inspector_tab_py["src/gui/paper/paper_market_inspector_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_paper_paper_phantom_bots_tab_py["src/gui/paper/paper_phantom_bots_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_paper_paper_positions_held_tab_py["src/gui/paper/paper_positions_held_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_paper_paper_settings_tab_py["src/gui/paper/paper_settings_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_qt_system_status_tab_py["src/gui/qt_system_status_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_react_system_status_tab_py["src/gui/react_system_status_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_simulator_sim_bot_detail_py["src/gui/simulator/sim_bot_detail.py"] --> n_src_gui_design_system_py
    n_src_gui_simulator_sim_bot_swarm_tab_py["src/gui/simulator/sim_bot_swarm_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"] --> n_src_gui_design_system_py
    n_src_gui_simulator_sim_exchange_tab_py["src/gui/simulator/sim_exchange_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_simulator_sim_market_inspector_tab_py["src/gui/simulator/sim_market_inspector_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_simulator_sim_phantom_bots_tab_py["src/gui/simulator/sim_phantom_bots_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_simulator_sim_positions_held_tab_py["src/gui/simulator/sim_positions_held_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_simulator_sim_settings_tab_py["src/gui/simulator/sim_settings_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_simulator_sim_stack_tranches_tab_py["src/gui/simulator/sim_stack_tranches_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_simulator_tab_py["src/gui/simulator_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_table_cells_py["src/gui/table_cells.py"] --> n_src_gui_design_system_py
    n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"] --> n_src_gui_design_system_py
    n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"] --> n_src_gui_design_system_py
    n_src_gui_widgets_api_tester_tab_py["src/gui/widgets/api_tester_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"] --> n_src_gui_design_system_py
    n_src_gui_widgets_dashboard_stat_card_py["src/gui/widgets/dashboard_stat_card.py"] --> n_src_gui_design_system_py
    n_src_gui_widgets_exchange_tab_py["src/gui/widgets/exchange_tab.py"] --> n_src_gui_design_system_py
    n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"] --> n_src_gui_design_system_py
    n_src_gui_widgets_notification_spool_py["src/gui/widgets/notification_spool.py"] --> n_src_gui_design_system_py
    n_src_gui_widgets_privacy_dot_py["src/gui/widgets/privacy_dot.py"] --> n_src_gui_design_system_py
    n_src_gui_widgets_trade_charts_tab_py["src/gui/widgets/trade_charts_tab.py"] --> n_src_gui_design_system_py
    n_unreached_gui_init_wizard_py["unreached/gui/init_wizard.py"] --> n_src_gui_design_system_py
    n_unreached_gui_stock_main_window_py["unreached/gui/stock_main_window.py"] --> n_src_gui_design_system_py
    n_src_gui_design_system_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
```

### src/gui/fleet_creation.py

Imported by 1. Imports 16.

```mermaid
flowchart LR
    n_src_gui_fleet_creation_py["src/gui/fleet_creation.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_fleet_creation_py
    n_src_gui_fleet_creation_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_fleet_creation_py --> n_src_exchange_api_load_monitor_py["src/exchange/api_load_monitor.py"]
    n_src_gui_fleet_creation_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_gui_fleet_creation_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_gui_fleet_creation_py --> n_src_gui_fleet_menu_py["src/gui/fleet_menu.py"]
    n_src_gui_fleet_creation_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_fleet_creation_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_fleet_creation_py --> n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"]
    n_src_gui_fleet_creation_py --> n_src_gui_main_tabs_fleet_menu_surface_py["src/gui/main_tabs/fleet_menu_surface.py"]
    n_src_gui_fleet_creation_py --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_src_gui_fleet_creation_py --> n_src_gui_main_window_py["src/gui/main_window.py"]
    n_src_gui_fleet_creation_py --> n_src_gui_preflight_check_py["src/gui/preflight_check.py"]
    n_src_gui_fleet_creation_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
    n_src_gui_fleet_creation_py --> n_src_gui_venue_wait_py["src/gui/venue_wait.py"]
    n_src_gui_fleet_creation_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_fleet_creation_py --> n_src_trading_bot_presets_py["src/trading/bot_presets.py"]
```

### src/gui/fleet_import_dialog.py

Imported by 1. Imports 7.

```mermaid
flowchart LR
    n_src_gui_fleet_import_dialog_py["src/gui/fleet_import_dialog.py"]
    n_main_py["main.py"] --> n_src_gui_fleet_import_dialog_py
    n_src_gui_fleet_import_dialog_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_fleet_import_dialog_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_fleet_import_dialog_py --> n_src_core_fleet_import_py["src/core/fleet_import.py"]
    n_src_gui_fleet_import_dialog_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_gui_fleet_import_dialog_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_fleet_import_dialog_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_fleet_import_dialog_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/fleet_menu.py

Imported by 4. Imports 3.

```mermaid
flowchart LR
    n_src_gui_fleet_menu_py["src/gui/fleet_menu.py"]
    n_src_gui_fleet_creation_py["src/gui/fleet_creation.py"] --> n_src_gui_fleet_menu_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_fleet_menu_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_fleet_menu_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_fleet_menu_py
    n_src_gui_fleet_menu_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_fleet_menu_py --> n_src_gui_main_tabs_fleet_menu_surface_py["src/gui/main_tabs/fleet_menu_surface.py"]
    n_src_gui_fleet_menu_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/fleet_unlock_dialog.py

Imported by 2. Imports 3.

```mermaid
flowchart LR
    n_src_gui_fleet_unlock_dialog_py["src/gui/fleet_unlock_dialog.py"]
    n_main_py["main.py"] --> n_src_gui_fleet_unlock_dialog_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_gui_fleet_unlock_dialog_py
    n_src_gui_fleet_unlock_dialog_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_fleet_unlock_dialog_py --> n_src_gui_main_tabs_fleet_unlock_surface_py["src/gui/main_tabs/fleet_unlock_surface.py"]
    n_src_gui_fleet_unlock_dialog_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/history_qt_table.py

Imported by 1. Imports 3.

```mermaid
flowchart LR
    n_src_gui_history_qt_table_py["src/gui/history_qt_table.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_history_qt_table_py
    n_src_gui_history_qt_table_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_history_qt_table_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_history_qt_table_py --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
```

### src/gui/history_tab.py

Imported by 2. Imports 22.

```mermaid
flowchart LR
    n_src_gui_history_tab_py["src/gui/history_tab.py"]
    n_src_gui_react_history_tab_py["src/gui/react_history_tab.py"] --> n_src_gui_history_tab_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_history_tab_py
    n_src_gui_history_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_history_tab_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_history_tab_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_gui_history_tab_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_history_tab_py --> n_src_core_trade_historian_py["src/core/trade_historian.py"]
    n_src_gui_history_tab_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_history_tab_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_gui_history_tab_py --> n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"]
    n_src_gui_history_tab_py --> n_src_exchange_history_read_contract_py["src/exchange/history_read_contract.py"]
    n_src_gui_history_tab_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_gui_history_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_history_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_history_tab_py --> n_src_gui_history_table_variant_py["src/gui/history_table_variant.py"]
    n_src_gui_history_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_history_tab_py --> n_src_gui_main_tabs_class_filter_surface_py["src/gui/main_tabs/class_filter_surface.py"]
    n_src_gui_history_tab_py --> n_src_gui_main_tabs_history_tab_surface_py["src/gui/main_tabs/history_tab_surface.py"]
    n_src_gui_history_tab_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
    n_src_gui_history_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_history_tab_py --> n_src_gui_trade_calculator_dialog_py["src/gui/trade_calculator_dialog.py"]
    n_src_gui_history_tab_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_history_tab_py --> n_src_trading_live_log_reader_py["src/trading/live_log_reader.py"]
    n_src_gui_history_tab_py --> n_src_trading_trade_calculator_py["src/trading/trade_calculator.py"]
```

### src/gui/history_table_variant.py

Imported by 1. Imports 1.

```mermaid
flowchart LR
    n_src_gui_history_table_variant_py["src/gui/history_table_variant.py"]
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src_gui_history_table_variant_py
    n_src_gui_history_table_variant_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
```

### src/gui/indicator_panel.py

Imported by 5. Imports 20.

```mermaid
flowchart LR
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"]
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_gui_indicator_panel_py
    n_src_gui_paper_paper_indicator_panel_py["src/gui/paper/paper_indicator_panel.py"] --> n_src_gui_indicator_panel_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_indicator_panel_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_gui_indicator_panel_py
    n_unreached_gui_stock_main_window_py["unreached/gui/stock_main_window.py"] --> n_src_gui_indicator_panel_py
    n_src_gui_indicator_panel_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_indicator_panel_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_indicator_panel_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_gui_indicator_panel_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_gui_indicator_panel_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_indicator_panel_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_indicator_panel_py --> n_src_core_state_manager_py["src/core/state_manager.py"]
    n_src_gui_indicator_panel_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_indicator_panel_py --> n_src_gui_bar_gradient_py["src/gui/bar_gradient.py"]
    n_src_gui_indicator_panel_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_indicator_panel_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_indicator_panel_py --> n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
    n_src_gui_indicator_panel_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_indicator_panel_py --> n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"]
    n_src_gui_indicator_panel_py --> n_src_gui_widgets_conf_cell_bar_py["src/gui/widgets/conf_cell_bar.py"]
    n_src_gui_indicator_panel_py --> n_src_gui_widgets_header_parts_py["src/gui/widgets/header_parts.py"]
    n_src_gui_indicator_panel_py --> n_src_gui_widgets_privacy_dot_py["src/gui/widgets/privacy_dot.py"]
    n_src_gui_indicator_panel_py --> n_src_gui_widgets_zone_timing_row_py["src/gui/widgets/zone_timing_row.py"]
    n_src_gui_indicator_panel_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_indicator_panel_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/gui/instance_consent_dialog.py

Imported by 1. Imports 8.

```mermaid
flowchart LR
    n_src_gui_instance_consent_dialog_py["src/gui/instance_consent_dialog.py"]
    n_main_py["main.py"] --> n_src_gui_instance_consent_dialog_py
    n_src_gui_instance_consent_dialog_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_instance_consent_dialog_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_instance_consent_dialog_py --> n_src_core_instance_guard_py["src/core/instance_guard.py"]
    n_src_gui_instance_consent_dialog_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_instance_consent_dialog_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_instance_consent_dialog_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_instance_consent_dialog_py --> n_src_gui_main_tabs_instance_consent_surface_py["src/gui/main_tabs/instance_consent_surface.py"]
    n_src_gui_instance_consent_dialog_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/main_tab_book.py

Imported by 5. Imports 7.

```mermaid
flowchart LR
    n_src_gui_main_tab_book_py["src/gui/main_tab_book.py"]
    n_src_gui_main_tabs_privacy_slot_py["src/gui/main_tabs/privacy_slot.py"] --> n_src_gui_main_tab_book_py
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_gui_main_tab_book_py
    n_src_gui_react_main_window_py["src/gui/react_main_window.py"] --> n_src_gui_main_tab_book_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_main_tab_book_py
    n_src_gui_widgets_exchange_tab_py["src/gui/widgets/exchange_tab.py"] --> n_src_gui_main_tab_book_py
    n_src_gui_main_tab_book_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tab_book_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_main_tab_book_py --> n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"]
    n_src_gui_main_tab_book_py --> n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
    n_src_gui_main_tab_book_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_main_tab_book_py --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_src_gui_main_tab_book_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/main_window.py

Imported by 3. Imports 113.

```mermaid
flowchart LR
    n_src_gui_main_window_py["src/gui/main_window.py"]
    n_main_py["main.py"] --> n_src_gui_main_window_py
    n_src_gui_fleet_creation_py["src/gui/fleet_creation.py"] --> n_src_gui_main_window_py
    n_tools_capture_screen_figure_py["tools/capture_screen_figure.py"] --> n_src_gui_main_window_py
    n_src_gui_main_window_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_window_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_window_py --> n_src_core_encryption_py["src/core/encryption.py"]
    n_src_gui_main_window_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_gui_main_window_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_gui_main_window_py --> n_src_core_notifications_py["src/core/notifications.py"]
    n_src_gui_main_window_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_gui_main_window_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_main_window_py --> n_src_core_sms_engine_py["src/core/sms_engine.py"]
    n_src_gui_main_window_py --> n_src_core_sound_engine_py["src/core/sound_engine.py"]
    n_src_gui_main_window_py --> n_src_core_state_manager_py["src/core/state_manager.py"]
    n_src_gui_main_window_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_window_py --> n_src_exchange_api_access_py["src/exchange/api_access.py"]
    n_src_gui_main_window_py --> n_src_exchange_api_load_monitor_py["src/exchange/api_load_monitor.py"]
    n_src_gui_main_window_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_gui_main_window_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_gui_main_window_py --> n_src_exchange_credential_state_py["src/exchange/credential_state.py"]
    n_src_gui_main_window_py --> n_src_exchange_currency_rate_monitor_py["src/exchange/currency_rate_monitor.py"]
    n_src_gui_main_window_py --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_gui_main_window_py --> n_src_exchange_fetch_stall_py["src/exchange/fetch_stall.py"]
    n_src_gui_main_window_py --> n_src_exchange_fleet_clock_py["src/exchange/fleet_clock.py"]
    n_src_gui_main_window_py --> n_src_exchange_lazy_singleton_py["src/exchange/lazy_singleton.py"]
    n_src_gui_main_window_py --> n_src_exchange_market_pairs_scout_py["src/exchange/market_pairs_scout.py"]
    n_src_gui_main_window_py --> n_src_exchange_market_record_py["src/exchange/market_record.py"]
    n_src_gui_main_window_py --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_gui_main_window_py --> n_src_exchange_robinhood_connector_py["src/exchange/robinhood_connector.py"]
    n_src_gui_main_window_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_window_py --> n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"]
    n_src_gui_main_window_py --> n_src_gui_buy_confirmation_dialog_py["src/gui/buy_confirmation_dialog.py"]
    n_src_gui_main_window_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_window_py --> n_src_gui_fleet_creation_py["src/gui/fleet_creation.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_bot_swarm_tab_py["src/gui/main_tabs/bot_swarm_tab.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_charts_tab_py["src/gui/main_tabs/charts_tab.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_class_filter_surface_py["src/gui/main_tabs/class_filter_surface.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_class_filter_tab_py["src/gui/main_tabs/class_filter_tab.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_console_tab_py["src/gui/main_tabs/console_tab.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_header_strip_py["src/gui/main_tabs/header_strip.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_history_tab_py["src/gui/main_tabs/history_tab.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_market_inspector_tab_py["src/gui/main_tabs/market_inspector_tab.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_paper_trader_tab_py["src/gui/main_tabs/paper_trader_tab.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_privacy_slot_py["src/gui/main_tabs/privacy_slot.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_retired_tabs_py["src/gui/main_tabs/retired_tabs.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_simulator_tab_py["src/gui/main_tabs/simulator_tab.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_start_all_progress_surface_py["src/gui/main_tabs/start_all_progress_surface.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_system_status_tab_py["src/gui/main_tabs/system_status_tab.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_src_gui_main_window_py --> n_src_gui_main_tabs_venue_tree_py["src/gui/main_tabs/venue_tree.py"]
    n_src_gui_main_window_py --> n_src_gui_paper___init___py["src/gui/paper/__init__.py"]
    n_src_gui_main_window_py --> n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"]
    n_src_gui_main_window_py --> n_src_gui_preflight_check_py["src/gui/preflight_check.py"]
    n_src_gui_main_window_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
    n_src_gui_main_window_py --> n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"]
    n_src_gui_main_window_py --> n_src_gui_read_slot_py["src/gui/read_slot.py"]
    n_src_gui_main_window_py --> n_src_gui_simulator___init___py["src/gui/simulator/__init__.py"]
    n_src_gui_main_window_py --> n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"]
    n_src_gui_main_window_py --> n_src_gui_table_cells_py["src/gui/table_cells.py"]
    n_src_gui_main_window_py --> n_src_gui_theme_engine_py["src/gui/theme_engine.py"]
    n_src_gui_main_window_py --> n_src_gui_theme_watch_py["src/gui/theme_watch.py"]
    n_src_gui_main_window_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_main_window_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
    n_src_gui_main_window_py --> n_src_gui_venue_wait_py["src/gui/venue_wait.py"]
    n_src_gui_main_window_py --> n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"]
    n_src_gui_main_window_py --> n_src_gui_widgets_api_tester_tab_py["src/gui/widgets/api_tester_tab.py"]
    n_src_gui_main_window_py --> n_src_gui_widgets_bot_selection_py["src/gui/widgets/bot_selection.py"]
    n_src_gui_main_window_py --> n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"]
    n_src_gui_main_window_py --> n_src_gui_widgets_dashboard_stat_card_py["src/gui/widgets/dashboard_stat_card.py"]
    n_src_gui_main_window_py --> n_src_gui_widgets_exchange_tab_py["src/gui/widgets/exchange_tab.py"]
    n_src_gui_main_window_py --> n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"]
    n_src_gui_main_window_py --> n_src_gui_widgets_notification_spool_py["src/gui/widgets/notification_spool.py"]
    n_src_gui_main_window_py --> n_src_gui_widgets_placeholder_exchange_py["src/gui/widgets/placeholder_exchange.py"]
    n_src_gui_main_window_py --> n_src_gui_widgets_privacy_dot_py["src/gui/widgets/privacy_dot.py"]
    n_src_gui_main_window_py --> n_src_gui_widgets_pulse_manager_py["src/gui/widgets/pulse_manager.py"]
    n_src_gui_main_window_py --> n_src_gui_widgets_spendable_profits_py["src/gui/widgets/spendable_profits.py"]
    n_src_gui_main_window_py --> n_src_gui_widgets_status_log_py["src/gui/widgets/status_log.py"]
    n_src_gui_main_window_py --> n_src_gui_widgets_trade_charts_tab_py["src/gui/widgets/trade_charts_tab.py"]
    n_src_gui_main_window_py --> n_src_paper___init___py["src/paper/__init__.py"]
    n_src_gui_main_window_py --> n_src_paper_live_feed_source_py["src/paper/live_feed_source.py"]
    n_src_gui_main_window_py --> n_src_stocks___init___py["src/stocks/__init__.py"]
    n_src_gui_main_window_py --> n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"]
    n_src_gui_main_window_py --> n_src_stocks_broker_base_py["src/stocks/broker_base.py"]
    n_src_gui_main_window_py --> n_src_stocks_broker_exchange_py["src/stocks/broker_exchange.py"]
    n_src_gui_main_window_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_window_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_gui_main_window_py --> n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"]
    n_src_gui_main_window_py --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_gui_main_window_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_gui_main_window_py --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_gui_main_window_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_main_window_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_main_window_py --> n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"]
    n_src_gui_main_window_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_gui_main_window_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
    n_src_gui_main_window_py --> n_src_trading_live_monitor_py["src/trading/live_monitor.py"]
    n_src_gui_main_window_py --> n_src_trading_market_cycles_py["src/trading/market_cycles.py"]
    n_src_gui_main_window_py --> n_src_trading_market_inspector_py["src/trading/market_inspector.py"]
    n_src_gui_main_window_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_gui_main_window_py --> n_src_trading_reconciliation_py["src/trading/reconciliation.py"]
    n_src_gui_main_window_py --> n_src_trading_risk_manager_py["src/trading/risk_manager.py"]
    n_src_gui_main_window_py --> n_src_trading_scrumming_bot_py["src/trading/scrumming_bot.py"]
    n_src_gui_main_window_py --> n_src_trading_start_balance_check_py["src/trading/start_balance_check.py"]
    n_src_gui_main_window_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_gui_main_window_py --> n_src_trading_topology_proposals_py["src/trading/topology_proposals.py"]
    n_src_gui_main_window_py --> n_src_trading_zone_phase_py["src/trading/zone_phase.py"]
```

### src/gui/market_inspector.py

Imported by 4. Imports 27.

```mermaid
flowchart LR
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"]
    n_src_gui_live_settings_market_inspector_tab_py["src/gui/live_settings/market_inspector_tab.py"] --> n_src_gui_market_inspector_py
    n_src_gui_market_inspector_topologies_py["src/gui/market_inspector_topologies.py"] --> n_src_gui_market_inspector_py
    n_src_gui_react_market_inspector_tab_py["src/gui/react_market_inspector_tab.py"] --> n_src_gui_market_inspector_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_market_inspector_py
    n_src_gui_market_inspector_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_market_inspector_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_market_inspector_py --> n_src_core_encryption_py["src/core/encryption.py"]
    n_src_gui_market_inspector_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_gui_market_inspector_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_market_inspector_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_market_inspector_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_gui_market_inspector_py --> n_src_exchange_market_inspector_fetcher_py["src/exchange/market_inspector_fetcher.py"]
    n_src_gui_market_inspector_py --> n_src_exchange_public_market_py["src/exchange/public_market.py"]
    n_src_gui_market_inspector_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_market_inspector_py --> n_src_gui_audio_suite_py["src/gui/audio_suite.py"]
    n_src_gui_market_inspector_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_market_inspector_py --> n_src_gui_main_tabs_class_filter_surface_py["src/gui/main_tabs/class_filter_surface.py"]
    n_src_gui_market_inspector_py --> n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"]
    n_src_gui_market_inspector_py --> n_src_gui_main_tabs_market_inspector_tab_surface_py["src/gui/main_tabs/market_inspector_tab_surface.py"]
    n_src_gui_market_inspector_py --> n_src_gui_main_tabs_market_inspector_topologies_surface_py["src/gui/main_tabs/market_inspector_topologies_surface.py"]
    n_src_gui_market_inspector_py --> n_src_gui_market_inspector_topologies_py["src/gui/market_inspector_topologies.py"]
    n_src_gui_market_inspector_py --> n_src_gui_read_slot_py["src/gui/read_slot.py"]
    n_src_gui_market_inspector_py --> n_src_gui_sign_in_view_py["src/gui/sign_in_view.py"]
    n_src_gui_market_inspector_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_market_inspector_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_market_inspector_py --> n_src_trading_ata_asset_maps_py["src/trading/ata_asset_maps.py"]
    n_src_gui_market_inspector_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_gui_market_inspector_py --> n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"]
    n_src_gui_market_inspector_py --> n_src_trading_ata_spm_send_py["src/trading/ata_spm_send.py"]
    n_src_gui_market_inspector_py --> n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"]
    n_src_gui_market_inspector_py --> n_src_trading_market_inspector_py["src/trading/market_inspector.py"]
```

### src/gui/market_inspector_topologies.py

Imported by 1. Imports 5.

```mermaid
flowchart LR
    n_src_gui_market_inspector_topologies_py["src/gui/market_inspector_topologies.py"]
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_gui_market_inspector_topologies_py
    n_src_gui_market_inspector_topologies_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_market_inspector_topologies_py --> n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"]
    n_src_gui_market_inspector_topologies_py --> n_src_gui_main_tabs_market_inspector_topologies_surface_py["src/gui/main_tabs/market_inspector_topologies_surface.py"]
    n_src_gui_market_inspector_topologies_py --> n_src_gui_market_inspector_py["src/gui/market_inspector.py"]
    n_src_gui_market_inspector_topologies_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/native_chart.py

Imported by 5. Imports 20.

```mermaid
flowchart LR
    n_src_gui_native_chart_py["src/gui/native_chart.py"]
    n_src_gui_react_charts_tab_py["src/gui/react_charts_tab.py"] --> n_src_gui_native_chart_py
    n_src_gui_simulator_tab_py["src/gui/simulator_tab.py"] --> n_src_gui_native_chart_py
    n_src_gui_widgets_trade_charts_tab_py["src/gui/widgets/trade_charts_tab.py"] --> n_src_gui_native_chart_py
    n_src_trading_ata_spm_py["src/trading/ata_spm.py"] --> n_src_gui_native_chart_py
    n_src_trading_ata_venue_folders_py["src/trading/ata_venue_folders.py"] --> n_src_gui_native_chart_py
    n_src_gui_native_chart_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_native_chart_py --> n_src__variant_py["src/_variant.py"]
    n_src_gui_native_chart_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_native_chart_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_native_chart_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_native_chart_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_gui_native_chart_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_gui_native_chart_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_native_chart_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_native_chart_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_native_chart_py --> n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"]
    n_src_gui_native_chart_py --> n_src_gui_theme_engine_py["src/gui/theme_engine.py"]
    n_src_gui_native_chart_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_native_chart_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_native_chart_py --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_gui_native_chart_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_gui_native_chart_py --> n_src_trading_indicators_bb_proximity_py["src/trading/indicators/bb_proximity.py"]
    n_src_gui_native_chart_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
    n_src_gui_native_chart_py --> n_src_trading_market_cycles_py["src/trading/market_cycles.py"]
    n_src_gui_native_chart_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/gui/preflight_check.py

Imported by 2. Imports 2.

```mermaid
flowchart LR
    n_src_gui_preflight_check_py["src/gui/preflight_check.py"]
    n_src_gui_fleet_creation_py["src/gui/fleet_creation.py"] --> n_src_gui_preflight_check_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_preflight_check_py
    n_src_gui_preflight_check_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_preflight_check_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
```

### src/gui/qt_console_tab.py

Imported by 1. Imports 4.

```mermaid
flowchart LR
    n_src_gui_qt_console_tab_py["src/gui/qt_console_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_qt_console_tab_py
    n_src_gui_qt_console_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_qt_console_tab_py --> n_src_gui_main_tabs_console_log_handler_py["src/gui/main_tabs/console_log_handler.py"]
    n_src_gui_qt_console_tab_py --> n_src_gui_main_tabs_console_tab_surface_py["src/gui/main_tabs/console_tab_surface.py"]
    n_src_gui_qt_console_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/qt_safe_events.py

Imported by 7. Imports 0.

```mermaid
flowchart LR
    n_src_gui_qt_safe_events_py["src/gui/qt_safe_events.py"]
    n_src_gui_audio_suite_py["src/gui/audio_suite.py"] --> n_src_gui_qt_safe_events_py
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_gui_qt_safe_events_py
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src_gui_qt_safe_events_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_gui_qt_safe_events_py
    n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"] --> n_src_gui_qt_safe_events_py
    n_src_gui_widgets_api_tester_tab_py["src/gui/widgets/api_tester_tab.py"] --> n_src_gui_qt_safe_events_py
    n_unreached_gui_init_wizard_py["unreached/gui/init_wizard.py"] --> n_src_gui_qt_safe_events_py
```

### src/gui/qt_system_status_tab.py

Imported by 1. Imports 8.

```mermaid
flowchart LR
    n_src_gui_qt_system_status_tab_py["src/gui/qt_system_status_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_qt_system_status_tab_py
    n_src_gui_qt_system_status_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_qt_system_status_tab_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_qt_system_status_tab_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_qt_system_status_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_qt_system_status_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_qt_system_status_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_qt_system_status_tab_py --> n_src_gui_main_tabs_system_status_tab_surface_py["src/gui/main_tabs/system_status_tab_surface.py"]
    n_src_gui_qt_system_status_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/react_alerts_tab.py

Imported by 1. Imports 5.

```mermaid
flowchart LR
    n_src_gui_react_alerts_tab_py["src/gui/react_alerts_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_alerts_tab_py
    n_src_gui_react_alerts_tab_py --> n_src_gui_alerts_tab_py["src/gui/alerts_tab.py"]
    n_src_gui_react_alerts_tab_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_react_alerts_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_alerts_tab_py --> n_src_gui_main_tabs_alerts_tab_surface_py["src/gui/main_tabs/alerts_tab_surface.py"]
    n_src_gui_react_alerts_tab_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
```

### src/gui/react_bot_live_settings.py

Imported by 1. Imports 10.

```mermaid
flowchart LR
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_bot_live_settings_py
    n_src_gui_react_bot_live_settings_py --> n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"]
    n_src_gui_react_bot_live_settings_py --> n_src_gui_live_settings___init___py["src/gui/live_settings/__init__.py"]
    n_src_gui_react_bot_live_settings_py --> n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"]
    n_src_gui_react_bot_live_settings_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_bot_live_settings_py --> n_src_gui_main_tabs_bot_live_settings_surface_py["src/gui/main_tabs/bot_live_settings_surface.py"]
    n_src_gui_react_bot_live_settings_py --> n_src_gui_main_tabs_fold_chrome_surface_py["src/gui/main_tabs/fold_chrome_surface.py"]
    n_src_gui_react_bot_live_settings_py --> n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"]
    n_src_gui_react_bot_live_settings_py --> n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"]
    n_src_gui_react_bot_live_settings_py --> n_src_gui_main_tabs_phantom_bots_tab_surface_py["src/gui/main_tabs/phantom_bots_tab_surface.py"]
    n_src_gui_react_bot_live_settings_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
```

### src/gui/react_bot_swarm_tab.py

Imported by 1. Imports 8.

```mermaid
flowchart LR
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_bot_swarm_tab_py
    n_src_gui_react_bot_swarm_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_react_bot_swarm_tab_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_react_bot_swarm_tab_py --> n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"]
    n_src_gui_react_bot_swarm_tab_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_gui_react_bot_swarm_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_bot_swarm_tab_py --> n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"]
    n_src_gui_react_bot_swarm_tab_py --> n_src_gui_main_tabs_quick_routing_surface_py["src/gui/main_tabs/quick_routing_surface.py"]
    n_src_gui_react_bot_swarm_tab_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
```

### src/gui/react_bot_wizard.py

Imported by 1. Imports 5.

```mermaid
flowchart LR
    n_src_gui_react_bot_wizard_py["src/gui/react_bot_wizard.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_bot_wizard_py
    n_src_gui_react_bot_wizard_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_bot_wizard_py --> n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"]
    n_src_gui_react_bot_wizard_py --> n_src_gui_main_tabs_class_filter_surface_py["src/gui/main_tabs/class_filter_surface.py"]
    n_src_gui_react_bot_wizard_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
    n_src_gui_react_bot_wizard_py --> n_src_gui_venue_wait_py["src/gui/venue_wait.py"]
```

### src/gui/react_buy_confirmation.py

Imported by 1. Imports 4.

```mermaid
flowchart LR
    n_src_gui_react_buy_confirmation_py["src/gui/react_buy_confirmation.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_buy_confirmation_py
    n_src_gui_react_buy_confirmation_py --> n_src_gui_buy_confirmation_dialog_py["src/gui/buy_confirmation_dialog.py"]
    n_src_gui_react_buy_confirmation_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_buy_confirmation_py --> n_src_gui_main_tabs_buy_confirmation_surface_py["src/gui/main_tabs/buy_confirmation_surface.py"]
    n_src_gui_react_buy_confirmation_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
```

### src/gui/react_charts_tab.py

Imported by 1. Imports 13.

```mermaid
flowchart LR
    n_src_gui_react_charts_tab_py["src/gui/react_charts_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_charts_tab_py
    n_src_gui_react_charts_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_react_charts_tab_py --> n_src__variant_py["src/_variant.py"]
    n_src_gui_react_charts_tab_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_react_charts_tab_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_react_charts_tab_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_react_charts_tab_py --> n_src_exchange_chart_data_py["src/exchange/chart_data.py"]
    n_src_gui_react_charts_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_charts_tab_py --> n_src_gui_main_tabs_design_system_surface_py["src/gui/main_tabs/design_system_surface.py"]
    n_src_gui_react_charts_tab_py --> n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"]
    n_src_gui_react_charts_tab_py --> n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"]
    n_src_gui_react_charts_tab_py --> n_src_gui_native_chart_py["src/gui/native_chart.py"]
    n_src_gui_react_charts_tab_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
    n_src_gui_react_charts_tab_py --> n_src_gui_react_main_window_py["src/gui/react_main_window.py"]
```

### src/gui/react_console_tab.py

Imported by 1. Imports 4.

```mermaid
flowchart LR
    n_src_gui_react_console_tab_py["src/gui/react_console_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_console_tab_py
    n_src_gui_react_console_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_console_tab_py --> n_src_gui_main_tabs_console_log_handler_py["src/gui/main_tabs/console_log_handler.py"]
    n_src_gui_react_console_tab_py --> n_src_gui_main_tabs_console_tab_surface_py["src/gui/main_tabs/console_tab_surface.py"]
    n_src_gui_react_console_tab_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
```

### src/gui/react_dashboard_stat_card.py

Imported by 2. Imports 8.

```mermaid
flowchart LR
    n_src_gui_react_dashboard_stat_card_py["src/gui/react_dashboard_stat_card.py"]
    n_src_gui_main_tabs_header_strip_py["src/gui/main_tabs/header_strip.py"] --> n_src_gui_react_dashboard_stat_card_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_dashboard_stat_card_py
    n_src_gui_react_dashboard_stat_card_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_dashboard_stat_card_py --> n_src_gui_main_tabs_dashboard_stat_card_surface_py["src/gui/main_tabs/dashboard_stat_card_surface.py"]
    n_src_gui_react_dashboard_stat_card_py --> n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"]
    n_src_gui_react_dashboard_stat_card_py --> n_src_gui_main_tabs_privacy_dot_surface_py["src/gui/main_tabs/privacy_dot_surface.py"]
    n_src_gui_react_dashboard_stat_card_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
    n_src_gui_react_dashboard_stat_card_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_react_dashboard_stat_card_py --> n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"]
    n_src_gui_react_dashboard_stat_card_py --> n_src_gui_widgets_dashboard_stat_card_py["src/gui/widgets/dashboard_stat_card.py"]
```

### src/gui/react_empty_tab.py

Imported by 1. Imports 4.

```mermaid
flowchart LR
    n_src_gui_react_empty_tab_py["src/gui/react_empty_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_empty_tab_py
    n_src_gui_react_empty_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_empty_tab_py --> n_src_gui_main_tabs_empty_tabs_py["src/gui/main_tabs/empty_tabs.py"]
    n_src_gui_react_empty_tab_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
    n_src_gui_react_empty_tab_py --> n_src_gui_react_main_window_py["src/gui/react_main_window.py"]
```

### src/gui/react_exchange_tab.py

Imported by 2. Imports 13.

```mermaid
flowchart LR
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"]
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_react_exchange_tab_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_exchange_tab_py
    n_src_gui_react_exchange_tab_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_react_exchange_tab_py --> n_src_core_safe_url_py["src/core/safe_url.py"]
    n_src_gui_react_exchange_tab_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_react_exchange_tab_py --> n_src_exchange_api_load_monitor_py["src/exchange/api_load_monitor.py"]
    n_src_gui_react_exchange_tab_py --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_gui_react_exchange_tab_py --> n_src_gui_crypto_news_ticker_py["src/gui/crypto_news_ticker.py"]
    n_src_gui_react_exchange_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_exchange_tab_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_react_exchange_tab_py --> n_src_gui_main_tabs_crypto_news_ticker_surface_py["src/gui/main_tabs/crypto_news_ticker_surface.py"]
    n_src_gui_react_exchange_tab_py --> n_src_gui_main_tabs_design_system_surface_py["src/gui/main_tabs/design_system_surface.py"]
    n_src_gui_react_exchange_tab_py --> n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"]
    n_src_gui_react_exchange_tab_py --> n_src_gui_main_tabs_extractor_bot_table_surface_py["src/gui/main_tabs/extractor_bot_table_surface.py"]
    n_src_gui_react_exchange_tab_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
```

### src/gui/react_fleet_menu.py

Imported by 1. Imports 3.

```mermaid
flowchart LR
    n_src_gui_react_fleet_menu_py["src/gui/react_fleet_menu.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_fleet_menu_py
    n_src_gui_react_fleet_menu_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_fleet_menu_py --> n_src_gui_main_tabs_fleet_menu_surface_py["src/gui/main_tabs/fleet_menu_surface.py"]
    n_src_gui_react_fleet_menu_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
```

### src/gui/react_history_panel.py

Imported by 33. Imports 5.

```mermaid
flowchart LR
    n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
    n_dev_harness_harness_gui_archetype_py["dev_harness/harness/gui_archetype.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_paper_paper_react_bot_wizard_py["src/gui/paper/paper_react_bot_wizard.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_alerts_tab_py["src/gui/react_alerts_tab.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_bot_wizard_py["src/gui/react_bot_wizard.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_buy_confirmation_py["src/gui/react_buy_confirmation.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_charts_tab_py["src/gui/react_charts_tab.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_console_tab_py["src/gui/react_console_tab.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_dashboard_stat_card_py["src/gui/react_dashboard_stat_card.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_empty_tab_py["src/gui/react_empty_tab.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_fleet_menu_py["src/gui/react_fleet_menu.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_history_tab_py["src/gui/react_history_tab.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_main_window_py["src/gui/react_main_window.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_market_inspector_tab_py["src/gui/react_market_inspector_tab.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_settings_dialog_py["src/gui/react_settings_dialog.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_spendable_profits_py["src/gui/react_spendable_profits.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_start_all_progress_py["src/gui/react_start_all_progress.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_system_status_tab_py["src/gui/react_system_status_tab.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_venue_tree_py["src/gui/react_venue_tree.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_simulator_sim_react_bot_wizard_py["src/gui/simulator/sim_react_bot_wizard.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_history_panel_py
    n_unreached_gui_react_crypto_news_ticker_py["unreached/gui/react_crypto_news_ticker.py"] --> n_src_gui_react_history_panel_py
    n_unreached_gui_react_simulator_tab_py["unreached/gui/react_simulator_tab.py"] --> n_src_gui_react_history_panel_py
    n_unreached_gui_react_status_log_py["unreached/gui/react_status_log.py"] --> n_src_gui_react_history_panel_py
    n_src_gui_react_history_panel_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_react_history_panel_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_react_history_panel_py --> n_src_exchange_history_read_contract_py["src/exchange/history_read_contract.py"]
    n_src_gui_react_history_panel_py --> n_src_gui_theme_engine_py["src/gui/theme_engine.py"]
    n_src_gui_react_history_panel_py --> n_src_gui_tradingview_chart_py["src/gui/tradingview_chart.py"]
```

### src/gui/react_history_tab.py

Imported by 1. Imports 7.

```mermaid
flowchart LR
    n_src_gui_react_history_tab_py["src/gui/react_history_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_history_tab_py
    n_src_gui_react_history_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_react_history_tab_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_react_history_tab_py --> n_src_exchange_history_read_contract_py["src/exchange/history_read_contract.py"]
    n_src_gui_react_history_tab_py --> n_src_gui_history_tab_py["src/gui/history_tab.py"]
    n_src_gui_react_history_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_history_tab_py --> n_src_gui_main_tabs_history_tab_surface_py["src/gui/main_tabs/history_tab_surface.py"]
    n_src_gui_react_history_tab_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
```

### src/gui/react_main_window.py

Imported by 6. Imports 6.

```mermaid
flowchart LR
    n_src_gui_react_main_window_py["src/gui/react_main_window.py"]
    n_src_gui_react_charts_tab_py["src/gui/react_charts_tab.py"] --> n_src_gui_react_main_window_py
    n_src_gui_react_empty_tab_py["src/gui/react_empty_tab.py"] --> n_src_gui_react_main_window_py
    n_src_gui_react_system_status_tab_py["src/gui/react_system_status_tab.py"] --> n_src_gui_react_main_window_py
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] --> n_src_gui_react_main_window_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui_react_main_window_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_main_window_py
    n_src_gui_react_main_window_py --> n_src_gui_main_tab_book_py["src/gui/main_tab_book.py"]
    n_src_gui_react_main_window_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_main_window_py --> n_src_gui_main_tabs_design_system_surface_py["src/gui/main_tabs/design_system_surface.py"]
    n_src_gui_react_main_window_py --> n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"]
    n_src_gui_react_main_window_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_react_main_window_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
```

### src/gui/react_market_inspector_tab.py

Imported by 1. Imports 10.

```mermaid
flowchart LR
    n_src_gui_react_market_inspector_tab_py["src/gui/react_market_inspector_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_market_inspector_tab_py
    n_src_gui_react_market_inspector_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_react_market_inspector_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_react_market_inspector_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_market_inspector_tab_py --> n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"]
    n_src_gui_react_market_inspector_tab_py --> n_src_gui_main_tabs_market_inspector_topologies_surface_py["src/gui/main_tabs/market_inspector_topologies_surface.py"]
    n_src_gui_react_market_inspector_tab_py --> n_src_gui_market_inspector_py["src/gui/market_inspector.py"]
    n_src_gui_react_market_inspector_tab_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
    n_src_gui_react_market_inspector_tab_py --> n_src_gui_sign_in_view_py["src/gui/sign_in_view.py"]
    n_src_gui_react_market_inspector_tab_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_react_market_inspector_tab_py --> n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"]
```

### src/gui/react_settings_dialog.py

Imported by 1. Imports 6.

```mermaid
flowchart LR
    n_src_gui_react_settings_dialog_py["src/gui/react_settings_dialog.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_settings_dialog_py
    n_src_gui_react_settings_dialog_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_settings_dialog_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_react_settings_dialog_py --> n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"]
    n_src_gui_react_settings_dialog_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
    n_src_gui_react_settings_dialog_py --> n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"]
    n_src_gui_react_settings_dialog_py --> n_src_gui_theme_engine_py["src/gui/theme_engine.py"]
```

### src/gui/react_spendable_profits.py

Imported by 1. Imports 7.

```mermaid
flowchart LR
    n_src_gui_react_spendable_profits_py["src/gui/react_spendable_profits.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_spendable_profits_py
    n_src_gui_react_spendable_profits_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_spendable_profits_py --> n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"]
    n_src_gui_react_spendable_profits_py --> n_src_gui_main_tabs_privacy_dot_surface_py["src/gui/main_tabs/privacy_dot_surface.py"]
    n_src_gui_react_spendable_profits_py --> n_src_gui_main_tabs_spendable_profits_surface_py["src/gui/main_tabs/spendable_profits_surface.py"]
    n_src_gui_react_spendable_profits_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
    n_src_gui_react_spendable_profits_py --> n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"]
    n_src_gui_react_spendable_profits_py --> n_src_gui_widgets_spendable_profits_py["src/gui/widgets/spendable_profits.py"]
```

### src/gui/react_start_all_progress.py

Imported by 1. Imports 4.

```mermaid
flowchart LR
    n_src_gui_react_start_all_progress_py["src/gui/react_start_all_progress.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_start_all_progress_py
    n_src_gui_react_start_all_progress_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_start_all_progress_py --> n_src_gui_main_tabs_start_all_progress_surface_py["src/gui/main_tabs/start_all_progress_surface.py"]
    n_src_gui_react_start_all_progress_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
    n_src_gui_react_start_all_progress_py --> n_src_gui_start_all_progress_dialog_py["src/gui/start_all_progress_dialog.py"]
```

### src/gui/react_system_status_tab.py

Imported by 1. Imports 7.

```mermaid
flowchart LR
    n_src_gui_react_system_status_tab_py["src/gui/react_system_status_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_system_status_tab_py
    n_src_gui_react_system_status_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_react_system_status_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_react_system_status_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_react_system_status_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_system_status_tab_py --> n_src_gui_main_tabs_system_status_tab_surface_py["src/gui/main_tabs/system_status_tab_surface.py"]
    n_src_gui_react_system_status_tab_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
    n_src_gui_react_system_status_tab_py --> n_src_gui_react_main_window_py["src/gui/react_main_window.py"]
```

### src/gui/react_trading_tab.py

Imported by 4. Imports 11.

```mermaid
flowchart LR
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_react_trading_tab_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_react_trading_tab_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui_react_trading_tab_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_trading_tab_py
    n_src_gui_react_trading_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_trading_tab_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_react_trading_tab_py --> n_src_gui_main_tabs_crypto_news_ticker_surface_py["src/gui/main_tabs/crypto_news_ticker_surface.py"]
    n_src_gui_react_trading_tab_py --> n_src_gui_main_tabs_design_system_surface_py["src/gui/main_tabs/design_system_surface.py"]
    n_src_gui_react_trading_tab_py --> n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"]
    n_src_gui_react_trading_tab_py --> n_src_gui_main_tabs_extractor_bot_table_surface_py["src/gui/main_tabs/extractor_bot_table_surface.py"]
    n_src_gui_react_trading_tab_py --> n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
    n_src_gui_react_trading_tab_py --> n_src_gui_main_tabs_status_log_surface_py["src/gui/main_tabs/status_log_surface.py"]
    n_src_gui_react_trading_tab_py --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_src_gui_react_trading_tab_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
    n_src_gui_react_trading_tab_py --> n_src_gui_react_main_window_py["src/gui/react_main_window.py"]
```

### src/gui/react_venue_tree.py

Imported by 1. Imports 4.

```mermaid
flowchart LR
    n_src_gui_react_venue_tree_py["src/gui/react_venue_tree.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_react_venue_tree_py
    n_src_gui_react_venue_tree_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_react_venue_tree_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_react_venue_tree_py --> n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"]
    n_src_gui_react_venue_tree_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
```

### src/gui/read_slot.py

Imported by 2. Imports 2.

```mermaid
flowchart LR
    n_src_gui_read_slot_py["src/gui/read_slot.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_read_slot_py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_gui_read_slot_py
    n_src_gui_read_slot_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_read_slot_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
```

### src/gui/read_timeframe_combo.py

Imported by 4. Imports 2.

```mermaid
flowchart LR
    n_src_gui_read_timeframe_combo_py["src/gui/read_timeframe_combo.py"]
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_gui_read_timeframe_combo_py
    n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"] --> n_src_gui_read_timeframe_combo_py
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src_gui_read_timeframe_combo_py
    n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"] --> n_src_gui_read_timeframe_combo_py
    n_src_gui_read_timeframe_combo_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_read_timeframe_combo_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
```

### src/gui/settings_dialog.py

Imported by 3. Imports 34.

```mermaid
flowchart LR
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"]
    n_src_gui_react_settings_dialog_py["src/gui/react_settings_dialog.py"] --> n_src_gui_settings_dialog_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_settings_dialog_py
    n_tools_capture_screen_figure_py["tools/capture_screen_figure.py"] --> n_src_gui_settings_dialog_py
    n_src_gui_settings_dialog_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_settings_dialog_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_settings_dialog_py --> n_src_core_encryption_py["src/core/encryption.py"]
    n_src_gui_settings_dialog_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_gui_settings_dialog_py --> n_src_core_sms_engine_py["src/core/sms_engine.py"]
    n_src_gui_settings_dialog_py --> n_src_core_sound_engine_py["src/core/sound_engine.py"]
    n_src_gui_settings_dialog_py --> n_src_core_state_manager_py["src/core/state_manager.py"]
    n_src_gui_settings_dialog_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_settings_dialog_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_gui_settings_dialog_py --> n_src_exchange_api_validator_py["src/exchange/api_validator.py"]
    n_src_gui_settings_dialog_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_gui_settings_dialog_py --> n_src_exchange_credential_state_py["src/exchange/credential_state.py"]
    n_src_gui_settings_dialog_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_settings_dialog_py --> n_src_gui_fleet_unlock_dialog_py["src/gui/fleet_unlock_dialog.py"]
    n_src_gui_settings_dialog_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_settings_dialog_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_settings_dialog_py --> n_src_gui_main_tabs_init_wizard_surface_py["src/gui/main_tabs/init_wizard_surface.py"]
    n_src_gui_settings_dialog_py --> n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"]
    n_src_gui_settings_dialog_py --> n_src_gui_qt_safe_events_py["src/gui/qt_safe_events.py"]
    n_src_gui_settings_dialog_py --> n_src_gui_sign_in_view_py["src/gui/sign_in_view.py"]
    n_src_gui_settings_dialog_py --> n_src_gui_theme_engine_py["src/gui/theme_engine.py"]
    n_src_gui_settings_dialog_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_settings_dialog_py --> n_src_gui_venue_wait_py["src/gui/venue_wait.py"]
    n_src_gui_settings_dialog_py --> n_src_paper___init___py["src/paper/__init__.py"]
    n_src_gui_settings_dialog_py --> n_src_paper_paper_options_py["src/paper/paper_options.py"]
    n_src_gui_settings_dialog_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_gui_settings_dialog_py --> n_src_simulator_sim_options_py["src/simulator/sim_options.py"]
    n_src_gui_settings_dialog_py --> n_src_stocks___init___py["src/stocks/__init__.py"]
    n_src_gui_settings_dialog_py --> n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"]
    n_src_gui_settings_dialog_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_settings_dialog_py --> n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"]
    n_src_gui_settings_dialog_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_settings_dialog_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_settings_dialog_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/gui/sign_in_view.py

Imported by 3. Imports 2.

```mermaid
flowchart LR
    n_src_gui_sign_in_view_py["src/gui/sign_in_view.py"]
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_gui_sign_in_view_py
    n_src_gui_react_market_inspector_tab_py["src/gui/react_market_inspector_tab.py"] --> n_src_gui_sign_in_view_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_gui_sign_in_view_py
    n_src_gui_sign_in_view_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_sign_in_view_py --> n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"]
```

### src/gui/simulator_tab.py

Imported by 1. Imports 8.

```mermaid
flowchart LR
    n_src_gui_simulator_tab_py["src/gui/simulator_tab.py"]
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_gui_simulator_tab_py
    n_src_gui_simulator_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_simulator_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_simulator_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_simulator_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_simulator_tab_py --> n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"]
    n_src_gui_simulator_tab_py --> n_src_gui_native_chart_py["src/gui/native_chart.py"]
    n_src_gui_simulator_tab_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_gui_simulator_tab_py --> n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"]
```

### src/gui/start_all_progress_dialog.py

Imported by 2. Imports 6.

```mermaid
flowchart LR
    n_src_gui_start_all_progress_dialog_py["src/gui/start_all_progress_dialog.py"]
    n_src_gui_react_start_all_progress_py["src/gui/react_start_all_progress.py"] --> n_src_gui_start_all_progress_dialog_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_start_all_progress_dialog_py
    n_src_gui_start_all_progress_dialog_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_start_all_progress_dialog_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_start_all_progress_dialog_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_gui_start_all_progress_dialog_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_start_all_progress_dialog_py --> n_src_gui_main_tabs_start_all_progress_surface_py["src/gui/main_tabs/start_all_progress_surface.py"]
    n_src_gui_start_all_progress_dialog_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/table_cells.py

Imported by 2. Imports 13.

```mermaid
flowchart LR
    n_src_gui_table_cells_py["src/gui/table_cells.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_table_cells_py
    n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"] --> n_src_gui_table_cells_py
    n_src_gui_table_cells_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_table_cells_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_table_cells_py --> n_src_core_price_age_py["src/core/price_age.py"]
    n_src_gui_table_cells_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_table_cells_py --> n_src_exchange_currency_rate_monitor_py["src/exchange/currency_rate_monitor.py"]
    n_src_gui_table_cells_py --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_gui_table_cells_py --> n_src_exchange_market_pairs_scout_py["src/exchange/market_pairs_scout.py"]
    n_src_gui_table_cells_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_table_cells_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_table_cells_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_table_cells_py --> n_src_gui_main_tabs_table_cells_surface_py["src/gui/main_tabs/table_cells_surface.py"]
    n_src_gui_table_cells_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_table_cells_py --> n_src_trading_target_bands_py["src/trading/target_bands.py"]
```

### src/gui/theme_engine.py

Imported by 20. Imports 4.

```mermaid
flowchart LR
    n_src_gui_theme_engine_py["src/gui/theme_engine.py"]
    n_main_py["main.py"] --> n_src_gui_theme_engine_py
    n_src_gui_main_tabs_audio_suite_surface_py["src/gui/main_tabs/audio_suite_surface.py"] --> n_src_gui_theme_engine_py
    n_src_gui_main_tabs_charts_tab_py["src/gui/main_tabs/charts_tab.py"] --> n_src_gui_theme_engine_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_gui_theme_engine_py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_gui_theme_engine_py
    n_src_gui_main_tabs_theme_engine_surface_py["src/gui/main_tabs/theme_engine_surface.py"] --> n_src_gui_theme_engine_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_theme_engine_py
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src_gui_theme_engine_py
    n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"] --> n_src_gui_theme_engine_py
    n_src_gui_react_settings_dialog_py["src/gui/react_settings_dialog.py"] --> n_src_gui_theme_engine_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_gui_theme_engine_py
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] --> n_src_gui_theme_engine_py
    n_src_gui_simulator_sim_react_bot_wizard_py["src/gui/simulator/sim_react_bot_wizard.py"] --> n_src_gui_theme_engine_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui_theme_engine_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_gui_theme_engine_py
    n_src_gui_theme_watch_py["src/gui/theme_watch.py"] --> n_src_gui_theme_engine_py
    n_src_gui_tooltips_py["src/gui/tooltips.py"] --> n_src_gui_theme_engine_py
    n_src_gui_tradingview_chart_py["src/gui/tradingview_chart.py"] --> n_src_gui_theme_engine_py
    n_src_gui_visualizer_growth_stage_py["src/gui/visualizer/growth_stage.py"] --> n_src_gui_theme_engine_py
    n_tools_capture_screen_figure_py["tools/capture_screen_figure.py"] --> n_src_gui_theme_engine_py
    n_src_gui_theme_engine_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_theme_engine_py --> n_src_core_contrast_py["src/core/contrast.py"]
    n_src_gui_theme_engine_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_gui_theme_engine_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
```

### src/gui/theme_watch.py

Imported by 1. Imports 1.

```mermaid
flowchart LR
    n_src_gui_theme_watch_py["src/gui/theme_watch.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_theme_watch_py
    n_src_gui_theme_watch_py --> n_src_gui_theme_engine_py["src/gui/theme_engine.py"]
```

### src/gui/tooltips.py

Imported by 69. Imports 2.

```mermaid
flowchart LR
    n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_main_py["main.py"] --> n_src_gui_tooltips_py
    n_src_gui_alerts_tab_py["src/gui/alerts_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_boost_box_py["src/gui/boost_box.py"] --> n_src_gui_tooltips_py
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_tooltips_py
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_gui_tooltips_py
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_gui_tooltips_py
    n_src_gui_buy_confirmation_dialog_py["src/gui/buy_confirmation_dialog.py"] --> n_src_gui_tooltips_py
    n_src_gui_crypto_news_ticker_py["src/gui/crypto_news_ticker.py"] --> n_src_gui_tooltips_py
    n_src_gui_fleet_import_dialog_py["src/gui/fleet_import_dialog.py"] --> n_src_gui_tooltips_py
    n_src_gui_fleet_menu_py["src/gui/fleet_menu.py"] --> n_src_gui_tooltips_py
    n_src_gui_fleet_unlock_dialog_py["src/gui/fleet_unlock_dialog.py"] --> n_src_gui_tooltips_py
    n_src_gui_history_qt_table_py["src/gui/history_qt_table.py"] --> n_src_gui_tooltips_py
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_gui_tooltips_py
    n_src_gui_instance_consent_dialog_py["src/gui/instance_consent_dialog.py"] --> n_src_gui_tooltips_py
    n_src_gui_live_settings_bot_swarm_tab_py["src/gui/live_settings/bot_swarm_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"] --> n_src_gui_tooltips_py
    n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"] --> n_src_gui_tooltips_py
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_live_settings_phantom_bots_tab_py["src/gui/live_settings/phantom_bots_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_live_settings_positions_held_tab_py["src/gui/live_settings/positions_held_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_live_settings_status_tab_py["src/gui/live_settings/status_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_main_tab_book_py["src/gui/main_tab_book.py"] --> n_src_gui_tooltips_py
    n_src_gui_main_tabs_header_strip_py["src/gui/main_tabs/header_strip.py"] --> n_src_gui_tooltips_py
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_tooltips_py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_gui_tooltips_py
    n_src_gui_market_inspector_topologies_py["src/gui/market_inspector_topologies.py"] --> n_src_gui_tooltips_py
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src_gui_tooltips_py
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_gui_tooltips_py
    n_src_gui_paper_paper_bot_swarm_tab_py["src/gui/paper/paper_bot_swarm_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src_gui_tooltips_py
    n_src_gui_paper_paper_exchange_tab_py["src/gui/paper/paper_exchange_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_paper_paper_phantom_bots_tab_py["src/gui/paper/paper_phantom_bots_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_paper_paper_positions_held_tab_py["src/gui/paper/paper_positions_held_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_paper_paper_settings_tab_py["src/gui/paper/paper_settings_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_qt_console_tab_py["src/gui/qt_console_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_qt_system_status_tab_py["src/gui/qt_system_status_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_react_dashboard_stat_card_py["src/gui/react_dashboard_stat_card.py"] --> n_src_gui_tooltips_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_gui_tooltips_py
    n_src_gui_simulator_sim_bot_detail_py["src/gui/simulator/sim_bot_detail.py"] --> n_src_gui_tooltips_py
    n_src_gui_simulator_sim_bot_swarm_tab_py["src/gui/simulator/sim_bot_swarm_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"] --> n_src_gui_tooltips_py
    n_src_gui_simulator_sim_exchange_tab_py["src/gui/simulator/sim_exchange_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_simulator_sim_indicator_panel_py["src/gui/simulator/sim_indicator_panel.py"] --> n_src_gui_tooltips_py
    n_src_gui_simulator_sim_phantom_bots_tab_py["src/gui/simulator/sim_phantom_bots_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_simulator_sim_positions_held_tab_py["src/gui/simulator/sim_positions_held_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_simulator_sim_settings_tab_py["src/gui/simulator/sim_settings_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_simulator_sim_stack_tranches_tab_py["src/gui/simulator/sim_stack_tranches_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_start_all_progress_dialog_py["src/gui/start_all_progress_dialog.py"] --> n_src_gui_tooltips_py
    n_src_gui_venue_tree_window_py["src/gui/venue_tree_window.py"] --> n_src_gui_tooltips_py
    n_src_gui_visualizer_bot_node_py["src/gui/visualizer/bot_node.py"] --> n_src_gui_tooltips_py
    n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"] --> n_src_gui_tooltips_py
    n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"] --> n_src_gui_tooltips_py
    n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"] --> n_src_gui_tooltips_py
    n_src_gui_widgets_dashboard_stat_card_py["src/gui/widgets/dashboard_stat_card.py"] --> n_src_gui_tooltips_py
    n_src_gui_widgets_exchange_tab_py["src/gui/widgets/exchange_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"] --> n_src_gui_tooltips_py
    n_src_gui_widgets_privacy_dot_py["src/gui/widgets/privacy_dot.py"] --> n_src_gui_tooltips_py
    n_src_gui_widgets_spendable_profits_py["src/gui/widgets/spendable_profits.py"] --> n_src_gui_tooltips_py
    n_src_gui_widgets_trade_charts_tab_py["src/gui/widgets/trade_charts_tab.py"] --> n_src_gui_tooltips_py
    n_src_gui_widgets_zone_timing_row_py["src/gui/widgets/zone_timing_row.py"] --> n_src_gui_tooltips_py
    n_src_gui_tooltips_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_tooltips_py --> n_src_gui_theme_engine_py["src/gui/theme_engine.py"]
```

### src/gui/trade_calculator_dialog.py

Imported by 1. Imports 3.

```mermaid
flowchart LR
    n_src_gui_trade_calculator_dialog_py["src/gui/trade_calculator_dialog.py"]
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src_gui_trade_calculator_dialog_py
    n_src_gui_trade_calculator_dialog_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_trade_calculator_dialog_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_trade_calculator_dialog_py --> n_src_trading_trade_calculator_py["src/trading/trade_calculator.py"]
```

### src/gui/tradingview_chart.py

Imported by 2. Imports 1.

```mermaid
flowchart LR
    n_src_gui_tradingview_chart_py["src/gui/tradingview_chart.py"]
    n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"] --> n_src_gui_tradingview_chart_py
    n_unreached_gui_stock_main_window_py["unreached/gui/stock_main_window.py"] --> n_src_gui_tradingview_chart_py
    n_src_gui_tradingview_chart_py --> n_src_gui_theme_engine_py["src/gui/theme_engine.py"]
```

### src/gui/variant_surface.py

Imported by 20. Imports 59.

```mermaid
flowchart LR
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
    n_src_gui_buy_confirmation_dialog_py["src/gui/buy_confirmation_dialog.py"] --> n_src_gui_variant_surface_py
    n_src_gui_fleet_creation_py["src/gui/fleet_creation.py"] --> n_src_gui_variant_surface_py
    n_src_gui_history_table_variant_py["src/gui/history_table_variant.py"] --> n_src_gui_variant_surface_py
    n_src_gui_main_tabs_bot_swarm_tab_py["src/gui/main_tabs/bot_swarm_tab.py"] --> n_src_gui_variant_surface_py
    n_src_gui_main_tabs_charts_tab_py["src/gui/main_tabs/charts_tab.py"] --> n_src_gui_variant_surface_py
    n_src_gui_main_tabs_console_tab_py["src/gui/main_tabs/console_tab.py"] --> n_src_gui_variant_surface_py
    n_src_gui_main_tabs_empty_tabs_py["src/gui/main_tabs/empty_tabs.py"] --> n_src_gui_variant_surface_py
    n_src_gui_main_tabs_header_strip_py["src/gui/main_tabs/header_strip.py"] --> n_src_gui_variant_surface_py
    n_src_gui_main_tabs_history_tab_py["src/gui/main_tabs/history_tab.py"] --> n_src_gui_variant_surface_py
    n_src_gui_main_tabs_market_inspector_tab_py["src/gui/main_tabs/market_inspector_tab.py"] --> n_src_gui_variant_surface_py
    n_src_gui_main_tabs_paper_trader_tab_py["src/gui/main_tabs/paper_trader_tab.py"] --> n_src_gui_variant_surface_py
    n_src_gui_main_tabs_simulator_tab_py["src/gui/main_tabs/simulator_tab.py"] --> n_src_gui_variant_surface_py
    n_src_gui_main_tabs_system_status_tab_py["src/gui/main_tabs/system_status_tab.py"] --> n_src_gui_variant_surface_py
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_gui_variant_surface_py
    n_src_gui_main_tabs_venue_tree_py["src/gui/main_tabs/venue_tree.py"] --> n_src_gui_variant_surface_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_variant_surface_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_variant_surface_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_variant_surface_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui_variant_surface_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_gui_variant_surface_py
    n_src_gui_variant_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_variant_surface_py --> n_src__variant_py["src/_variant.py"]
    n_src_gui_variant_surface_py --> n_src_gui_alerts_tab_py["src/gui/alerts_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"]
    n_src_gui_variant_surface_py --> n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"]
    n_src_gui_variant_surface_py --> n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"]
    n_src_gui_variant_surface_py --> n_src_gui_buy_confirmation_dialog_py["src/gui/buy_confirmation_dialog.py"]
    n_src_gui_variant_surface_py --> n_src_gui_fleet_menu_py["src/gui/fleet_menu.py"]
    n_src_gui_variant_surface_py --> n_src_gui_history_qt_table_py["src/gui/history_qt_table.py"]
    n_src_gui_variant_surface_py --> n_src_gui_history_tab_py["src/gui/history_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_main_tab_book_py["src/gui/main_tab_book.py"]
    n_src_gui_variant_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_variant_surface_py --> n_src_gui_main_tabs_empty_tabs_py["src/gui/main_tabs/empty_tabs.py"]
    n_src_gui_variant_surface_py --> n_src_gui_market_inspector_py["src/gui/market_inspector.py"]
    n_src_gui_variant_surface_py --> n_src_gui_paper___init___py["src/gui/paper/__init__.py"]
    n_src_gui_variant_surface_py --> n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"]
    n_src_gui_variant_surface_py --> n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"]
    n_src_gui_variant_surface_py --> n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"]
    n_src_gui_variant_surface_py --> n_src_gui_paper_paper_react_bot_wizard_py["src/gui/paper/paper_react_bot_wizard.py"]
    n_src_gui_variant_surface_py --> n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_qt_console_tab_py["src/gui/qt_console_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_qt_system_status_tab_py["src/gui/qt_system_status_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_alerts_tab_py["src/gui/react_alerts_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_bot_wizard_py["src/gui/react_bot_wizard.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_buy_confirmation_py["src/gui/react_buy_confirmation.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_charts_tab_py["src/gui/react_charts_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_console_tab_py["src/gui/react_console_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_dashboard_stat_card_py["src/gui/react_dashboard_stat_card.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_empty_tab_py["src/gui/react_empty_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_fleet_menu_py["src/gui/react_fleet_menu.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_history_tab_py["src/gui/react_history_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_main_window_py["src/gui/react_main_window.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_market_inspector_tab_py["src/gui/react_market_inspector_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_settings_dialog_py["src/gui/react_settings_dialog.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_spendable_profits_py["src/gui/react_spendable_profits.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_start_all_progress_py["src/gui/react_start_all_progress.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_system_status_tab_py["src/gui/react_system_status_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_react_venue_tree_py["src/gui/react_venue_tree.py"]
    n_src_gui_variant_surface_py --> n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"]
    n_src_gui_variant_surface_py --> n_src_gui_simulator___init___py["src/gui/simulator/__init__.py"]
    n_src_gui_variant_surface_py --> n_src_gui_simulator_sim_bot_detail_py["src/gui/simulator/sim_bot_detail.py"]
    n_src_gui_variant_surface_py --> n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"]
    n_src_gui_variant_surface_py --> n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"]
    n_src_gui_variant_surface_py --> n_src_gui_simulator_sim_react_bot_wizard_py["src/gui/simulator/sim_react_bot_wizard.py"]
    n_src_gui_variant_surface_py --> n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_start_all_progress_dialog_py["src/gui/start_all_progress_dialog.py"]
    n_src_gui_variant_surface_py --> n_src_gui_venue_tree_window_py["src/gui/venue_tree_window.py"]
    n_src_gui_variant_surface_py --> n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"]
    n_src_gui_variant_surface_py --> n_src_gui_widgets_dashboard_stat_card_py["src/gui/widgets/dashboard_stat_card.py"]
    n_src_gui_variant_surface_py --> n_src_gui_widgets_exchange_tab_py["src/gui/widgets/exchange_tab.py"]
    n_src_gui_variant_surface_py --> n_src_gui_widgets_spendable_profits_py["src/gui/widgets/spendable_profits.py"]
    n_src_gui_variant_surface_py --> n_src_gui_widgets_trade_charts_tab_py["src/gui/widgets/trade_charts_tab.py"]
```

### src/gui/venue_tree_window.py

Imported by 1. Imports 6.

```mermaid
flowchart LR
    n_src_gui_venue_tree_window_py["src/gui/venue_tree_window.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_venue_tree_window_py
    n_src_gui_venue_tree_window_py --> n_src_gui_live_settings___init___py["src/gui/live_settings/__init__.py"]
    n_src_gui_venue_tree_window_py --> n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"]
    n_src_gui_venue_tree_window_py --> n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"]
    n_src_gui_venue_tree_window_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_venue_tree_window_py --> n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"]
    n_src_gui_venue_tree_window_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/venue_wait.py

Imported by 6. Imports 2.

```mermaid
flowchart LR
    n_src_gui_venue_wait_py["src/gui/venue_wait.py"]
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_gui_venue_wait_py
    n_src_gui_fleet_creation_py["src/gui/fleet_creation.py"] --> n_src_gui_venue_wait_py
    n_src_gui_main_tabs_class_filter_tab_py["src/gui/main_tabs/class_filter_tab.py"] --> n_src_gui_venue_wait_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_venue_wait_py
    n_src_gui_react_bot_wizard_py["src/gui/react_bot_wizard.py"] --> n_src_gui_venue_wait_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_gui_venue_wait_py
    n_src_gui_venue_wait_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_venue_wait_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
```
