# Structure Map of src/gui/live_settings

Reference. One chart for each of the 12 Python modules in `src/gui/live_settings/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/gui/live_settings/__init__.py

Imported by 9. Imports 0.

```mermaid
flowchart LR
    n_src_gui_live_settings___init___py["src/gui/live_settings/__init__.py"]
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_live_settings___init___py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_gui_live_settings___init___py
    n_src_gui_paper_paper_settings_tab_py["src/gui/paper/paper_settings_tab.py"] --> n_src_gui_live_settings___init___py
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"] --> n_src_gui_live_settings___init___py
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] --> n_src_gui_live_settings___init___py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_gui_live_settings___init___py
    n_src_gui_simulator_sim_settings_tab_py["src/gui/simulator/sim_settings_tab.py"] --> n_src_gui_live_settings___init___py
    n_src_gui_simulator_sim_stack_tranches_tab_py["src/gui/simulator/sim_stack_tranches_tab.py"] --> n_src_gui_live_settings___init___py
    n_src_gui_venue_tree_window_py["src/gui/venue_tree_window.py"] --> n_src_gui_live_settings___init___py
```

### src/gui/live_settings/bot_swarm_tab.py

Imported by 1. Imports 9.

```mermaid
flowchart LR
    n_src_gui_live_settings_bot_swarm_tab_py["src/gui/live_settings/bot_swarm_tab.py"]
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_live_settings_bot_swarm_tab_py
    n_src_gui_live_settings_bot_swarm_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_live_settings_bot_swarm_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_live_settings_bot_swarm_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_live_settings_bot_swarm_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_live_settings_bot_swarm_tab_py --> n_src_gui_main_tabs_bot_swarm_tab_surface_py["src/gui/main_tabs/bot_swarm_tab_surface.py"]
    n_src_gui_live_settings_bot_swarm_tab_py --> n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"]
    n_src_gui_live_settings_bot_swarm_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_live_settings_bot_swarm_tab_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_live_settings_bot_swarm_tab_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
```

### src/gui/live_settings/denom_rows.py

Imported by 2. Imports 3.

```mermaid
flowchart LR
    n_src_gui_live_settings_denom_rows_py["src/gui/live_settings/denom_rows.py"]
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_live_settings_denom_rows_py
    n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"] --> n_src_gui_live_settings_denom_rows_py
    n_src_gui_live_settings_denom_rows_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_live_settings_denom_rows_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_live_settings_denom_rows_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
```

### src/gui/live_settings/fold_chrome.py

Imported by 9. Imports 13.

```mermaid
flowchart LR
    n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"]
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_live_settings_fold_chrome_py
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_gui_live_settings_fold_chrome_py
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src_gui_live_settings_fold_chrome_py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_gui_live_settings_fold_chrome_py
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"] --> n_src_gui_live_settings_fold_chrome_py
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] --> n_src_gui_live_settings_fold_chrome_py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_gui_live_settings_fold_chrome_py
    n_src_gui_simulator_sim_stack_tranches_tab_py["src/gui/simulator/sim_stack_tranches_tab.py"] --> n_src_gui_live_settings_fold_chrome_py
    n_src_gui_venue_tree_window_py["src/gui/venue_tree_window.py"] --> n_src_gui_live_settings_fold_chrome_py
    n_src_gui_live_settings_fold_chrome_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_live_settings_fold_chrome_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_live_settings_fold_chrome_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_live_settings_fold_chrome_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_live_settings_fold_chrome_py --> n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"]
    n_src_gui_live_settings_fold_chrome_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_live_settings_fold_chrome_py --> n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"]
    n_src_gui_live_settings_fold_chrome_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_live_settings_fold_chrome_py --> n_src_gui_main_tabs_fold_chrome_surface_py["src/gui/main_tabs/fold_chrome_surface.py"]
    n_src_gui_live_settings_fold_chrome_py --> n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"]
    n_src_gui_live_settings_fold_chrome_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_live_settings_fold_chrome_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_live_settings_fold_chrome_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
