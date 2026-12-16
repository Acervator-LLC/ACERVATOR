# Structure Map of the Scripts

Reference. One chart for each of the 95 scripts in `src/gui/web/`.
A script calls another through a name that the other puts on the page's global object.
No maintained call-graph tool reads such a call.
jelly 0.13.0, run over these scripts on 2026-11-30, read 0 of them.
madge and dependency-cruiser read only import lines.
Scripts here that hold an import line: 1.

This page comes from the name reading in `tools/butterfly_charts.py, in script_edges`.
It finds 286 global names that exactly one script defines.
It draws 225 arrows, each from a script to the script that defines a name it uses.
An arrow marked loads runs from a page, the shell's manifest or a Python module to a script it names.

A second reading on 2026-11-30 parsed each script with espree 11.2.0 and kept only names written as identifiers. It found the same 285 names and 190 of the 223 arrows. Each of the other 33 starts from a script that holds the name in a string and reads the global object through that string.
A call planted in a copy of `src/gui/web/system_status_tab.js`, reading `window.acervatorTokens`, which `src/gui/web/design_tokens.js` defines, drew one more arrow, between those two scripts. The arrow left when the call was removed.

### src/gui/web/alerts_tab.js

Loaded by 2. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_alerts_tab_js["src/gui/web/alerts_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_alerts_tab_js
    n_src_gui_react_alerts_tab_py["src/gui/react_alerts_tab.py"] -->|loads| n_src_gui_web_alerts_tab_js
    n_src_gui_web_alerts_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_alerts_tab_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/analytics_tab.js

Loaded by 1. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_analytics_tab_js["src/gui/web/analytics_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_analytics_tab_js
    n_src_gui_web_analytics_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_analytics_tab_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/api_tester_tab.js

Loaded by 1. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_api_tester_tab_js["src/gui/web/api_tester_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_api_tester_tab_js
    n_src_gui_web_api_tester_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_api_tester_tab_js --> n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"]
```

### src/gui/web/audio_suite.js

Loaded by 1. Used by 0. Uses 0.

```mermaid
flowchart LR
    n_src_gui_web_audio_suite_js["src/gui/web/audio_suite.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_audio_suite_js
```

### src/gui/web/bot_live_settings.js

Loaded by 4. Used by 0. Uses 8.

```mermaid
flowchart LR
    n_src_gui_web_bot_live_settings_js["src/gui/web/bot_live_settings.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_bot_live_settings_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_bot_live_settings_js
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] -->|loads| n_src_gui_web_bot_live_settings_js
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] -->|loads| n_src_gui_web_bot_live_settings_js
    n_src_gui_web_bot_live_settings_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_bot_live_settings_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_bot_live_settings_js --> n_src_gui_web_fold_chrome_js["src/gui/web/fold_chrome.js"]
    n_src_gui_web_bot_live_settings_js --> n_src_gui_web_fold_tranches_tab_js["src/gui/web/fold_tranches_tab.js"]
    n_src_gui_web_bot_live_settings_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_bot_live_settings_js --> n_src_gui_web_phantom_bots_tab_js["src/gui/web/phantom_bots_tab.js"]
    n_src_gui_web_bot_live_settings_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
    n_src_gui_web_bot_live_settings_js --> n_src_gui_web_stack_tranches_tab_js["src/gui/web/stack_tranches_tab.js"]
```

### src/gui/web/bot_node.js

Loaded by 3. Used by 1. Uses 1.

```mermaid
flowchart LR
    n_src_gui_web_bot_node_js["src/gui/web/bot_node.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_bot_node_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_bot_node_js
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] -->|loads| n_src_gui_web_bot_node_js
    n_src_gui_web_bot_visualizer_js["src/gui/web/bot_visualizer.js"] --> n_src_gui_web_bot_node_js
    n_src_gui_web_bot_node_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/bot_selection.js

Loaded by 1. Used by 0. Uses 1.

```mermaid
flowchart LR
    n_src_gui_web_bot_selection_js["src/gui/web/bot_selection.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_bot_selection_js
    n_src_gui_web_bot_selection_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
```

### src/gui/web/bot_status_table.js

Loaded by 4. Used by 1. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_bot_status_table_js["src/gui/web/bot_status_table.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_bot_status_table_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_bot_status_table_js
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] -->|loads| n_src_gui_web_bot_status_table_js
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] -->|loads| n_src_gui_web_bot_status_table_js
    n_src_gui_web_exchange_tab_js["src/gui/web/exchange_tab.js"] --> n_src_gui_web_bot_status_table_js
    n_src_gui_web_bot_status_table_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_bot_status_table_js --> n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"]
```

### src/gui/web/bot_swarm_settings_tab.js

Loaded by 4. Used by 1. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_bot_swarm_settings_tab_js["src/gui/web/bot_swarm_settings_tab.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_bot_swarm_settings_tab_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_bot_swarm_settings_tab_js
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] -->|loads| n_src_gui_web_bot_swarm_settings_tab_js
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] -->|loads| n_src_gui_web_bot_swarm_settings_tab_js
    n_src_gui_web_bot_swarm_tab_js["src/gui/web/bot_swarm_tab.js"] --> n_src_gui_web_bot_swarm_settings_tab_js
    n_src_gui_web_bot_swarm_settings_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_bot_swarm_settings_tab_js --> n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"]
```

### src/gui/web/bot_swarm_tab.js

Loaded by 1. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_bot_swarm_tab_js["src/gui/web/bot_swarm_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_bot_swarm_tab_js
    n_src_gui_web_bot_swarm_tab_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_bot_swarm_tab_js --> n_src_gui_web_bot_swarm_settings_tab_js["src/gui/web/bot_swarm_settings_tab.js"]
```

### src/gui/web/bot_visualizer.js

Loaded by 3. Used by 1. Uses 8.

```mermaid
flowchart LR
    n_src_gui_web_bot_visualizer_js["src/gui/web/bot_visualizer.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_bot_visualizer_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_bot_visualizer_js
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] -->|loads| n_src_gui_web_bot_visualizer_js
    n_src_gui_web_wire_canvas_js["src/gui/web/wire_canvas.js"] --> n_src_gui_web_bot_visualizer_js
    n_src_gui_web_bot_visualizer_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_bot_visualizer_js --> n_src_gui_web_bot_node_js["src/gui/web/bot_node.js"]
    n_src_gui_web_bot_visualizer_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_bot_visualizer_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_bot_visualizer_js --> n_src_gui_web_quick_routing_js["src/gui/web/quick_routing.js"]
    n_src_gui_web_bot_visualizer_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
    n_src_gui_web_bot_visualizer_js --> n_src_gui_web_visualizer_themes_js["src/gui/web/visualizer_themes.js"]
    n_src_gui_web_bot_visualizer_js --> n_src_gui_web_wire_canvas_js["src/gui/web/wire_canvas.js"]
```

### src/gui/web/bot_wizard.js

Loaded by 3. Used by 3. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_bot_wizard_js["src/gui/web/bot_wizard.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_bot_wizard_js
    n_src_gui_paper_paper_react_bot_wizard_py["src/gui/paper/paper_react_bot_wizard.py"] -->|loads| n_src_gui_web_bot_wizard_js
    n_src_gui_react_bot_wizard_py["src/gui/react_bot_wizard.py"] -->|loads| n_src_gui_web_bot_wizard_js
    n_src_gui_web_exchange_tab_js["src/gui/web/exchange_tab.js"] --> n_src_gui_web_bot_wizard_js
    n_src_gui_web_paper_exchange_tab_js["src/gui/web/paper_exchange_tab.js"] --> n_src_gui_web_bot_wizard_js
    n_src_gui_web_sim_exchange_tab_js["src/gui/web/sim_exchange_tab.js"] --> n_src_gui_web_bot_wizard_js
    n_src_gui_web_bot_wizard_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_bot_wizard_js --> n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"]
```

### src/gui/web/buy_confirmation.js

Loaded by 2. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_buy_confirmation_js["src/gui/web/buy_confirmation.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_buy_confirmation_js
    n_src_gui_react_buy_confirmation_py["src/gui/react_buy_confirmation.py"] -->|loads| n_src_gui_web_buy_confirmation_js
    n_src_gui_web_buy_confirmation_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_buy_confirmation_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/class_note.js

Loaded by 1. Used by 0. Uses 1.

```mermaid
flowchart LR
    n_src_gui_web_class_note_js["src/gui/web/class_note.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_class_note_js
    n_src_gui_web_class_note_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
```

### src/gui/web/console_log.js

Loaded by 2. Used by 0. Uses 1.

```mermaid
flowchart LR
    n_src_gui_web_console_log_js["src/gui/web/console_log.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_console_log_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_console_log_js
    n_src_gui_web_console_log_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/console_tab.js

Loaded by 3. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_console_tab_js["src/gui/web/console_tab.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_console_tab_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_console_tab_js
    n_src_gui_react_console_tab_py["src/gui/react_console_tab.py"] -->|loads| n_src_gui_web_console_tab_js
    n_src_gui_web_console_tab_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_console_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
```

### src/gui/web/crypto_news_ticker.js

Loaded by 3. Used by 1. Uses 3.

```mermaid
flowchart LR
    n_src_gui_web_crypto_news_ticker_js["src/gui/web/crypto_news_ticker.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_crypto_news_ticker_js
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] -->|loads| n_src_gui_web_crypto_news_ticker_js
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] -->|loads| n_src_gui_web_crypto_news_ticker_js
    n_src_gui_web_exchange_tab_js["src/gui/web/exchange_tab.js"] --> n_src_gui_web_crypto_news_ticker_js
    n_src_gui_web_crypto_news_ticker_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_crypto_news_ticker_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_crypto_news_ticker_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/dashboard_stat_card.js

Loaded by 3. Used by 1. Uses 4.

```mermaid
flowchart LR
    n_src_gui_web_dashboard_stat_card_js["src/gui/web/dashboard_stat_card.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_dashboard_stat_card_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_dashboard_stat_card_js
    n_src_gui_react_dashboard_stat_card_py["src/gui/react_dashboard_stat_card.py"] -->|loads| n_src_gui_web_dashboard_stat_card_js
    n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"] --> n_src_gui_web_dashboard_stat_card_js
    n_src_gui_web_dashboard_stat_card_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_dashboard_stat_card_js --> n_src_gui_web_privacy_dot_js["src/gui/web/privacy_dot.js"]
    n_src_gui_web_dashboard_stat_card_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
    n_src_gui_web_dashboard_stat_card_js --> n_src_gui_web_theme_engine_js["src/gui/web/theme_engine.js"]
```

### src/gui/web/design_system.js

Loaded by 2. Used by 0. Uses 1.

```mermaid
flowchart LR
    n_src_gui_web_design_system_js["src/gui/web/design_system.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_design_system_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_design_system_js
    n_src_gui_web_design_system_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
```

### src/gui/web/design_tokens.js

Loaded by 13. Used by 27. Uses 0.

```mermaid
flowchart LR
    n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_design_tokens_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_design_tokens_js
    n_src_gui_paper_paper_react_bot_wizard_py["src/gui/paper/paper_react_bot_wizard.py"] -->|loads| n_src_gui_web_design_tokens_js
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] -->|loads| n_src_gui_web_design_tokens_js
    n_src_gui_react_alerts_tab_py["src/gui/react_alerts_tab.py"] -->|loads| n_src_gui_web_design_tokens_js
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] -->|loads| n_src_gui_web_design_tokens_js
    n_src_gui_react_bot_wizard_py["src/gui/react_bot_wizard.py"] -->|loads| n_src_gui_web_design_tokens_js
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] -->|loads| n_src_gui_web_design_tokens_js
    n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"] -->|loads| n_src_gui_web_design_tokens_js
    n_src_gui_react_main_window_py["src/gui/react_main_window.py"] -->|loads| n_src_gui_web_design_tokens_js
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] -->|loads| n_src_gui_web_design_tokens_js
    n_src_gui_simulator_sim_react_bot_wizard_py["src/gui/simulator/sim_react_bot_wizard.py"] -->|loads| n_src_gui_web_design_tokens_js
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] -->|loads| n_src_gui_web_design_tokens_js
    n_desktop_renderer_boot_js["desktop/renderer/boot.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_bot_live_settings_js["src/gui/web/bot_live_settings.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_bot_selection_js["src/gui/web/bot_selection.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_bot_visualizer_js["src/gui/web/bot_visualizer.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_crypto_news_ticker_js["src/gui/web/crypto_news_ticker.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_design_system_js["src/gui/web/design_system.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_exchange_tab_js["src/gui/web/exchange_tab.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_market_inspector_js["src/gui/web/market_inspector.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_market_inspector_tab_js["src/gui/web/market_inspector_tab.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_market_inspector_topologies_js["src/gui/web/market_inspector_topologies.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_native_chart_js["src/gui/web/native_chart.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_paper_exchange_tab_js["src/gui/web/paper_exchange_tab.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_paper_table_cells_js["src/gui/web/paper_table_cells.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_paper_trading_tab_js["src/gui/web/paper_trading_tab.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_quick_routing_js["src/gui/web/quick_routing.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_sim_bot_live_settings_js["src/gui/web/sim_bot_live_settings.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_sim_exchange_tab_js["src/gui/web/sim_exchange_tab.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_sim_market_inspector_tab_js["src/gui/web/sim_market_inspector_tab.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_sim_table_cells_js["src/gui/web/sim_table_cells.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_sim_trading_tab_js["src/gui/web/sim_trading_tab.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_theme_engine_js["src/gui/web/theme_engine.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_trade_charts_tab_js["src/gui/web/trade_charts_tab.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_trading_tab_js["src/gui/web/trading_tab.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_tradingview_chart_js["src/gui/web/tradingview_chart.js"] --> n_src_gui_web_design_tokens_js
    n_src_gui_web_wire_canvas_js["src/gui/web/wire_canvas.js"] --> n_src_gui_web_design_tokens_js
```

### src/gui/web/exchange_tab.js

Loaded by 4. Used by 1. Uses 7.

```mermaid
flowchart LR
    n_src_gui_web_exchange_tab_js["src/gui/web/exchange_tab.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_exchange_tab_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_exchange_tab_js
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] -->|loads| n_src_gui_web_exchange_tab_js
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] -->|loads| n_src_gui_web_exchange_tab_js
    n_src_gui_web_trading_tab_js["src/gui/web/trading_tab.js"] --> n_src_gui_web_exchange_tab_js
    n_src_gui_web_exchange_tab_js --> n_src_gui_web_bot_status_table_js["src/gui/web/bot_status_table.js"]
    n_src_gui_web_exchange_tab_js --> n_src_gui_web_bot_wizard_js["src/gui/web/bot_wizard.js"]
    n_src_gui_web_exchange_tab_js --> n_src_gui_web_crypto_news_ticker_js["src/gui/web/crypto_news_ticker.js"]
    n_src_gui_web_exchange_tab_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_exchange_tab_js --> n_src_gui_web_extractor_bot_table_js["src/gui/web/extractor_bot_table.js"]
    n_src_gui_web_exchange_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_exchange_tab_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/extractor_bot_table.js

Loaded by 4. Used by 1. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_extractor_bot_table_js["src/gui/web/extractor_bot_table.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_extractor_bot_table_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_extractor_bot_table_js
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] -->|loads| n_src_gui_web_extractor_bot_table_js
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] -->|loads| n_src_gui_web_extractor_bot_table_js
    n_src_gui_web_exchange_tab_js["src/gui/web/exchange_tab.js"] --> n_src_gui_web_extractor_bot_table_js
    n_src_gui_web_extractor_bot_table_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_extractor_bot_table_js --> n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"]
```

### src/gui/web/fleet_menu.js

Loaded by 2. Used by 0. Uses 0.

```mermaid
flowchart LR
    n_src_gui_web_fleet_menu_js["src/gui/web/fleet_menu.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_fleet_menu_js
    n_src_gui_react_fleet_menu_py["src/gui/react_fleet_menu.py"] -->|loads| n_src_gui_web_fleet_menu_js
```

### src/gui/web/fleet_unlock.js

Loaded by 1. Used by 0. Uses 0.

```mermaid
flowchart LR
    n_src_gui_web_fleet_unlock_js["src/gui/web/fleet_unlock.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_fleet_unlock_js
```

### src/gui/web/fold_chrome.js

Loaded by 5. Used by 4. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_fold_chrome_js["src/gui/web/fold_chrome.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_fold_chrome_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_fold_chrome_js
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] -->|loads| n_src_gui_web_fold_chrome_js
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] -->|loads| n_src_gui_web_fold_chrome_js
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] -->|loads| n_src_gui_web_fold_chrome_js
    n_src_gui_web_bot_live_settings_js["src/gui/web/bot_live_settings.js"] --> n_src_gui_web_fold_chrome_js
    n_src_gui_web_fold_tranches_tab_js["src/gui/web/fold_tranches_tab.js"] --> n_src_gui_web_fold_chrome_js
    n_src_gui_web_sim_bot_live_settings_js["src/gui/web/sim_bot_live_settings.js"] --> n_src_gui_web_fold_chrome_js
    n_src_gui_web_sim_fold_tranches_tab_js["src/gui/web/sim_fold_tranches_tab.js"] --> n_src_gui_web_fold_chrome_js
    n_src_gui_web_fold_chrome_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_fold_chrome_js --> n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"]
```

### src/gui/web/fold_tokens.js

Loaded by 5. Used by 0. Uses 1.

```mermaid
flowchart LR
    n_src_gui_web_fold_tokens_js["src/gui/web/fold_tokens.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_fold_tokens_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_fold_tokens_js
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] -->|loads| n_src_gui_web_fold_tokens_js
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] -->|loads| n_src_gui_web_fold_tokens_js
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] -->|loads| n_src_gui_web_fold_tokens_js
    n_src_gui_web_fold_tokens_js --> n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"]
```

### src/gui/web/fold_tranches_tab.js

Loaded by 4. Used by 1. Uses 3.

```mermaid
flowchart LR
    n_src_gui_web_fold_tranches_tab_js["src/gui/web/fold_tranches_tab.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_fold_tranches_tab_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_fold_tranches_tab_js
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] -->|loads| n_src_gui_web_fold_tranches_tab_js
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] -->|loads| n_src_gui_web_fold_tranches_tab_js
    n_src_gui_web_bot_live_settings_js["src/gui/web/bot_live_settings.js"] --> n_src_gui_web_fold_tranches_tab_js
    n_src_gui_web_fold_tranches_tab_js --> n_src_gui_web_fold_chrome_js["src/gui/web/fold_chrome.js"]
    n_src_gui_web_fold_tranches_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_fold_tranches_tab_js --> n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"]
```

### src/gui/web/header_strip.js

Loaded by 17. Used by 57. Uses 4.

```mermaid
flowchart LR
    n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_header_strip_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_header_strip_js
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] -->|loads| n_src_gui_web_header_strip_js
    n_src_gui_paper_paper_react_bot_wizard_py["src/gui/paper/paper_react_bot_wizard.py"] -->|loads| n_src_gui_web_header_strip_js
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] -->|loads| n_src_gui_web_header_strip_js
    n_src_gui_react_alerts_tab_py["src/gui/react_alerts_tab.py"] -->|loads| n_src_gui_web_header_strip_js
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] -->|loads| n_src_gui_web_header_strip_js
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] -->|loads| n_src_gui_web_header_strip_js
    n_src_gui_react_bot_wizard_py["src/gui/react_bot_wizard.py"] -->|loads| n_src_gui_web_header_strip_js
    n_src_gui_react_console_tab_py["src/gui/react_console_tab.py"] -->|loads| n_src_gui_web_header_strip_js
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] -->|loads| n_src_gui_web_header_strip_js
    n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"] -->|loads| n_src_gui_web_header_strip_js
    n_src_gui_react_settings_dialog_py["src/gui/react_settings_dialog.py"] -->|loads| n_src_gui_web_header_strip_js
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] -->|loads| n_src_gui_web_header_strip_js
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] -->|loads| n_src_gui_web_header_strip_js
    n_src_gui_simulator_sim_react_bot_wizard_py["src/gui/simulator/sim_react_bot_wizard.py"] -->|loads| n_src_gui_web_header_strip_js
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] -->|loads| n_src_gui_web_header_strip_js
    n_src_gui_web_alerts_tab_js["src/gui/web/alerts_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_analytics_tab_js["src/gui/web/analytics_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_api_tester_tab_js["src/gui/web/api_tester_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_bot_live_settings_js["src/gui/web/bot_live_settings.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_bot_status_table_js["src/gui/web/bot_status_table.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_bot_swarm_settings_tab_js["src/gui/web/bot_swarm_settings_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_bot_visualizer_js["src/gui/web/bot_visualizer.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_bot_wizard_js["src/gui/web/bot_wizard.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_buy_confirmation_js["src/gui/web/buy_confirmation.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_console_tab_js["src/gui/web/console_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_crypto_news_ticker_js["src/gui/web/crypto_news_ticker.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_dashboard_stat_card_js["src/gui/web/dashboard_stat_card.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_exchange_tab_js["src/gui/web/exchange_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_extractor_bot_table_js["src/gui/web/extractor_bot_table.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_fold_chrome_js["src/gui/web/fold_chrome.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_fold_tranches_tab_js["src/gui/web/fold_tranches_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_indicator_panel_js["src/gui/web/indicator_panel.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_instance_consent_dialog_js["src/gui/web/instance_consent_dialog.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_journal_tab_js["src/gui/web/journal_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_live_settings_tab_js["src/gui/web/live_settings_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_live_status_tab_js["src/gui/web/live_status_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_market_inspector_js["src/gui/web/market_inspector.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_market_inspector_tab_js["src/gui/web/market_inspector_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_market_inspector_topologies_js["src/gui/web/market_inspector_topologies.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_paper_bot_status_table_js["src/gui/web/paper_bot_status_table.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_paper_exchange_tab_js["src/gui/web/paper_exchange_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_paper_extractor_bot_table_js["src/gui/web/paper_extractor_bot_table.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_paper_indicator_panel_js["src/gui/web/paper_indicator_panel.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_paper_trading_tab_js["src/gui/web/paper_trading_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_phantom_bots_tab_js["src/gui/web/phantom_bots_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_positions_held_js["src/gui/web/positions_held.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_preflight_check_js["src/gui/web/preflight_check.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_privacy_dot_js["src/gui/web/privacy_dot.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_quick_routing_js["src/gui/web/quick_routing.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_risk_tab_js["src/gui/web/risk_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_settings_dialog_js["src/gui/web/settings_dialog.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_sim_bot_live_settings_js["src/gui/web/sim_bot_live_settings.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_sim_bot_status_table_js["src/gui/web/sim_bot_status_table.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_sim_bot_swarm_settings_tab_js["src/gui/web/sim_bot_swarm_settings_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_sim_bot_wizard_js["src/gui/web/sim_bot_wizard.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_sim_exchange_tab_js["src/gui/web/sim_exchange_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_sim_extractor_bot_table_js["src/gui/web/sim_extractor_bot_table.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_sim_fold_tranches_tab_js["src/gui/web/sim_fold_tranches_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_sim_indicator_panel_js["src/gui/web/sim_indicator_panel.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_sim_live_settings_tab_js["src/gui/web/sim_live_settings_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_sim_live_status_tab_js["src/gui/web/sim_live_status_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_sim_market_inspector_tab_js["src/gui/web/sim_market_inspector_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_sim_phantom_bots_tab_js["src/gui/web/sim_phantom_bots_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_sim_positions_held_js["src/gui/web/sim_positions_held.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_sim_stack_tranches_tab_js["src/gui/web/sim_stack_tranches_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_sim_trading_tab_js["src/gui/web/sim_trading_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_spendable_profits_js["src/gui/web/spendable_profits.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_stack_tranches_tab_js["src/gui/web/stack_tranches_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_trade_charts_tab_js["src/gui/web/trade_charts_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_trading_tab_js["src/gui/web/trading_tab.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_usb_auth_widget_js["src/gui/web/usb_auth_widget.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_wire_canvas_js["src/gui/web/wire_canvas.js"] --> n_src_gui_web_header_strip_js
    n_src_gui_web_header_strip_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_header_strip_js --> n_src_gui_web_dashboard_stat_card_js["src/gui/web/dashboard_stat_card.js"]
    n_src_gui_web_header_strip_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
    n_src_gui_web_header_strip_js --> n_src_gui_web_spendable_profits_js["src/gui/web/spendable_profits.js"]
```

### src/gui/web/history_panel.js

Loaded by 5. Used by 2. Uses 0.

```mermaid
flowchart LR
    n_src_gui_web_history_panel_js["src/gui/web/history_panel.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_history_panel_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_history_panel_js
    n_src_gui_main_tabs_react_history_panel_surface_py["src/gui/main_tabs/react_history_panel_surface.py"] -->|loads| n_src_gui_web_history_panel_js
    n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"] -->|loads| n_src_gui_web_history_panel_js
    n_src_gui_react_history_tab_py["src/gui/react_history_tab.py"] -->|loads| n_src_gui_web_history_panel_js
    n_desktop_renderer_boot_js["desktop/renderer/boot.js"] --> n_src_gui_web_history_panel_js
    n_src_gui_web_history_tab_js["src/gui/web/history_tab.js"] --> n_src_gui_web_history_panel_js
```

### src/gui/web/history_tab.js

Loaded by 2. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_history_tab_js["src/gui/web/history_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_history_tab_js
    n_src_gui_react_history_tab_py["src/gui/react_history_tab.py"] -->|loads| n_src_gui_web_history_tab_js
    n_src_gui_web_history_tab_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_history_tab_js --> n_src_gui_web_history_panel_js["src/gui/web/history_panel.js"]
```

### src/gui/web/indicator_panel.js

Loaded by 2. Used by 1. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_indicator_panel_js["src/gui/web/indicator_panel.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_indicator_panel_js
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] -->|loads| n_src_gui_web_indicator_panel_js
    n_src_gui_web_trading_tab_js["src/gui/web/trading_tab.js"] --> n_src_gui_web_indicator_panel_js
    n_src_gui_web_indicator_panel_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_indicator_panel_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
```

### src/gui/web/init_wizard.js

Loaded by 1. Used by 0. Uses 0.

```mermaid
flowchart LR
    n_src_gui_web_init_wizard_js["src/gui/web/init_wizard.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_init_wizard_js
```

### src/gui/web/instance_consent_dialog.js

Loaded by 1. Used by 0. Uses 1.

```mermaid
flowchart LR
    n_src_gui_web_instance_consent_dialog_js["src/gui/web/instance_consent_dialog.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_instance_consent_dialog_js
    n_src_gui_web_instance_consent_dialog_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
```

### src/gui/web/journal_tab.js

Loaded by 2. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_journal_tab_js["src/gui/web/journal_tab.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_journal_tab_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_journal_tab_js
    n_src_gui_web_journal_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_journal_tab_js --> n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"]
```

### src/gui/web/launcher.js

Loaded by 1. Used by 0. Uses 0.

```mermaid
flowchart LR
    n_src_gui_web_launcher_js["src/gui/web/launcher.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_launcher_js
```

### src/gui/web/live_settings_tab.js

Loaded by 3. Used by 0. Uses 1.

```mermaid
flowchart LR
    n_src_gui_web_live_settings_tab_js["src/gui/web/live_settings_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_live_settings_tab_js
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] -->|loads| n_src_gui_web_live_settings_tab_js
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] -->|loads| n_src_gui_web_live_settings_tab_js
    n_src_gui_web_live_settings_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
```

### src/gui/web/live_status_tab.js

Loaded by 4. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_live_status_tab_js["src/gui/web/live_status_tab.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_live_status_tab_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_live_status_tab_js
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] -->|loads| n_src_gui_web_live_status_tab_js
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] -->|loads| n_src_gui_web_live_status_tab_js
    n_src_gui_web_live_status_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_live_status_tab_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/main_window.js

Loaded by 3. Used by 1. Uses 0.

```mermaid
flowchart LR
    n_src_gui_web_main_window_js["src/gui/web/main_window.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_main_window_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_main_window_js
    n_src_gui_react_main_window_py["src/gui/react_main_window.py"] -->|loads| n_src_gui_web_main_window_js
    n_desktop_renderer_tab_bar_js["desktop/renderer/tab_bar.js"] --> n_src_gui_web_main_window_js
```

### src/gui/web/market_inspector.js

Loaded by 3. Used by 1. Uses 5.

```mermaid
flowchart LR
    n_src_gui_web_market_inspector_js["src/gui/web/market_inspector.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_market_inspector_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_market_inspector_js
    n_src_gui_react_market_inspector_tab_py["src/gui/react_market_inspector_tab.py"] -->|loads| n_src_gui_web_market_inspector_js
    n_src_gui_web_market_inspector_topologies_js["src/gui/web/market_inspector_topologies.js"] --> n_src_gui_web_market_inspector_js
    n_src_gui_web_market_inspector_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_market_inspector_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_market_inspector_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_market_inspector_js --> n_src_gui_web_market_inspector_topologies_js["src/gui/web/market_inspector_topologies.js"]
    n_src_gui_web_market_inspector_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/market_inspector_tab.js

Loaded by 4. Used by 0. Uses 4.

```mermaid
flowchart LR
    n_src_gui_web_market_inspector_tab_js["src/gui/web/market_inspector_tab.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_market_inspector_tab_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_market_inspector_tab_js
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] -->|loads| n_src_gui_web_market_inspector_tab_js
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] -->|loads| n_src_gui_web_market_inspector_tab_js
    n_src_gui_web_market_inspector_tab_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_market_inspector_tab_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_market_inspector_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_market_inspector_tab_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/market_inspector_topologies.js

Loaded by 3. Used by 1. Uses 5.

```mermaid
flowchart LR
    n_src_gui_web_market_inspector_topologies_js["src/gui/web/market_inspector_topologies.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_market_inspector_topologies_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_market_inspector_topologies_js
    n_src_gui_react_market_inspector_tab_py["src/gui/react_market_inspector_tab.py"] -->|loads| n_src_gui_web_market_inspector_topologies_js
    n_src_gui_web_market_inspector_js["src/gui/web/market_inspector.js"] --> n_src_gui_web_market_inspector_topologies_js
    n_src_gui_web_market_inspector_topologies_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_market_inspector_topologies_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_market_inspector_topologies_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_market_inspector_topologies_js --> n_src_gui_web_market_inspector_js["src/gui/web/market_inspector.js"]
    n_src_gui_web_market_inspector_topologies_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/native_chart.js

Loaded by 2. Used by 0. Uses 3.

```mermaid
flowchart LR
    n_src_gui_web_native_chart_js["src/gui/web/native_chart.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_native_chart_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_native_chart_js
    n_src_gui_web_native_chart_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_native_chart_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_native_chart_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/notification_spool.js

Loaded by 2. Used by 0. Uses 1.

```mermaid
flowchart LR
    n_src_gui_web_notification_spool_js["src/gui/web/notification_spool.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_notification_spool_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_notification_spool_js
    n_src_gui_web_notification_spool_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/paper_bot_status_table.js

Loaded by 2. Used by 1. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_paper_bot_status_table_js["src/gui/web/paper_bot_status_table.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_paper_bot_status_table_js
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] -->|loads| n_src_gui_web_paper_bot_status_table_js
    n_src_gui_web_paper_exchange_tab_js["src/gui/web/paper_exchange_tab.js"] --> n_src_gui_web_paper_bot_status_table_js
    n_src_gui_web_paper_bot_status_table_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_paper_bot_status_table_js --> n_src_gui_web_paper_table_cells_js["src/gui/web/paper_table_cells.js"]
```

### src/gui/web/paper_exchange_tab.js

Loaded by 2. Used by 1. Uses 6.

```mermaid
flowchart LR
    n_src_gui_web_paper_exchange_tab_js["src/gui/web/paper_exchange_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_paper_exchange_tab_js
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] -->|loads| n_src_gui_web_paper_exchange_tab_js
    n_src_gui_web_paper_trading_tab_js["src/gui/web/paper_trading_tab.js"] --> n_src_gui_web_paper_exchange_tab_js
    n_src_gui_web_paper_exchange_tab_js --> n_src_gui_web_bot_wizard_js["src/gui/web/bot_wizard.js"]
    n_src_gui_web_paper_exchange_tab_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_paper_exchange_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_paper_exchange_tab_js --> n_src_gui_web_paper_bot_status_table_js["src/gui/web/paper_bot_status_table.js"]
    n_src_gui_web_paper_exchange_tab_js --> n_src_gui_web_paper_extractor_bot_table_js["src/gui/web/paper_extractor_bot_table.js"]
    n_src_gui_web_paper_exchange_tab_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/paper_extractor_bot_table.js

Loaded by 2. Used by 1. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_paper_extractor_bot_table_js["src/gui/web/paper_extractor_bot_table.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_paper_extractor_bot_table_js
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] -->|loads| n_src_gui_web_paper_extractor_bot_table_js
    n_src_gui_web_paper_exchange_tab_js["src/gui/web/paper_exchange_tab.js"] --> n_src_gui_web_paper_extractor_bot_table_js
    n_src_gui_web_paper_extractor_bot_table_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_paper_extractor_bot_table_js --> n_src_gui_web_paper_table_cells_js["src/gui/web/paper_table_cells.js"]
```

### src/gui/web/paper_indicator_panel.js

Loaded by 2. Used by 1. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_paper_indicator_panel_js["src/gui/web/paper_indicator_panel.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_paper_indicator_panel_js
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] -->|loads| n_src_gui_web_paper_indicator_panel_js
    n_src_gui_web_paper_trading_tab_js["src/gui/web/paper_trading_tab.js"] --> n_src_gui_web_paper_indicator_panel_js
    n_src_gui_web_paper_indicator_panel_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_paper_indicator_panel_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
```

### src/gui/web/paper_status_log.js

Loaded by 2. Used by 1. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_paper_status_log_js["src/gui/web/paper_status_log.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_paper_status_log_js
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] -->|loads| n_src_gui_web_paper_status_log_js
    n_src_gui_web_paper_trading_tab_js["src/gui/web/paper_trading_tab.js"] --> n_src_gui_web_paper_status_log_js
    n_src_gui_web_paper_status_log_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_paper_status_log_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/paper_table_cells.js

Loaded by 2. Used by 2. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_paper_table_cells_js["src/gui/web/paper_table_cells.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_paper_table_cells_js
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] -->|loads| n_src_gui_web_paper_table_cells_js
    n_src_gui_web_paper_bot_status_table_js["src/gui/web/paper_bot_status_table.js"] --> n_src_gui_web_paper_table_cells_js
    n_src_gui_web_paper_extractor_bot_table_js["src/gui/web/paper_extractor_bot_table.js"] --> n_src_gui_web_paper_table_cells_js
    n_src_gui_web_paper_table_cells_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_paper_table_cells_js --> n_src_gui_web_theme_engine_js["src/gui/web/theme_engine.js"]
```

### src/gui/web/paper_trading_tab.js

Loaded by 2. Used by 0. Uses 7.

```mermaid
flowchart LR
    n_src_gui_web_paper_trading_tab_js["src/gui/web/paper_trading_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_paper_trading_tab_js
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] -->|loads| n_src_gui_web_paper_trading_tab_js
    n_src_gui_web_paper_trading_tab_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_paper_trading_tab_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_paper_trading_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_paper_trading_tab_js --> n_src_gui_web_paper_exchange_tab_js["src/gui/web/paper_exchange_tab.js"]
    n_src_gui_web_paper_trading_tab_js --> n_src_gui_web_paper_indicator_panel_js["src/gui/web/paper_indicator_panel.js"]
    n_src_gui_web_paper_trading_tab_js --> n_src_gui_web_paper_status_log_js["src/gui/web/paper_status_log.js"]
    n_src_gui_web_paper_trading_tab_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/phantom_bots_tab.js

Loaded by 4. Used by 1. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_phantom_bots_tab_js["src/gui/web/phantom_bots_tab.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_phantom_bots_tab_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_phantom_bots_tab_js
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] -->|loads| n_src_gui_web_phantom_bots_tab_js
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] -->|loads| n_src_gui_web_phantom_bots_tab_js
    n_src_gui_web_bot_live_settings_js["src/gui/web/bot_live_settings.js"] --> n_src_gui_web_phantom_bots_tab_js
    n_src_gui_web_phantom_bots_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_phantom_bots_tab_js --> n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"]
```

### src/gui/web/positions_held.js

Loaded by 3. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_positions_held_js["src/gui/web/positions_held.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_positions_held_js
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] -->|loads| n_src_gui_web_positions_held_js
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] -->|loads| n_src_gui_web_positions_held_js
    n_src_gui_web_positions_held_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_positions_held_js --> n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"]
```

### src/gui/web/preflight_check.js

Loaded by 1. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_preflight_check_js["src/gui/web/preflight_check.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_preflight_check_js
    n_src_gui_web_preflight_check_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_preflight_check_js --> n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"]
```

### src/gui/web/privacy_dot.js

Loaded by 3. Used by 2. Uses 1.

```mermaid
flowchart LR
    n_src_gui_web_privacy_dot_js["src/gui/web/privacy_dot.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_privacy_dot_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_privacy_dot_js
    n_src_gui_react_spendable_profits_py["src/gui/react_spendable_profits.py"] -->|loads| n_src_gui_web_privacy_dot_js
    n_src_gui_web_dashboard_stat_card_js["src/gui/web/dashboard_stat_card.js"] --> n_src_gui_web_privacy_dot_js
    n_src_gui_web_spendable_profits_js["src/gui/web/spendable_profits.js"] --> n_src_gui_web_privacy_dot_js
    n_src_gui_web_privacy_dot_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
```

### src/gui/web/pulse_manager.js

Loaded by 1. Used by 0. Uses 0.

```mermaid
flowchart LR
    n_src_gui_web_pulse_manager_js["src/gui/web/pulse_manager.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_pulse_manager_js
```

### src/gui/web/quick_routing.js

Loaded by 3. Used by 1. Uses 3.

```mermaid
flowchart LR
    n_src_gui_web_quick_routing_js["src/gui/web/quick_routing.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_quick_routing_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_quick_routing_js
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] -->|loads| n_src_gui_web_quick_routing_js
    n_src_gui_web_bot_visualizer_js["src/gui/web/bot_visualizer.js"] --> n_src_gui_web_quick_routing_js
    n_src_gui_web_quick_routing_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_quick_routing_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_quick_routing_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/risk_tab.js

Loaded by 1. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_risk_tab_js["src/gui/web/risk_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_risk_tab_js
    n_src_gui_web_risk_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_risk_tab_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/settings_dialog.js

Loaded by 2. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_settings_dialog_js["src/gui/web/settings_dialog.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_settings_dialog_js
    n_src_gui_react_settings_dialog_py["src/gui/react_settings_dialog.py"] -->|loads| n_src_gui_web_settings_dialog_js
    n_src_gui_web_settings_dialog_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_settings_dialog_js --> n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"]
```

### src/gui/web/shared_widgets.js

Loaded by 12. Used by 34. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_shared_widgets_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_shared_widgets_js
    n_src_gui_paper_paper_react_bot_wizard_py["src/gui/paper/paper_react_bot_wizard.py"] -->|loads| n_src_gui_web_shared_widgets_js
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] -->|loads| n_src_gui_web_shared_widgets_js
    n_src_gui_react_alerts_tab_py["src/gui/react_alerts_tab.py"] -->|loads| n_src_gui_web_shared_widgets_js
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] -->|loads| n_src_gui_web_shared_widgets_js
    n_src_gui_react_bot_wizard_py["src/gui/react_bot_wizard.py"] -->|loads| n_src_gui_web_shared_widgets_js
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] -->|loads| n_src_gui_web_shared_widgets_js
    n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"] -->|loads| n_src_gui_web_shared_widgets_js
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] -->|loads| n_src_gui_web_shared_widgets_js
    n_src_gui_simulator_sim_react_bot_wizard_py["src/gui/simulator/sim_react_bot_wizard.py"] -->|loads| n_src_gui_web_shared_widgets_js
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] -->|loads| n_src_gui_web_shared_widgets_js
    n_src_gui_web_alerts_tab_js["src/gui/web/alerts_tab.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_analytics_tab_js["src/gui/web/analytics_tab.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_bot_live_settings_js["src/gui/web/bot_live_settings.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_bot_node_js["src/gui/web/bot_node.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_bot_visualizer_js["src/gui/web/bot_visualizer.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_buy_confirmation_js["src/gui/web/buy_confirmation.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_console_log_js["src/gui/web/console_log.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_crypto_news_ticker_js["src/gui/web/crypto_news_ticker.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_dashboard_stat_card_js["src/gui/web/dashboard_stat_card.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_exchange_tab_js["src/gui/web/exchange_tab.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_live_status_tab_js["src/gui/web/live_status_tab.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_market_inspector_js["src/gui/web/market_inspector.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_market_inspector_tab_js["src/gui/web/market_inspector_tab.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_market_inspector_topologies_js["src/gui/web/market_inspector_topologies.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_native_chart_js["src/gui/web/native_chart.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_notification_spool_js["src/gui/web/notification_spool.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_paper_exchange_tab_js["src/gui/web/paper_exchange_tab.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_paper_status_log_js["src/gui/web/paper_status_log.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_paper_trading_tab_js["src/gui/web/paper_trading_tab.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_quick_routing_js["src/gui/web/quick_routing.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_risk_tab_js["src/gui/web/risk_tab.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_sim_bot_live_settings_js["src/gui/web/sim_bot_live_settings.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_sim_exchange_tab_js["src/gui/web/sim_exchange_tab.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_sim_live_status_tab_js["src/gui/web/sim_live_status_tab.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_sim_market_inspector_tab_js["src/gui/web/sim_market_inspector_tab.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_sim_status_log_js["src/gui/web/sim_status_log.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_sim_trading_tab_js["src/gui/web/sim_trading_tab.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_spendable_profits_js["src/gui/web/spendable_profits.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_status_log_js["src/gui/web/status_log.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_trade_charts_tab_js["src/gui/web/trade_charts_tab.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_trading_tab_js["src/gui/web/trading_tab.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_tradingview_chart_js["src/gui/web/tradingview_chart.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_wire_canvas_js["src/gui/web/wire_canvas.js"] --> n_src_gui_web_shared_widgets_js
    n_src_gui_web_shared_widgets_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_shared_widgets_js --> n_src_gui_web_theme_engine_js["src/gui/web/theme_engine.js"]
```

### src/gui/web/sim_bot_live_settings.js

Loaded by 2. Used by 0. Uses 8.

```mermaid
flowchart LR
    n_src_gui_web_sim_bot_live_settings_js["src/gui/web/sim_bot_live_settings.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_sim_bot_live_settings_js
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] -->|loads| n_src_gui_web_sim_bot_live_settings_js
    n_src_gui_web_sim_bot_live_settings_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_sim_bot_live_settings_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_sim_bot_live_settings_js --> n_src_gui_web_fold_chrome_js["src/gui/web/fold_chrome.js"]
    n_src_gui_web_sim_bot_live_settings_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_sim_bot_live_settings_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
    n_src_gui_web_sim_bot_live_settings_js --> n_src_gui_web_sim_fold_tranches_tab_js["src/gui/web/sim_fold_tranches_tab.js"]
    n_src_gui_web_sim_bot_live_settings_js --> n_src_gui_web_sim_phantom_bots_tab_js["src/gui/web/sim_phantom_bots_tab.js"]
    n_src_gui_web_sim_bot_live_settings_js --> n_src_gui_web_sim_stack_tranches_tab_js["src/gui/web/sim_stack_tranches_tab.js"]
```

### src/gui/web/sim_bot_status_table.js

Loaded by 2. Used by 1. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_sim_bot_status_table_js["src/gui/web/sim_bot_status_table.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_sim_bot_status_table_js
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] -->|loads| n_src_gui_web_sim_bot_status_table_js
    n_src_gui_web_sim_exchange_tab_js["src/gui/web/sim_exchange_tab.js"] --> n_src_gui_web_sim_bot_status_table_js
    n_src_gui_web_sim_bot_status_table_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_sim_bot_status_table_js --> n_src_gui_web_sim_table_cells_js["src/gui/web/sim_table_cells.js"]
```

### src/gui/web/sim_bot_swarm_settings_tab.js

Loaded by 2. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_sim_bot_swarm_settings_tab_js["src/gui/web/sim_bot_swarm_settings_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_sim_bot_swarm_settings_tab_js
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] -->|loads| n_src_gui_web_sim_bot_swarm_settings_tab_js
    n_src_gui_web_sim_bot_swarm_settings_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_sim_bot_swarm_settings_tab_js --> n_src_gui_web_sim_table_cells_js["src/gui/web/sim_table_cells.js"]
```

### src/gui/web/sim_bot_wizard.js

Loaded by 2. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_sim_bot_wizard_js["src/gui/web/sim_bot_wizard.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_sim_bot_wizard_js
    n_src_gui_simulator_sim_react_bot_wizard_py["src/gui/simulator/sim_react_bot_wizard.py"] -->|loads| n_src_gui_web_sim_bot_wizard_js
    n_src_gui_web_sim_bot_wizard_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_sim_bot_wizard_js --> n_src_gui_web_sim_table_cells_js["src/gui/web/sim_table_cells.js"]
```

### src/gui/web/sim_exchange_tab.js

Loaded by 2. Used by 1. Uses 6.

```mermaid
flowchart LR
    n_src_gui_web_sim_exchange_tab_js["src/gui/web/sim_exchange_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_sim_exchange_tab_js
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] -->|loads| n_src_gui_web_sim_exchange_tab_js
    n_src_gui_web_sim_trading_tab_js["src/gui/web/sim_trading_tab.js"] --> n_src_gui_web_sim_exchange_tab_js
    n_src_gui_web_sim_exchange_tab_js --> n_src_gui_web_bot_wizard_js["src/gui/web/bot_wizard.js"]
    n_src_gui_web_sim_exchange_tab_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_sim_exchange_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_sim_exchange_tab_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
    n_src_gui_web_sim_exchange_tab_js --> n_src_gui_web_sim_bot_status_table_js["src/gui/web/sim_bot_status_table.js"]
    n_src_gui_web_sim_exchange_tab_js --> n_src_gui_web_sim_extractor_bot_table_js["src/gui/web/sim_extractor_bot_table.js"]
```

### src/gui/web/sim_extractor_bot_table.js

Loaded by 2. Used by 1. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_sim_extractor_bot_table_js["src/gui/web/sim_extractor_bot_table.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_sim_extractor_bot_table_js
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] -->|loads| n_src_gui_web_sim_extractor_bot_table_js
    n_src_gui_web_sim_exchange_tab_js["src/gui/web/sim_exchange_tab.js"] --> n_src_gui_web_sim_extractor_bot_table_js
    n_src_gui_web_sim_extractor_bot_table_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_sim_extractor_bot_table_js --> n_src_gui_web_sim_table_cells_js["src/gui/web/sim_table_cells.js"]
```

### src/gui/web/sim_fold_tranches_tab.js

Loaded by 2. Used by 1. Uses 3.

```mermaid
flowchart LR
    n_src_gui_web_sim_fold_tranches_tab_js["src/gui/web/sim_fold_tranches_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_sim_fold_tranches_tab_js
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] -->|loads| n_src_gui_web_sim_fold_tranches_tab_js
    n_src_gui_web_sim_bot_live_settings_js["src/gui/web/sim_bot_live_settings.js"] --> n_src_gui_web_sim_fold_tranches_tab_js
    n_src_gui_web_sim_fold_tranches_tab_js --> n_src_gui_web_fold_chrome_js["src/gui/web/fold_chrome.js"]
    n_src_gui_web_sim_fold_tranches_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_sim_fold_tranches_tab_js --> n_src_gui_web_sim_table_cells_js["src/gui/web/sim_table_cells.js"]
```

### src/gui/web/sim_indicator_panel.js

Loaded by 2. Used by 1. Uses 3.

```mermaid
flowchart LR
    n_src_gui_web_sim_indicator_panel_js["src/gui/web/sim_indicator_panel.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_sim_indicator_panel_js
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] -->|loads| n_src_gui_web_sim_indicator_panel_js
    n_src_gui_web_sim_trading_tab_js["src/gui/web/sim_trading_tab.js"] --> n_src_gui_web_sim_indicator_panel_js
    n_src_gui_web_sim_indicator_panel_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_sim_indicator_panel_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_sim_indicator_panel_js --> n_src_gui_web_sim_trading_tab_js["src/gui/web/sim_trading_tab.js"]
```

### src/gui/web/sim_live_settings_tab.js

Loaded by 2. Used by 0. Uses 1.

```mermaid
flowchart LR
    n_src_gui_web_sim_live_settings_tab_js["src/gui/web/sim_live_settings_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_sim_live_settings_tab_js
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] -->|loads| n_src_gui_web_sim_live_settings_tab_js
    n_src_gui_web_sim_live_settings_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
```

### src/gui/web/sim_live_status_tab.js

Loaded by 2. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_sim_live_status_tab_js["src/gui/web/sim_live_status_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_sim_live_status_tab_js
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] -->|loads| n_src_gui_web_sim_live_status_tab_js
    n_src_gui_web_sim_live_status_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_sim_live_status_tab_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/sim_market_inspector_tab.js

Loaded by 2. Used by 0. Uses 4.

```mermaid
flowchart LR
    n_src_gui_web_sim_market_inspector_tab_js["src/gui/web/sim_market_inspector_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_sim_market_inspector_tab_js
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] -->|loads| n_src_gui_web_sim_market_inspector_tab_js
    n_src_gui_web_sim_market_inspector_tab_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_sim_market_inspector_tab_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_sim_market_inspector_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_sim_market_inspector_tab_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/sim_phantom_bots_tab.js

Loaded by 2. Used by 1. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_sim_phantom_bots_tab_js["src/gui/web/sim_phantom_bots_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_sim_phantom_bots_tab_js
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] -->|loads| n_src_gui_web_sim_phantom_bots_tab_js
    n_src_gui_web_sim_bot_live_settings_js["src/gui/web/sim_bot_live_settings.js"] --> n_src_gui_web_sim_phantom_bots_tab_js
    n_src_gui_web_sim_phantom_bots_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_sim_phantom_bots_tab_js --> n_src_gui_web_sim_table_cells_js["src/gui/web/sim_table_cells.js"]
```

### src/gui/web/sim_positions_held.js

Loaded by 2. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_sim_positions_held_js["src/gui/web/sim_positions_held.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_sim_positions_held_js
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] -->|loads| n_src_gui_web_sim_positions_held_js
    n_src_gui_web_sim_positions_held_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_sim_positions_held_js --> n_src_gui_web_sim_table_cells_js["src/gui/web/sim_table_cells.js"]
```

### src/gui/web/sim_stack_tranches_tab.js

Loaded by 2. Used by 1. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_sim_stack_tranches_tab_js["src/gui/web/sim_stack_tranches_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_sim_stack_tranches_tab_js
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] -->|loads| n_src_gui_web_sim_stack_tranches_tab_js
    n_src_gui_web_sim_bot_live_settings_js["src/gui/web/sim_bot_live_settings.js"] --> n_src_gui_web_sim_stack_tranches_tab_js
    n_src_gui_web_sim_stack_tranches_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_sim_stack_tranches_tab_js --> n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"]
```

### src/gui/web/sim_status_log.js

Loaded by 2. Used by 1. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_sim_status_log_js["src/gui/web/sim_status_log.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_sim_status_log_js
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] -->|loads| n_src_gui_web_sim_status_log_js
    n_src_gui_web_sim_trading_tab_js["src/gui/web/sim_trading_tab.js"] --> n_src_gui_web_sim_status_log_js
    n_src_gui_web_sim_status_log_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_sim_status_log_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/sim_table_cells.js

Loaded by 3. Used by 7. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_sim_table_cells_js["src/gui/web/sim_table_cells.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_sim_table_cells_js
    n_src_gui_simulator_sim_react_bot_wizard_py["src/gui/simulator/sim_react_bot_wizard.py"] -->|loads| n_src_gui_web_sim_table_cells_js
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] -->|loads| n_src_gui_web_sim_table_cells_js
    n_src_gui_web_sim_bot_status_table_js["src/gui/web/sim_bot_status_table.js"] --> n_src_gui_web_sim_table_cells_js
    n_src_gui_web_sim_bot_swarm_settings_tab_js["src/gui/web/sim_bot_swarm_settings_tab.js"] --> n_src_gui_web_sim_table_cells_js
    n_src_gui_web_sim_bot_wizard_js["src/gui/web/sim_bot_wizard.js"] --> n_src_gui_web_sim_table_cells_js
    n_src_gui_web_sim_extractor_bot_table_js["src/gui/web/sim_extractor_bot_table.js"] --> n_src_gui_web_sim_table_cells_js
    n_src_gui_web_sim_fold_tranches_tab_js["src/gui/web/sim_fold_tranches_tab.js"] --> n_src_gui_web_sim_table_cells_js
    n_src_gui_web_sim_phantom_bots_tab_js["src/gui/web/sim_phantom_bots_tab.js"] --> n_src_gui_web_sim_table_cells_js
    n_src_gui_web_sim_positions_held_js["src/gui/web/sim_positions_held.js"] --> n_src_gui_web_sim_table_cells_js
    n_src_gui_web_sim_table_cells_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_sim_table_cells_js --> n_src_gui_web_theme_engine_js["src/gui/web/theme_engine.js"]
```

### src/gui/web/sim_trading_tab.js

Loaded by 2. Used by 1. Uses 7.

```mermaid
flowchart LR
    n_src_gui_web_sim_trading_tab_js["src/gui/web/sim_trading_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_sim_trading_tab_js
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] -->|loads| n_src_gui_web_sim_trading_tab_js
    n_src_gui_web_sim_indicator_panel_js["src/gui/web/sim_indicator_panel.js"] --> n_src_gui_web_sim_trading_tab_js
    n_src_gui_web_sim_trading_tab_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_sim_trading_tab_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_sim_trading_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_sim_trading_tab_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
    n_src_gui_web_sim_trading_tab_js --> n_src_gui_web_sim_exchange_tab_js["src/gui/web/sim_exchange_tab.js"]
    n_src_gui_web_sim_trading_tab_js --> n_src_gui_web_sim_indicator_panel_js["src/gui/web/sim_indicator_panel.js"]
    n_src_gui_web_sim_trading_tab_js --> n_src_gui_web_sim_status_log_js["src/gui/web/sim_status_log.js"]
```

### src/gui/web/simulator_tab.js

Loaded by 1. Used by 0. Uses 1.

```mermaid
flowchart LR
    n_src_gui_web_simulator_tab_js["src/gui/web/simulator_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_simulator_tab_js
    n_src_gui_web_simulator_tab_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
```

### src/gui/web/spendable_profits.js

Loaded by 2. Used by 1. Uses 4.

```mermaid
flowchart LR
    n_src_gui_web_spendable_profits_js["src/gui/web/spendable_profits.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_spendable_profits_js
    n_src_gui_react_spendable_profits_py["src/gui/react_spendable_profits.py"] -->|loads| n_src_gui_web_spendable_profits_js
    n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"] --> n_src_gui_web_spendable_profits_js
    n_src_gui_web_spendable_profits_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_spendable_profits_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_spendable_profits_js --> n_src_gui_web_privacy_dot_js["src/gui/web/privacy_dot.js"]
    n_src_gui_web_spendable_profits_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/splash_screen.js

Loaded by 1. Used by 0. Uses 0.

```mermaid
flowchart LR
    n_src_gui_web_splash_screen_js["src/gui/web/splash_screen.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_splash_screen_js
```

### src/gui/web/stack_tranches_tab.js

Loaded by 4. Used by 1. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_stack_tranches_tab_js["src/gui/web/stack_tranches_tab.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_stack_tranches_tab_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_stack_tranches_tab_js
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] -->|loads| n_src_gui_web_stack_tranches_tab_js
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] -->|loads| n_src_gui_web_stack_tranches_tab_js
    n_src_gui_web_bot_live_settings_js["src/gui/web/bot_live_settings.js"] --> n_src_gui_web_stack_tranches_tab_js
    n_src_gui_web_stack_tranches_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_stack_tranches_tab_js --> n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"]
```

### src/gui/web/start_all_progress.js

Loaded by 2. Used by 0. Uses 0.

```mermaid
flowchart LR
    n_src_gui_web_start_all_progress_js["src/gui/web/start_all_progress.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_start_all_progress_js
    n_src_gui_react_start_all_progress_py["src/gui/react_start_all_progress.py"] -->|loads| n_src_gui_web_start_all_progress_js
```

### src/gui/web/status_log.js

Loaded by 3. Used by 1. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_status_log_js["src/gui/web/status_log.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_status_log_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_status_log_js
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] -->|loads| n_src_gui_web_status_log_js
    n_src_gui_web_trading_tab_js["src/gui/web/trading_tab.js"] --> n_src_gui_web_status_log_js
    n_src_gui_web_status_log_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_status_log_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/system_status_tab.js

Loaded by 2. Used by 0. Uses 1.

```mermaid
flowchart LR
    n_src_gui_web_system_status_tab_js["src/gui/web/system_status_tab.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_system_status_tab_js
    n_src_gui_react_system_status_tab_py["src/gui/react_system_status_tab.py"] -->|loads| n_src_gui_web_system_status_tab_js
    n_src_gui_web_system_status_tab_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
```

### src/gui/web/table_cells.js

Loaded by 6. Used by 15. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_table_cells_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_table_cells_js
    n_src_gui_paper_paper_react_bot_wizard_py["src/gui/paper/paper_react_bot_wizard.py"] -->|loads| n_src_gui_web_table_cells_js
    n_src_gui_react_bot_wizard_py["src/gui/react_bot_wizard.py"] -->|loads| n_src_gui_web_table_cells_js
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] -->|loads| n_src_gui_web_table_cells_js
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] -->|loads| n_src_gui_web_table_cells_js
    n_src_gui_web_api_tester_tab_js["src/gui/web/api_tester_tab.js"] --> n_src_gui_web_table_cells_js
    n_src_gui_web_bot_status_table_js["src/gui/web/bot_status_table.js"] --> n_src_gui_web_table_cells_js
    n_src_gui_web_bot_swarm_settings_tab_js["src/gui/web/bot_swarm_settings_tab.js"] --> n_src_gui_web_table_cells_js
    n_src_gui_web_bot_wizard_js["src/gui/web/bot_wizard.js"] --> n_src_gui_web_table_cells_js
    n_src_gui_web_extractor_bot_table_js["src/gui/web/extractor_bot_table.js"] --> n_src_gui_web_table_cells_js
    n_src_gui_web_fold_chrome_js["src/gui/web/fold_chrome.js"] --> n_src_gui_web_table_cells_js
    n_src_gui_web_fold_tokens_js["src/gui/web/fold_tokens.js"] --> n_src_gui_web_table_cells_js
    n_src_gui_web_fold_tranches_tab_js["src/gui/web/fold_tranches_tab.js"] --> n_src_gui_web_table_cells_js
    n_src_gui_web_journal_tab_js["src/gui/web/journal_tab.js"] --> n_src_gui_web_table_cells_js
    n_src_gui_web_phantom_bots_tab_js["src/gui/web/phantom_bots_tab.js"] --> n_src_gui_web_table_cells_js
    n_src_gui_web_positions_held_js["src/gui/web/positions_held.js"] --> n_src_gui_web_table_cells_js
    n_src_gui_web_preflight_check_js["src/gui/web/preflight_check.js"] --> n_src_gui_web_table_cells_js
    n_src_gui_web_settings_dialog_js["src/gui/web/settings_dialog.js"] --> n_src_gui_web_table_cells_js
    n_src_gui_web_sim_stack_tranches_tab_js["src/gui/web/sim_stack_tranches_tab.js"] --> n_src_gui_web_table_cells_js
    n_src_gui_web_stack_tranches_tab_js["src/gui/web/stack_tranches_tab.js"] --> n_src_gui_web_table_cells_js
    n_src_gui_web_table_cells_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_table_cells_js --> n_src_gui_web_theme_engine_js["src/gui/web/theme_engine.js"]
```

### src/gui/web/theme_engine.js

Loaded by 11. Used by 5. Uses 1.

```mermaid
flowchart LR
    n_src_gui_web_theme_engine_js["src/gui/web/theme_engine.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_theme_engine_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_theme_engine_js
    n_src_gui_paper_paper_react_bot_wizard_py["src/gui/paper/paper_react_bot_wizard.py"] -->|loads| n_src_gui_web_theme_engine_js
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] -->|loads| n_src_gui_web_theme_engine_js
    n_src_gui_react_alerts_tab_py["src/gui/react_alerts_tab.py"] -->|loads| n_src_gui_web_theme_engine_js
    n_src_gui_react_bot_wizard_py["src/gui/react_bot_wizard.py"] -->|loads| n_src_gui_web_theme_engine_js
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] -->|loads| n_src_gui_web_theme_engine_js
    n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"] -->|loads| n_src_gui_web_theme_engine_js
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] -->|loads| n_src_gui_web_theme_engine_js
    n_src_gui_simulator_sim_react_bot_wizard_py["src/gui/simulator/sim_react_bot_wizard.py"] -->|loads| n_src_gui_web_theme_engine_js
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] -->|loads| n_src_gui_web_theme_engine_js
    n_src_gui_web_dashboard_stat_card_js["src/gui/web/dashboard_stat_card.js"] --> n_src_gui_web_theme_engine_js
    n_src_gui_web_paper_table_cells_js["src/gui/web/paper_table_cells.js"] --> n_src_gui_web_theme_engine_js
    n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"] --> n_src_gui_web_theme_engine_js
    n_src_gui_web_sim_table_cells_js["src/gui/web/sim_table_cells.js"] --> n_src_gui_web_theme_engine_js
    n_src_gui_web_table_cells_js["src/gui/web/table_cells.js"] --> n_src_gui_web_theme_engine_js
    n_src_gui_web_theme_engine_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
```

### src/gui/web/trade_charts_tab.js

Loaded by 3. Used by 0. Uses 4.

```mermaid
flowchart LR
    n_src_gui_web_trade_charts_tab_js["src/gui/web/trade_charts_tab.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_trade_charts_tab_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_trade_charts_tab_js
    n_src_gui_react_charts_tab_py["src/gui/react_charts_tab.py"] -->|loads| n_src_gui_web_trade_charts_tab_js
    n_src_gui_web_trade_charts_tab_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_trade_charts_tab_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_trade_charts_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_trade_charts_tab_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/trading_tab.js

Loaded by 3. Used by 0. Uses 7.

```mermaid
flowchart LR
    n_src_gui_web_trading_tab_js["src/gui/web/trading_tab.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_trading_tab_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_trading_tab_js
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] -->|loads| n_src_gui_web_trading_tab_js
    n_src_gui_web_trading_tab_js --> n_desktop_renderer_panel_host_js["desktop/renderer/panel_host.js"]
    n_src_gui_web_trading_tab_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_trading_tab_js --> n_src_gui_web_exchange_tab_js["src/gui/web/exchange_tab.js"]
    n_src_gui_web_trading_tab_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_trading_tab_js --> n_src_gui_web_indicator_panel_js["src/gui/web/indicator_panel.js"]
    n_src_gui_web_trading_tab_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
    n_src_gui_web_trading_tab_js --> n_src_gui_web_status_log_js["src/gui/web/status_log.js"]
```

### src/gui/web/tradingview_chart.js

Loaded by 1. Used by 0. Uses 2.

```mermaid
flowchart LR
    n_src_gui_web_tradingview_chart_js["src/gui/web/tradingview_chart.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_tradingview_chart_js
    n_src_gui_web_tradingview_chart_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_tradingview_chart_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```

### src/gui/web/usb_auth_widget.js

Loaded by 1. Used by 0. Uses 1.

```mermaid
flowchart LR
    n_src_gui_web_usb_auth_widget_js["src/gui/web/usb_auth_widget.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_usb_auth_widget_js
    n_src_gui_web_usb_auth_widget_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
```

### src/gui/web/vendor/lightweight-charts.standalone.production.js

Loaded by 2. Used by 0. Uses 0.

```mermaid
flowchart LR
    n_src_gui_web_vendor_lightweight_charts_standalone_production_js["src/gui/web/vendor/lightweight-charts.standalone.production.js"]
    n_src_gui_main_tabs_tradingview_chart_surface_py["src/gui/main_tabs/tradingview_chart_surface.py"] -->|loads| n_src_gui_web_vendor_lightweight_charts_standalone_production_js
    n_src_gui_tradingview_chart_py["src/gui/tradingview_chart.py"] -->|loads| n_src_gui_web_vendor_lightweight_charts_standalone_production_js
```

### src/gui/web/vendor/react-dom.production.min.js

Loaded by 29. Used by 0. Uses 0.

```mermaid
flowchart LR
    n_src_gui_web_vendor_react_dom_production_min_js["src/gui/web/vendor/react-dom.production.min.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_main_tabs_react_history_panel_surface_py["src/gui/main_tabs/react_history_panel_surface.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_paper_paper_react_bot_wizard_py["src/gui/paper/paper_react_bot_wizard.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_alerts_tab_py["src/gui/react_alerts_tab.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_bot_wizard_py["src/gui/react_bot_wizard.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_buy_confirmation_py["src/gui/react_buy_confirmation.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_charts_tab_py["src/gui/react_charts_tab.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_console_tab_py["src/gui/react_console_tab.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_dashboard_stat_card_py["src/gui/react_dashboard_stat_card.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_empty_tab_py["src/gui/react_empty_tab.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_fleet_menu_py["src/gui/react_fleet_menu.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_history_tab_py["src/gui/react_history_tab.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_main_window_py["src/gui/react_main_window.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_market_inspector_tab_py["src/gui/react_market_inspector_tab.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_settings_dialog_py["src/gui/react_settings_dialog.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_spendable_profits_py["src/gui/react_spendable_profits.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_start_all_progress_py["src/gui/react_start_all_progress.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_system_status_tab_py["src/gui/react_system_status_tab.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_react_venue_tree_py["src/gui/react_venue_tree.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_simulator_sim_react_bot_wizard_py["src/gui/simulator/sim_react_bot_wizard.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] -->|loads| n_src_gui_web_vendor_react_dom_production_min_js
```

### src/gui/web/vendor/react.production.min.js

Loaded by 29. Used by 0. Uses 0.

```mermaid
flowchart LR
    n_src_gui_web_vendor_react_production_min_js["src/gui/web/vendor/react.production.min.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_main_tabs_react_history_panel_surface_py["src/gui/main_tabs/react_history_panel_surface.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_paper_paper_react_bot_wizard_py["src/gui/paper/paper_react_bot_wizard.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_alerts_tab_py["src/gui/react_alerts_tab.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_bot_live_settings_py["src/gui/react_bot_live_settings.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_bot_wizard_py["src/gui/react_bot_wizard.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_buy_confirmation_py["src/gui/react_buy_confirmation.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_charts_tab_py["src/gui/react_charts_tab.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_console_tab_py["src/gui/react_console_tab.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_dashboard_stat_card_py["src/gui/react_dashboard_stat_card.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_empty_tab_py["src/gui/react_empty_tab.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_exchange_tab_py["src/gui/react_exchange_tab.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_fleet_menu_py["src/gui/react_fleet_menu.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_history_panel_py["src/gui/react_history_panel.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_history_tab_py["src/gui/react_history_tab.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_main_window_py["src/gui/react_main_window.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_market_inspector_tab_py["src/gui/react_market_inspector_tab.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_settings_dialog_py["src/gui/react_settings_dialog.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_spendable_profits_py["src/gui/react_spendable_profits.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_start_all_progress_py["src/gui/react_start_all_progress.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_system_status_tab_py["src/gui/react_system_status_tab.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_trading_tab_py["src/gui/react_trading_tab.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_react_venue_tree_py["src/gui/react_venue_tree.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_simulator_sim_react_bot_detail_py["src/gui/simulator/sim_react_bot_detail.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_simulator_sim_react_bot_wizard_py["src/gui/simulator/sim_react_bot_wizard.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
    n_src_gui_simulator_sim_react_trading_tab_py["src/gui/simulator/sim_react_trading_tab.py"] -->|loads| n_src_gui_web_vendor_react_production_min_js
```

### src/gui/web/venue_tree.js

Loaded by 1. Used by 0. Uses 0.

```mermaid
flowchart LR
    n_src_gui_web_venue_tree_js["src/gui/web/venue_tree.js"]
    n_src_gui_react_venue_tree_py["src/gui/react_venue_tree.py"] -->|loads| n_src_gui_web_venue_tree_js
```

### src/gui/web/visualizer_themes.js

Loaded by 2. Used by 1. Uses 0.

```mermaid
flowchart LR
    n_src_gui_web_visualizer_themes_js["src/gui/web/visualizer_themes.js"]
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_visualizer_themes_js
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] -->|loads| n_src_gui_web_visualizer_themes_js
    n_src_gui_web_bot_visualizer_js["src/gui/web/bot_visualizer.js"] --> n_src_gui_web_visualizer_themes_js
```

### src/gui/web/wire_canvas.js

Loaded by 3. Used by 1. Uses 4.

```mermaid
flowchart LR
    n_src_gui_web_wire_canvas_js["src/gui/web/wire_canvas.js"]
    n_desktop_renderer_index_html["desktop/renderer/index.html"] -->|loads| n_src_gui_web_wire_canvas_js
    n_desktop_renderer_module_manifest_js["desktop/renderer/module_manifest.js"] -->|loads| n_src_gui_web_wire_canvas_js
    n_src_gui_react_bot_swarm_tab_py["src/gui/react_bot_swarm_tab.py"] -->|loads| n_src_gui_web_wire_canvas_js
    n_src_gui_web_bot_visualizer_js["src/gui/web/bot_visualizer.js"] --> n_src_gui_web_wire_canvas_js
    n_src_gui_web_wire_canvas_js --> n_src_gui_web_bot_visualizer_js["src/gui/web/bot_visualizer.js"]
    n_src_gui_web_wire_canvas_js --> n_src_gui_web_design_tokens_js["src/gui/web/design_tokens.js"]
    n_src_gui_web_wire_canvas_js --> n_src_gui_web_header_strip_js["src/gui/web/header_strip.js"]
    n_src_gui_web_wire_canvas_js --> n_src_gui_web_shared_widgets_js["src/gui/web/shared_widgets.js"]
```
