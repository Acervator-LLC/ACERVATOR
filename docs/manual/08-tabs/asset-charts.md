# Asset Charts

Now: the tab bar names this tab Charts (`src/gui/main_tabs/main_window_surface.py, in CHARTS_TAB`).

Reference. One candlestick chart, stepped between the markets the bots trade and the markets ATA-SMP has called.

## What builds it

The main window builds the tab once. It builds the React tab or the Qt tab, whichever the running build draws. A React tab that fails to build falls back to the Qt tab.

`src/gui/main_tabs/charts_tab.py, in ChartsTabMixin._build_charts_tab`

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

The tab holds one chart. Both builds answer the calls below. The Qt tab answers them itself (`src/gui/widgets/trade_charts_tab.py, in TradeChartsTab`), and the React tab answers them through its model (`src/gui/main_tabs/trade_charts_tab_surface.py, in TradeChartsTabModel`).

| Call | What it does |
| ---- | ------------ |
| `update_charts` | Rebuilds the Live list from one pass of bot statuses, then redraws the market on screen |
| `fetch_chart_data` | Fetches the candles of the market on screen |
| `set_ata_source` | Takes the callable that lists the markets ATA-SMP has called |
| `set_ata_call_source` | Takes the callable that answers one called market's chart |
| `set_theme` | Repaints the chart, its boxes and its labels in one theme |
| `push_synthetic_candles` | Draws one Nuclear Mode scenario on the Live list, with no fetch |

An Extractor bot, and a symbol that holds a wildcard, stay off the Live list. The dashboard pass calls `update_charts` on each fleet refresh, and every two seconds while no fleet refresh lands (`src/gui/main_window.py, in MainWindow._setup_refresh_timer`).

A fetch through the venue's connector runs on every ask, and the shared data pool asks the venue once after each candle closes. With no connector, the market on screen refetches at most every 30 seconds (`src/gui/main_tabs/trade_charts_tab_surface.py, in FETCH_THROTTLE_S`). A timeframe change clears the candles drawn at the size before it and re-arms the fetch.

A fetch answer draws only while the chart still shows the market and the timeframe it asked for, with no ATA-SMP call drawn. Any other answer, or its error, draws nothing and does not count as a fetch, so the next pass fetches the market on screen (`src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._still_shows`).

## The Live and ATA-SMP lists

The arrows, the ticker menu and the counter walk one of two lists. Live holds the markets the bots trade. ATA-SMP holds the markets the TA engine has called and queued. The list toggle is the first control of the control row, and it reads the list on screen: Live or ATA-SMP.

A press swaps the list, points the chart at that list's own shown market and rewrites the header. Each list keeps its place, so a return to Live shows the same market again. A market on both lists keeps one symbol and draws two pictures, the bot's and the call's, so a press clears the followed symbol before the chart follows the shown market.

`src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.toggle_list`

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

A market joins the ATA-SMP list when it reaches the Ready to Send bucket. It does not have to be posted. A call that is queued and then declined stays on the list, because the bucket is the trigger. The newest call's vote wins (`src/trading/ata_spm_push.py, in PushBoard.watched_markets`).

The tab holds no list of called markets of its own. It reads them through a callable the Market Inspector hands it, so the list on screen and the calls phase seven watches are one set of markets (`src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._wire_ata_chart_list`).

The tab writes no entry the source did not answer. With no source bound, or with an empty bucket, the ticker reads No called market, the counter reads 0 of 0 and the arrows go grey. A hint in the control row says what the list waits for (`src/gui/main_tabs/trade_charts_tab_surface.py, in ATA_EMPTY_HINT`).

A Nuclear Mode scenario belongs to a bot, so it returns the tab to the Live list before it draws (`src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.push_synthetic_candles`).

## The control row

One control row sits at the top of the tab. From the left it holds the list toggle, the previous arrow, the ticker menu, the next arrow, the counter, the empty-list hint, the TF word and the timeframe menu. A stretch follows, then the two legend labels and the feed label at the right edge. Each control is 26 pixels tall, and two controls stand 8 pixels apart.

The arrows carry U+25C0 and U+25B6, set in the symbol family at 16 pixels, in a button 34 pixels wide. The list wraps, so neither arrow dead-ends. With one market or none, both arrows go grey. With none, the ticker reads No asset and the counter reads 0 of 0. The buttons and the menus take the small type size in the UI family. The counter, the hint and the labels take the caption size, and the counter and the hint take the low text colour.

The chart fills the tab's width between the control row and the toggle row. The toggle row is one line of fourteen boxes in overlay order, left-aligned. Each box is 12 pixels square, under the caption line height, and its label takes the overlay's colour at the caption size (`src/gui/native_chart.py, in TOGGLE_STYLE_FORMAT`).

The Qt tab lays the row as one horizontal layout. The chart panel builds the TF word, the timeframe menu and the three labels, and the tab places them in its row (`src/gui/native_chart.py, in ChartPanel.timeframe_widgets`). The React page draws the same row from the values the surface sends (`src/gui/main_tabs/trade_charts_tab_surface.py, in selector_values`).

