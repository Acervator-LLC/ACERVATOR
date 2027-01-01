# Structure Map of src

Reference. One chart for each of the 3 Python modules in `src/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/__init__.py

Imported by 8. Imports 1. Run by 1.

```mermaid
flowchart LR
    n_src___init___py["src/__init__.py"]
    n_an_import_of_any_module_in_src_["an import of any module in src/"] -->|runs| n_src___init___py
    n_main_py["main.py"] --> n_src___init___py
    n_src_gui_main_tabs_main_window_surface_py["src/gui/main_tabs/main_window_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_splash_screen_surface_py["src/gui/main_tabs/splash_screen_surface.py"] --> n_src___init___py
    n_src_gui_main_tabs_stock_main_window_surface_py["src/gui/main_tabs/stock_main_window_surface.py"] --> n_src___init___py
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src___init___py
    n_src_simulator_parity_report_py["src/simulator/parity_report.py"] --> n_src___init___py
    n_src_trading_bot_container_py["src/trading/bot_container.py"] --> n_src___init___py
    n_src_trading_live_monitor_py["src/trading/live_monitor.py"] --> n_src___init___py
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
