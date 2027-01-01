# Structure Map of src/gui/widgets

Reference. One chart for each of the 19 Python modules in `src/gui/widgets/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/gui/widgets/__init__.py

Imported by 20. Imports 4.

```mermaid
flowchart LR
    n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"]
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_gui_widgets___init___py
    n_src_gui_main_tabs_charts_tab_py["src/gui/main_tabs/charts_tab.py"] --> n_src_gui_widgets___init___py
    n_src_gui_main_tabs_header_strip_py["src/gui/main_tabs/header_strip.py"] --> n_src_gui_widgets___init___py
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_gui_widgets___init___py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_widgets___init___py
    n_src_gui_paper_paper_bot_status_table_py["src/gui/paper/paper_bot_status_table.py"] --> n_src_gui_widgets___init___py
    n_src_gui_paper_paper_exchange_tab_py["src/gui/paper/paper_exchange_tab.py"] --> n_src_gui_widgets___init___py
    n_src_gui_paper_paper_extractor_bot_table_py["src/gui/paper/paper_extractor_bot_table.py"] --> n_src_gui_widgets___init___py
    n_src_gui_paper_paper_status_log_py["src/gui/paper/paper_status_log.py"] --> n_src_gui_widgets___init___py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_widgets___init___py
    n_src_gui_react_dashboard_stat_card_py["src/gui/react_dashboard_stat_card.py"] --> n_src_gui_widgets___init___py
    n_src_gui_react_spendable_profits_py["src/gui/react_spendable_profits.py"] --> n_src_gui_widgets___init___py
    n_src_gui_simulator_sim_bot_status_table_py["src/gui/simulator/sim_bot_status_table.py"] --> n_src_gui_widgets___init___py
    n_src_gui_simulator_sim_extractor_bot_table_py["src/gui/simulator/sim_extractor_bot_table.py"] --> n_src_gui_widgets___init___py
    n_src_gui_simulator_sim_indicator_panel_py["src/gui/simulator/sim_indicator_panel.py"] --> n_src_gui_widgets___init___py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_gui_widgets___init___py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_widgets___init___py
    n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"] --> n_src_gui_widgets___init___py
    n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"] --> n_src_gui_widgets___init___py
    n_unreached_gui_stock_main_window_py["unreached/gui/stock_main_window.py"] --> n_src_gui_widgets___init___py
    n_src_gui_widgets___init___py --> n_src___init___py["src/__init__.py"]
    n_src_gui_widgets___init___py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_widgets___init___py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_widgets___init___py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/widgets/api_tester_tab.py

Imported by 1. Imports 12.

```mermaid
flowchart LR
    n_src_gui_widgets_api_tester_tab_py["src/gui/widgets/api_tester_tab.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_widgets_api_tester_tab_py
    n_src_gui_widgets_api_tester_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_widgets_api_tester_tab_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_widgets_api_tester_tab_py --> n_src_core_encryption_py["src/core/encryption.py"]
    n_src_gui_widgets_api_tester_tab_py --> n_src_core_safe_url_py["src/core/safe_url.py"]
    n_src_gui_widgets_api_tester_tab_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_widgets_api_tester_tab_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_widgets_api_tester_tab_py --> n_src_exchange_ccxt_connector_py["src/exchange/ccxt_connector.py"]
    n_src_gui_widgets_api_tester_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_widgets_api_tester_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_widgets_api_tester_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_widgets_api_tester_tab_py --> n_src_gui_main_tabs_api_tester_tab_surface_py["src/gui/main_tabs/api_tester_tab_surface.py"]
    n_src_gui_widgets_api_tester_tab_py --> n_src_gui_qt_safe_events_py["src/gui/qt_safe_events.py"]
```

### src/gui/widgets/bot_selection.py

Imported by 5. Imports 2.

```mermaid
flowchart LR
    n_src_gui_widgets_bot_selection_py["src/gui/widgets/bot_selection.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_widgets_bot_selection_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_widgets_bot_selection_py
    n_src_gui_simulator_sim_trading_tab_py["src/gui/simulator/sim_trading_tab.py"] --> n_src_gui_widgets_bot_selection_py
    n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"] --> n_src_gui_widgets_bot_selection_py
    n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"] --> n_src_gui_widgets_bot_selection_py
    n_src_gui_widgets_bot_selection_py --> n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"]
    n_src_gui_widgets_bot_selection_py --> n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"]
```

### src/gui/widgets/bot_status_table.py

Imported by 6. Imports 15.

