# Structure Map of src/paper

Reference. One chart for each of the 12 Python modules in `src/paper/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/paper/__init__.py

Imported by 13. Imports 0.

```mermaid
flowchart LR
    n_src_paper___init___py["src/paper/__init__.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_paper___init___py
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_paper___init___py
    n_src_gui_paper_paper_bot_wizard_surface_py["src/gui/paper/paper_bot_wizard_surface.py"] --> n_src_paper___init___py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_paper___init___py
    n_src_gui_paper_paper_positions_held_tab_py["src/gui/paper/paper_positions_held_tab.py"] --> n_src_paper___init___py
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] --> n_src_paper___init___py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_paper___init___py
    n_src_gui_paper_paper_settings_tab_py["src/gui/paper/paper_settings_tab.py"] --> n_src_paper___init___py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_paper___init___py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_paper___init___py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_paper___init___py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_paper___init___py
    n_tests_conftest_py["tests/conftest.py"] --> n_src_paper___init___py
```

### src/paper/fake_balance.py

Imported by 4. Imports 5.

```mermaid
flowchart LR
    n_src_paper_fake_balance_py["src/paper/fake_balance.py"]
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_paper_fake_balance_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_paper_fake_balance_py
    n_src_paper_paper_log_py["src/paper/paper_log.py"] --> n_src_paper_fake_balance_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_paper_fake_balance_py
    n_src_paper_fake_balance_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_paper_fake_balance_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_paper_fake_balance_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_paper_fake_balance_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_paper_fake_balance_py --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
```

### src/paper/fleet_source.py

Imported by 11. Imports 21.

```mermaid
flowchart LR
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"]
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_paper_fleet_source_py
    n_src_gui_paper_paper_bot_wizard_surface_py["src/gui/paper/paper_bot_wizard_surface.py"] --> n_src_paper_fleet_source_py
    n_src_gui_paper_paper_fold_tranches_tab_py["src/gui/paper/paper_fold_tranches_tab.py"] --> n_src_paper_fleet_source_py
    n_src_gui_paper_paper_positions_held_tab_py["src/gui/paper/paper_positions_held_tab.py"] --> n_src_paper_fleet_source_py
    n_src_gui_paper_paper_react_bot_detail_py["src/gui/paper/paper_react_bot_detail.py"] --> n_src_paper_fleet_source_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_paper_fleet_source_py
    n_src_gui_paper_paper_settings_tab_py["src/gui/paper/paper_settings_tab.py"] --> n_src_paper_fleet_source_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_paper_fleet_source_py
    n_src_paper_paper_bot_manager_py["src/paper/paper_bot_manager.py"] --> n_src_paper_fleet_source_py
    n_src_paper_paper_bot_view_py["src/paper/paper_bot_view.py"] --> n_src_paper_fleet_source_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_paper_fleet_source_py
    n_src_paper_fleet_source_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_paper_fleet_source_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_paper_fleet_source_py --> n_src_core_log_paths_py["src/core/log_paths.py"]
    n_src_paper_fleet_source_py --> n_src_core_state_manager_py["src/core/state_manager.py"]
    n_src_paper_fleet_source_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_paper_fleet_source_py --> n_src_exchange_timeframes_py["src/exchange/timeframes.py"]
    n_src_paper_fleet_source_py --> n_src_paper_live_feed_source_py["src/paper/live_feed_source.py"]
    n_src_paper_fleet_source_py --> n_src_paper_paper_paths_py["src/paper/paper_paths.py"]
    n_src_paper_fleet_source_py --> n_src_paper_paper_wire_py["src/paper/paper_wire.py"]
    n_src_paper_fleet_source_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_paper_fleet_source_py --> n_src_trading_ata_spm_py["src/trading/ata_spm.py"]
    n_src_paper_fleet_source_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_paper_fleet_source_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_paper_fleet_source_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_paper_fleet_source_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_paper_fleet_source_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_paper_fleet_source_py --> n_src_trading_scrumming_target_ramp_py["src/trading/scrumming/target_ramp.py"]
    n_src_paper_fleet_source_py --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
    n_src_paper_fleet_source_py --> n_src_trading_target_bands_py["src/trading/target_bands.py"]
    n_src_paper_fleet_source_py --> n_src_trading_tranche_budget_py["src/trading/tranche_budget.py"]
    n_src_paper_fleet_source_py --> n_src_trading_wallet_reservations_py["src/trading/wallet_reservations.py"]
```

### src/paper/live_feed_source.py

Imported by 4. Imports 3.

```mermaid
flowchart LR
    n_src_paper_live_feed_source_py["src/paper/live_feed_source.py"]
    n_src_gui_main_window_py["src/gui/main_window.py"] --> n_src_paper_live_feed_source_py
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_paper_live_feed_source_py
    n_src_paper_paper_bot_view_py["src/paper/paper_bot_view.py"] --> n_src_paper_live_feed_source_py
    n_src_paper_paper_exchange_py["src/paper/paper_exchange.py"] --> n_src_paper_live_feed_source_py
    n_src_paper_live_feed_source_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_paper_live_feed_source_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_paper_live_feed_source_py --> n_src_exchange_public_market_py["src/exchange/public_market.py"]