```

### src/gui/live_settings/fold_tokens.py

Imported by 9. Imports 12.

```mermaid
flowchart LR
    n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"]
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_live_settings_fold_tokens_py
    n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"] --> n_src_gui_live_settings_fold_tokens_py
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"] --> n_src_gui_live_settings_fold_tokens_py
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"] --> n_src_gui_live_settings_fold_tokens_py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_gui_live_settings_fold_tokens_py
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"] --> n_src_gui_live_settings_fold_tokens_py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_gui_live_settings_fold_tokens_py
    n_src_gui_simulator_sim_stack_tranches_tab_py["src/gui/simulator/sim_stack_tranches_tab.py"] --> n_src_gui_live_settings_fold_tokens_py
    n_src_gui_venue_tree_window_py["src/gui/venue_tree_window.py"] --> n_src_gui_live_settings_fold_tokens_py
    n_src_gui_live_settings_fold_tokens_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_live_settings_fold_tokens_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_live_settings_fold_tokens_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_live_settings_fold_tokens_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_live_settings_fold_tokens_py --> n_src_gui_main_tabs_fold_tokens_surface_py["src/gui/main_tabs/fold_tokens_surface.py"]
    n_src_gui_live_settings_fold_tokens_py --> n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"]
    n_src_gui_live_settings_fold_tokens_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_live_settings_fold_tokens_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_live_settings_fold_tokens_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_gui_live_settings_fold_tokens_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_live_settings_fold_tokens_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_live_settings_fold_tokens_py --> n_src_trading_extractor_bot_py["src/trading/extractor_bot.py"]
```

### src/gui/live_settings/fold_tranches_tab.py

Imported by 3. Imports 17.

```mermaid
flowchart LR
    n_src_gui_live_settings_fold_tranches_tab_py["src/gui/live_settings/fold_tranches_tab.py"]
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_live_settings_fold_tranches_tab_py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_gui_live_settings_fold_tranches_tab_py
    n_src_gui_simulator_sim_fold_tranches_tab_py["src/gui/simulator/sim_fold_tranches_tab.py"] --> n_src_gui_live_settings_fold_tranches_tab_py
    n_src_gui_live_settings_fold_tranches_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_live_settings_fold_tranches_tab_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_live_settings_fold_tranches_tab_py --> n_src_core_signal_contract_py["src/core/signal_contract.py"]
    n_src_gui_live_settings_fold_tranches_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_live_settings_fold_tranches_tab_py --> n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"]
    n_src_gui_live_settings_fold_tranches_tab_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_live_settings_fold_tranches_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_live_settings_fold_tranches_tab_py --> n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"]
    n_src_gui_live_settings_fold_tranches_tab_py --> n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"]
    n_src_gui_live_settings_fold_tranches_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_live_settings_fold_tranches_tab_py --> n_src_gui_main_tabs_fold_tokens_surface_py["src/gui/main_tabs/fold_tokens_surface.py"]
    n_src_gui_live_settings_fold_tranches_tab_py --> n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"]
    n_src_gui_live_settings_fold_tranches_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_live_settings_fold_tranches_tab_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_live_settings_fold_tranches_tab_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_gui_live_settings_fold_tranches_tab_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_gui_live_settings_fold_tranches_tab_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/gui/live_settings/market_inspector_tab.py

Imported by 1. Imports 6.

```mermaid
flowchart LR
    n_src_gui_live_settings_market_inspector_tab_py["src/gui/live_settings/market_inspector_tab.py"]
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_live_settings_market_inspector_tab_py
    n_src_gui_live_settings_market_inspector_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_live_settings_market_inspector_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_live_settings_market_inspector_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_live_settings_market_inspector_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_live_settings_market_inspector_tab_py --> n_src_gui_main_tabs_market_inspector_tab_surface_py["src/gui/main_tabs/market_inspector_tab_surface.py"]
    n_src_gui_live_settings_market_inspector_tab_py --> n_src_gui_market_inspector_py["src/gui/market_inspector.py"]
```

### src/gui/live_settings/phantom_bots_tab.py

Imported by 1. Imports 9.

