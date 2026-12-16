# Structure Map of src/gui/paper

Reference. One chart for each of the 33 Python modules in `src/gui/paper/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/gui/paper/__init__.py

Imported by 11. Imports 0.

```mermaid
flowchart LR
    n_src_gui_paper___init___py["src/gui/paper/__init__.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_paper___init___py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_paper___init___py
    n_src_gui_main_tabs_paper_trader_tab_py["src/gui/main_tabs/paper_trader_tab.py"] --> n_src_gui_paper___init___py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_paper___init___py
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_gui_paper___init___py
    n_src_gui_paper_paper_market_inspector_tab_py["src/gui/paper/paper_market_inspector_tab.py"] --> n_src_gui_paper___init___py
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] --> n_src_gui_paper___init___py
    n_src_gui_paper_paper_react_bot_wizard_py["src/gui/paper/paper_react_bot_wizard.py"] --> n_src_gui_paper___init___py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_paper___init___py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_paper___init___py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_paper___init___py
```

### src/gui/paper/paper_bot_detail.py

Imported by 4. Imports 21.

```mermaid
flowchart LR
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_gui_paper_paper_bot_detail_py
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] --> n_src_gui_paper_paper_bot_detail_py
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"] --> n_src_gui_paper_paper_bot_detail_py
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_paper_paper_bot_detail_py
    n_src_gui_paper_paper_bot_detail_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_core_fmt_py["src/core/fmt.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_gui_main_tabs_bot_live_settings_surface_py["src/gui/main_tabs/bot_live_settings_surface.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_gui_main_tabs_live_status_tab_surface_py["src/gui/main_tabs/live_status_tab_surface.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_gui_paper___init___py["src/gui/paper/__init__.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_gui_paper_paper_bot_live_settings_surface_py["src/gui/paper/paper_bot_live_settings_surface.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_gui_paper_paper_bot_swarm_tab_py["src/gui/paper/paper_bot_swarm_tab.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_gui_paper_paper_market_inspector_tab_py["src/gui/paper/paper_market_inspector_tab.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_gui_paper_paper_phantom_bots_tab_py["src/gui/paper/paper_phantom_bots_tab.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_gui_paper_paper_positions_held_tab_py["src/gui/paper/paper_positions_held_tab.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_gui_paper_paper_settings_tab_py["src/gui/paper/paper_settings_tab.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_paper___init___py["src/paper/__init__.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_paper_fleet_source_py["src/paper/fleet_source.py"]
    n_src_gui_paper_paper_bot_detail_py --> n_src_paper_paper_bot_view_py["src/paper/paper_bot_view.py"]
```

### src/gui/paper/paper_bot_live_settings_surface.py

Imported by 2. Imports 2.

```mermaid
flowchart LR
    n_src_gui_paper_paper_bot_live_settings_surface_py["src/gui/paper/paper_bot_live_settings_surface.py"]
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_gui_paper_paper_bot_live_settings_surface_py
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] --> n_src_gui_paper_paper_bot_live_settings_surface_py
    n_src_gui_paper_paper_bot_live_settings_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_bot_live_settings_surface_py --> n_src_gui_main_tabs_bot_live_settings_surface_py["src/gui/main_tabs/bot_live_settings_surface.py"]
```

### src/gui/paper/paper_bot_status_table.py

Imported by 1. Imports 5.

```mermaid
flowchart LR
    n_src_gui_paper_paper_bot_status_table_py["src/gui/paper/paper_bot_status_table.py"]
    n_src_gui_paper_paper_exchange_tab_py["src/gui/paper/paper_exchange_tab.py"] --> n_src_gui_paper_paper_bot_status_table_py
    n_src_gui_paper_paper_bot_status_table_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_bot_status_table_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_paper_paper_bot_status_table_py --> n_src_gui_paper_paper_bot_status_table_surface_py["src/gui/paper/paper_bot_status_table_surface.py"]
    n_src_gui_paper_paper_bot_status_table_py --> n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"]
    n_src_gui_paper_paper_bot_status_table_py --> n_src_gui_widgets_bot_status_table_py["src/gui/widgets/bot_status_table.py"]
```

### src/gui/paper/paper_bot_status_table_surface.py

Imported by 6. Imports 5.

```mermaid
flowchart LR
    n_src_gui_paper_paper_bot_status_table_surface_py["src/gui/paper/paper_bot_status_table_surface.py"]
    n_src_gui_paper_paper_bot_status_table_py["src/gui/paper/paper_bot_status_table.py"] --> n_src_gui_paper_paper_bot_status_table_surface_py
    n_src_gui_paper_paper_live_settings_tab_surface_py["src/gui/paper/paper_live_settings_tab_surface.py"] --> n_src_gui_paper_paper_bot_status_table_surface_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_paper_paper_bot_status_table_surface_py
    n_src_gui_paper_paper_settings_tab_py["src/gui/paper/paper_settings_tab.py"] --> n_src_gui_paper_paper_bot_status_table_surface_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_paper_paper_bot_status_table_surface_py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_gui_paper_paper_bot_status_table_surface_py
    n_src_gui_paper_paper_bot_status_table_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_paper_paper_bot_status_table_surface_py --> n_src_exchange_currency_rate_monitor_py["src/exchange/currency_rate_monitor.py"]
    n_src_gui_paper_paper_bot_status_table_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_bot_status_table_surface_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_paper_paper_bot_status_table_surface_py --> n_src_gui_main_tabs_table_cells_surface_py["src/gui/main_tabs/table_cells_surface.py"]
```

### src/gui/paper/paper_bot_swarm_tab.py

Imported by 1. Imports 10.

```mermaid
flowchart LR
    n_src_gui_paper_paper_bot_swarm_tab_py["src/gui/paper/paper_bot_swarm_tab.py"]
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_gui_paper_paper_bot_swarm_tab_py
    n_src_gui_paper_paper_bot_swarm_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_paper_paper_bot_swarm_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_paper_paper_bot_swarm_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_paper_paper_bot_swarm_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_bot_swarm_tab_py --> n_src_gui_main_tabs_bot_swarm_tab_surface_py["src/gui/main_tabs/bot_swarm_tab_surface.py"]
    n_src_gui_paper_paper_bot_swarm_tab_py --> n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"]
    n_src_gui_paper_paper_bot_swarm_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_paper_paper_bot_swarm_tab_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_paper_paper_bot_swarm_tab_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_paper_paper_bot_swarm_tab_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
```

### src/gui/paper/paper_bot_swarm_tab_surface.py

Imported by 0. Imports 2.

```mermaid
flowchart LR
    n_src_gui_paper_paper_bot_swarm_tab_surface_py["src/gui/paper/paper_bot_swarm_tab_surface.py"]
    n_src_gui_paper_paper_bot_swarm_tab_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_bot_swarm_tab_surface_py --> n_src_gui_main_tabs_bot_swarm_tab_surface_py["src/gui/main_tabs/bot_swarm_tab_surface.py"]
```

### src/gui/paper/paper_bot_wizard.py

Imported by 1. Imports 21.

```mermaid
flowchart LR
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_paper_paper_bot_wizard_py
    n_src_gui_paper_paper_bot_wizard_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_exchange_crypto_assets_py["src/exchange/crypto_assets.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_gui_boost_box_py["src/gui/boost_box.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_gui_paper_paper_bot_wizard_surface_py["src/gui/paper/paper_bot_wizard_surface.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_gui_qt_safe_events_py["src/gui/qt_safe_events.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_gui_read_timeframe_combo_py["src/gui/read_timeframe_combo.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_paper_paper_bot_wizard_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
```

### src/gui/paper/paper_bot_wizard_surface.py

Imported by 4. Imports 13.

```mermaid
flowchart LR
    n_src_gui_paper_paper_bot_wizard_surface_py["src/gui/paper/paper_bot_wizard_surface.py"]
    n_src_gui_paper_paper_bot_wizard_py["src/gui/paper/paper_bot_wizard.py"] --> n_src_gui_paper_paper_bot_wizard_surface_py
    n_src_gui_paper_paper_react_bot_wizard_py["src/gui/paper/paper_react_bot_wizard.py"] --> n_src_gui_paper_paper_bot_wizard_surface_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_paper_paper_bot_wizard_surface_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_paper_paper_bot_wizard_surface_py
    n_src_gui_paper_paper_bot_wizard_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_paper_paper_bot_wizard_surface_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_gui_paper_paper_bot_wizard_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_paper_paper_bot_wizard_surface_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_gui_paper_paper_bot_wizard_surface_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_gui_paper_paper_bot_wizard_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_bot_wizard_surface_py --> n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"]
    n_src_gui_paper_paper_bot_wizard_surface_py --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_src_gui_paper_paper_bot_wizard_surface_py --> n_src_paper___init___py["src/paper/__init__.py"]
    n_src_gui_paper_paper_bot_wizard_surface_py --> n_src_paper_fleet_source_py["src/paper/fleet_source.py"]
    n_src_gui_paper_paper_bot_wizard_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_paper_paper_bot_wizard_surface_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_paper_paper_bot_wizard_surface_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
```

### src/gui/paper/paper_exchange_choice.py

Imported by 2. Imports 1.

```mermaid
flowchart LR
    n_src_gui_paper_paper_exchange_choice_py["src/gui/paper/paper_exchange_choice.py"]
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_paper_paper_exchange_choice_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_paper_paper_exchange_choice_py
    n_src_gui_paper_paper_exchange_choice_py --> n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"]
```

### src/gui/paper/paper_exchange_tab.py

Imported by 1. Imports 10.

```mermaid
flowchart LR
    n_src_gui_paper_paper_exchange_tab_py["src/gui/paper/paper_exchange_tab.py"]
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_paper_paper_exchange_tab_py
    n_src_gui_paper_paper_exchange_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_paper_paper_exchange_tab_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_paper_paper_exchange_tab_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_paper_paper_exchange_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_paper_paper_exchange_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_paper_paper_exchange_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_exchange_tab_py --> n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"]
    n_src_gui_paper_paper_exchange_tab_py --> n_src_gui_paper_paper_bot_status_table_py["src/gui/paper/paper_bot_status_table.py"]
    n_src_gui_paper_paper_exchange_tab_py --> n_src_gui_paper_paper_extractor_bot_table_py["src/gui/paper/paper_extractor_bot_table.py"]
    n_src_gui_paper_paper_exchange_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/paper/paper_exchange_tab_surface.py

Imported by 1. Imports 2.

```mermaid
flowchart LR
    n_src_gui_paper_paper_exchange_tab_surface_py["src/gui/paper/paper_exchange_tab_surface.py"]
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_paper_paper_exchange_tab_surface_py
    n_src_gui_paper_paper_exchange_tab_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_exchange_tab_surface_py --> n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"]
```

### src/gui/paper/paper_extractor_bot_table.py

Imported by 1. Imports 10.

```mermaid
flowchart LR
    n_src_gui_paper_paper_extractor_bot_table_py["src/gui/paper/paper_extractor_bot_table.py"]
    n_src_gui_paper_paper_exchange_tab_py["src/gui/paper/paper_exchange_tab.py"] --> n_src_gui_paper_paper_extractor_bot_table_py
    n_src_gui_paper_paper_extractor_bot_table_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_paper_paper_extractor_bot_table_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_paper_paper_extractor_bot_table_py --> n_src_gui_bot_wizard_py["src/gui/bot_wizard.py"]
    n_src_gui_paper_paper_extractor_bot_table_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_paper_paper_extractor_bot_table_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_extractor_bot_table_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_paper_paper_extractor_bot_table_py --> n_src_gui_main_tabs_extractor_bot_table_surface_py["src/gui/main_tabs/extractor_bot_table_surface.py"]
    n_src_gui_paper_paper_extractor_bot_table_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_paper_paper_extractor_bot_table_py --> n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"]
    n_src_gui_paper_paper_extractor_bot_table_py --> n_src_gui_widgets_bot_selection_py["src/gui/widgets/bot_selection.py"]
```

### src/gui/paper/paper_fold_tranches_tab.py

Imported by 1. Imports 22.

```mermaid
flowchart LR
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"]
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_gui_paper_paper_fold_tranches_tab_py
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_gui_live_settings___init___py["src/gui/live_settings/__init__.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_gui_main_tabs_fold_tokens_surface_py["src/gui/main_tabs/fold_tokens_surface.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_paper___init___py["src/paper/__init__.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_paper_fleet_source_py["src/paper/fleet_source.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_gui_paper_paper_fold_tranches_tab_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/gui/paper/paper_fold_tranches_tab_surface.py

Imported by 0. Imports 2.

```mermaid
flowchart LR
    n_src_gui_paper_paper_fold_tranches_tab_surface_py["src/gui/paper/paper_fold_tranches_tab_surface.py"]
    n_src_gui_paper_paper_fold_tranches_tab_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_fold_tranches_tab_surface_py --> n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"]
```

### src/gui/paper/paper_indicator_panel.py

Imported by 2. Imports 15.

```mermaid
flowchart LR
    n_src_gui_paper_paper_indicator_panel_py["src/gui/paper/paper_indicator_panel.py"]
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_paper_paper_indicator_panel_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_paper_paper_indicator_panel_py
    n_src_gui_paper_paper_indicator_panel_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_paper_paper_indicator_panel_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_paper_paper_indicator_panel_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
    n_src_gui_paper_paper_indicator_panel_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_paper_paper_indicator_panel_py --> n_src_gui_bar_gradient_py["src/gui/bar_gradient.py"]
    n_src_gui_paper_paper_indicator_panel_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_paper_paper_indicator_panel_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_indicator_panel_py --> n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
    n_src_gui_paper_paper_indicator_panel_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_paper_paper_indicator_panel_py --> n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"]
    n_src_gui_paper_paper_indicator_panel_py --> n_src_gui_widgets_conf_cell_bar_py["src/gui/widgets/conf_cell_bar.py"]
    n_src_gui_paper_paper_indicator_panel_py --> n_src_gui_widgets_header_parts_py["src/gui/widgets/header_parts.py"]
    n_src_gui_paper_paper_indicator_panel_py --> n_src_gui_widgets_zone_timing_row_py["src/gui/widgets/zone_timing_row.py"]
    n_src_gui_paper_paper_indicator_panel_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_paper_paper_indicator_panel_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/gui/paper/paper_live_settings_tab_surface.py

Imported by 0. Imports 3.

```mermaid
flowchart LR
    n_src_gui_paper_paper_live_settings_tab_surface_py["src/gui/paper/paper_live_settings_tab_surface.py"]
    n_src_gui_paper_paper_live_settings_tab_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_live_settings_tab_surface_py --> n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"]
    n_src_gui_paper_paper_live_settings_tab_surface_py --> n_src_gui_paper_paper_bot_status_table_surface_py["src/gui/paper/paper_bot_status_table_surface.py"]
```

### src/gui/paper/paper_live_status_tab_surface.py

Imported by 0. Imports 2.

```mermaid
flowchart LR
    n_src_gui_paper_paper_live_status_tab_surface_py["src/gui/paper/paper_live_status_tab_surface.py"]
    n_src_gui_paper_paper_live_status_tab_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_live_status_tab_surface_py --> n_src_gui_main_tabs_live_status_tab_surface_py["src/gui/main_tabs/live_status_tab_surface.py"]
```

### src/gui/paper/paper_market_inspector_tab.py

Imported by 1. Imports 7.

```mermaid
flowchart LR
    n_src_gui_paper_paper_market_inspector_tab_py["src/gui/paper/paper_market_inspector_tab.py"]
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_gui_paper_paper_market_inspector_tab_py
    n_src_gui_paper_paper_market_inspector_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_paper_paper_market_inspector_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_paper_paper_market_inspector_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_paper_paper_market_inspector_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_market_inspector_tab_py --> n_src_gui_main_tabs_market_inspector_tab_surface_py["src/gui/main_tabs/market_inspector_tab_surface.py"]
    n_src_gui_paper_paper_market_inspector_tab_py --> n_src_gui_paper___init___py["src/gui/paper/__init__.py"]
    n_src_gui_paper_paper_market_inspector_tab_py --> n_src_gui_paper_paper_market_inspector_tab_surface_py["src/gui/paper/paper_market_inspector_tab_surface.py"]
```

### src/gui/paper/paper_market_inspector_tab_surface.py

Imported by 1. Imports 2.

```mermaid
flowchart LR
    n_src_gui_paper_paper_market_inspector_tab_surface_py["src/gui/paper/paper_market_inspector_tab_surface.py"]
    n_src_gui_paper_paper_market_inspector_tab_py["src/gui/paper/paper_market_inspector_tab.py"] --> n_src_gui_paper_paper_market_inspector_tab_surface_py
    n_src_gui_paper_paper_market_inspector_tab_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_market_inspector_tab_surface_py --> n_src_gui_main_tabs_market_inspector_tab_surface_py["src/gui/main_tabs/market_inspector_tab_surface.py"]
```

### src/gui/paper/paper_phantom_bots_tab.py

Imported by 1. Imports 9.

```mermaid
flowchart LR
    n_src_gui_paper_paper_phantom_bots_tab_py["src/gui/paper/paper_phantom_bots_tab.py"]
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_gui_paper_paper_phantom_bots_tab_py
    n_src_gui_paper_paper_phantom_bots_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_paper_paper_phantom_bots_tab_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_paper_paper_phantom_bots_tab_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_gui_paper_paper_phantom_bots_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_paper_paper_phantom_bots_tab_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_paper_paper_phantom_bots_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_paper_paper_phantom_bots_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_phantom_bots_tab_py --> n_src_gui_main_tabs_phantom_bots_tab_surface_py["src/gui/main_tabs/phantom_bots_tab_surface.py"]
    n_src_gui_paper_paper_phantom_bots_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/paper/paper_phantom_bots_tab_surface.py

Imported by 0. Imports 2.

```mermaid
flowchart LR
    n_src_gui_paper_paper_phantom_bots_tab_surface_py["src/gui/paper/paper_phantom_bots_tab_surface.py"]
    n_src_gui_paper_paper_phantom_bots_tab_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_phantom_bots_tab_surface_py --> n_src_gui_main_tabs_phantom_bots_tab_surface_py["src/gui/main_tabs/phantom_bots_tab_surface.py"]
```

### src/gui/paper/paper_positions_held_surface.py

Imported by 1. Imports 2.

```mermaid
flowchart LR
    n_src_gui_paper_paper_positions_held_surface_py["src/gui/paper/paper_positions_held_surface.py"]
    n_src_gui_paper_paper_positions_held_tab_py["src/gui/paper/paper_positions_held_tab.py"] --> n_src_gui_paper_paper_positions_held_surface_py
    n_src_gui_paper_paper_positions_held_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_positions_held_surface_py --> n_src_gui_main_tabs_positions_held_surface_py["src/gui/main_tabs/positions_held_surface.py"]
```

### src/gui/paper/paper_positions_held_tab.py

Imported by 1. Imports 10.

```mermaid
flowchart LR
    n_src_gui_paper_paper_positions_held_tab_py["src/gui/paper/paper_positions_held_tab.py"]
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_gui_paper_paper_positions_held_tab_py
    n_src_gui_paper_paper_positions_held_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_paper_paper_positions_held_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_paper_paper_positions_held_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_paper_paper_positions_held_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_positions_held_tab_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_paper_paper_positions_held_tab_py --> n_src_gui_main_tabs_positions_held_surface_py["src/gui/main_tabs/positions_held_surface.py"]
    n_src_gui_paper_paper_positions_held_tab_py --> n_src_gui_paper_paper_positions_held_surface_py["src/gui/paper/paper_positions_held_surface.py"]
    n_src_gui_paper_paper_positions_held_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_paper_paper_positions_held_tab_py --> n_src_paper___init___py["src/paper/__init__.py"]
    n_src_gui_paper_paper_positions_held_tab_py --> n_src_paper_fleet_source_py["src/paper/fleet_source.py"]
```

### src/gui/paper/paper_react_bot_detail.py

Imported by 1. Imports 11.

```mermaid
flowchart LR
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_paper_paper_react_bot_detail_py
    n_src_gui_paper_paper_react_bot_detail_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_paper_paper_react_bot_detail_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_paper_paper_react_bot_detail_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_react_bot_detail_py --> n_src_gui_main_tabs_bot_live_settings_surface_py["src/gui/main_tabs/bot_live_settings_surface.py"]
    n_src_gui_paper_paper_react_bot_detail_py --> n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"]
    n_src_gui_paper_paper_react_bot_detail_py --> n_src_gui_paper___init___py["src/gui/paper/__init__.py"]
    n_src_gui_paper_paper_react_bot_detail_py --> n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"]
    n_src_gui_paper_paper_react_bot_detail_py --> n_src_gui_paper_paper_bot_live_settings_surface_py["src/gui/paper/paper_bot_live_settings_surface.py"]
    n_src_gui_paper_paper_react_bot_detail_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
    n_src_gui_paper_paper_react_bot_detail_py --> n_src_paper___init___py["src/paper/__init__.py"]
    n_src_gui_paper_paper_react_bot_detail_py --> n_src_paper_fleet_source_py["src/paper/fleet_source.py"]
```

### src/gui/paper/paper_react_bot_wizard.py

Imported by 1. Imports 7.

```mermaid
flowchart LR
    n_src_gui_paper_paper_react_bot_wizard_py["src/gui/paper/paper_react_bot_wizard.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_paper_paper_react_bot_wizard_py
    n_src_gui_paper_paper_react_bot_wizard_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_paper_paper_react_bot_wizard_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_paper_paper_react_bot_wizard_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_react_bot_wizard_py --> n_src_gui_main_tabs_bot_wizard_surface_py["src/gui/main_tabs/bot_wizard_surface.py"]
    n_src_gui_paper_paper_react_bot_wizard_py --> n_src_gui_paper___init___py["src/gui/paper/__init__.py"]
    n_src_gui_paper_paper_react_bot_wizard_py --> n_src_gui_paper_paper_bot_wizard_surface_py["src/gui/paper/paper_bot_wizard_surface.py"]
    n_src_gui_paper_paper_react_bot_wizard_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
```

### src/gui/paper/paper_react_trading_tab.py

Imported by 1. Imports 39.

```mermaid
flowchart LR
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_paper_paper_react_trading_tab_py
    n_src_gui_paper_paper_react_trading_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_core_sound_engine_py["src/core/sound_engine.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_exchange_currency_rate_monitor_py["src/exchange/currency_rate_monitor.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_main_tabs_class_filter_surface_py["src/gui/main_tabs/class_filter_surface.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_main_tabs_design_system_surface_py["src/gui/main_tabs/design_system_surface.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_main_tabs_extractor_bot_table_surface_py["src/gui/main_tabs/extractor_bot_table_surface.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_main_tabs_indicator_panel_surface_py["src/gui/main_tabs/indicator_panel_surface.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_main_tabs_status_log_surface_py["src/gui/main_tabs/status_log_surface.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_paper___init___py["src/gui/paper/__init__.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_paper_paper_bot_status_table_surface_py["src/gui/paper/paper_bot_status_table_surface.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_paper_paper_bot_wizard_surface_py["src/gui/paper/paper_bot_wizard_surface.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_paper_paper_exchange_choice_py["src/gui/paper/paper_exchange_choice.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_paper_paper_exchange_tab_surface_py["src/gui/paper/paper_exchange_tab_surface.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_paper_paper_indicator_panel_py["src/gui/paper/paper_indicator_panel.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_paper_paper_status_log_py["src/gui/paper/paper_status_log.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_react_main_window_py["src/gui/react_main_window.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_paper___init___py["src/paper/__init__.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_paper_fake_balance_py["src/paper/fake_balance.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_paper_fleet_source_py["src/paper/fleet_source.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_paper_paper_bot_manager_py["src/paper/paper_bot_manager.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_paper_paper_bot_view_py["src/paper/paper_bot_view.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_paper_paper_exchange_py["src/paper/paper_exchange.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_paper_paper_run_py["src/paper/paper_run.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"]
    n_src_gui_paper_paper_react_trading_tab_py --> n_src_trading_zone_phase_py["src/trading/zone_phase.py"]
```

### src/gui/paper/paper_settings_tab.py

Imported by 1. Imports 17.

```mermaid
flowchart LR
    n_src_gui_paper_paper_settings_tab_py["src/gui/paper/paper_settings_tab.py"]
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_gui_paper_paper_settings_tab_py
    n_src_gui_paper_paper_settings_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_paper_paper_settings_tab_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_paper_paper_settings_tab_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_gui_paper_paper_settings_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_paper_paper_settings_tab_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_paper_paper_settings_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_paper_paper_settings_tab_py --> n_src_gui_live_settings___init___py["src/gui/live_settings/__init__.py"]
    n_src_gui_paper_paper_settings_tab_py --> n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"]
    n_src_gui_paper_paper_settings_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_settings_tab_py --> n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"]
    n_src_gui_paper_paper_settings_tab_py --> n_src_gui_paper_paper_bot_status_table_surface_py["src/gui/paper/paper_bot_status_table_surface.py"]
    n_src_gui_paper_paper_settings_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_paper_paper_settings_tab_py --> n_src_paper___init___py["src/paper/__init__.py"]
    n_src_gui_paper_paper_settings_tab_py --> n_src_paper_fleet_source_py["src/paper/fleet_source.py"]
    n_src_gui_paper_paper_settings_tab_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_paper_paper_settings_tab_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_paper_paper_settings_tab_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
```

### src/gui/paper/paper_stack_tranches_tab.py

Imported by 1. Imports 16.

```mermaid
flowchart LR
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"]
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_gui_paper_paper_stack_tranches_tab_py
    n_src_gui_paper_paper_stack_tranches_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_paper_paper_stack_tranches_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_paper_paper_stack_tranches_tab_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_paper_paper_stack_tranches_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_paper_paper_stack_tranches_tab_py --> n_src_gui_live_settings___init___py["src/gui/live_settings/__init__.py"]
    n_src_gui_paper_paper_stack_tranches_tab_py --> n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"]
    n_src_gui_paper_paper_stack_tranches_tab_py --> n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"]
    n_src_gui_paper_paper_stack_tranches_tab_py --> n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"]
    n_src_gui_paper_paper_stack_tranches_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_stack_tranches_tab_py --> n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"]
    n_src_gui_paper_paper_stack_tranches_tab_py --> n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"]
    n_src_gui_paper_paper_stack_tranches_tab_py --> n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"]
    n_src_gui_paper_paper_stack_tranches_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_paper_paper_stack_tranches_tab_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_paper_paper_stack_tranches_tab_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_paper_paper_stack_tranches_tab_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
```

### src/gui/paper/paper_stack_tranches_tab_surface.py

Imported by 0. Imports 2.

```mermaid
flowchart LR
    n_src_gui_paper_paper_stack_tranches_tab_surface_py["src/gui/paper/paper_stack_tranches_tab_surface.py"]
    n_src_gui_paper_paper_stack_tranches_tab_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_stack_tranches_tab_surface_py --> n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"]
```

### src/gui/paper/paper_status_log.py

Imported by 2. Imports 2.

```mermaid
flowchart LR
    n_src_gui_paper_paper_status_log_py["src/gui/paper/paper_status_log.py"]
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_paper_paper_status_log_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_paper_paper_status_log_py
    n_src_gui_paper_paper_status_log_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_status_log_py --> n_src_gui_main_tabs_status_log_surface_py["src/gui/main_tabs/status_log_surface.py"]
```

### src/gui/paper/paper_trading_tab.py

Imported by 1. Imports 39.

```mermaid
flowchart LR
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"]
    n_src_gui_variant_surface_py["src/gui/variant_surface.py"] --> n_src_gui_paper_paper_trading_tab_py
    n_src_gui_paper_paper_trading_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_core_sound_engine_py["src/core/sound_engine.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_exchange_currency_rate_monitor_py["src/exchange/currency_rate_monitor.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_color_alpha_py["src/gui/color_alpha.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_main_tabs_class_filter_surface_py["src/gui/main_tabs/class_filter_surface.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_main_tabs_exchange_tab_surface_py["src/gui/main_tabs/exchange_tab_surface.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_main_tabs_header_strip_py["src/gui/main_tabs/header_strip.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_paper___init___py["src/gui/paper/__init__.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_paper_paper_bot_status_table_surface_py["src/gui/paper/paper_bot_status_table_surface.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_paper_paper_bot_wizard_surface_py["src/gui/paper/paper_bot_wizard_surface.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_paper_paper_exchange_choice_py["src/gui/paper/paper_exchange_choice.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_paper_paper_exchange_tab_py["src/gui/paper/paper_exchange_tab.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_paper_paper_indicator_panel_py["src/gui/paper/paper_indicator_panel.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_paper_paper_status_log_py["src/gui/paper/paper_status_log.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_variant_surface_py["src/gui/variant_surface.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_widgets___init___py["src/gui/widgets/__init__.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_gui_widgets_bot_selection_py["src/gui/widgets/bot_selection.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_paper___init___py["src/paper/__init__.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_paper_fake_balance_py["src/paper/fake_balance.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_paper_fleet_source_py["src/paper/fleet_source.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_paper_paper_bot_manager_py["src/paper/paper_bot_manager.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_paper_paper_bot_view_py["src/paper/paper_bot_view.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_paper_paper_exchange_py["src/paper/paper_exchange.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_paper_paper_run_py["src/paper/paper_run.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_trading_container_aggregation_py["src/trading/container/aggregation.py"]
    n_src_gui_paper_paper_trading_tab_py --> n_src_trading_zone_phase_py["src/trading/zone_phase.py"]
```

### src/gui/paper/paper_trading_tab_surface.py

Imported by 7. Imports 23.

```mermaid
flowchart LR
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"]
    n_src_core_desktop_bridge_py["src/core/desktop_bridge.py"] --> n_src_gui_paper_paper_trading_tab_surface_py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src_gui_paper_paper_trading_tab_surface_py
    n_src_gui_main_tabs_paper_trader_tab_py["src/gui/main_tabs/paper_trader_tab.py"] --> n_src_gui_paper_paper_trading_tab_surface_py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_gui_paper_paper_trading_tab_surface_py
    n_src_gui_paper_paper_exchange_choice_py["src/gui/paper/paper_exchange_choice.py"] --> n_src_gui_paper_paper_trading_tab_surface_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_gui_paper_paper_trading_tab_surface_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_gui_paper_paper_trading_tab_surface_py
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_exchange_currency_rate_monitor_py["src/exchange/currency_rate_monitor.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_gui_main_tabs_asset_class_surface_py["src/gui/main_tabs/asset_class_surface.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_gui_main_tabs_simulator_tab_surface_py["src/gui/main_tabs/simulator_tab_surface.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_gui_main_tabs_status_log_surface_py["src/gui/main_tabs/status_log_surface.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_gui_main_tabs_trade_charts_tab_surface_py["src/gui/main_tabs/trade_charts_tab_surface.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_gui_main_tabs_trading_tab_surface_py["src/gui/main_tabs/trading_tab_surface.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_gui_paper_paper_bot_status_table_surface_py["src/gui/paper/paper_bot_status_table_surface.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_paper___init___py["src/paper/__init__.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_paper_fleet_source_py["src/paper/fleet_source.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_paper_paper_run_py["src/paper/paper_run.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_gui_paper_paper_trading_tab_surface_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```
