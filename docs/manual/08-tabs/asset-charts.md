# Asset Charts

Now: the tab bar names this tab Charts.

Code: `src/gui/main_tabs/main_window_surface.py, in CHARTS_TAB`

Reference. The Charts tab shows one candlestick chart at a time. The arrows step it between the markets the bots trade and the markets ATA-SMP has called.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab`

## What builds it

The main window builds the Charts tab once, during its own build. It builds the React tab or the Qt tab, whichever build is running. If the React tab fails to build, the Qt tab takes its place.

Code: `src/gui/main_tabs/charts_tab.py, in ChartsTabMixin._build_charts_tab`

```python
def _build_charts_tab(self) -> None:
    """Build the Charts tab and add it to the main tab widget."""
    from ..variant_surface import CHARTS, surface_class

    try:
        built = surface_class(CHARTS)()
    except Exception as exc:
        logger.warning("React Charts tab unavailable: %s", exc)
        from ..widgets.trade_charts_tab import TradeChartsTab

        built = TradeChartsTab()
    self._charts_tab = built
    from ..theme_engine import applied_tokens

    self._charts_tab.set_theme(applied_tokens())
    self._main_tabs.addTab(self._charts_tab, CHARTS_TAB)
```

The Qt tab and the React tab each hold one chart, and both answer the same six requests. The Qt tab answers them itself. The React tab passes them to its model.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab`; `src/gui/main_tabs/trade_charts_tab_surface.py, in TradeChartsTabModel`

| The tab is asked to | Code |
| ------------------- | ---- |
| Rebuild the Live list from one pass of the bots' statuses, then redraw the market on screen | `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.update_charts` |
| Fetch the candles of the market on screen | `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.fetch_chart_data` |
| Take the source that lists the markets ATA-SMP has called | `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.set_ata_source` |
| Take the source that gives one called market's chart | `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.set_ata_call_source` |
| Repaint the chart, its boxes and its labels in one theme | `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.set_theme` |
| Draw one Nuclear Mode scenario on the Live list, with no fetch. Nothing in the program sends one. | `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.push_synthetic_candles` |

An Extractor bot stays off the Live list. A market whose symbol holds a wildcard, the star character, stays off too. The window redraws its dashboard on each fleet refresh, and every two seconds while no fleet refresh arrives. Each redraw that holds bots gives the Charts tab their statuses.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.update_charts`; `src/gui/main_window.py, in MainWindow._setup_refresh_timer`

While the Fleet Lock keeps the saved fleet sealed, the window still feeds the ATA-SMP list. The chart then asks no exchange for candles.

Code: `src/gui/main_window.py, in MainWindow._feed_locked_price_screens`

With a connection open to the bot's exchange, the chart fetches its candles each time the window asks. The shared data pool then asks the exchange once after each candle closes. With no connection, the chart asks again at most once every 30 seconds. A change of candle size clears the candles of the old size, and the next pass fetches again.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.fetch_chart_data`; `src/gui/main_tabs/trade_charts_tab_surface.py, in FETCH_THROTTLE_S`

A fetch answer draws only if the chart still shows the market and the candle size it asked for, with no ATA-SMP call on screen. Any other answer draws nothing, and neither does its error. It also does not count as a fetch, so the next pass fetches the market on screen.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._still_shows`

## The Live and ATA-SMP lists

The arrows, the ticker menu and the counter step through one of two lists. The Live list holds the markets the bots trade. The ATA-SMP list holds the markets the TA engine has called and queued. The list button is the first control on the control row, and its text names the list on screen: Live or ATA-SMP.

Code: `src/gui/widgets/trade_charts_tab.py, in LIST_TEXTS`

A press on the list button swaps the list. The chart then shows that list's current market, and the header changes to match. Each list keeps its place, so a return to Live shows the same market again. A market can be on both lists, with one picture from its bot and one from its call. For that reason, a press first clears the market the chart follows. Then the chart follows the market on screen.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.toggle_list`

```python
def toggle_list(self) -> str:
    """Move the arrows to the other list and answer the mode on screen.

    ``_followed`` is cleared first: a market on both lists keeps one
    symbol and draws two pictures, the bot's and the call's.
    """
    self._list_mode = LIST_ATA if self._list_mode == LIST_LIVE else LIST_LIVE
    self._list_btn.setText(LIST_TEXTS[self._list_mode])
    self._followed = ""
    self._refresh_selector()
    self._follow_current()
    self._label_current()
    return self._list_mode
```

A market joins the ATA-SMP list when it reaches the Ready to Send bucket. Nobody has to post it first. A declined call stays on the list too, because reaching the bucket is the trigger. When a market has more than one call, the newest call's vote wins. [ATA-SMP](market-inspector.md#ata-smp) on the Market Inspector page describes the bucket.

Code: `src/trading/ata_spm_push.py, in PushBoard.watched_markets`

The tab keeps no list of called markets of its own. It reads them through a link that the Market Inspector gives it. As a result, the list on screen and the calls that ATA-SMP follows up are always the same markets.

Code: `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._wire_ata_chart_list`

The tab adds no market that the source did not give it. With no source, or with an empty bucket, the ticker shows "No called market" and the counter shows "0 of 0". The arrows go grey. A hint on the control row tells what the list waits for: "A market joins this list when it reaches Ready to Send."

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._rebuild_ata`; `src/gui/main_tabs/trade_charts_tab_surface.py, in ATA_EMPTY_HINT`

A Nuclear Mode scenario belongs to a bot. For that reason, the tab returns to the Live list before it draws one.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.push_synthetic_candles`

## The control row

One control row sits at the top of the tab. From the left, it holds the list button, the previous arrow, the ticker menu and the next arrow. Then come the counter, the empty-list hint, the TF label and the candle size menu. After an empty space, the two legend labels and the feed label sit at the right edge. Each control is 26 pixels tall, and the controls stand 8 pixels apart.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab`

The arrows show the characters U+25C0 and U+25B6, a triangle that points left and one that points right. They use the symbol font at 16 pixels. Each arrow button is 34 pixels wide. The list wraps around, so an arrow never stops at an end. With one market or none, both arrows go grey. With none, the ticker shows "No asset" and the counter shows "0 of 0".

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._refresh_selector`

The buttons and the menus use the small type size, 11 pixels, in the UI font. The counter, the hint and the labels use the caption size, 10 pixels. The counter and the hint use the low text colour.

Code: `src/gui/widgets/trade_charts_tab.py, in POSITION_STYLE`

The candle size menu offers seven sizes: 1m, 5m, 15m, 1h, 4h, 1d and 1w. A size that the bot's exchange does not serve draws a refusal line in place of candles. [Where the candles come from](#where-the-candles-come-from) gives the line.

Code: `src/gui/native_chart.py, in ChartPanel.TIMEFRAMES`; `src/gui/main_tabs/native_chart_surface.py, in TIMEFRAMES`

The chart fills the tab's width, between the control row and the toggle row. The toggle row is one line of fifteen boxes, in overlay order, from the left. Each box is 12 pixels square, shorter than the caption line. Its label is in its overlay's colour, at the caption size.

Code: `src/gui/native_chart.py, in TOGGLE_STYLE_FORMAT`

In the Qt tab, the tab places the controls in one row. The chart panel makes the TF label, the candle size menu and the three labels, and the tab puts them in its row. The React page draws the same row from the values the tab sends it.

Code: `src/gui/native_chart.py, in ChartPanel.timeframe_widgets`; `src/gui/main_tabs/trade_charts_tab_surface.py, in selector_values`

The tab declares three rows: the control row, the chart and the toggle row. The React page reports a fault when the tab sends another count.

Code: `src/gui/web/trade_charts_tab.js, in checkSlots`

One place in the code sets these sizes and fonts, and both builds read them from there.

Code: `src/gui/main_tabs/native_chart_surface.py, in CONTROL_HEIGHT_PX`

