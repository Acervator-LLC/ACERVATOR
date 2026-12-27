# Structure Map of src/simulator/clone/trading/indicators

Reference. One chart for each of the 22 Python modules in `src/simulator/clone/trading/indicators/`, read as [Program Structure Maps](../18-program-structure.md) explains.

### src/simulator/clone/trading/indicators/__init__.py

Imported by 17. Imports 19.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"]
    n_src_simulator_clone_core_notifications_py["src/simulator/clone/core/notifications.py"] --> n_src_simulator_clone_trading_indicators___init___py
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py["src/simulator/clone/gui/main_tabs/native_chart_surface.py"] --> n_src_simulator_clone_trading_indicators___init___py
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone_trading_indicators___init___py
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src_simulator_clone_trading_indicators___init___py
    n_src_simulator_clone_trading_band_touch_py["src/simulator/clone/trading/band_touch.py"] --> n_src_simulator_clone_trading_indicators___init___py
    n_src_simulator_clone_trading_candle_feed_py["src/simulator/clone/trading/candle_feed.py"] --> n_src_simulator_clone_trading_indicators___init___py
    n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"] --> n_src_simulator_clone_trading_indicators___init___py
    n_src_simulator_clone_trading_market_cycles_py["src/simulator/clone/trading/market_cycles.py"] --> n_src_simulator_clone_trading_indicators___init___py
    n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"] --> n_src_simulator_clone_trading_indicators___init___py
    n_src_simulator_clone_trading_scrumming_shadow_py["src/simulator/clone/trading/scrumming/shadow.py"] --> n_src_simulator_clone_trading_indicators___init___py
    n_src_simulator_clone_trading_scrumming_state_io_py["src/simulator/clone/trading/scrumming/state_io.py"] --> n_src_simulator_clone_trading_indicators___init___py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_indicators___init___py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_indicators___init___py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators___init___py
    n_src_simulator_clone_trading_ta_signal_provider_py["src/simulator/clone/trading/ta_signal_provider.py"] --> n_src_simulator_clone_trading_indicators___init___py
    n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"] --> n_src_simulator_clone_trading_indicators___init___py
    n_src_simulator_clone_trading_vote_floor_py["src/simulator/clone/trading/vote_floor.py"] --> n_src_simulator_clone_trading_indicators___init___py
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_adx_py["src/simulator/clone/trading/indicators/adx.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_atr_py["src/simulator/clone/trading/indicators/atr.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_bb_proximity_py["src/simulator/clone/trading/indicators/bb_proximity.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_bollinger_py["src/simulator/clone/trading/indicators/bollinger.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_fvg_py["src/simulator/clone/trading/indicators/fvg.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_heikin_ashi_py["src/simulator/clone/trading/indicators/heikin_ashi.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_ichimoku_py["src/simulator/clone/trading/indicators/ichimoku.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_kaufman_er_py["src/simulator/clone/trading/indicators/kaufman_er.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_landing_strip_py["src/simulator/clone/trading/indicators/landing_strip.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_macd_py["src/simulator/clone/trading/indicators/macd.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_macd_taper_py["src/simulator/clone/trading/indicators/macd_taper.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_rsi_py["src/simulator/clone/trading/indicators/rsi.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_slingshot_py["src/simulator/clone/trading/indicators/slingshot.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_stochastic_rsi_py["src/simulator/clone/trading/indicators/stochastic_rsi.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_supertrend_py["src/simulator/clone/trading/indicators/supertrend.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_volume_py["src/simulator/clone/trading/indicators/volume.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_vortex_py["src/simulator/clone/trading/indicators/vortex.py"]
    n_src_simulator_clone_trading_indicators___init___py --> n_src_simulator_clone_trading_indicators_zscore_py["src/simulator/clone/trading/indicators/zscore.py"]
```

### src/simulator/clone/trading/indicators/adx.py

Imported by 3. Imports 3.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_adx_py["src/simulator/clone/trading/indicators/adx.py"]
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_adx_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_adx_py
    n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"] --> n_src_simulator_clone_trading_indicators_adx_py
    n_src_simulator_clone_trading_indicators_adx_py --> n_src_simulator_clone_trading_indicators_exact_quotes_py["src/simulator/clone/trading/indicators/exact_quotes.py"]
    n_src_simulator_clone_trading_indicators_adx_py --> n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"]
    n_src_simulator_clone_trading_indicators_adx_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
```

### src/simulator/clone/trading/indicators/atr.py

Imported by 2. Imports 1.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_atr_py["src/simulator/clone/trading/indicators/atr.py"]
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_atr_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_atr_py
    n_src_simulator_clone_trading_indicators_atr_py --> n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"]
```

### src/simulator/clone/trading/indicators/bb_proximity.py

Imported by 8. Imports 3.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_bb_proximity_py["src/simulator/clone/trading/indicators/bb_proximity.py"]
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone_trading_indicators_bb_proximity_py
    n_src_simulator_clone_trading_band_touch_py["src/simulator/clone/trading/band_touch.py"] --> n_src_simulator_clone_trading_indicators_bb_proximity_py
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_bb_proximity_py
    n_src_simulator_clone_trading_market_cycles_py["src/simulator/clone/trading/market_cycles.py"] --> n_src_simulator_clone_trading_indicators_bb_proximity_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_indicators_bb_proximity_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_bb_proximity_py
    n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"] --> n_src_simulator_clone_trading_indicators_bb_proximity_py
    n_src_simulator_clone_trading_vote_floor_py["src/simulator/clone/trading/vote_floor.py"] --> n_src_simulator_clone_trading_indicators_bb_proximity_py
    n_src_simulator_clone_trading_indicators_bb_proximity_py --> n_src_simulator_clone_trading_indicators_heikin_ashi_py["src/simulator/clone/trading/indicators/heikin_ashi.py"]
    n_src_simulator_clone_trading_indicators_bb_proximity_py --> n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"]
    n_src_simulator_clone_trading_indicators_bb_proximity_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
```

### src/simulator/clone/trading/indicators/bollinger.py

Imported by 6. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_bollinger_py["src/simulator/clone/trading/indicators/bollinger.py"]
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src_simulator_clone_trading_indicators_bollinger_py
    n_src_simulator_clone_trading_band_touch_py["src/simulator/clone/trading/band_touch.py"] --> n_src_simulator_clone_trading_indicators_bollinger_py
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_bollinger_py
    n_src_simulator_clone_trading_market_cycles_py["src/simulator/clone/trading/market_cycles.py"] --> n_src_simulator_clone_trading_indicators_bollinger_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_bollinger_py
    n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"] --> n_src_simulator_clone_trading_indicators_bollinger_py
    n_src_simulator_clone_trading_indicators_bollinger_py --> n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"]
    n_src_simulator_clone_trading_indicators_bollinger_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
```

### src/simulator/clone/trading/indicators/exact_quotes.py

Imported by 4. Imports 1.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_exact_quotes_py["src/simulator/clone/trading/indicators/exact_quotes.py"]
    n_src_simulator_clone_trading_indicators_adx_py["src/simulator/clone/trading/indicators/adx.py"] --> n_src_simulator_clone_trading_indicators_exact_quotes_py
    n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"] --> n_src_simulator_clone_trading_indicators_exact_quotes_py
    n_src_simulator_clone_trading_indicators_supertrend_py["src/simulator/clone/trading/indicators/supertrend.py"] --> n_src_simulator_clone_trading_indicators_exact_quotes_py
    n_src_simulator_clone_trading_indicators_volume_py["src/simulator/clone/trading/indicators/volume.py"] --> n_src_simulator_clone_trading_indicators_exact_quotes_py
    n_src_simulator_clone_trading_indicators_exact_quotes_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
```

### src/simulator/clone/trading/indicators/fvg.py

Imported by 2. Imports 0.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_fvg_py["src/simulator/clone/trading/indicators/fvg.py"]
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_fvg_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_fvg_py
```

### src/simulator/clone/trading/indicators/heikin_ashi.py

Imported by 4. Imports 1.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_heikin_ashi_py["src/simulator/clone/trading/indicators/heikin_ashi.py"]
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_heikin_ashi_py
    n_src_simulator_clone_trading_indicators_bb_proximity_py["src/simulator/clone/trading/indicators/bb_proximity.py"] --> n_src_simulator_clone_trading_indicators_heikin_ashi_py
    n_src_simulator_clone_trading_indicators_landing_strip_py["src/simulator/clone/trading/indicators/landing_strip.py"] --> n_src_simulator_clone_trading_indicators_heikin_ashi_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_heikin_ashi_py
    n_src_simulator_clone_trading_indicators_heikin_ashi_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
```

### src/simulator/clone/trading/indicators/helpers.py

Imported by 15. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"]
    n_src_simulator_clone_trading_band_touch_py["src/simulator/clone/trading/band_touch.py"] --> n_src_simulator_clone_trading_indicators_helpers_py
    n_src_simulator_clone_trading_indicators_adx_py["src/simulator/clone/trading/indicators/adx.py"] --> n_src_simulator_clone_trading_indicators_helpers_py
    n_src_simulator_clone_trading_indicators_atr_py["src/simulator/clone/trading/indicators/atr.py"] --> n_src_simulator_clone_trading_indicators_helpers_py
    n_src_simulator_clone_trading_indicators_bb_proximity_py["src/simulator/clone/trading/indicators/bb_proximity.py"] --> n_src_simulator_clone_trading_indicators_helpers_py
    n_src_simulator_clone_trading_indicators_bollinger_py["src/simulator/clone/trading/indicators/bollinger.py"] --> n_src_simulator_clone_trading_indicators_helpers_py
    n_src_simulator_clone_trading_indicators_landing_strip_py["src/simulator/clone/trading/indicators/landing_strip.py"] --> n_src_simulator_clone_trading_indicators_helpers_py
    n_src_simulator_clone_trading_indicators_macd_py["src/simulator/clone/trading/indicators/macd.py"] --> n_src_simulator_clone_trading_indicators_helpers_py
    n_src_simulator_clone_trading_indicators_slingshot_py["src/simulator/clone/trading/indicators/slingshot.py"] --> n_src_simulator_clone_trading_indicators_helpers_py
    n_src_simulator_clone_trading_indicators_stochastic_rsi_py["src/simulator/clone/trading/indicators/stochastic_rsi.py"] --> n_src_simulator_clone_trading_indicators_helpers_py
    n_src_simulator_clone_trading_indicators_supertrend_py["src/simulator/clone/trading/indicators/supertrend.py"] --> n_src_simulator_clone_trading_indicators_helpers_py
    n_src_simulator_clone_trading_indicators_volume_py["src/simulator/clone/trading/indicators/volume.py"] --> n_src_simulator_clone_trading_indicators_helpers_py
    n_src_simulator_clone_trading_indicators_vortex_py["src/simulator/clone/trading/indicators/vortex.py"] --> n_src_simulator_clone_trading_indicators_helpers_py
    n_src_simulator_clone_trading_indicators_zscore_py["src/simulator/clone/trading/indicators/zscore.py"] --> n_src_simulator_clone_trading_indicators_helpers_py
    n_src_simulator_clone_trading_market_cycles_py["src/simulator/clone/trading/market_cycles.py"] --> n_src_simulator_clone_trading_indicators_helpers_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_helpers_py
    n_src_simulator_clone_trading_indicators_helpers_py --> n_src_simulator_clone_trading_indicators_exact_quotes_py["src/simulator/clone/trading/indicators/exact_quotes.py"]
    n_src_simulator_clone_trading_indicators_helpers_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
```

### src/simulator/clone/trading/indicators/ichimoku.py

Imported by 2. Imports 1.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_ichimoku_py["src/simulator/clone/trading/indicators/ichimoku.py"]
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_ichimoku_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_ichimoku_py
    n_src_simulator_clone_trading_indicators_ichimoku_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
```

### src/simulator/clone/trading/indicators/kaufman_er.py

Imported by 2. Imports 1.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_kaufman_er_py["src/simulator/clone/trading/indicators/kaufman_er.py"]
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_kaufman_er_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_kaufman_er_py
    n_src_simulator_clone_trading_indicators_kaufman_er_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
```

### src/simulator/clone/trading/indicators/landing_strip.py

Imported by 3. Imports 3.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_landing_strip_py["src/simulator/clone/trading/indicators/landing_strip.py"]
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_landing_strip_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_landing_strip_py
    n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"] --> n_src_simulator_clone_trading_indicators_landing_strip_py
    n_src_simulator_clone_trading_indicators_landing_strip_py --> n_src_simulator_clone_trading_indicators_heikin_ashi_py["src/simulator/clone/trading/indicators/heikin_ashi.py"]
    n_src_simulator_clone_trading_indicators_landing_strip_py --> n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"]
    n_src_simulator_clone_trading_indicators_landing_strip_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
```

### src/simulator/clone/trading/indicators/macd.py

Imported by 3. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_macd_py["src/simulator/clone/trading/indicators/macd.py"]
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_macd_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_macd_py
    n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"] --> n_src_simulator_clone_trading_indicators_macd_py
    n_src_simulator_clone_trading_indicators_macd_py --> n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"]
    n_src_simulator_clone_trading_indicators_macd_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
```

### src/simulator/clone/trading/indicators/macd_taper.py

Imported by 2. Imports 0.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_macd_taper_py["src/simulator/clone/trading/indicators/macd_taper.py"]
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_macd_taper_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_macd_taper_py
```

### src/simulator/clone/trading/indicators/rsi.py

Imported by 2. Imports 1.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_rsi_py["src/simulator/clone/trading/indicators/rsi.py"]
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_rsi_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_rsi_py
    n_src_simulator_clone_trading_indicators_rsi_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
```

### src/simulator/clone/trading/indicators/slingshot.py

Imported by 2. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_slingshot_py["src/simulator/clone/trading/indicators/slingshot.py"]
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_slingshot_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_slingshot_py
    n_src_simulator_clone_trading_indicators_slingshot_py --> n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"]
    n_src_simulator_clone_trading_indicators_slingshot_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
```

### src/simulator/clone/trading/indicators/stochastic_rsi.py

Imported by 3. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_stochastic_rsi_py["src/simulator/clone/trading/indicators/stochastic_rsi.py"]
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_stochastic_rsi_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_stochastic_rsi_py
    n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"] --> n_src_simulator_clone_trading_indicators_stochastic_rsi_py
    n_src_simulator_clone_trading_indicators_stochastic_rsi_py --> n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"]
    n_src_simulator_clone_trading_indicators_stochastic_rsi_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
```

### src/simulator/clone/trading/indicators/supertrend.py

Imported by 2. Imports 3.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_supertrend_py["src/simulator/clone/trading/indicators/supertrend.py"]
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_supertrend_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_supertrend_py
    n_src_simulator_clone_trading_indicators_supertrend_py --> n_src_simulator_clone_trading_indicators_exact_quotes_py["src/simulator/clone/trading/indicators/exact_quotes.py"]
    n_src_simulator_clone_trading_indicators_supertrend_py --> n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"]
    n_src_simulator_clone_trading_indicators_supertrend_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
```

### src/simulator/clone/trading/indicators/types.py

Imported by 28. Imports 4.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
    n_src_simulator_clone_core_notifications_py["src/simulator/clone/core/notifications.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_ata_gate_scan_py["src/simulator/clone/trading/ata_gate_scan.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_ata_spm_py["src/simulator/clone/trading/ata_spm.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_band_touch_py["src/simulator/clone/trading/band_touch.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_candle_feed_py["src/simulator/clone/trading/candle_feed.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_adx_py["src/simulator/clone/trading/indicators/adx.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_bb_proximity_py["src/simulator/clone/trading/indicators/bb_proximity.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_bollinger_py["src/simulator/clone/trading/indicators/bollinger.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_exact_quotes_py["src/simulator/clone/trading/indicators/exact_quotes.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_heikin_ashi_py["src/simulator/clone/trading/indicators/heikin_ashi.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_ichimoku_py["src/simulator/clone/trading/indicators/ichimoku.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_kaufman_er_py["src/simulator/clone/trading/indicators/kaufman_er.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_landing_strip_py["src/simulator/clone/trading/indicators/landing_strip.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_macd_py["src/simulator/clone/trading/indicators/macd.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_rsi_py["src/simulator/clone/trading/indicators/rsi.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_slingshot_py["src/simulator/clone/trading/indicators/slingshot.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_stochastic_rsi_py["src/simulator/clone/trading/indicators/stochastic_rsi.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_supertrend_py["src/simulator/clone/trading/indicators/supertrend.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_volume_py["src/simulator/clone/trading/indicators/volume.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_vortex_py["src/simulator/clone/trading/indicators/vortex.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_zscore_py["src/simulator/clone/trading/indicators/zscore.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_market_cycles_py["src/simulator/clone/trading/market_cycles.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_scrumming_shadow_py["src/simulator/clone/trading/scrumming/shadow.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_vote_floor_py["src/simulator/clone/trading/vote_floor.py"] --> n_src_simulator_clone_trading_indicators_types_py
    n_src_simulator_clone_trading_indicators_types_py --> n_src___init___py["src/__init__.py"]
    n_src_simulator_clone_trading_indicators_types_py --> n_src_simulator___init___py["src/simulator/__init__.py"]
    n_src_simulator_clone_trading_indicators_types_py --> n_src_simulator_clone___init___py["src/simulator/clone/__init__.py"]
    n_src_simulator_clone_trading_indicators_types_py --> n_src_simulator_clone_bubble_py["src/simulator/clone/bubble.py"]
```

### src/simulator/clone/trading/indicators/volume.py

Imported by 2. Imports 3.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_volume_py["src/simulator/clone/trading/indicators/volume.py"]
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_volume_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_volume_py
    n_src_simulator_clone_trading_indicators_volume_py --> n_src_simulator_clone_trading_indicators_exact_quotes_py["src/simulator/clone/trading/indicators/exact_quotes.py"]
    n_src_simulator_clone_trading_indicators_volume_py --> n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"]
    n_src_simulator_clone_trading_indicators_volume_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
```

### src/simulator/clone/trading/indicators/vortex.py

Imported by 3. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_vortex_py["src/simulator/clone/trading/indicators/vortex.py"]
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_vortex_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_vortex_py
    n_src_simulator_clone_trading_vote_boost_py["src/simulator/clone/trading/vote_boost.py"] --> n_src_simulator_clone_trading_indicators_vortex_py
    n_src_simulator_clone_trading_indicators_vortex_py --> n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"]
    n_src_simulator_clone_trading_indicators_vortex_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
```

### src/simulator/clone/trading/indicators/zscore.py

Imported by 10. Imports 2.

```mermaid
flowchart LR
    n_src_simulator_clone_trading_indicators_zscore_py["src/simulator/clone/trading/indicators/zscore.py"]
    n_src_simulator_clone_gui_main_tabs_native_chart_surface_py["src/simulator/clone/gui/main_tabs/native_chart_surface.py"] --> n_src_simulator_clone_trading_indicators_zscore_py
    n_src_simulator_clone_trading_candle_feed_py["src/simulator/clone/trading/candle_feed.py"] --> n_src_simulator_clone_trading_indicators_zscore_py
    n_src_simulator_clone_trading_extractor_bot_py["src/simulator/clone/trading/extractor_bot.py"] --> n_src_simulator_clone_trading_indicators_zscore_py
    n_src_simulator_clone_trading_indicators___init___py["src/simulator/clone/trading/indicators/__init__.py"] --> n_src_simulator_clone_trading_indicators_zscore_py
    n_src_simulator_clone_trading_phantom_balance_py["src/simulator/clone/trading/phantom_balance.py"] --> n_src_simulator_clone_trading_indicators_zscore_py
    n_src_simulator_clone_trading_scrumming_state_io_py["src/simulator/clone/trading/scrumming/state_io.py"] --> n_src_simulator_clone_trading_indicators_zscore_py
    n_src_simulator_clone_trading_scrumming_tick_phases_py["src/simulator/clone/trading/scrumming/tick_phases.py"] --> n_src_simulator_clone_trading_indicators_zscore_py
    n_src_simulator_clone_trading_scrumming_bot_py["src/simulator/clone/trading/scrumming_bot.py"] --> n_src_simulator_clone_trading_indicators_zscore_py
    n_src_simulator_clone_trading_ta_engine_py["src/simulator/clone/trading/ta_engine.py"] --> n_src_simulator_clone_trading_indicators_zscore_py
    n_src_simulator_clone_trading_ta_signal_provider_py["src/simulator/clone/trading/ta_signal_provider.py"] --> n_src_simulator_clone_trading_indicators_zscore_py
    n_src_simulator_clone_trading_indicators_zscore_py --> n_src_simulator_clone_trading_indicators_helpers_py["src/simulator/clone/trading/indicators/helpers.py"]
    n_src_simulator_clone_trading_indicators_zscore_py --> n_src_simulator_clone_trading_indicators_types_py["src/simulator/clone/trading/indicators/types.py"]
```