The surface declares three tab rows: the control row, the chart and the toggle row. The page raises a fault when a payload names another count (`src/gui/web/trade_charts_tab.js, in checkSlots`).

`src/gui/main_tabs/native_chart_surface.py, in CONTROL_HEIGHT_PX`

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

One painter draws the chart in both builds. It paints with QPainter onto any surface it is handed, with no browser and no window behind it. Every candle body is a Heikin-Ashi body (`src/gui/native_chart.py, in ChartPainter.paint_to`).

The Qt chart is the painter in a widget that takes a mouse. The chart panel holds it in a scroll area, with the toggle row under it (`src/gui/native_chart.py, in ChartPanel`).

The React page shows the image the painter paints (`src/gui/native_chart.py, in paint_image`). The ATA-SPM post images come from the same painter, so one chart looks one way in the Qt tab, in the React tab and in a post (`src/gui/native_chart.py, in render_chart_png`).

The header line names the symbol, the price and the bot state, then the timeframe, the feed, the candle count and the count of invisible and on-book positions (`src/gui/main_tabs/native_chart_surface.py, in header_parts`). The OHLC row under it carries the last candle's open, high, low and close, the change in price and in percent, and the volume. A failure message draws under the header line.

Three record types carry everything drawn over the candles.

| Record | Draws |
| ------ | ----- |
| `Candle` | One open, high, low, close and volume bar |
| `TradeMarker` | One fill, drawn as its hermetic character |
| `PositionMarker` | A position, with an icon for its visibility mode |

The position record carries the visibility mode. An invisible position draws a filled diamond, and a position on the venue's order book draws an open square with a dot (`src/gui/native_chart.py, in ChartPainter._draw_positions`).

`src/gui/native_chart.py, in PositionMarker`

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

The setters name what they place.

| Setter | Places |
| ------ | ------ |
| `set_candles` | The candle series |
| `set_trade_history_markers` | The fills on record |
| `set_positions` | The positions, invisible and on the order book |
| `set_landing_strip` | The landing strip band |
| `set_target_balance_lines` | The Target Balance anchor and ceiling lines |
| `set_fire_armed_state` | The fire glow of an armed scrum or fold |
| `set_call` | A called market's reversal badge and reading strip |
| `set_caption` | A called market's caption band |
| `set_source_label` | The feed the candles arrived on |
| `set_error` | A failure message in place of the panel body |

## The pointer

The chart answers five pointer inputs the same way in both builds. A hover draws a crosshair with a price badge, a time badge and a readout of the candle under it. A wheel tick zooms about the pointer, and the wheel with Ctrl held changes the price padding. A drag pans, a double-click fits every candle again, and a leave takes the crosshair off.

Both builds answer the inputs through one set of painter methods, which call the pure window steps of the chart's surface (`src/gui/main_tabs/native_chart_surface.py, in zoom_window`). The drag state lives on the painter. A zoom stops at eight candles, and the window never runs past the first or the last candle.

The Qt widget's mouse handlers call those methods (`src/gui/native_chart.py, in CandlestickChart.mouseMoveEvent`). The React page draws the crosshair itself, so a hover repaints nothing. A zoom, a pan and a reset ask the tab, which moves the painter's window and answers the repainted image with its geometry in one round trip (`src/gui/react_charts_tab.py, in ChartsTabReact.chart_view`).

`src/gui/native_chart.py, in ChartPainter.wheel_turned`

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

The readout holds six candle rows: the open, the high, the low, the close, the change and the volume. One row per fill on that candle follows them (`src/gui/main_tabs/native_chart_surface.py, in readout_lines`).

Every image answer carries the geometry of the last paint: the pane rect, the price scale, the candle column, the window, each visible candle's time label and readout rows in the theme's colours, and a picture of each mark those rows name (`src/gui/native_chart.py, in ChartPainter.geometry_payload`). The page draws the solid crosshair, both badges and the readout box on a canvas over the image, at the positions the painter uses (`src/gui/web/trade_charts_tab.js, in drawCrosshair`).

The page writes what it drew on the chart host: the crosshair's x and y, its candle and the readout. A pointer leave clears the canvas and those attributes. The price badge is the one text the page formats itself, from the price bands the painter's price format reads (`src/gui/main_tabs/native_chart_surface.py, in PRICE_FORMAT_BANDS`).

A drag sends one move at a time. A move that arrives while one is in flight waits, and the latest goes when the answer lands (`src/gui/web/trade_charts_tab.js, in sendDrag`).

## Indicators on the chart

The chart computes no series of its own. It asks the engine's indicator classes for one entry per candle, and a draw method skips an entry with no value (`src/gui/native_chart.py, in ChartPainter._compute_indicators`).