```python
CONTROL_HEIGHT_PX = 26
ARROW_GLYPH_PX = 16
ARROW_GLYPH_FAMILY = ds.FONT_FAMILY_GLYPH
CONTROL_FONT_FAMILY = ds.FONT_FAMILY_UI
CONTROL_FONT_PX = ds.TYPE_SMALL
CAPTION_PX = ds.TYPE_CAPTION
TOGGLE_BOX_PX = 12
```

## The chart widget

One painter draws the chart in both builds. It paints onto any surface it gets, with no browser and no window behind it. The painter draws every candle body as a Heikin-Ashi candle.

Code: `src/gui/native_chart.py, in ChartPainter.paint_to`

In the Qt build, the chart is the painter inside a screen part that takes mouse input. The chart panel holds it in a scroll area, with the toggle row under it.

Code: `src/gui/native_chart.py, in ChartPanel`

The React page shows the picture the painter paints. The ATA-SMP post pictures come from the same painter. As a result, one chart looks the same in the Qt tab, in the React tab and in a post.

Code: `src/gui/native_chart.py, in paint_image`; `src/gui/native_chart.py, in render_chart_png`

The header line names the market, its price and the bot's state. Then it gives the candle size, the feed, the candle count and the count of invisible and on-book positions. The OHLC row under it gives the last candle's open, high, low and close, the change in price and in percent, and the volume. An error message shows under the header line.

Code: `src/gui/main_tabs/native_chart_surface.py, in header_parts`; `src/gui/main_tabs/native_chart_surface.py, in ohlc_row`

Three kinds of record hold everything drawn over the candles.

Code: `src/gui/native_chart.py, in ChartPainter`

| Record | What it draws | Code |
| ------ | ------------- | ---- |
| A candle | One bar: open, high, low, close and volume | `src/gui/native_chart.py, in Candle` |
| A fill | One fill, drawn as its hermetic character | `src/gui/native_chart.py, in TradeMarker` |
| A position | One position, with an icon for its visibility | `src/gui/native_chart.py, in PositionMarker` |

The position record holds the visibility mode. An invisible position draws a filled diamond. A position on the exchange's order book draws an open square with a dot.

Code: `src/gui/native_chart.py, in ChartPainter._draw_positions`; `src/gui/native_chart.py, in PositionMarker`

```python
@dataclass
class PositionMarker:
    """Active position shown on chart with visibility mode icon."""

    price: float
    side: str  # "buy" or "sell"
    visibility: str  # "internal" (invisible) or "orderbook" (visible)
    level: int = 0
    filled: bool = False
    asset_held: float = 0.0
```

The painter takes each thing it draws through its own call.

Code: `src/gui/native_chart.py, in ChartPainter`

| The painter is given | Code |
| -------------------- | ---- |
| The candles | `src/gui/native_chart.py, in ChartPainter.set_candles` |
| The fills on record | `src/gui/native_chart.py, in ChartPainter.set_trade_history_markers` |
| The positions, invisible and on the order book | `src/gui/native_chart.py, in ChartPainter.set_positions` |
| The landing strip band | `src/gui/native_chart.py, in ChartPainter.set_landing_strip` |
| The Target Balance anchor and ceiling lines | `src/gui/native_chart.py, in ChartPainter.set_target_balance_lines` |
| The fire glow of an armed scrum or fold | `src/gui/native_chart.py, in ChartPainter.set_fire_armed_state` |
| A called market's reversal badge and reading strip | `src/gui/native_chart.py, in ChartPainter.set_call` |
| A called market's caption band | `src/gui/native_chart.py, in ChartPainter.set_caption` |
| The name of the feed the candles came from | `src/gui/native_chart.py, in ChartPainter.set_source_label` |
| An error message, in place of the chart | `src/gui/native_chart.py, in ChartPainter.set_error` |

## The pointer

The chart answers these mouse actions the same way in both builds.

Code: `src/gui/native_chart.py, in CandlestickChart`; `src/gui/react_charts_tab.py, in ChartsTabReact.chart_view`

| Mouse action | What the chart does | Code |
| ------------ | ------------------- | ---- |
| Hover | Shows a crosshair, with a price badge, a time badge and a readout of the candle under the pointer | `src/gui/native_chart.py, in ChartPainter.pointer_moved` |
| Wheel turn | Zooms in or out around the pointer | `src/gui/native_chart.py, in ChartPainter.wheel_turned` |
| Wheel turn over a sub-pane | Scrolls the tab up or down, as the scroll bar does | `src/gui/native_chart.py, in ChartPainter.wheel_scrolls` |
| Wheel turn with Ctrl held | Changes the price padding | `src/gui/native_chart.py, in ChartPainter.wheel_turned` |
| Drag | Pans the chart | `src/gui/native_chart.py, in ChartPainter.pan_to` |
| Drag on a pane's grip | Sets the height of that pane, and moves the panes under it | `src/gui/native_chart.py, in ChartPainter.grip_dragged` |
| Double-click | Fits every candle again | `src/gui/native_chart.py, in ChartPainter.view_reset` |
| Pointer leaves | Takes the crosshair away | `src/gui/native_chart.py, in ChartPainter.pointer_left` |

Both builds answer these actions through one set of painter steps. Those steps use one shared zoom step and one shared pan step. The painter holds the drag. A zoom stops at eight candles, and the view never goes past the first or the last candle.

Code: `src/gui/main_tabs/native_chart_surface.py, in zoom_window`

In the Qt build, the chart's mouse handling calls those steps. The React page draws the crosshair itself, so a hover repaints nothing. For a zoom, a pan or a reset, the page asks the tab. The tab moves the painter's view and sends back the new picture and its layout in one answer.

Code: `src/gui/native_chart.py, in CandlestickChart.mouseMoveEvent`; `src/gui/react_charts_tab.py, in ChartsTabReact.chart_view`

A wheel turn moves the view through one painter step in both builds.

Code: `src/gui/native_chart.py, in ChartPainter.wheel_turned`

```python
def wheel_turned(
    self, x: int, wheel_delta: float, width_px: int, control_held: bool = False
) -> bool:
    """Zoom the window about ``x`` through ``zoom_window``, or the price padding
    through ``clamp_y_zoom`` when control is held; True when something moved."""
    if not self._candles:
        return False
    if control_held:
        self._y_zoom_pct = clamp_y_zoom(
            self._y_zoom_pct * zoom_factor(wheel_delta)
        )
        self._emit_view(
            VIEW_CAUSE_Y_ZOOM, self._visible_start, self._visible_count
        )
        self._repaint()
        return True
    window = zoom_window(
        wheel_delta,
        int(x),
        int(width_px),
        len(self._candles),
        self._visible_start,
        self._visible_count,
    )
    if window is None:
        return False
    self._visible_start = window["start"]
    self._visible_count = window["count"]
    self._emit_view(VIEW_CAUSE_ZOOM, window["start"], window["count"])
    self._repaint()
    return True
```

A wheel turn over a sub-pane, with Ctrl not held, does not zoom. The Qt chart leaves the turn to its scroll area, and the page leaves it to the chart's frame, so the tab scrolls as its scroll bar does. Both builds read the sub-pane bands that the last paint laid out. Elsewhere over the chart, a wheel turn zooms as before, and with Ctrl held it changes the price padding.

Code: `src/gui/native_chart.py, in CandlestickChart.wheelEvent`; `src/gui/web/trade_charts_tab.js, in wheelScrolls`

```python
def wheel_scrolls(self, y: int, control_held: bool = False) -> bool:
    """True when a wheel turn at ``y`` lands on a drawn sub-pane with Ctrl not held, so the tab scrolls."""
    return not control_held and in_sub_pane(
        float(y), self._geometry.get("sub_panes", ())
    )
```

The readout has six candle rows: open, high, low, close, change and volume. One row for each fill on that candle follows them.

Code: `src/gui/main_tabs/native_chart_surface.py, in readout_lines`

Each picture the tab sends carries the layout of the last paint. That layout is the chart area, the price scale, the candle columns and the view. It also holds each visible candle's time label and readout rows, in the theme's colours. With them comes a small picture of each mark those rows name.

Code: `src/gui/native_chart.py, in ChartPainter.geometry_payload`

The page draws the solid crosshair, both badges and the readout box on a layer over the picture. It draws them at the same places the painter uses.

