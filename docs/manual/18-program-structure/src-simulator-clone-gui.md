# Structure Map of src/simulator/clone/gui

Reference. One chart for each of the 7 Python modules in `src/simulator/clone/gui/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/simulator/clone/gui/__init__.py

Imported by 4. Imports 0.

```mermaid
flowchart LR
    n_src_simulator_clone_gui___init___py["src/simulator/clone/gui/__init__.py"]
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py["src/simulator/clone/gui/main_tabs/native_chart_surface.py"] --> n_src_simulator_clone_gui___init___py
    n_src_simulator_clone_gui_native_chart_py["src/simulator/clone/gui/native_chart.py"] --> n_src_simulator_clone_gui___init___py
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src_simulator_clone_gui___init___py
    n_src_simulator_clone_trading_ata_venue_folders_py["src/simulator/clone/trading/ata_venue_folders.py"] --> n_src_simulator_clone_gui___init___py
```

### src/simulator/clone/gui/color_alpha.py

Imported by 2. Imports 0.

```mermaid
flowchart LR
    n_src_simulator_clone_gui_color_alpha_py["src/simulator/clone/gui/color_alpha.py"]
    n_src_simulator_clone_gui_design_system_py["src/simulator/clone/gui/design_system.py"] --> n_src_simulator_clone_gui_color_alpha_py
    n_src_simulator_clone_gui_theme_engine_py["src/simulator/clone/gui/theme_engine.py"] --> n_src_simulator_clone_gui_color_alpha_py
```

### src/simulator/clone/gui/descriptions.py

Imported by 1. Imports 0.

```mermaid
flowchart LR
    n_src_simulator_clone_gui_descriptions_py["src/simulator/clone/gui/descriptions.py"]
    n_src_simulator_clone_gui_tooltips_py["src/simulator/clone/gui/tooltips.py"] --> n_src_simulator_clone_gui_descriptions_py
```

### src/simulator/clone/gui/design_system.py

Imported by 2. Imports 1.

```mermaid
flowchart LR
    n_src_simulator_clone_gui_design_system_py["src/simulator/clone/gui/design_system.py"]
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py["src/simulator/clone/gui/main_tabs/native_chart_surface.py"] --> n_src_simulator_clone_gui_design_system_py
    n_src_simulator_clone_gui_native_chart_py["src/simulator/clone/gui/native_chart.py"] --> n_src_simulator_clone_gui_design_system_py
    n_src_simulator_clone_gui_design_system_py --> n_src_simulator_clone_gui_color_alpha_py["src/simulator/clone/gui/color_alpha.py"]
```

### src/simulator/clone/gui/native_chart.py

Imported by 2. Imports 18.

```mermaid
flowchart LR
    n_src_simulator_clone_gui_native_chart_py["src/simulator/clone/gui/native_chart.py"]
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src_simulator_clone_gui_native_chart_py
    n_src_simulator_clone_trading_ata_venue_folders_py["src/simulator/clone/trading/ata_venue_folders.py"] --> n_src_simulator_clone_gui_native_chart_py
    n_src_simulator_clone_gui_native_chart_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_gui_native_chart_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_gui_native_chart_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_gui_native_chart_py --> n_src_simulator_clone__variant_py["src/simulator/clone/_variant.py"]
    n_src_simulator_clone_gui_native_chart_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
    n_src_simulator_clone_gui_native_chart_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_gui_native_chart_py --> n_src_simulator_clone_core_signal_contract_py["src/simulator/clone/core/signal_contract.py"]
    n_src_simulator_clone_gui_native_chart_py --> n_src_simulator_clone_exchange___init___py["src/simulator/clone/exchange/__init__.py"]
    n_src_simulator_clone_gui_native_chart_py --> n_src_simulator_clone_exchange_timeframes_py["src/simulator/clone/exchange/timeframes.py"]
    n_src_simulator_clone_gui_native_chart_py --> n_src_simulator_clone_gui___init___py["src/simulator/clone/gui/__init__.py"]
    n_src_simulator_clone_gui_native_chart_py --> n_src_simulator_clone_gui_design_system_py["src/simulator/clone/gui/design_system.py"]
    n_src_simulator_clone_gui_native_chart_py --> n_src_simulator_clone_gui_main_tabs___init___py["src/simulator/clone/gui/main_tabs/__init__.py"]
    n_src_simulator_clone_gui_native_chart_py --> n_src_simulator_clone_gui_main_tabs_native_chart_surface_py["src/simulator/clone/gui/main_tabs/native_chart_surface.py"]
    n_src_simulator_clone_gui_native_chart_py --> n_src_simulator_clone_gui_theme_engine_py["src/simulator/clone/gui/theme_engine.py"]
    n_src_simulator_clone_gui_native_chart_py --> n_src_simulator_clone_gui_tooltips_py["src/simulator/clone/gui/tooltips.py"]
    n_src_simulator_clone_gui_native_chart_py --> n_src_simulator_clone_trading___init___py["src/simulator/clone/trading/__init__.py"]
    n_src_simulator_clone_gui_native_chart_py --> n_src_simulator_clone_trading_band_touch_py["src/simulator/clone/trading/band_touch.py"]
    n_src_simulator_clone_gui_native_chart_py --> n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"]
```

### src/simulator/clone/gui/theme_engine.py

Imported by 2. Imports 4.

```mermaid
flowchart LR
    n_src_simulator_clone_gui_theme_engine_py["src/simulator/clone/gui/theme_engine.py"]
    n_src_simulator_clone_gui_native_chart_py["src/simulator/clone/gui/native_chart.py"] --> n_src_simulator_clone_gui_theme_engine_py
    n_src_simulator_clone_gui_tooltips_py["src/simulator/clone/gui/tooltips.py"] --> n_src_simulator_clone_gui_theme_engine_py
    n_src_simulator_clone_gui_theme_engine_py --> n_src_simulator_clone_core___init___py["src/simulator/clone/core/__init__.py"]
    n_src_simulator_clone_gui_theme_engine_py --> n_src_simulator_clone_core_contrast_py["src/simulator/clone/core/contrast.py"]
    n_src_simulator_clone_gui_theme_engine_py --> n_src_simulator_clone_core_settings_py["src/simulator/clone/core/settings.py"]
    n_src_simulator_clone_gui_theme_engine_py --> n_src_simulator_clone_gui_color_alpha_py["src/simulator/clone/gui/color_alpha.py"]
```

### src/simulator/clone/gui/tooltips.py

Imported by 1. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_clone_gui_tooltips_py["src/simulator/clone/gui/tooltips.py"]
    n_src_simulator_clone_gui_native_chart_py["src/simulator/clone/gui/native_chart.py"] --> n_src_simulator_clone_gui_tooltips_py
    n_src_simulator_clone_gui_tooltips_py --> n_src_simulator_clone_gui_descriptions_py["src/simulator/clone/gui/descriptions.py"]
    n_src_simulator_clone_gui_tooltips_py --> n_src_simulator_clone_gui_theme_engine_py["src/simulator/clone/gui/theme_engine.py"]
```