ADX, Supertrend, Z-Score, KER and RSI each answer the series through one method, and each vote reads that same method. Slingshot's series reads the rows its vote reads. A line on the chart and a vote in the Voting Panel are one arithmetic (`src/trading/indicators/adx.py, in ADXIndicator.lines`).

ADX answers +DI, -DI and ADX. Supertrend answers its line, its side and the ATR under it. Z-Score answers a bar with the smoothed score, the two projected prices and the window figures. KER answers the ratio, RSI answers Wilder's RSI, and Slingshot answers a bar with the squeeze state, the release, the snapback and the momentum.

A bot's chart hands the Z-Score the turns that chart remembers, the memory the bot's vote reads, so on the same candles the chart draws at its newest candle the zone the vote reads (`src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.fetch_chart_data`). A call's chart and a Nuclear Mode chart hand it none (`src/gui/native_chart.py, in ChartPainter.set_turns`).

The overlay registry holds fourteen overlays: the twelve Voting Panel indicators in the panel's own order, then the Z-Score algo point and BB Bullseye. A new overlay is one entry in the registry and one draw method, and nothing else lists them (`src/gui/native_chart.py, in CHART_OVERLAYS`).

| Toggle | Pane | What it paints |
| ------ | ---- | -------------- |
| BB | price | Bollinger Bands (20, 2σ) with a cloud fill |
| Vortex | sub-pane | VI+ and VI- (14) against the 1.0 reference |
| MACD | sub-pane | The MACD line, its signal and its histogram (12, 26, 9) |
| SRsi | sub-pane | Stochastic RSI (14, 14) on 0..1, with 0.2 and 0.8 ruled |
| Ichi | price | The Ichimoku cloud: Tenkan, Kijun, Span A and Span B, shifted 26 |
| Vol | volume strip | The volume bars |
| Sling | price | A diamond at each squeeze release, signed by momentum, and a circle at the first bar of each snapback |
| ADX | sub-pane | +DI, -DI and ADX (14) on 0..100, with 20 and 25 ruled |
| STrd | price | The Supertrend line (10, 3.0), under price while bullish and over it while bearish |
| ZSc | sub-pane | The smoothed Z-Score (144) on a symmetric scale of at least 3, with +2 and -2 ruled |
| KER | sub-pane | The Kaufman Efficiency Ratio (10) on 0..1 |
| RSI | sub-pane | Wilder's RSI (14) on 0..100, with 30 and 70 ruled |
| ZPt | price | The resistance and support prices the reversals project |
| BBull | price | The ±0.5% and ±0.2% envelopes on the upper and lower Bollinger bands |

The sub-panes sit under the volume strip in registry order: Vortex, MACD, Stoch RSI, ADX, Z-Score, KER and RSI. A sub-pane draws only while its overlay is on and its series holds values.

An overlay that paints a mark or a fill over the price pane starts off: Sling, ZPt and BBull. The other eleven start on (`src/gui/main_tabs/native_chart_surface.py, in INDICATOR_OCCLUDES`).

Each box carries a description of what its overlay paints, and no description names a colour. The three that start off say so in their own description (`src/gui/main_tabs/native_chart_surface.py, in INDICATOR_TOOLTIPS`).

Both builds flip an overlay through one painter method, which also writes the toggle emitter (`src/gui/native_chart.py, in ChartPainter.set_overlay`). The Qt box calls it. The React box asks the tab, which calls it, and the box reads the painter's own state back off the answer (`src/gui/web/trade_charts_tab.js, in overlayChosen`).