Code: `src/gui/web/trade_charts_tab.js, in drawCrosshair`

The page records what it drew: the crosshair's position, its candle and the readout. When the pointer leaves, the page clears the layer and those values. The price badge is the one text the page formats itself, with the same price bands the painter uses.

Code: `src/gui/main_tabs/native_chart_surface.py, in PRICE_FORMAT_BANDS`

A drag sends one move at a time. A move that comes while another is in flight waits, and the latest move goes when the answer comes back.

Code: `src/gui/web/trade_charts_tab.js, in sendDrag`

## Indicators on the chart

The painter works out no indicator values of its own. It asks the engine's indicator classes for one value per candle, and it skips a candle with no value.

Code: `src/gui/native_chart.py, in ChartPainter._indicator_series`

ADX, Supertrend, Z-Score, KER and RSI each give the chart their values through one step. Each one's vote reads that same step. The Slingshot marks come from the same rows its vote reads. In this way, a line on the chart and a vote in the Voting Panel come from one calculation.

Code: `src/trading/indicators/adx.py, in ADXIndicator.lines`; `src/trading/indicators/slingshot.py, in SlingshotIndicator.lines`

ADX gives +DI, -DI and ADX. Supertrend gives its line, its side and the ATR under it. Z-Score gives a bar with the smoothed score, the two projected prices and the window figures. KER gives the ratio, and RSI gives Wilder's RSI. Slingshot gives a bar with the squeeze state, the release, the snapback and the momentum.

Code: `src/gui/native_chart.py, in ChartPainter._indicator_series`

A bot's chart gives the Z-Score the turns that chart remembers, which is the memory the bot's vote reads. On the same candles, the chart then draws the same zone at its newest candle that the vote reads. A called market's chart and a Nuclear Mode chart give it no turns.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.fetch_chart_data`; `src/gui/native_chart.py, in ChartPainter.set_turns`

The overlay list holds fifteen overlays. The first twelve are the twelve Voting Panel indicators, in the panel's own order. The Z-Score algo point, BB Bullseye and the Cycle Map come last. Three more tables list the same fifteen overlays: the box labels and colours, the box descriptions, and which overlays start off.

Code: `src/gui/native_chart.py, in CHART_OVERLAYS`; `src/gui/main_tabs/native_chart_surface.py, in INDICATOR_TOGGLES`

A sub-pane is a small panel of its own, under the volume strip. The table gives where each overlay draws and what it draws.

Code: `src/gui/native_chart.py, in CHART_OVERLAYS`

| Box | Where it draws | What it draws | Code |
| --- | -------------- | ------------- | ---- |
| BB | Price area | Bollinger Bands (20 candles, 2 standard deviations), with a shaded fill between the bands | `src/gui/native_chart.py, in ChartPainter._draw_bollinger` |
| Vortex | Sub-pane | VI+ and VI- (14), with a line at 1.0 | `src/gui/native_chart.py, in ChartPainter._draw_vortex` |
| MACD | Sub-pane | The MACD line, its signal line and its histogram (12, 26, 9) | `src/gui/native_chart.py, in ChartPainter._draw_macd` |
| SRsi | Sub-pane | Stochastic RSI (14, 14) from 0 to 1, with lines at 0.2 and 0.8 | `src/gui/native_chart.py, in ChartPainter._draw_stochrsi` |
| Ichi | Price area | The Ichimoku cloud: Tenkan, Kijun, Span A and Span B, shifted 26 candles | `src/gui/native_chart.py, in ChartPainter._draw_ichimoku` |
| Vol | Volume strip | The volume bars | `src/gui/native_chart.py, in ChartPainter._draw_volume` |
| Sling | Price area | A diamond at each squeeze release and a circle at the first candle of each snapback, under the candle when bullish and over it when bearish | `src/gui/native_chart.py, in ChartPainter._draw_slingshot` |
| ADX | Sub-pane | +DI, -DI and ADX (14) from 0 to 100, with lines at 20 and 25 | `src/gui/native_chart.py, in ChartPainter._draw_adx` |
| STrd | Price area | The Supertrend line (10, 3.0), under the price while bullish and over it while bearish | `src/gui/native_chart.py, in ChartPainter._draw_supertrend` |
| ZSc | Sub-pane | The smoothed Z-Score (144), on a scale of at least 3 each side of zero, with lines at +2 and -2 | `src/gui/native_chart.py, in ChartPainter._draw_zscore` |
| KER | Sub-pane | The Kaufman Efficiency Ratio (10) from 0 to 1 | `src/gui/native_chart.py, in ChartPainter._draw_ker` |
| RSI | Sub-pane | Wilder's RSI (14) from 0 to 100, with lines at 30 and 70 | `src/gui/native_chart.py, in ChartPainter._draw_rsi` |
| ZPt | Price area | The resistance and support prices the reversals project | `src/gui/native_chart.py, in ChartPainter._draw_zscore_point` |
| BBull | Price area | Bands 0.5% and 0.2% each side of the upper and lower Bollinger bands | `src/gui/native_chart.py, in ChartPainter._draw_bullseye` |
| Cycle Map | Price area | The zig-zag through the band contacts in the zone, each complete cycle solid, and the count check | `src/gui/native_chart.py, in ChartPainter._draw_cycle_map` |

The sub-panes sit in this order: Vortex, MACD, Stoch RSI, ADX, Z-Score, KER and RSI. A sub-pane shows only while its box is on and its indicator has values.

Code: `src/gui/native_chart.py, in ChartPainter._sub_overlays_with_data`

Each sub-pane line starts at the chart's left edge. The painter works out every series over all the candles it gets, then draws only the newest of them. The candles before the drawn ones feed the formulas and are never drawn. A line whose formula needs more candles than come before the drawn ones starts at the first candle where its formula has its full length. No value is extended, padded, interpolated or filled in.

Code: `src/gui/native_chart.py, in ChartPainter.set_candles`; `src/gui/native_chart.py, in history_count`

| Sub-pane | Candles its formula needs before its first value | Code |
| --- | --- | --- |
| Vortex (14) | 14 | `src/trading/indicators/vortex.py, in VortexIndicator.window_sums` |
| MACD (12, 26, 9) | 33 for the line, the signal and the histogram together | `src/trading/indicators/macd.py, in MACD.lines` |
| Stoch RSI (14, 14) | 28 | `src/trading/indicators/stochastic_rsi.py, in StochasticRSI.lines` |
| ADX (14) | 27 for the ADX line, 14 for +DI and -DI | `src/trading/indicators/adx.py, in ADXIndicator.lines` |
| Z-Score (144) | 162 for the score smoothed over 20 candles | `src/trading/indicators/zscore.py, in ZScoreIndicator.lines` |
| KER (10) | 10 | `src/trading/indicators/kaufman_er.py, in KaufmanERIndicator.lines` |
| RSI (14) | 15 | `src/trading/indicators/rsi.py, in RSIIndicator.lines` |

