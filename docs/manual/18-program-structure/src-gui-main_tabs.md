# Structure Map of src/gui/main_tabs

Reference. One chart for each of the 90 Python modules in `src/gui/main_tabs/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/gui/main_tabs/__init__.py

Imported by 166. Imports 0.

```mermaid
flowchart LR
    n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_dev_harness_harness_gui_archetype_py["dev_harness/harness/gui_archetype.py"] --> n_src_gui_main_tabs___init___py
    n_main_py["main.py"] --> n_src_gui_main_tabs___init___py
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_alerts_tab_py["src/gui/alerts_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_buy_confirmation_dialog_py["src/gui/buy_confirmation_dialog.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_crypto_news_ticker_py["src/gui/crypto_news_ticker.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_fleet_creation_py["src/gui/fleet_creation.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_fleet_menu_py["src/gui/fleet_menu.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_fleet_unlock_dialog_py["src/gui/fleet_unlock_dialog.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_instance_consent_dialog_py["src/gui/instance_consent_dialog.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_live_settings_bot_swarm_tab_py["src/gui/live_settings/bot_swarm_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_live_settings_market_inspector_tab_py["src/gui/live_settings/market_inspector_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_live_settings_phantom_bots_tab_py["src/gui/live_settings/phantom_bots_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_live_settings_positions_held_tab_py["src/gui/live_settings/positions_held_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_live_settings_status_tab_py["src/gui/live_settings/status_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tab_book_py["src/gui/main_tab_book.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_alerts_tab_surface_py["src/gui/main_tabs/alerts_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_analytics_tab_surface_py["src/gui/main_tabs/analytics_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_audio_suite_surface_py["src/gui/main_tabs/audio_suite_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_class_filter_tab_py["src/gui/main_tabs/class_filter_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_console_tab_py["src/gui/main_tabs/console_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_console_tab_surface_py["src/gui/main_tabs/console_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_dashboard_stat_card_surface_py["src/gui/main_tabs/dashboard_stat_card_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_fleet_unlock_surface_py["src/gui/main_tabs/fleet_unlock_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_fold_chrome_surface_py["src/gui/main_tabs/fold_chrome_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_header_strip_py["src/gui/main_tabs/header_strip.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_journal_tab_surface_py["src/gui/main_tabs/journal_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_quick_routing_surface_py["src/gui/main_tabs/quick_routing_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_risk_tab_surface_py["src/gui/main_tabs/risk_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_spendable_profits_surface_py["src/gui/main_tabs/spendable_profits_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_splash_screen_painter_py["src/gui/main_tabs/splash_screen_painter.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_venue_tree_py["src/gui/main_tabs/venue_tree.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_market_inspector_topologies_py["src/gui/market_inspector_topologies.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_bot_live_settings_surface_py["src/gui/paper/paper_bot_live_settings_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_bot_status_table_py["src/gui/paper/paper_bot_status_table.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_bot_status_table_surface_py["src/gui/paper/paper_bot_status_table_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_bot_swarm_tab_py["src/gui/paper/paper_bot_swarm_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_bot_swarm_tab_surface_py["src/gui/paper/paper_bot_swarm_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_bot_wizard_surface_py["src/gui/paper/paper_bot_wizard_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_exchange_tab_py["src/gui/paper/paper_exchange_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_fold_tranches_tab_surface_py["src/gui/paper/paper_fold_tranches_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_live_settings_tab_surface_py["src/gui/paper/paper_live_settings_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_live_status_tab_surface_py["src/gui/paper/paper_live_status_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_market_inspector_tab_py["src/gui/paper/paper_market_inspector_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_market_inspector_tab_surface_py["src/gui/paper/paper_market_inspector_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_phantom_bots_tab_py["src/gui/paper/paper_phantom_bots_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_phantom_bots_tab_surface_py["src/gui/paper/paper_phantom_bots_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_positions_held_surface_py["src/gui/paper/paper_positions_held_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_positions_held_tab_py["src/gui/paper/paper_positions_held_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_react_bot_wizard_py["src/gui/paper/paper_react_bot_wizard.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_settings_tab_py["src/gui/paper/paper_settings_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_stack_tranches_tab_surface_py["src/gui/paper/paper_stack_tranches_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_status_log_py["src/gui/paper/paper_status_log.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_qt_console_tab_py["src/gui/qt_console_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_qt_system_status_tab_py["src/gui/qt_system_status_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_alerts_tab_py["src/gui/react_alerts_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_bot_wizard_py["src/gui/react_bot_wizard.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_buy_confirmation_py["src/gui/react_buy_confirmation.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_charts_tab_py["src/gui/react_charts_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_console_tab_py["src/gui/react_console_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_dashboard_stat_card_py["src/gui/react_dashboard_stat_card.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_empty_tab_py["src/gui/react_empty_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_fleet_menu_py["src/gui/react_fleet_menu.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_history_tab_py["src/gui/react_history_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_main_window_py["src/gui/react_main_window.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_market_inspector_tab_py["src/gui/react_market_inspector_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_settings_dialog_py["src/gui/react_settings_dialog.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_spendable_profits_py["src/gui/react_spendable_profits.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_start_all_progress_py["src/gui/react_start_all_progress.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_system_status_tab_py["src/gui/react_system_status_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_react_venue_tree_py["src/gui/react_venue_tree.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_bot_detail_py["src/gui/simulator/sim_bot_detail.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_bot_live_settings_surface_py["src/gui/simulator/sim_bot_live_settings_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_bot_status_table_py["src/gui/simulator/sim_bot_status_table.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_bot_status_table_surface_py["src/gui/simulator/sim_bot_status_table_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_bot_swarm_tab_py["src/gui/simulator/sim_bot_swarm_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_bot_swarm_tab_surface_py["src/gui/simulator/sim_bot_swarm_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_bot_wizard_surface_py["src/gui/simulator/sim_bot_wizard_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_exchange_tab_py["src/gui/simulator/sim_exchange_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_exchange_tab_surface_py["src/gui/simulator/sim_exchange_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_fold_tranches_tab_surface_py["src/gui/simulator/sim_fold_tranches_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_indicator_panel_py["src/gui/simulator/sim_indicator_panel.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_live_settings_tab_surface_py["src/gui/simulator/sim_live_settings_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_live_status_tab_surface_py["src/gui/simulator/sim_live_status_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_market_inspector_tab_py["src/gui/simulator/sim_market_inspector_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_market_inspector_tab_surface_py["src/gui/simulator/sim_market_inspector_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_phantom_bots_tab_py["src/gui/simulator/sim_phantom_bots_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_phantom_bots_tab_surface_py["src/gui/simulator/sim_phantom_bots_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_positions_held_surface_py["src/gui/simulator/sim_positions_held_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_positions_held_tab_py["src/gui/simulator/sim_positions_held_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_react_bot_wizard_py["src/gui/simulator/sim_react_bot_wizard.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_settings_tab_py["src/gui/simulator/sim_settings_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_stack_tranches_tab_py["src/gui/simulator/sim_stack_tranches_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_stack_tranches_tab_surface_py["src/gui/simulator/sim_stack_tranches_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_status_log_py["src/gui/simulator/sim_status_log.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_simulator_tab_py["src/gui/simulator_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_start_all_progress_dialog_py["src/gui/start_all_progress_dialog.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_table_cells_py["src/gui/table_cells.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_venue_tree_window_py["src/gui/venue_tree_window.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_visualizer_bot_node_py["src/gui/visualizer/bot_node.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_visualizer_wire_canvas_py["src/gui/visualizer/wire_canvas.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_widgets_api_tester_tab_py["src/gui/widgets/api_tester_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_widgets_dashboard_stat_card_py["src/gui/widgets/dashboard_stat_card.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_widgets_exchange_tab_py["src/gui/widgets/exchange_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_widgets_header_parts_py["src/gui/widgets/header_parts.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_widgets_privacy_dot_py["src/gui/widgets/privacy_dot.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_widgets_spendable_profits_py["src/gui/widgets/spendable_profits.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_widgets_status_log_py["src/gui/widgets/status_log.py"] --> n_src_gui_main_tabs___init___py
    n_src_gui_widgets_trade_charts_tab_py["src/gui/widgets/trade_charts_tab.py"] --> n_src_gui_main_tabs___init___py
    n_src_trading_bot_presets_py["src/trading/bot_presets.py"] --> n_src_gui_main_tabs___init___py
    n_tools_capture_screen_figure_py["tools/capture_screen_figure.py"] --> n_src_gui_main_tabs___init___py
    n_unreached_gui_init_wizard_py["unreached/gui/init_wizard.py"] --> n_src_gui_main_tabs___init___py
    n_unreached_gui_launcher_py["unreached/gui/launcher.py"] --> n_src_gui_main_tabs___init___py
    n_unreached_gui_paper_paper_exchange_tab_surface_py["unreached/gui/paper/paper_exchange_tab_surface.py"] --> n_src_gui_main_tabs___init___py
    n_unreached_gui_react_crypto_news_ticker_py["unreached/gui/react_crypto_news_ticker.py"] --> n_src_gui_main_tabs___init___py
    n_unreached_gui_react_simulator_tab_py["unreached/gui/react_simulator_tab.py"] --> n_src_gui_main_tabs___init___py
    n_unreached_gui_react_status_log_py["unreached/gui/react_status_log.py"] --> n_src_gui_main_tabs___init___py
    n_unreached_gui_stock_main_window_py["unreached/gui/stock_main_window.py"] --> n_src_gui_main_tabs___init___py
```

### src/gui/main_tabs/alerts_tab_surface.py

Imported by 2. Imports 6.

```mermaid
flowchart LR
    n_src_gui_main_tabs_alerts_tab_surface_py["src/gui/main_tabs/alerts_tab_surface.py"]
    n_src_gui_alerts_tab_py["src/gui/alerts_tab.py"] --> n_src_gui_main_tabs_alerts_tab_surface_py
    n_src_gui_react_alerts_tab_py["src/gui/react_alerts_tab.py"] --> n_src_gui_main_tabs_alerts_tab_surface_py
    n_src_gui_main_tabs_alerts_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_alerts_tab_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_alerts_tab_surface_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_main_tabs_alerts_tab_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_alerts_tab_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_alerts_tab_surface_py --> n_src_gui_main_tabs_retired_surfaces_py["src/gui/main_tabs/retired_surfaces.py"]
```

### src/gui/main_tabs/analytics_tab_surface.py

Imported by 0. Imports 6.

```mermaid
flowchart LR
    n_src_gui_main_tabs_analytics_tab_surface_py["src/gui/main_tabs/analytics_tab_surface.py"]
    n_src_gui_main_tabs_analytics_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_analytics_tab_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_analytics_tab_surface_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_main_tabs_analytics_tab_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_analytics_tab_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_analytics_tab_surface_py --> n_src_gui_main_tabs_retired_surfaces_py["src/gui/main_tabs/retired_surfaces.py"]
```

### src/gui/main_tabs/api_tester_tab_surface.py

Imported by 2. Imports 6.

```mermaid
flowchart LR
    n_src_gui_main_tabs_api_tester_tab_surface_py["src/gui/main_tabs/api_tester_tab_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_api_tester_tab_surface_py
    n_src_gui_widgets_api_tester_tab_py["src/gui/widgets/api_tester_tab.py"] --> n_src_gui_main_tabs_api_tester_tab_surface_py
    n_src_gui_main_tabs_api_tester_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_api_tester_tab_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_api_tester_tab_surface_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_gui_main_tabs_api_tester_tab_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_api_tester_tab_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_api_tester_tab_surface_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
```

### src/gui/main_tabs/asset_class_surface.py

Imported by 23. Imports 14.

```mermaid
flowchart LR
    n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_fleet_creation_py["src/gui/fleet_creation.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_main_tabs_api_tester_tab_surface_py["src/gui/main_tabs/api_tester_tab_surface.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_main_tabs_class_filter_surface_py["src/gui/main_tabs/class_filter_surface.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_main_tabs_class_filter_tab_py["src/gui/main_tabs/class_filter_tab.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_main_tabs_header_strip_py["src/gui/main_tabs/header_strip.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_main_tabs_init_wizard_surface_py["src/gui/main_tabs/init_wizard_surface.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_react_settings_dialog_py["src/gui/react_settings_dialog.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_widgets_exchange_tab_py["src/gui/widgets/exchange_tab.py"] --> n_src_gui_main_tabs_asset_class_surface_py
    n_src_gui_main_tabs_asset_class_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_asset_class_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_asset_class_surface_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_gui_main_tabs_asset_class_surface_py --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_gui_main_tabs_asset_class_surface_py --> n_src_exchange_robinhood_connector_py["src/exchange/robinhood_connector.py"]
    n_src_gui_main_tabs_asset_class_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_asset_class_surface_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_main_tabs_asset_class_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_asset_class_surface_py --> n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"]
    n_src_gui_main_tabs_asset_class_surface_py --> n_src_stocks___init___py["src/stocks/__init__.py"]
    n_src_gui_main_tabs_asset_class_surface_py --> n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"]
    n_src_gui_main_tabs_asset_class_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_asset_class_surface_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_gui_main_tabs_asset_class_surface_py --> n_src_trading_stock_groups_py["src/trading/stock_groups.py"]
```

### src/gui/main_tabs/audio_suite_surface.py

Imported by 0. Imports 5.

```mermaid
flowchart LR
    n_src_gui_main_tabs_audio_suite_surface_py["src/gui/main_tabs/audio_suite_surface.py"]
    n_src_gui_main_tabs_audio_suite_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_audio_suite_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_audio_suite_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_audio_suite_surface_py --> n_src_gui_main_tabs_retired_surfaces_py["src/gui/main_tabs/retired_surfaces.py"]
    n_src_gui_main_tabs_audio_suite_surface_py --> n_src_gui_theme_engine_py["src/gui/theme_engine.py"]
```

### src/gui/main_tabs/bot_live_settings_surface.py

Imported by 9. Imports 8.

```mermaid
flowchart LR
    n_src_gui_main_tabs_bot_live_settings_surface_py["src/gui/main_tabs/bot_live_settings_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_bot_live_settings_surface_py
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_main_tabs_bot_live_settings_surface_py
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_gui_main_tabs_bot_live_settings_surface_py
    n_src_gui_paper_paper_bot_live_settings_surface_py["src/gui/paper/paper_bot_live_settings_surface.py"] --> n_src_gui_main_tabs_bot_live_settings_surface_py
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] --> n_src_gui_main_tabs_bot_live_settings_surface_py
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] --> n_src_gui_main_tabs_bot_live_settings_surface_py
    n_src_gui_simulator_sim_bot_detail_py["src/gui/simulator/sim_bot_detail.py"] --> n_src_gui_main_tabs_bot_live_settings_surface_py
    n_src_gui_simulator_sim_bot_live_settings_surface_py["src/gui/simulator/sim_bot_live_settings_surface.py"] --> n_src_gui_main_tabs_bot_live_settings_surface_py
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] --> n_src_gui_main_tabs_bot_live_settings_surface_py
    n_src_gui_main_tabs_bot_live_settings_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_bot_live_settings_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_bot_live_settings_surface_py --> n_src_exchange_fleet_clock_py["src/exchange/fleet_clock.py"]
    n_src_gui_main_tabs_bot_live_settings_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_bot_live_settings_surface_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_main_tabs_bot_live_settings_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_bot_live_settings_surface_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_main_tabs_bot_live_settings_surface_py --> n_src_gui_main_tabs_phantom_bots_tab_surface_py["src/gui/main_tabs/phantom_bots_tab_surface.py"]
```

### src/gui/main_tabs/bot_node_surface.py

Imported by 3. Imports 7.

```mermaid
flowchart LR
    n_src_gui_main_tabs_bot_node_surface_py["src/gui/main_tabs/bot_node_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_bot_node_surface_py
    n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"] --> n_src_gui_main_tabs_bot_node_surface_py
    n_src_gui_visualizer_bot_node_py["src/gui/visualizer/bot_node.py"] --> n_src_gui_main_tabs_bot_node_surface_py
    n_src_gui_main_tabs_bot_node_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_bot_node_surface_py --> n_src_core_fmt_py["src/core/fmt.py"]
    n_src_gui_main_tabs_bot_node_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_bot_node_surface_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_gui_main_tabs_bot_node_surface_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_main_tabs_bot_node_surface_py --> n_src_gui_visualizer___init___py["src/gui/visualizer/__init__.py"]
    n_src_gui_main_tabs_bot_node_surface_py --> n_src_gui_visualizer_growth_stage_py["src/gui/visualizer/growth_stage.py"]
```

### src/gui/main_tabs/bot_selection_surface.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_gui_main_tabs_bot_selection_surface_py["src/gui/main_tabs/bot_selection_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_bot_selection_surface_py
```

### src/gui/main_tabs/bot_status_table_surface.py

Imported by 25. Imports 24.

```mermaid
flowchart LR
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_live_settings_positions_held_tab_py["src/gui/live_settings/positions_held_tab.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_main_tab_book_py["src/gui/main_tab_book.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_main_tabs_bot_live_settings_surface_py["src/gui/main_tabs/bot_live_settings_surface.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_main_tabs_bot_node_surface_py["src/gui/main_tabs/bot_node_surface.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_main_tabs_extractor_bot_table_surface_py["src/gui/main_tabs/extractor_bot_table_surface.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_paper_paper_bot_status_table_py["src/gui/paper/paper_bot_status_table.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_paper_paper_bot_status_table_surface_py["src/gui/paper/paper_bot_status_table_surface.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_paper_paper_positions_held_tab_py["src/gui/paper/paper_positions_held_tab.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_simulator_sim_bot_status_table_py["src/gui/simulator/sim_bot_status_table.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_simulator_sim_bot_status_table_surface_py["src/gui/simulator/sim_bot_status_table_surface.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_simulator_sim_positions_held_tab_py["src/gui/simulator/sim_positions_held_tab.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_visualizer_bot_node_py["src/gui/visualizer/bot_node.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"] --> n_src_gui_main_tabs_bot_status_table_surface_py
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_core_asset_logos_py["src/core/asset_logos.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_core_price_age_py["src/core/price_age.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_core_safe_url_py["src/core/safe_url.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_exchange_crypto_assets_py["src/exchange/crypto_assets.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_exchange_exchange_chart_urls_py["src/exchange/exchange_chart_urls.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_gui_main_tabs_table_cells_surface_py["src/gui/main_tabs/table_cells_surface.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_trading_ata_asset_maps_py["src/trading/ata_asset_maps.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_trading_container_order_path_py["src/trading/container/order_path.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_trading_container_press_outcome_py["src/trading/container/press_outcome.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_trading_target_bands_py["src/trading/target_bands.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_gui_main_tabs_bot_status_table_surface_py --> n_src_trading_zone_phase_py["src/trading/zone_phase.py"]
```

### src/gui/main_tabs/bot_swarm_tab.py

Imported by 1. Imports 3.

```mermaid
flowchart LR
    n_src_gui_main_tabs_bot_swarm_tab_py["src/gui/main_tabs/bot_swarm_tab.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_bot_swarm_tab_py
    n_src_gui_main_tabs_bot_swarm_tab_py --> n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"]
    n_src_gui_main_tabs_bot_swarm_tab_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_main_tabs_bot_swarm_tab_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
```

### src/gui/main_tabs/bot_swarm_tab_surface.py

Imported by 6. Imports 7.

```mermaid
flowchart LR
    n_src_gui_main_tabs_bot_swarm_tab_surface_py["src/gui/main_tabs/bot_swarm_tab_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_bot_swarm_tab_surface_py
    n_src_gui_live_settings_bot_swarm_tab_py["src/gui/live_settings/bot_swarm_tab.py"] --> n_src_gui_main_tabs_bot_swarm_tab_surface_py
    n_src_gui_paper_paper_bot_swarm_tab_py["src/gui/paper/paper_bot_swarm_tab.py"] --> n_src_gui_main_tabs_bot_swarm_tab_surface_py
    n_src_gui_paper_paper_bot_swarm_tab_surface_py["src/gui/paper/paper_bot_swarm_tab_surface.py"] --> n_src_gui_main_tabs_bot_swarm_tab_surface_py
    n_src_gui_simulator_sim_bot_swarm_tab_py["src/gui/simulator/sim_bot_swarm_tab.py"] --> n_src_gui_main_tabs_bot_swarm_tab_surface_py
    n_src_gui_simulator_sim_bot_swarm_tab_surface_py["src/gui/simulator/sim_bot_swarm_tab_surface.py"] --> n_src_gui_main_tabs_bot_swarm_tab_surface_py
    n_src_gui_main_tabs_bot_swarm_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_bot_swarm_tab_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_bot_swarm_tab_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_bot_swarm_tab_surface_py --> n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"]
    n_src_gui_main_tabs_bot_swarm_tab_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_bot_swarm_tab_surface_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_gui_main_tabs_bot_swarm_tab_surface_py --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
```

### src/gui/main_tabs/bot_visualizer_surface.py

Imported by 7. Imports 13.

```mermaid
flowchart LR
    n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_bot_visualizer_surface_py
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_gui_main_tabs_bot_visualizer_surface_py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_main_tabs_bot_visualizer_surface_py
    n_src_gui_main_tabs_quick_routing_surface_py["src/gui/main_tabs/quick_routing_surface.py"] --> n_src_gui_main_tabs_bot_visualizer_surface_py
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] --> n_src_gui_main_tabs_bot_visualizer_surface_py
    n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"] --> n_src_gui_main_tabs_bot_visualizer_surface_py
    n_src_gui_visualizer_wire_canvas_py["src/gui/visualizer/wire_canvas.py"] --> n_src_gui_main_tabs_bot_visualizer_surface_py
    n_src_gui_main_tabs_bot_visualizer_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_bot_visualizer_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_bot_visualizer_surface_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_main_tabs_bot_visualizer_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_bot_visualizer_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_bot_visualizer_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_bot_visualizer_surface_py --> n_src_gui_main_tabs_bot_node_surface_py["src/gui/main_tabs/bot_node_surface.py"]
    n_src_gui_main_tabs_bot_visualizer_surface_py --> n_src_gui_main_tabs_quick_routing_surface_py["src/gui/main_tabs/quick_routing_surface.py"]
    n_src_gui_main_tabs_bot_visualizer_surface_py --> n_src_gui_main_tabs_wire_canvas_surface_py["src/gui/main_tabs/wire_canvas_surface.py"]
    n_src_gui_main_tabs_bot_visualizer_surface_py --> n_src_gui_visualizer___init___py["src/gui/visualizer/__init__.py"]
    n_src_gui_main_tabs_bot_visualizer_surface_py --> n_src_gui_visualizer_growth_stage_py["src/gui/visualizer/growth_stage.py"]
    n_src_gui_main_tabs_bot_visualizer_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_bot_visualizer_surface_py --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
```

### src/gui/main_tabs/bot_wizard_surface.py

Imported by 19. Imports 23.

```mermaid
flowchart LR
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_fleet_creation_py["src/gui/fleet_creation.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_main_tabs_fleet_menu_surface_py["src/gui/main_tabs/fleet_menu_surface.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_paper_paper_bot_wizard_surface_py["src/gui/paper/paper_bot_wizard_surface.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_paper_paper_react_bot_wizard_py["src/gui/paper/paper_react_bot_wizard.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_react_bot_wizard_py["src/gui/react_bot_wizard.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_simulator_sim_bot_wizard_py["src/gui/simulator/sim_bot_wizard.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_simulator_sim_bot_wizard_surface_py["src/gui/simulator/sim_bot_wizard_surface.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_simulator_sim_react_bot_wizard_py["src/gui/simulator/sim_react_bot_wizard.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_trading_bot_presets_py["src/trading/bot_presets.py"] --> n_src_gui_main_tabs_bot_wizard_surface_py
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_exchange_public_market_py["src/exchange/public_market.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_gui_main_tabs_class_filter_surface_py["src/gui/main_tabs/class_filter_surface.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_trading_bot_variants_py["src/trading/bot_variants.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_gui_main_tabs_bot_wizard_surface_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/gui/main_tabs/buy_confirmation_surface.py

Imported by 3. Imports 3.

```mermaid
flowchart LR
    n_src_gui_main_tabs_buy_confirmation_surface_py["src/gui/main_tabs/buy_confirmation_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_buy_confirmation_surface_py
    n_src_gui_buy_confirmation_dialog_py["src/gui/buy_confirmation_dialog.py"] --> n_src_gui_main_tabs_buy_confirmation_surface_py
    n_src_gui_react_buy_confirmation_py["src/gui/react_buy_confirmation.py"] --> n_src_gui_main_tabs_buy_confirmation_surface_py
    n_src_gui_main_tabs_buy_confirmation_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_buy_confirmation_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_buy_confirmation_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
```

### src/gui/main_tabs/charts_tab.py

Imported by 1. Imports 5.

```mermaid
flowchart LR
    n_src_gui_main_tabs_charts_tab_py["src/gui/main_tabs/charts_tab.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_charts_tab_py
    n_src_gui_main_tabs_charts_tab_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_main_tabs_charts_tab_py --> n_src_gui_theme_engine_py["src/gui/theme_engine.py"]
    n_src_gui_main_tabs_charts_tab_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
    n_src_gui_main_tabs_charts_tab_py --> n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"]
    n_src_gui_main_tabs_charts_tab_py --> n_src_gui_widgets_trade_charts_tab_py["src/gui/widgets/trade_charts_tab.py"]
```

### src/gui/main_tabs/class_filter_surface.py

Imported by 15. Imports 4.

```mermaid
flowchart LR
    n_src_gui_main_tabs_class_filter_surface_py["src/gui/main_tabs/class_filter_surface.py"]
    n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"] --> n_src_gui_main_tabs_class_filter_surface_py
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src_gui_main_tabs_class_filter_surface_py
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"] --> n_src_gui_main_tabs_class_filter_surface_py
    n_src_gui_main_tabs_class_filter_tab_py["src/gui/main_tabs/class_filter_tab.py"] --> n_src_gui_main_tabs_class_filter_surface_py
    n_src_gui_main_tabs_header_strip_py["src/gui/main_tabs/header_strip.py"] --> n_src_gui_main_tabs_class_filter_surface_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_gui_main_tabs_class_filter_surface_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_gui_main_tabs_class_filter_surface_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_class_filter_surface_py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_gui_main_tabs_class_filter_surface_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_main_tabs_class_filter_surface_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_main_tabs_class_filter_surface_py
    n_src_gui_react_bot_wizard_py["src/gui/react_bot_wizard.py"] --> n_src_gui_main_tabs_class_filter_surface_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui_main_tabs_class_filter_surface_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_gui_main_tabs_class_filter_surface_py
    n_tools_capture_screen_figure_py["tools/capture_screen_figure.py"] --> n_src_gui_main_tabs_class_filter_surface_py
    n_src_gui_main_tabs_class_filter_surface_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_main_tabs_class_filter_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_class_filter_surface_py --> n_src_trading_ata_asset_maps_py["src/trading/ata_asset_maps.py"]
    n_src_gui_main_tabs_class_filter_surface_py --> n_src_trading_stock_groups_py["src/trading/stock_groups.py"]
```

### src/gui/main_tabs/class_filter_tab.py

Imported by 2. Imports 7.

```mermaid
flowchart LR
    n_src_gui_main_tabs_class_filter_tab_py["src/gui/main_tabs/class_filter_tab.py"]
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_gui_main_tabs_class_filter_tab_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_class_filter_tab_py
    n_src_gui_main_tabs_class_filter_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_class_filter_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_class_filter_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_class_filter_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_class_filter_tab_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_main_tabs_class_filter_tab_py --> n_src_gui_main_tabs_class_filter_surface_py["src/gui/main_tabs/class_filter_surface.py"]
    n_src_gui_main_tabs_class_filter_tab_py --> n_src_gui_venue_wait_py["src/gui/venue_wait.py"]
```

### src/gui/main_tabs/console_log_handler.py

Imported by 2. Imports 3.

```mermaid
flowchart LR
    n_src_gui_main_tabs_console_log_handler_py["src/gui/main_tabs/console_log_handler.py"]
    n_src_gui_qt_console_tab_py["src/gui/qt_console_tab.py"] --> n_src_gui_main_tabs_console_log_handler_py
    n_src_gui_react_console_tab_py["src/gui/react_console_tab.py"] --> n_src_gui_main_tabs_console_log_handler_py
    n_src_gui_main_tabs_console_log_handler_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_console_log_handler_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_console_log_handler_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
```

### src/gui/main_tabs/console_log_surface.py

Imported by 2. Imports 3.

```mermaid
flowchart LR
    n_src_gui_main_tabs_console_log_surface_py["src/gui/main_tabs/console_log_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_console_log_surface_py
    n_src_gui_main_tabs_console_tab_surface_py["src/gui/main_tabs/console_tab_surface.py"] --> n_src_gui_main_tabs_console_log_surface_py
    n_src_gui_main_tabs_console_log_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_console_log_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_console_log_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
```

### src/gui/main_tabs/console_tab.py

Imported by 1. Imports 5.

```mermaid
flowchart LR
    n_src_gui_main_tabs_console_tab_py["src/gui/main_tabs/console_tab.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_console_tab_py
    n_src_gui_main_tabs_console_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_console_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_console_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_console_tab_py --> n_src_gui_main_tabs_console_tab_surface_py["src/gui/main_tabs/console_tab_surface.py"]
    n_src_gui_main_tabs_console_tab_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
```

### src/gui/main_tabs/console_tab_surface.py

Imported by 5. Imports 5.

```mermaid
flowchart LR
    n_src_gui_main_tabs_console_tab_surface_py["src/gui/main_tabs/console_tab_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_console_tab_surface_py
    n_src_gui_main_tabs_console_tab_py["src/gui/main_tabs/console_tab.py"] --> n_src_gui_main_tabs_console_tab_surface_py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_main_tabs_console_tab_surface_py
    n_src_gui_qt_console_tab_py["src/gui/qt_console_tab.py"] --> n_src_gui_main_tabs_console_tab_surface_py
    n_src_gui_react_console_tab_py["src/gui/react_console_tab.py"] --> n_src_gui_main_tabs_console_tab_surface_py
    n_src_gui_main_tabs_console_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_console_tab_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_console_tab_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_console_tab_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_console_tab_surface_py --> n_src_gui_main_tabs_console_log_surface_py["src/gui/main_tabs/console_log_surface.py"]
```

### src/gui/main_tabs/crypto_news_ticker_surface.py

Imported by 7. Imports 0.

```mermaid
flowchart LR
    n_src_gui_main_tabs_crypto_news_ticker_surface_py["src/gui/main_tabs/crypto_news_ticker_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_crypto_news_ticker_surface_py
    n_src_gui_crypto_news_ticker_py["src/gui/crypto_news_ticker.py"] --> n_src_gui_main_tabs_crypto_news_ticker_surface_py
    n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"] --> n_src_gui_main_tabs_crypto_news_ticker_surface_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_main_tabs_crypto_news_ticker_surface_py
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] --> n_src_gui_main_tabs_crypto_news_ticker_surface_py
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] --> n_src_gui_main_tabs_crypto_news_ticker_surface_py
    n_unreached_gui_react_crypto_news_ticker_py["unreached/gui/react_crypto_news_ticker.py"] --> n_src_gui_main_tabs_crypto_news_ticker_surface_py
```

### src/gui/main_tabs/dashboard_stat_card_surface.py

Imported by 2. Imports 9.

```mermaid
flowchart LR
    n_src_gui_main_tabs_dashboard_stat_card_surface_py["src/gui/main_tabs/dashboard_stat_card_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_dashboard_stat_card_surface_py
    n_src_gui_react_dashboard_stat_card_py["src/gui/react_dashboard_stat_card.py"] --> n_src_gui_main_tabs_dashboard_stat_card_surface_py
    n_src_gui_main_tabs_dashboard_stat_card_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_dashboard_stat_card_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_dashboard_stat_card_surface_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_main_tabs_dashboard_stat_card_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_dashboard_stat_card_surface_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_main_tabs_dashboard_stat_card_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_dashboard_stat_card_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_dashboard_stat_card_surface_py --> n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"]
    n_src_gui_main_tabs_dashboard_stat_card_surface_py --> n_src_gui_main_tabs_privacy_dot_surface_py["src/gui/main_tabs/privacy_dot_surface.py"]
```

### src/gui/main_tabs/design_system_surface.py

Imported by 9. Imports 4.

```mermaid
flowchart LR
    n_src_gui_main_tabs_design_system_surface_py["src/gui/main_tabs/design_system_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_design_system_surface_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_main_tabs_design_system_surface_py
    n_src_gui_react_charts_tab_py["src/gui/react_charts_tab.py"] --> n_src_gui_main_tabs_design_system_surface_py
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] --> n_src_gui_main_tabs_design_system_surface_py
    n_src_gui_react_main_window_py["src/gui/react_main_window.py"] --> n_src_gui_main_tabs_design_system_surface_py
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] --> n_src_gui_main_tabs_design_system_surface_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui_main_tabs_design_system_surface_py
    n_unreached_gui_react_crypto_news_ticker_py["unreached/gui/react_crypto_news_ticker.py"] --> n_src_gui_main_tabs_design_system_surface_py
    n_unreached_gui_react_status_log_py["unreached/gui/react_status_log.py"] --> n_src_gui_main_tabs_design_system_surface_py
    n_src_gui_main_tabs_design_system_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_design_system_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_design_system_surface_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_main_tabs_design_system_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
```

### src/gui/main_tabs/empty_tabs.py

Imported by 2. Imports 4.

```mermaid
flowchart LR
    n_src_gui_main_tabs_empty_tabs_py["src/gui/main_tabs/empty_tabs.py"]
    n_src_gui_react_empty_tab_py["src/gui/react_empty_tab.py"] --> n_src_gui_main_tabs_empty_tabs_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_main_tabs_empty_tabs_py
    n_src_gui_main_tabs_empty_tabs_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_empty_tabs_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_empty_tabs_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_empty_tabs_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
```

### src/gui/main_tabs/exchange_tab_surface.py

Imported by 17. Imports 14.

```mermaid
flowchart LR
    n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_exchange_tab_surface_py
    n_src_gui_main_tab_book_py["src/gui/main_tab_book.py"] --> n_src_gui_main_tabs_exchange_tab_surface_py
    n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"] --> n_src_gui_main_tabs_exchange_tab_surface_py
    n_src_gui_main_tabs_privacy_slot_py["src/gui/main_tabs/privacy_slot.py"] --> n_src_gui_main_tabs_exchange_tab_surface_py
    n_src_gui_main_tabs_simulator_tab_py["src/gui/main_tabs/simulator_tab.py"] --> n_src_gui_main_tabs_exchange_tab_surface_py
    n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"] --> n_src_gui_main_tabs_exchange_tab_surface_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_exchange_tab_surface_py
    n_src_gui_paper_paper_exchange_tab_py["src/gui/paper/paper_exchange_tab.py"] --> n_src_gui_main_tabs_exchange_tab_surface_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_main_tabs_exchange_tab_surface_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_main_tabs_exchange_tab_surface_py
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] --> n_src_gui_main_tabs_exchange_tab_surface_py
    n_src_gui_react_main_window_py["src/gui/react_main_window.py"] --> n_src_gui_main_tabs_exchange_tab_surface_py
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] --> n_src_gui_main_tabs_exchange_tab_surface_py
    n_src_gui_simulator_sim_exchange_tab_py["src/gui/simulator/sim_exchange_tab.py"] --> n_src_gui_main_tabs_exchange_tab_surface_py
    n_src_gui_simulator_sim_exchange_tab_surface_py["src/gui/simulator/sim_exchange_tab_surface.py"] --> n_src_gui_main_tabs_exchange_tab_surface_py
    n_src_gui_widgets_exchange_tab_py["src/gui/widgets/exchange_tab.py"] --> n_src_gui_main_tabs_exchange_tab_surface_py
    n_unreached_gui_paper_paper_exchange_tab_surface_py["unreached/gui/paper/paper_exchange_tab_surface.py"] --> n_src_gui_main_tabs_exchange_tab_surface_py
    n_src_gui_main_tabs_exchange_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_exchange_tab_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_exchange_tab_surface_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_main_tabs_exchange_tab_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_exchange_tab_surface_py --> n_src_exchange_api_access_py["src/exchange/api_access.py"]
    n_src_gui_main_tabs_exchange_tab_surface_py --> n_src_exchange_fetch_stall_py["src/exchange/fetch_stall.py"]
    n_src_gui_main_tabs_exchange_tab_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_exchange_tab_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_exchange_tab_surface_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_main_tabs_exchange_tab_surface_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_main_tabs_exchange_tab_surface_py --> n_src_gui_main_tabs_extractor_bot_table_surface_py["src/gui/main_tabs/extractor_bot_table_surface.py"]
    n_src_gui_main_tabs_exchange_tab_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_exchange_tab_surface_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_main_tabs_exchange_tab_surface_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
```

### src/gui/main_tabs/extractor_bot_table_surface.py

Imported by 8. Imports 5.

```mermaid
flowchart LR
    n_src_gui_main_tabs_extractor_bot_table_surface_py["src/gui/main_tabs/extractor_bot_table_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_extractor_bot_table_surface_py
    n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"] --> n_src_gui_main_tabs_extractor_bot_table_surface_py
    n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"] --> n_src_gui_main_tabs_extractor_bot_table_surface_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_main_tabs_extractor_bot_table_surface_py
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] --> n_src_gui_main_tabs_extractor_bot_table_surface_py
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] --> n_src_gui_main_tabs_extractor_bot_table_surface_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui_main_tabs_extractor_bot_table_surface_py
    n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"] --> n_src_gui_main_tabs_extractor_bot_table_surface_py
    n_src_gui_main_tabs_extractor_bot_table_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_extractor_bot_table_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_extractor_bot_table_surface_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_main_tabs_extractor_bot_table_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_extractor_bot_table_surface_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
```

### src/gui/main_tabs/fleet_menu_surface.py

Imported by 6. Imports 5.

```mermaid
flowchart LR
    n_src_gui_main_tabs_fleet_menu_surface_py["src/gui/main_tabs/fleet_menu_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_fleet_menu_surface_py
    n_src_gui_fleet_creation_py["src/gui/fleet_creation.py"] --> n_src_gui_main_tabs_fleet_menu_surface_py
    n_src_gui_fleet_menu_py["src/gui/fleet_menu.py"] --> n_src_gui_main_tabs_fleet_menu_surface_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_main_tabs_fleet_menu_surface_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_main_tabs_fleet_menu_surface_py
    n_src_gui_react_fleet_menu_py["src/gui/react_fleet_menu.py"] --> n_src_gui_main_tabs_fleet_menu_surface_py
    n_src_gui_main_tabs_fleet_menu_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_fleet_menu_surface_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_gui_main_tabs_fleet_menu_surface_py --> n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"]
    n_src_gui_main_tabs_fleet_menu_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_fleet_menu_surface_py --> n_src_trading_bot_presets_py["src/trading/bot_presets.py"]
```

### src/gui/main_tabs/fleet_unlock_surface.py

Imported by 2. Imports 5.

```mermaid
flowchart LR
    n_src_gui_main_tabs_fleet_unlock_surface_py["src/gui/main_tabs/fleet_unlock_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_fleet_unlock_surface_py
    n_src_gui_fleet_unlock_dialog_py["src/gui/fleet_unlock_dialog.py"] --> n_src_gui_main_tabs_fleet_unlock_surface_py
    n_src_gui_main_tabs_fleet_unlock_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_fleet_unlock_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_fleet_unlock_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_fleet_unlock_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_fleet_unlock_surface_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
```

### src/gui/main_tabs/fold_chrome_surface.py

Imported by 3. Imports 4.

```mermaid
flowchart LR
    n_src_gui_main_tabs_fold_chrome_surface_py["src/gui/main_tabs/fold_chrome_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_fold_chrome_surface_py
    n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"] --> n_src_gui_main_tabs_fold_chrome_surface_py
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] --> n_src_gui_main_tabs_fold_chrome_surface_py
    n_src_gui_main_tabs_fold_chrome_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_fold_chrome_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_fold_chrome_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_fold_chrome_surface_py --> n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"]
```

### src/gui/main_tabs/fold_tokens_surface.py

Imported by 6. Imports 2.

```mermaid
flowchart LR
    n_src_gui_main_tabs_fold_tokens_surface_py["src/gui/main_tabs/fold_tokens_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_fold_tokens_surface_py
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_main_tabs_fold_tokens_surface_py
    n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"] --> n_src_gui_main_tabs_fold_tokens_surface_py
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_gui_main_tabs_fold_tokens_surface_py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_gui_main_tabs_fold_tokens_surface_py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_gui_main_tabs_fold_tokens_surface_py
    n_src_gui_main_tabs_fold_tokens_surface_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_main_tabs_fold_tokens_surface_py --> n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"]
```

### src/gui/main_tabs/fold_tranches_tab_surface.py

Imported by 20. Imports 12.

```mermaid
flowchart LR
    n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_live_settings_bot_swarm_tab_py["src/gui/live_settings/bot_swarm_tab.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_main_tabs_bot_swarm_tab_surface_py["src/gui/main_tabs/bot_swarm_tab_surface.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_main_tabs_fold_chrome_surface_py["src/gui/main_tabs/fold_chrome_surface.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_main_tabs_fold_tokens_surface_py["src/gui/main_tabs/fold_tokens_surface.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_paper_paper_bot_swarm_tab_py["src/gui/paper/paper_bot_swarm_tab.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_paper_paper_fold_tranches_tab_surface_py["src/gui/paper/paper_fold_tranches_tab_surface.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_simulator_sim_bot_swarm_tab_py["src/gui/simulator/sim_bot_swarm_tab.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_simulator_sim_fold_tranches_tab_surface_py["src/gui/simulator/sim_fold_tranches_tab_surface.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_simulator_sim_stack_tranches_tab_py["src/gui/simulator/sim_stack_tranches_tab.py"] --> n_src_gui_main_tabs_fold_tranches_tab_surface_py
    n_src_gui_main_tabs_fold_tranches_tab_surface_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_main_tabs_fold_tranches_tab_surface_py --> n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"]
    n_src_gui_main_tabs_fold_tranches_tab_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_fold_tranches_tab_surface_py --> n_src_trading_bot_variants_py["src/trading/bot_variants.py"]
    n_src_gui_main_tabs_fold_tranches_tab_surface_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_main_tabs_fold_tranches_tab_surface_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_main_tabs_fold_tranches_tab_surface_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_gui_main_tabs_fold_tranches_tab_surface_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_gui_main_tabs_fold_tranches_tab_surface_py --> n_src_trading_scrumming_fold_tranches_py["src/trading/scrumming/fold_tranches.py"]
    n_src_gui_main_tabs_fold_tranches_tab_surface_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_gui_main_tabs_fold_tranches_tab_surface_py --> n_src_trading_stack_math_py["src/trading/stack_math.py"]
    n_src_gui_main_tabs_fold_tranches_tab_surface_py --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
```

### src/gui/main_tabs/header_strip.py

Imported by 3. Imports 12.

```mermaid
flowchart LR
    n_src_gui_main_tabs_header_strip_py["src/gui/main_tabs/header_strip.py"]
    n_dev_harness_harness_gui_archetype_py["dev_harness/harness/gui_archetype.py"] --> n_src_gui_main_tabs_header_strip_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_header_strip_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_main_tabs_header_strip_py
    n_src_gui_main_tabs_header_strip_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_header_strip_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_header_strip_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_header_strip_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_main_tabs_header_strip_py --> n_src_gui_main_tabs_class_filter_surface_py["src/gui/main_tabs/class_filter_surface.py"]
    n_src_gui_main_tabs_header_strip_py --> n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"]
    n_src_gui_main_tabs_header_strip_py --> n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"]
    n_src_gui_main_tabs_header_strip_py --> n_src_gui_react_dashboard_stat_card_py["src/gui/react_dashboard_stat_card.py"]
    n_src_gui_main_tabs_header_strip_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_main_tabs_header_strip_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
    n_src_gui_main_tabs_header_strip_py --> n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"]
    n_src_gui_main_tabs_header_strip_py --> n_src_gui_widgets_dashboard_stat_card_py["src/gui/widgets/dashboard_stat_card.py"]
```

### src/gui/main_tabs/header_strip_surface.py

Imported by 11. Imports 34.

```mermaid
flowchart LR
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"]
    n_dev_harness_harness_gui_archetype_py["dev_harness/harness/gui_archetype.py"] --> n_src_gui_main_tabs_header_strip_surface_py
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_header_strip_surface_py
    n_src_gui_main_tabs_dashboard_stat_card_surface_py["src/gui/main_tabs/dashboard_stat_card_surface.py"] --> n_src_gui_main_tabs_header_strip_surface_py
    n_src_gui_main_tabs_header_strip_py["src/gui/main_tabs/header_strip.py"] --> n_src_gui_main_tabs_header_strip_surface_py
    n_src_gui_main_tabs_spendable_profits_surface_py["src/gui/main_tabs/spendable_profits_surface.py"] --> n_src_gui_main_tabs_header_strip_surface_py
    n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"] --> n_src_gui_main_tabs_header_strip_surface_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_header_strip_surface_py
    n_src_gui_react_dashboard_stat_card_py["src/gui/react_dashboard_stat_card.py"] --> n_src_gui_main_tabs_header_strip_surface_py
    n_src_gui_react_spendable_profits_py["src/gui/react_spendable_profits.py"] --> n_src_gui_main_tabs_header_strip_surface_py
    n_src_gui_widgets_dashboard_stat_card_py["src/gui/widgets/dashboard_stat_card.py"] --> n_src_gui_main_tabs_header_strip_surface_py
    n_src_gui_widgets_spendable_profits_py["src/gui/widgets/spendable_profits.py"] --> n_src_gui_main_tabs_header_strip_surface_py
    n_src_gui_main_tabs_header_strip_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_exchange_currency_rate_monitor_py["src/exchange/currency_rate_monitor.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_exchange_history_read_contract_py["src/exchange/history_read_contract.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_exchange_history_start_py["src/exchange/history_start.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_gui_main_tabs_class_filter_surface_py["src/gui/main_tabs/class_filter_surface.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_gui_main_tabs_privacy_dot_surface_py["src/gui/main_tabs/privacy_dot_surface.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_gui_main_tabs_table_cells_surface_py["src/gui/main_tabs/table_cells_surface.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_gui_theme_engine_py["src/gui/theme_engine.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_trading_market_cycles_py["src/trading/market_cycles.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_trading_pnl_periods_py["src/trading/pnl_periods.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_trading_target_bands_py["src/trading/target_bands.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_gui_main_tabs_header_strip_surface_py --> n_src_trading_zone_phase_py["src/trading/zone_phase.py"]
```

### src/gui/main_tabs/history_tab.py

Imported by 1. Imports 2.

```mermaid
flowchart LR
    n_src_gui_main_tabs_history_tab_py["src/gui/main_tabs/history_tab.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_history_tab_py
    n_src_gui_main_tabs_history_tab_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_main_tabs_history_tab_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
```

### src/gui/main_tabs/history_tab_surface.py

Imported by 4. Imports 6.

```mermaid
flowchart LR
    n_src_gui_main_tabs_history_tab_surface_py["src/gui/main_tabs/history_tab_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_history_tab_surface_py
    n_src_gui_history_tab_py["src/gui/history_tab.py"] --> n_src_gui_main_tabs_history_tab_surface_py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_main_tabs_history_tab_surface_py
    n_src_gui_react_history_tab_py["src/gui/react_history_tab.py"] --> n_src_gui_main_tabs_history_tab_surface_py
    n_src_gui_main_tabs_history_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_history_tab_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_history_tab_surface_py --> n_src_exchange_history_read_contract_py["src/exchange/history_read_contract.py"]
    n_src_gui_main_tabs_history_tab_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_history_tab_surface_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_main_tabs_history_tab_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
```

### src/gui/main_tabs/indicator_panel_surface.py

Imported by 20. Imports 18.

```mermaid
flowchart LR
    n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_main_tab_book_py["src/gui/main_tab_book.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_main_tabs_phantom_bots_tab_surface_py["src/gui/main_tabs/phantom_bots_tab_surface.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_main_tabs_privacy_slot_py["src/gui/main_tabs/privacy_slot.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_simulator_sim_indicator_panel_py["src/gui/simulator/sim_indicator_panel.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_widgets_header_parts_py["src/gui/widgets/header_parts.py"] --> n_src_gui_main_tabs_indicator_panel_surface_py
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src_gui_bar_gradient_py["src/gui/bar_gradient.py"]
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"]
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"]
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src_gui_main_tabs_privacy_dot_surface_py["src/gui/main_tabs/privacy_dot_surface.py"]
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_gui_main_tabs_indicator_panel_surface_py --> n_src_trading_zone_phase_py["src/trading/zone_phase.py"]
```

### src/gui/main_tabs/init_wizard_surface.py

Imported by 4. Imports 3.

```mermaid
flowchart LR
    n_src_gui_main_tabs_init_wizard_surface_py["src/gui/main_tabs/init_wizard_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_init_wizard_surface_py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_gui_main_tabs_init_wizard_surface_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_gui_main_tabs_init_wizard_surface_py
    n_unreached_gui_init_wizard_py["unreached/gui/init_wizard.py"] --> n_src_gui_main_tabs_init_wizard_surface_py
    n_src_gui_main_tabs_init_wizard_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_init_wizard_surface_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_gui_main_tabs_init_wizard_surface_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
```

### src/gui/main_tabs/instance_consent_surface.py

Imported by 2. Imports 3.

```mermaid
flowchart LR
    n_src_gui_main_tabs_instance_consent_surface_py["src/gui/main_tabs/instance_consent_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_instance_consent_surface_py
    n_src_gui_instance_consent_dialog_py["src/gui/instance_consent_dialog.py"] --> n_src_gui_main_tabs_instance_consent_surface_py
    n_src_gui_main_tabs_instance_consent_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_instance_consent_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_instance_consent_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
```

### src/gui/main_tabs/journal_tab_surface.py

Imported by 0. Imports 4.

```mermaid
flowchart LR
    n_src_gui_main_tabs_journal_tab_surface_py["src/gui/main_tabs/journal_tab_surface.py"]
    n_src_gui_main_tabs_journal_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_journal_tab_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_journal_tab_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_journal_tab_surface_py --> n_src_gui_main_tabs_retired_surfaces_py["src/gui/main_tabs/retired_surfaces.py"]
```

### src/gui/main_tabs/launcher_surface.py

Imported by 2. Imports 5.

```mermaid
flowchart LR
    n_src_gui_main_tabs_launcher_surface_py["src/gui/main_tabs/launcher_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_launcher_surface_py
    n_unreached_gui_launcher_py["unreached/gui/launcher.py"] --> n_src_gui_main_tabs_launcher_surface_py
    n_src_gui_main_tabs_launcher_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_launcher_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_launcher_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_launcher_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_launcher_surface_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/gui/main_tabs/live_bot_window_surface.py

Imported by 1. Imports 2.

```mermaid
flowchart LR
    n_src_gui_main_tabs_live_bot_window_surface_py["src/gui/main_tabs/live_bot_window_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_live_bot_window_surface_py
    n_src_gui_main_tabs_live_bot_window_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_live_bot_window_surface_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
```

### src/gui/main_tabs/live_settings_tab_surface.py

Imported by 12. Imports 17.

```mermaid
flowchart LR
    n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_live_settings_tab_surface_py
    n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"] --> n_src_gui_main_tabs_live_settings_tab_surface_py
    n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"] --> n_src_gui_main_tabs_live_settings_tab_surface_py
    n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"] --> n_src_gui_main_tabs_live_settings_tab_surface_py
    n_src_gui_paper_paper_live_settings_tab_surface_py["src/gui/paper/paper_live_settings_tab_surface.py"] --> n_src_gui_main_tabs_live_settings_tab_surface_py
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] --> n_src_gui_main_tabs_live_settings_tab_surface_py
    n_src_gui_paper_paper_settings_tab_py["src/gui/paper/paper_settings_tab.py"] --> n_src_gui_main_tabs_live_settings_tab_surface_py
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] --> n_src_gui_main_tabs_live_settings_tab_surface_py
    n_src_gui_simulator_sim_live_settings_tab_surface_py["src/gui/simulator/sim_live_settings_tab_surface.py"] --> n_src_gui_main_tabs_live_settings_tab_surface_py
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] --> n_src_gui_main_tabs_live_settings_tab_surface_py
    n_src_gui_simulator_sim_settings_tab_py["src/gui/simulator/sim_settings_tab.py"] --> n_src_gui_main_tabs_live_settings_tab_surface_py
    n_src_trading_bot_presets_py["src/trading/bot_presets.py"] --> n_src_gui_main_tabs_live_settings_tab_surface_py
    n_src_gui_main_tabs_live_settings_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_live_settings_tab_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_live_settings_tab_surface_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_gui_main_tabs_live_settings_tab_surface_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_gui_main_tabs_live_settings_tab_surface_py --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_gui_main_tabs_live_settings_tab_surface_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_gui_main_tabs_live_settings_tab_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_live_settings_tab_surface_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_main_tabs_live_settings_tab_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_live_settings_tab_surface_py --> n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
    n_src_gui_main_tabs_live_settings_tab_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_live_settings_tab_surface_py --> n_src_trading_bot_variants_py["src/trading/bot_variants.py"]
    n_src_gui_main_tabs_live_settings_tab_surface_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_main_tabs_live_settings_tab_surface_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_main_tabs_live_settings_tab_surface_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_gui_main_tabs_live_settings_tab_surface_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_gui_main_tabs_live_settings_tab_surface_py --> n_src_trading_stack_math_py["src/trading/stack_math.py"]
```

### src/gui/main_tabs/live_status_tab_surface.py

Imported by 6. Imports 7.

```mermaid
flowchart LR
    n_src_gui_main_tabs_live_status_tab_surface_py["src/gui/main_tabs/live_status_tab_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_live_status_tab_surface_py
    n_src_gui_live_settings_status_tab_py["src/gui/live_settings/status_tab.py"] --> n_src_gui_main_tabs_live_status_tab_surface_py
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_gui_main_tabs_live_status_tab_surface_py
    n_src_gui_paper_paper_live_status_tab_surface_py["src/gui/paper/paper_live_status_tab_surface.py"] --> n_src_gui_main_tabs_live_status_tab_surface_py
    n_src_gui_simulator_sim_bot_detail_py["src/gui/simulator/sim_bot_detail.py"] --> n_src_gui_main_tabs_live_status_tab_surface_py
    n_src_gui_simulator_sim_live_status_tab_surface_py["src/gui/simulator/sim_live_status_tab_surface.py"] --> n_src_gui_main_tabs_live_status_tab_surface_py
    n_src_gui_main_tabs_live_status_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_live_status_tab_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_live_status_tab_surface_py --> n_src_core_fmt_py["src/core/fmt.py"]
    n_src_gui_main_tabs_live_status_tab_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_live_status_tab_surface_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_gui_main_tabs_live_status_tab_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_live_status_tab_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
```

### src/gui/main_tabs/main_window_surface.py

Imported by 22. Imports 25.

```mermaid
flowchart LR
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_main_tab_book_py["src/gui/main_tab_book.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_main_tabs_bot_swarm_tab_py["src/gui/main_tabs/bot_swarm_tab.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_main_tabs_charts_tab_py["src/gui/main_tabs/charts_tab.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_main_tabs_fleet_unlock_surface_py["src/gui/main_tabs/fleet_unlock_surface.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_main_tabs_history_tab_py["src/gui/main_tabs/history_tab.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_main_tabs_market_inspector_tab_py["src/gui/main_tabs/market_inspector_tab.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_main_tabs_paper_trader_tab_py["src/gui/main_tabs/paper_trader_tab.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_main_tabs_privacy_slot_py["src/gui/main_tabs/privacy_slot.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_main_tabs_simulator_tab_py["src/gui/main_tabs/simulator_tab.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_main_tabs_system_status_tab_surface_py["src/gui/main_tabs/system_status_tab_surface.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_react_main_window_py["src/gui/react_main_window.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_gui_main_tabs_main_window_surface_py
    n_src_gui_main_tabs_main_window_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_core_emit_contracts_py["src/core/emit_contracts.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_core_state_manager_py["src/core/state_manager.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_exchange_api_load_monitor_py["src/exchange/api_load_monitor.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_gui_bar_gradient_py["src/gui/bar_gradient.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_gui_main_tabs_console_tab_surface_py["src/gui/main_tabs/console_tab_surface.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_gui_main_tabs_history_tab_surface_py["src/gui/main_tabs/history_tab_surface.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_gui_main_tabs_system_status_tab_surface_py["src/gui/main_tabs/system_status_tab_surface.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_gui_paper___init___py["src/gui/paper/__init__.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_main_window_surface_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/gui/main_tabs/market_inspector_surface.py

Imported by 8. Imports 34.

```mermaid
flowchart LR
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_market_inspector_surface_py
    n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"] --> n_src_gui_main_tabs_market_inspector_surface_py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_main_tabs_market_inspector_surface_py
    n_src_gui_main_tabs_market_inspector_topologies_surface_py["src/gui/main_tabs/market_inspector_topologies_surface.py"] --> n_src_gui_main_tabs_market_inspector_surface_py
    n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"] --> n_src_gui_main_tabs_market_inspector_surface_py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_gui_main_tabs_market_inspector_surface_py
    n_src_gui_market_inspector_topologies_py["src/gui/market_inspector_topologies.py"] --> n_src_gui_main_tabs_market_inspector_surface_py
    n_src_gui_react_market_inspector_tab_py["src/gui/react_market_inspector_tab.py"] --> n_src_gui_main_tabs_market_inspector_surface_py
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_core_encryption_py["src/core/encryption.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_core_state_manager_py["src/core/state_manager.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_exchange_market_inspector_fetcher_py["src/exchange/market_inspector_fetcher.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_exchange_public_market_py["src/exchange/public_market.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_gui_main_tabs_class_filter_surface_py["src/gui/main_tabs/class_filter_surface.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_gui_main_tabs_phantom_bots_tab_surface_py["src/gui/main_tabs/phantom_bots_tab_surface.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_trading_ata_asset_maps_py["src/trading/ata_asset_maps.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_trading_ata_gate_scan_py["src/trading/ata_gate_scan.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_trading_ata_post_paths_py["src/trading/ata_post_paths.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_trading_ata_spm_push_py["src/trading/ata_spm_push.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_trading_ata_spm_send_py["src/trading/ata_spm_send.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_trading_market_inspector_py["src/trading/market_inspector.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_trading_scrumming_snapshots_py["src/trading/scrumming/snapshots.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_trading_stock_groups_py["src/trading/stock_groups.py"]
    n_src_gui_main_tabs_market_inspector_surface_py --> n_src_trading_topology_proposals_py["src/trading/topology_proposals.py"]
```

### src/gui/main_tabs/market_inspector_tab.py

Imported by 1. Imports 2.

```mermaid
flowchart LR
    n_src_gui_main_tabs_market_inspector_tab_py["src/gui/main_tabs/market_inspector_tab.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_market_inspector_tab_py
    n_src_gui_main_tabs_market_inspector_tab_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_main_tabs_market_inspector_tab_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
```

### src/gui/main_tabs/market_inspector_tab_surface.py

Imported by 7. Imports 5.

```mermaid
flowchart LR
    n_src_gui_main_tabs_market_inspector_tab_surface_py["src/gui/main_tabs/market_inspector_tab_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_market_inspector_tab_surface_py
    n_src_gui_live_settings_market_inspector_tab_py["src/gui/live_settings/market_inspector_tab.py"] --> n_src_gui_main_tabs_market_inspector_tab_surface_py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_gui_main_tabs_market_inspector_tab_surface_py
    n_src_gui_paper_paper_market_inspector_tab_py["src/gui/paper/paper_market_inspector_tab.py"] --> n_src_gui_main_tabs_market_inspector_tab_surface_py
    n_src_gui_paper_paper_market_inspector_tab_surface_py["src/gui/paper/paper_market_inspector_tab_surface.py"] --> n_src_gui_main_tabs_market_inspector_tab_surface_py
    n_src_gui_simulator_sim_market_inspector_tab_py["src/gui/simulator/sim_market_inspector_tab.py"] --> n_src_gui_main_tabs_market_inspector_tab_surface_py
    n_src_gui_simulator_sim_market_inspector_tab_surface_py["src/gui/simulator/sim_market_inspector_tab_surface.py"] --> n_src_gui_main_tabs_market_inspector_tab_surface_py
    n_src_gui_main_tabs_market_inspector_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_market_inspector_tab_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_market_inspector_tab_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_market_inspector_tab_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_market_inspector_tab_surface_py --> n_src_trading_market_inspector_py["src/trading/market_inspector.py"]
```

### src/gui/main_tabs/market_inspector_topologies_surface.py

Imported by 4. Imports 3.

```mermaid
flowchart LR
    n_src_gui_main_tabs_market_inspector_topologies_surface_py["src/gui/main_tabs/market_inspector_topologies_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_market_inspector_topologies_surface_py
    n_src_gui_market_inspector_py["src/gui/market_inspector.py"] --> n_src_gui_main_tabs_market_inspector_topologies_surface_py
    n_src_gui_market_inspector_topologies_py["src/gui/market_inspector_topologies.py"] --> n_src_gui_main_tabs_market_inspector_topologies_surface_py
    n_src_gui_react_market_inspector_tab_py["src/gui/react_market_inspector_tab.py"] --> n_src_gui_main_tabs_market_inspector_topologies_surface_py
    n_src_gui_main_tabs_market_inspector_topologies_surface_py --> n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"]
    n_src_gui_main_tabs_market_inspector_topologies_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_market_inspector_topologies_surface_py --> n_src_trading_topology_proposals_py["src/trading/topology_proposals.py"]
```

### src/gui/main_tabs/native_chart_surface.py

Imported by 8. Imports 11.

```mermaid
flowchart LR
    n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_native_chart_surface_py
    n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"] --> n_src_gui_main_tabs_native_chart_surface_py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_gui_main_tabs_native_chart_surface_py
    n_src_gui_main_tabs_status_log_surface_py["src/gui/main_tabs/status_log_surface.py"] --> n_src_gui_main_tabs_native_chart_surface_py
    n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"] --> n_src_gui_main_tabs_native_chart_surface_py
    n_src_gui_native_chart_py["src/gui/native_chart.py"] --> n_src_gui_main_tabs_native_chart_surface_py
    n_src_gui_react_charts_tab_py["src/gui/react_charts_tab.py"] --> n_src_gui_main_tabs_native_chart_surface_py
    n_src_gui_widgets_trade_charts_tab_py["src/gui/widgets/trade_charts_tab.py"] --> n_src_gui_main_tabs_native_chart_surface_py
    n_src_gui_main_tabs_native_chart_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_native_chart_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_native_chart_surface_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_gui_main_tabs_native_chart_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_native_chart_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_native_chart_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_native_chart_surface_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_main_tabs_native_chart_surface_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_main_tabs_native_chart_surface_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_gui_main_tabs_native_chart_surface_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
    n_src_gui_main_tabs_native_chart_surface_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/gui/main_tabs/notification_spool_surface.py

Imported by 1. Imports 3.

```mermaid
flowchart LR
    n_src_gui_main_tabs_notification_spool_surface_py["src/gui/main_tabs/notification_spool_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_notification_spool_surface_py
    n_src_gui_main_tabs_notification_spool_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_notification_spool_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_notification_spool_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
```

### src/gui/main_tabs/notify_stub.py

Imported by 1. Imports 3.

```mermaid
flowchart LR
    n_src_gui_main_tabs_notify_stub_py["src/gui/main_tabs/notify_stub.py"]
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_gui_main_tabs_notify_stub_py
    n_src_gui_main_tabs_notify_stub_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_notify_stub_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_notify_stub_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
```

### src/gui/main_tabs/paper_trader_tab.py

Imported by 1. Imports 4.

```mermaid
flowchart LR
    n_src_gui_main_tabs_paper_trader_tab_py["src/gui/main_tabs/paper_trader_tab.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_paper_trader_tab_py
    n_src_gui_main_tabs_paper_trader_tab_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_main_tabs_paper_trader_tab_py --> n_src_gui_paper___init___py["src/gui/paper/__init__.py"]
    n_src_gui_main_tabs_paper_trader_tab_py --> n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"]
    n_src_gui_main_tabs_paper_trader_tab_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
```

### src/gui/main_tabs/phantom_bots_tab_surface.py

Imported by 9. Imports 11.

```mermaid
flowchart LR
    n_src_gui_main_tabs_phantom_bots_tab_surface_py["src/gui/main_tabs/phantom_bots_tab_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_phantom_bots_tab_surface_py
    n_src_gui_live_settings_phantom_bots_tab_py["src/gui/live_settings/phantom_bots_tab.py"] --> n_src_gui_main_tabs_phantom_bots_tab_surface_py
    n_src_gui_main_tabs_bot_live_settings_surface_py["src/gui/main_tabs/bot_live_settings_surface.py"] --> n_src_gui_main_tabs_phantom_bots_tab_surface_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_gui_main_tabs_phantom_bots_tab_surface_py
    n_src_gui_paper_paper_phantom_bots_tab_py["src/gui/paper/paper_phantom_bots_tab.py"] --> n_src_gui_main_tabs_phantom_bots_tab_surface_py
    n_src_gui_paper_paper_phantom_bots_tab_surface_py["src/gui/paper/paper_phantom_bots_tab_surface.py"] --> n_src_gui_main_tabs_phantom_bots_tab_surface_py
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] --> n_src_gui_main_tabs_phantom_bots_tab_surface_py
    n_src_gui_simulator_sim_phantom_bots_tab_py["src/gui/simulator/sim_phantom_bots_tab.py"] --> n_src_gui_main_tabs_phantom_bots_tab_surface_py
    n_src_gui_simulator_sim_phantom_bots_tab_surface_py["src/gui/simulator/sim_phantom_bots_tab_surface.py"] --> n_src_gui_main_tabs_phantom_bots_tab_surface_py
    n_src_gui_main_tabs_phantom_bots_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_phantom_bots_tab_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_phantom_bots_tab_surface_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_gui_main_tabs_phantom_bots_tab_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_phantom_bots_tab_surface_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_main_tabs_phantom_bots_tab_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_phantom_bots_tab_surface_py --> n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
    n_src_gui_main_tabs_phantom_bots_tab_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_phantom_bots_tab_surface_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_main_tabs_phantom_bots_tab_surface_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_main_tabs_phantom_bots_tab_surface_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
```

### src/gui/main_tabs/positions_held_surface.py

Imported by 6. Imports 3.

```mermaid
flowchart LR
    n_src_gui_main_tabs_positions_held_surface_py["src/gui/main_tabs/positions_held_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_positions_held_surface_py
    n_src_gui_live_settings_positions_held_tab_py["src/gui/live_settings/positions_held_tab.py"] --> n_src_gui_main_tabs_positions_held_surface_py
    n_src_gui_paper_paper_positions_held_surface_py["src/gui/paper/paper_positions_held_surface.py"] --> n_src_gui_main_tabs_positions_held_surface_py
    n_src_gui_paper_paper_positions_held_tab_py["src/gui/paper/paper_positions_held_tab.py"] --> n_src_gui_main_tabs_positions_held_surface_py
    n_src_gui_simulator_sim_positions_held_surface_py["src/gui/simulator/sim_positions_held_surface.py"] --> n_src_gui_main_tabs_positions_held_surface_py
    n_src_gui_simulator_sim_positions_held_tab_py["src/gui/simulator/sim_positions_held_tab.py"] --> n_src_gui_main_tabs_positions_held_surface_py
    n_src_gui_main_tabs_positions_held_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_positions_held_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_positions_held_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
```

### src/gui/main_tabs/preflight_check_surface.py

Imported by 1. Imports 2.

```mermaid
flowchart LR
    n_src_gui_main_tabs_preflight_check_surface_py["src/gui/main_tabs/preflight_check_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_preflight_check_surface_py
    n_src_gui_main_tabs_preflight_check_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_preflight_check_surface_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
```

### src/gui/main_tabs/privacy_dot_surface.py

Imported by 8. Imports 5.

```mermaid
flowchart LR
    n_src_gui_main_tabs_privacy_dot_surface_py["src/gui/main_tabs/privacy_dot_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_privacy_dot_surface_py
    n_src_gui_main_tabs_dashboard_stat_card_surface_py["src/gui/main_tabs/dashboard_stat_card_surface.py"] --> n_src_gui_main_tabs_privacy_dot_surface_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_gui_main_tabs_privacy_dot_surface_py
    n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"] --> n_src_gui_main_tabs_privacy_dot_surface_py
    n_src_gui_main_tabs_spendable_profits_surface_py["src/gui/main_tabs/spendable_profits_surface.py"] --> n_src_gui_main_tabs_privacy_dot_surface_py
    n_src_gui_react_dashboard_stat_card_py["src/gui/react_dashboard_stat_card.py"] --> n_src_gui_main_tabs_privacy_dot_surface_py
    n_src_gui_react_spendable_profits_py["src/gui/react_spendable_profits.py"] --> n_src_gui_main_tabs_privacy_dot_surface_py
    n_src_gui_widgets_privacy_dot_py["src/gui/widgets/privacy_dot.py"] --> n_src_gui_main_tabs_privacy_dot_surface_py
    n_src_gui_main_tabs_privacy_dot_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_privacy_dot_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_privacy_dot_surface_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_main_tabs_privacy_dot_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_privacy_dot_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
```

### src/gui/main_tabs/privacy_slot.py

Imported by 1. Imports 7.

```mermaid
flowchart LR
    n_src_gui_main_tabs_privacy_slot_py["src/gui/main_tabs/privacy_slot.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_privacy_slot_py
    n_src_gui_main_tabs_privacy_slot_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_privacy_slot_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_main_tabs_privacy_slot_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_main_tabs_privacy_slot_py --> n_src_gui_main_tab_book_py["src/gui/main_tab_book.py"]
    n_src_gui_main_tabs_privacy_slot_py --> n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"]
    n_src_gui_main_tabs_privacy_slot_py --> n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
    n_src_gui_main_tabs_privacy_slot_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
```

### src/gui/main_tabs/pulse_manager_surface.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_gui_main_tabs_pulse_manager_surface_py["src/gui/main_tabs/pulse_manager_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_pulse_manager_surface_py
```

### src/gui/main_tabs/qt_safe_events_surface.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_gui_main_tabs_qt_safe_events_surface_py["src/gui/main_tabs/qt_safe_events_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_qt_safe_events_surface_py
```

### src/gui/main_tabs/quick_routing_surface.py

Imported by 4. Imports 10.

```mermaid
flowchart LR
    n_src_gui_main_tabs_quick_routing_surface_py["src/gui/main_tabs/quick_routing_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_quick_routing_surface_py
    n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"] --> n_src_gui_main_tabs_quick_routing_surface_py
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] --> n_src_gui_main_tabs_quick_routing_surface_py
    n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"] --> n_src_gui_main_tabs_quick_routing_surface_py
    n_src_gui_main_tabs_quick_routing_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_quick_routing_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_quick_routing_surface_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_gui_main_tabs_quick_routing_surface_py --> n_src_core_state_manager_py["src/core/state_manager.py"]
    n_src_gui_main_tabs_quick_routing_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_quick_routing_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_quick_routing_surface_py --> n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"]
    n_src_gui_main_tabs_quick_routing_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_quick_routing_surface_py --> n_src_trading_dynamic_rewire_py["src/trading/dynamic_rewire.py"]
    n_src_gui_main_tabs_quick_routing_surface_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
```

### src/gui/main_tabs/react_history_panel_surface.py

Imported by 1. Imports 3.

```mermaid
flowchart LR
    n_src_gui_main_tabs_react_history_panel_surface_py["src/gui/main_tabs/react_history_panel_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_react_history_panel_surface_py
    n_src_gui_main_tabs_react_history_panel_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_react_history_panel_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_react_history_panel_surface_py --> n_src_exchange_history_read_contract_py["src/exchange/history_read_contract.py"]
```

### src/gui/main_tabs/retired_surfaces.py

Imported by 6. Imports 0.

```mermaid
flowchart LR
    n_src_gui_main_tabs_retired_surfaces_py["src/gui/main_tabs/retired_surfaces.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_retired_surfaces_py
    n_src_gui_main_tabs_alerts_tab_surface_py["src/gui/main_tabs/alerts_tab_surface.py"] --> n_src_gui_main_tabs_retired_surfaces_py
    n_src_gui_main_tabs_analytics_tab_surface_py["src/gui/main_tabs/analytics_tab_surface.py"] --> n_src_gui_main_tabs_retired_surfaces_py
    n_src_gui_main_tabs_audio_suite_surface_py["src/gui/main_tabs/audio_suite_surface.py"] --> n_src_gui_main_tabs_retired_surfaces_py
    n_src_gui_main_tabs_journal_tab_surface_py["src/gui/main_tabs/journal_tab_surface.py"] --> n_src_gui_main_tabs_retired_surfaces_py
    n_src_gui_main_tabs_risk_tab_surface_py["src/gui/main_tabs/risk_tab_surface.py"] --> n_src_gui_main_tabs_retired_surfaces_py
```

### src/gui/main_tabs/retired_tabs.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_gui_main_tabs_retired_tabs_py["src/gui/main_tabs/retired_tabs.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_retired_tabs_py
```

### src/gui/main_tabs/risk_tab_surface.py

Imported by 0. Imports 6.

```mermaid
flowchart LR
    n_src_gui_main_tabs_risk_tab_surface_py["src/gui/main_tabs/risk_tab_surface.py"]
    n_src_gui_main_tabs_risk_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_risk_tab_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_risk_tab_surface_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_main_tabs_risk_tab_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_risk_tab_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_risk_tab_surface_py --> n_src_gui_main_tabs_retired_surfaces_py["src/gui/main_tabs/retired_surfaces.py"]
```

### src/gui/main_tabs/settings_dialog_surface.py

Imported by 7. Imports 28.

```mermaid
flowchart LR
    n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_settings_dialog_surface_py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_main_tabs_settings_dialog_surface_py
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_gui_main_tabs_settings_dialog_surface_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_settings_dialog_surface_py
    n_src_gui_react_settings_dialog_py["src/gui/react_settings_dialog.py"] --> n_src_gui_main_tabs_settings_dialog_surface_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_gui_main_tabs_settings_dialog_surface_py
    n_tools_capture_screen_figure_py["tools/capture_screen_figure.py"] --> n_src_gui_main_tabs_settings_dialog_surface_py
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_core_encryption_py["src/core/encryption.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_core_sms_engine_py["src/core/sms_engine.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_exchange_market_lists_py["src/exchange/market_lists.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_exchange_robinhood_connector_py["src/exchange/robinhood_connector.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_gui_main_tabs_init_wizard_surface_py["src/gui/main_tabs/init_wizard_surface.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_simulator_sim_options_py["src/simulator/sim_options.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_stocks___init___py["src/stocks/__init__.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_stocks_alpaca_connector_py["src/stocks/alpaca_connector.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_stocks_etrade_connector_py["src/stocks/etrade_connector.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_trading_ata_spm_signin_py["src/trading/ata_spm_signin.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_main_tabs_settings_dialog_surface_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/gui/main_tabs/simulator_tab.py

Imported by 1. Imports 12.

```mermaid
flowchart LR
    n_src_gui_main_tabs_simulator_tab_py["src/gui/main_tabs/simulator_tab.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_simulator_tab_py
    n_src_gui_main_tabs_simulator_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_simulator_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_simulator_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_simulator_tab_py --> n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"]
    n_src_gui_main_tabs_simulator_tab_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_main_tabs_simulator_tab_py --> n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"]
    n_src_gui_main_tabs_simulator_tab_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
    n_src_gui_main_tabs_simulator_tab_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_gui_main_tabs_simulator_tab_py --> n_src_simulator_live_pause_py["src/simulator/live_pause.py"]
    n_src_gui_main_tabs_simulator_tab_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_simulator_tab_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_main_tabs_simulator_tab_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
```

### src/gui/main_tabs/simulator_tab_surface.py

Imported by 10. Imports 37.

```mermaid
flowchart LR
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_simulator_tab_surface_py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_main_tabs_simulator_tab_surface_py
    n_src_gui_main_tabs_simulator_tab_py["src/gui/main_tabs/simulator_tab.py"] --> n_src_gui_main_tabs_simulator_tab_surface_py
    n_src_gui_simulator_sim_exchange_tab_py["src/gui/simulator/sim_exchange_tab.py"] --> n_src_gui_main_tabs_simulator_tab_surface_py
    n_src_gui_simulator_sim_exchange_tab_surface_py["src/gui/simulator/sim_exchange_tab_surface.py"] --> n_src_gui_main_tabs_simulator_tab_surface_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui_main_tabs_simulator_tab_surface_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_gui_main_tabs_simulator_tab_surface_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_gui_main_tabs_simulator_tab_surface_py
    n_src_gui_simulator_tab_py["src/gui/simulator_tab.py"] --> n_src_gui_main_tabs_simulator_tab_surface_py
    n_unreached_gui_react_simulator_tab_py["unreached/gui/react_simulator_tab.py"] --> n_src_gui_main_tabs_simulator_tab_surface_py
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_exchange_currency_rate_monitor_py["src/exchange/currency_rate_monitor.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_gui_simulator___init___py["src/gui/simulator/__init__.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_gui_simulator_sim_bot_status_table_surface_py["src/gui/simulator/sim_bot_status_table_surface.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_gui_theme_engine_py["src/gui/theme_engine.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_simulator_fleet_source_py["src/simulator/fleet_source.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_simulator_portfolio_battery_py["src/simulator/portfolio_battery.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_simulator_portfolios_py["src/simulator/portfolios.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_simulator_sim_options_py["src/simulator/sim_options.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_simulator_tablet_source_py["src/simulator/tablet_source.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_simulator_validation_py["src/simulator/validation.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_simulator_ytd_snapshot_py["src/simulator/ytd_snapshot.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_trading_stone_tablets___init___py["src/trading/stone_tablets/__init__.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_trading_stone_tablets_ra_paths_py["src/trading/stone_tablets/ra_paths.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_trading_stone_tablets_storage_py["src/trading/stone_tablets/storage.py"]
    n_src_gui_main_tabs_simulator_tab_surface_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/gui/main_tabs/spendable_profits_surface.py

Imported by 3. Imports 8.

```mermaid
flowchart LR
    n_src_gui_main_tabs_spendable_profits_surface_py["src/gui/main_tabs/spendable_profits_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_spendable_profits_surface_py
    n_src_gui_react_spendable_profits_py["src/gui/react_spendable_profits.py"] --> n_src_gui_main_tabs_spendable_profits_surface_py
    n_src_gui_widgets_spendable_profits_py["src/gui/widgets/spendable_profits.py"] --> n_src_gui_main_tabs_spendable_profits_surface_py
    n_src_gui_main_tabs_spendable_profits_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_spendable_profits_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_spendable_profits_surface_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_main_tabs_spendable_profits_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_spendable_profits_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_spendable_profits_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_spendable_profits_surface_py --> n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"]
    n_src_gui_main_tabs_spendable_profits_surface_py --> n_src_gui_main_tabs_privacy_dot_surface_py["src/gui/main_tabs/privacy_dot_surface.py"]
```

### src/gui/main_tabs/splash_screen_painter.py

Imported by 1. Imports 4.

```mermaid
flowchart LR
    n_src_gui_main_tabs_splash_screen_painter_py["src/gui/main_tabs/splash_screen_painter.py"]
    n_main_py["main.py"] --> n_src_gui_main_tabs_splash_screen_painter_py
    n_src_gui_main_tabs_splash_screen_painter_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_splash_screen_painter_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_splash_screen_painter_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_splash_screen_painter_py --> n_src_gui_main_tabs_splash_screen_surface_py["src/gui/main_tabs/splash_screen_surface.py"]
```

### src/gui/main_tabs/splash_screen_surface.py

Imported by 2. Imports 1.

```mermaid
flowchart LR
    n_src_gui_main_tabs_splash_screen_surface_py["src/gui/main_tabs/splash_screen_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_splash_screen_surface_py
    n_src_gui_main_tabs_splash_screen_painter_py["src/gui/main_tabs/splash_screen_painter.py"] --> n_src_gui_main_tabs_splash_screen_surface_py
    n_src_gui_main_tabs_splash_screen_surface_py --> n_src___init___py["src/__init__.py"]
```

### src/gui/main_tabs/stack_tranches_tab_surface.py

Imported by 6. Imports 14.

```mermaid
flowchart LR
    n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_stack_tranches_tab_surface_py
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src_gui_main_tabs_stack_tranches_tab_surface_py
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"] --> n_src_gui_main_tabs_stack_tranches_tab_surface_py
    n_src_gui_paper_paper_stack_tranches_tab_surface_py["src/gui/paper/paper_stack_tranches_tab_surface.py"] --> n_src_gui_main_tabs_stack_tranches_tab_surface_py
    n_src_gui_simulator_sim_stack_tranches_tab_py["src/gui/simulator/sim_stack_tranches_tab.py"] --> n_src_gui_main_tabs_stack_tranches_tab_surface_py
    n_src_gui_simulator_sim_stack_tranches_tab_surface_py["src/gui/simulator/sim_stack_tranches_tab_surface.py"] --> n_src_gui_main_tabs_stack_tranches_tab_surface_py
    n_src_gui_main_tabs_stack_tranches_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_stack_tranches_tab_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_stack_tranches_tab_surface_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_main_tabs_stack_tranches_tab_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_stack_tranches_tab_surface_py --> n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"]
    n_src_gui_main_tabs_stack_tranches_tab_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_stack_tranches_tab_surface_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_gui_main_tabs_stack_tranches_tab_surface_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_main_tabs_stack_tranches_tab_surface_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_main_tabs_stack_tranches_tab_surface_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_gui_main_tabs_stack_tranches_tab_surface_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_gui_main_tabs_stack_tranches_tab_surface_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_gui_main_tabs_stack_tranches_tab_surface_py --> n_src_trading_stack_math_py["src/trading/stack_math.py"]
    n_src_gui_main_tabs_stack_tranches_tab_surface_py --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
```

### src/gui/main_tabs/start_all_progress_surface.py

Imported by 5. Imports 3.

```mermaid
flowchart LR
    n_src_gui_main_tabs_start_all_progress_surface_py["src/gui/main_tabs/start_all_progress_surface.py"]
    n_main_py["main.py"] --> n_src_gui_main_tabs_start_all_progress_surface_py
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_start_all_progress_surface_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_start_all_progress_surface_py
    n_src_gui_react_start_all_progress_py["src/gui/react_start_all_progress.py"] --> n_src_gui_main_tabs_start_all_progress_surface_py
    n_src_gui_start_all_progress_dialog_py["src/gui/start_all_progress_dialog.py"] --> n_src_gui_main_tabs_start_all_progress_surface_py
    n_src_gui_main_tabs_start_all_progress_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_start_all_progress_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_start_all_progress_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
```

### src/gui/main_tabs/status_log_surface.py

Imported by 9. Imports 9.

```mermaid
flowchart LR
    n_src_gui_main_tabs_status_log_surface_py["src/gui/main_tabs/status_log_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_status_log_surface_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_main_tabs_status_log_surface_py
    n_src_gui_paper_paper_status_log_py["src/gui/paper/paper_status_log.py"] --> n_src_gui_main_tabs_status_log_surface_py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_gui_main_tabs_status_log_surface_py
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] --> n_src_gui_main_tabs_status_log_surface_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui_main_tabs_status_log_surface_py
    n_src_gui_simulator_sim_status_log_py["src/gui/simulator/sim_status_log.py"] --> n_src_gui_main_tabs_status_log_surface_py
    n_src_gui_widgets_status_log_py["src/gui/widgets/status_log.py"] --> n_src_gui_main_tabs_status_log_surface_py
    n_unreached_gui_react_status_log_py["unreached/gui/react_status_log.py"] --> n_src_gui_main_tabs_status_log_surface_py
    n_src_gui_main_tabs_status_log_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_status_log_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_status_log_surface_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_gui_main_tabs_status_log_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_status_log_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_status_log_surface_py --> n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"]
    n_src_gui_main_tabs_status_log_surface_py --> n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"]
    n_src_gui_main_tabs_status_log_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_status_log_surface_py --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
```

### src/gui/main_tabs/stock_main_window_surface.py

Imported by 2. Imports 5.

```mermaid
flowchart LR
    n_src_gui_main_tabs_stock_main_window_surface_py["src/gui/main_tabs/stock_main_window_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_stock_main_window_surface_py
    n_unreached_gui_stock_main_window_py["unreached/gui/stock_main_window.py"] --> n_src_gui_main_tabs_stock_main_window_surface_py
    n_src_gui_main_tabs_stock_main_window_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_stock_main_window_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_stock_main_window_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_stock_main_window_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_stock_main_window_surface_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/gui/main_tabs/system_status_tab.py

Imported by 1. Imports 2.

```mermaid
flowchart LR
    n_src_gui_main_tabs_system_status_tab_py["src/gui/main_tabs/system_status_tab.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_system_status_tab_py
    n_src_gui_main_tabs_system_status_tab_py --> n_src_gui_main_tabs_system_status_tab_surface_py["src/gui/main_tabs/system_status_tab_surface.py"]
    n_src_gui_main_tabs_system_status_tab_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
```

### src/gui/main_tabs/system_status_tab_surface.py

Imported by 5. Imports 4.

```mermaid
flowchart LR
    n_src_gui_main_tabs_system_status_tab_surface_py["src/gui/main_tabs/system_status_tab_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_system_status_tab_surface_py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_main_tabs_system_status_tab_surface_py
    n_src_gui_main_tabs_system_status_tab_py["src/gui/main_tabs/system_status_tab.py"] --> n_src_gui_main_tabs_system_status_tab_surface_py
    n_src_gui_qt_system_status_tab_py["src/gui/qt_system_status_tab.py"] --> n_src_gui_main_tabs_system_status_tab_surface_py
    n_src_gui_react_system_status_tab_py["src/gui/react_system_status_tab.py"] --> n_src_gui_main_tabs_system_status_tab_surface_py
    n_src_gui_main_tabs_system_status_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_system_status_tab_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_system_status_tab_surface_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_main_tabs_system_status_tab_surface_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
```

### src/gui/main_tabs/table_cells_surface.py

Imported by 6. Imports 11.

```mermaid
flowchart LR
    n_src_gui_main_tabs_table_cells_surface_py["src/gui/main_tabs/table_cells_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_table_cells_surface_py
    n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"] --> n_src_gui_main_tabs_table_cells_surface_py
    n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"] --> n_src_gui_main_tabs_table_cells_surface_py
    n_src_gui_paper_paper_bot_status_table_surface_py["src/gui/paper/paper_bot_status_table_surface.py"] --> n_src_gui_main_tabs_table_cells_surface_py
    n_src_gui_simulator_sim_bot_status_table_surface_py["src/gui/simulator/sim_bot_status_table_surface.py"] --> n_src_gui_main_tabs_table_cells_surface_py
    n_src_gui_table_cells_py["src/gui/table_cells.py"] --> n_src_gui_main_tabs_table_cells_surface_py
    n_src_gui_main_tabs_table_cells_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_table_cells_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_table_cells_surface_py --> n_src_core_price_age_py["src/core/price_age.py"]
    n_src_gui_main_tabs_table_cells_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_table_cells_surface_py --> n_src_exchange_currency_rate_monitor_py["src/exchange/currency_rate_monitor.py"]
    n_src_gui_main_tabs_table_cells_surface_py --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_gui_main_tabs_table_cells_surface_py --> n_src_exchange_market_pairs_scout_py["src/exchange/market_pairs_scout.py"]
    n_src_gui_main_tabs_table_cells_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_table_cells_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_table_cells_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_table_cells_surface_py --> n_src_trading_target_bands_py["src/trading/target_bands.py"]
```

### src/gui/main_tabs/theme_engine_surface.py

Imported by 1. Imports 4.

```mermaid
flowchart LR
    n_src_gui_main_tabs_theme_engine_surface_py["src/gui/main_tabs/theme_engine_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_theme_engine_surface_py
    n_src_gui_main_tabs_theme_engine_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_theme_engine_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_theme_engine_surface_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_main_tabs_theme_engine_surface_py --> n_src_gui_theme_engine_py["src/gui/theme_engine.py"]
```

### src/gui/main_tabs/trade_charts_tab_surface.py

Imported by 7. Imports 12.

```mermaid
flowchart LR
    n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_trade_charts_tab_surface_py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_main_tabs_trade_charts_tab_surface_py
    n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"] --> n_src_gui_main_tabs_trade_charts_tab_surface_py
    n_src_gui_main_tabs_status_log_surface_py["src/gui/main_tabs/status_log_surface.py"] --> n_src_gui_main_tabs_trade_charts_tab_surface_py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_gui_main_tabs_trade_charts_tab_surface_py
    n_src_gui_react_charts_tab_py["src/gui/react_charts_tab.py"] --> n_src_gui_main_tabs_trade_charts_tab_surface_py
    n_src_gui_widgets_trade_charts_tab_py["src/gui/widgets/trade_charts_tab.py"] --> n_src_gui_main_tabs_trade_charts_tab_surface_py
    n_src_gui_main_tabs_trade_charts_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_trade_charts_tab_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_trade_charts_tab_surface_py --> n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"]
    n_src_gui_main_tabs_trade_charts_tab_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_trade_charts_tab_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_trade_charts_tab_surface_py --> n_src_gui_main_tabs_market_inspector_surface_py["src/gui/main_tabs/market_inspector_surface.py"]
    n_src_gui_main_tabs_trade_charts_tab_surface_py --> n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"]
    n_src_gui_main_tabs_trade_charts_tab_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_trade_charts_tab_surface_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_main_tabs_trade_charts_tab_surface_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_main_tabs_trade_charts_tab_surface_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_gui_main_tabs_trade_charts_tab_surface_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
```

### src/gui/main_tabs/trading_tab.py

Imported by 3. Imports 23.

```mermaid
flowchart LR
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"]
    n_src_gui_main_tabs_header_strip_py["src/gui/main_tabs/header_strip.py"] --> n_src_gui_main_tabs_trading_tab_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_trading_tab_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_main_tabs_trading_tab_py
    n_src_gui_main_tabs_trading_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_gui_main_tab_book_py["src/gui/main_tab_book.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_gui_main_tabs_class_filter_tab_py["src/gui/main_tabs/class_filter_tab.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_gui_main_tabs_notify_stub_py["src/gui/main_tabs/notify_stub.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_gui_main_tabs_settings_dialog_surface_py["src/gui/main_tabs/settings_dialog_surface.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"]
    n_src_gui_main_tabs_trading_tab_py --> n_src_gui_widgets_status_log_py["src/gui/widgets/status_log.py"]
```

### src/gui/main_tabs/trading_tab_surface.py

Imported by 20. Imports 15.

```mermaid
flowchart LR
    n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_main_py["main.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_fleet_creation_py["src/gui/fleet_creation.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_main_tab_book_py["src/gui/main_tab_book.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_main_tabs_venue_tree_py["src/gui/main_tabs/venue_tree.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_paper_paper_bot_wizard_surface_py["src/gui/paper/paper_bot_wizard_surface.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_simulator_sim_bot_wizard_surface_py["src/gui/simulator/sim_bot_wizard_surface.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_simulator_sim_trading_tab_surface_py["src/gui/simulator/sim_trading_tab_surface.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_widgets_exchange_tab_py["src/gui/widgets/exchange_tab.py"] --> n_src_gui_main_tabs_trading_tab_surface_py
    n_src_gui_main_tabs_trading_tab_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_trading_tab_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_trading_tab_surface_py --> n_src_exchange_api_access_py["src/exchange/api_access.py"]
    n_src_gui_main_tabs_trading_tab_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_trading_tab_surface_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_main_tabs_trading_tab_surface_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_main_tabs_trading_tab_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_trading_tab_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_trading_tab_surface_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_main_tabs_trading_tab_surface_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_main_tabs_trading_tab_surface_py --> n_src_gui_main_tabs_crypto_news_ticker_surface_py["src/gui/main_tabs/crypto_news_ticker_surface.py"]
    n_src_gui_main_tabs_trading_tab_surface_py --> n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"]
    n_src_gui_main_tabs_trading_tab_surface_py --> n_src_gui_main_tabs_extractor_bot_table_surface_py["src/gui/main_tabs/extractor_bot_table_surface.py"]
    n_src_gui_main_tabs_trading_tab_surface_py --> n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
    n_src_gui_main_tabs_trading_tab_surface_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
```

### src/gui/main_tabs/tradingview_chart_surface.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_gui_main_tabs_tradingview_chart_surface_py["src/gui/main_tabs/tradingview_chart_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_tradingview_chart_surface_py
```

### src/gui/main_tabs/usb_auth_widget_surface.py

Imported by 1. Imports 1.

```mermaid
flowchart LR
    n_src_gui_main_tabs_usb_auth_widget_surface_py["src/gui/main_tabs/usb_auth_widget_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_usb_auth_widget_surface_py
    n_src_gui_main_tabs_usb_auth_widget_surface_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
```

### src/gui/main_tabs/venue_tree.py

Imported by 1. Imports 8.

```mermaid
flowchart LR
    n_src_gui_main_tabs_venue_tree_py["src/gui/main_tabs/venue_tree.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_main_tabs_venue_tree_py
    n_src_gui_main_tabs_venue_tree_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_venue_tree_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_venue_tree_py --> n_src_exchange_api_load_monitor_py["src/exchange/api_load_monitor.py"]
    n_src_gui_main_tabs_venue_tree_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_venue_tree_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_venue_tree_py --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_src_gui_main_tabs_venue_tree_py --> n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"]
    n_src_gui_main_tabs_venue_tree_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
```

### src/gui/main_tabs/venue_tree_surface.py

Imported by 3. Imports 16.

```mermaid
flowchart LR
    n_src_gui_main_tabs_venue_tree_surface_py["src/gui/main_tabs/venue_tree_surface.py"]
    n_src_gui_main_tabs_venue_tree_py["src/gui/main_tabs/venue_tree.py"] --> n_src_gui_main_tabs_venue_tree_surface_py
    n_src_gui_react_venue_tree_py["src/gui/react_venue_tree.py"] --> n_src_gui_main_tabs_venue_tree_surface_py
    n_src_gui_venue_tree_window_py["src/gui/venue_tree_window.py"] --> n_src_gui_main_tabs_venue_tree_surface_py
    n_src_gui_main_tabs_venue_tree_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_venue_tree_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_main_tabs_venue_tree_surface_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_main_tabs_venue_tree_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_main_tabs_venue_tree_surface_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_gui_main_tabs_venue_tree_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_venue_tree_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_main_tabs_venue_tree_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_main_tabs_venue_tree_surface_py --> n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"]
    n_src_gui_main_tabs_venue_tree_surface_py --> n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"]
    n_src_gui_main_tabs_venue_tree_surface_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_main_tabs_venue_tree_surface_py --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_src_gui_main_tabs_venue_tree_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_main_tabs_venue_tree_surface_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_main_tabs_venue_tree_surface_py --> n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"]
    n_src_gui_main_tabs_venue_tree_surface_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
```

### src/gui/main_tabs/visualizer_themes_surface.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_gui_main_tabs_visualizer_themes_surface_py["src/gui/main_tabs/visualizer_themes_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_visualizer_themes_surface_py
```

### src/gui/main_tabs/widgets_package_surface.py

Imported by 1. Imports 3.

```mermaid
flowchart LR
    n_src_gui_main_tabs_widgets_package_surface_py["src/gui/main_tabs/widgets_package_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_widgets_package_surface_py
    n_src_gui_main_tabs_widgets_package_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_main_tabs_widgets_package_surface_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_main_tabs_widgets_package_surface_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
```

### src/gui/main_tabs/wire_canvas_surface.py

Imported by 4. Imports 0.

```mermaid
flowchart LR
    n_src_gui_main_tabs_wire_canvas_surface_py["src/gui/main_tabs/wire_canvas_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_main_tabs_wire_canvas_surface_py
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_gui_main_tabs_wire_canvas_surface_py
    n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"] --> n_src_gui_main_tabs_wire_canvas_surface_py
    n_src_gui_visualizer_wire_canvas_py["src/gui/visualizer/wire_canvas.py"] --> n_src_gui_main_tabs_wire_canvas_surface_py
```