`src/gui/main_tabs/native_chart_surface.py, in INDICATOR_TOGGLES`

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
)
```

The complete voter set and the maths behind each indicator belong to
[the Indicator Voting Panel](../07-indicators.md).

## Sub-pane height and the bottom bar

Every sub-pane draws at one readable height. A sub-pane is a label row one tag tall over a plot of seven tag-tall bands: two over the upper ruled level, the upper level, the value tag at the middle, the lower level, and two under it. A tag is 14 pixels, so a sub-pane is 14 + 7 x 14 = 112 pixels (`src/gui/main_tabs/native_chart_surface.py, in SUB_PANE_READABLE_PX`). The lines and the ruled levels plot under the label row, never through it.

The chart's natural height is the height of the panes that are on. With the volume strip and the seven sub-panes it is 28 + 18 + 220 + 28 + 7 x 112 + 18 = 1096 pixels (`src/gui/native_chart.py, in ChartPainter._natural_height_for_panes`). On the tab the price pane never takes less than 220 pixels. A taller panel gives the rest to the price pane, and a shorter panel scrolls.

On the Qt panel the chart sits in a scroll area with a vertical bar as needed. On the React page the chart mount scrolls the same way, and the image is never shorter than the natural height (`src/gui/react_charts_tab.py, in ChartsTabReact.chart_image`). A wheel over the chart zooms and never scrolls. The toggle row sits under the scroll host at the tab's foot, and no drag moves it.

The bottom bar is an 8-pixel strip along the chart's bottom edge, marked by three short dashes on the Qt widget. A press in the strip and a drag down set the chart's height, and every sub-pane keeps the share of the chart it holds at the natural height. One drag raises the price pane and every oscillator together, and each pane's top stays the bottom of the pane above. Dragged up, the height stops at the natural height. Over the strip the pointer shows the vertical resize arrows in both builds.

Both builds set the dragged height through one painter method (`src/gui/native_chart.py, in ChartPainter.set_pane_drag_height`). The Qt widget drives it from its mouse handler, and the tab drives it from the press, drag and release the React page sends (`src/gui/react_charts_tab.py, in ChartsTabReact.chart_view`).

A venue image of fixed height folds instead. Each sub-pane shrinks toward 28 pixels, then the reading strip folds to voter names, then the price pane shrinks toward 120 pixels. A height under the least layout writes no image and answers a note naming the least height (`src/gui/native_chart.py, in render_chart_png`).

`src/gui/main_tabs/native_chart_surface.py, in sub_pane_height`

```python
def sub_pane_height(dragged_height_px: int, readable_height_px: int) -> int:
    """The sub-pane height a grip drag to ``dragged_height_px`` asks for.

    Every sub-pane keeps the share of the widget it holds at
    ``readable_height_px``, the height the panes draw at with each sub-pane at
    ``SUB_PANE_READABLE_PX``, so a drag of the bottom bar grows the price pane
    and every sub-pane together and never returns under
    ``SUB_PANE_READABLE_PX``.
    """
    if readable_height_px <= 0:
        return SUB_PANE_READABLE_PX
    scaled = SUB_PANE_READABLE_PX * int(dragged_height_px) // int(readable_height_px)
    return max(SUB_PANE_READABLE_PX, scaled)
```

## Draw quality

The paint pass reads the device pixel ratio of the surface it paints, and it holds one device pixel as a logical length (`src/gui/native_chart.py, in ChartPainter.paint_to`).

Every stroke pen's width is its logical width scaled to whole device pixels, never under one. The logical widths 0.8, 1.0, 1.2, 1.4 and 1.5 draw 1, 1, 1, 1 and 2 device pixels at a ratio of 1.0, and 1, 1, 2, 2 and 2 at 1.25. Lines draw anti-aliased.

Axis rules draw aliased, one device pixel wide, on coordinates snapped to the centre of a device pixel: the grid, the pane separators, the ruled levels, the reference lines and the MACD zero line. Bars draw aliased on whole device pixels: the volume bars and the MACD histogram. A wick is a share of one candle column, never under one device pixel, and a candle border is one device pixel.

Every line on the chart draws solid: the grid, the last price, the Target Balance lines, the indicator lines, the strip's edges, the position line and the crosshair. No pen dots or dashes a line in either build (`src/gui/native_chart.py, in ChartPainter.paint_to`).

The image the React page shows holds the display's pixels: its width in device pixels is the slot's width times the device pixel ratio (`src/gui/native_chart.py, in paint_image`).

The header symbol is set in the design system's UI family at the card-title size, bold. The OHLC row is set in the mono family at the small size, bold. The value field, the axes, the tags and the caption are set in the mono family at the caption size (`src/gui/native_chart.py, in caption_font`).

`src/gui/main_tabs/native_chart_surface.py, in device_pen_width`

```python
def device_pen_width(width_px: float, ratio: float) -> float:
    """``width_px`` logical pixels scaled by ``ratio`` to whole device pixels, never
    under one, given back in logical pixels."""
    scale = float(ratio) if float(ratio) > 0 else 1.0
    return max(1, round(float(width_px) * scale)) / scale