On the Live list, the chart draws the newest 300 candles, and the fetch also brings the candles before them. [How far back the chart reaches](#how-far-back-the-chart-reaches) gives the counts. A called market on the ATA-SMP list and every post picture draw every candle of the call. When the gates would fire, ATA-SPM also reads up to 163 closed candles before the call's first candle, on the same route as the call's own candles, and these feed only the formulas. The vote and the gates read the call's own candles alone.

Code: `src/trading/ata_spm.py, in pull`; `src/trading/ata_spm.py, in earlier_candles`; `src/gui/main_tabs/market_inspector_surface.py, in sector_candle_read`

A Nuclear Mode chart draws from the first candle where every sub-pane with values has its full value. The candles before that one feed the formulas.

Code: `src/gui/native_chart.py, in first_full`; `src/gui/native_chart.py, in full_reading`

Four overlays start off, because each one paints a mark, a line or a shaded area over the price: Sling, ZPt, BBull and Cycle Map. The other eleven start on.

Code: `src/gui/main_tabs/native_chart_surface.py, in INDICATOR_OCCLUDES`

Each box has a description of what its overlay draws, and no description names a colour. The four boxes that start off say so in their description.

Code: `src/gui/main_tabs/native_chart_surface.py, in INDICATOR_TOOLTIPS`

Both builds turn an overlay on or off through one painter step, which also writes the toggle health check. The Qt box calls that step. The React box asks the tab to call it, and then reads the painter's own state back from the answer.

Code: `src/gui/native_chart.py, in ChartPainter.set_overlay`; `src/gui/web/trade_charts_tab.js, in overlayChosen`

The box labels and colours come from one table.

Code: `src/gui/main_tabs/native_chart_surface.py, in INDICATOR_TOGGLES`

```python
INDICATOR_TOGGLES = (
    ("bb", "BB", "chart_band"),
    ("vortex", "Vortex", "chart_bull"),
    ("macd", "MACD", "chart_trend_fast"),
    ("stochrsi", "SRsi", "chart_oscillator"),
    ("ichimoku", "Ichi", "chart_trend_slow"),
    ("volume", "Vol", "chart_axis_text"),
    ("slingshot", "Sling", "chart_event_mark"),
    ("adx", "ADX", "chart_last_price"),
    ("supertrend", "STrd", "chart_up_edge"),
    ("zscore", "ZSc", "chart_zone_scrum"),
    ("ker", "KER", "chart_trend_slow"),
    ("rsi", "RSI", "chart_down_edge"),
    ("zscore_point", "ZPt", "chart_zone_scrum"),
    ("bbullseye", "BBull", "chart_zone_fold"),
    ("cycles", "Cycle Map", "chart_band_mid"),
)
```

The full set of voters, and the arithmetic behind each indicator, are on the page for [the Indicator Voting Panel](../07-indicators.md).

Code: `src/gui/main_tabs/indicator_panel_surface.py, in INDICATOR_COLS`

## Pane heights and the grips

Every sub-pane starts at one readable height. A sub-pane is a label row one tag tall, over a plot seven tags tall. From the top, the plot holds two bands, the upper line, the value tag, the lower line and two more bands. A tag is 14 pixels, so a sub-pane is 14 + 7 × 14 = 112 pixels. The lines plot under the label row, never through it.

Code: `src/gui/main_tabs/native_chart_surface.py, in SUB_PANE_READABLE_PX`

The chart's natural height is the height of the panels that are on. With the volume strip and all seven sub-panes on, the chart needs 28 + 18 + 220 + 28 + 7 × 112 + 18 = 1096 pixels. In pixels: header 28, OHLC row 18, price area 220, volume strip 28, seven sub-panes of 112, time axis 18. Until a grip is dragged, the price area never gets less than 220 pixels, a taller panel gives the extra height to the price area, and a shorter panel scrolls.

Code: `src/gui/native_chart.py, in ChartPainter._natural_height_for_panes`

In the Qt build, the chart sits in a scroll area, with a vertical scroll bar when needed. On the React page, the chart's frame scrolls the same way, and the picture is never shorter than the natural height. A wheel turn over a sub-pane scrolls, and elsewhere over the chart it zooms. The toggle row sits under the scroll area at the foot of the tab, and no drag moves it.

Code: `src/gui/native_chart.py, in ChartPanel`; `src/gui/react_charts_tab.py, in ChartsTabReact.chart_image`

The price area and each sub-pane have their own grip, an 8-pixel strip along the pane's foot. The price area's grip sits at the foot of the volume strip. The 8-pixel bottom bar along the chart's bottom edge is a grip too, and it drags the lowest pane. In the Qt build, three short dashes mark each grip. Over a grip, the pointer shows the up-down resize arrows in both builds.

Code: `src/gui/main_tabs/native_chart_surface.py, in grip_bands`; `src/gui/native_chart.py, in CandlestickChart.mouseMoveEvent`; `src/gui/web/trade_charts_tab.js, in gripCursor`

Press in a grip and drag down to make that pane taller, or drag up to make it shorter. Every pane under it moves down or up by the same distance, and no other pane changes its height or stops the drag. A sub-pane stops at 28 pixels and the price area at 120 pixels. After the first drag, the chart is the sum of its panes: a taller panel leaves the rest empty, and a shorter one scrolls.

Code: `src/gui/main_tabs/native_chart_surface.py, in pane_floor_px`; `src/gui/native_chart.py, in ChartPainter.panes_held`

Both builds drag a pane through the same painter steps. The Qt chart calls them from its mouse handling. The React tab calls them from the press, drag and release that the page sends, and paints the picture at the panes' sum.

Code: `src/gui/native_chart.py, in ChartPainter.grip_pressed`; `src/gui/native_chart.py, in ChartPainter.grip_dragged`; `src/gui/react_charts_tab.py, in ChartsTabReact.chart_view`

One step works out the pane heights for a drag.

Code: `src/gui/main_tabs/native_chart_surface.py, in dragged_heights`

```python
def dragged_heights(start: dict, key: str, drag_px: float) -> dict:
    """``start`` with pane ``key`` moved by ``drag_px`` and held at ``pane_floor_px``; every other pane keeps its height."""
    held = {str(one): int(px) for one, px in start.items()}
    held[key] = max(pane_floor_px(key), int(round(held.get(key, 0) + float(drag_px))))
    return held
```

A post picture has a fixed height, so it folds instead. First, each sub-pane shrinks toward 28 pixels. Next, the reading strip folds down to the voter names. Last, the price area shrinks toward 120 pixels. A height under the smallest layout writes no picture, and the answer is a note that names the smallest height.

Code: `src/gui/native_chart.py, in render_chart_png`

## Draw quality

The painter reads the pixel scale of the screen it paints on, the device pixel ratio. It works out how long one screen pixel is in its own drawing units.

Code: `src/gui/native_chart.py, in ChartPainter.paint_to`

The painter rounds each line width to whole screen pixels, and never to less than one. At a scale of 1.0, the widths 0.8, 1.0, 1.2, 1.4 and 1.5 draw 1, 1, 1, 1 and 2 screen pixels. At a scale of 1.25, they draw 1, 1, 2, 2 and 2. Lines draw with smoothed edges.

Code: `src/gui/main_tabs/native_chart_surface.py, in device_pen_width`

```python
def device_pen_width(width_px: float, ratio: float) -> float:
    """``width_px`` logical pixels scaled by ``ratio`` to whole device pixels, never
    under one, given back in logical pixels."""
    scale = float(ratio) if float(ratio) > 0 else 1.0
    return max(1, round(float(width_px) * scale)) / scale
```

Axis lines draw with sharp edges, one screen pixel wide, on the centre of a screen pixel. The axis lines are the grid, the panel dividers, the level lines, the reference lines and the MACD zero line. Bars draw with sharp edges on whole screen pixels: the volume bars and the MACD histogram. A wick is a share of one candle column, never less than one screen pixel, and a candle border is one screen pixel.

Code: `src/gui/native_chart.py, in ChartPainter.paint_to`

Every line on the chart is solid. That includes the grid, the last price, the Target Balance lines and the indicator lines. It also includes the strip's edges, the position line and the crosshair. No line has dots or dashes, in either build.

Code: `src/gui/native_chart.py, in ChartPainter.paint_to`

The picture the React page shows holds the screen's own pixels. Its width in screen pixels is the slot's width times the pixel scale.

Code: `src/gui/native_chart.py, in paint_image`

The market name in the header uses the UI font at the card-title size, 15 pixels, in bold. The OHLC row uses the mono font at the small size, 11 pixels, in bold. The value field, the axes, the tags and the caption use the mono font at the caption size, 10 pixels.

Code: `src/gui/native_chart.py, in header_font`; `src/gui/native_chart.py, in caption_font`

## Theme

The painter keeps no colour of its own. Each colour it paints is one role, and each role names a theme field and a transparency, the alpha. The toggle table holds a theme field for each box, not a colour.

Code: `src/gui/native_chart.py, in ChartPainter.PALETTE_ROLES`

A press on the Theme menu that changes the theme or the accent colour reaches the chart, in both builds. A press on the theme the window already has changes nothing.

Code: `src/gui/theme_engine.py, in ThemeManager.apply_to_windows`

The window's theme switch calls the Charts tab, and the tab calls the painter. The painter then works out every colour again. The toggle boxes and the legend labels take their colours from the painter, so they change with the press too.

Code: `src/gui/main_window.py, in MainWindow._switch_theme`; `src/gui/native_chart.py, in ChartPanel._restyle`

A new painter starts in the window's theme. A post picture uses that theme too, when its caller names no other.

Code: `src/gui/native_chart.py, in theme_in_force`

A theme that lacks a field keeps the default theme's colour for that role. The theme health check counts how many roles the theme filled.

Code: `src/gui/native_chart.py, in ChartPainter._apply_tokens`; `src/gui/native_chart.py, in ChartPainter.set_theme`

```python
def _apply_tokens(self, tokens) -> int:
    """Resolve every ``PALETTE_ROLES`` colour from ``tokens`` onto this instance.

    A field ``tokens`` lacks keeps ``DEFAULT_THEME_TOKENS``' value for
    that role; the count answered is the roles ``tokens`` resolved.
    """
    self._theme_tokens = tokens
    resolved = 0
    for role, (field, alpha) in self.PALETTE_ROLES.items():
        source = tokens if hasattr(tokens, field) else DEFAULT_THEME_TOKENS
        resolved += source is tokens
        setattr(self, role, _role_colour(source, field, alpha))
    return resolved
```

## Trade events on the chart

For the market on screen, the chart marks each trade the History tab holds, with its hermetic character, in both builds. A trade the History does not hold gets no mark. A called market on the ATA-SMP list and every post picture show no marks. The chart reads no Fold Tranche.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._draw_history`

Each History row is a fill from the exchange, or the part of a bot's booked trade that no exchange fill covers yet. [The History tab](history.md) describes its rows. The window builds the History tab after the Charts tab, so the Charts tab finds it at each pass.

Code: `src/gui/main_tabs/trade_charts_tab_surface.py, in history_of`

Before each read, the History takes in the rows its store gained. A fill that a bot books then shows on the next pass, even with the History tab closed. The Charts tab never asks an exchange for fills. A History row with no buy or sell side, or with no price or time above zero, gives no mark.

Code: `src/gui/main_tabs/trade_charts_tab_surface.py, in followed_state`; `src/gui/main_tabs/trade_charts_tab_surface.py, in history_fills`

When the History has never fetched, and no fetch is running, the Charts tab asks it to refresh once. The window makes the same call when the History tab opens. The Charts tab also listens once for the History's refresh, so new rows redraw the market on screen before the next pass.

Code: `src/gui/main_tabs/trade_charts_tab_surface.py, in history_never_fetched`

The Charts tab marks no fill straight from the message bus. A bot's fill shows once the History holds it. It shows first as the bot's booked trade, then as the exchange's fill when the exchange reports it.

Code: `src/gui/main_tabs/trade_charts_tab_surface.py, in BUS_TOPICS`

The React tab gives the History's rows and fetch time to its model. The model puts the fills on the chart before the bot's own markings.

Code: `src/gui/react_charts_tab.py, in ChartsTabReact._read_history`

A fill shows as one of two hermetic characters. A sell shows U+1F761, ALCHEMICAL SYMBOL FOR DISSOLVE. A buy shows U+1F75F, ALCHEMICAL SYMBOL FOR PRECIPITATE. Precipitate means a substance that leaves a solution and becomes solid again, which is what a fold does. The alchemical block has no COAGULATE character.

Code: `src/gui/main_tabs/native_chart_surface.py, in MARK_GLYPHS`

```python
MARK_GLYPHS = {
    SCRUM_SIDE: {"name": DISSOLVE_GLYPH},
    FOLD_SIDE: {"name": REFORM_GLYPH},
}
```

One function draws every mark: on the Charts tab in both builds, in the readout, and on the Simulator's playback chart. It fills the outline of the character, so it never cuts off part of the character. The outline comes from the symbol font, which names Segoe UI Symbol first. The mark sits on the candle whose time span holds the fill's time, in its role's marker colour.

Code: `src/gui/native_chart.py, in paint_mark`

A mark's ink is one twentieth of the price area's height. The mark is as wide as its own character. A mark that would cross the edge of the price area moves inside it, so it shows whole.

Code: `src/gui/main_tabs/native_chart_surface.py, in MARK_HEIGHT_FRACTION`; `src/gui/native_chart.py, in mark_width`

Each sub-pane marks the same fills, at the same candles, with the same characters. A sell's character sits along the top of the sub-pane's plot, and a buy's along its foot. A sub-pane mark's ink is the readout's mark size, 10 pixels, and never taller than the price area's mark.

Code: `src/gui/native_chart.py, in SUB_MARK_PX`; `src/gui/native_chart.py, in ChartPainter._paint_sub_pane_marks`

A sub-pane mark takes the price area's colour for that fill. Where the sub-pane draws a line or a bar in that colour, the mark takes the theme's zone colour for its side: the scrum zone colour for a sell, the fold zone colour for a buy. Where the sub-pane draws that colour too, the mark takes the axis text colour. In the default theme, a scrum mark on the ADX sub-pane and a fold mark on the MACD and KER sub-panes take their zone colour.

Code: `src/gui/native_chart.py, in ChartPainter._pane_mark_colour`

No mark has a written tag on the chart. The readout names each fill's role and price, and the bot's tags sit in the price scale.

Code: `src/gui/native_chart.py, in ChartPainter._draw_scale_tags`

The crosshair's readout names every fill on the candle under the pointer. Each fill row starts with the fill's mark, at the readout's text size. Then come its role and its price, in the mark's colour. The React page draws the same rows from the picture's layout. It draws each mark from the small picture the painter made of it.

Code: `src/gui/main_tabs/native_chart_surface.py, in fill_row`; `src/gui/native_chart.py, in mark_image_uri`

## The Cycle Map

The Cycle Map box draws the market's cycles over the candles on screen, in both builds. It starts off. The chart reads its cycles by the rule each bot counts by, which [the Trading page](../06-trading-tab.md) describes. The chart reads them from the candles of the timeframe on screen, so each timeframe draws its own map.

Code: `src/gui/native_chart.py, in ChartPainter._draw_cycle_map`; `src/trading/market_cycles.py, in window_points`

A candle touches the upper band when its high reaches the band or comes within the zone of it. It touches the lower band when its low reaches the lower band or comes within the zone of it. The zone is the bot's BB Tolerance, 1% of price by default. The bands are the BB box's own bands, 20 candles and 2 deviations, worked out over the candles on screen. A run of touches on one band makes one point, at the first candle of the run.

Code: `src/trading/market_cycles.py, in zone_contacts`; `src/trading/market_cycles.py, in zigzag_points`

The map draws a line through the points. An upper point sits at its candle's high, and a lower point at its candle's low. Three points make one cycle, and the third point begins the next cycle. Each complete cycle draws as a solid line, and the points after the last complete cycle draw as a dashed line. A larger dot marks each point where one cycle ends and the next begins.

Code: `src/trading/market_cycles.py, in cycle_ends`

```python
def cycle_ends(points: Sequence[Sequence]) -> tuple[tuple[Any, Any], ...]:
    """Each cycle of ``points`` as its first and third point; each third point is the next cycle's first."""
    return tuple(
        (points[last - CYCLE_STEP], points[last])
        for last in range(CYCLE_STEP, len(points), CYCLE_STEP)
    )
```

While the box is on, the count check sits at the top left of the price area. It gives the cycles and the points over the candles on screen, then the market's trades over the same time. The trades come from the History store, as trades, then fills where the two differ. A called market on the ATA-SMP list has no bot, so its count check gives no trades.

Code: `src/gui/native_chart.py, in ChartPainter.set_cycle_market`; `src/trading/market_cycles.py, in span_trades`

## How far back the chart reaches

The chart draws the newest 300 candles that one fetch brings back, so a fill shows only on one of those candles. One constant sets the count, and the Qt tab reads the same constant.

Code: `src/gui/main_tabs/trade_charts_tab_surface.py, in FETCH_LIMIT`

```python
#: The newest candles one fetch asks for and the chart draws, the Coinbase route's 300-candle request ceiling.
FETCH_LIMIT = 300
#: Closed candles one fetch also asks for before the drawn ones, the Z-Score's ``first_judged_bar``.
HISTORY_LIMIT = ZScoreIndicator().first_judged_bar
```

The fetch also brings back up to 163 closed candles before the drawn ones. They feed the indicators and are never drawn. The count is the Z-Score's first judged candle, the longest any chart indicator needs.

Code: `src/gui/main_tabs/trade_charts_tab_surface.py, in HISTORY_LIMIT`; `src/trading/indicators/zscore.py, in ZScoreIndicator.first_judged_bar`

The newest 300 candles come from the shared data pool in one request. The earlier candles come from the ones the fetch already holds for that exchange, market and size. For a stretch it does not hold, the fetch asks the exchange once. A refused request is not asked again until a new candle opens. A Robinhood chart's minute record builds both from its own prices.

Code: `src/exchange/chart_data.py, in ChartDataFetcher._earlier_candles`; `src/exchange/chart_data.py, in ChartDataFetcher.fetch`

The count of 300 is the lower of the one-request limits of the two Coinbase candle routes. Coinbase Exchange gives at most 300 candles in one request, and Advanced Trade gives at most 350.

Code: `src/trading/stone_tablets/ra_fetcher.py, in RA_CHUNK_DAYS`; `src/exchange/public_market.py, in MAX_CANDLES`

| Candle size | 300 candles cover | The oldest fill it can show | Code |
| ----------- | ----------------- | --------------------------- | ---- |
| 1m | 5 hours | about 5 hours old | `src/gui/main_tabs/trade_charts_tab_surface.py, in FETCH_LIMIT` |
| 5m | 1.04 days | about one day old | `src/gui/main_tabs/trade_charts_tab_surface.py, in FETCH_LIMIT` |
| 15m | 3.13 days | about three days old | `src/gui/main_tabs/trade_charts_tab_surface.py, in FETCH_LIMIT` |
| 1h | 12.5 days | twelve and a half days old | `src/gui/main_tabs/trade_charts_tab_surface.py, in FETCH_LIMIT` |
| 4h | 50 days | fifty days old | `src/gui/main_tabs/trade_charts_tab_surface.py, in FETCH_LIMIT` |
| 1d | 300 days | about ten months old | `src/gui/main_tabs/trade_charts_tab_surface.py, in FETCH_LIMIT` |
| 1w | 2,100 days | about five years and nine months old | `src/gui/main_tabs/trade_charts_tab_surface.py, in FETCH_LIMIT` |

Coinbase and Robinhood serve no weekly candle. On those exchanges, the 1w chart shows the refusal line and no candles.

Code: `src/exchange/timeframes.py, in available_timeframes`

The painter counts each fill it cannot place, under its reason. The reasons are: older than the first candle drawn, newer than the last, or at a price off the drawn scale. The header shows one phrase for each reason that counted a fill, such as "3 fills older than this chart". A chart that places every fill shows none of these phrases.

Code: `src/gui/native_chart.py, in ChartPainter._refused_fill_texts`

The painter keeps one History row for each fill it is given. The History store's one fill reader counts those rows for each reason, over the time before the first candle, the time after the last, and the time of the drawn candles. The same reader counts the fills given and the fills placed on the `charts.annotations.drawn` line. So the chart counts fills by the method that every other fill count uses.

Code: `src/gui/native_chart.py, in ChartPainter.paint_to`; `src/exchange/history_store.py, in fill_count`

## Bot annotations

On the Live list, the chart shows the bot's own markings: the Target Balance lines, the landing strip, the fire glow and the position.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._decorate_current`

Each marking has a tag inside the price scale. The tag is a badge filled in its line's colour, with its text in the chart's background colour. The tags stack in price order, so none covers another. A tag too wide for the scale takes two lines.

Code: `src/gui/native_chart.py, in ChartPainter._draw_scale_tags`

The target line and the ceiling line are solid. Their tags read TARGET and CEILING, with their prices. Each price is a dollar figure divided by the units held and by the quote rate. For the target, the dollar figure is the anchor. The ceiling's dollar figure is the target as the cycle opened, plus the whole cycle cap. The target as the cycle opened is the current target less the cap already spent.

Code: `src/gui/main_tabs/trade_charts_tab_surface.py, in target_balance_lines`

The landing strip is a band between its side's Bollinger band and its tolerance edge. It covers the strip's candles, at the bot's own candle size. Its tag names the side and the candle count. It comes from the bot's own proximity reading.

Code: `src/gui/main_tabs/trade_charts_tab_surface.py, in landing_strip`

One step works out the strip's two prices.

Code: `src/gui/native_chart.py, in ChartPainter._strip_bounds`

```python
def _strip_bounds(self) -> Optional[tuple]:
    """The landing strip's two prices, ``(top, bottom)``, or None with no strip set.

    The band lies between the side's Bollinger band and its tolerance
    edge, ``(upper - lower) * tolerance_pct / 100`` inside it.
    """
    strip = self._landing_strip
    if not strip:
        return None
    upper = float(strip.get("upper", 0.0) or 0.0)
    lower = float(strip.get("lower", 0.0) or 0.0)
    if upper <= lower:
        return None
    tolerance = (
        (upper - lower) * float(strip.get("tolerance_pct", 0.0) or 0.0) / 100.0
    )
    side = str(strip.get("side", ""))
    if side == STRIP_UPPER:
        return (upper, upper - tolerance)
    if side == STRIP_LOWER:
        return (lower + tolerance, lower)
    return None
```

The fire glow is a shaded edge at the right side of the price area, tagged SCRUM ARMED or FOLD ARMED. The position is the exchange's average entry price, with the units held. It shows as a line, an icon and a POSITION tag.

Code: `src/gui/main_tabs/trade_charts_tab_surface.py, in position_reading`

## The ATA-SMP picture

A called market on the ATA-SMP list shows the same picture as its post pictures. The chart takes the call's own candles and the earlier candles the call read, at the call's candle size, and it fetches nothing for that market. It draws every candle of the call, and the earlier candles feed only the formulas. The overlays that are on are the ones the post pictures turned on. The badge names the same direction, and the reading strip has the same readings. The caption band has the caption of the main post picture.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._draw_call`; `src/gui/main_tabs/trade_charts_tab_surface.py, in TradeChartsTabModel._draw_call`; `src/trading/ata_spm.py, in ChartCall`

A called market has no bot behind it. Its chart shows no fill marks, no target lines, no landing strip, no fire glow and no position. A listed market with no call held names no exchange, because no run in this session called it. Its chart shows the line that says so, and no candles.

Code: `src/exchange/chart_data.py, in NO_VENUE_FORMAT`

The boxes at the bottom follow the picture. The panel sets each box to match, without counting a press. The React page reads the same set from the tab.

Code: `src/gui/native_chart.py, in ChartPanel.show_only`

When a call shows, the tab keeps the Live list's overlays and candle size. It puts both back when the list returns to Live, or moves to a market with no call. The badge, the strip and the caption clear at the same time.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._leave_call`

When ATA-SMP draws the charts for a call, it keeps the candles the pictures drew and the overlays they turned on. When the run ends, the Inspector's sector board turns each call into one record per market. The newest call for each market is the one the chart shows. The Charts tab reads that record through a second link, beside the one that lists the markets.

Code: `src/trading/ata_spm.py, in SectorBoard.chart_call`

A call reaches the chart as one record.

Code: `src/trading/ata_spm.py, in ChartCall`

```python
@dataclass(frozen=True)
class ChartCall:
    """One call as the Charts tab draws it: the picture its venue images carry.

    ``overlays`` are the keys the images switched on, ``readings`` the
    ``(voter, message)`` pairs ``set_call`` takes, ``caption`` the root
    image's ``post_caption`` and ``candles`` the ``chart_candles`` rows.
    """

    symbol: str
    timeframe: str
    direction: str
    voters: tuple = ()
    overlays: tuple = ()
    readings: tuple = ()
    caption: str = ""
    candles: tuple = ()
```

Only a chart that shows a call draws the value field. Every post picture and the ATA-SMP list give the painter a direction, and the Live list never does.

Code: `src/gui/native_chart.py, in ChartPainter.draws_value_field`

The value field sits at the lower-left corner of the price area. It has one line at the caption size for each overlay that is on. Each line holds the label in the overlay's colour and the value in the axis text colour. The field sits on the chart's background colour at alpha 205, so the candles under it stay faint. It has a one-pixel border in the grid colour, 6 pixels in from the left and bottom edges. Lines that do not fit are not drawn.

Code: `src/gui/native_chart.py, in ChartPainter._draw_legend`

No screen draws a legend band, and the OHLC row sits directly over the price area.

Code: `src/gui/native_chart.py, in ChartPainter.paint_to`

## Where the candles come from

A chart reads its bot's own exchange, at the size picked, and nothing takes its place. No other source and no stored candles of another size or exchange stand in.

Code: `src/exchange/chart_data.py, in ChartDataFetcher.fetch`

A Robinhood bot's chart reads Robinhood's minute record only, with or without a connection. It draws the candles as they stand at that read. With no candle in the record at the size picked, the chart shows the WAITING line. A size the record does not build shows the refusal that names the sizes it does build. [Robinhood's candles](../06-trading-tab.md#robinhoods-candles) describes the record.

Code: `src/exchange/chart_data.py, in ChartDataFetcher._fetch_record`; `src/exchange/chart_data.py, in RECORD_WAITS_FORMAT`

```python
RECORD_WAITS_FORMAT = (
    "WAITING: the {venue} minute record holds no {timeframe} candle of {symbol} "
    "yet. It gains one price in each minute a bot reads the price."
)
```

Other exchanges' candles come from the shared data pool, the same place the bots read. The pool asks the exchange once after each candle closes. The forming candle closes at the pool's shared price, while that price is fresh. A broker's chart reads through the same broker link its bots trade through. The candles before the drawn ones come as [How far back the chart reaches](#how-far-back-the-chart-reaches) describes.

Code: `src/exchange/chart_data.py, in ChartDataFetcher._fetch_exchange`

Where no candle shows, the chart shows one line that names the exchange and the reason, in both builds. The chart refuses a size the exchange does not serve before any request, and the line names the sizes it serves. For example, Coinbase serves no 1w candle. A read that fails names its reason. The line also names the reason for an empty answer, for an exchange with no connection open, and for a market that names no exchange.

Code: `src/exchange/timeframes.py, in refuse_unserved`; `src/exchange/chart_data.py, in NO_VENUE_FORMAT`

```python
#: The line a chart draws for a market whose record names no venue.
NO_VENUE_FORMAT = "{symbol} names no exchange, so this chart reads no candle."

#: The line a chart draws where the window holds no connection to the venue.
NO_CONNECTION_FORMAT = (
    "{venue} has no connection open, so this chart reads no {timeframe} candle "
    "of {symbol}."
)

#: The line a chart draws where the venue's candle read raised.
VENUE_REFUSED_FORMAT = "{venue} answered no {timeframe} candles of {symbol}: {cause}"

#: The line a chart draws where the venue answered no candle.
VENUE_EMPTY_FORMAT = "{venue} answered no {timeframe} candle of {symbol}."
```

Each row arrives as one candle record.

Code: `src/exchange/chart_data.py, in OHLCVCandle`

## Prices the chart cannot read

Every price the chart reads passes one check before anything draws with it. The check lets a value through only when its exact type is a whole number or a decimal number, and the number is finite. A true-or-false flag, a word, a missing value, a not-a-number, an infinity and a whole number too large to hold are all refused. Nothing refused becomes a zero.

Code: `src/trading/container/config.py, in as_finite_float`

A candle passes when its open, high, low and close all pass. The check leaves a refused candle out of the series and counts it. Both builds take their series through one function, and the price scale checks again before it fits.

Code: `src/gui/main_tabs/native_chart_surface.py, in candle_prices`; `src/gui/main_tabs/native_chart_surface.py, in admit_candles`

```python
def admit_candles(candles: Sequence[Any]) -> tuple:
    """The candles `candle_prices` admits, and how many it refused.

    Both builds take the series through `admit_candles`, so `price_range`, the
    indicator series and the paint never meet a price they cannot read.
    """
    kept = [one for one in candles if candle_prices(one) is not None]
    return kept, len(candles) - len(kept)
```

When no candle has a readable high and low, the Qt chart shows "Price scale could not be fitted" in place of the candles. The bridge chart sends the same phrase.

Code: `src/gui/native_chart.py, in ChartPainter._paint_no_range`

The count in the header names every candle missing from the picture. A whole series reads "30 candles". A series with one refused candle reads "29 candles, 1 unreadable". A series with no readable candle reads "No candle carried a readable price". Both builds write the count through one function, so they name a refused candle the same way.

Code: `src/gui/main_tabs/native_chart_surface.py, in candle_count_text`

The React tab checks each exchange row before it gives the row to the painter. One unreadable row then costs only that row, and the tab also refuses a row too short to hold the four prices. The tab gives the painter the count of rows it dropped. The painter adds the candles it refuses itself. A series that arrives empty changes the count line.

Code: `src/gui/react_charts_tab.py, in ChartsTabReact._feed_painter`

In the React tab's model, a row from a fetch, a call or a Nuclear Mode scenario passes one reader. The reader takes a fetched candle, a set of named values or a row of six numbers. One unreadable candle costs only that candle. One list names the six fields and the four prices, so both builds read the same fields.

Code: `src/gui/main_tabs/trade_charts_tab_surface.py, in candle_rows`; `src/gui/main_tabs/native_chart_surface.py, in CANDLE_FIELDS`

The Qt tab reads each candle of a Nuclear Mode scenario by name. It gives the chart the count it dropped, so the count line names it.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.push_synthetic_candles`

The other stored prices pass the same check. A position with a refused price loses only its own marker. A refused Target Balance price hides its line. The painter drops a fill without a readable price above zero.

Code: `src/gui/native_chart.py, in ChartPainter.set_positions`; `src/gui/native_chart.py, in ChartPainter.set_trade_history_markers`

The header shows the saved price of the bot on screen, through one step that both builds call. A bot that has not fetched a price yet reports zero, so a zero means no price.

Code: `src/gui/main_tabs/trade_charts_tab_surface.py, in header_label`; `src/trading/container/config.py, in BotStats.current_price`

| The saved price | The header | Code |
| --------------- | ---------- | ---- |
| No price saved | The market name alone | `src/gui/main_tabs/trade_charts_tab_surface.py, in header_label` |
| A zero | `{symbol}  •  no price yet  •  {state}` | `src/gui/main_tabs/trade_charts_tab_surface.py, in PRICE_NOT_YET_NOTE` |
| A price the check refuses, or a negative price | `{symbol}  •  price unreadable  •  {state}` | `src/gui/main_tabs/trade_charts_tab_surface.py, in PRICE_REFUSED_NOTE` |
| A readable price above zero | `{symbol}  •  ${price:.8f}  •  {state}` | `src/gui/main_tabs/trade_charts_tab_surface.py, in PRICE_LABEL_FORMAT` |

In the header, {symbol} is the market and {state} is the bot's state, in capitals. The price shows eight decimal places.

Code: `src/gui/main_tabs/trade_charts_tab_surface.py, in price_label`

A negative price reads as unreadable, because a market price below zero is not one the chart can place. The tab writes the header last in each pass, after the marks and the bot's markings.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.update_charts`

## Emitters

An emitter is a health check that the chart writes for [the Status tab](system-status.md). Every emitter writes through the emitter network's one wire.

Code: `src/core/signal_contract.py, in emit`

| Emitter | When it writes | What it reports | Code |
| ------- | -------------- | --------------- | ---- |
| `charts.indicator.toggled` | Once per box press | The overlay, the state asked and the build. It reads ok when the painter's state after the press is the state asked. | `src/gui/native_chart.py, in ChartPainter.set_overlay` |
| `charts.indicators.drawn` | Once per set of candles that keeps at least one, after the values are worked out | The market, the candle size, the candles given, the earlier candles that fed the formulas and were not drawn, the overlays shown and each one's value. It reads ok when every shown overlay has a value on the last candle. | `src/gui/native_chart.py, in ChartPainter.set_candles` |
| `charts.theme.applied` | Once per theme applied | The theme, the build and the market. It reads ok when every colour role came from that theme. | `src/gui/native_chart.py, in ChartPainter.set_theme` |
| `charts.annotations.drawn` | When a paint's counts change | The markings drawn against the markings given, inside the price area. It also gives the fills given, the fills outside the view, older and newer, the fills off the price scale, and the marks drawn on the sub-panes. | `src/gui/native_chart.py, in ChartPainter._emit_annotations` |
| `charts.ata.rendered` | When a called market's chart draws | The overlays the painter shows against the call's overlays. With them come the market, the candle size, the list, the chart's size, the direction, the candle count and the build. | `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._draw_call`; `src/gui/react_charts_tab.py, in ChartsTabReact._feed_call` |
| `charts.view.changed` | Each time the view moves | The view held against the view asked, and the reason: zoom, y_zoom, pan or reset. | `src/gui/native_chart.py, in ChartPainter._emit_view` |
| `charts.crosshair.shown` | At most once a quarter second per painter | The candle under the pointer against the candle the drawing placed. The drawing is the Qt paint, or the React page's crosshair ask. | `src/gui/native_chart.py, in ChartPainter._emit_crosshair` |

The Qt tab writes five more health checks of its own.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab`

| Emitter | What it reports | Code |
| ------- | --------------- | ---- |
| `charts.13.001.invariant.panels_mounted` | That the one chart exists, at most once every 30 seconds | `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.update_charts` |
| `charts.13.002.postcondition.panel_symbols_current` | How many Live list entries follow a market other than their bot's market, at most once every 30 seconds | `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.update_charts` |
| `charts.13.003.postcondition.timeframe_rearmed` | That a change of candle size made the next pass fetch again | `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._on_tf_changed` |
| `charts.13.004.postcondition.panel_refreshed` | The candles on the chart against the candles the fetch brought, with the outcome and the feed | `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.fetch_chart_data` |
| `charts.13.005.invariant.panels_fresh` | How many markets on both lists have gone more than 90 seconds without a fetch, at most once every 30 seconds | `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._emit_freshness` |

## The React page

The React tab builds one web view the first time it shows, and loads one page. The page holds every script and its style sheet inside it, so it fetches nothing.

Code: `src/gui/react_charts_tab.py, in ChartsTabReact.build_panel`; `src/gui/react_charts_tab.py, in panel_html`

The page holds the design tokens, the theme engine, the shared widgets, the header strip and the tab's own module. Its chart slot shows the painter's picture, so the page holds no chart module of its own.

Code: `src/gui/react_charts_tab.py, in roster`; `src/gui/react_charts_tab.py, in CHILD_MODULES`

```python
#: Modules ``trade_charts_tab.js`` mounts into its own chart slot. None: the
#: slot shows the image ``ChartPainter`` paints, so ``native_chart.js`` is
#: not carried.
CHILD_MODULES: tuple[str, ...] = ()
```

The page talks to the tab over one console channel. Each question leaves the page as one console line, and the tab answers it. The answer comes back by the question's own number.

Code: `src/gui/react_charts_tab.py, in ChartsTabReact.run_ask`

The tab answers five kinds of question: its own state, the chart picture, the pointer view, the shell chart's state and the design tokens. A state question can also carry a press of an arrow, the ticker menu, the list button, the candle size menu or one box. As a result, each press changes what the window holds.

Code: `src/gui/react_charts_tab.py, in ChartsTabReact._answer`

The chart slot asks for the picture at its own width and height, and at the page's pixel scale. The tab gives the painter what the panel holds, and answers with a PNG picture as a data link. The slot shows it as one image.

Code: `src/gui/react_charts_tab.py, in ChartsTabReact.chart_image`

The chart's frame is a part of the page that the tab declares and React never fills. The picture and the crosshair layer go inside it.

Code: `src/gui/web/trade_charts_tab.js, in ChartMount`

When nothing it reads has changed, the tab sends the last picture again. It checks the panel, the overlays, the theme, the view, the price padding, the size and the pixel scale. Otherwise the painter paints again, and the window's own thread encodes the picture. The header holds the price, so a moving price paints a new picture on most passes.

Code: `src/gui/react_charts_tab.py, in ChartsTabReact._image_key`

The tab redraws when its width changes. A resize starts a 120-millisecond timer again, and when the timer ends the tab sends its values again. When the tab refuses a picture request, the slot names the refusal instead of drawing over it.

Code: `src/gui/react_charts_tab.py, in RESIZE_SETTLE_MS`; `src/gui/web/trade_charts_tab.js, in renderChartMounts`

The tab's style sheet sets the colours, the borders and the type. It also sets a few spaces. The ticker has side padding, and the candle size menu has a 90-pixel width limit. The legend and the toggle row have gaps, and the scroll bar is 10 pixels. Every colour in the sheet comes from a theme variable, and the design tokens module writes each token onto the page.

Code: `src/gui/react_charts_tab.py, in STYLE_ASSETS`

The heights, widths and fonts of the controls come from the values the tab sends, on each control's own style. The panel has a border and a rounded background, and the toggle row has a line above it. An arrow with only one market to step through goes grey. Each box takes its size from the box figure the tab sends.

Code: `src/gui/main_tabs/trade_charts_tab_surface.py, in selector_values`

The page draws no header line of its own. The header line that the painter draws inside the picture is the one both builds show.

Code: `src/gui/native_chart.py, in ChartPainter._draw_header`

Before the tab sends its values, it colours each box and the two legend labels from the painter's theme.

Code: `src/gui/react_charts_tab.py, in ChartsTabReact._dressed`

## The other chart

A second chart is in the code: a web chart that runs inside the browser engine that comes with the Qt library. The Charts tab does not use it. Only the stock window builds it, and the program builds no stock window, so no screen shows it.

Code: `src/gui/tradingview_chart.py, in TradingViewChart`; `unreached/gui/stock_main_window.py, in StockMainWindow._setup_ui`

```python
from src.gui.tradingview_chart import TradingViewChart

self._chart = TradingViewChart(symbol="AAPL", theme="dark")
```

## Bridge

Three bridge methods serve this screen in the desktop shell, the Electron front end. While the program runs, the tab's state method reads the live fleet.

Code: `src/core/desktop_bridge.py, in build_registry`; `src/gui/main_tabs/trade_charts_tab_surface.py, in bind_live`

| Bridge method | What it serves | Code |
| ------------- | -------------- | ---- |
| `native_chart.state` | The shell's own chart, drawn by its native chart page | `src/gui/main_tabs/native_chart_surface.py, in view_model`; `src/gui/web/native_chart.js` |
| `trade_charts_tab.state` | The Charts tab page | `src/gui/main_tabs/trade_charts_tab_surface.py, in view_model`; `src/gui/web/trade_charts_tab.js` |
| `tradingview.chart` | The web chart page | `src/gui/main_tabs/tradingview_chart_surface.py, in view_model`; `src/gui/web/tradingview_chart.js` |

The shell's chart draws from its own model. The model checks candles as the painter does, and it sends the count of refused candles beside the candle count.

Code: `src/gui/main_tabs/native_chart_surface.py, in build_view_model`

The model's dotted price lines use the same steps the painter takes from the fitted price range. The shell's chart draws those steps.

Code: `src/gui/main_tabs/native_chart_surface.py, in price_grid`; `src/gui/web/native_chart.js, in GridLines`

The shell's chart reports a fault for each declared field that a frame does not carry. Its declared fields leave out the count of refused candles, so that check does not cover it. Nothing reads the model's list of step names.

Code: `src/gui/web/native_chart.js, in checkFields`; `src/gui/main_tabs/native_chart_surface.py, in STEP_NAMES`

Back to [the subsystem index](README.md).