```

### src/paper/paper_bot_manager.py

Imported by 2. Imports 4.

```mermaid
flowchart LR
    n_src_paper_paper_bot_manager_py["src/paper/paper_bot_manager.py"]
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_paper_paper_bot_manager_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_paper_paper_bot_manager_py
    n_src_paper_paper_bot_manager_py --> n_src_paper_fleet_source_py["src/paper/fleet_source.py"]
    n_src_paper_paper_bot_manager_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_paper_paper_bot_manager_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_paper_paper_bot_manager_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
```

### src/paper/paper_bot_view.py

Imported by 3. Imports 9.

```mermaid
flowchart LR
    n_src_paper_paper_bot_view_py["src/paper/paper_bot_view.py"]
    n_src_gui_paper_paper_bot_detail_py["src/gui/paper/paper_bot_detail.py"] --> n_src_paper_paper_bot_view_py
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_paper_paper_bot_view_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_paper_paper_bot_view_py
    n_src_paper_paper_bot_view_py --> n_src_paper_fleet_source_py["src/paper/fleet_source.py"]
    n_src_paper_paper_bot_view_py --> n_src_paper_live_feed_source_py["src/paper/live_feed_source.py"]
    n_src_paper_paper_bot_view_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_paper_paper_bot_view_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_paper_paper_bot_view_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_paper_paper_bot_view_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_paper_paper_bot_view_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_paper_paper_bot_view_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_paper_paper_bot_view_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
```

### src/paper/paper_exchange.py

Imported by 2. Imports 13.

```mermaid
flowchart LR
    n_src_paper_paper_exchange_py["src/paper/paper_exchange.py"]
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_paper_paper_exchange_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_paper_paper_exchange_py
    n_src_paper_paper_exchange_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_paper_paper_exchange_py --> n_src_core_fmt_py["src/core/fmt.py"]
    n_src_paper_paper_exchange_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_paper_paper_exchange_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_paper_paper_exchange_py --> n_src_exchange_data_pool_py["src/exchange/data_pool.py"]
    n_src_paper_paper_exchange_py --> n_src_exchange_market_inspector_fetcher_py["src/exchange/market_inspector_fetcher.py"]
    n_src_paper_paper_exchange_py --> n_src_exchange_public_market_py["src/exchange/public_market.py"]
    n_src_paper_paper_exchange_py --> n_src_paper_live_feed_source_py["src/paper/live_feed_source.py"]
    n_src_paper_paper_exchange_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_paper_paper_exchange_py --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_paper_paper_exchange_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_paper_paper_exchange_py --> n_src_trading_stone_tablets___init___py["src/trading/stone_tablets/__init__.py"]
    n_src_paper_paper_exchange_py --> n_src_trading_stone_tablets_registry_py["src/trading/stone_tablets/registry.py"]
```

### src/paper/paper_log.py

Imported by 1. Imports 9.

```mermaid
flowchart LR
    n_src_paper_paper_log_py["src/paper/paper_log.py"]
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_paper_paper_log_py
    n_src_paper_paper_log_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_paper_paper_log_py --> n_src_exchange_ytd_trade_store_py["src/exchange/ytd_trade_store.py"]
    n_src_paper_paper_log_py --> n_src_paper_fake_balance_py["src/paper/fake_balance.py"]
    n_src_paper_paper_log_py --> n_src_paper_paper_paths_py["src/paper/paper_paths.py"]
    n_src_paper_paper_log_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_paper_paper_log_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_paper_paper_log_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_paper_paper_log_py --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_paper_paper_log_py --> n_src_trading_gate_vocabulary_py["src/trading/gate_vocabulary.py"]
```

### src/paper/paper_options.py

Imported by 3. Imports 6.

```mermaid
flowchart LR
    n_src_paper_paper_options_py["src/paper/paper_options.py"]
    n_src_gui_paper_paper_bot_wizard_surface_py["src/gui/paper/paper_bot_wizard_surface.py"] --> n_src_paper_paper_options_py
    n_src_gui_settings_dialog_py["src/gui/settings_dialog.py"] --> n_src_paper_paper_options_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_paper_paper_options_py
    n_src_paper_paper_options_py --> n_src_core___init___py["src/core/__init__.py"]
    n_src_paper_paper_options_py --> n_src_core_io_utils_py["src/core/io_utils.py"]
    n_src_paper_paper_options_py --> n_src_core_settings_py["src/core/settings.py"]
    n_src_paper_paper_options_py --> n_src_paper_paper_paths_py["src/paper/paper_paths.py"]
    n_src_paper_paper_options_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_paper_paper_options_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
```

### src/paper/paper_paths.py

Imported by 4. Imports 0.

```mermaid
flowchart LR
    n_src_paper_paper_paths_py["src/paper/paper_paths.py"]
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_paper_paper_paths_py
    n_src_paper_paper_log_py["src/paper/paper_log.py"] --> n_src_paper_paper_paths_py
    n_src_paper_paper_options_py["src/paper/paper_options.py"] --> n_src_paper_paper_paths_py
    n_tests_conftest_py["tests/conftest.py"] --> n_src_paper_paper_paths_py
