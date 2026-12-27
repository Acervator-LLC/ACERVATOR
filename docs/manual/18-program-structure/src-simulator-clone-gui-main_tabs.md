# Structure Map of src/simulator/clone/gui/main_tabs

Reference. One chart for each of the 2 Python modules in `src/simulator/clone/gui/main_tabs/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/simulator/clone/gui/main_tabs/__init__.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_simulator_clone_gui_main_tabs___init___py["src/simulator/clone/gui/main_tabs/__init__.py"]
    n_src_simulator_clone_gui_native_chart_py["src/simulator/clone/gui/native_chart.py"] --> n_src_simulator_clone_gui_main_tabs___init___py
```

### src/simulator/clone/gui/main_tabs/native_chart_surface.py

Imported by 1. Imports 14.

```mermaid
flowchart LR
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py["src/simulator/clone/gui/main_tabs/native_chart_surface.py"]
    n_src_simulator_clone_gui_native_chart_py["src/simulator/clone/gui/native_chart.py"] --> n_src_simulator_clone_gui_main_tabs_native_chart_surface_py
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py --> n_src_simulator_clone_exchange_timeframes_py["src/simulator/clone/exchange/timeframes.py"]
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py --> n_src_simulator_clone_gui___init___py["src/simulator/clone/gui/__init__.py"]
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py --> n_src_simulator_clone_gui_design_system_py["src/simulator/clone/gui/design_system.py"]
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py --> n_src_simulator_clone_trading___init___py["src/simulator/clone/trading/__init__.py"]
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py --> n_src_simulator_clone_trading_container___init___py["src/simulator/clone/trading/container/__init__.py"]
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py --> n_src_simulator_clone_trading_container_config_py["src/simulator/clone/trading/container/config.py"]
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py --> n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"]
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py --> n_src_simulator_clone_trading_indicators_zscore_py["src/simulator/clone/trading/indicators/zscore.py"]
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
```