```mermaid
flowchart LR
    n_src_gui_live_settings_phantom_bots_tab_py["src/gui/live_settings/phantom_bots_tab.py"]
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_live_settings_phantom_bots_tab_py
    n_src_gui_live_settings_phantom_bots_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_live_settings_phantom_bots_tab_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_live_settings_phantom_bots_tab_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_gui_live_settings_phantom_bots_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_live_settings_phantom_bots_tab_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_live_settings_phantom_bots_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_live_settings_phantom_bots_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_live_settings_phantom_bots_tab_py --> n_src_gui_main_tabs_phantom_bots_tab_surface_py["src/gui/main_tabs/phantom_bots_tab_surface.py"]
    n_src_gui_live_settings_phantom_bots_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/live_settings/positions_held_tab.py

Imported by 1. Imports 7.

```mermaid
flowchart LR
    n_src_gui_live_settings_positions_held_tab_py["src/gui/live_settings/positions_held_tab.py"]
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_live_settings_positions_held_tab_py
    n_src_gui_live_settings_positions_held_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_live_settings_positions_held_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_live_settings_positions_held_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_live_settings_positions_held_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_live_settings_positions_held_tab_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_live_settings_positions_held_tab_py --> n_src_gui_main_tabs_positions_held_surface_py["src/gui/main_tabs/positions_held_surface.py"]
    n_src_gui_live_settings_positions_held_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```

### src/gui/live_settings/settings_tab.py

Imported by 3. Imports 19.

```mermaid
flowchart LR
    n_src_gui_live_settings_settings_tab_py["src/gui/live_settings/settings_tab.py"]
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_live_settings_settings_tab_py
    n_src_gui_paper_paper_settings_tab_py["src/gui/paper/paper_settings_tab.py"] --> n_src_gui_live_settings_settings_tab_py
    n_src_gui_simulator_sim_settings_tab_py["src/gui/simulator/sim_settings_tab.py"] --> n_src_gui_live_settings_settings_tab_py
    n_src_gui_live_settings_settings_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_exchange_currency_rate_monitor_py["src/exchange/currency_rate_monitor.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_exchange_market_pairs_scout_py["src/exchange/market_pairs_scout.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_gui_boost_box_py["src/gui/boost_box.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_gui_live_settings_denom_rows_py["src/gui/live_settings/denom_rows.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_gui_main_tabs_live_settings_tab_surface_py["src/gui/main_tabs/live_settings_tab_surface.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_gui_read_timeframe_combo_py["src/gui/read_timeframe_combo.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_trading_bot_variants_py["src/trading/bot_variants.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_live_settings_settings_tab_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
```

### src/gui/live_settings/stack_tranches_tab.py

Imported by 3. Imports 16.

```mermaid
flowchart LR
    n_src_gui_live_settings_stack_tranches_tab_py["src/gui/live_settings/stack_tranches_tab.py"]
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_live_settings_stack_tranches_tab_py
    n_src_gui_paper_paper_stack_tranches_tab_py["src/gui/paper/paper_stack_tranches_tab.py"] --> n_src_gui_live_settings_stack_tranches_tab_py
    n_src_gui_simulator_sim_stack_tranches_tab_py["src/gui/simulator/sim_stack_tranches_tab.py"] --> n_src_gui_live_settings_stack_tranches_tab_py
    n_src_gui_live_settings_stack_tranches_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_live_settings_stack_tranches_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_live_settings_stack_tranches_tab_py --> n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"]
    n_src_gui_live_settings_stack_tranches_tab_py --> n_src_gui_descriptions_py["src/gui/descriptions.py"]
    n_src_gui_live_settings_stack_tranches_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_live_settings_stack_tranches_tab_py --> n_src_gui_live_settings_fold_chrome_py["src/gui/live_settings/fold_chrome.py"]
    n_src_gui_live_settings_stack_tranches_tab_py --> n_src_gui_live_settings_fold_tokens_py["src/gui/live_settings/fold_tokens.py"]
    n_src_gui_live_settings_stack_tranches_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_live_settings_stack_tranches_tab_py --> n_src_gui_main_tabs_fold_tranches_tab_surface_py["src/gui/main_tabs/fold_tranches_tab_surface.py"]
    n_src_gui_live_settings_stack_tranches_tab_py --> n_src_gui_main_tabs_stack_tranches_tab_surface_py["src/gui/main_tabs/stack_tranches_tab_surface.py"]
    n_src_gui_live_settings_stack_tranches_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_live_settings_stack_tranches_tab_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_live_settings_stack_tranches_tab_py --> n_src_trading_bot_container_py["src/trading/bot_container.py"]
    n_src_gui_live_settings_stack_tranches_tab_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_gui_live_settings_stack_tranches_tab_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_gui_live_settings_stack_tranches_tab_py --> n_src_trading_stack_math_py["src/trading/stack_math.py"]
```

### src/gui/live_settings/status_tab.py

Imported by 1. Imports 10.

```mermaid
flowchart LR
    n_src_gui_live_settings_status_tab_py["src/gui/live_settings/status_tab.py"]
    n_src_gui_bot_live_settings_py["src/gui/bot_live_settings.py"] --> n_src_gui_live_settings_status_tab_py
    n_src_gui_live_settings_status_tab_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_live_settings_status_tab_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_live_settings_status_tab_py --> n_src_core_fmt_py["src/core/fmt.py"]
    n_src_gui_live_settings_status_tab_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_live_settings_status_tab_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_gui_live_settings_status_tab_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_live_settings_status_tab_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_live_settings_status_tab_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_live_settings_status_tab_py --> n_src_gui_main_tabs_live_status_tab_surface_py["src/gui/main_tabs/live_status_tab_surface.py"]
    n_src_gui_live_settings_status_tab_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
```