```mermaid
flowchart LR
    n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_widgets_bot_status_table_py
    n_src_gui_paper_paper_bot_status_table_py["src/gui/paper/paper_bot_status_table.py"] --> n_src_gui_widgets_bot_status_table_py
    n_src_gui_simulator_sim_bot_status_table_py["src/gui/simulator/sim_bot_status_table.py"] --> n_src_gui_widgets_bot_status_table_py
    n_src_gui_widgets_bot_selection_py["src/gui/widgets/bot_selection.py"] --> n_src_gui_widgets_bot_status_table_py
    n_src_gui_widgets_exchange_tab_py["src/gui/widgets/exchange_tab.py"] --> n_src_gui_widgets_bot_status_table_py
    n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"] --> n_src_gui_widgets_bot_status_table_py
    n_src_gui_widgets_bot_status_table_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_widgets_bot_status_table_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_widgets_bot_status_table_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_widgets_bot_status_table_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_widgets_bot_status_table_py --> n_src_exchange_exchange_chart_urls_py["src/exchange/exchange_chart_urls.py"]
    n_src_gui_widgets_bot_status_table_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_gui_widgets_bot_status_table_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_widgets_bot_status_table_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_widgets_bot_status_table_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_widgets_bot_status_table_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_widgets_bot_status_table_py --> n_src_gui_table_cells_py["src/gui/table_cells.py"]
    n_src_gui_widgets_bot_status_table_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_widgets_bot_status_table_py --> n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"]
    n_src_gui_widgets_bot_status_table_py --> n_src_gui_widgets_bot_selection_py["src/gui/widgets/bot_selection.py"]
    n_src_gui_widgets_bot_status_table_py --> n_src_gui_widgets_privacy_dot_py["src/gui/widgets/privacy_dot.py"]
```

### src/gui/widgets/conf_cell_bar.py

Imported by 2. Imports 3.

```mermaid
flowchart LR
    n_src_gui_widgets_conf_cell_bar_py["src/gui/widgets/conf_cell_bar.py"]
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_gui_widgets_conf_cell_bar_py
    n_src_gui_simulator_sim_indicator_panel_py["src/gui/simulator/sim_indicator_panel.py"] --> n_src_gui_widgets_conf_cell_bar_py
    n_src_gui_widgets_conf_cell_bar_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_widgets_conf_cell_bar_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_widgets_conf_cell_bar_py --> n_src_gui_bar_gradient_py["src/gui/bar_gradient.py"]
```

### src/gui/widgets/dashboard_stat_card.py

Imported by 5. Imports 10.

```mermaid
flowchart LR
    n_src_gui_widgets_dashboard_stat_card_py["src/gui/widgets/dashboard_stat_card.py"]
    n_src_gui_main_tabs_header_strip_py["src/gui/main_tabs/header_strip.py"] --> n_src_gui_widgets_dashboard_stat_card_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_widgets_dashboard_stat_card_py
    n_src_gui_react_dashboard_stat_card_py["src/gui/react_dashboard_stat_card.py"] --> n_src_gui_widgets_dashboard_stat_card_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_widgets_dashboard_stat_card_py
    n_src_gui_widgets_spendable_profits_py["src/gui/widgets/spendable_profits.py"] --> n_src_gui_widgets_dashboard_stat_card_py
    n_src_gui_widgets_dashboard_stat_card_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_widgets_dashboard_stat_card_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_widgets_dashboard_stat_card_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_widgets_dashboard_stat_card_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_widgets_dashboard_stat_card_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_widgets_dashboard_stat_card_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_widgets_dashboard_stat_card_py --> n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"]
    n_src_gui_widgets_dashboard_stat_card_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_widgets_dashboard_stat_card_py --> n_src_gui_widgets_fitted_label_py["src/gui/widgets/fitted_label.py"]
    n_src_gui_widgets_dashboard_stat_card_py --> n_src_gui_widgets_privacy_dot_py["src/gui/widgets/privacy_dot.py"]
```

### src/gui/widgets/eliding_label.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_gui_widgets_eliding_label_py["src/gui/widgets/eliding_label.py"]
    n_src_gui_widgets_fitted_label_py["src/gui/widgets/fitted_label.py"] --> n_src_gui_widgets_eliding_label_py