```

### src/paper/paper_run.py

Imported by 3. Imports 33.

```mermaid
flowchart LR
    n_src_paper_paper_run_py["src/paper/paper_run.py"]
    n_src_gui_paper_paper_react_trading_tab_py["src/gui/paper/paper_react_trading_tab.py"] --> n_src_paper_paper_run_py
    n_src_gui_paper_paper_trading_tab_py["src/gui/paper/paper_trading_tab.py"] --> n_src_paper_paper_run_py
    n_src_gui_paper_paper_trading_tab_surface_py["src/gui/paper/paper_trading_tab_surface.py"] --> n_src_paper_paper_run_py
    n_src_paper_paper_run_py --> n_src___init___py["src/__init__.py"]
    n_src_paper_paper_run_py --> n_src_exchange___init___py["src/exchange/__init__.py"]
    n_src_paper_paper_run_py --> n_src_exchange_api_logger_py["src/exchange/api_logger.py"]
    n_src_paper_paper_run_py --> n_src_exchange_base_py["src/exchange/base.py"]
    n_src_paper_paper_run_py --> n_src_exchange_fleet_clock_py["src/exchange/fleet_clock.py"]
    n_src_paper_paper_run_py --> n_src_exchange_market_rules_store_py["src/exchange/market_rules_store.py"]
    n_src_paper_paper_run_py --> n_src_paper___init___py["src/paper/__init__.py"]
    n_src_paper_paper_run_py --> n_src_paper_fake_balance_py["src/paper/fake_balance.py"]
    n_src_paper_paper_run_py --> n_src_paper_fleet_source_py["src/paper/fleet_source.py"]
    n_src_paper_paper_run_py --> n_src_paper_paper_log_py["src/paper/paper_log.py"]
    n_src_paper_paper_run_py --> n_src_paper_paper_options_py["src/paper/paper_options.py"]
    n_src_paper_paper_run_py --> n_src_paper_paper_wire_py["src/paper/paper_wire.py"]
    n_src_paper_paper_run_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_paper_paper_run_py --> n_src_simulator_back_test_py["src/simulator/back_test.py"]
    n_src_paper_paper_run_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_paper_paper_run_py --> n_src_trading_band_touch_py["src/trading/band_touch.py"]
    n_src_paper_paper_run_py --> n_src_trading_bot_variants_py["src/trading/bot_variants.py"]
    n_src_paper_paper_run_py --> n_src_trading_candle_feed_py["src/trading/candle_feed.py"]
    n_src_paper_paper_run_py --> n_src_trading_container___init___py["src/trading/container/__init__.py"]
    n_src_paper_paper_run_py --> n_src_trading_container_config_py["src/trading/container/config.py"]
    n_src_paper_paper_run_py --> n_src_trading_gate_chain_py["src/trading/gate_chain.py"]
    n_src_paper_paper_run_py --> n_src_trading_indicators___init___py["src/trading/indicators/__init__.py"]
    n_src_paper_paper_run_py --> n_src_trading_indicators_bb_proximity_py["src/trading/indicators/bb_proximity.py"]
    n_src_paper_paper_run_py --> n_src_trading_indicators_types_py["src/trading/indicators/types.py"]
    n_src_paper_paper_run_py --> n_src_trading_indicators_zscore_py["src/trading/indicators/zscore.py"]
    n_src_paper_paper_run_py --> n_src_trading_otd_math_py["src/trading/otd_math.py"]
    n_src_paper_paper_run_py --> n_src_trading_phantom_balance_py["src/trading/phantom_balance.py"]
    n_src_paper_paper_run_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_paper_paper_run_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_paper_paper_run_py --> n_src_trading_ta_engine_py["src/trading/ta_engine.py"]
    n_src_paper_paper_run_py --> n_src_trading_vote_boost_py["src/trading/vote_boost.py"]
    n_src_paper_paper_run_py --> n_src_trading_vote_floor_py["src/trading/vote_floor.py"]
    n_src_paper_paper_run_py --> n_src_trading_zone_phase_py["src/trading/zone_phase.py"]
```

### src/paper/paper_wire.py

Imported by 2. Imports 4.

```mermaid
flowchart LR
    n_src_paper_paper_wire_py["src/paper/paper_wire.py"]
    n_src_paper_fleet_source_py["src/paper/fleet_source.py"] --> n_src_paper_paper_wire_py
    n_src_paper_paper_run_py["src/paper/paper_run.py"] --> n_src_paper_paper_wire_py
    n_src_paper_paper_wire_py --> n_src_trading___init___py["src/trading/__init__.py"]
    n_src_paper_paper_wire_py --> n_src_trading_scrumming___init___py["src/trading/scrumming/__init__.py"]
    n_src_paper_paper_wire_py --> n_src_trading_scrumming_sizing_py["src/trading/scrumming/sizing.py"]
    n_src_paper_paper_wire_py --> n_src_trading_smart_wire_py["src/trading/smart_wire.py"]
```