```

## Theme

The painter holds no colour of its own. Each colour it paints is one role, and each role names a theme field and an alpha (`src/gui/native_chart.py, in ChartPainter.PALETTE_ROLES`). The toggle table carries a theme field per entry, not a colour.

A press on the Theme menu that changes the theme or the accent reaches the painter in both builds, and a press on the theme the window already wears reaches nothing (`src/gui/theme_engine.py, in ThemeManager.apply_to_windows`). The window's theme switch calls the Charts tab, the tab calls the painter, and the painter resolves every role again (`src/gui/main_window.py, in MainWindow._switch_theme`). The toggle boxes and the legend labels read their colours from the painter, so they follow the press too.

At build the painter starts in the theme the window is in. A venue image paints in that theme too when its caller names none (`src/gui/native_chart.py, in theme_in_force`).

A theme that lacks a field keeps the default theme's value for that role, and the theme emitter names how many roles the theme resolved.

`src/gui/native_chart.py, in ChartPainter._apply_tokens`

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

The chart marks each trade the History tab holds for the market on screen with its hermetic character, in both builds (`src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._draw_history`). A trade the History does not hold draws no mark. A called market on the ATA-SMP list and every venue image carry no mark. The chart reads no Fold Tranche.

Each History row is a venue fill, or the part of a bot's booked piece that no venue fill covers yet; see [the History tab](history.md). The window builds the History after the Charts tab, so the Charts tab reads it at each pass under the name the window gives it. Each read first has the History take in the rows its store gained, so a fill a bot books marks on the next pass with the History tab closed (`src/gui/main_tabs/trade_charts_tab_surface.py, in followed_state`). The Charts tab never calls a venue. A History row with no buy or sell side, or with no positive price or stamp, gives no mark (`src/gui/main_tabs/trade_charts_tab_surface.py, in history_fills`).

When the History has never fetched and no fetch is in flight, the Charts tab asks it to refresh once, the same call the window makes when the History tab opens. The Charts tab also listens once for the History's refresh, so landed rows redraw the market on screen before the next pass (`src/gui/main_tabs/trade_charts_tab_surface.py, in history_never_fetched`).

No tab marks a fill from the bus. A bot's fill marks once the History holds it: first as the bot's booked piece, then as the venue's fill when the venue answers for it.

The React tab hands the History's rows and fetch stamp to its model, and the model puts the fills on the chart before the bot's own annotations (`src/gui/react_charts_tab.py, in ChartsTabReact._read_history`).

A fill draws as one of two hermetic characters. A sell draws U+1F761, ALCHEMICAL SYMBOL FOR DISSOLVE. A buy draws U+1F75F, ALCHEMICAL SYMBOL FOR PRECIPITATE: a substance that leaves solution and re-forms solid, which is what a fold does. The alchemical block carries no COAGULATE character.

One function draws every mark: on the Charts tab in both builds, in its readout and on the Simulator's playback chart (`src/gui/native_chart.py, in paint_mark`). It fills the character's outline, taken from the symbol family, which names Segoe UI Symbol first, so nothing clips the character. The mark sits on the candle whose interval holds the fill's stamp, in its role's marker colour.

A mark's ink is a twentieth of the price pane tall. Its width is the character's own: a scrum's mark is half as wide as it is tall, and a fold's mark is 1.7 times as wide. A mark that would cross the edge of the price pane moves inside it, so it draws whole.

No mark carries a written tag on the chart. The readout names each fill's role and price, and the bot's tags sit in the price scale.

The crosshair's readout names every fill on the candle under the pointer. Each fill row opens with the fill's mark at the readout's text size, then its role and its price in the marker's colour (`src/gui/main_tabs/native_chart_surface.py, in fill_row`). The page's canvas draws the same rows from the image's geometry, and it draws each mark from the picture the painter made of it (`src/gui/native_chart.py, in mark_image_uri`).

`src/gui/main_tabs/native_chart_surface.py, in MARK_GLYPHS`

```python
MARK_GLYPHS = {
    SCRUM_SIDE: {"name": DISSOLVE_GLYPH},
    FOLD_SIDE: {"name": REFORM_GLYPH},
}
```

## How far back the chart reaches

One fetch asks for 300 candles, so a fill draws only on a candle that fetch brought back. A fetch is one request at every timeframe. 300 is the lower of the two Coinbase candle routes' one-request ceilings: 300 on Coinbase Exchange (`src/trading/stone_tablets/ra_fetcher.py, in RA_CHUNK_DAYS`) and 350 on Advanced Trade (`src/trading/stone_tablets/ra_fetcher.py, in FUTURES_CANDLE_CAP`).

The surface declares the count once, and the Qt tab imports it.

| Timeframe | Window of 300 candles | Reaches a fill this old |
| --------- | --------------------- | ----------------------- |
| 5m | 1.042 days | one day |
| 1h | 12.500 days | twelve and a half days |
| 1d | 300.000 days | ten months |
| 1w | 2100.000 days | five years nine months |

The paint pass counts each fill it refuses, under its reason: older than the first candle, newer than the last, or at a price off the drawn scale. The header carries one phrase per reason that counted anything, such as "3 fills older than this chart". A chart that refuses no fill carries none of them (`src/gui/native_chart.py, in ChartPainter._refused_fill_texts`).

`src/gui/main_tabs/trade_charts_tab_surface.py, in FETCH_LIMIT`

```python
#: Candles one fetch asks for, and so the span a fill's glyph can land in;
#: 300 is the Coinbase candles route's one-request ceiling, recorded as
#: ``RA_CHUNK_DAYS``. ``src.gui.widgets.trade_charts_tab`` imports this name.
FETCH_LIMIT = 300
```

## Bot annotations

The Live list draws the shown bot's annotations: the Target Balance lines, the landing strip, the fire glow and the position (`src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._decorate_current`). Each carries a tag inside the price scale: a badge filled in the line's colour over the chart's ground, with the theme's ground colour for text. The tags stack in price order so that none covers another, and a tag too wide for the scale takes two lines (`src/gui/native_chart.py, in ChartPainter._draw_scale_tags`).

The target line and the ceiling line are solid, and their tags read TARGET and CEILING with their prices. Each price is a dollar figure over the units held and the quote rate: the anchor for the target, and the cycle-open target plus the whole cycle cap for the ceiling (`src/gui/main_tabs/trade_charts_tab_surface.py, in target_balance_lines`).

The landing strip is a band between the side's Bollinger band and its tolerance edge, over the strip's candles at the bot's own timeframe. Its tag names the side and the candle count. It draws from the bot's own proximity reading (`src/gui/main_tabs/trade_charts_tab_surface.py, in landing_strip`).

The fire glow is a gradient at the right edge of the price pane, tagged SCRUM ARMED or FOLD ARMED. The position is the venue's average entry with the units held, drawn as its line, its icon and a POSITION tag (`src/gui/main_tabs/trade_charts_tab_surface.py, in position_reading`).

`src/gui/native_chart.py, in ChartPainter._strip_bounds`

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

## The ATA-SMP picture

A called market on the ATA-SMP list draws the picture its venue images carry. The chart takes the call's own candles at the call's timeframe, and it fetches nothing for that market. The overlays on are exactly the ones the venue images switched on. The badge names the same direction, the reading strip carries the same readings, and the caption band carries the root image's caption (`src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._draw_call`).

A called market has no bot behind it, so its chart draws no fill glyph, no target line, no landing strip, no fire glow and no position marker. A listed market with no call held, because no run in this session called it, names no exchange, so its chart draws the line saying so and no candle (`src/exchange/chart_data.py, in NO_VENUE_FORMAT`).

The boxes at the bottom follow the picture. The panel sets each box to match with its signals blocked, so no press is counted, and the React page reads the same set off its payload (`src/gui/native_chart.py, in ChartPanel.show_only`).

The tab holds the Live list's overlay set and timeframe the moment a call draws. It puts both back when the list returns to Live or moves to a market with no call, and the badge, the strip and the caption clear at the same moment (`src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._leave_call`).

Phase three keeps, on each chart it pulls, the candles the images drew and the overlay keys they switched on. The Inspector's sector board turns each pulled call into one record per symbol when the run lands, and the newest call per symbol is the one drawn (`src/trading/ata_spm.py, in SectorBoard.chart_call`). The Charts tab reads that record through a second callable beside the one that lists the markets.

Only a chart that carries a call draws the value field. Every venue image and the ATA-SMP list hand the painter a direction, and the Live list never does (`src/gui/native_chart.py, in ChartPainter.draws_value_field`).

The value field sits at the lower-left corner of the price pane. It holds one caption-size line per overlay that is on: the label in the overlay's colour and the value in the axis text colour. It sits on the theme's chart ground at alpha 205, so the candles under it stay faint, inside a one-pixel border in the grid colour, 6 pixels in from the pane's left and bottom edges. Lines past the pane's room are not drawn (`src/gui/native_chart.py, in ChartPainter._draw_legend`).

No surface draws a legend band, and the OHLC row sits directly over the price pane.

`src/trading/ata_spm.py, in ChartCall`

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

## Where the candles come from

A chart reads its bot's own exchange at the size picked, and nothing else stands in: no other source, and no stored set of another size or another exchange (`src/exchange/chart_data.py, in ChartDataFetcher.fetch`).

A Robinhood bot's chart reads Robinhood's minute record alone, with or without a connector in reach, and draws its candles as they stand at that read. No other source stands in. With no candle in the record at the size picked, the chart draws the WAITING line, and a size the record does not build draws the refusal that names the sizes it does ([Robinhood's candles](../06-trading-tab.md#robinhoods-candles), `src/exchange/chart_data.py, in ChartDataFetcher._fetch_record`).

`src/exchange/chart_data.py, in RECORD_WAITS_FORMAT`

```python
RECORD_WAITS_FORMAT = (
    "WAITING: the {venue} minute record holds no {timeframe} candle of {symbol} "
    "yet. It gains one price in each minute a bot reads the price."
)
```

The venue's candles come from the shared data pool slot the bots read. The pool asks the venue once after each candle closes, and the forming candle closes at the pool's shared price (`src/exchange/chart_data.py, in ChartDataFetcher._fetch_exchange`). A broker's chart reads through the same `BrokerExchange` its bots trade through.

Where no candle is drawn, the chart draws one line that names the exchange and the cause, in both builds. A size the exchange does not serve is refused before any request, and the line names the sizes it serves (`src/exchange/timeframes.py, in refuse_unserved`). A read that fails names its cause, and so do an empty answer, an exchange with no connection open and a market that names no exchange.

`src/exchange/chart_data.py, in NO_VENUE_FORMAT`

```python
NO_VENUE_FORMAT = "{symbol} names no exchange, so this chart reads no candle."