```

### src/gui/widgets/exchange_tab.py

Imported by 3. Imports 17.

```mermaid
flowchart LR
    n_src_gui_widgets_exchange_tab_py["src/gui/widgets/exchange_tab.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_widgets_exchange_tab_py
    n_src_gui_paper_paper_exchange_tab_py["src/gui/paper/paper_exchange_tab.py"] --> n_src_gui_widgets_exchange_tab_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_widgets_exchange_tab_py
    n_src_gui_widgets_exchange_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_widgets_exchange_tab_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_widgets_exchange_tab_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_widgets_exchange_tab_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_widgets_exchange_tab_py --> n_src_exchange_api_load_monitor_py["src/exchange/api_load_monitor.py"]
    n_src_gui_widgets_exchange_tab_py --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_gui_widgets_exchange_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_widgets_exchange_tab_py --> n_src_gui_crypto_news_ticker_py["src/gui/crypto_news_ticker.py"]
    n_src_gui_widgets_exchange_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_widgets_exchange_tab_py --> n_src_gui_main_tab_book_py["src/gui/main_tab_book.py"]
    n_src_gui_widgets_exchange_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_widgets_exchange_tab_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_widgets_exchange_tab_py --> n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"]
    n_src_gui_widgets_exchange_tab_py --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_src_gui_widgets_exchange_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_widgets_exchange_tab_py --> n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"]
    n_src_gui_widgets_exchange_tab_py --> n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"]
```

### src/gui/widgets/extractor_bot_table.py

Imported by 5. Imports 11.

```mermaid
flowchart LR
    n_src_gui_widgets_extractor_bot_table_py["src/gui/widgets/extractor_bot_table.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_widgets_extractor_bot_table_py
    n_src_gui_paper_paper_extractor_bot_table_py["src/gui/paper/paper_extractor_bot_table.py"] --> n_src_gui_widgets_extractor_bot_table_py
    n_src_gui_simulator_sim_extractor_bot_table_py["src/gui/simulator/sim_extractor_bot_table.py"] --> n_src_gui_widgets_extractor_bot_table_py
    n_src_gui_widgets_bot_selection_py["src/gui/widgets/bot_selection.py"] --> n_src_gui_widgets_extractor_bot_table_py
    n_src_gui_widgets_exchange_tab_py["src/gui/widgets/exchange_tab.py"] --> n_src_gui_widgets_extractor_bot_table_py
    n_src_gui_widgets_extractor_bot_table_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_widgets_extractor_bot_table_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_widgets_extractor_bot_table_py --> n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"]
    n_src_gui_widgets_extractor_bot_table_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_widgets_extractor_bot_table_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_widgets_extractor_bot_table_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_widgets_extractor_bot_table_py --> n_src_gui_main_tabs_extractor_bot_table_surface_py["src/gui/main_tabs/extractor_bot_table_surface.py"]
    n_src_gui_widgets_extractor_bot_table_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_widgets_extractor_bot_table_py --> n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"]
    n_src_gui_widgets_extractor_bot_table_py --> n_src_gui_widgets_bot_selection_py["src/gui/widgets/bot_selection.py"]
    n_src_gui_widgets_extractor_bot_table_py --> n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"]
```

### src/gui/widgets/fitted_label.py

Imported by 1. Imports 1.

```mermaid
flowchart LR
    n_src_gui_widgets_fitted_label_py["src/gui/widgets/fitted_label.py"]
    n_src_gui_widgets_dashboard_stat_card_py["src/gui/widgets/dashboard_stat_card.py"] --> n_src_gui_widgets_fitted_label_py
    n_src_gui_widgets_fitted_label_py --> n_src_gui_widgets_eliding_label_py["src/gui/widgets/eliding_label.py"]
```

### src/gui/widgets/header_parts.py

Imported by 3. Imports 2.

```mermaid
flowchart LR
    n_src_gui_widgets_header_parts_py["src/gui/widgets/header_parts.py"]
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_gui_widgets_header_parts_py
    n_src_gui_simulator_sim_indicator_panel_py["src/gui/simulator/sim_indicator_panel.py"] --> n_src_gui_widgets_header_parts_py
    n_src_gui_widgets_zone_timing_row_py["src/gui/widgets/zone_timing_row.py"] --> n_src_gui_widgets_header_parts_py
    n_src_gui_widgets_header_parts_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_widgets_header_parts_py --> n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
```

### src/gui/widgets/notification_spool.py

Imported by 1. Imports 3.

```mermaid
flowchart LR
    n_src_gui_widgets_notification_spool_py["src/gui/widgets/notification_spool.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_widgets_notification_spool_py
    n_src_gui_widgets_notification_spool_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_widgets_notification_spool_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_widgets_notification_spool_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
```

### src/gui/widgets/placeholder_exchange.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_gui_widgets_placeholder_exchange_py["src/gui/widgets/placeholder_exchange.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_widgets_placeholder_exchange_py
```

### src/gui/widgets/privacy_dot.py

Imported by 4. Imports 8.

```mermaid
flowchart LR
    n_src_gui_widgets_privacy_dot_py["src/gui/widgets/privacy_dot.py"]
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_gui_widgets_privacy_dot_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_widgets_privacy_dot_py
    n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"] --> n_src_gui_widgets_privacy_dot_py
    n_src_gui_widgets_dashboard_stat_card_py["src/gui/widgets/dashboard_stat_card.py"] --> n_src_gui_widgets_privacy_dot_py
    n_src_gui_widgets_privacy_dot_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_widgets_privacy_dot_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_widgets_privacy_dot_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_widgets_privacy_dot_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_widgets_privacy_dot_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_widgets_privacy_dot_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_widgets_privacy_dot_py --> n_src_gui_main_tabs_privacy_dot_surface_py["src/gui/main_tabs/privacy_dot_surface.py"]
    n_src_gui_widgets_privacy_dot_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/widgets/pulse_manager.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_gui_widgets_pulse_manager_py["src/gui/widgets/pulse_manager.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_widgets_pulse_manager_py
```

### src/gui/widgets/spendable_profits.py

Imported by 3. Imports 5.

```mermaid
flowchart LR
    n_src_gui_widgets_spendable_profits_py["src/gui/widgets/spendable_profits.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_widgets_spendable_profits_py
    n_src_gui_react_spendable_profits_py["src/gui/react_spendable_profits.py"] --> n_src_gui_widgets_spendable_profits_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_widgets_spendable_profits_py
    n_src_gui_widgets_spendable_profits_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_widgets_spendable_profits_py --> n_src_gui_main_tabs_header_strip_surface_py["src/gui/main_tabs/header_strip_surface.py"]
    n_src_gui_widgets_spendable_profits_py --> n_src_gui_main_tabs_spendable_profits_surface_py["src/gui/main_tabs/spendable_profits_surface.py"]
    n_src_gui_widgets_spendable_profits_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_widgets_spendable_profits_py --> n_src_gui_widgets_dashboard_stat_card_py["src/gui/widgets/dashboard_stat_card.py"]
```

### src/gui/widgets/status_log.py

Imported by 3. Imports 5.

```mermaid
flowchart LR
    n_src_gui_widgets_status_log_py["src/gui/widgets/status_log.py"]
    n_src_gui_main_tabs_trading_tab_py["src/gui/main_tabs/trading_tab.py"] --> n_src_gui_widgets_status_log_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_widgets_status_log_py
    n_src_gui_paper_paper_status_log_py["src/gui/paper/paper_status_log.py"] --> n_src_gui_widgets_status_log_py
    n_src_gui_widgets_status_log_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_widgets_status_log_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_widgets_status_log_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_widgets_status_log_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_widgets_status_log_py --> n_src_gui_main_tabs_status_log_surface_py["src/gui/main_tabs/status_log_surface.py"]
```

### src/gui/widgets/trade_charts_tab.py

Imported by 3. Imports 16.

```mermaid
flowchart LR
    n_src_gui_widgets_trade_charts_tab_py["src/gui/widgets/trade_charts_tab.py"]
    n_src_gui_main_tabs_charts_tab_py["src/gui/main_tabs/charts_tab.py"] --> n_src_gui_widgets_trade_charts_tab_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_widgets_trade_charts_tab_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_widgets_trade_charts_tab_py
    n_src_gui_widgets_trade_charts_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_widgets_trade_charts_tab_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_widgets_trade_charts_tab_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_widgets_trade_charts_tab_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_widgets_trade_charts_tab_py --> n_src_exchange_chart_data_py["src/exchange/chart_data.py"]
    n_src_gui_widgets_trade_charts_tab_py --> n_src_exchange_history_helpers_py["src/exchange/history_helpers.py"]
    n_src_gui_widgets_trade_charts_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_widgets_trade_charts_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_widgets_trade_charts_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_widgets_trade_charts_tab_py --> n_src_gui_main_tabs_native_chart_surface_py["src/gui/main_tabs/native_chart_surface.py"]
    n_src_gui_widgets_trade_charts_tab_py --> n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"]
    n_src_gui_widgets_trade_charts_tab_py --> n_src_gui_native_chart_py["src/gui/native_chart.py"]
    n_src_gui_widgets_trade_charts_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_widgets_trade_charts_tab_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_widgets_trade_charts_tab_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_gui_widgets_trade_charts_tab_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
```

### src/gui/widgets/zone_timing_row.py

Imported by 2. Imports 5.

```mermaid
flowchart LR
    n_src_gui_widgets_zone_timing_row_py["src/gui/widgets/zone_timing_row.py"]
    n_src_gui_indicator_panel_py["src/gui/indicator_panel.py"] --> n_src_gui_widgets_zone_timing_row_py
    n_src_gui_simulator_sim_indicator_panel_py["src/gui/simulator/sim_indicator_panel.py"] --> n_src_gui_widgets_zone_timing_row_py
    n_src_gui_widgets_zone_timing_row_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_widgets_zone_timing_row_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_widgets_zone_timing_row_py --> n_src_gui_bar_gradient_py["src/gui/bar_gradient.py"]
    n_src_gui_widgets_zone_timing_row_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_widgets_zone_timing_row_py --> n_src_gui_widgets_header_parts_py["src/gui/widgets/header_parts.py"]
```
