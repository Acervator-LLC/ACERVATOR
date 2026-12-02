# Structure Map of src/gui/visualizer

Reference. One chart for each of the 8 Python modules in `src/gui/visualizer/`.
An arrow from A to B means that A imports B.
The modules that import a module are on its left.
The modules it imports are on its right.
An arrow marked runs comes from a command the manual documents, or from a deploy script.
[The contents page](../18-program-structure.md) names the command that draws this page.

## src/gui/visualizer/__init__.py

Imported by 3. Imports 0.

```mermaid
flowchart LR
    n_src_gui_visualizer___init___py["src/gui/visualizer/__init__.py"]
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_gui_visualizer___init___py
    n_src_gui_main_tabs_bot_node_surface_py["src/gui/main_tabs/bot_node_surface.py"] --> n_src_gui_visualizer___init___py
    n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"] --> n_src_gui_visualizer___init___py
```

## src/gui/visualizer/bot_node.py

Imported by 1. Imports 12.

```mermaid
flowchart LR
    n_src_gui_visualizer_bot_node_py["src/gui/visualizer/bot_node.py"]
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_gui_visualizer_bot_node_py
    n_src_gui_visualizer_bot_node_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_visualizer_bot_node_py --> n_src_core_fmt_py["src/core/fmt.py"]
    n_src_gui_visualizer_bot_node_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_gui_visualizer_bot_node_py --> n_src_exchange_history_store_py["src/exchange/history_store.py"]
    n_src_gui_visualizer_bot_node_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_visualizer_bot_node_py --> n_src_gui_main_tabs_bot_node_surface_py["src/gui/main_tabs/bot_node_surface.py"]
    n_src_gui_visualizer_bot_node_py --> n_src_gui_main_tabs_bot_status_table_surface_py["src/gui/main_tabs/bot_status_table_surface.py"]
    n_src_gui_visualizer_bot_node_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_visualizer_bot_node_py --> n_src_gui_visualizer_growth_stage_py["src/gui/visualizer/growth_stage.py"]
    n_src_gui_visualizer_bot_node_py --> n_src_gui_visualizer_particle_py["src/gui/visualizer/particle.py"]
    n_src_gui_visualizer_bot_node_py --> n_src_gui_visualizer_privacy_py["src/gui/visualizer/privacy.py"]
    n_src_gui_visualizer_bot_node_py --> n_src_gui_visualizer_themes_py["src/gui/visualizer/themes.py"]
```

## src/gui/visualizer/growth_stage.py

Imported by 4. Imports 3.

```mermaid
flowchart LR
    n_src_gui_visualizer_growth_stage_py["src/gui/visualizer/growth_stage.py"]
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_gui_visualizer_growth_stage_py
    n_src_gui_main_tabs_bot_node_surface_py["src/gui/main_tabs/bot_node_surface.py"] --> n_src_gui_visualizer_growth_stage_py
    n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"] --> n_src_gui_visualizer_growth_stage_py
    n_src_gui_visualizer_bot_node_py["src/gui/visualizer/bot_node.py"] --> n_src_gui_visualizer_growth_stage_py
    n_src_gui_visualizer_growth_stage_py --> n_src_gui_theme_engine_py["src/gui/theme_engine.py"]
    n_src_gui_visualizer_growth_stage_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_visualizer_growth_stage_py --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
```

## src/gui/visualizer/particle.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_gui_visualizer_particle_py["src/gui/visualizer/particle.py"]
    n_src_gui_visualizer_bot_node_py["src/gui/visualizer/bot_node.py"] --> n_src_gui_visualizer_particle_py
```

## src/gui/visualizer/privacy.py

Imported by 2. Imports 2.

```mermaid
flowchart LR
    n_src_gui_visualizer_privacy_py["src/gui/visualizer/privacy.py"]
    n_src_gui_visualizer_bot_node_py["src/gui/visualizer/bot_node.py"] --> n_src_gui_visualizer_privacy_py
    n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"] --> n_src_gui_visualizer_privacy_py
    n_src_gui_visualizer_privacy_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_visualizer_privacy_py --> n_src_core_privacy_mask_registry_py["src/core/privacy_mask_registry.py"]
```

## src/gui/visualizer/quick_routing.py

Imported by 1. Imports 15.

```mermaid
flowchart LR
    n_src_gui_visualizer_quick_routing_py["src/gui/visualizer/quick_routing.py"]
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_gui_visualizer_quick_routing_py
    n_src_gui_visualizer_quick_routing_py --> n_src___init___py["src/__init__.py"]
    n_src_gui_visualizer_quick_routing_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_gui_visualizer_quick_routing_py --> n_src_core_event_bus_py["src/core/event_bus.py"]
    n_src_gui_visualizer_quick_routing_py --> n_src_core_state_manager_py["src/core/state_manager.py"]
    n_src_gui_visualizer_quick_routing_py --> n_src_gui___init___py["src/gui/__init__.py"]
    n_src_gui_visualizer_quick_routing_py --> n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"]
    n_src_gui_visualizer_quick_routing_py --> n_src_gui_design_system_py["src/gui/design_system.py"]
    n_src_gui_visualizer_quick_routing_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_visualizer_quick_routing_py --> n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"]
    n_src_gui_visualizer_quick_routing_py --> n_src_gui_main_tabs_quick_routing_surface_py["src/gui/main_tabs/quick_routing_surface.py"]
    n_src_gui_visualizer_quick_routing_py --> n_src_gui_tooltips_py["src/gui/tooltips.py"]
    n_src_gui_visualizer_quick_routing_py --> n_src_gui_visualizer_privacy_py["src/gui/visualizer/privacy.py"]
    n_src_gui_visualizer_quick_routing_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_gui_visualizer_quick_routing_py --> n_src_trading_dynamic_rewire_py["src/trading/dynamic_rewire.py"]
    n_src_gui_visualizer_quick_routing_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
```

## src/gui/visualizer/themes.py

Imported by 3. Imports 0.

```mermaid
flowchart LR
    n_src_gui_visualizer_themes_py["src/gui/visualizer/themes.py"]
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_gui_visualizer_themes_py
    n_src_gui_visualizer_bot_node_py["src/gui/visualizer/bot_node.py"] --> n_src_gui_visualizer_themes_py
    n_src_gui_visualizer_wire_canvas_py["src/gui/visualizer/wire_canvas.py"] --> n_src_gui_visualizer_themes_py
```

## src/gui/visualizer/wire_canvas.py

Imported by 1. Imports 5.

```mermaid
flowchart LR
    n_src_gui_visualizer_wire_canvas_py["src/gui/visualizer/wire_canvas.py"]
    n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"] --> n_src_gui_visualizer_wire_canvas_py
    n_src_gui_visualizer_wire_canvas_py --> n_src_gui_bot_visualizer_py["src/gui/bot_visualizer.py"]
    n_src_gui_visualizer_wire_canvas_py --> n_src_gui_main_tabs___init___py["src/gui/main_tabs/__init__.py"]
    n_src_gui_visualizer_wire_canvas_py --> n_src_gui_main_tabs_bot_visualizer_surface_py["src/gui/main_tabs/bot_visualizer_surface.py"]
    n_src_gui_visualizer_wire_canvas_py --> n_src_gui_main_tabs_wire_canvas_surface_py["src/gui/main_tabs/wire_canvas_surface.py"]
    n_src_gui_visualizer_wire_canvas_py --> n_src_gui_visualizer_themes_py["src/gui/visualizer/themes.py"]
```