NO_CONNECTION_FORMAT = (
    "{venue} has no connection open, so this chart reads no {timeframe} candle "
    "of {symbol}."
)

VENUE_REFUSED_FORMAT = "{venue} answered no {timeframe} candles of {symbol}: {cause}"

VENUE_EMPTY_FORMAT = "{venue} answered no {timeframe} candle of {symbol}."
```

Each row arrives as an `OHLCVCandle`.

## Prices the chart cannot read

Every price the chart reads passes one admission step before anything draws with it. The step admits a value only when its exact type is int or float and the number is finite (`src/trading/container/config.py, in as_finite_float`). A flag, a word, a missing value, a not-a-number, an infinity and an integer too large to hold are all refused. Nothing refused turns into a zero.

A candle passes when its open, high, low and close all pass (`src/gui/main_tabs/native_chart_surface.py, in candle_prices`). A refused candle is left out of the series and counted. Both builds take their series through one function, and the price axis admits again before it fits.

When no candle carries a readable high and low, the Qt chart draws "Price scale could not be fitted" in place of the candles, and the bridge chart publishes the same phrase (`src/gui/native_chart.py, in ChartPainter._paint_no_range`).

The header's count line names every candle missing from the picture. A series taken whole reads "30 candles". A series with one refused candle reads "29 candles, 1 unreadable", and a series with no readable candle reads "No candle carried a readable price" (`src/gui/main_tabs/native_chart_surface.py, in candle_count_text`). Both builds write the count line through one function, so they name a refused candle the same way.

The React tab reads each venue row before it feeds the painter, so one unreadable row costs that row alone, and a row too short to carry the four prices is refused too. It hands the count of dropped rows to the painter, which adds the candles it refuses itself (`src/gui/react_charts_tab.py, in ChartsTabReact._feed_painter`). A series that arrives empty rewrites the count line.

In the React tab's model, a row from a fetch, a call or a Nuclear Mode push passes one reader, which takes a fetched candle, a dict or a six-number row. One unreadable candle costs that candle alone (`src/gui/main_tabs/trade_charts_tab_surface.py, in candle_rows`). The six fields and the four prices are named once, in `CANDLE_FIELDS` and its price subset, so both builds read the same fields.

The Qt tab's Nuclear Mode push reads each candle by attribute or by key, and it hands the count it dropped to the chart, so the count line names it (`src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.push_synthetic_candles`).

The other stored prices pass the same step. A position with a refused price loses its own marker, and a refused Target Balance price hides its line. A fill without a readable price above zero is dropped (`src/gui/native_chart.py, in ChartPainter.set_trade_history_markers`).

The header shows the saved price of the bot on screen, through one step both builds call (`src/gui/main_tabs/trade_charts_tab_surface.py, in header_label`). A bot that has not fetched a price reports zero, so a zero names no price (`src/trading/container/config.py, in BotStats.current_price`).

| The saved price | The header |
| --------------- | ---------- |
| No price saved | The symbol alone |
| A zero | `{symbol}  •  no price yet  •  {state}` |
| A price the step refuses, or a negative | `{symbol}  •  price unreadable  •  {state}` |
| A readable price above zero | `{symbol}  •  ${price:.8f}  •  {state}` |

A negative reads as unreadable, because a market price below zero is not a price the chart can place. The tab writes the header last in each pass, after the glyphs and the bot's annotations (`src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.update_charts`).

`src/gui/main_tabs/native_chart_surface.py, in admit_candles`

```python
def admit_candles(candles: Sequence[Any]) -> tuple:
    """The candles `candle_prices` admits, and how many it refused.

    Both builds take the series through `admit_candles`, so `price_range`, the
    indicator series and the paint never meet a price they cannot read.
    """
    kept = [one for one in candles if candle_prices(one) is not None]
    return kept, len(candles) - len(kept)
```

## Emitters

Every emitter writes through the emitter network's one wire (`src/core/signal_contract.py, in emit`).

| Emitter | Written by | What it carries |
| ------- | ---------- | --------------- |
| `charts.indicator.toggled` | `src/gui/native_chart.py, in ChartPainter.set_overlay`, once per press | The key, the state asked and the variant; `ok` when the painter's state after the press is the state asked |
| `charts.indicators.drawn` | `src/gui/native_chart.py, in ChartPainter.set_candles`, once per set of candles that keeps at least one, after the series recompute | The symbol, the timeframe, the keys shown and each one's legend value; `ok` when every shown overlay holds a value on the last candle |
| `charts.theme.applied` | `src/gui/native_chart.py, in ChartPainter.set_theme`, once per theme applied | The theme, the variant and the symbol; `ok` when every palette role resolved from that theme |
| `charts.annotations.drawn` | `src/gui/native_chart.py, in ChartPainter._emit_annotations`, when a paint pass's counts change | The counts drawn against the counts fed inside the pane; the fills fed, the fills off the window, that figure split into older and newer, and the fills off the price scale |
| `charts.ata.rendered` | `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._draw_call` and `src/gui/react_charts_tab.py, in ChartsTabReact._feed_call` | The overlays the painter shows against the call's, with the symbol, the timeframe, the list, the size, the direction, the candle count and the variant |
| `charts.view.changed` | `src/gui/native_chart.py, in ChartPainter._emit_view`, each time the window moves | The window held against the window asked, and the cause: zoom, y_zoom, pan or reset |
| `charts.crosshair.shown` | `src/gui/native_chart.py, in ChartPainter._emit_crosshair`, at most once a quarter second per painter | The candle under the pointer against the candle the drawing pass placed: the Qt paint pass, or the page's crosshair ask |

## The React page

The React tab builds one web view on its first show and loads one page. The page carries every script and its style sheet inside it, so it fetches nothing (`src/gui/react_charts_tab.py, in panel_html`).

The page carries the design tokens, the theme engine, the shared widgets, the header strip and the tab's own module. Its chart slot shows the painter's image, so the page carries no chart module of its own.

The page reaches the tab over one console channel. Each ask leaves the page as one console line, the tab answers it, and the answer returns by the ask's own number (`src/gui/react_charts_tab.py, in ChartsTabReact.run_ask`).

The tab answers five methods: its own state, the chart image, the pointer view, the shell chart's state and the design tokens. The state ask also carries a press of an arrow, the ticker menu, the list toggle, the timeframe menu or one overlay box, so each one moves what the window holds (`src/gui/react_charts_tab.py, in ChartsTabReact._answer`).

The chart slot asks for the image at its own width and height and at the page's device pixel ratio. The tab feeds the painter what the panel holds and answers a PNG as a data URI, which the slot shows as one image element (`src/gui/react_charts_tab.py, in ChartsTabReact.chart_image`). The chart host is an element the tab declares and React never fills, and the image and the crosshair canvas go inside it (`src/gui/web/trade_charts_tab.js, in ChartMount`).

The tab answers the last image again when nothing it reads has changed: the panel, the overlays, the theme, the window, the price padding, the size and the ratio (`src/gui/react_charts_tab.py, in ChartsTabReact._image_key`). Otherwise the painter repaints and the PNG is encoded on the window's own thread. The header carries the price, so a moving price repaints the image on most passes.

The tab redraws when its width changes. A resize re-arms a 120-millisecond timer, and the timer pushes the payload again (`src/gui/react_charts_tab.py, in RESIZE_SETTLE_MS`). A refused image ask is named on the slot rather than drawn over (`src/gui/web/trade_charts_tab.js, in renderChartMounts`).

The tab's style sheet adds colour, border and type only (`src/gui/react_charts_tab.py, in STYLE_ASSETS`). Every colour names a design token with a fallback, and the design tokens module writes each token onto the page as a CSS variable. Every size and font a control takes arrives on its own style attribute from the payload. The panel takes a border and a rounded ground, the toggle row takes a rule above it, and an arrow with one market to walk goes grey. Each box's input takes its size from the box figure the payload carries.

The page draws no header line of its own, so the painter's header line inside the image is the one both builds show.

The tab colours each box and the two legend labels from the painter's theme before it sends the payload (`src/gui/react_charts_tab.py, in ChartsTabReact._dressed`).

`src/gui/react_charts_tab.py, in CHILD_MODULES`

```python
#: Modules ``trade_charts_tab.js`` mounts into its own chart slot. None: the
#: slot shows the image ``ChartPainter`` paints, so ``native_chart.js`` is
#: not carried.
CHILD_MODULES: tuple[str, ...] = ()
```

## The other chart

`src/gui/tradingview_chart.py` holds the QWebEngineView chart, which runs HTML and JavaScript inside the Chromium that PySide6 ships. The Charts tab does not use it. Its one construction site is the stock window, and the application builds no stock window, so no screen draws it.

`unreached/gui/stock_main_window.py, in StockMainWindow._setup_ui`

```python
from src.gui.tradingview_chart import TradingViewChart

self._chart = TradingViewChart(symbol="AAPL", theme="dark")
```

## Bridge

Three bridge methods serve this screen in the desktop shell (`src/core/desktop_bridge.py, in build_registry`). With the program running, the tab's state method reads the live fleet (`src/gui/main_tabs/trade_charts_tab_surface.py, in bind_live`).

| Bridge method | Renderer module |
| ------------- | --------------- |
| `native_chart.state` | `native_chart.js` |
| `trade_charts_tab.state` | `trade_charts_tab.js` |
| `tradingview.chart` | `tradingview_chart.js` |

The shell's chart draws from its own model. The model admits candles as the painter does, and it publishes the count of refused candles beside the candle count (`src/gui/main_tabs/native_chart_surface.py, in build_view_model`).

The model's dotted price ruling takes the steps the painter takes from the fitted price range (`src/gui/main_tabs/native_chart_surface.py, in price_grid`), and the shell's chart draws those steps (`src/gui/web/native_chart.js, in GridLines`).

The shell's chart raises a fault for each declared field a frame does not carry (`src/gui/web/native_chart.js, in checkFields`). Its declared fields do not name the refused-candle count, so that check does not guard it. The model's list of step names is read nowhere (`src/gui/main_tabs/native_chart_surface.py, in STEP_NAMES`).

Back to [the subsystem index](README.md).
