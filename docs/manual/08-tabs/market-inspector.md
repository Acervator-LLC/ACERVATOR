# Market Inspector Tab

Reference. The Market Inspector tab looks at markets over longer timeframes and proposes trades. Its left half scans markets and prepares the ATA-SMP posts. Its right half holds the posts that wait for approval, the Bot Swarm topology proposals and the Phantom Bot zone. The tab is the first step of [the promotion pipeline](promotion-pipeline.md).

Code: `src/gui/market_inspector.py, in MarketInspectorTab._build_ui`

## What builds it

The tab bar names this tab Inspector. At each start, Inspector is the fifth tab from the left.

Code: `src/gui/main_tabs/main_window_surface.py, in INSPECTOR_TAB`; `src/gui/main_tabs/main_window_surface.py, in BAR_TAB_ORDER`

The main window builds the tab once, during its own build. It connects the tab to the exchanges, the topology proposals and the fleet. It also connects the Simulator and Paper pushes, the Charts tab and the Trading Gate Activity pane. Then it adds the tab to the tab bar.

Code: `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._build_market_inspector_tab`

The React build, the default, gets the React tab, which draws the whole tab in one web view. The Qt build gets the Qt tab. The builder asks for one of the two and builds it. No second tab stands behind it.

Code: `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._build_market_inspector_tab`; `src/gui/variant_surface.py, in surface_class`; `src/_variant.py, in DEFAULT_VARIANT`

```python
def _build_market_inspector_tab(self) -> None:
    """Build the Inspector tab and add it to the main tab widget."""
    from ..variant_surface import MARKET_INSPECTOR, surface_class

    self._market_inspector = surface_class(MARKET_INSPECTOR)()
```

The React tab grows out of the Qt tab. It replaces the drawing with one web view, and it keeps the Qt tab's scan, fetch and press handlers.

Code: `src/gui/react_market_inspector_tab.py, in MarketInspectorReactTab`

The desktop shell, the Electron front end, loads the same page script as the React tab, so the two draw one page.

Code: `src/gui/react_market_inspector_tab.py, in TAB_SCRIPT_ASSETS`; `desktop/renderer/module_manifest.js`

The tab splits into two halves, side by side, and both halves open at the same width. The left half holds the ATA-SMP zone, Opposing Trades and Multi-Exchange Arbitrage. The right half holds ATA-SMP Ready to Send, Bot Swarm Topologies and Phantom Bot HTF Signals.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._build_ui`

## The six zones

The screen draws six zones, three down each side. One function names the left zones in screen order, and a second names the right zones. Both builds draw from those two functions, so a zone cannot show in one build and go missing in the other.

Code: `src/gui/main_tabs/market_inspector_surface.py, in left_module_rows`; `src/gui/main_tabs/market_inspector_surface.py, in right_zone_rows`

```python
def left_module_rows(
    run: Any,
    scan_state: Any,
    pair_count: Any,
    connectors: Any,
    sector_count: Any = 0,
    ata_note: Any = "",
    counts: Any = None,
) -> list:
    """The three left-side regions as key, title and status, in screen order."""
    return [
        [
            ATA_SPM_MODULE,
            ATA_SPM_GROUP_TITLE,
            ata_spm_zone_text(run, sector_count, ata_note),
        ],
        [
            OPPOSING_TRADES_MODULE,
            OPPOSING_TRADES_GROUP_TITLE,
            opposing_trades_text(scan_state, pair_count, counts),
        ],
        [ARBITRAGE_MODULE, ARBITRAGE_GROUP_TITLE, arbitrage_text(connectors)],
    ]
```

The left zones share the height of their half in fixed shares. The ATA-SMP zone takes two shares, and each of the other two takes one. The right zones take one share each.

Code: `src/gui/main_tabs/market_inspector_surface.py, in LEFT_MODULE_SHARES`; `src/gui/market_inspector.py, in MarketInspectorTab._size_zones`

```python
LEFT_MODULE_SHARES = (2, 1, 1)
```

Each zone's first row sits right under its title, in both builds. The Qt zones take their own group rule and layout margins, and the theme's group rule stays as it is for every other tab. The page zones take their own top padding.

Code: `src/gui/main_tabs/market_inspector_surface.py, in ZONE_GROUP_STYLE`; `src/gui/main_tabs/market_inspector_surface.py, in ZONE_LAYOUT_MARGINS_PX`; `src/gui/main_tabs/market_inspector_surface.py, in MODULE_MARGINS_PX`

```python
ZONE_GROUP_STYLE = "QGroupBox { padding-top: 0px; }"
ZONE_LAYOUT_MARGINS_PX = (9, 6, 9, 9)
```

Every zone works the same way. It shows one entry at a time, with a left arrow and a right arrow. A line says which entry is on screen, out of how many the zone holds. An arrow press wraps at both ends, so the last entry steps on to the first.

Code: `src/gui/main_tabs/market_inspector_surface.py, in step_to`; `src/gui/main_tabs/market_inspector_surface.py, in POSITION_FORMAT`

```python
def step_to(at: Any, total: Any, by: Any) -> int:
    """The entry index one arrow press moves to, wrapping at both ends."""
    count = int(total)
    if count <= 0:
        return 0
    return (int(at) + int(by)) % count
```

The entry's headline wraps at the entry's own width, so a short zone does not cut off its lines.

Code: `src/gui/market_inspector.py, in ProposalStepper`

```python
            head.addWidget(self.headline_label, 1)
```

A click on the entry opens it. An open entry adds four lines: the test, the window, the result, and why the entry is there. Every zone's open entry takes the same height, whatever buttons it carries.

Code: `src/gui/main_tabs/market_inspector_surface.py, in DETAIL_TEST_NAME`; `src/gui/main_tabs/market_inspector_surface.py, in zone_view`

```python
DETAIL_TEST_NAME = "Test"
DETAIL_WINDOW_NAME = "Window"
DETAIL_RESULT_NAME = "Result"
DETAIL_REASON_NAME = "Why it is here"
```

None of the four lines shows a name with nothing beside it. For a pair that passed, "Why it is here" names the limit the result cleared. For a pair that did not pass, it names the limit it missed. That limit is the Engle-Granger figure above its limit, the trace statistic short of its critical value, or both. "Result" names the statistic. A test that did not run has no statistic and no reason. Both lines then show a dash, the mark this tab shows for any figure it cannot state.

Code: `src/trading/pair_selection.py, in MethodResult.gate_text`; `src/trading/pair_selection.py, in MethodResult.statistic_text`; `src/trading/pair_selection.py, in GATE_NO_REASON_TEXT`

```python
GATE_P_ABOVE_FORMAT = "p {p_value:.4f} is above the {significance} required."
GATE_TRACE_SHORT_FORMAT = (
    "The trace statistic {trace:.1f} did not clear the {critical:.1f} required."
)
```

A zone with nothing in it keeps its waiting sentence as its headline, and its position line reads "0 of 0". An empty zone then reads as a state, not as a zone that failed to draw.

Code: `src/gui/main_tabs/market_inspector_surface.py, in POSITION_EMPTY_TEXT`; `src/gui/main_tabs/market_inspector_surface.py, in zone_view`

| Zone | What its line says while it holds nothing | Code |
| ---- | ---------------------------------------- | ---- |
| ATA-SMP | "No sector scanned yet. Light a Sector button or name a ticker, then press Scan Now." | `src/gui/main_tabs/market_inspector_surface.py, in ATA_SPM_NO_SECTOR_TEXT` |
| Opposing Trades | The scan state: not asked, running, or finished with its three counts | `src/gui/main_tabs/market_inspector_surface.py, in opposing_trades_text` |
| Multi-Exchange Arbitrage | The exchanges connected, or that no exchange source is wired | `src/gui/main_tabs/market_inspector_surface.py, in arbitrage_text` |
| ATA-SMP Ready to Send | "The last scan left no post. Nothing to approve." | `src/gui/main_tabs/market_inspector_surface.py, in READY_TO_SEND_NONE_TEXT` |
| Bot Swarm Topologies | One of three sentences, by scan state | `src/gui/main_tabs/market_inspector_topologies_surface.py, in empty_proposals_text` |
| Phantom Bot HTF Signals | "Phantom Bot source not wired." while no bot lookup is wired, else the count of bots it read | `src/gui/main_tabs/market_inspector_surface.py, in phantom_zone_text` |

The Phantom Bot HTF Signals line tells an unwired source apart from a fleet in which no bot runs a phantom timeframe.

Code: `src/gui/main_tabs/market_inspector_surface.py, in phantom_zone_text`

```python
if bots is None:
    return PHANTOM_HTF_UNWIRED_TEXT
return PHANTOM_HTF_NONE_FORMAT.format(count=len(list(bots)))
```

The Qt build draws every zone with one widget. The React tab and the desktop shell draw every zone with one page part. Both come from one description of the zone, so one place decides a zone's lines.

Code: `src/gui/market_inspector.py, in ProposalStepper`; `src/gui/web/market_inspector.js, in ZoneStepper`; `src/gui/main_tabs/market_inspector_surface.py, in zone_view`

```python
class ProposalStepper(QWidget):
    """One zone's entries shown one at a time, with arrows and a expansion.

    ``stepped`` carries -1 or +1 and ``entryClicked`` carries nothing.
    The owner moves its own index and calls ``show_view`` again, so
    every zone in the tab and the proposals pane share this widget.
    """
```

The Qt window sizes each left zone from the shares above. The page turns the same shares into flex values. A share that is not a positive number reads as one equal share.

Code: `src/gui/web/market_inspector.js, in shareFlex`; `src/gui/web/market_inspector.js, in EQUAL_SHARE`

```javascript
// shareFlex is the flex one zone takes for `share` stretch units of its
// pane, the way a Qt layout stretch factor divides it; no share reads as one.
function shareFlex(share) {
  var units = Number(share);
  if (!isFinite(units) || units <= ZERO) {
    return EQUAL_SHARE;
  }
  return String(units) + SHARE_FLEX_TAIL;
}
```

```javascript
// Three equally sized rectangles down each side, as the Qt stretch gives.
var EQUAL_SHARE = "1 1 0";
var SHARE_FLEX_TAIL = " 1 0";
```

## Left half: the scanner

### The filter row

The Opposing Trades zone carries a filter row at its top. The row holds the Refresh button and a status line. Refresh reads the daily and weekly candles of the 100 markets with the most 24-hour trading volume on each venue the crypto Sector reads. A market that two venues trade is read from the first venue. It always reads the markets a bot already trades as well.

Now: Refresh and the status line sit at the start of the zone's stepper row, and the two arrows and the position keep the row's right end.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._build_ui`; `src/gui/web/market_inspector.js, in leadFor`; `src/exchange/market_inspector_fetcher.py, in DEFAULT_TOP_N`

The zone keeps every pair the scan holds, so a pair can set a market a bot already trades against one no bot trades. The scored markets reach the screen only as the counts on the Opposing Trades line. The pairs show one at a time in the Opposing Trades zone.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._render_signals`; `src/gui/main_tabs/market_inspector_surface.py, in scan_counts`

```python
self._scan_counts = _scan_counts(
    inspector.last_signals, getattr(inspector, "last_tested", [])
)
self._fill_pair_rows(list(inspector.last_pairs))
```

### The ATA-SMP control row

The ATA-SMP zone carries its controls above its entry. The first line, under the zone's title, holds the Sector buttons. The next line holds the ticker field alone. A note line sits under the field when the field has something to say. Below it, the Timeframe heading sits over the four timeframe buttons. The last line holds Scan Now, Scan All and Settings. The confirmation timer tiles fill the space to the right of the buttons.

Now: Scan Now, Scan All and Settings share one line with the four timeframe buttons, and the stepper row sits right under that line. The confirmation timer tiles sit right of the Timeframe heading.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._build_ata_row`; `src/gui/market_inspector.py, in MarketInspectorTab._build_sector_toggles`; `src/gui/main_tabs/market_inspector_surface.py, in TIMEFRAME_TITLE`; `src/gui/web/market_inspector.js, in AtaRow`

The zone has no class box and no Exchange box. ATA-SPM is not tied to one exchange: each Sector reads every connected venue that serves it. [The Sector buttons](#the-sector-buttons) and [The venues a Sector reads](#the-venues-a-sector-reads) give the detail.

Code: `src/gui/main_tabs/market_inspector_surface.py, in sector_toggles`; `src/gui/main_tabs/market_inspector_surface.py, in sector_reads`

The stepper row of each zone holds the two arrows and the position. While a scan runs, its counter takes the rest of the row, up to the zone's right edge, and wraps there.

Now: in Opposing Trades, ATA-SMP Ready to Send and Bot Swarm Topologies, the zone's own buttons and lines sit in front of the arrows in that row.

Code: `src/gui/market_inspector.py, in ProposalStepper`; `src/gui/web/market_inspector.js, in ZoneStepper`

```python
TIMEFRAME_TITLE = "Timeframe"
TIMEFRAME_BOX_TOOLTIP_FORMAT = "Scan this sector on {label}."
```

One table names each zone's controls before the arrows, the least width of each, and which of them takes the row's spare width. Both builds read it.

Code: `src/gui/main_tabs/market_inspector_surface.py, in STEP_ROW_LEADS`; `src/gui/main_tabs/market_inspector_topologies_surface.py, in TOP_ROW_LEAD`

```python
STEP_ROW_LEADS = {
    OPPOSING_TRADES_MODULE: (
        (REFRESH_PART, REFRESH_BUTTON_WIDTH_PX, False),
        (STATUS_PART, 0, True),
    ),
    READY_TO_SEND_ZONE: (
        (POST_SELECTED_PART, POST_SELECTED_WIDTH_PX, False),
        (POST_ALL_PART, POST_ALL_WIDTH_PX, False),
        (FULL_AUTO_PART, FULL_AUTO_WIDTH_PX, False),
        (CHART_FOLDER_PART, CHART_FOLDER_WIDTH_PX, False),
    ),
}
```

A row that cannot hold all its controls breaks onto a new line where their least widths and spacing pass the zone's width. Each line then shares its spare width: the control that takes it gets it all, and a line with no such control shares it equally. The Qt row sizes each control to that width, and the page's flex wrap breaks and grows the same controls at the same counts.

Code: `src/gui/main_tabs/market_inspector_surface.py, in wrap_lines`; `src/gui/main_tabs/market_inspector_surface.py, in line_widths`; `src/gui/market_inspector.py, in WrapRow`

```python
def wrap_lines(widths: Any, available: Any, spacing: Any) -> list:
    """How many ``widths`` each line of ``available`` holds with ``spacing`` between, as a page's flex wrap breaks."""
```

From a tab 700 pixels wide upward, every control fits inside the zone, with no scroll bar. Each group of buttons breaks onto a new line at the count the pane's own width holds. The Qt window and the page ask the same function, so both builds wrap at one count.

Now: the Level 1 and Level 1A groups break by that count. The Sector buttons, the scan row and each stepper row break by their controls' least widths, as the paragraph above on a row that cannot hold all its controls states.

Code: `src/gui/main_tabs/market_inspector_surface.py, in columns_for`

```python
def columns_for(
    available: int, cell: int, spacing: int = SETTINGS_ROW_SPACING_PX
) -> int:
    """How many ``cell`` wide cells a pane of ``available`` holds on one line.

    Every Level 1 and Level 1A group breaks at this count in both builds, and
    one ``spacing`` is left clear past the last cell so the Qt grid and the
    page's own ``calc(100% - gap)`` wrap at the same pane width.
    """
```

Both builds read the same pane width. The Qt window sets the drag handle between the two halves to 7 pixels, and the page leaves the same 7-pixel gap. The two halves are then the same width in both builds, and a group wraps at the same count.

Code: `src/gui/main_tabs/market_inspector_surface.py, in SPLITTER_HANDLE_PX`; `src/gui/main_tabs/market_inspector_surface.py, in columns_for`

| Tab width | Venue and category buttons on a line | Settings rows on a line | Code |
| --------- | ------------------------------------ | ----------------------- | ---- |
| 700 | 2 | 1 | `src/gui/main_tabs/market_inspector_surface.py, in columns_for` |
| 900 | 3 | 1 | `src/gui/main_tabs/market_inspector_surface.py, in columns_for` |
| 1400 | 6 | 2 | `src/gui/main_tabs/market_inspector_surface.py, in columns_for` |
| 1960 | 8 | 2 | `src/gui/main_tabs/market_inspector_surface.py, in columns_for` |

```python
#: The drag handle between the two panes. Both builds set it: the window calls
#: ``setHandleWidth`` and the page draws it as the split row's gap, so the two
#: panes are the same width in either build and a group wraps at the same count.
SPLITTER_HANDLE_PX = 7
```

The four timeframe buttons always sit on one line. They fit the zone at every width the window opens at. The Settings groups wrap by the pane's width instead.

Now: the four timeframe buttons open the scan row. Scan Now, Scan All and Settings follow them on that line, and break onto the next line where the zone holds no more.

Code: `src/gui/main_tabs/market_inspector_surface.py, in wrap_lines`; `src/gui/market_inspector.py, in MarketInspectorTab._build_scan_buttons`

A ticked timeframe, a held venue credential and a lit Sector or Sub-sector are one state, and they take one look. The button fills with the theme's primary colour, with a 1-pixel border in the same colour. The field's own lines take one size in both builds.

Code: `src/gui/main_tabs/market_inspector_surface.py, in CHECKED_BUTTON_STYLE`; `src/gui/main_tabs/market_inspector_surface.py, in DETAIL_STYLE`

```python
#: The pressed look every checkable button on this screen draws: a venue whose
#: credential is held, a lit Sector or Sub-sector, and a ticked timeframe.
#: The page paints the same two tokens through its ``data-scan-state`` rule,
#: so neither side leaves the state to the platform's own default.
CHECKED_BUTTON_STYLE = (
    f"QPushButton:checked{{background:{ds.PRIMARY};color:{ds.ON_PRIMARY};"
    f"border:1px solid {ds.PRIMARY};}}"
)
```

### The Sector buttons

The Sector buttons are toggles. A press lights a dark Sector, and a second press darkens it again. A scan walks only the lit Sectors.

Code: `src/trading/ata_spm.py, in SectorBoard.toggle_sector`; `src/gui/main_tabs/market_inspector_surface.py, in toggle_press`

The row first shows the six Sectors: Crypto, Stock, Commodities, Forex, Indices and Futures / Perps. When you light a Sector that has groups, the row shows that Sector's Sub-sector buttons in the same place. The groups are the ones the header's square shows for that Sector: up to 11 to a page, and the arrow pair in the last cell. The left arrow is red on page one and brings the six Sector buttons back. On a later page it is blue and steps back a page. The right arrow is blue while a next page exists, and grey when none does.

Code: `src/gui/main_tabs/market_inspector_surface.py, in sector_toggles`; `src/gui/main_tabs/asset_class_surface.py, in arrow_cell`

```python
    page = layer_page_at(layer, board.layer_page)
    first = page * LAYER_PAGE_GROUPS
    lit = set(board.groups_of(layer))
```

A Sub-sector button is a toggle too. A lit Sector with no lit Sub-sector is walked whole. A lit Sector with lit Sub-sectors is walked for those groups alone. Darkening a Sector drops its lit Sub-sectors. Indices and Futures / Perps have no groups, so a press only lights or darkens them.

Code: `src/trading/ata_spm.py, in SectorBoard.toggle_group`; `src/trading/ata_spm.py, in SectorBoard.groups_of`

Each Sector's groups, and the group each market files under, come from the functions the header's square and the tabs read. The zone holds no list of its own.

Code: `src/trading/sector_groups.py, in sector_groups`; `src/trading/sector_groups.py, in group_reader`; `src/gui/main_tabs/class_filter_surface.py, in in_groups`

With no Sector lit, Scan Now with an empty field and Scan All walk nothing. The line under the ticker field then says so.

Code: `src/trading/ata_spm.py, in NO_SECTOR_LIT_TEXT`

```python
NO_SECTOR_LIT_TEXT = "No Sector button is lit. Light one to scan it."
```

The four timeframe buttons show the timeframes of the entry on the zone. Before any scan, they show those of the Sector lit last. Each Sector keeps its own ticks.

Code: `src/trading/ata_spm.py, in SectorBoard.show_class`

The Qt window and the page draw the row from one payload. Both break it onto a new line at the count the pane's width holds, as the Level 1 groups do. A long group name breaks at its middle space.

Now: both break the row where the buttons' least widths pass the zone's width, and the buttons on each line share its spare width.

Code: `src/gui/main_tabs/market_inspector_surface.py, in sector_toggle_label`; `src/gui/market_inspector.py, in MarketInspectorTab._render_sector_toggles`; `src/gui/web/market_inspector.js, in SectorToggles`

### The asset classes and their sectors

Six asset classes ship, one Sector button each: crypto, stocks, commodities, forex, indices and futures_perps, the Futures / Perps class. The Sector buttons and every scan read all six.

Code: `src/trading/ata_spm.py, in ASSET_CLASSES`; `src/gui/main_tabs/market_inspector_surface.py, in sector_toggles`

```python
ASSET_CLASSES = (
    CLASS_CRYPTO,
    CLASS_STOCKS,
    CLASS_COMMODITIES,
    CLASS_FOREX,
    CLASS_INDICES,
    CLASS_FUTURES_PERPS,
)
```

The classes follow published standards. The S&P GSCI methodology makes commodities an asset class with sectors under it. ISO 10962, the CFI standard, sorts each product by its own form, so a future is a form and not a class.

Code: `src/trading/ata_asset_maps.py, in MAP_SOURCES`; `src/trading/ata_asset_maps.py, in FORM_SOURCE`

A Futures / Perps scan walks the venue's list of contract markets, because that class holds every contract on a crypto underlying. An Indices scan walks the indices list, then the same list for a contract on an index. The asset maps answer an empty set for a class they hold no entry for, as they do for crypto.

Code: `src/gui/main_tabs/market_inspector_surface.py, in FUTURES_CLASSES`; `src/trading/ata_asset_maps.py, in futures_placement`

An old class name still resolves to a live class.

Code: `src/trading/ata_spm.py, in RETIRED_CLASSES`

| The name given | The class it answers | Code |
| -------------- | -------------------- | ---- |
| `metals` | commodities | `src/trading/ata_spm.py, in RETIRED_CLASSES` |
| `energy` | commodities | `src/trading/ata_spm.py, in RETIRED_CLASSES` |
| `derivatives` | futures_perps, the class that holds every contract on a crypto underlying | `src/trading/ata_spm.py, in RETIRED_CLASSES` |
| a name no class holds | none, and the press is refused | `src/trading/ata_spm.py, in asset_class_named` |

A refused name runs no scan, so no scan runs on a class with no timeframes behind it.

Code: `src/trading/ata_spm.py, in asset_class_named`; `src/trading/ata_asset_maps.py, in sector_named`

```python
def asset_class_named(name: Any) -> str:
    """The live ``ASSET_CLASSES`` name one given class name resolves to.

    A name ``ASSET_CLASSES`` holds answers itself, a name ``RETIRED_CLASSES``
    maps answers that class whatever its case and spaces, and every other name
    answers ``NO_ASSET_CLASS``.
    """
```

This table gives the sectors each class holds, and how many markets the shipped map lists in each. A press reads the crypto, stocks and forex lists from their own sources instead. It also adds Yahoo's broad commodity funds to the commodities rows. [Where each list comes from](#where-each-list-comes-from) names each source. Those counts move with each source.

Code: `src/trading/ata_asset_maps.py, in MAPS`

| Class | Sector | Markets the map lists | Code |
| ----- | ------ | --------------------- | ---- |
| crypto | by sector tag | read at press time | `src/trading/topology_proposals.py, in load_sector_map` |
| stocks | portfolio | 47 | `src/trading/ata_asset_maps.py, in STOCKS_PORTFOLIO` |
| commodities | energy | 4 | `src/trading/ata_asset_maps.py, in ENERGY_PETROLEUM` |
| commodities | industrial metals | 2 | `src/trading/ata_asset_maps.py, in METALS_BASE` |
| commodities | precious metals | 8 | `src/trading/ata_asset_maps.py, in METALS_PHYSICAL` |
| commodities | agriculture | 0 | `src/trading/ata_asset_maps.py, in MAPS` |
| commodities | livestock | 0 | `src/trading/ata_asset_maps.py, in MAPS` |
| forex | major | 7 | `src/trading/ata_asset_maps.py, in FOREX_MAJOR` |
| forex | minor | 21 | `src/trading/ata_asset_maps.py, in FOREX_MINOR` |
| forex | exotic | 0 | `src/trading/ata_asset_maps.py, in FOREX_EXOTIC` |

A sector that holds no market is not offered as a sector a scan can walk. Instead, a line under the ticker field names it, with the count of zero and the reason.

Code: `src/trading/ata_asset_maps.py, in sectors_for`; `src/trading/ata_asset_maps.py, in unlisted_sectors`; `src/gui/main_tabs/market_inspector_surface.py, in empty_sector_line`

```python
TICKER_EMPTY_SECTORS_FORMAT = "{sectors}: 0 market(s) listed, {reason}."
```

For commodities, the line reads "agriculture, livestock: 0 market(s) listed, the map names no fund for them, and a commodities scan adds only Yahoo's broad commodity funds and the venue's contracts." For forex, it reads "exotic: 0 market(s) listed, the map names none, and a forex scan reads them from the ECB's currencies."

Code: `src/trading/ata_asset_maps.py, in SECTOR_ABSENCE`

One function builds that line for any class, from the sectors the map declares and lists nothing for.

Code: `src/gui/main_tabs/market_inspector_surface.py, in empty_sector_line`

```python
def empty_sector_line(asset_class: Any) -> str:
    """The line naming one class's sectors that list no market, with its count.

    ``ata_asset_maps.unlisted_sectors`` names them and
    ``ata_asset_maps.sector_absence`` says why, empty while the class has none.
    """
    empty = ata_asset_maps.unlisted_sectors(asset_class)
    if not empty:
        return ""
    return TICKER_EMPTY_SECTORS_FORMAT.format(
        sectors=EMPTY_SECTOR_JOIN.join(empty),
        reason=ata_asset_maps.sector_absence(asset_class),
    )
```

A typed sector takes the name its own rows carry. An old sector name then draws the headline of the sector that now holds its markets.

Code: `src/trading/ata_spm.py, in sector_key_of`; `src/trading/ata_asset_maps.py, in RETIRED_SECTORS`

```python
def sector_key_of(rows: Any, typed: Any) -> str:
    """The sector name the asset rows carry, ``typed`` while they carry none.

    ``ata_asset_maps.MAPS`` stamps each row with the sector it is listed
    under, so a sector typed as an earlier taxonomy named it is scanned and
    labelled under the sector now holding its markets.
    """
```

### The venues a Sector reads

A Sector reads every connected venue that serves it, and no venue is picked. Where no connected venue serves the Sector, it reads the public reads of the platform's public exchange, where that exchange serves the Sector.

Code: `src/gui/main_tabs/market_inspector_surface.py, in sector_reads`; `src/gui/main_tabs/market_inspector_surface.py, in scan_venues`; `src/exchange/public_market.py, in PUBLIC_EXCHANGE`

```python
    held = dict(connectors or {})
    offered = scan_venues(asset_class)
    named = [one for one in offered if one in held]
    if not named and PUBLIC_EXCHANGE in offered:
        named = [PUBLIC_EXCHANGE]
    return {one: venue_reader(one, held) for one in named}
```

The tab reads the connected venues once a second. While a scan or a Refresh runs, it holds the set it read, so one walk reads one set of venues. Each time the set moves, the system log gets one line that names every venue a scan reads and every connected venue. The Scan Now and Scan All press lines name the venues too, and so does a Refresh that reads nothing.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._follow_connected_venues`; `src/gui/market_inspector.py, in MarketInspectorTab._press_line`; `src/gui/main_tabs/market_inspector_surface.py, in scan_reads`

```python
VENUE_FOLLOWED_LOG = "ATA-SPM scans read venues: %s; connected venues: %s"
PRESS_VENUE_FORMAT = "{line}; venues {venues}"
REFRESH_NO_VENUE_LOG = "market inspector refresh read nothing: connected venues: %s"
```

A scanned market's candles come from its own venue. A map or list row reads the venue it names. A contract reads the venue that listed it. A crypto name reads the connected crypto venues in turn, until one answers.

Code: `src/gui/main_tabs/market_inspector_surface.py, in symbol_reads`; `src/gui/main_tabs/market_inspector_surface.py, in sector_candle_read`

A Refresh records the venue it read each market from. A crypto scan takes a market's Refresh candles only from that venue. A push or an adopt carries the venue of its first bot's market.

Code: `src/exchange/market_inspector_fetcher.py, in SYMBOL_VENUES_KEY`; `src/gui/main_tabs/market_inspector_surface.py, in refresh_venue`; `src/gui/main_tabs/market_inspector_surface.py, in stamped_candidate`

```python
    held = dict(meta or {})
    venues = held.get(SYMBOL_VENUES_KEY)
    base = str(symbol or "").split("/", 1)[0].upper()
    named = venues.get(base) if isinstance(venues, dict) else None
    return str(named or held.get("venue") or "")
```

### What each class can reach, and what it can trade

Every class answers two questions apart. Can a retail trader reach the market from home? Is a venue wired here that can place an order on it? ATA-SMP scans a market either way, for its charts.

Code: `src/trading/ata_asset_maps.py, in CLASS_DEPLOYABILITY`; `src/trading/ata_asset_maps.py, in deployability`

| Class | Reachable from home | Venue wired | Code |
| ----- | ------------------- | ----------- | ---- |
| crypto | yes, a retail account on a crypto venue takes orders over its API | yes, the venue's own connector is the one the live bots trade on | `src/trading/ata_asset_maps.py, in CLASS_DEPLOYABILITY` |
| stocks | yes, a retail broker account takes equity orders over its API | no, no broker connector is reachable from the running program | `src/trading/ata_asset_maps.py, in CLASS_DEPLOYABILITY` |
| commodities | yes, every listed row is an ETF share a retail broker account buys | no, the same missing broker connector | `src/trading/ata_asset_maps.py, in CLASS_DEPLOYABILITY` |
| forex | yes, a retail account at a registered FX dealer takes spot orders | no, no FX dealer connector exists | `src/trading/ata_asset_maps.py, in CLASS_DEPLOYABILITY` |
| indices | no, no class record names it | no | `src/trading/ata_asset_maps.py, in deployability` |
| futures_perps | yes, the venue listing the contract publishes it for trading on its own API | no, no module reads a contract position from its venue | `src/trading/ata_asset_maps.py, in FORM_DEPLOYABILITY` |

The four commodity spot pairs carry no venue at all, so no quote and no order route reaches them. A contract row in any class, indices included, answers as a contract: reachable, and not wired. The venue that lists the contract publishes it for trading. No module reads a contract position, so no bot deploys on one.

Code: `src/trading/ata_asset_maps.py, in UNVENUED_DEPLOYABILITY`; `src/trading/ata_asset_maps.py, in FORM_DEPLOYABILITY`

### The form each listing carries

Every row shows the form its product takes. The form belongs to the row. No control or menu entry carries it.

Code: `src/trading/ata_asset_maps.py, in FORM_LABELS`; `src/trading/ata_asset_maps.py, in AssetListing.form_label`

| Listing | Form drawn | Code |
| ------- | ---------- | ---- |
| a crypto pair on the exchange | `spot` | `src/trading/ata_asset_maps.py, in FORM_SPOT` |
| a commodity spot pair | `spot` | `src/trading/ata_asset_maps.py, in METALS_SPOT` |
| a fund share | `ETF` | `src/trading/ata_asset_maps.py, in FORM_ETF` |
| a stock from any stocks source | `equity` | `src/trading/ata_asset_maps.py, in FORM_EQUITY` |
| a dated venue contract | `future` | `src/trading/ata_asset_maps.py, in FORM_FUTURE` |
| a perpetual venue contract | `perpetual` | `src/trading/ata_asset_maps.py, in FORM_PERPETUAL` |
| an index from any indices source | `index` | `src/trading/ata_asset_maps.py, in FORM_INDEX` |

A contract takes its class from the venue's own record of it first. A crypto underlying the program knows takes Futures / Perps. Otherwise, the table of known contract roots decides, and an index root takes Indices with no sector. Otherwise, the record's own class stands. When none of these steps places a contract, the program holds it back, names it on the order line and counts it. It guesses nothing.

Code: `src/trading/ata_asset_maps.py, in futures_placement`; `src/trading/ata_asset_maps.py, in NON_CRYPTO_ROOTS`

```python
    root = _root_of(market)
    if not root:
        return "", NO_ASSET_CLASS, ""
    placed = market_asset_class(market, None, str(venue or NO_VENUE))
    crypto = contract_class(CLASS_CRYPTO)
    sector = _crypto_sector(root) if placed == crypto else ""
    if placed == crypto and (root in CRYPTO_SYMBOLS or sector):
        return root, placed, sector
    held = NON_CRYPTO_ROOTS.get(root)
    if held is not None:
        return held[2], contract_class(held[0]), held[1]
    if placed and placed != crypto:
        return root, placed, ""
    return root, NO_ASSET_CLASS, ""
```

### The ticker field

The field names one market, read on demand. Typing narrows a list the program already holds. A keystroke fetches nothing and asks no venue.

Code: `src/gui/main_tabs/market_inspector_surface.py, in TICKER_FIELD_TOOLTIP`; `src/gui/market_inspector.py, in MarketInspectorTab._refresh_ticker_matches`

```python
TICKER_FIELD_PLACEHOLDER = "Ticker"
TICKER_FIELD_TOOLTIP = (
    "Name one market to read on demand. Typing offers the tickers every "
    "Sector holds, the Sector lit last first."
)
```

Each offer names its class and its form. It also says whether a bot can deploy there, and whether a bot can size a scrum on it. The field offers at most eight names. Names that start with the typed text come first, the class shown first among them. The class shown is the one whose timeframes the four buttons offer. Names that hold the text later in the name follow.

Code: `src/gui/main_tabs/market_inspector_surface.py, in ticker_offers`; `src/gui/main_tabs/market_inspector_surface.py, in TICKER_OFFER_FORMAT`

```python
#: The most matches one typed value offers, so a one-letter entry cannot fill
#: the row with names.
TICKER_MATCH_LIMIT = 8
#: What one offer reads on the completer and the page's list: the symbol
#: and the class that lists it.
TICKER_OFFER_FORMAT = "{symbol}  ({asset_class} · {form} · {deploy} · {tradeable})"
```

The crypto names come from the last ticker read of every connected crypto venue, with the shipped lists. The other classes offer the names their own lists hold.

Code: `src/gui/main_tabs/market_inspector_surface.py, in class_names`; `src/gui/main_tabs/market_inspector_surface.py, in venue_tickers`; `src/gui/main_tabs/market_inspector_surface.py, in ticker_reads`

The field folds the typed text to upper case and strips the outer spaces. A hyphen, an underscore or an inner space reads as a slash. The folded text is then matched against each class's names, the class shown first.

Code: `src/gui/main_tabs/market_inspector_surface.py, in fold_ticker`; `src/gui/main_tabs/market_inspector_surface.py, in name_in`

```python
TICKER_SEPARATORS = ("-", "_", " ")
TICKER_JOIN = "/"
```

In this table, A15 stands for a crypto name a connected venue lists.

Code: `src/gui/main_tabs/market_inspector_surface.py, in placements_of`; `src/gui/main_tabs/market_inspector_surface.py, in pair_base`

| Typed | Resolves to | Class | Code |
| ----- | ----------- | ----- | ---- |
| `a15`, `a15/usd`, `a15-usd`, `a15usd` | A15 on the exchange | crypto | `src/gui/main_tabs/market_inspector_surface.py, in pair_base` |
| `gld`, `gld/usd` | GLD on the chart venue | commodities | `src/gui/main_tabs/market_inspector_surface.py, in name_in` |
| `eur/usd`, `eurusd`, ` eur usd ` | the euro against the dollar, on the chart venue | forex | `src/gui/main_tabs/market_inspector_surface.py, in fold_ticker` |
| `A15/EUR` | nothing, because that quote is not one the field reads | none | `src/exchange/market_inspector_fetcher.py, in DEFAULT_QUOTES` |
| `ZZZQ` | nothing, because no class lists it | none | `src/gui/main_tabs/market_inspector_surface.py, in placements_of` |

A name the class shown does not hold, but another class does, moves the timeframe row. The four timeframe buttons redraw for the class that holds the name. One line goes to the Trading Gate Activity.

Code: `src/trading/ata_spm.py, in CLASS_MOVED_TEXT`; `src/gui/main_tabs/market_inspector_surface.py, in class_walk`

```python
CLASS_MOVED_TEXT = (
    "ATA-SPM ticker {ticker} is listed under {placed}; the timeframe row moves "
    "from {chosen} to {placed}"
)
```

The class walk lists every class with the class shown first, so the field matches a typed name against that class before any other.

Code: `src/gui/main_tabs/market_inspector_surface.py, in class_walk`; `src/gui/main_tabs/market_inspector_surface.py, in market_listing`; `src/trading/ata_spm.py, in TickerPlacement`

```python
def placements_of(typed: Any, asset_class: Any, reads: Any = None) -> list:
    """Every ``ata_spm.TickerPlacement`` the typed text names, the chosen
    class first, crypto rows on the venue in ``reads``."""
    folded = fold_ticker(typed)
    if not folded:
        return []
    venue = next(iter(reads or {}), "")
    found: list = []
    for one in class_walk(asset_class):
        named = name_in(folded, class_names(one, reads))
        if named:
            found.append(
                ata_spm.TickerPlacement(
                    listing=class_listing(named, one, venue),
                    asset_class=one,
                    typed=str(typed or ""),
                )
            )
    return found
```

The field refuses a name no class holds, with a line under the field. Nothing runs, and no venue is asked.

Code: `src/trading/ata_spm.py, in TICKER_UNHELD_FORMAT`

```python
TICKER_UNHELD_FORMAT = "No class lists ticker {ticker}. Pick one the field offers."
```

A sector with no ticker list says so under the field. A typed name still scans.

Code: `src/gui/main_tabs/market_inspector_surface.py, in TICKER_NO_LIST_FORMAT`

```python
TICKER_NO_LIST_FORMAT = "No ticker list for {sector}. A typed name still scans."
```

A sector whose list the press reads names the source it reads from. A typed name still scans there as well.

Code: `src/gui/main_tabs/market_inspector_surface.py, in TICKER_PRESS_LIST_FORMAT`; `src/gui/main_tabs/market_inspector_surface.py, in ticker_note`

```python
TICKER_PRESS_LIST_FORMAT = (
    "Scan Now reads the {sector} list from {source}. A typed name still scans."
)
```

For indices, the note names the FRED API, the Wikipedia list and the venue's contracts.

Code: `src/gui/main_tabs/market_inspector_surface.py, in INDEX_PRESS_SOURCE`

In the Qt build, the list under the field shows each offer, and a pick writes the bare symbol into the field. On the page, each option shows the offer as its label and carries the symbol as its value.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._build_ticker_line`

### Whether a bot can size a scrum

One function answers whether a bot can size a scrum on a market. A scrum sells the excess above a dollar target. A venue accepts an order only at or above its own published minimum, stepped onto its own increment.

Code: `src/trading/scrumming/sizing.py, in tradeable_answer`; `src/trading/scrumming/sizing.py, in smallest_order_usd`

```python
    if rules is None or not getattr(rules, "read", False):
        return TRADEABLE_UNKNOWN
    if not math.isfinite(excess_usd) or excess_usd <= 0.0:
        return TRADEABLE_UNKNOWN
    floor_usd = smallest_order_usd(rules, price, rate=rate)
    if floor_usd is None:
        if rate_unread(smallest_order_cost(rules, price), rate):
            return TRADEABLE_NO_RATE
        return TRADEABLE_UNKNOWN
    return TRADEABLE_YES if floor_usd <= excess_usd else TRADEABLE_NO
```

| Answer | Drawn as | What it means | Code |
| ------ | -------- | ------------- | ---- |
| yes | `can size a scrum` | the smallest order the venue accepts costs no more than the excess | `src/trading/scrumming/sizing.py, in TRADEABLE_YES` |
| no | `cannot size a scrum` | it costs more, so a scrum would have nothing to submit | `src/trading/scrumming/sizing.py, in TRADEABLE_NO` |
| unknown | `size rules not read` | no market record is held, no price is known, or the venue published no size rule and no minimum cost | `src/trading/scrumming/sizing.py, in TRADEABLE_UNKNOWN` |
| no rate | `no dollar rate read` | the market's quote is not a dollar, and no price of its dollar pair was read | `src/trading/scrumming/sizing.py, in TRADEABLE_NO_RATE` |

Neither an unknown nor a missing rate counts as yes or no, and such a market stays on the list. The field keeps a market that answers no off the offered list, and counts and names it.

Code: `src/gui/main_tabs/market_inspector_surface.py, in TICKER_UNTRADEABLE_FORMAT`; `src/gui/main_tabs/market_inspector_surface.py, in untradeable_line`

```python
TICKER_UNTRADEABLE_FORMAT = (
    "{count} market(s) left off, the smallest order costs more than a scrum's "
    "excess: {names}"
)
```

The answer measures against the largest excess the saved fleet can produce. The screen reads the fleet each time it labels a row, and it says on the screen which figure it used.

Code: `src/gui/main_tabs/market_inspector_surface.py, in fleet_scrum_excess`; `src/gui/main_tabs/market_inspector_surface.py, in excess_note`

The fleet read opens the saved fleet file read-only. It answers the largest excess the saved records produce, with a count of how many gave one. It never writes that file. The note then names the figure: the fleet sentence where the count is one or more, and the assumed sentence where the count is zero.

Code: `src/gui/main_tabs/market_inspector_surface.py, in fleet_scrum_excess`; `src/trading/scrumming/sizing.py, in fleet_excess_note`; `src/trading/scrumming/sizing.py, in assumed_excess_note`

```python
TICKER_UNTRADEABLE_MEASURED_FORMAT = (
    "{count} market(s) left off, the smallest order costs more than a scrum's "
    "excess, measured {note}: {names}"
)
```

With a saved fleet, the note reads, for example, `against $20.00, the largest scrum excess the 2 saved bot(s) produce`. With no saved fleet, it reads `against an assumed scrum excess of $17.50, from a $350.00 Target Balance at a 5% interval`. That sentence names the assumption as an assumption.

Code: `src/trading/scrumming/sizing.py, in assumed_excess_note`; `src/trading/scrumming/sizing.py, in ASSUMED_EXCESS_NOTE_FORMAT`

```python
ASSUMED_EXCESS_NOTE_FORMAT = (
    "against an assumed scrum excess of ${excess:,.2f}, from a ${target:,.2f} "
    "Target Balance at a {interval:g}% interval"
)

#: What a screen measuring against the saved fleet's own largest excess says.
FLEET_EXCESS_NOTE_FORMAT = (
    "against ${excess:,.2f}, the largest scrum excess the {held} saved bot(s) "
    "produce"
)
```

The ticker field labels a row before any bot exists. The fleet's largest excess is the widest figure the screen can honestly use. A bot about to place an order is a different case: that order's check measures against the bot's own excess.

Code: `src/trading/bot_container.py, in BotContainer.guarded_place_order`; `src/trading/scrumming/sizing.py, in bot_scrum_excess_usd`

The smallest order the venue accepts is its published minimum size at the venue's own last price. On a contract market that minimum counts contracts, so the program first multiplies it by the units one contract stands for. It never falls under the venue's minimum order cost. With no published size rule and no minimum cost, the floor is unknown rather than zero. The program then turns the floor into dollars at the market's quote rate, the rate the Trading tab's Select Asset Pair page describes.

Code: `src/trading/scrumming/sizing.py, in smallest_order_cost`; `src/trading/scrumming/sizing.py, in smallest_order_usd`

```python
    cost = getattr(rules, "min_cost", None)
    cost_published = cost is not None and math.isfinite(cost)
    floor = float(cost) if cost_published else 0.0
    if getattr(rules, "smallest_amount", None) is None:
        return floor if cost_published else None
    amount = smallest_amount_cost(rules, price)
    if amount is None:
        return None
    return max(floor, amount)
```

The ticker field's table holds only markets quoted in US dollars or in the two dollar stablecoins the scan reads. Each of those is a dollar, so each answer there turns at one. Each row of the table carries its market's symbol, so the answer reads that market's own quote.

Code: `src/exchange/market_inspector_fetcher.py, in trading_rules`; `src/gui/main_tabs/market_inspector_surface.py, in ticker_tradeable`

The size rules and the price come off the market tables the connected crypto venues have already loaded, one row per market. No venue is asked. The ticker field reads them for every connected crypto venue, and answers all three ways. The crypto rows a sector scan lists carry no size rules, so on that path every crypto row answers unknown.

Code: `src/exchange/market_inspector_fetcher.py, in trading_rules`; `src/gui/main_tabs/market_inspector_surface.py, in market_rules_map`

```python
def trading_rules(
    reads: Any, accepted_quotes: Iterable[str] = DEFAULT_QUOTES
) -> dict[str, tuple]:
    """Each base's published rules and the venue's own last price, off the
    ``market_table`` each venue in ``reads`` already holds, as
    ``(MarketRules, price or None)``.

    ``market_table`` loads nothing here, so an empty answer says no venue
    holds a table yet.
    """
```

### The timeframe row

The class shown sets which four timeframes the buttons offer. Each button shows as pressed while its timeframe has a tick. At the press, each button reads its timeframe from the row the class shows. Crypto has the fast set, and every other class shares the slower one.

Code: `src/trading/ata_spm.py, in timeframes_for`; `src/gui/market_inspector.py, in MarketInspectorTab._build_timeframe_buttons`

```python
CRYPTO_TIMEFRAMES = ("5m", "1h", "1d", "1w")
SLOWER_TIMEFRAMES = ("1h", "1d", "1w", "1M")
```

A fresh board ticks the whole set its class lists, so all four buttons show as pressed until a press turns one off. The board holds a timeframe press made before any sector exists. The next sector a press adds takes it.

Code: `src/trading/ata_spm.py, in SectorBoard`

### Scan Now

What one press reads depends on the field.

Code: `src/trading/ata_spm.py, in SectorBoard.compute`

| The field | What the press reads | Code |
| --------- | -------------------- | ---- |
| a ticker a class lists | that one market, on every ticked timeframe, whatever Sector is lit | `src/trading/ata_spm.py, in SectorBoard.compute` |
| a sector name the map lists | that sector's own markets, the lit Sectors asked first for the name | `src/trading/ata_spm.py, in sector_key_of` |
| empty, with Sectors lit | each lit Sector's markets in its own order, kept to its lit Sub-sectors, until the hit target lands | `src/trading/ata_spm.py, in hits_target` |
| empty, with no Sector lit | nothing, and the line under the field says so | `src/trading/ata_spm.py, in NO_SECTOR_LIT_TEXT` |

Code: `src/gui/main_tabs/market_inspector_surface.py, in SCAN_NOW_TOOLTIP`

```python
SCAN_NOW_LABEL = "Scan Now"
SCAN_NOW_TOOLTIP = (
    "Scan the ticked timeframes now. The field reads one market; empty, it "
    "reads the lit Sectors and Sub-sectors."
)
```

Each lit Sector keeps one by-volume entry on the zone. A press after a Sector goes dark no longer walks that Sector's entry. The press line in the Trading Gate Activity names each lit Sector, its lit Sub-sectors and its timeframes.

Code: `src/trading/ata_spm.py, in SectorBoard.lit_text`; `src/trading/ata_spm.py, in SCAN_PRESSED_TEXT`

```python
SCAN_PRESSED_TEXT = (
    "ATA-SPM scan pressed: {sectors}, ticker '{ticker}', target {hits} hit(s)"
)
```

From the press until the answer or the failure comes back, Scan Now and Scan All both turn off and read "Scanning…". A press made while a scan runs writes a busy line to the Trading Gate Activity, at warning.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._set_scan_busy`; `src/trading/ata_spm.py, in SCAN_BUSY_TEXT`

```python
def _set_scan_busy(self, busy: bool) -> None:
    """Disable Scan Now and Scan All and write ``SCAN_BUSY_LABEL`` on both
    while ``busy``, then redraw the row so the page reads the same state."""
    for name, label in (
        ("_scan_now_btn", SCAN_NOW_LABEL),
        ("_scan_all_btn", SCAN_ALL_LABEL),
    ):
        button = getattr(self, name, None)
        if button is not None:
            button.setEnabled(not busy)
            button.setText(ata_spm.SCAN_BUSY_LABEL if busy else label)
    self._render_ata_row()
```

### Scan All

A second button sits beside Scan Now, at the same size, in both builds. One press walks every lit Sector, in the order of the Sector buttons, kept to its lit Sub-sectors. It reads every timeframe that class scans, over every market its list holds. It stops at no hit count. With no Sector lit, it walks nothing and the line under the field says so.

Code: `src/trading/ata_spm.py, in SectorBoard.compute_all`; `src/gui/main_tabs/market_inspector_surface.py, in SCAN_ALL_TOOLTIP`

```python
SCAN_ALL_LABEL = "Scan All"
SCAN_ALL_TOOLTIP = (
    "Scan every market of the lit Sectors and Sub-sectors on every timeframe, "
    "with no hit target. It takes minutes."
)
```

Scan All walks Stocks one group at a time. It walks the lit Stock groups, or, with none lit, each of the 11 groups in turn and then the stocks filed under no group. It reads the Stocks list once for all of them. A stock takes its group where the SEC industry read files it. Every other Sector is walked whole, kept to its lit Sub-sectors.

Code: `src/trading/ata_spm.py, in SectorBoard.walk_plan`; `src/trading/ata_spm.py, in GROUP_WALK_CLASSES`; `src/trading/stock_groups.py, in grouped`

```python
GROUP_WALK_CLASSES = (CLASS_STOCKS,)
GROUP_WALK_FORMAT = "{asset_class}: {group}"
```

A Scan Now pressed after a Scan All drops the Scan All sectors before it walks. It then walks the lit Sectors, each as one entry.

Code: `src/trading/ata_spm.py, in SectorBoard.compute`

While a walk runs, the counter names the Sector or Stock group, its place in the walk, the markets read and the hits so far.

Code: `src/trading/ata_spm.py, in SCAN_ALL_PROGRESS_FORMAT`; `src/trading/ata_spm.py, in WalkProgress`

```python
SCAN_ALL_PROGRESS_FORMAT = (
    "Scanning {asset_class} ({at} of {sectors}) · {read} of {total} · {hits} hit(s)"
)
SCAN_ALL_LISTING_FORMAT = (
    "Scanning {asset_class} ({at} of {sectors}) · reading the market list"
)
```

The hit count runs over every class of the walk, because the chime sounds when that count rises. A count that started again for each class would leave the first hits of the second class silent.

Code: `src/trading/ata_spm.py, in WalkProgress`; `src/gui/market_inspector.py, in MarketInspectorTab._take_scan_progress`

### The pace a walk holds

Scan All keeps a least gap between two reads on one host. On each venue a walk reads the gap is 0.2 seconds, half of the ten requests a second Coinbase publishes for its public reads. On Yahoo Finance, the chart venue, the gap is 0.5 seconds, because Yahoo Finance publishes no limit and a refusal is its only signal.

Code: `src/trading/ata_spm.py, in EXCHANGE_PACE_S`; `src/trading/ata_asset_maps.py, in scan_all_pace`

```python
#: The least gap Scan All keeps between two of its reads on one host: half of
#: the 10 requests a second Coinbase publishes for its public endpoints, and
#: 2 a second on Yahoo Finance, which publishes no limit.
EXCHANGE_PACE_S = 0.2
YAHOO_PACE_S = 0.5
#: The hold Scan All keeps on a host after it answers 429 with no
#: ``Retry-After``: Coinbase's window is one second, Yahoo names none.
EXCHANGE_RATE_LIMIT_WAIT_S = 10.0
YAHOO_RATE_LIMIT_WAIT_S = 60.0
```

The gap counts from the end of the last read. The walk reads a refusal for the rate limit as a wait, never as a burst. The walk holds that host for the wait the venue named, else for the seconds in the table above. Then it reads that market once more. A second refusal stands, and the walk makes no third read.

Code: `src/trading/ata_spm.py, in ReadPace.take`; `src/trading/ata_spm.py, in paced_read`

```python
def paced_read(pace: Any, host: Any, read: Callable) -> tuple:
    """One read through ``pace``: wait, read, and read once more after the hold a 429 leaves.

    ``read`` answers ``(venue, candles, refusal)``. A second refusal stands;
    no third read is made. With no ``pace`` the read runs once, unpaced.
    """
```

Scan Now keeps no gap between reads, and it holds the same waits after a refusal. Each wait writes one Trading Gate Activity line that names the venue and the seconds.

Code: `src/trading/ata_asset_maps.py, in scan_now_pace`; `src/trading/ata_spm.py, in SCAN_HOLD_FORMAT`

```python
def scan_now_pace(venue: Any = NO_VENUE, on_hold: Any = None) -> ReadPace:
    """One Scan Now ``ReadPace``: no gap between reads, and the holds
    ``scan_all_pace`` keeps after a rate refusal."""
    named = str(venue or NO_VENUE)
    return ReadPace(
        {},
        {named: EXCHANGE_RATE_LIMIT_WAIT_S, VENUE_YAHOO: YAHOO_RATE_LIMIT_WAIT_S},
        on_hold=on_hold,
    )
```

```python
SCAN_HOLD_FORMAT = (
    "ATA-SPM: {venue} refused a read for its rate limit; the scan waits "
    "{seconds:.0f} s, then reads it once more: {refusal}"
)
```

A walk keeps each market's candles from its vote step for its chart step. It asks a venue once per market per timeframe, not twice.

Code: `src/trading/ata_spm.py, in MarketMemo`

```python
class MarketMemo:
    """One market's candles by timeframe, held from ``_vote_one`` to ``pull``
    so ``_scan_until_hits`` asks ``candle_source`` for each timeframe once."""
```

### Where each list comes from

Each Sector reads the fullest sources that list its markets. A venue's own interface comes first. A public file comes next, read only, for the markets no interface lists. The rows written into the asset maps come last, where no source answers. Each row names the source it came from.

Code: `src/gui/main_tabs/market_inspector_surface.py, in class_markets`; `src/trading/ata_asset_maps.py, in ClassList`

| Sector | Sources, in the order a press reads them | Code |
| ------ | ---------------------------------------- | ---- |
| crypto | the product list of each venue the Sector reads | `src/gui/main_tabs/market_inspector_surface.py, in crypto_markets` |
| stocks | the most-active screener; each venue's own stock products; the SEC ticker and exchange file, else Nasdaq Trader's symbol directory; the portfolio rows only where every source refuses | `src/trading/ata_asset_maps.py, in stock_list` |
| forex | the ECB data API, else the ECB daily reference file; the fixed pairs only where both refuse | `src/trading/ata_asset_maps.py, in forex_list` |
| commodities | the fixed fund rows and Yahoo's Commodity ETFs screener, then each venue's contracts | `src/trading/ata_asset_maps.py, in commodity_list` |
| indices | the St. Louis Fed's FRED API, then the Wikipedia list of stock market indices, each index checked on Yahoo's chart service; then each venue's contracts on index roots | `src/trading/ata_asset_maps.py, in index_list` |
| futures_perps | each venue's contract markets | `src/gui/main_tabs/market_inspector_surface.py, in futures_markets` |

Each venue here is one the Sector reads, as [The venues a Sector reads](#the-venues-a-sector-reads) gives. No source found lists single-commodity funds by sector. That Sector keeps the fixed rows and the venues' contracts.

The stocks list takes the rows of the screener first, for their volume figures. Then it takes each stock a venue's own products list, venue by venue, and then each other stock the first public directory names. A stock that two sources list keeps the first source.

Code: `src/trading/ata_asset_maps.py, in stock_list`; `src/trading/ata_asset_maps.py, in venue_equities`

```python
    venue_source, venue_names = _venue_stock_names(reads, found)
    source, names, refusals = first_answer(
        [
            (SEC_EXCHANGE_SOURCE, lambda: exchange_tickers(timeout_s)),
            (NASDAQ_SOURCE, lambda: _names_of(nasdaq_equities())),
        ]
    )
```

The crypto list leaves out each product the venue records as a stock. An equity product then goes to the stocks list and not to the crypto list.

Code: `src/gui/main_tabs/market_inspector_surface.py, in crypto_markets`; `src/trading/ata_asset_maps.py, in class_bases`

```python
    stocks = ata_asset_maps.class_bases(
        market_table(reads[venue]), venue, ata_spm.CLASS_STOCKS
    )
```

The SEC file goes out only while the User tab of Settings holds an SEC contact. Each request carries that contact, as the SEC asks of each program, and asks for a compressed answer. The ECB files and the symbol directory files ask for no contact. The program keeps each file it reads for one day.

Code: `src/trading/stock_groups.py, in exchange_tickers`; `src/exchange/market_lists.py, in nasdaq_equities`

```python
NASDAQ_LISTED_URL = "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt"
OTHER_LISTED_URL = "https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt"
ECB_FILE_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
```

The SEC reads file each new stock under its group, one read for each company. Before those reads start, the log names how many companies wait for a read and the least time they take.

Code: `src/trading/stock_groups.py, in industry_reads`; `src/trading/stock_groups.py, in SEC_READING_LOG`

```python
SEC_READING_LOG = (
    "stock groups: reading the SEC industry code of %d company(ies), %.0f s at least"
)
```

The forex list holds every major and minor pair whose two currencies the ECB quotes. Each major currency then pairs with every other currency the ECB quotes, as the exotic tier.

Code: `src/trading/ata_asset_maps.py, in forex_pairs`

```python
    smaller = sorted(held - set(MAJOR_CURRENCIES))
    exotic = [
        replace(
            _yahoo_fx(f"{major}{PAIR_JOIN}{code}"), sector=SECTOR_EXOTIC, source=source
        )
        for major in MAJOR_CURRENCIES
        if major in held
        for code in smaller
    ]
```

The indices list reads the St. Louis Fed's stock market index category first, through the FRED API. The program reads each series' name and code, and never its daily closes. A Nasdaq series code is the word NASDAQ and the index's own code, so the Yahoo chart ticker is a caret and that code. Seven other series take their tickers from a table.

Code: `src/exchange/market_lists.py, in fred_indices`; `src/exchange/market_lists.py, in fred_ticker`

```python
FRED_TICKERS: dict[str, str] = {
    "SP500": "^GSPC",
    "DJIA": "^DJI",
    "DJTA": "^DJT",
    "DJUA": "^DJU",
    "DJCA": "^DJA",
    "NASDAQCOM": "^IXIC",
    "NASDAQ100": "^NDX",
}
```

The FRED API asks for a key from a free account on the St. Louis Fed's site. You type the key in the FRED API Key row on the User tab of Settings, which hides it on screen and shows the FRED notice under it. The program holds no key in its code, and the key never reaches a log. Until a key is typed, the order line names the FRED API as waiting for one. Each FRED read also writes the FRED notice to the system log.

Code: `src/trading/ata_asset_maps.py, in fred_api_key`; `src/exchange/market_lists.py, in FRED_NOTICE`

```python
FRED_NO_KEY_TEXT = "waiting for a FRED API key typed in Settings"
FRED_NOTICE = (
    "This product uses the FRED® API but is not endorsed or certified by the "
    "Federal Reserve Bank of St. Louis."
)
```

The Wikipedia list of stock market indices comes next, through the MediaWiki API. The list names each index and links its article. The program reads each article's links to Yahoo Finance, and the caret ticker those links name most often pairs with the index. Each request names the program and its public address, as Wikimedia asks of each program.

Code: `src/exchange/market_lists.py, in wikipedia_indices`; `src/exchange/market_lists.py, in article_ticker`

```python
WIKI_API_URL = "https://en.wikipedia.org/w/api.php"
WIKI_LIST_PAGE = "List_of_stock_market_indices"
WIKI_AGENT_FORMAT = "AcervatorBot/1.0 ({contact})"
WIKI_QUOTE_HOST = "finance.yahoo.com"
```

Before an index is listed, one chart read asks Yahoo's chart service for its ticker. The index is listed only when Yahoo charts that ticker as an index. Its row takes the currency Yahoo names, because the candle read refuses a series in any other currency. An index that two sources pair with one ticker keeps the first source.

Code: `src/trading/ata_asset_maps.py, in index_chart`; `src/trading/ata_asset_maps.py, in index_list`

```python
CHART_CHECK_PARAMS = {"range": "5d", "interval": "1d"}
```

The program never drops an index it cannot scan. The order line counts each kind: no chart ticker, no Yahoo chart, not an index on Yahoo, and no answer from Yahoo. The system log names each such index, its source's code, the source and the cause.

Code: `src/trading/ata_asset_maps.py, in ClassList.unscan`; `src/gui/main_tabs/market_inspector_surface.py, in list_sources`

```python
INDEX_UNSCANNED_LOG = "index list: %s, %s from %s, cannot be scanned: %s"
LIST_UNSCANNED_FORMAT = "cannot scan {total}: {counts}"
```

The program keeps the index list for one day once each source answers and Yahoo answers each chart read. It keeps each chart read Yahoo answers for one day as well. For an empty index list, the order line still names each source and each refusal before the venue's contracts.

Code: `src/trading/ata_asset_maps.py, in index_list`; `src/gui/main_tabs/market_inspector_surface.py, in merge_orders`

Each order line names every source the press read and the count of markets each one gave. For a source that refuses, times out or answers nothing, the line gives its name and its cause, and the Sector reads its next source.

Code: `src/gui/main_tabs/market_inspector_surface.py, in list_sources`

```python
LIST_ORDER_FORMAT = "{order}; {listed}"
LIST_SOURCES_FORMAT = "{total} market(s) from {counts}"
LIST_SOURCE_COUNT_FORMAT = "{source} {count}"
LIST_REFUSED_FORMAT = "{source} refused: {refusal}"
```

A walked Sector whose list holds no market reads "no market listed", followed by the order line's words. It never reads "sector exhausted".

Code: `src/gui/main_tabs/market_inspector_surface.py, in entry_meta`

```python
EMPTY_ORDER_META_FORMAT = "no market listed: {source}"
```

Each walked market's line in the Trading Gate Activity names the list its row came from.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._take_scan_progress`; `src/gui/main_tabs/market_inspector_surface.py, in sourced_line`

```python
MARKET_SOURCE_FORMAT = "{line} · listed by {source}"
```

### The order a walk reads

The walk takes every class largest first, by the figure that class publishes. The open entry's first line names the source of the order, the markets read in order, and the count not read.

Code: `src/gui/main_tabs/market_inspector_surface.py, in class_markets`; `src/trading/ata_spm.py, in order_line`

| Class | The figure the order uses | Code |
| ----- | ------------------------- | ---- |
| crypto | the largest 24-hour quote volume any venue the Sector reads gives the market | `src/gui/main_tabs/market_inspector_surface.py, in class_volumes` |
| stocks | the screener's own volume ranking; every stock the screener does not hold follows, by name | `src/gui/main_tabs/market_inspector_surface.py, in stocks_markets` |
| commodities | the last complete daily bar's volume times its close for a fixed row, and the screener's volume times price for a fund | `src/gui/main_tabs/market_inspector_surface.py, in commodity_markets` |
| forex | map order, because every pair's bar carries volume 0, so no figure exists | `src/trading/ata_spm.py, in MAP_ORDER_SOURCE_TEXT` |
| indices | list order for the index rows, because an index level times a share volume is no dollar figure; then the listing venue's 24-hour quote volume for each contract | `src/gui/main_tabs/market_inspector_surface.py, in index_markets` |
| futures_perps | the listing venue's 24-hour quote volume for each contract | `src/gui/main_tabs/market_inspector_surface.py, in futures_markets` |

```python
def class_markets(asset_class: Any, reads: Any = None, pace: Any = None) -> Any:
    """Every market one class holds as an ``ata_spm.MarketOrder``, largest first.

    Each class reads its own sources, and a ``FUTURES_CLASSES`` class adds the venue's contracts through ``merge_orders``.
    """
```

A crypto order holds every market the product list of a venue the Sector reads trades against a dollar quote. A market two venues trade takes the first venue, and its row names that venue. Each row carries the sector tag the shipped sector map gives its base, and a base the map does not name carries none. The order line names the venues, the count of markets and the count of sectors. A venue that refuses its list, or lists no dollar market, is named on the order line with its cause.

Code: `src/gui/main_tabs/market_inspector_surface.py, in crypto_markets`; `src/exchange/market_inspector_fetcher.py, in trading_products`

```python
CRYPTO_LIST_FORMAT = (
    "{markets} market(s) the venues' product lists trade less stablecoins, "
    "{sectors} sector(s)"
)
CRYPTO_ORDER_SOURCE_FORMAT = "24 h quote volume on {venue}, {listed}"
CRYPTO_NO_FIGURE_SOURCE_FORMAT = "name, {venue} sent no volume figure, {listed}"
```

A crypto order ends with no row in three cases: no venue named, a refused market list, or an empty one. The order line names which.

Code: `src/gui/main_tabs/market_inspector_surface.py, in crypto_markets`

```python
CRYPTO_REFUSED_SOURCE_FORMAT = "no market list: {refusal}"
CRYPTO_NO_MARKET_FORMAT = "{venue} lists no market against {quotes}"
```

A crypto order drops every stablecoin, and every product the venue records as a stock. One list names the stablecoins, and the Refresh drops the same bases from the markets it reads.

Code: `src/exchange/market_inspector_fetcher.py, in STABLECOIN_DENYLIST`; `src/gui/main_tabs/market_inspector_surface.py, in crypto_markets`

```python
listed = sorted(
    base for base in trading if base not in STABLECOIN_DENYLIST | stocks
)
dead = [base for base in listed if not trading[base]]
```

For a class outside crypto, the figure is one daily bar's volume times its close. That puts it in dollars, beside crypto's quote volume. The bar measured is the newest one stamped before today, which is a closed session, so the figure does not move through the day.

Code: `src/trading/ata_asset_maps.py, in venue_quote_volume`; `src/trading/ata_asset_maps.py, in complete_bar`

```python
def venue_quote_volume(symbol: Any, now_ms: Any = None) -> tuple:
    """One listed name's quote volume, and the refusal when none was read.

    The figure is ``complete_bar``'s volume times its close over
    ``VOLUME_TIMEFRAME`` candles of the last ``VOLUME_WINDOW_DAYS``; a row
    whose ``volumed`` is False, and a venue that refused, answer
    ``NO_VOLUME_FIGURE`` with the refusal named.
    """
```

The order line uses these words.

Code: `src/trading/ata_spm.py, in ORDER_LINE_FORMAT`

```python
VOLUME_LINE_FORMAT = "{asset_class} by volume"
MAP_ORDER_LINE_FORMAT = "{asset_class} in map order"
VOLUME_META_FORMAT = "{read} market(s) read · {hits} hit(s) · {stop}"
STOPPED_AT_TARGET_TEXT = "stopped at target"
SECTOR_EXHAUSTED_TEXT = "sector exhausted"
#: The order line a by-volume scan carries: what ordered the class, then the
#: markets read, first read first.
ORDER_LINE_FORMAT = "Order by {source}: {markets}"
ORDER_UNREAD_FORMAT = "{markets} ({unread} not read)"
ORDER_UNFIGURED_FORMAT = "{source}, {unfigured} with no figure last by name"
```

A market the venue lists but does not trade goes on the order's own list of dead markets. It never reaches the walk and is never fetched, and the order line carries the count.

Code: `src/trading/ata_spm.py, in ORDER_DEAD_FORMAT`; `src/trading/ata_spm.py, in MarketOrder`

```python
ORDER_DEAD_FORMAT = "{line}; {count} not trading, never fetched: {names}"
```

The scan refuses a candle size that no venue of its markets serves, before any request. The zone names those venues and the size. A market read that reaches it names the sizes that venue serves. A weekly read on a venue that serves no weekly candle reads that venue's daily candles and rolls them up into weeks.

Code: `src/exchange/market_inspector_fetcher.py, in unserved_refusal`; `src/exchange/market_inspector_fetcher.py, in _read_pairs`; `src/trading/ata_spm.py, in UNSERVED_VENUE_TEXT`

```python
UNSERVED_VENUE_TEXT = "{venue} serves no {labels} candle, so none is read."
```

### A hit, and the target that stops a walk

A hit is a vote the live trade gates would act on. The zone's count, the hit lines in the Trading Gate Activity and the approval bucket all count the same thing.

Code: `src/trading/ata_gate_scan.py, in GateScan.would_fire`

```python
    @property
    def would_fire(self) -> bool:
        """True while either chain would fire, which is what a post needs."""
        return self.firing_side != NO_SIDE
```

Each market is first read on every ticked timeframe, because the gate chains read a market's other timeframes through the panel rows. The votes are then judged in timeframe order. The hit that reaches the target ends the walk, and the markets after it are not read.

Code: `src/trading/ata_spm.py, in _scan_until_hits`

The target comes from the Settings page. An empty box, a zero and a negative number all read as three, so no scan can stop before it has read anything.

Code: `src/trading/ata_spm.py, in hits_target`; `src/trading/ata_spm.py, in DEFAULT_HITS_PER_SCAN`

```python
def hits_target(asked: Any) -> int:
    """The hits one empty-field scan stops at.

    Text that is not a whole number, and any count under 1, read as
    ``DEFAULT_HITS_PER_SCAN``.
    """
    try:
        held = int(str(asked).strip())
    except (TypeError, ValueError):
        return DEFAULT_HITS_PER_SCAN
    if held < 1:
        return DEFAULT_HITS_PER_SCAN
    return held
```

A reversal vote is a market on one timeframe where the twelve-voter consensus and the Bollinger voter agree. Both name the same direction, and that direction is not neutral. The tab reads it and shows it in each sector's count of reversal calls. It does not decide what publishes.

Code: `src/trading/ata_spm.py, in AssetVote.is_reversal`

```python
    @property
    def is_reversal(self) -> bool:
        """True while the band voter and the consensus name one direction.

        A ``SignalDirection.NEUTRAL`` on either side is not a reversal.
        """
        if self.direction == SignalDirection.NEUTRAL:
            return False
        return self.band_direction == self.direction
```

Each kind of entry takes these lines.

Code: `src/trading/ata_spm.py, in SECTOR_LINE_FORMAT`; `src/trading/ata_spm.py, in MARKET_LINE_FORMAT`

```python
SECTOR_LINE_FORMAT = "{sector} ({asset_class})"
SECTOR_META_FORMAT = "{assets} asset(s) · {votes} vote(s) · {calls} reversal call(s)"
MARKET_LINE_FORMAT = "{ticker} in {asset_class}"
MARKET_META_FORMAT = "1 market on {venue} · {votes} vote(s) · {hits} hit(s)"
#: One phase-one row per timeframe of a one-market scan: the candles read
#: and what the vote came to.
MARKET_TIMEFRAME_FORMAT = "{candles} candle(s) · {reading}"
#: What ``MARKET_META_FORMAT`` names for a market no configured venue lists.
NO_VENUE_NAME = "no venue"
MARKET_HIT_READING = "{direction} vote, hit"
MARKET_REFUSED_READING = "{direction} vote, refused by the gates"
MARKET_NO_VOTE_READING = "no vote"
```

The zone's status line counts sectors and markets apart, so a run that holds both counts both.

Code: `src/gui/main_tabs/market_inspector_surface.py, in ata_spm_zone_text`

A walk goes market by market. A Scan All sector walks its whole list. A sector with a hit target walks until it has that many hits.

Code: `src/trading/ata_spm.py, in walks_order`; `src/trading/ata_spm.py, in NO_HIT_TARGET`

```python
def walks_order(scan: Any) -> bool:
    """Whether one ``Sector`` or ``SectorScan`` walks its list market by market.

    A ``walk_all`` scan walks the whole list; a ``hit_target`` above
    ``NO_HIT_TARGET`` walks it until that many hits.
    """
    if getattr(scan, "walk_all", False):
        return True
    return int(getattr(scan, "hit_target", NO_HIT_TARGET)) > NO_HIT_TARGET
```

A Scan All builds one walking sector per class, tells the counter which list it reads, and runs them. After each market and each hit, the walk hands back one progress record. One function writes the line each record carries.

Code: `src/trading/ata_spm.py, in SectorBoard.compute_all`; `src/trading/ata_spm.py, in ScanProgress`; `src/trading/ata_spm.py, in market_line`

```python
def _scan_until_hits(
    voter: VotingEngine,
    assets: list,
    timeframes: list,
    candle_source: Any,
    cost: RoundCost,
    clock: Callable,
    scan: SectorScan,
    judge: Callable,
    progress: Optional[Callable] = None,
) -> None:
    """Market by market, every timeframe each, until ``scan.hit_target`` hits,
    with ``progress`` handed one ``ScanProgress`` after each market and each hit.

    Each market's votes are judged by ``judge`` in timeframe order after its
    last timeframe is read, a ``GateScan.would_fire`` verdict is one hit into
    ``scan.hits``, every ``ChartPull`` joins ``scan.pulls``, the hit that
    reaches the target ends the walk with ``scan.stopped_at_target`` True, and
    a target of ``NO_HIT_TARGET`` walks every market and stops at no count.
    """
```

### What the field draws while a walk runs

During a walk, the zone draws the Indicator Voting Panel of the market under read, and nothing else. The panel holds one row per timeframe that answered candles and one cell per voter, plus the Net, Comp and Conf columns. It uses the colours of the Live tab's own panel. The title names the market, the word `reading`, and the count of bullish, bearish and neutral votes.

Code: `src/gui/main_tabs/market_inspector_surface.py, in panel_grid`; `src/gui/main_tabs/market_inspector_surface.py, in scan_panel`

```python
def panel_grid(
    symbol: Any, label: Any, rows: Any, lines: Any = (), tooltip: Any = None
) -> Optional[dict]:
    """One Indicator Voting Panel: its title, its two ``panel_table`` tables,
    its ``lines`` and its ``tooltip``, ``PANEL_TOOLTIP_FORMAT`` while none is given.
```

The zone stays where the operator left it. Neither build moves its scroll to the bottom on each market. The grid asks for 592 pixels: a 44-pixel timeframe column, six 58-pixel voter columns, two 52-pixel columns and a 96-pixel Conf column. It draws whole in a tab 1400 pixels wide. At 900 and 700 pixels, the last three columns sit past the edge of the pane, with a horizontal scroll bar under them.

Code: `src/gui/main_tabs/market_inspector_surface.py, in PANEL_CONF_WIDTH_PX`

```python
PANEL_TF_WIDTH_PX = 44
PANEL_CELL_WIDTH_PX = 58
PANEL_NET_WIDTH_PX = 52
PANEL_CONF_WIDTH_PX = 96
```

One grid serves two places. An open entry of a called asset draws the grid with its gate chain lines under it. The market under read gets the same grid with no gate line, because no chain has run over that market yet.

Code: `src/gui/main_tabs/market_inspector_surface.py, in voting_panel`; `src/gui/main_tabs/market_inspector_surface.py, in scan_panel`; `src/trading/ata_spm.py, in panel_rows_for`

```python
def scan_panel(reading: Any) -> Optional[dict]:
    """The Indicator Voting Panel of the market a running walk is reading.

    ``reading`` is ``ata_spm.SectorBoard.progress_panel``, and the panel
    carries no ``gate_rows`` line: no chain has run over the market yet.
    """
```

```python
PANEL_SUMMARY_FORMAT = "▲ {bullish}  ▼ {bearish}  ─ {neutral}"
```

Each market read writes one line to the Trading Gate Activity, and not to the zone. The line names the symbol, the timeframes, the vote count and the verdict.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._take_scan_progress`; `src/trading/ata_spm.py, in market_line`

```python
SCAN_MARKET_LINE_FORMAT = "{symbol} · {timeframes} · {votes} vote(s) · {verdict}"
SCAN_MARKET_HIT_FORMAT = "hit on {labels}"
SCAN_MARKET_BLOCKED_FORMAT = "no hit: the gates blocked {names}"
```

### The counter

In both builds, a scan's counter sits at the right end of the zone's position line, just above the entry. It shows nothing while no scan runs.

Code: `src/gui/web/market_inspector.js, in ZoneStepper`; `src/gui/main_tabs/market_inspector_surface.py, in zone_view`; `src/trading/ata_spm.py, in SCAN_PROGRESS_FORMAT`

```python
#: The zone's line while a by-volume scan runs, redrawn after each market.
SCAN_PROGRESS_FORMAT = "Scanning {asset_class} · {read} of {total} · {hits} hit(s)"
#: The zone's line from the press until the market list is read.
SCAN_LISTING_FORMAT = "Scanning {asset_class} · reading the market list"
```

### What a scan reports

An empty zone can mean three things. Its line says which: no scan has run yet, a scan is running, or a scan finished and found nothing.

Code: `src/gui/main_tabs/market_inspector_surface.py, in empty_table_text`

```python
def empty_table_text(scan_state: Any, noun: Any) -> str:
    """The sentence an empty table carries for one scan state.

    ``SCAN_NOT_ASKED``, ``SCAN_RUNNING`` and ``SCAN_FINISHED`` each get
    their own wording, so the three never read alike.
    """
```

Both builds report the same three states, so the React page draws the line the way the Qt window does.

Code: `src/gui/market_inspector.py, in MarketInspectorTab.scan_state`

A Refresh that stops part way reports no scan at all. The analyzer clears its pairs and its scan time before it runs the pair test. It sets the time again only once that test answers. A Refresh the analyzer stopped then leaves no time and no pairs from the Refresh before it. A cleared time reads as an age no freshness window accepts. The sector charts then read their candles again, rather than draw from a scan nobody finished.

Code: `src/trading/market_inspector.py, in MarketInspector.scan_universe`; `src/gui/main_tabs/market_inspector_surface.py, in inspector_scan_age`

```python
def inspector_scan_age(inspector: Any) -> float:
    """The seconds since the Market Inspector's last universe scan.

    An analyzer that has never scanned answers ``NO_SCAN_AGE``, which no
    freshness window accepts.
    """
    import time

    at = float(getattr(inspector, "last_scan_ts", 0.0) or 0.0)
    if at <= 0.0:
        return NO_SCAN_AGE
    return max(0.0, time.time() - at)
```

A scan ends with one note in the Trading Gate Activity. The note names the markets no venue lists, the timeframes no venue serves, and the markets that sent back no candle. It also names each market no built bot variant trades, with that market's own reason.

Code: `src/trading/ata_spm.py, in UNLISTED_TEXT`; `src/gui/main_tabs/market_inspector_surface.py, in NO_CANDLE_TEXT`

```python
UNLISTED_TEXT = "No configured venue lists {symbols}."
UNSERVED_TEXT = "No venue serves {labels}."
#: The zone line for the sizes the one venue a scan read serves no candle of.
UNSERVED_VENUE_TEXT = "{venue} serves no {labels} candle, so none is read."
#: The scan's own sentence for the markets it read that no built bot variant
#: trades. They stay in ``SectorScan.assets``, so they chart and they report.
UNTRADEABLE_TEXT = "Read and not traded, no bot variant trades {symbols}: {reason}"
#: What ends one UNTRADEABLE_TEXT sentence before the next, since the format
#: itself carries no stop; the last sentence keeps none, as it does today.
UNTRADEABLE_SEPARATOR = ". "
```

```python
NO_CANDLE_TEXT = "No candles came back for {symbols}."
```

The note groups the markets by reason and writes one sentence per group. The note names a symbol as unread only when every ticked timeframe came back empty for it. No market leaves the scan: a named market keeps its place in the asset list, the charts and the reports.

Code: `src/trading/ata_spm.py, in untradeable_markets`; `src/trading/ata_spm.py, in UNTRADEABLE_SEPARATOR`

Each timeframe keeps that market's last close beside its count of candles. The note reads those closes, rather than asking a venue.

Code: `src/trading/ata_spm.py, in scanned_closes`

```python
def scanned_closes(timeframes: Any) -> dict:
    """Each market's last close across a scan's timeframes, the first timeframe
    that read one answering for it."""
```

The scan reports a timeframe with too few candles, and never votes on it. The floor is thirty candles, the number the gate scan needs.

Code: `src/trading/ata_spm.py, in MIN_CANDLES_TO_VOTE`; `src/trading/ta_engine.py, in MIN_CANDLES_FOR_TA`; `src/trading/ata_spm.py, in TIMEFRAME_VOTE_FORMAT`

```python
#: The candles one timeframe needs before ``_scan_timeframe`` votes on it.
MIN_CANDLES_TO_VOTE = ata_gate_scan.MIN_CANDLES_FOR_TA
```

Under the floor, a vote is thin. On twenty-five hourly candles, seven of the twelve voters abstain for want of history, and the other five still produce a direction.

Code: `src/trading/ata_spm.py, in MIN_CANDLES_TO_VOTE`

The scan also writes to the program's log, one line per phase. Every line goes to the log at info level, so the system log and the Console pane carry it. The same line goes to the Trading Gate Activity.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._say`

```python
def _say(self, message: str, level: str = ACTIVITY_INFO) -> None:
    """Write one scan phase line to the log and to the Trading Gate Activity.

    ``scanLogged`` crosses to the window thread, where
    ``_take_scan_line`` hands the line to ``_activity_log``.
    """
    logger.info(message)
    self.scanLogged.emit(message, level)
```

One press writes these lines.

Code: `src/trading/ata_spm.py, in SCAN_PRESSED_TEXT`

```python
SCAN_PRESSED_TEXT = (
    "ATA-SPM scan pressed: {sectors}, ticker '{ticker}', target {hits} hit(s)"
)
SCAN_BUSY_TEXT = "ATA-SPM scan pressed while a scan is running; press ignored"
SCAN_ALL_PRESSED_TEXT = (
    "ATA-SPM scan all pressed: {sectors}, every timeframe, no hit target"
)
NO_TIMEFRAME_LIST_TEXT = "no timeframe"
TIMEFRAME_LIST_JOIN = " "
MARKET_READ_TEXT = "ATA-SPM read {symbol} on {label} from {venue}: {candles} candle(s)"
MARKET_EMPTY_TEXT = "ATA-SPM read {symbol} on {label} from {venue}: no candles"
MARKET_REFUSED_TEXT = "ATA-SPM read {symbol} on {label} from {venue}: refused, {reason}"
HIT_TEXT = "ATA-SPM hit: {call}"
SCAN_FINISHED_TEXT = "ATA-SPM scan finished: {headline} · {meta}. {method}"
SCAN_NOTE_TEXT = "ATA-SPM scan finished: {note}"
SCAN_EMPTY_TEXT = "ATA-SPM scan finished: no sector to scan"
SCAN_FAILED_TEXT = "ATA-SPM scan failed: {error}"
```

In the Trading Gate Activity, most lines draw at info. A scan that failed draws at error. These lines draw at warning:

- a read that sent back no candles
- a press made while a scan runs
- a finished scan with no vote
- the scan's closing note
- an order line with no volume figure
- a wait after a rate refusal

Code: `src/gui/market_inspector.py, in MarketInspectorTab._say_scan_end`; `src/gui/market_inspector.py, in ACTIVITY_WARNING`

Each read names where it read, what it read, and why it read nothing.

Code: `src/trading/ata_asset_maps.py, in venue_candle_read`; `src/exchange/market_inspector_fetcher.py, in NO_VENUE_TEXT`

```python
#: The refusals ``venue_candle_read`` names, one per reason it read nothing.
UNMAPPED_TEXT = "no map lists {symbol}"
UNVENUED_TEXT = "no configured venue lists {symbol}"
UNSERVED_TEXT = "{venue} does not serve {timeframe}"
NO_ADAPTER_TEXT = "no fetcher serves {venue}"
```

Each module names its own refusals. The scan note's sentence and one read's refusal are two separate texts.

Code: `src/trading/ata_spm.py, in UNSERVED_TEXT`; `src/trading/ata_asset_maps.py, in UNSERVED_TEXT`

A mapped name names its own venue as the source. A crypto name served from the held Refresh names the scan. A read through a connector names the exchange.

Code: `src/gui/main_tabs/market_inspector_surface.py, in sector_candle_read`; `src/gui/main_tabs/market_inspector_surface.py, in CANDLES_FROM_SCAN`

```python
CANDLES_FROM_SCAN = "universe scan"
```

### Opposing Pairs

The Opposing Trades zone shows the pairs the last Refresh kept. A market reaches long or short only when two or more of its timeframes sit at the same Bollinger extreme. A thirty-day return correlation inside the configured negative window raises a candidate pair. A test for a long-run equilibrium then decides it.

Code: `src/trading/market_inspector.py, in MarketInspector._score_market`; `src/trading/market_inspector.py, in MarketInspector._find_opposing_pairs`

```python
def _find_opposing_pairs(self, signals: list, closes_by_symbol: dict) -> list:
    """Enumerate long × short candidates; keep the cointegrated ones.

    The 30-day return correlation raises a candidate and no longer decides
    it: ``cointegration_test`` runs on the full close series and a pair it
    refuses never reaches the table.
    """
    longs = [s for s in signals if s.direction == "long" and s.score >= 0.3]
    shorts = [s for s in signals if s.direction == "short" and s.score >= 0.3]
```

Two markets can move opposite each other for a year with no relationship between them. The test is cointegration, in both of its standard forms, taken from the statsmodels package. A pair passes only when both forms reject the null of no cointegration. Engle-Granger's figure must read 0.05 or below. Johansen must read above its 95 per cent critical value for rank zero.

Code: `src/trading/pair_selection.py, in cointegration_test`; `src/trading/pair_selection.py, in SIGNIFICANCE`

```python
WINDOW_BARS = 365
MIN_OBSERVATIONS = 120
SIGNIFICANCE = 0.05
```

Code: `src/trading/pair_selection.py, in engle_granger_p_value`; `src/trading/pair_selection.py, in johansen_trace`

```python
def engle_granger_p_value(left: Sequence[float], right: Sequence[float]) -> float:
    """The Engle-Granger two-step p-value from ``statsmodels.tsa.stattools.coint``."""
```

A pair with fewer than 120 daily closes is not tested and not shown. The test refuses a flat series before it runs, with a reason of its own, not a test result.

Code: `src/trading/pair_selection.py, in is_flat`; `src/trading/pair_selection.py, in FLAT_SERIES_DETAIL`

```python
SHORT_SERIES_DETAIL = "series shorter than {minimum} bars"
FLAT_SERIES_DETAIL = "series holds one repeated price"
```

The correlation test needs no package at all. One function works out the coefficient, and the chance of one as large in either direction, from the Student t distribution, with numpy alone.

Code: `src/trading/pair_selection.py, in pearson_correlation`

```python
def pearson_correlation(
    left: Sequence[float], right: Sequence[float]
) -> tuple[float, float]:
    """Pearson's r over two samples, and its two-sided t-test p-value.

    A sample under ``MINIMUM_SAMPLE`` observations, one of unequal length, or
    one whose spread is zero answers a nan coefficient, which the ``is_flat``
    and finite arms of ``correlation_test`` refuse.
    """
```

The analyzer's own correlation reads that one function. The thirty-day correlation that raises a candidate and the coefficient an entry prints can never be two different formulae.

Code: `src/trading/market_inspector.py, in MarketInspector._pearson`

The two functions that call the statistics package load it themselves, and no other code loads it. The program starts before the package loads. A missing package raises its own error, and never counts as a refused pair.

Code: `src/trading/pair_selection.py, in engle_granger_p_value`; `src/trading/pair_selection.py, in cointegration_test`

The program names scipy beside statsmodels in one list, because statsmodels needs scipy. One check reads that list before any test runs, so the topology pane can name a missing package first.

Code: `src/trading/pair_selection.py, in COINTEGRATION_REQUIREMENTS`; `src/trading/pair_selection.py, in missing_cointegration_package`

```python
COINTEGRATION_PACKAGE = "statsmodels"
COINTEGRATION_REQUIREMENTS: tuple[str, ...] = (COINTEGRATION_PACKAGE, "scipy")
```

The statistics package ships as the `cointegration` extra, and the build installs that extra. The shipped app carries the package, so the pair test runs. An install that does not name the extra runs without the cointegration test. The scan's status line then names the missing package, not the error.

Code: `tools/deps.py, in CONSUMER_EXTRAS`; `src/gui/main_tabs/market_inspector_surface.py, in analyzer_error_text`

```python
#: A scan that stopped on an absent package names the package, not the traceback.
ANALYZER_MISSING_PACKAGE_FORMAT = (
    "Opposing Pairs needs {package}, which this build left out"
)
```

The status line uses the second sentence only for a missing package that names itself. Every other failure keeps the first, "Analyzer error:" with the error.

Code: `src/gui/main_tabs/market_inspector_surface.py, in analyzer_error_text`; `src/gui/main_tabs/market_inspector_surface.py, in ANALYZER_ERROR_FORMAT`

The project file declares the extra.

Code: `pyproject.toml`

```toml
cointegration = ["statsmodels>=0.15.0"]
```

The build leaves nine packages out of the shipped app.

Code: `tools/spec_common.py, in EXCLUDES`

```python
EXCLUDES: tuple[str, ...] = (
    "tkinter",
    "matplotlib",
    "PIL",
    "IPython",
    "jupyter",
    "notebook",
    "pytest",
    "sphinx",
    "setuptools",
)
```

A name in that list must not also sit in the project's core dependencies. Neither statistics package sits in either list. The list leaves both out on purpose, so the shipped app carries the cointegration test. With scipy absent, neither statsmodels module the test reads can load, so leaving out scipy alone would strip the test. No code in the program loads seven of the nine names. The program loads matplotlib and PIL only where the built app never reaches.

Code: `tools/spec_common.py, in EXCLUDES`

The zone's own line names the whole funnel: the markets read, the markets with a direction, the pairs tested, and whether any held an equilibrium.

Code: `src/gui/main_tabs/market_inspector_surface.py, in scan_counts`; `src/gui/main_tabs/market_inspector_surface.py, in OPPOSING_TRADES_FUNNEL_FORMAT`

```python
def scan_counts(signals: Any, tested: Any) -> dict:
    """The three counts the Opposing Trades funnel line names.

    ``covered`` is one per market the scan scored, ``directed`` one per market
    that reached long or short, and ``tested`` one per candidate pair.
    """
```

## Where the analysis happens

One analyzer does the maths. One method runs the whole pipeline and keeps the results on the analyzer.

Code: `src/trading/market_inspector.py, in MarketInspector`; `src/trading/market_inspector.py, in MarketInspector.scan_universe`

```python
def scan_universe(
    self,
    candles_by_symbol_by_tf: dict,
    active_symbols: set,
    closes_by_symbol: dict,
) -> None:
```

Two steps run under it.

Code: `src/trading/market_inspector.py, in MarketInspector.scan_universe`

| Step | What it produces | Code |
| ---- | ---------------- | ---- |
| one timeframe's read | one result per timeframe | `src/trading/market_inspector.py, in MarketInspector._analyze_tf` |
| one market's score | one signal per market | `src/trading/market_inspector.py, in MarketInspector._score_market` |

One analyzer serves two readers. The tab owns the fetch and writes into it. The Market Inspector page of the Bot Details dialog reads back out of it. No reader holds a second copy of the score.

Code: `src/trading/market_inspector.py, in get_shared_inspector`; `src/gui/market_inspector.py, in build_per_bot_view`

```python
    @property
    def last_signals(self) -> list:
        return list(self._last_signals)

    @property
    def last_pairs(self) -> list:
        return list(self._last_pairs)

    @property
    def last_tested(self) -> list:
        """Every candidate ``cointegration_test`` ran on during the last scan."""
        return list(self._last_tested)

    @property
    def last_closes(self) -> dict:
        """The daily closes the last scan tested, keyed by base symbol."""
        return dict(self._last_closes)
```

The analyzer keeps one entry for each candidate pair the equilibrium test ran on, whether it passed or not. The Opposing Trades funnel line is the one reader of that list.

Code: `src/trading/market_inspector.py, in MarketInspector.last_tested`; `src/gui/main_tabs/market_inspector_surface.py, in scan_counts`

The per-bot page comes from one description of the screen. It returns the rows, the groups, the words, the colours and the layout numbers as values. The Qt build draws them as widgets, and the React build draws them as page elements.

Code: `src/gui/main_tabs/market_inspector_tab_surface.py, in per_bot_view`

```python
def per_bot_view(bot: Any) -> dict:
    """The per-bot Market Inspector screen as values, read off the shared
    analyzer's most recent scan.
```

**The failure line shows as plain characters.** Where the per-bot view fails to build, the tab draws one amber line that names the failure. That line carries the caught error, which the program did not write. The label shows plain text, and the fixed half of the line carries no tag. An error that holds a tag or an image address shows those characters, and the tab builds nothing from them. The Paper and Simulator copies of the tab draw the same line the same way.

Code: `src/gui/live_settings/market_inspector_tab.py, in MarketInspectorTabMixin._create_market_inspector_tab`; `src/gui/main_tabs/market_inspector_tab_surface.py, in FALLBACK_TEXT_FORMAT`

```python
msg = QLabel(mi_surface.fallback_text(type(exc).__name__, exc))
# The line carries the caught error, which the application did
# not write, so the label draws characters and loads nothing.
msg.setTextFormat(Qt.PlainText)
```

## Fetching

The tab reads the exchanges through a getter, not a copy, so it always sees the current set of connected exchanges. The application's scheduler runs the fetch.

Code: `src/gui/market_inspector.py, in MarketInspectorTab.set_exchange_source`

The fetch serves its last result while that result is young enough. The Refresh button asks for a fresh read every time.

Code: `src/exchange/market_inspector_fetcher.py, in fetch_htf_universe`; `src/gui/market_inspector.py, in MarketInspectorTab._start_fetch`

```python
async def fetch_htf_universe(
    reads: dict,
    active_symbols: Optional[set] = None,
    top_n: int = DEFAULT_TOP_N,
    progress_cb=None,
    force_network: bool = False,
    min_refresh_s: float = DEFAULT_MIN_REFRESH_S,
) -> FetchResult:
    """Fetch daily and weekly OHLC for the top_n markets plus active_symbols on
    each venue in ``reads``, a base taken from the first venue serving it.

    ``meta`` names the first venue and, under ``SYMBOL_VENUES_KEY``, each base's
    venue. Serves the first venue's ``_cached_result`` unless force_network is
    set, and no venue named answers ``NO_VENUE_TEXT``.
    """
```

Three helpers do the work inside it.

Code: `src/exchange/market_inspector_fetcher.py, in fetch_htf_universe`

| Helper | What it does | Code |
| ------ | ------------ | ---- |
| the market pick | ranks each read venue's tickers by 24-hour quote volume | `src/exchange/market_inspector_fetcher.py, in _pick_universe` |
| the market read | reads each market's daily candles, and its weekly ones where the venue serves them | `src/exchange/market_inspector_fetcher.py, in _fetch_one_symbol` |
| the weekly rollup | makes the weekly candles from the daily ones where the venue serves no weekly candle | `src/exchange/market_inspector_fetcher.py, in weekly_from_daily` |

The weekly series has one definition. It calls the stone tablets' own rollup, with each week moved to start on Monday 00:00 UTC. The chart venue stamps its own weekly bar on that day.

Code: `src/exchange/market_inspector_fetcher.py, in weekly_rows_from_daily`; `src/exchange/market_inspector_fetcher.py, in MONDAY_OFFSET_MS`

```python
def weekly_rows_from_daily(rows: list) -> list:
    """One weekly OHLCV row per calendar week of daily rows, through the
    tablets' _rollup; each row is [ts_ms, open, high, low, close, volume].

    Each timestamp is moved back by MONDAY_OFFSET_MS before _rollup and forward
    after it, so every bucket starts on a Monday 00:00 UTC.
    """
    shifted = [[int(row[0]) - MONDAY_OFFSET_MS, *row[1:6]] for row in rows]
    return [
        [int(row[0]) + MONDAY_OFFSET_MS, *row[1:]]
        for row in _rollup(shifted, DAYS_PER_WEEK, WEEK_MS)
    ]
```

The scan asks a venue only for what its own table lists.

Code: `src/exchange/market_inspector_fetcher.py, in exchange_timeframes`

```python
def exchange_timeframes(reads: Any) -> tuple[str, ...]:
    """Every size ``served_sizes`` answers for a venue in ``reads``, plus
    WEEKLY_TIMEFRAME while DAILY_TIMEFRAME is served, the key weekly_from_daily
    serves; no venue answers no size."""
```

Every crypto row carries that table, and a listing answers whether it serves one timeframe. Where the venue's reads hold no table, the platform's own record of its candle sizes answers. A venue that publishes no candle read serves none.

Code: `src/exchange/market_inspector_fetcher.py, in served_sizes`; `src/exchange/timeframes.py, in available_timeframes`

A Refresh reads two series, the daily and the weekly, and puts both in its map. The analyzer walks whatever timeframes the map holds. The list below also names a monthly timeframe, and no code reads that list.

Code: `src/exchange/market_inspector_fetcher.py, in _fetch_one_symbol`; `src/trading/market_inspector.py, in HTF_TIMEFRAMES`

```python
HTF_TIMEFRAMES = ("1d", "1w", "1M")
```

A Refresh reads the venues the crypto Sector reads, and a scan reads the venues its own Sector reads, as [The venues a Sector reads](#the-venues-a-sector-reads) gives. The tab reads each venue through its signed-in connector where one is in reach, else through the venue's public reads. A ccxt venue's public reads use a ccxt instance built with no key. Robinhood and the brokers answer only through their signed-in connector. With none in reach, the tab refuses each read and names that cause.

Code: `src/gui/main_tabs/market_inspector_surface.py, in sector_reads`; `src/exchange/public_market.py, in venue_reader`

Each venue's product list and its 24-hour volumes come through the same reads. A base's volume is the largest figure any read venue gives it.

Code: `src/exchange/market_inspector_fetcher.py, in trading_products`; `src/exchange/market_inspector_fetcher.py, in fetch_quote_volumes`

```python
async def fetch_quote_volumes(
    reads: dict,
    min_refresh_s: float = DEFAULT_MIN_REFRESH_S,
) -> dict[str, float]:
    """The 24 h quote volume per base symbol each venue in ``reads`` answers.

    Serves a venue's ``_LAST_VOLUMES`` entry while younger than min_refresh_s,
    else asks its get_all_tickers.
    """
```

A product reaches a walk only while the market table of a venue the Sector reads lists it as trading. The tab reads each venue's record under that venue's own keys. On Coinbase, the status must read online, with trading disabled unset. A venue whose record names no such field reads the active flag ccxt takes from that venue's page.

Code: `src/exchange/ccxt_connector.py, in is_listed_market`

```python
    trading_status="status",
    trading_value="online",
    trading_disabled="trading_disabled",
```

The rollup's week uses these lengths.

Code: `src/exchange/market_inspector_fetcher.py, in MONDAY_OFFSET_MS`

```python
DAILY_TIMEFRAME = "1d"
WEEKLY_TIMEFRAME = "1w"
DAYS_PER_WEEK = 7
DAY_MS = 86_400_000
WEEK_MS = DAYS_PER_WEEK * DAY_MS
#: 1970-01-01 is a Thursday; the first Monday, 1970-01-05, is four days on.
MONDAY_OFFSET_MS = 4 * DAY_MS
```

A public read asks for no more candles than one request answers on that venue: the limit ccxt declares for the market's type. The window then ends at the press.

Code: `src/exchange/public_market.py, in declared_candle_limit`

```python
def declared_candle_limit(instance: Any, market: Any) -> Optional[int]:
```

The scan and Refresh share one candle store. A crypto name uses the candles a Refresh read while that Refresh is under fifteen minutes old. Past that, the scan reads again.

Code: `src/gui/main_tabs/market_inspector_surface.py, in CANDLES_FRESH_SECONDS`; `src/exchange/market_inspector_fetcher.py, in DEFAULT_MIN_REFRESH_S`

```python
CANDLES_FRESH_SECONDS = DEFAULT_MIN_REFRESH_S
```

The scan tries its sources in order and stops at the first that answers. A map row, and a row that a list read at press time answered, reads its own venue. A crypto name takes its Refresh candles when the Refresh read it from the venue tried and is under fifteen minutes old. Every other crypto name reads the connected crypto venues in turn, and a contract row reads the venue that listed it. With no venue to read, the scan reads nothing, and the market's line says so.

Code: `src/gui/main_tabs/market_inspector_surface.py, in sector_candle_read`

```python
def sector_candle_read(
    inspector: Any,
    symbol: Any,
    timeframe: Any,
    reads: Any = None,
    scan_venue: Any = "",
    before_s: Optional[float] = None,
) -> tuple:
    """The source, the candles and the refusal for one scanned symbol.

    A map or screener row ``listing_of`` names reads through its own venue, a
    contract row and every crypto name through each venue in ``reads`` in
    turn until one answers, a crypto name taking ``inspector_candles`` while
    the universe scan of that venue, ``scan_venue``, is younger than
    ``CANDLES_FRESH_SECONDS``, no venue named answers ``NO_VENUE_TEXT``, and
    a ``before_s`` reads up to ``HISTORY_LIMIT`` candles opening before that
    second from the venue.
    """
```

A candle read passes, as `scan_venue`, the venue the last Refresh read that market from. An earlier-candle read passes none.

Code: `src/gui/main_tabs/market_inspector_surface.py, in refresh_venue`; `src/gui/market_inspector.py, in MarketInspectorTab._read_candles`

Code: `src/trading/ata_asset_maps.py, in listing_of`; `src/trading/ata_asset_maps.py, in venue_candle_read`

```python
def listing_of(symbol: Any) -> Optional[AssetListing]:
    """The ``MAPS`` row for one symbol, else a press-time list read's row, else a ``futures_listings`` row, else None."""
```

The markets one class holds come back in the order their source ranked them.

Code: `src/trading/ata_spm.py, in markets_of`

```python
def markets_of(class_source: Any, asset_class: Any) -> MarketOrder:
```

Each build hands the scan board its market source, its candle source and its class source when it builds the tab. Neither build reads an empty source for the life of the screen.

Code: `src/gui/market_inspector.py, in MarketInspectorTab.__init__`; `src/gui/main_tabs/market_inspector_surface.py, in MarketInspectorScreenModel`

```python
self.set_ata_sources(
    sector_assets, self._scanned_candles, self._class_markets
)
```

Three readers serve those sources. One answers the markets a named sector holds: the shipped sector map for crypto, and the asset maps for every other class. One answers the four timeframes a class scans. One names each market the note reports as read and not traded.

Code: `src/gui/main_tabs/market_inspector_surface.py, in sector_assets`; `src/trading/ata_spm.py, in timeframes_for`; `src/trading/ata_spm.py, in untradeable_markets`

```python
def sector_assets(sector: Any, asset_class: Any) -> list:
    """The ``ata_asset_maps.AssetListing`` rows one named sector holds.

    ``ata_spm.CLASS_CRYPTO`` reads the shipped sector map and charts off the
    Market Inspector universe scan; every other class reads ``MAPS``.
    """
```

One function loads the sector map, and the topology detectors read that same copy.

Code: `src/trading/topology_proposals.py, in load_sector_map`

### The venues and the timeframes each serves

The chart venue answers four intervals. It spells two of them differently from the way the engine names them.

Code: `src/trading/stone_tablets/ra_fetcher.py, in YAHOO_INTERVALS`

```python
YAHOO_INTERVALS: dict[str, str] = {
    "1h": "1h",
    RA_TIMEFRAME: "1d",
    "1w": "1wk",
    "1M": "1mo",
}
```

It refuses an hourly window longer than 729 days: 729 answers, and 730 returns an error. The adapter records that reach and moves the start of a longer request forward. An over-long ask then returns the candles that exist, instead of nothing. The other three intervals carry no recorded limit.

Code: `src/trading/stone_tablets/ra_fetcher.py, in YAHOO_REACH_DAYS`

```python
YAHOO_REACH_DAYS: dict[str, int] = {
    "1h": 729,
    RA_TIMEFRAME: UNCAPPED_REACH_DAYS,
    "1w": UNCAPPED_REACH_DAYS,
    "1M": UNCAPPED_REACH_DAYS,
}
```

A contract's candles come from the venue that lists it, through the same reads, on that venue's own sizes.

Code: `src/trading/ata_asset_maps.py, in futures_listings`

Every venue candle carries its time in seconds: the unit of the connector's candles, the chart's time axis and the confirmation timer.

Code: `src/trading/ata_asset_maps.py, in MS_PER_S`; `src/trading/ata_asset_maps.py, in _candles_of`

```python
def futures_listings(reads: Any) -> tuple[list, dict, str]:
    """The contract rows the venue in ``reads`` lists as trading, their
    ``contract_figures`` by symbol, and the refusal where it answered no row.

    Each read empties ``_FUTURES`` and ``_FUTURES_UNPLACED`` first, and no
    venue named answers ``NO_VENUE_TEXT``.
    """
```

### The asset maps

One row describes one asset a sector holds, with the venue and the ticker that carry it.

Code: `src/trading/ata_asset_maps.py, in AssetListing`

```python
@dataclass(frozen=True)
class AssetListing:
    """One asset a sector holds, with the venue and ticker carrying it.

    ``quote`` is the currency the venue prices ``ticker`` in, which
    ``YahooChartAdapter.fetch_chunk`` checks its answer against; ``volumed``
    says whether ``venue`` sends a volume figure on ``ticker``'s bars;
    ``served`` is the venue's own timeframe table when the row was read off
    one; ``sector`` the sector the venue's quote named; ``form`` the contract
    form the row takes, drawn by ``form_label``; and ``underlying`` what the
    row is written on, answered by ``underlying_name``.
    """
```

Forex is the class built end to end, and its tiers are liquidity tiers. The major tier is the seven pairs that hold the dollar. The minor tier is every cross of two of those currencies with no dollar in it: twenty-one pairs. The exotic tier exists and holds no pair, because no pair is named for it yet.

Code: `src/trading/ata_asset_maps.py, in FOREX_MAJOR`; `src/trading/ata_asset_maps.py, in FOREX_MINOR`; `src/trading/ata_asset_maps.py, in FOREX_EXOTIC`

```python
CROSS_ORDER: tuple[str, ...] = ("EUR", "GBP", "AUD", "NZD", "CAD", "CHF", "JPY")
```

The minor tier pairs each of those seven currencies with every one after it in that order.

Code: `src/trading/ata_asset_maps.py, in FOREX_MINOR`; `src/trading/ata_asset_maps.py, in CROSS_ORDER`

```python
FOREX_MINOR: tuple[AssetListing, ...] = tuple(
    _yahoo_fx(f"{base}/{quote}")
    for at, base in enumerate(CROSS_ORDER)
    for quote in CROSS_ORDER[at + 1 :]
)
```

Commodities carries funds and not futures. A futures chart longer than a few months joins two or more contracts together, and every join is a price step nobody traded. This platform sells against a dollar target, so an invented step moves every level behind it. A fund holds the metal, prices in dollars, and has no expiry and no roll.

Code: `src/trading/ata_asset_maps.py, in METALS_PHYSICAL`; `src/trading/ata_asset_maps.py, in METALS_BASE`

The four precious metal funds are GLD, SLV, PPLT and PALL. The two industrial metal funds are CPER and DBB.

Code: `src/trading/ata_asset_maps.py, in METALS_PHYSICAL`; `src/trading/ata_asset_maps.py, in METALS_BASE`

The four commodity spot pairs stay in the map and stay unlisted. A metal spot quote is a dealer market with no public listing, so no free venue carries it. The chart venue answers HTTP 404 for every spelling of all four.

Code: `src/trading/ata_asset_maps.py, in METALS_SPOT`

One structure holds every map. Every ticker list, sector list and scan reads it. A second table names the published document each class's taxonomy came from.

Code: `src/trading/ata_asset_maps.py, in MAPS`; `src/trading/ata_asset_maps.py, in MAP_SOURCES`

```python
MAPS: dict[str, dict[str, tuple[AssetListing, ...]]] = {
    CLASS_FOREX: {
        SECTOR_MAJOR: _under(SECTOR_MAJOR, FOREX_MAJOR),
        SECTOR_MINOR: _under(SECTOR_MINOR, FOREX_MINOR),
        SECTOR_EXOTIC: _under(SECTOR_EXOTIC, FOREX_EXOTIC),
    },
    CLASS_COMMODITIES: {
        SECTOR_ENERGY: _under(SECTOR_ENERGY, ENERGY_PETROLEUM + ENERGY_GAS),
        SECTOR_INDUSTRIAL_METALS: _under(SECTOR_INDUSTRIAL_METALS, METALS_BASE),
        SECTOR_PRECIOUS_METALS: _under(
            SECTOR_PRECIOUS_METALS, METALS_SPOT + METALS_PHYSICAL
        ),
        SECTOR_AGRICULTURE: (),
        SECTOR_LIVESTOCK: (),
    },
    CLASS_STOCKS: {SECTOR_PORTFOLIO: _under(SECTOR_PORTFOLIO, STOCKS_PORTFOLIO)},
}
```

Energy carries the two groups the published index names, petroleum and gas. Its four funds are USO for WTI crude, BNO for Brent crude, UGA for gasoline and UNG for natural gas. The map lists no fund that holds heating oil or gasoil, because the venue answers no rows for either.

Code: `src/trading/ata_asset_maps.py, in ENERGY_PETROLEUM`; `src/trading/ata_asset_maps.py, in ENERGY_GAS`

Every forex pair the map names sends volume 0 on every bar. Two of the twelve voters read volume, and the volume voter abstains on such a series rather than put a number in its place. Spot currency trading has no single published volume anywhere, and a currency future's volume is not the pair's.

Code: `src/trading/ata_asset_maps.py, in UNVOLUMED_TEXT`

On such a series, the Z-Score takes the score before smoothing and judges no turn. Both of its levels then stay at the threshold of 1.5 deviations.

Code: `src/trading/indicators/zscore.py, in ZScoreIndicator._read`; `src/trading/indicators/zscore.py, in ZScoreIndicator.lines`; `src/trading/indicators/zscore.py, in REVERSAL_THRESHOLD`

```python
smoothed = _vwma(z_series, z_volumes, self.smoothing_period)
z = z_raw if smoothed is None else smoothed
reversals.push(smoothed, candles[i].timestamp)
```

Every formula that reads the daily open keeps it. Three read it: the volume voter, Heikin Ashi and the landing strip. Each of the three is the published formula. A fund opens at an auction, so its open is a traded price beyond doubt. A gap between an open and the previous close is what any daily bar does when the market stops trading between bars.

Code: `src/trading/ata_asset_maps.py, in AssetListing`

A venue row whose open or close sits outside its own high and low is not a candle. The read refuses each such row on its own and keeps the rest. It clamps and invents nothing.

Code: `src/trading/ata_asset_maps.py, in _candles_of`

```python
def _candles_of(ticker: str, rows: Any) -> list:
    """Every row ``candles_from_raw`` accepts, one row at a time, its
    millisecond stamp written in seconds, the unit the connector's candles carry.

    A venue row whose open or close sits outside its own high and low is not
    a candle, and it is counted into ``VENUE_ROWS_REFUSED_LOG``.
    """
```

### The stocks list

At press time, the stocks list opens with the chart venue's predefined most-active screener, at up to 250 quotes a call. It needs no sign-in, and it ranks by regular market volume. Each quote carries the company's market value, its price to book value and its dividend rates. None of the 100 quotes read on 28 December named a sector. The rest of the list comes from the sources that [Where each list comes from](#where-each-list-comes-from) names.

Code: `src/trading/ata_asset_maps.py, in screener_listings`

```python
#: The predefined Yahoo screener the stocks list is read from at press time.
SCREENER_URL = "https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved"
SCREENER_ID = "most_actives"
#: The screener serves at most 250 quotes per call.
SCREENER_COUNT = 250
```

Each stock on the list carries one of 11 groups, named in plain words, and its size, style and dividend. The group comes from the industry code the SEC publishes for the company. Where the quote names a sector, the code checks the group against it. The stock's row records a difference with its reason. [16-sector-exchange-product-tree.md](../../reference/16-sector-exchange-product-tree.md), section "The Stocks sector's 11 groups", describes the groups, the sources and the filter.

Code: `src/trading/ata_asset_maps.py, in screener_listings`; `src/trading/stock_groups.py, in grouped`

```python
    rows = grouped(rows, kept, timeout_s)
    _READ_ROWS.update({one.symbol: one for one in rows})
```

No request goes to the SEC until the User tab of Settings holds an SEC contact. Until then, each stock takes the sector its quote names, so a stock whose quote names none carries no group. The log names the reason on one line for each read of the list.

Code: `src/trading/stock_groups.py, in industry_reads`; `src/trading/stock_groups.py, in UNGROUPED_LOG`

```python
    contact = sec_contact()
    if not contact_usable(contact):
        why = UNUSABLE_CONTACT_TEXT if contact else NO_CONTACT_TEXT
        return {one: IndustryRead(why=why) for one in asked}
```

The scan walks the list by volume: the rows of the screener first, then every other row by name. The order line counts the groups the stocks carry. Where every source refuses or answers no stock, the list is the portfolio equities the simulator holds. That list holds every non-crypto name the other maps do not carry: 47 names, in map order. Each takes its group from the SEC alone, because the press read no quote. The order line names each list the press read.

Code: `src/trading/ata_asset_maps.py, in portfolio_listings`; `src/gui/main_tabs/market_inspector_surface.py, in stocks_markets`

```python
STOCKS_SCREENER_SOURCE_FORMAT = "{source}, {sectors} sector(s)"
```

While Sub-sector buttons of a Sector are lit, a scan of that Sector walks only the markets of those groups. This holds for Stock, Forex, Commodities and Crypto, and for the contracts a scan adds. The order line then names the groups. With no Sub-sector lit, the scan walks the whole list. Both builds of the Inspector read the list through the same call, and each group through the function every tab reads. A group the header's Stock layer chooses does not narrow the scan.

Code: `src/gui/main_tabs/market_inspector_surface.py, in markets_in_group`; `src/gui/main_tabs/class_filter_surface.py, in in_groups`

```python
    picked = tuple(str(one) for one in groups or ())
    if not picked:
        return order
    kept_symbol = in_groups(asset_class, picked)
    kept = [one for one in order.listings if kept_symbol(ata_spm.symbol_of(one))]
```

### The futures list

Derivatives is not a class. A contract on a crypto underlying takes Futures / Perps, and every other contract takes the class of its underlying. The press reads the contract list from each venue the Sector reads, through its signed-in connector or its public reads. The listing venue's own 24-hour quote volume ranks each contract. A venue that lists no contract market is named on the order line as offering none.

Code: `src/trading/ata_asset_maps.py, in futures_listings`; `src/gui/main_tabs/market_inspector_surface.py, in futures_markets`

```python
#: What the order line names as the source of one venue's contract list.
FUTURES_SOURCE_FORMAT = "{venue} contract markets, 24 h quote volume"
#: What ``futures_listings`` answers for a venue whose own reads list no contract.
FUTURES_NONE_FORMAT = "{venue} offers no contract market"
```

Kraken lists its contract markets on a second API. Its record in the venue layer names that API. The list and those contracts' candles read it with no key.

Code: `src/exchange/public_market.py, in CONTRACT_CCXT_IDS`; `src/exchange/public_market.py, in venue_reader`

```python
CONTRACT_CCXT_IDS: dict[str, str] = {"kraken": "krakenfutures"}
```

A press reads this list for each class that can hold a contract. That set comes from the placement's own tables.

Code: `src/gui/main_tabs/market_inspector_surface.py, in FUTURES_CLASSES`

```python
FUTURES_CLASSES = tuple(
    sorted(
        {
            ata_spm.contract_class(one)
            for one in (
                ata_spm.CLASS_CRYPTO,
                *(row[0] for row in ata_asset_maps.NON_CRYPTO_ROOTS.values()),
            )
        }
    )
)
```

## Right half: topology proposals

The middle zone of the right half is Bot Swarm Topologies. It proposes small groups of bots wired together, one proposal at a time, with the same arrows as every other zone. Each entry names the proposal, its score, how many assets, wires and new bots it holds, and the test it passed.

Code: `src/gui/main_tabs/market_inspector_topologies_surface.py, in proposal_entry`; `src/gui/main_tabs/market_inspector_topologies_surface.py, in pane_view`

```python
CARD_META_FORMAT = (
    "score {score}  •  {assets} assets  •  " "{wires} wires  •  {new_bots} new bot(s)"
)
```

A click on the entry opens it. The open entry carries two buttons, Preview and Dismiss. Preview shows the proposal's bots and wires, in a window of its own in the Qt build and inside the tab in the React build. It counts the new bots and their combined Target Balance. It carries Cancel, Adopt, Push to Sim and Push to Paper, and Cancel is the default.

Code: `src/gui/main_tabs/market_inspector_topologies_surface.py, in proposal_actions`; `src/gui/market_inspector_topologies.py, in TopologyPreviewDialog`; `src/gui/react_market_inspector_tab.py, in TopologiesPaneHost.act`

```python
def proposal_actions() -> list:
    """Preview and Dismiss, the two buttons one proposal's expansion carries."""
    return [
        action_row(PREVIEW_PART, PREVIEW_TEXT, PREVIEW_TOOLTIP, PREVIEW_WIDTH_PX),
        action_row(DISMISS_PART, DISMISS_TEXT, DISMISS_TOOLTIP, DISMISS_WIDTH_PX),
    ]
```

Four detectors build the proposals. Each time the pane asks, the main window gathers what they read. That is the 24-hour volume of each market the scout polls, the bot list, and the last Refresh scan's closes and pairs. The detectors ask no exchange and change no bot.

Code: `src/gui/main_window.py, in MainWindow._build_topology_proposals`; `src/trading/topology_proposals.py, in detect_all_topologies`

The detectors rank the proposals by score. A proposal can share two or more assets with a better one. When the shared assets make up half or more of the smaller group, the detectors drop it. The pane keeps at most 20 proposals.

Code: `src/trading/topology_proposals.py, in detect_all_topologies`

```python
            if len(overlap) >= 2 and (len(overlap) / smaller) >= 0.5:
                clash = True
                break
```

Each detector proposes one shape.

Code: `src/trading/topology_proposals.py, in detect_all_topologies`

| Detector | What it proposes | Bots it needs | Code |
| -------- | ---------------- | ------------- | ---- |
| Momentum funnel | Markets that move together. The busiest one wires profit to each of the others. | 3 or more | `src/trading/topology_proposals.py, in detect_momentum_funnel` |
| Mean-reversion pair | Two markets that move against each other, wired both ways. | 2 | `src/trading/topology_proposals.py, in detect_mean_reversion_pair` |
| Sector cluster | Four to six markets of one sector. The busiest one wires profit to each of the others. | 4 to 6 | `src/trading/topology_proposals.py, in detect_sector_cluster` |
| Distance handoff | Two bots on one asset, one at least 10 percent above its Target Balance and one at least 10 percent below. The first wires profit to the second. | 2 | `src/trading/topology_proposals.py, in detect_distance_to_band` |

Three of the four test the closes a finished Refresh scan writes. The distance handoff reads the bot list alone.

Code: `src/trading/topology_proposals.py, in detect_all_topologies`; `src/gui/main_window.py, in MainWindow._build_topology_proposals`

Each detector runs on its own. The mean-reversion pair is the only one that needs the cointegration test. In a build without statsmodels or scipy, that detector answers nothing and the other three still answer. Each proposal then carries one sentence that names the part that did not run.

Code: `src/trading/topology_proposals.py, in UNAVAILABLE_FORMAT`; `src/trading/pair_selection.py, in COINTEGRATION_REQUIREMENTS`

```python
UNAVAILABLE_KEY: str = "unavailable_tests"
UNAVAILABLE_FORMAT: str = "{detector} needs {package}, which this build left out"
```

The pane prints that sentence after its count, beside Refresh. The operator then reads it on the screen, not only in the log. A sentence that more than one proposal carries shows once.

Code: `src/gui/main_tabs/market_inspector_topologies_surface.py, in status_count`; `src/gui/main_tabs/market_inspector_topologies_surface.py, in unavailable_tests`

```python
STATUS_COUNT_FORMAT = "{proposals} proposal(s); {dismissed} dismissed"
#: Appended to the count so a contribution that did not run is named on the pane
#: and not in the log alone.
STATUS_UNAVAILABLE_FORMAT = "{count}  ·  {sentences}"
STATUS_UNAVAILABLE_JOIN = "; "
```

With statsmodels absent, the line reads "2 proposal(s); 0 dismissed  ·  Mean-reversion pair needs statsmodels, which this build left out". With every package present, it reads the count alone.

Code: `src/gui/main_tabs/market_inspector_topologies_surface.py, in status_count`

With no proposal on display, the pane reads the missing package off the build itself. The count then names it with nothing to show as well. Both builds call one function for this, so both show the same sentence.

Code: `src/trading/topology_proposals.py, in unavailable_sentences`; `src/gui/main_tabs/market_inspector_topologies_surface.py, in unavailable_tests`

```python
def unavailable_sentences() -> list[str]:
    """Each unrun-contribution sentence read off the import path, importing nothing.

    ``detect_all_topologies`` stamps these on the proposals it returns, and a
    refresh returning none leaves the pane this function to read.
    """
    absent_package = missing_cointegration_package()
    if not absent_package:
        return []
    return [
        UNAVAILABLE_FORMAT.format(
            detector=MEAN_REVERSION_DETECTOR_NAME, package=absent_package
        )
    ]
```

Each new bot a proposal names takes its suggested Target Balance from the asset target defaults, a file that ships with the program. The sector cluster reads each asset's sector from the shipped sector map.

Code: `src/trading/topology_proposals.py, in suggested_target_usd`; `src/trading/topology_proposals.py, in load_sector_map`

The pane reads the detectors again every ten minutes. Both builds start that timer through one function, and the function reads the one interval. The footer over the zone says so: "Auto-refresh: every 10 min".

Code: `src/gui/main_tabs/market_inspector_topologies_surface.py, in start_auto_refresh`; `src/gui/main_tabs/market_inspector_topologies_surface.py, in AUTO_REFRESH_MS`; `src/gui/main_tabs/market_inspector_topologies_surface.py, in FOOTER_TEXT`

```python
def start_auto_refresh(timer: Any, refresh: Callable[[], Any]) -> Any:
    """Point ``timer`` at ``refresh`` every ``AUTO_REFRESH_MS``, start it, and return it."""
    timer.setInterval(AUTO_REFRESH_MS)
    timer.setSingleShot(TIMER_SINGLE_SHOT)
    timer.timeout.connect(refresh)
    timer.start()
    return timer
```

The pane also reads them after each Refresh scan that ends with no error, and at each press of its own Refresh button. In the React build, the timer's read and the read after a scan each redraw the page at once.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._fetch_and_analyze`; `src/gui/react_market_inspector_tab.py, in TopologiesPaneHost.refresh`

```python
    def refresh(self) -> None:
        """Ask the detector again, then redraw the page."""
        self.model.refresh()
        self.redraw()
```

A read that raises an error writes a warning to the log, and the scan's own result stands.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._refresh_proposals`

```python
        def _refresh_proposals(self) -> None:
            """Ask the proposals pane to read the detector again.

            Called once a scan has written its closes, which is the moment
            the detector's own inputs change.
            """
            pane = getattr(self, "_topologies_pane", None)
            if pane is None or not hasattr(pane, "refresh"):
                return
            try:
                pane.refresh()
            except Exception as exc:  # noqa: BLE001 - detector surface
                logger.warning("topology proposals refresh after scan failed: %s", exc)
```

An empty pane shows one of three sentences, by the state of the scan.

Code: `src/gui/main_tabs/market_inspector_topologies_surface.py, in empty_proposals_text`

```python
def empty_proposals_text(scan_state: Any) -> str:
    """The sentence an empty pane carries for one Inspector scan state.

    ``SCAN_NOT_ASKED`` answers ``EMPTY_NO_SCAN_TEXT``, ``SCAN_RUNNING`` answers
    ``EMPTY_SCANNING_TEXT``, and every other state answers ``EMPTY_TEXT``.
    """
    if scan_state == SCAN_NOT_ASKED:
        return EMPTY_NO_SCAN_TEXT
    if scan_state == SCAN_RUNNING:
        return EMPTY_SCANNING_TEXT
    return EMPTY_TEXT
```

Before any scan, it reads "No proposals yet. The detector reads the closes the scanner writes, so press Refresh on the left half first." While a scan runs, it reads "A scan is running. Proposals are built from what it finds." After a scan, it reads "No proposals right now.  Try Refresh, or wait for market state to shift."

Code: `src/gui/main_tabs/market_inspector_topologies_surface.py, in EMPTY_NO_SCAN_TEXT`; `src/gui/main_tabs/market_inspector_topologies_surface.py, in EMPTY_SCANNING_TEXT`; `src/gui/main_tabs/market_inspector_topologies_surface.py, in EMPTY_TEXT`

The pane's button reads Refresh. Its tooltip reads "Rerun topology detectors on current market state."

Code: `src/gui/main_tabs/market_inspector_topologies_surface.py, in REFRESH_TEXT`

```python
REFRESH_TEXT = "Refresh"
REFRESH_TOOLTIP = "Rerun topology detectors on current market state."
#: The Refresh button's own width. The header's two lines take an equal share
#: of what is left of the row, so neither is sized by its own text.
REFRESH_WIDTH_PX = REFRESH_BUTTON_WIDTH_PX
#: Both header lines wrap at a word rather than run past the zone's edge.
HEADER_WORD_WRAP = True
```

Refresh, the footer line and the count sit at the start of the pane's stepper row. The two arrows and the position keep the row's right end.

Code: `src/gui/main_tabs/market_inspector_topologies_surface.py, in TOP_ROW_LEAD`; `src/gui/market_inspector_topologies.py, in MarketInspectorTopologies`; `src/gui/web/market_inspector_topologies.js, in paneLead`

```python
TOP_ROW_LEAD = (
    (REFRESH_PART, REFRESH_BUTTON_WIDTH_PX, False),
    (FOOTER_PART, 0, True),
    (STATUS_PART, 0, True),
)
```

## Dismissal

Dismiss hides a proposal for one day. Both builds first ask "Suppress this proposal for 24 h?" with Yes and No, and No is the default. A No keeps the proposal. Both builds ask through one function, and in the React build it asks about the proposal on show.

Code: `src/gui/main_tabs/market_inspector_topologies_surface.py, in dismiss_confirmed`; `src/gui/market_inspector_topologies.py, in MarketInspectorTopologies._on_dismiss`; `src/gui/react_market_inspector_tab.py, in TopologiesPaneHost.act`

```python
CONFIRM_TITLE = "Dismiss proposal"
CONFIRM_TEXT_FORMAT = "Suppress this proposal for 24 h?\n\nId: {proposal_id}"
CONFIRM_BUTTONS = ("Yes", "No")
CONFIRM_DEFAULT_BUTTON = "No"
CONFIRM_YES = "Yes"
```

The pane saves each hidden proposal with the second its day ends, in the operator's settings under `topology_dismissed_proposals`. A hidden proposal stays hidden after a restart.

Code: `src/gui/market_inspector_topologies.py, in MarketInspectorTopologies._persist_dismissed`; `src/core/settings.py, in AppSettings`

```python
        def _persist_dismissed(self) -> None:
            """Write ``_dismissed`` to the store, recording a refusal."""
            if self._dismiss_store is None:
                return
            try:
                self._dismiss_store.set(DISMISS_SETTINGS_KEY, dict(self._dismissed))
            except Exception as exc:  # _save_error carries it to the status line
                self._save_error = str(exc)
                logger.warning(
                    "topology dismissal could not be persisted (%s); it "
                    "will not survive restart",
                    exc,
                )
            else:
                self._save_error = ""
```

When the settings refuse the save, the proposal stays hidden only until the program closes. The line beside Refresh then reads "Dismissal NOT saved:" with the cause, in place of the count, until a later save lands. The pane stays up either way.

Code: `src/gui/main_tabs/market_inspector_topologies_surface.py, in STATUS_SAVE_FAILED_FORMAT`; `src/gui/market_inspector_topologies.py, in MarketInspectorTopologies._status_line`

```python
STATUS_SAVE_FAILED_FORMAT = (
    "Dismissal NOT saved: {error_text} — this card returns on the next launch."
)
```

The tab builder hands the pane the operator's settings, and the pane never looks the settings up itself. At load, the pane drops each saved entry whose day has ended and saves the rest back. One day stays one day across a restart, and the saved list does not grow without end.

Code: `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._build_market_inspector_tab`; `src/gui/market_inspector_topologies.py, in MarketInspectorTopologies.set_dismiss_store`

## Adopt

The Adopt button sits in the preview. A press hands the proposal to the main window, marked with the exchange the Refresh scan on show read. The Bot Wizard then opens on that exchange for each new bot.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._adopt_proposal`; `src/gui/main_window.py, in MainWindow._adopt_topology_proposal`

Before it makes anything, the main window shows one box. The box names the proposal, the new bots with their combined Target Balance, and the wires to draw. It lists each proposed wire that already exists and the rate it would change, and says the old rates go to a snapshot file first. The main window makes nothing until the operator presses OK.

Code: `src/gui/main_window.py, in MainWindow._adopt_topology_proposal`; `src/gui/main_window.py, in MainWindow._topology_wire_collisions`

```python
        def _adopt_topology_proposal(self, proposal: dict) -> None:
            """Confirm, open the wizard for each new bot, then emit `wire.created`."""
```

A proposal that names no exchange makes no bot, and one line in the Trading Gate Activity pane says why. A proposal whose exchange no configured exchange of that class serves opens no wizard. The pane names the exchange, and the adopt stops with no wire drawn.

Code: `src/gui/main_window.py, in MainWindow._adopt_topology_proposal`; `src/gui/main_window.py, in UNOFFERED_VENUE_LOG_FORMAT`

```python
            if new_bots and not venue:
                self._status_log.log(
                    "Topology adopt refused: the proposal names no venue its "
                    "markets were read from, so no bot is made.",
                    "warning",
                )
                return
```

The adopt stops when the operator cancels a wizard, or when a wizard makes a bot on another market. The pane then names the bots already made, which stay in place with no wire. When making a bot raises an error, the adopt stops with no wire drawn, and its line names no bot.

Code: `src/gui/main_window.py, in MainWindow._report_adopt_orphans`; `src/gui/main_window.py, in MainWindow._adopt_topology_proposal`

```python
        def _report_adopt_orphans(self, created_ids: list) -> None:
            """Log the bot ids an aborted adopt created and left unwired."""
            if not created_ids:
                return
            self._status_log.log(
                f"Topology adopt: {len(created_ids)} bot(s) were already "
                f"created before the abort and remain: "
                f"{', '.join(str(b)[:8] for b in created_ids)}. "
                f"They are not wired. Remove them from the Bot Swarm tab "
                f"if they are not wanted.",
                "warning",
            )
```

Adopt is the only control on this screen that makes a live bot or a live wire. Push to Sim and Push to Paper make simulated and paper bots.

Code: `src/gui/main_window.py, in MainWindow._adopt_topology_proposal`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab.push_to_paper`

While the saved fleet is sealed, Adopt makes none of that. The main window checks the seal first. The press puts one box over the window and one line in the Trading Gate Activity pane, saying to unlock the fleet first. No confirm box, wizard, wire or snapshot file follows. The words are on [the Console page](console.md).

Code: `src/gui/main_window.py, in MainWindow._refuse_while_sealed`

```python
            if self._refuse_while_sealed():
                return
```

## Push to the Simulator, the Paper Trader and Live

Both candidate zones carry a Push to Sim button. An open Opposing Trades entry draws it under the pair's headline, and the topology preview draws it beside Adopt. One press sends the candidate's bots to the Simulator. The Simulator holds them under its Back Test mode and stays in that mode.

Code: `src/gui/main_tabs/market_inspector_surface.py, in push_to_sim_actions`; `src/gui/main_tabs/market_inspector_surface.py, in PUSH_TO_SIM_TOOLTIP`

```python
def push_to_sim_actions() -> list:
    """Push to Sim, the one button an open candidate entry draws."""
    return [
        action_row(
            PUSH_TO_SIM_PART,
            PUSH_TO_SIM_LABEL,
            PUSH_TO_SIM_TOOLTIP,
            PUSH_TO_SIM_WIDTH_PX,
        )
    ]
```

A topology names two or more bots and the wires between them. An opposing pair names two markets and no wire. Both become the same payload: one row per market with a dollar target, and the wires. The Simulator turns each row into a held bot on the exchange its Stone Tablet records.

Code: `src/gui/main_tabs/market_inspector_topologies_surface.py, in proposal_push_candidates`; `src/gui/main_tabs/market_inspector_surface.py, in pair_push_candidates`

```python
def proposal_push_candidates(proposal: Any) -> dict:
    """One proposal as ``{"bots", "wires"}``, the payload a push takes.

    Each bot is a ``{"symbol", "target_usd"}`` row and each wire is a
    ``{"source_asset", "target_asset", "pct"}`` row, so the routing the
    proposal describes travels with the bots it names.
    """
```

A candidate carries the exchange the Refresh scan on show read its markets from. The Inspector marks it on the candidate at the press.

Code: `src/gui/main_tabs/market_inspector_surface.py, in stamped_candidate`

```python
def stamped_candidate(candidate: Any, meta: Any) -> dict:
    """``candidate`` carrying the venue the scan report ``meta`` names under
    ``ata_spm.CANDIDATE_VENUE_KEY``, empty where it names none."""
    held = dict(candidate or {})
    held[ata_spm.CANDIDATE_VENUE_KEY] = str((meta or {}).get("venue") or "")
    return held
```

The push walks tapes recorded on that exchange alone. It refuses the whole candidate when the candidate names no exchange. It also refuses it when no Stone Tablet on that exchange names one of its markets. The Trading Gate Activity pane names the cause, the Simulator holds nothing, and the run mode stays.

Code: `src/gui/simulator/sim_trading_tab_surface.py, in push_configs`; `src/gui/simulator/sim_trading_tab_surface.py, in push_refused_line`

```python
PUSH_NO_VENUE_TEXT = (
    "Push to Sim refused: the candidate names no venue its markets were read "
    "from, so no tape is chosen. The run mode is unchanged."
)
PUSH_NO_TABLET_FORMAT = (
    "Push to Sim refused: no Stone Tablet on {venue} names {assets}, so Back "
    "Test has no tape to walk. The run mode is unchanged."
)
```

A push is also refused when the Sim tab did not build, and when a run is in flight. Each refusal writes its own line.

Code: `src/gui/main_window.py, in MainWindow._push_candidate_to_sim`; `src/gui/simulator/sim_trading_tab_surface.py, in PUSH_IN_FLIGHT_TEXT`

```python
PUSH_NO_SIM_TAB_TEXT = (
    "Push to Sim refused: the Sim tab did not build. The run mode is unchanged."
)
PUSH_IN_FLIGHT_TEXT = (
    "Push to Sim refused: a run is in flight, so the run mode did not move to "
    "Back Test. Nothing was pushed."
)
```

The push checks each wire as well. A wire's two ends name markets, and the push makes one simulated bot per market. A wire with an end on a market the push did not make has no bot to reach. A wire with both ends on one market has one bot to reach. The distance handoff builds that kind, because its two live bots trade one market and the push makes one simulated bot for both.

Code: `src/gui/simulator/sim_trading_tab_surface.py, in undeliverable_wires`

The push also refuses a wire that names no end. It refuses a wire whose rate is not a number, is 0 or less, or is above 100. Any one of these refuses the whole push, and the line names each wire and why.

Code: `src/gui/simulator/sim_trading_tab_surface.py, in undeliverable_wires`; `src/gui/simulator/sim_trading_tab_surface.py, in push_wire_refused_line`

```python
PUSH_WIRE_UNNAMED_TEXT = "a wire naming no source or no target"
PUSH_WIRE_UNHELD_FORMAT = "{source} to {target}: nothing was pushed for {asset}"
PUSH_WIRE_SELF_FORMAT = (
    "{source} to {target}: both ends are the one bot pushed for {source}"
)
PUSH_WIRE_TWICE_FORMAT = (
    "{source} to {target} is named twice, and one pair holds one rate"
)
PUSH_WIRE_RATE_FORMAT = "{source} to {target}: {pct} is not a rate in (0, 100]"
```

One rule checks each row's dollar target, and Push to Paper reads the same rule. The rule refuses a figure that is endless, not a number, a true or false flag, below zero, or text with no number in it. The line names every market refused, the Simulator holds nothing, and the run mode stays.

Code: `src/trading/container/config.py, in pushed_target_usd`; `src/gui/simulator/sim_trading_tab_surface.py, in push_target_refused_line`

```python
PUSH_TARGET_FORMAT = "{asset}: {target} is not a Target Balance a bot can trade"
PUSH_TARGET_REFUSED_FORMAT = (
    "Push to Sim refused: {count} market(s) name no usable Target Balance: "
    "{reasons}. Nothing was pushed and the run mode is unchanged."
)
```

A row with no figure, or with zero, takes the Target Balance a new bot's settings start with. The Bot Wizard's own Target Balance box opens at the same figure, from its own copy of it.

Code: `src/trading/container/config.py, in PUSHED_TARGET_DEFAULT`; `src/gui/main_tabs/bot_wizard_surface.py, in NUMBER_FIELDS`

```python
PUSHED_TARGET_DEFAULT: float = float(
    next(one.default for one in fields(BotConfig) if one.name == "target_balance")
)
```

The push refuses a repeated name too. One pair of bots holds one rate, so a topology that names the same two ends twice refuses the whole push. A candidate that names the same market twice holds one bot for it.

Code: `src/gui/simulator/sim_trading_tab_surface.py, in undeliverable_wires`; `src/gui/simulator/sim_trading_tab_surface.py, in push_configs`

A pushed bot is a simulated record in the Simulator's own fleet. It is never a live bot and never an order. A pushed wire goes on the Simulator's own wire manager, never on the live one. The live engine sees none of it. The press leaves one outcome line in the Live tab's Trading Gate Activity pane and in the system log.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.push_to_back_test`; `src/simulator/fleet_source.py, in FleetSource.wire_manager`; `src/gui/market_inspector.py, in MarketInspectorTab._send_to_sim`

Live takes no push. [The promotion pipeline page](promotion-pipeline.md) names the steps a candidate moves through.

Code: `src/gui/main_tabs/market_inspector_surface.py, in candidate_push_actions`

### Push to Paper

Both candidate zones carry a Push to Paper button beside Push to Sim. One press hands the same payload, with its exchange, to the Paper Trader. The Paper Trader makes one idle paper scrumming bot for each market the candidate names, on that exchange. [The Paper Trader page](paper-trader.md) says how its wires travel and what each refusal says.

Code: `src/gui/main_tabs/market_inspector_surface.py, in candidate_push_actions`; `src/paper/fleet_source.py, in PaperFleetSource.push_candidate`

```python
def candidate_push_actions() -> list:
    """Both destination buttons an open candidate entry draws, Push to Sim then
    Push to Paper."""
    return [*push_to_sim_actions(), *push_to_paper_actions()]
```

## ATA-SMP

ATA-SMP finds markets that are turning, keeps the calls the live gates would trade, and writes each call as a post for ten social venues. Eight phases do that work. They run outside the screen, and the screen only draws what they produce.

Code: `src/trading/ata_spm.py, in run`; `src/trading/ata_spm_push.py, in PushBoard`

The table names the eight phases and what each one produces.

Code: `src/trading/ata_spm.py, in AtaSpmRun`; `src/trading/ata_spm_push.py, in PushBoard.phase_report`

| Phase | What it produces | Code |
| ----- | ---------------- | ---- |
| 1 Evaluate | One scan per sector or market, over the ticked timeframes | `src/trading/ata_spm.py, in evaluate` |
| 2 Identify | Every vote of a named sector's scan, strongest first | `src/trading/ata_spm.py, in identify` |
| 3 Pull | The gate verdict, and for a call the gates would trade, the chart, its bands and one message per confirming voter | `src/trading/ata_spm.py, in pull` |
| 4 Format | One post per push target | `src/trading/ata_spm_push.py, in format_post` |
| 5 Distribute | One delivery record per post | `src/trading/ata_spm_push.py, in distribute` |
| 6 Ready to Send | The bucket the operator approves posts from | `src/trading/ata_spm_push.py, in ReadyToSend` |
| 7 Follow-Up | What the market did after each call that reached the bucket | `src/trading/ata_spm_push.py, in FollowUpWatch` |
| 8 Timeframes | Every timeframe the asset voted on, and whether they agree | `src/trading/ata_spm.py, in agreement_for` |

A finished run leaves one line on the zone. The line names the last phase reached, the sectors and single markets scanned, the calls, the charts drawn and the votes the gates refused.

Code: `src/trading/ata_spm.py, in AtaSpmRun.phase`; `src/trading/ata_spm.py, in PHASE_RUN_FORMAT`

```python
PHASE_RUN_FORMAT = (
    "{phase}: {sectors} sector(s), {calls} call(s), {pulls} chart(s), "
    "{refused} refused by the gates"
)
PHASE_MARKET_FORMAT = (
    "{phase}: {markets} market(s), {calls} call(s), {pulls} chart(s), "
    "{refused} refused by the gates"
)
PHASE_BOTH_FORMAT = (
    "{phase}: {sectors} sector(s), {markets} market(s), {calls} call(s), "
    "{pulls} chart(s), {refused} refused by the gates"
)
```

Phase eight checks whether the other timeframes agree with a call. It reads every vote the same asset cast in its scan, and the direction of each. It lists the timeframes that voted the other way. A neutral vote neither agrees nor disagrees.

Code: `src/trading/ata_spm.py, in agreement_for`; `src/trading/ata_spm.py, in TimeframeAgreement.verdict`

```python
AGREEMENT_AGREED_TEXT = "Every timeframe agrees."
AGREEMENT_SINGLE_TEXT = "Only one timeframe voted."
AGREEMENT_CONTRADICTED_FORMAT = "Contradicted on {labels}."
```

Phase eight also limits the scan of a sector the field names. That scan reads only as many timeframes as fit in one candle of its class's shortest timeframe. The count comes from the time each round has taken so far. The rest are kept as deferred and named on the zone. A scan of one market, a class by volume and Scan All read every timeframe they hold.

Code: `src/trading/ata_spm.py, in evaluate`; `src/trading/ata_spm.py, in timeframes_supported`

```python
        for at, timeframe in enumerate(served):
            if len(scan.timeframes) >= timeframes_supported(
                cost.per_round_s, sector.asset_class
            ):
                scan.deferred = tuple(served[at:])
                break
```

### The gate chain over scanned prices

One judgement decides whether a market gets a chart and a post, and that judgement is the live trade gate chain. If the chain says Acervator would take the trade, the chart is drawn and the post joins the approval bucket. If it does not, no chart is drawn and nothing reaches the bucket.

Code: `src/trading/ata_gate_scan.py, in GateScan.would_fire`; `src/trading/ata_spm.py, in pull`

The scan runs both chains the bots build, unchanged. Each chain gets its own set of inputs, filled from one market's candles and its vote. The scrum chain reads the market as if the bot held a surplus, and the fold chain as if it held a shortfall. The bots' own trading is untouched; the scan is one more reader of the same two chains.

Code: `src/trading/ata_gate_scan.py, in scan_gates`; `src/trading/ata_gate_scan.py, in build_context`

```python
    for side, chain in (
        (SIDE_SCRUM, build_scrumming_scrum_chain()),
        (SIDE_FOLD, build_scrumming_fold_chain()),
    ):
        context = build_context(
            symbol, timeframe, held, summary, band, rows, settings_held, side
        )
        readings.extend(read_chain(chain, context))
```

The two chains hold 30 gates, 16 on the scrum side and 14 on the fold side. 25 of them decide from price and settings alone. The other five need a held position, and a scan holds none and never makes one up. Three of the five do not run, and each says so by name. The other two give a distance instead of a verdict.

Code: `src/trading/gate_chain.py, in build_scrumming_scrum_chain`; `src/trading/gate_chain.py, in build_scrumming_fold_chain`; `src/trading/ata_gate_scan.py, in POSITION_BOUND_GATES`

```python
#: The three gates a scan stands down; no hypothetical stands in for a
#: holding without inventing one.
NOT_APPLICABLE_GATES = (
    "delta_positive",
    "interval",
    "smart_ceiling",
)

#: The two gates a scan runs against an entry at the scanned price and
#: publishes as a distance.
HYPOTHETICAL_GATES = ("hysteresis_scrum", "hysteresis_fold")

POSITION_BOUND_GATES = NOT_APPLICABLE_GATES + HYPOTHETICAL_GATES
```

The three gates that do not run appear in the gate list by name, marked as not run, each with its reason. A post never suggests a gate passed when no gate ran.

Code: `src/trading/ata_gate_scan.py, in NOT_APPLICABLE_REASONS`; `src/trading/ata_gate_scan.py, in read_chain`

```python
NOT_APPLICABLE_REASONS = {
    "delta_positive": "a scan holds nothing, and no surplus exists to test",
    "interval": "the same surplus, and a scan holds none of it",
    "smart_ceiling": "a scan holds nothing, and any ceiling test passes",
}
```

The two hysteresis gates read an entry at the scanned price. Each gives the price a reversal would have to reach, and no verdict. At the moment of the scan the entry price is the market price, so both gates would refuse. The distance is the reading, and the refusal does not count toward the verdict.

Code: `src/trading/ata_gate_scan.py, in hypothetical_reading`; `src/trading/ata_gate_scan.py, in GateScan.side_fires`

```python
HYPOTHETICAL_FORMAT = (
    "entry at ${price:.8f} would need ${required:.8f}, "
    "{distance:.2f}% away; no gate ran"
)
```

That distance is the Opposing Trade Distance. It is the scrumming interval percentage plus the trading fee percentage, held between 0 and 50. It never drops under two fees: when the interval is smaller than the fee, the distance is two fees. A bot also adds a band extension. A scan calls the same function a bot calls.

Code: `src/trading/otd_math.py, in minimum_opposing_trade_distance_pct`

```python
    interval, fee, extension = terms
    if interval + extension < fee:
        return clamped_otd_pct(ROUND_TRIP_FEES * fee)
    return clamped_otd_pct(interval + fee + extension)
```

A scan holds no fills and no band. No exchange fee raises the fee it reads, and no band extension joins the sum. The interval and the fee come from the settings a new bot starts with, because a scan reads no bot.

Code: `src/trading/ata_gate_scan.py, in scan_settings`; `src/trading/ata_gate_scan.py, in hypothetical_reading`

```python
def scan_settings(symbol: Any) -> BotConfig:
    """The ``BotConfig`` one scanned market is gated with.

    ``SCAN_EXCHANGE`` names the scan, and every threshold is the
    ``BotConfig`` default.
    """
```

Landing Strip is the second reading. The band detector checks whether price has sat against a Bollinger band for a run of candles, and on which side. An upper strip points to a sell reversal and a lower strip to a buy reversal. The gate list shows the side next to the distance.

Code: `src/gui/main_tabs/market_inspector_surface.py, in GATE_DISTANCE_FORMAT`; `src/trading/ata_spm.py, in proximity_of`

```python
GATE_DISTANCE_FORMAT = "opposing trade distance {pct:.2f}% · landing strip {strip}"
```

The band zone, the ramp and the timing in the zone come from the bot's own functions, at the settings a new bot starts with. BB Tolerance is the one test of being at the band. A scan holds no position, so it reads no cartridge and no phantom lock, and the midline gates pass.

Code: `src/trading/ata_gate_scan.py, in side_zone`; `src/trading/ata_gate_scan.py, in build_context`

```python
    return zone, zone_ramp_mode(zone.upper or zone.lower, bool(cartridge_reached))
```

The scan's two TA confidence floors come from the functions a bot's floors come from, with the same position boosts. They take no hunger, because a scan holds no position. Each chain's TA gate reads its own side's floor. No band reaches the vote, so a strip does not pick a side of the scan's vote.

Code: `src/trading/vote_floor.py, in side_floors`; `src/trading/ata_gate_scan.py, in build_context`

```python
    signals = getattr(summary, "signals", None) or []
    floors = vote_floor.side_floors(
        signals, vote_floor.side_boosts(signals, bb_pos, candles)
    )
```

A chart with fewer than 30 candles gets no gate scan at all. The gate list then says so, so an empty scan never reads as a clean one.

Code: `src/trading/ata_gate_scan.py, in scan_gates`; `src/trading/ta_engine.py, in MIN_CANDLES_FOR_TA`; `src/gui/main_tabs/market_inspector_surface.py, in NO_GATE_TEXT`

```python
GATE_COUNT_FORMAT = (
    "{ran} of {total} gate(s) ran · {latched} latched · {blocked} blocked "
    "· {stood_down} did not run"
)
GATE_DISTANCE_FORMAT = "opposing trade distance {pct:.2f}% · landing strip {strip}"
NO_GATE_TEXT = "No gate ran. The chart carried too few candles."
```

A refused market stays on the record. The run keeps its gate list, so a reader sees that the market was judged, which gates blocked it and why.

Code: `src/trading/ata_spm.py, in run`; `src/trading/ata_spm.py, in AtaSpmRun`

```python
        if held.gates.would_fire:
            found.calls.append(vote)
            found.pulls.append(held)
        else:
            found.refused.append(held.gates)
```

### What a scan shows of your circuit breakers

The scan reads the soft trip, the hard trip and the soft cooldown through the same function the trading engine reads them with. It adds a last row for the hard breaker to the gate list. That row belongs to neither chain, so no chain verdict reads it.

Code: `src/trading/ata_gate_scan.py, in hard_breaker_row`; `src/trading/ata_gate_scan.py, in breaker_reading`

```python
HARD_BREAKER_GATE = "circuit_breaker_hard"
HARD_BREAKER_FORMAT = (
    "single-candle move {move:.2f}% against your hard {hard:.2f}% "
    "and soft {soft:.2f}% (cooldown {cooldown} candles, soft side {side})"
)
```

A scan from this tab gates with the settings a new bot starts with. So it reads a soft trip of 25%, a hard trip of 35% and a cooldown of 3 candles. A caller that hands the scan a bot's own settings gets that bot's figures.

Code: `src/trading/container/config.py, in BotConfig`; `src/trading/ata_gate_scan.py, in scan_gates`

```python
    # Trip % is (high - low) / open x 100; the soft trip re-opens after the cooldown.
    circuit_breaker_soft_pct: float = 25.0
    circuit_breaker_hard_pct: float = 35.0
    circuit_breaker_cooldown_candles: int = 3
```

### The voting panel a called asset carries

ATA-SMP draws its own Indicator Voting Panel inside an open entry. It is a copy of the live panel. It shows only the timeframes ATA-SMP read for that asset. No live bot's market reaches it, and it reaches no live bot.

Code: `src/gui/main_tabs/market_inspector_surface.py, in voting_panel`; `src/gui/main_tabs/market_inspector_surface.py, in panel_grid`

```python
def voting_panel(pull: Any) -> Optional[dict]:
    """The Indicator Voting Panel one scanned asset carries, as its rows.

    The rows are the timeframes ATA-SMP read for this asset alone, and
    every cell is drawn from ``indicator_panel_surface``.
    """
```

### The settings page

The Settings button swaps the three zones for one page of buttons, called Level 1. The page takes the whole left column. A press on a venue button opens that venue's sign-in page, called Level 1A.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._on_settings_pressed`; `src/gui/main_tabs/market_inspector_surface.py, in LEVEL_ONE`

```python
#: The two pages the ATA-SPM zone shows in place of its stepper. Level 1 is
#: the accounts, categories and settings; Level 1A is one venue's sign-in.
LEVEL_ONE = "level-1"
LEVEL_ONE_A = "level-1a"

SM_ACCOUNTS_TITLE = "SM Accounts"
ASSET_CATEGORY_TITLE = "Asset Category"
ATA_SETTINGS_TITLE = "Settings"
```

Level 1 holds three groups and a Back button. SM Accounts holds one button per push target. Asset Category holds one button per asset class. Each shows as pressed while its Sector is lit, and a press lights or darkens that Sector, as its Sector button does. Settings holds the six values the phases read. Back returns to the three zones.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._build_accounts_page`; `src/gui/main_tabs/market_inspector_surface.py, in category_rows`

The table lists the six settings.

Code: `src/gui/main_tabs/market_inspector_surface.py, in SETTING_ROWS`; `src/trading/ata_spm_push.py, in AtaSpmSettings`

| Setting | What it does | Starts at | Code |
| ------- | ------------ | --------- | ---- |
| Max posts per hour | The most posts the API route sends in one hour | 0, which is unset, so the API route sends nothing | `src/trading/ata_spm_push.py, in SendRate.allows` |
| Max supporting indicators | How many indicator lines a post carries, and how many overlays its chart draws | 0, which draws every confirming voter | `src/trading/ata_spm_push.py, in _message_lines` |
| Confirmation share % | How far price must move toward the Bollinger midline to confirm a call | 0, so no call confirms and each read stays open | `src/trading/ata_spm_push.py, in confirmation_target` |
| Standardised message text | The wording of each indicator message | the standard wording | `src/trading/ata_spm.py, in indicator_message` |
| Hits per scan | The hits an empty-field Scan Now stops at | 3 | `src/trading/ata_spm.py, in hits_target` |
| Confirmation read candles | The closed candles each read after the first waits | 3 | `src/trading/ata_spm_push.py, in read_candles` |

Both builds draw the settings rows from one list.

Code: `src/gui/main_tabs/market_inspector_surface.py, in SETTING_ROWS`; `src/gui/main_tabs/market_inspector_surface.py, in setting_rows`

```python
#: Every ATA-SPM setting a phase reads, with the wording its row carries.
SETTING_MAX_POSTS = "max_posts_per_hour"
SETTING_MAX_INDICATORS = "max_supporting_indicators"
SETTING_CONFIRMATION_SHARE = "confirmation_share_pct"
SETTING_CONFIRMATION_CANDLES = "confirmation_candles"
SETTING_MESSAGE_FORMAT = "message_format"
SETTING_HITS_PER_SCAN = "hits_per_scan"
SETTING_ROWS = (
    (SETTING_MAX_POSTS, "Max posts per hour"),
    (SETTING_MAX_INDICATORS, "Max supporting indicators"),
    (SETTING_CONFIRMATION_SHARE, "Confirmation share %"),
    (SETTING_CONFIRMATION_CANDLES, "Confirmation read candles"),
    (SETTING_MESSAGE_FORMAT, "Standardised message text"),
    (SETTING_HITS_PER_SCAN, "Hits per scan"),
)
```

A second list names the five settings that take a whole number. In those boxes, text that is not a whole number changes nothing. Hits per scan and Confirmation read candles go back to 3 when set under one. A share under zero reads as zero.

Code: `src/gui/main_tabs/market_inspector_surface.py, in COUNT_SETTINGS`; `src/trading/ata_spm_push.py, in read_candles`; `src/trading/ata_spm_push.py, in share_percent`

```python
COUNT_SETTINGS = (
    SETTING_MAX_POSTS,
    SETTING_MAX_INDICATORS,
    SETTING_CONFIRMATION_SHARE,
    SETTING_CONFIRMATION_CANDLES,
    SETTING_HITS_PER_SCAN,
)
```

The React build writes a value through the screen model, and the Qt build through its own handler. Both apply the same rule.

Code: `src/gui/main_tabs/market_inspector_surface.py, in MarketInspectorScreenModel.set_setting`; `src/gui/market_inspector.py, in MarketInspectorTab._on_setting_changed`

```python
        name = str(key)
        if name not in dict(SETTING_ROWS):
            return None
        if name in COUNT_SETTINGS:
            try:
                setattr(self.push.settings, name, int(str(value).strip() or 0))
            except ValueError:
                return getattr(self.push.settings, name)
        else:
            setattr(self.push.settings, name, str(value))
```

Three settings are kept between runs: Hits per scan, Confirmation share % and Confirmation read candles. Each change writes them to a settings file, and the page reads them back when it is built. The other three last only while the program runs.

Code: `src/trading/ata_spm_push.py, in PERSISTED_SETTINGS`; `src/trading/ata_spm_push.py, in AtaSpmSettings.save`; `src/trading/ata_spm_push.py, in settings_path`

```python
#: ``AtaSpmSettings`` writes ``PERSISTED_SETTINGS`` to this file, a sibling
#: of the fleet state under the same directory, and reads it back on build.
STATE_DIR_NAME = ".acervator"
ATA_SPM_SETTINGS_NAME = "ata_spm_settings.json"
PERSISTED_SETTINGS = (
    "hits_per_scan",
    "confirmation_share_pct",
    "confirmation_candles",
)
```

A typed message text may carry four names in braces: label, reading, direction and confidence. A text with any other name, or one that cannot be read, does not stop the scan. The standard wording is written instead, and a warning names the fault and the four allowed names.

Code: `src/trading/ata_spm.py, in indicator_message`; `src/trading/ata_spm.py, in MESSAGE_FORMAT_KEYS`

```python
#: The only names a ``message_format`` may carry in braces.
MESSAGE_FORMAT_KEYS = ("label", "reading", "direction", "confidence")
MESSAGE_FORMAT_REFUSED_LOG = (
    "ATA-SPM message format refused, %s; the standard wording is used. Keys: %s"
)
```

A venue whose credential is held, the asset class a scan uses and a ticked timeframe share one pressed look. Both builds paint it in the design system's primary colour, with its on-primary text colour.

Code: `src/gui/main_tabs/market_inspector_surface.py, in CHECKED_BUTTON_STYLE`

```python
#: The pressed look every checkable button on this screen draws: a venue whose
#: credential is held, the asset class a scan uses, and a ticked timeframe.
#: The page paints the same two tokens through its ``data-scan-state`` rule,
#: so neither side leaves the state to the platform's own default.
CHECKED_BUTTON_STYLE = (
    f"QPushButton:checked{{background:{ds.PRIMARY};color:{ds.ON_PRIMARY};"
    f"border:1px solid {ds.PRIMARY};}}"
)
```

### The push targets

Ten push targets ship. Each is one row in a list, and the phases, the screens and the folder writer read the rows. Adding a target is adding a row. Two tables keyed by name add the extra routes: the compose addresses for X and WhatsApp, and the API senders for Discord and Telegram.

Code: `src/trading/ata_spm_push.py, in PUSH_TARGETS`; `src/trading/ata_venue_folders.py, in INTENT_FORMATS`; `src/trading/ata_spm_send.py, in SEND_ROUTES`

Signal is not a target, because it offers no way for a program to post into a group. Two other platforms are not targets either, because a chart picture has no way in. One takes ideas only through its own website, and the other's upload takes video only.

Code: `src/trading/ata_spm_push.py, in PUSH_TARGETS`

The table gives each target's ceilings, how it counts text, and its picture size.

Code: `src/trading/ata_spm_push.py, in PushTarget`

| Target | Body ceiling | Title ceiling | Counted in | Image | Code |
| ------ | ------------ | ------------- | ---------- | ----- | ---- |
| X | 280 | none | Weighted characters | 1200 by 675 | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| Instagram | 2200 | none | Characters | 1080 by 1350 | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| LinkedIn | 3000 | none | Characters | 1200 by 627 | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| TikTok | 4000 | 90 | UTF-16 runes | 1080 by 1920 | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| Facebook | none published | none | Characters | 1200 by 630 | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| Threads | 500 | none | UTF-8 with emoji | 1080 by 1350 | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| Reddit | 40000 | 300 | Characters | 1200 by 628 | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| Discord | 2000 | none | Characters | 1200 by 675 | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| Telegram | 1024 | none | Characters | 1280 by 720 | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| WhatsApp | 65536 | none | Characters | 1200 by 675 | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |

The numbers come from each platform's own documentation. Where a platform publishes no number, the row says so, and phase four applies no ceiling. TikTok's title stays empty, because the header alone is longer than 90.

Code: `src/trading/ata_spm_push.py, in NO_LIMIT_PUBLISHED`; `src/trading/ata_spm_push.py, in FormattedPost.title`

```python
#: A target whose platform publishes no text ceiling. No number is guessed.
NO_LIMIT_PUBLISHED = 0
```

One row holds everything about a target. The X row shows the shape: its picture size, the sections it carries, its ceiling, how it counts and its own header.

Code: `src/trading/ata_spm_push.py, in PUSH_TARGETS`; `src/trading/ata_spm_push.py, in target_header`

```python
    PushTarget(
        TARGET_X,
        image_width_px=1200,
        image_height_px=675,
        sections=(SECTION_CALL, SECTION_INDICATORS),
        body_limit=280,
        count_unit=COUNT_WEIGHTED,
        header=X_HEADER,
```

### The post text

One routine writes every piece of post text. It puts the header on top, the evidence under it and the organisation address at the bottom. No caller supplies the address, and none can remove it. The body, the caption, the thread starter and the title all carry it, on every target.

Code: `src/trading/ata_spm_push.py, in compose`; `src/trading/ata_spm_push.py, in FormattedPost.artefacts`

```python
def compose(lines: Any, header: Any = FIXED_HEADER) -> str:
    """``header`` over ``lines`` over ``ORGANIZATION_URL``.

    ``fit_to_target`` drops ``lines`` to reach a ceiling and reaches neither
    ``header`` nor ``ORGANIZATION_URL``.
    """
    return POST_LINE_SEPARATOR.join((str(header),) + tuple(lines) + (ORGANIZATION_URL,))
```

The header is a field on the venue's row. Every row takes the fixed header unless it names its own. Nine rows take it, and the X row names a short one.

Code: `src/trading/ata_spm_push.py, in target_header`; `src/trading/ata_spm_push.py, in X_HEADER`

```python
#: The header a ``PushTarget`` row carries unless the row names its own.
FIXED_HEADER = (
    "This is not investment advice. It is a demonstration of Ekthelius's "
    "proprietary TA engine housed in the Acervator governance execution "
    "platform."
)

#: The header ``TARGET_X``'s row carries in place of ``FIXED_HEADER``.
X_HEADER = "Not investment advice. Acervator TA engine demonstration."

#: Ships under the lines on every artefact ``compose`` writes. ``fit_to_target``
#: drops evidence lines to reach a ceiling and never this.
ORGANIZATION_URL = "https://github.com/Acervator-LLC"
```

The fixed header is 144 characters of plain text, so every counting unit measures it at 144. The short header measures 57 on X. It keeps three facts: it is not investment advice, it is Acervator, and it is a TA engine demonstration. The operator may change the words; the three facts stay. X counts every web address as 23. So on X, the short header, the address and two line breaks take 82 of the 280 before the call line.

Code: `src/trading/ata_spm_push.py, in weighted_length`; `src/trading/ata_spm_push.py, in measure_text`

```python
#: X wraps every URL with t.co and counts 23 whatever the real length.
X_URL_COST = 23
```

Phase four keeps each body under its target's ceiling. It keeps the first call line, the header and the address. It drops the indicator lines first, longest first, then the other evidence lines. A line drops whole, so no price or band value is cut in half. A last line says how many lines were left out.

Code: `src/trading/ata_spm_push.py, in fit_to_target`; `src/trading/ata_spm_push.py, in post_groups`; `src/trading/ata_spm_push.py, in ABBREVIATED_FORMAT`

```python
def post_groups(written: Any) -> list:
    """Each ``(section, line)`` pair of a phase four post as a ``ranked_lines`` group.

    The first ``SECTION_CALL`` line takes ``KEEP_LINE`` and ``SECTION_INDICATORS``
    takes ``DROP_FIRST``.
    """
    grouped: list = []
    call_kept = False
    for name, line in written:
        if name == SECTION_CALL and not call_kept:
            call_kept = True
            grouped.append((KEEP_LINE, line))
            continue
        grouped.append((DROP_FIRST if name == SECTION_INDICATORS else DROP_LAST, line))
    return grouped
```

In the venue folder's text file, a target that holds a title puts the title first, then a blank line, then the body.

Code: `src/trading/ata_venue_folders.py, in post_text`

```python
def post_text(post: Any) -> str:
    """The text one folder carries: ``post.title`` over ``post.body`` where the target holds a title."""
    title = str(getattr(post, "title", "") or "")
    body = str(getattr(post, "body", "") or "")
    return TITLE_SEPARATOR.join((title, body)) if title else body
```

### The chart a post carries

The picture is drawn by the Charts tab's own chart, and posts use no second drawing engine. Two engines would drift apart, and only one of them is the screen the operator watches. The chart's drawing state and its paint routine sit in one object. The Charts tab puts a window around it, and a post puts a picture file around it.

Code: `src/gui/native_chart.py, in ChartPainter`; `src/gui/native_chart.py, in CandlestickChart`; `src/gui/native_chart.py, in render_chart_png`

```python
        def paint_to(self, p: QPainter, w: int, h: int) -> None:
            """Draw the whole chart onto ``p`` over a ``w`` by ``h`` area.

            The painter's device is the caller's: a widget from ``paintEvent``
            and a ``QImage`` from ``render_chart_png``.
            """
```

The paint routine sits apart from the window because of where a scan runs. Scan Now hands its work to a background thread, so the screen keeps drawing. The drawing toolkit builds no window on a background thread; trying ends the program. A picture file has no such limit, so the post picture is drawn straight onto the file and no window is made.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._on_scan_now`; `src/gui/native_chart.py, in paint_image`

```python
            self._scan_thread = threading.Thread(
                target=pressed.run,
                args=(
                    self._compute_scan,
                    settings.message_format,
                    settings.max_supporting_indicators,
                    settings.hits_per_scan,
                    at,
                ),
                name=ATA_SCAN_THREAD_NAME,
                daemon=True,
            )
```

The overlays on the picture are the voters that confirmed the call, not the overlays the Charts tab has switched on. Each overlay in the chart's list names the voter it draws. All twelve voters have an overlay. The header names any voter the picture did not draw.

Code: `src/gui/native_chart.py, in CHART_OVERLAYS`; `src/gui/native_chart.py, in render_chart_png`; `src/trading/ata_spm.py, in confirming_signals`

```python
    ChartOverlay(
        key="bb",
        label="BB",
        colour_field="chart_band",
        pane=PRICE_PANE,
        occludes=False,
        draw="_draw_bollinger",
        tooltip=INDICATOR_TOOLTIPS["bb"],
        voter="bollinger_bands",
    ),
```

Max supporting indicators sets how many are drawn. One setting limits both the indicator lines in a post and the overlays on its chart. When the limit cuts overlays, the ones first in the chart's list stay. A setting of 0 draws them all.

Code: `src/gui/native_chart.py, in overlays_for_voters`; `src/trading/ata_spm.py, in render_pull_image`

```python
@dataclass
class ChartImage:
    """One rendered chart on disk, and what the renderer could not draw.

    ``drawn`` and ``undrawn`` name voters: ``undrawn`` holds the ones no
    overlay draws and the ones ``max_overlays`` cut.
    """
```

The chart states the call with three marks, and each one is earned. A badge at the top right names the direction. A thin rule and a triangle mark the last bar, which is the bar the vote was made on. A strip under the time axis holds one row per confirming voter. Each row shows a square in the colour of that voter's line, and the sentence phase three wrote for it. A voter with no line still gets a row, in the dim colour.

Code: `src/gui/native_chart.py, in ChartPainter._draw_call`; `src/gui/native_chart.py, in ChartPainter._draw_call_bar`; `src/gui/native_chart.py, in ChartPainter._voter_colour`

```python
        def set_call(self, direction: str, readings=()) -> None:
            """Take one reversal direction and one reading line per voter.

            ``readings`` are ``(voter, text)`` pairs and ``_draw_call`` paints
            them under the time axis.
            """
```

A chart with no call draws no badge, no bar mark and no strip, and keeps its plain height. The Charts tab sets a call only while it shows a market from its ATA-SMP list, and clears it when it leaves.

Code: `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._draw_call`; `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab._leave_call`

```python
        def _leave_call(self) -> None:
            """Clear the call's badge and caption and restore the Live overlay set."""
            chart = self._panel.chart
            chart.set_call("", ())
```

Phase three gives back one record per call, and that record holds the picture file.

Code: `src/trading/ata_spm.py, in ChartPull`

```python
@dataclass
class ChartPull:
    """The chart one reversal call was made on, and its confirming messages.

    ``image`` is that chart rendered to a PNG, which the post's caption
    captions, ``venue_posts`` holds what each push target's folder took,
    ``candles`` are the ``chart_candles`` rows those images drew and
    ``overlays`` the keys ``overlays_for_voters`` gave them. A call ``gates``
    refused carries the default empty ``ChartImage``.
    """
```

A venue picture whose caller names no theme paints in the theme the window is in. Its wording at the foot takes that theme's axis text colour. A venue picture has no resize grip; only a chart in a window draws one.

Code: `src/gui/native_chart.py, in render_chart_png`; `src/gui/native_chart.py, in ChartPainter._draw_caption_strip`; `src/gui/native_chart.py, in ChartPainter.DRAWS_GRIP`

```python
        painter.set_theme(tokens if tokens is not None else theme_in_force())
```

Each venue takes its picture at the size its own page publishes for a one-picture post. Instagram and Threads take the tallest shape they accept, which gives the panes the most room.

Code: `src/trading/ata_spm_push.py, in PushTarget`

```python
    name: str
    image_width_px: int
    image_height_px: int
```

A picture tall enough for the natural layout draws the natural layout, and any spare height goes to the price pane. A shorter picture gives up room in a fixed order. First each lower pane shrinks from its readable height toward its folded height. Next the voter strip folds from one row per voter to one row of names with their squares. Last the price pane shrinks from its layout floor toward its paint floor. The strip can fold because the post text at the foot carries the voters' sentences.

Code: `src/gui/native_chart.py, in ChartPainter.paint_to`; `src/gui/native_chart.py, in ChartPainter._height_for_panes`; `src/gui/main_tabs/native_chart_surface.py, in SUB_PANE_FOLD_PX`

```python
#: A right-edge tag's height in logical pixels: the caption line height with
#: two pixels over and under.
TAG_HEIGHT_PX = 14
#: A sub-pane's label row, one tag tall, over its plot.
SUB_PANE_LABEL_PX = TAG_HEIGHT_PX
#: The tag-tall bands a sub-pane's plot holds: two over the upper ruled level,
#: the upper level, the value tag at the middle, the lower level, two under the
#: lower level. Seven is the least count whose height clears 84 px by the 30%
#: the operator asked for: 14 + 7 x 14 = 112, a rise of 33.3%.
SUB_PANE_PLOT_BANDS = 7
#: The height every sub-pane draws at on the Charts tab: the label row over
#: the plot's bands. A host shorter than the panes' height scrolls.
SUB_PANE_READABLE_PX = SUB_PANE_LABEL_PX + SUB_PANE_PLOT_BANDS * TAG_HEIGHT_PX
#: The least height a sub-pane folds to on a fixed-height venue image.
SUB_PANE_FOLD_PX = 28
SUB_PANE_PX = SUB_PANE_READABLE_PX
PRICE_PANE_PAINT_FLOOR_PX = 120
PRICE_PANE_LAYOUT_FLOOR_PX = 220
```

A lower pane's readable height is 112 pixels, a label row over seven bands of 14, and it folds to 28.

Code: `src/gui/main_tabs/native_chart_surface.py, in SUB_PANE_READABLE_PX`

A height under the least layout is refused, with a note naming the least height at that width. The venue folder still gets its text file, and that venue's picture size row in the emitter log reads not ok.

Code: `src/gui/native_chart.py, in render_chart_png`; `src/trading/ata_venue_folders.py, in write_venue_post`

```python
#: A ``render_chart_png`` height at or under this takes the natural height.
NO_IMAGE_HEIGHT = 0

#: ``render_chart_png``'s note for a height under ``_least_height_for_panes``.
IMAGE_TOO_SHORT_NOTE = (
    "{width}x{height} cannot hold the panes: {least} px is the least height "
    "at that width."
)
```

Each picture carries its wording at the foot. The root picture carries the header, the call's headline and the address. A venue picture carries that venue's whole post. Each line of wording takes 13 pixels, with 8 pixels of padding above and below, and a long line wraps. Three lines that do not wrap take 55 pixels. A chart given no wording carries none and needs no room for it.

Code: `src/trading/ata_spm.py, in post_caption`; `src/trading/ata_venue_folders.py, in write_venue_post`; `src/gui/native_chart.py, in ChartPainter._caption_strip_h`

```python
#: The pixel height one wrapped ``set_caption`` line takes under the voter
#: strip, the padding over and under the block, and its side margin.
CAPTION_ROW_H = 13
CAPTION_STRIP_PAD = 8
CAPTION_SIDE_PAD = 8

#: No ``set_caption`` text, so ``_caption_strip_h`` takes no height.
NO_CAPTION_STRIP = 0
```

Each bucket entry draws the picture scaled to the entry's width. A closed entry draws a thumbnail 120 pixels wide, and an open one a view 320 pixels wide. Each takes the height its own shape needs.

Code: `src/gui/main_tabs/market_inspector_surface.py, in THUMBNAIL_WIDTH_PX`; `src/gui/main_tabs/market_inspector_surface.py, in scaled_height`

```python
#: The chart one bucket post carries, at its thumbnail and its larger size.
THUMBNAIL_WIDTH_PX = 120
THUMBNAIL_HEIGHT_PX = 36
PREVIEW_WIDTH_PX = 320
PREVIEW_HEIGHT_PX = 160
```

An entry whose post names no file on disk draws an empty strip instead. The Qt entry turns the picture's data address into an image. The page places one image element with the same address in the same box. Both builds read one picture payload.

Code: `src/gui/main_tabs/market_inspector_surface.py, in chart_image`; `src/gui/main_tabs/market_inspector_surface.py, in post_chart`

```python
def chart_image(path: Any) -> tuple:
    """The painter's PNG one post names, as a data address with its size.

    A post naming no file, or a file that is gone, answers an empty address
    and ``NO_IMAGE_SIZE``, and the entry draws its rectangle strip instead.
    """
```

### The venue folders

The chart root holds one folder per venue, named for it. Each venue folder holds that venue's own copy of each call. The copy is the chart with the venue's post at its foot and the same post as plain text beside it. For X and WhatsApp it adds a compose address, saved as an Internet Shortcut. An environment setting can move the root.

Code: `src/trading/ata_post_paths.py, in ATA_POST_ROOT`; `src/trading/ata_post_paths.py, in venue_post_root`; `src/trading/ata_venue_folders.py, in write_venue_post`

```python
ATA_POST_ROOT_ENV = "ACERVATOR_ATA_POST_ROOT"

ATA_POST_ROOT: Path = Path.home() / ".acervator_ata_posts"
```

Phase three writes the files from the candles it already holds, in the same step that draws the root picture. No venue is asked for a candle twice. A market the live gate chains refuse writes nothing anywhere.

Code: `src/trading/ata_spm.py, in pull`; `src/trading/ata_venue_folders.py, in write_venue_posts`

```python
        held.image = render_pull_image(
            vote, candles, max_supporting_indicators, messages
        )
        held.venue_posts = write_venue_posts(
            vote, held, candles, max_supporting_indicators
        )
```

Each post names the venue folder its files sit in.

Code: `src/trading/ata_spm_push.py, in FormattedPost.folder_path`; `src/trading/ata_spm_push.py, in venue_files`

```python
    @property
    def folder_path(self) -> str:
        """The venue folder this post's files sit in, empty while none was written."""
        if not self.image_path:
            return ""
        return str(Path(self.image_path).parent)
```

The compose address carries the post's text. X's shortcut opens X's compose window with the text filled in. WhatsApp's opens the app with the text typed, and the operator picks the chat.

Code: `src/trading/ata_venue_folders.py, in intent_url`; `src/trading/ata_venue_folders.py, in INTENT_SHORTCUT_FORMAT`

```python
#: X's Web Intent opens the compose window with ``text`` filled in.
X_INTENT_FORMAT = "https://x.com/intent/post?text={text}"

#: WhatsApp's Click-to-Chat address opens the app with ``text`` typed and the
#: chat left for the operator to pick.
WHATSAPP_INTENT_FORMAT = "https://wa.me/?text={text}"

#: The compose address one target documents; a target absent here writes none.
INTENT_FORMATS = {
    ata_spm_push.TARGET_X: X_INTENT_FORMAT,
    ata_spm_push.TARGET_WHATSAPP: WHATSAPP_INTENT_FORMAT,
}

#: The Internet Shortcut form the operating system opens in the browser.
INTENT_SHORTCUT_FORMAT = "[InternetShortcut]\nURL={url}\n"
```

Each folder keeps the newest files of each market and removes the older ones. A market is one asset on one timeframe. So one asset on the hourly chart and the same asset on the daily chart are two markets, each with its own newest files.

Code: `src/trading/ata_post_paths.py, in prune_post_images`; `src/trading/ata_post_paths.py, in POST_FILE_SUFFIXES`

```python
#: The plain-text message beside a venue folder's image.
POST_TEXT_SUFFIX = ".txt"

#: The Internet Shortcut holding a venue's compose address, opened on one click.
POST_INTENT_SUFFIX = ".url"

#: The suffixes a venue folder holds, which its ``prune_post_images`` reads.
POST_FILE_SUFFIXES = (POST_IMAGE_SUFFIX, POST_TEXT_SUFFIX, POST_INTENT_SUFFIX)
```

Nothing in the program can name an older picture, so nothing loses one. Phase seven needs none either: it reads the chart again from the market, never from the folder, and the post it writes is text.

Code: `src/trading/ata_post_paths.py, in POST_IMAGES_KEPT_PER_MARKET`; `src/gui/market_inspector.py, in MarketInspectorTab._read_follow_ups`

```python
#: ``ata_spm_push.format_run`` keys its pulls by symbol and timeframe, last
#: write winning, so one image per market is every image a post can name.
POST_IMAGES_KEPT_PER_MARKET = 1
```

The trim runs on the same press that draws a picture. So a folder never holds more than one scan's pictures plus the newest picture of each market scanned before. It reads only the folder its own file sits in and goes no deeper. It leaves alone any file whose name a post picture could not have. A file the system holds open is not removed: it stays, the log counts it as refused, and the next press tries again.

Code: `src/trading/ata_post_paths.py, in prune_post_images`; `src/trading/ata_post_paths.py, in market_of`

```python
PRUNE_LOG = (
    "ATA post store: removed %d image(s), reclaimed %d byte(s), kept %d, refused %d"
)
```

The Chart Folder button first makes the root and one folder per venue, then opens the root, so every venue folder is in view. The press writes one Trading Gate Activity line naming the folder it opened. The folder goes to the operating system's own handler. No browser is driven and nothing is typed into one.

Code: `src/gui/main_tabs/market_inspector_surface.py, in open_chart_folder`; `src/gui/main_tabs/market_inspector_surface.py, in chart_folder_line`; `src/trading/ata_spm_push.py, in open_path`

```python
def open_chart_folder() -> str:
    """Ask the host to show the chart image directory, and answer its path.

    ``ata_post_paths.venue_post_roots`` creates the root and one folder per
    name in ``ata_spm_push.TARGET_NAMES`` first, so the press opens a root
    holding every venue folder before any chart is drawn.
    """
    root = ata_post_paths.get_ata_post_root()
    ata_post_paths.venue_post_roots(ata_spm_push.TARGET_NAMES)
    if not ata_spm_push.open_path(root):
        logger.warning(CHART_FOLDER_FAILED_LOG, root, HANDLER_REFUSED_TEXT)
    return str(root)
```

### Sending

Every post waits in the approval bucket, and the operator approves or declines each one. Post Selected takes the post on screen unless it is declined. Post All and Send Bucket Full Auto take only approved posts. No button sends a declined post.

Code: `src/trading/ata_spm_push.py, in ReadyToSend.post_selected`; `src/trading/ata_spm_push.py, in ReadyToSend.post_all`; `src/gui/main_tabs/market_inspector_surface.py, in APPROVE_LABEL`

```python
APPROVE_LABEL = "Approve"
DECLINE_LABEL = "Decline"
POST_SELECTED_LABEL = "Post Selected"
POST_ALL_LABEL = "Post All"
FULL_AUTO_LABEL = "Send Bucket Full Auto"
```

The three send buttons share one width, the width of the longest label. Both builds wrap them at the same count.

Now: each of the four buttons, Chart Folder among them, takes its own label's width. The four sit at the start of the zone's stepper row, in front of the arrows, and both builds break that row at the same counts.

Code: `src/gui/main_tabs/market_inspector_surface.py, in POST_SELECTED_WIDTH_PX`; `src/gui/main_tabs/market_inspector_surface.py, in STEP_ROW_LEADS`

```python
#: Each Ready to Send button's least width, its own label's width and padding.
POST_SELECTED_WIDTH_PX = 144
POST_ALL_WIDTH_PX = 104
FULL_AUTO_WIDTH_PX = 184
CHART_FOLDER_WIDTH_PX = 136
```

Each post takes one of three routes. Its own venue, and what is held for that venue, decide the route.

Code: `src/trading/ata_spm_push.py, in route_for`; `src/trading/ata_spm_push.py, in ROUTE_API`

```python
#: ``DeliveryRecord.route``: the sender the venue's API takes the post through.
ROUTE_API = "api"

#: ``DeliveryRecord.route``: the venue folder the operator posts from by hand.
ROUTE_FOLDER = "folder"

#: ``DeliveryRecord.route``: the ``.url`` intent the OS opens the compose window from.
ROUTE_INTENT = "intent"
```

The table names what each route does.

Code: `src/trading/ata_spm_push.py, in hand_off`

| Route | Which posts take it | What a press does | Code |
| ----- | ------------------- | ----------------- | ---- |
| api | Discord and Telegram, once the credential is held | sends one request with the text and the picture | `src/trading/ata_spm_push.py, in deliver_one` |
| intent | X and WhatsApp | Post Selected hands the shortcut to the operating system's handler, and the picture is attached by hand | `src/trading/ata_spm_push.py, in hand_off` |
| folder | every other venue | Post Selected hands the venue folder to the operating system's handler | `src/trading/ata_spm_push.py, in hand_off` |

Post All opens the post root once when any post took the folder or compose route, so every venue folder is in view. Send Bucket Full Auto opens nothing.

Code: `src/trading/ata_spm_push.py, in ReadyToSend.post_all`; `src/trading/ata_spm_push.py, in ReadyToSend.release`

```python
    def post_all(
        self,
        sender: Optional[Callable] = None,
        settings: Optional[AtaSpmSettings] = None,
        clock: Optional[Callable] = None,
        opener: Optional[Callable] = None,
    ) -> list:
        """Take every approved post by its route, and answer the records written.

        ``opener`` receives the post root once when any post took the folder
        or intent route, so every venue folder is in view from one window.
        """
        records = self._send(self.approved(), sender, settings, clock, None)
        if opener is not None and any(one.route != ROUTE_API for one in records):
            opener(ata_post_paths.get_ata_post_root())
        return records
```

Discord and Telegram are the two API senders. Both take a typed credential, not a browser sign-in. A target with no sender takes its folder or compose route, whatever the vault holds.

Code: `src/trading/ata_spm_send.py, in SEND_ROUTES`; `src/trading/ata_spm_send.py, in build_sender`

```python
#: One route per venue whose post leaves through its API. A target absent
#: here takes the folder or the intent route, whatever the vault holds.
SEND_ROUTES = {
    ata_spm_push.TARGET_DISCORD: send_discord,
    ata_spm_push.TARGET_TELEGRAM: send_telegram,
}
```

A sender serves every target while it names none of its own, as the recording stand-in does. Otherwise it serves only the targets it names.

Code: `src/trading/ata_spm_push.py, in sender_takes`; `src/trading/ata_spm_push.py, in RecordedDestination`

```python
def sender_takes(sender: Any, target: Any) -> bool:
    """Whether ``sender`` posts to one target: every target while it names no
    ``targets``, as ``RecordedDestination`` does, else the ones it names."""
    if sender is None:
        return False
    targets = getattr(sender, "targets", None)
    return targets is None or str(target) in tuple(targets)
```

An API send is one request per post, carrying the text and the venue picture. A venue that answers 429 is read for its wait. A 401 or 403 means the venue refused the credential, and the line says what the venue said. Nothing retries by itself; the post waits in the bucket for the next press.

Code: `src/trading/ata_spm_send.py, in urlopen_multipart`; `src/trading/ata_spm_send.py, in refuse`

```python
RATE_LIMITED_FORMAT = "429, retry after {seconds:g} s"
CREDENTIAL_REFUSED_FORMAT = "{http}, the credential was refused: {said}"
HTTP_REFUSED_FORMAT = "{http}, {said}"
```

Before it sends, the API route checks five things in order. They are the post's length against its venue's ceiling, a held credential, a wired sender, Max posts per hour and the repost hour. The first check that fails stops the send and writes why. A post over its ceiling is refused before any request, naming the ceiling and the measure.

Code: `src/trading/ata_spm_push.py, in deliver_one`

```python
    if post.over_limit:
        record.detail = OVER_LIMIT_TEXT.format(
            target=post.target, limit=post.body_limit, measured=post.measured
        )
        return record
    if not settings.holds(post.target):
        record.detail = NO_CREDENTIAL_TEXT.format(target=post.target)
        return record
    if sender is None:
        record.detail = NO_SENDER_TEXT.format(target=post.target)
        return record
    if not rate.allows(now, settings.max_posts_per_hour):
        record.detail = rate.held_text(now, settings.max_posts_per_hour)
        return record
    if not repost.allows(now, post.symbol, post.target):
        record.detail = repost.held_text(now, post.symbol, post.target)
        return record
```

Max posts per hour counts the posts the API route sent in the hour ending now. It starts unset, and unset sends nothing: a fresh install sends no post through an API until the operator sets a number. The folder and compose routes do not count against it, because they only open a folder or an address.

Code: `src/trading/ata_spm_push.py, in SendRate.allows`; `src/trading/ata_spm_push.py, in hand_off`

```python
    def allows(self, now: float, ceiling: Any) -> bool:
        """Whether one more post fits under ``ceiling`` at ``now``."""
        limit = int(ceiling or NO_CEILING_SET)
        if limit <= NO_CEILING_SET:
            return False
        return self.sent_within_hour(now) < limit
```

A post the limit holds back says why.

Code: `src/trading/ata_spm_push.py, in SendRate.held_text`

```python
NO_CEILING_TEXT = "Max posts per hour is unset. Nothing leaves."
RATE_HELD_TEXT = "{sent} post(s) sent this hour, ceiling {ceiling}."
```

A second guard holds back a repost on the API route. A ticker reaches one push target once an hour, whatever wrote the post. A second call on the same ticker is refused just like a repeat of the first.

Code: `src/trading/ata_spm_push.py, in RepostGuard.allows`

```python
    def allows(self, now: float, symbol: Any, target: Any) -> bool:
        """Whether an hour has passed since ``symbol`` last reached ``target``."""
        gap = self.since(now, symbol, target)
        return gap is NO_SEND_RECORDED or gap >= SECONDS_PER_HOUR
```

A post the hour holds back says how long ago the ticker went out.

Code: `src/trading/ata_spm_push.py, in RepostGuard.held_text`

```python
REPOST_HELD_FORMAT = (
    "{symbol} reached {target} {minutes:.0f} minute(s) ago; "
    "one post per ticker per hour."
)
```

Each bucket entry's status line carries its venue, its approval state and the timer's status, then the last press's outcome.

Code: `src/trading/ata_spm_push.py, in BucketPost.meta`; `src/trading/ata_spm_push.py, in DeliveryRecord.status`

```python
STATUS_SENT_FORMAT = "sent · {destination}"
STATUS_NOT_SENT_FORMAT = "not sent · {detail}"
STATUS_IN_FOLDER_TEXT = "in folder"
STATUS_INTENT_OPENED_TEXT = "intent handed to the OS"
STATUS_INTENT_READY_TEXT = "intent ready"
```

Before any press, the badge on the entry's head row shows the confirmation timer's status instead.

Code: `src/gui/main_tabs/market_inspector_surface.py, in bucket_badge`

```python
def bucket_badge(held: Any) -> str:
    """The head-row badge: the ``delivery`` of the last press that took the
    post, else the timer's ``follow_up`` status, so either reads without
    scrolling the entry."""
    delivery = str(getattr(held, "delivery", "") or "")
    return delivery or str(getattr(held, "follow_up", "") or "")
```

Each press runs on its own thread, and its records cross back to the window thread. A press made while another runs is refused, with one line in the Trading Gate Activity pane.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._start_hand_off`; `src/gui/market_inspector.py, in HAND_OFF_BUSY_TEXT`

```python
#: Post Selected, Post All and a Full Auto release run here, one thread per
#: press; the window-drawing thread takes the records through ``handOffDone``.
HAND_OFF_THREAD_NAME = "ata-smp-hand-off"
HAND_OFF_THREAD_LOG = "ATA-SPM hand-off on thread %s: %s %d record(s)"
HAND_OFF_FAILED_LOG = "ATA-SPM hand-off %s failed: %s"
HAND_OFF_BUSY_TEXT = "ATA-SPM %s pressed while a hand-off is running; press ignored"
```

Each press writes its lines to the Trading Gate Activity pane.

Code: `src/trading/ata_spm_push.py, in PushBoard.press_lines`

```python
PRESS_LINE_FORMAT = "ATA-SPM hand-off: {line}"
NOTHING_APPROVED_TEXT = (
    "ATA-SPM Post All: no post is approved. Approve one, then press again."
)
FULL_AUTO_TOGGLED_FORMAT = "ATA-SPM Send Bucket Full Auto: {state}."
```

Each API send writes one entry in the Live tab's API Interaction Log. The entry names the venue, the action and the post. A sent post adds the text length, the picture size and the message id; a refused one adds the refusal. The logged address names the route and leaves the token out.

Code: `src/trading/ata_spm_send.py, in record_api`; `src/trading/ata_spm_send.py, in ApiSender.__call__`

```python
DISCORD_LOGGED_ENDPOINT = DISCORD_API_BASE + "/<id>/<token>?" + DISCORD_WAIT_QUERY
TELEGRAM_LOGGED_ENDPOINT = TELEGRAM_API_BASE + "/bot<token>/" + TELEGRAM_SEND_PHOTO
```

An entry from any thread reaches that log safely. The main window has one signal and one receiver, and the Live tab connects them. So an entry from a scan thread crosses to the window thread. The receiver refuses any other thread and writes a thread violation log instead.

Code: `src/gui/main_window.py, in MainWindow._cross_api_event`; `src/gui/main_window.py, in MainWindow._on_api_event`; `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._build_trading_tab`

```python
        def _cross_api_event(self, entry: dict) -> None:
            """The `APIInteractionLog` listener: emit `apiEntryLogged`, which Qt
            queues onto the GUI thread for `_on_api_event` from any other thread."""
            self.apiEntryLogged.emit(entry)
```

The scan's progress, its phase lines and its failure cross the same way. The main window points the tab's phase lines at the Live tab's Trading Gate Activity pane. Where that pane is missing, the lines reach the log alone, and the log says so.

Code: `src/gui/market_inspector.py, in MarketInspectorTab`; `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._wire_ata_activity_log`

```python
        scanFinished = Signal(object)  # noqa: N815 - Qt signal name
        #: One phase line of a running scan, and its Trading Gate Activity level.
        scanLogged = Signal(str, str)  # noqa: N815 - Qt signal name
        #: One ``ata_spm.ScanProgress`` of the running walk, after each market.
        scanProgressed = Signal(object)  # noqa: N815 - Qt signal name
        #: The error text of a scan thread that raised before answering.
        scanFailed = Signal(str)  # noqa: N815 - Qt signal name
```

### The venue sign-in pages

Level 1A shows one venue. It shows the venue's name, the address it posts to and the permissions it asks for. It also says what Connect does, the address to register, how to register and what must be true first. It draws one box per value that venue needs, and no other venue's boxes.

Code: `src/gui/main_tabs/market_inspector_surface.py, in credential_page`; `src/trading/ata_spm_push.py, in PushBoard.open_credentials`

```python
    def open_credentials(self, target: Any) -> Optional[str]:
        """Show one push target's Level 1A page, and answer which target it draws."""
        found = push_target(target)
        if found is None:
            return None
        self.settings_open = True
        self.credential_target = found.name
        self.connect_result = None
        return self.credential_target
```

Each venue row names two sets of values. The boxes are the values the operator types, which a venue hands out when an app is registered. The issued set is what the sign-in gets back, and it is never typed.

Code: `src/trading/ata_spm_push.py, in PushTarget`; `src/trading/ata_spm_push.py, in stored_fields`

| Venue | Boxes on its page | The sign-in issues | Posts to | Code |
| ----- | ----------------- | ------------------ | -------- | ---- |
| X | Client ID, Client secret | Access token, Refresh token | `https://api.x.com/2/tweets` | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| Instagram | App ID, App secret | Instagram user id, Access token | `/<IG_ID>/media` then `/<IG_ID>/media_publish` | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| LinkedIn | Client ID, Linkedin-Version | Access token | `https://api.linkedin.com/rest/posts` | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| TikTok | Client key, Client secret, Verified URL prefix | Open id, Access token, Refresh token | `/v2/post/publish/content/init/` | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| Facebook | App ID, App secret | Page id, Page access token | `/<page_id>/feed` and `/<page_id>/photos` | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| Threads | App ID, App secret | Threads user id, Access token | `/<threads-user-id>/threads` then `/threads_publish` | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| Reddit | App ID, App secret, Subreddit, User agent | Access token, Refresh token | `https://www.reddit.com/api/v1/access_token` then `/api/submit` | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| Discord | Webhook URL | none | the channel's own webhook | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| Telegram | Bot token, Chat id | none | the bot's `sendPhoto` | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| WhatsApp | none | none | the Click-to-Chat address in the venue folder | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |

Every value comes from that platform's own published documentation.

Code: `src/trading/ata_spm_push.py, in PUSH_TARGETS`

Seven venues sign in through the venue's own approval page. None of them issues a working token from an app id and a secret alone. The operator approves on the venue's page, and the venue sends a code back to the program. A venue reads as held on Level 1 only once both sets are in the vault. So its button turns on only after the sign-in has really run.

Code: `src/trading/ata_spm_signin.py, in SignInSession.approve`; `src/trading/ata_spm_push.py, in AtaSpmSettings.holds`

The table lists each venue's approval address and token address.

Code: `src/trading/ata_spm_signin.py, in AUTHORIZE_ADDRESSES`

| Venue | Approval address | Token address | Code |
| ----- | ---------------- | ------------- | ---- |
| X | `https://x.com/i/oauth2/authorize` | `https://api.x.com/2/oauth2/token` | `src/trading/ata_spm_signin.py, in sign_in_x` |
| Instagram | `https://www.instagram.com/oauth/authorize` | `https://api.instagram.com/oauth/access_token` | `src/trading/ata_spm_signin.py, in sign_in_instagram` |
| LinkedIn | `https://www.linkedin.com/oauth/native-pkce/authorization` | `https://www.linkedin.com/oauth/v2/accessToken` | `src/trading/ata_spm_signin.py, in sign_in_linkedin` |
| TikTok | `https://www.tiktok.com/v2/auth/authorize/` | `https://open.tiktokapis.com/v2/oauth/token/` | `src/trading/ata_spm_signin.py, in sign_in_tiktok` |
| Facebook | `https://www.facebook.com/v25.0/dialog/oauth` | `https://graph.facebook.com/v25.0/oauth/access_token` | `src/trading/ata_spm_signin.py, in sign_in_facebook` |
| Threads | `https://threads.com/oauth/authorize` | `https://graph.threads.com/oauth/access_token` | `src/trading/ata_spm_signin.py, in sign_in_threads` |
| Reddit | `https://www.reddit.com/api/v1/authorize` | `https://www.reddit.com/api/v1/access_token` | `src/trading/ata_spm_signin.py, in sign_in_reddit` |

X, LinkedIn and TikTok require a proof key, called PKCE, from a desktop program. Those three send a code challenge on the approval call and the matching code verifier on the token call. Each code flow sends its redirect address on both calls.

Code: `src/trading/ata_spm_signin.py, in code_challenge`; `src/trading/ata_spm_signin.py, in sign_in_x`

Three venues make a second call after the approval. Instagram and Threads trade the first token for one that lasts sixty days. Facebook trades for a long-lived user token, then reads the Page token from the account. X and Reddit send the app secret by HTTP Basic. Reddit also needs a user agent of its own and rate limits a generic one. It issues a refresh token only when the approval call asks for a permanent one. TikTok calls its client field client_key, and LinkedIn's native address takes no client secret at all.

Code: `src/trading/ata_spm_signin.py, in sign_in_instagram`; `src/trading/ata_spm_signin.py, in sign_in_threads`; `src/trading/ata_spm_signin.py, in sign_in_facebook`; `src/trading/ata_spm_signin.py, in sign_in_reddit`

```python
#: Reddit issues a refresh token only where the authorize call asks for one.
REDDIT_PERMANENT_DURATION = "permanent"
```

Three venues issue a refresh token: X, TikTok and Reddit. The sign-in stores it beside the access token, and no code in the program uses it to renew a token. A sign-in on any of the seven only makes the venue read as held. No sender posts through these seven yet, so their posts still take the folder or compose route.

Code: `src/trading/ata_spm_signin.py, in sign_in_tiktok`; `src/trading/ata_spm_send.py, in SEND_ROUTES`; `src/trading/ata_spm_push.py, in route_for`

Six of the seven open a loopback listener for the reply. It listens on the loopback address and nothing else, and serves exactly one request. It refuses a reply carrying a state it did not send, and then closes. It never outlives one sign-in.

Code: `src/trading/ata_spm_signin.py, in LoopbackReceiver`; `src/trading/ata_spm_signin.py, in LoopbackReceiver.wait`

```python
    def wait(self, timeout: float = CALLBACK_TIMEOUT_SECONDS) -> dict:
        """Serve one request and answer its query, or raise ``SignInError``.

        A ``state`` this receiver did not generate is refused, and a timeout
        with no callback at all is refused the same way.
        """
```

Four venues match the redirect address character for character and accept no wildcard, so a random port could never match. Those four use one fixed port, 8723, and Level 1A prints it. LinkedIn asks a native program for a random port, and TikTok accepts any port. So those two take the port the operating system picks.

Code: `src/trading/ata_spm_signin.py, in FIXED_CALLBACK_PORT`; `src/trading/ata_spm_signin.py, in REDIRECT_POLICIES`

```python
#: The one loopback port every exact-match venue binds. X, Instagram, Threads
#: and Reddit each check the redirect against a registered address character for
#: character and publish no wildcard, so the program declares one port, prints
#: it on Level 1A, and binds the same one every press. No venue publishes a
#: number, so this is a local choice with nothing to read it against.
FIXED_CALLBACK_PORT = 8723
```

The table lists the redirect address to register with each venue.

Code: `src/trading/ata_spm_signin.py, in registered_redirect`

| Venue | The redirect to register | Code |
| ----- | ----------------------- | ---- |
| X | `http://127.0.0.1:8723/callback` | `src/trading/ata_spm_signin.py, in REDIRECT_POLICIES` |
| Instagram | `http://127.0.0.1:8723/callback` | `src/trading/ata_spm_signin.py, in REDIRECT_POLICIES` |
| LinkedIn | nothing; its native page asks for no registered address | `src/trading/ata_spm_signin.py, in ANY_LOOPBACK_PORT_TEXT` |
| TikTok | `http://127.0.0.1:*/callback` | `src/trading/ata_spm_signin.py, in WILDCARD_PORT_FORMAT` |
| Facebook | `https://www.facebook.com/connect/login_success.html` | `src/trading/ata_spm_signin.py, in FACEBOOK_DESKTOP_REDIRECT` |
| Threads | `http://127.0.0.1:8723/callback` | `src/trading/ata_spm_signin.py, in REDIRECT_POLICIES` |
| Reddit | `http://127.0.0.1:8723/callback` | `src/trading/ata_spm_signin.py, in REDIRECT_POLICIES` |

Facebook is the seventh, and it opens no listener. Meta requires HTTPS for a sign-in redirect and publishes one desktop address. It answers a desktop app in the part of that address after the # sign, not with a code. That part never leaves the browser, so the program draws the browser itself, for one sign-in at a time.

Code: `src/trading/ata_spm_signin.py, in SignInSession.approve_at_view`; `src/trading/ata_spm_signin.py, in FACEBOOK_DESKTOP_REDIRECT`

```python
#: Meta's manual-flow page names this address for a desktop app, and Meta's
#: Login Security page requires HTTPS for every OAuth redirect. A loopback
#: address is neither published nor excepted, so no listener opens here.
FACEBOOK_DESKTOP_REDIRECT = "https://www.facebook.com/connect/login_success.html"
```

The program's sign-in window is a fixed-size dialog with one web view, no address bar and no context menu. It stays open only while that one sign-in runs.

Code: `src/gui/sign_in_view.py, in SignInView`

```python
    class SignInView(QDialog):
        """One venue's sign-in, open only while that sign-in is in flight.

        ``run`` shows the view on the approval address and answers the address
        it landed on, or ``NO_ADDRESS``.
        """
```

The sign-in window reaches exactly two hosts: the venue's approval address and its published redirect. Any other host ends the sign-in at once. The window opens no second window and cancels every download the venue's page asks for. It empties its own private cookie store when it closes. Reaching the redirect ends the sign-in, and the reply is read from the address. The operator closing the window ends it, and so do 180 seconds.

Code: `src/gui/sign_in_view.py, in SignInView.reach`; `src/gui/sign_in_view.py, in SignInView._release`; `src/trading/ata_spm_signin.py, in sign_in_hosts`

```python
def sign_in_hosts(authorize_url: Any, redirect_address: Any) -> tuple:
    """The hosts one ``approve_at_view`` sign-in may reach, in the order given.

    They are the hosts of the two addresses that sign-in was built from, and
    ``approve_at_view`` refuses a landing on any other.
    """
    held: list = []
    for one in (authorize_url, redirect_address):
        host = landed_host(one)
        if host and host not in held:
            held.append(host)
    return tuple(held)
```

Discord and Telegram issue no token. Connect checks that the typed value has the form the venue's own page prints, and holds it. It opens no browser and reaches no venue. A webhook address or a bot token in another form is refused on the page, with the form named. WhatsApp needs no sign-in at all.

Code: `src/trading/ata_spm_signin.py, in sign_in_discord`; `src/trading/ata_spm_signin.py, in sign_in_telegram`; `src/gui/main_tabs/market_inspector_surface.py, in sign_in_line`

```python
#: What a venue with typed fields and no authorize address carries: the
#: boxes are held as they are left, and Connect checks their form.
SIGN_IN_TYPED_TEXT = (
    "Connect checks what you typed and holds it. No browser opens and no "
    "venue is reached."
)
#: What a venue whose row names no field carries.
SIGN_IN_NONE_TEXT = (
    "No sign-in. The post goes through the venue folder and the compose address."
)
```

Level 1A goes back to Level 1 by itself only when the venue accepts. An empty box, a missing route and a refusal each keep the page open and print what failed.

Code: `src/trading/ata_spm_push.py, in PushBoard.connect_credentials`; `src/trading/ata_spm_push.py, in AtaSpmSettings.sign_in_answer`

```python
CONNECT_OK_FORMAT = "{target} accepted the credential."
CONNECT_FAILED_FORMAT = "{target} refused the sign-in: {error}"
MISSING_FIELD_FORMAT = "{label} is empty."
NO_CONNECTOR_FORMAT = "No sign-in route wired for {target}."
```

A refusal names the venue's own reason. The published standard puts that reason in two fields, and only those two are read out.

Code: `src/trading/ata_spm_signin.py, in venue_reason`; `src/trading/ata_spm_signin.py, in refusal_text`

```python
#: What Level 1A prints when a venue refuses. ``VENUE_SAID_FORMAT`` carries the
#: venue's own reason, without which the page names only the status.
HTTP_REFUSAL_FORMAT = "HTTP {status} {reason}"
VENUE_SAID_FORMAT = "{http}, and the venue said {said}"
VENUE_REASON_FORMAT = "{error}: {description}"
```

A refusal body is read up to 4,096 bytes and no further.

Code: `src/trading/ata_spm_signin.py, in REFUSAL_BODY_LIMIT`

```python
#: How much of a refusal body ``refusal_text`` reads. RFC 6749 section 5.2 puts
#: the whole reason in two short fields, so anything past this is not one.
REFUSAL_BODY_LIMIT = 4096
```

Each outcome writes one log line naming the target, whether it was accepted, and the detail. The message line takes one colour per outcome in both builds. It has no colour before a press, the error colour on a refusal and the success colour on an acceptance.

Code: `src/trading/ata_spm_push.py, in AtaSpmSettings.connect`; `src/gui/main_tabs/market_inspector_surface.py, in message_colour`

```python
#: What Level 1A draws its message in. Every other line on that page is plain
#: body text, so a message in body text reads as more of the page's own prose.
MESSAGE_REFUSED_COLOUR = ds.ERROR
MESSAGE_ACCEPTED_COLOUR = ds.SUCCESS
```

A pasted value is trimmed before it is judged and before it reaches a venue. A box holding only spaces still counts as empty.

Code: `src/trading/ata_spm_push.py, in AtaSpmSettings.set_credential_text`; `src/trading/ata_spm_push.py, in AtaSpmSettings.missing_field`

```python
    def set_credential_text(self, target: Any, field: Any, typed: Any) -> None:
        """Hold what one credential field carries until ``connect`` reads it.

        Nothing here reaches ``credential_rows``, so no view model or render
        carries a typed value.
        """
        # A pasted value carries edge whitespace and the venue reads it
        # literally, so it is stripped here, where ``missing_field`` strips.
        held = str(typed or "").strip()
        self.typed.setdefault(str(target), {})[str(field)] = held
```

Each build makes the sign-in session these routes run in through the same function.

Code: `src/gui/sign_in_view.py, in sign_in_session`; `src/trading/ata_spm_signin.py, in build_connector`

### The credential vault

The tokens are kept in one file outside the repository. They are encrypted under the same passphrase every other stored credential in the product uses.

Code: `src/core/encryption.py, in DEFAULT_VAULT_PATH`; `src/core/encryption.py, in default_vault`; `src/core/encryption.py, in vault_phrase`

```python
#: Where a ``FileVault`` keeps its entries, beside the rest of the runtime state.
DEFAULT_VAULT_PATH = Path.home() / ".acervator" / "ata_spm_credentials.json"
```

A keystroke changes memory only. Leaving a box writes it to the vault. A box with a value stores it under its own key, and an emptied box deletes that key. Each vault write runs the key derivation at the published count of rounds. So the write happens once, when the operator leaves the box, and not on every keystroke.

Code: `src/trading/ata_spm_push.py, in AtaSpmSettings.hold_credential`; `src/core/encryption.py, in derive_key`

```python
        held = str(typed[key]).strip()
        try:
            if held:
                self.vault.store(vault_key(name, key), held, "")
            else:
                self.vault.delete(vault_key(name, key))
```

The key derivation runs 600,000 rounds, the OWASP figure for PBKDF2-HMAC-SHA256.

Code: `src/core/encryption.py, in KDF_ITERATIONS`

```python
KDF_ITERATIONS = 600_000
```

Each value is held under the venue and the field it belongs to.

Code: `src/trading/ata_spm_push.py, in vault_key`

```python
#: ``CredentialVault.store`` keys one entry per push target and field, so a
#: target holding five values holds five entries.
VAULT_KEY_FORMAT = "{target}:{field}"
```

The vault can say whether a value is held without decrypting it, so Level 1A asks it on every paint.

Code: `src/core/encryption.py, in CredentialVault.has_exchange`; `src/trading/ata_spm_push.py, in AtaSpmSettings.held_fields`

```python
    def has_exchange(self, exchange: str) -> bool:
        return exchange in self._credentials
```

Nothing typed on the page reaches a view model, a drawing or a log. The page receives each box as a name and a label, never a value, plus the keys the vault holds something for. A held box says so. Typing into it replaces the held value when the operator leaves it.

Code: `src/gui/main_tabs/market_inspector_surface.py, in credential_page`; `src/gui/main_tabs/market_inspector_surface.py, in CREDENTIAL_HELD_PLACEHOLDER`

```python
#: The wording a box whose value the vault holds draws instead of its label.
CREDENTIAL_HELD_PLACEHOLDER = "Held · type to replace"
```

Each venue row on Level 1 reads held, not held, or none needed.

Code: `src/trading/ata_spm_push.py, in AtaSpmSettings.credential_row`

```python
CREDENTIAL_HELD_TEXT = "held"
CREDENTIAL_MISSING_TEXT = "not held"
#: ``credential_row`` for a target whose row names no field, such as ``TARGET_WHATSAPP``.
CREDENTIAL_NONE_NEEDED_TEXT = "none needed"
```

A page the operator filled before a restart takes Connect without typing again. There is no Save credentials control: leaving a box stores it, and Connect stores what the venue issues. The exchange keys sit in the settings file and the push-target tokens in the vault file, two files under one passphrase.

Code: `src/trading/ata_spm_push.py, in AtaSpmSettings.missing_field`; `src/trading/ata_spm_push.py, in AtaSpmSettings.store_credential`; `src/core/encryption.py, in vault_phrase`

```python
def vault_phrase(username: str) -> str:
    """Return ``master_key_phrase`` of the held key, else ``username_phrase``.

    Where ``held_master_key`` answers None it returns what MASTER_FORMAT and
    UNNAMED_OPERATOR returned before any master key existed, and every encrypt
    and decrypt site for a stored credential builds its passphrase here.
    """
    held = held_master_key()
    if held is not None:
        return master_key_phrase(held)
    return username_phrase(username)
```

### What each venue needs before its page can work

Every platform issues these values only to an app the operator has registered with it. The program cannot register an app, so each page names what is needed and where to register.

Code: `src/trading/ata_spm_push.py, in PushTarget`; `src/gui/main_tabs/market_inspector_surface.py, in REGISTRATION_LINE_FORMAT`

| Venue | Where to register | Review and cost | Code |
| ----- | ----------------- | --------------- | ---- |
| X | `https://console.x.com` | a paid usage plan, about $0.015 a post and about $0.20 with a link | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| Instagram | `developers.facebook.com/apps/creation/` | no review; a professional account and a role on his own app, with no Facebook Page; at most 100 posts in 24 hours | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| LinkedIn | `www.linkedin.com/developers/apps` | two tiers of review; a registered company, a verified Page, a screencast, and LinkedIn must switch on its native flow by hand | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| TikTok | `developers.tiktok.com/apps` | an audit before a post is public; until then only he can see what it posts | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| Facebook | `developers.facebook.com/apps/creation/` | no review; a Page he administers and a role on his own app | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| Threads | `developers.facebook.com/apps/creation/` | no review; a Threads profile and a role on his own app | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |
| Reddit | `www.reddit.com/prefs/apps` | no review and no fee; register an app and pick a subreddit | `src/trading/ata_spm_push.py, in PUSH_TARGETS` |

Meta grants standard access to every permission without review, and it covers any account with a role on the app. So Instagram, Facebook and Threads need no app review. TikTok keeps every post of an unaudited app private. LinkedIn is the one venue that may refuse him outright. Its page states both gates instead of offering a Connect that looks like it will work.

Code: `src/trading/ata_spm_push.py, in PUSH_TARGETS`

A word on a Level 1A line becomes a link only when it is a full web address or names a host and a path. Only the endpoint, registration and prerequisite lines carry links, and those lines are fixed text on the venue's row. Nothing the operator typed and nothing a venue answered is ever a link.

Code: `src/gui/main_tabs/market_inspector_surface.py, in link_address`; `src/gui/main_tabs/market_inspector_surface.py, in link_segments`; `src/gui/main_tabs/market_inspector_surface.py, in credential_page`

```python
def link_segments(text: Any) -> list:
    """One Level 1A line as ``[words, address]`` pairs, the address empty where plain.

    Both builds draw a line from this, so a word is a link on the page exactly
    where it is a link in the window.
    """
```

A press may open only an address the open page lists. Any other address opens nothing, and the window logs the refusal.

Code: `src/gui/main_tabs/market_inspector_surface.py, in page_links`; `src/gui/market_inspector.py, in MarketInspectorTab._on_link_pressed`

```python
def page_links(board: Any) -> list:
    """Every address the open Level 1A page publishes, and nothing else.

    A host opens an address only where it is on this list, so a page reporting
    one the venue's own ``PushTarget`` row does not carry opens nothing.
    """
```

### The hit chime

The tab sounds one chime each time it learns of new hits. That happens after each market that adds a hit, and once at the end for any hit not yet chimed. Hits found in one market share one chime. A confirmation sounds one more chime, and a failed call sounds nothing.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._take_scan_progress`; `src/gui/market_inspector.py, in MarketInspectorTab._take_scan`; `src/gui/market_inspector.py, in MarketInspectorTab._take_follow_up_read`

```python
            hits = int(progress.hits)
            if hits > self._chimed_hits:
                self._chime_for(
                    CHIME_CAUSE_HIT,
                    hits=hits - self._chimed_hits,
                    line=str(progress.line),
                    asset_class=str(progress.asset_class),
                )
                self._chimed_hits = hits
```

The tone is the Audio Suite's own generator, one preset in its table. It is rendered once per process to a short sound file with a fade applied, and played through one output on the tab.

Code: `src/gui/audio_suite.py, in Chime.render`; `src/gui/audio_suite.py, in CHIME_PRESET`

```python
#: The volume ``MusicPlayerPanel`` and ``Chime`` open their ``QAudioOutput`` at.
MUSIC_VOLUME = 0.5

#: The ``ToneGenerator`` preset ``Chime`` renders: four partials over one
#: ``CHIME_BASE_HZ`` base, ``CHIME_SECONDS`` long, rendered once per process.
CHIME_PRESET = "Hit Chime"
CHIME_PARTIALS = [(1.0, 0.45), (2.0, 0.18), (3.0, 0.09), (4.16, 0.05)]
CHIME_SECONDS = 0.6
CHIME_BASE_HZ = 880.0
```

The chime plays at 0.5, the volume the suite's music player opens at. The Audio Suite has no mute control, so the chime has no mute and no slider of its own.

Code: `src/gui/audio_suite.py, in MUSIC_VOLUME`; `src/gui/audio_suite.py, in Chime.player`

### The confirmation read timer

Each hit starts its own timer the moment it lands in the approval bucket. The first read waits for the hit's own candle to close. Each later read waits a set number of closed candles on the hit's own timeframe. That number is a setting, and it starts at three. A daily hit reads again three days on, and a weekly hit three weeks on.

Code: `src/trading/ata_spm_push.py, in PushBoard.after_scan`; `src/trading/ata_spm_push.py, in next_read_ts`

```python
#: How many closed candles of the hit's own timeframe one confirmation read
#: waits after the first. ``AtaSpmSettings.confirmation_candles`` holds the
#: operator's count and ``next_read_ts`` steps the grid by it.
DEFAULT_CONFIRMATION_CANDLES = 3
ONE_CANDLE = 1
```

The reads sit on a grid that starts at the first close. A read the venue delayed and a retry both land back on the grid. A changed count applies from the timer's next read, on the same grid with the new step.

Code: `src/trading/ata_spm_push.py, in next_read_ts`; `src/trading/ata_spm_push.py, in FollowUpWatch.take_outcome`

```python
def next_read_ts(
    at_ts: Any, timeframe: Any, now: Any, candles: Any = ONE_CANDLE
) -> float:
    """The next confirmation read after ``now`` on the grid that begins at ``at_ts``.

    The first read is the close of the candle opened at ``at_ts``; every read
    after it waits ``candles`` more closes of the same timeframe.
    """
    close = candle_close_ts(at_ts, timeframe)
    clock = float(now)
    step = max(ONE_CANDLE, int(candles))
    while close <= clock:
        for _ in range(step):
            close = candle_close_ts(close, timeframe)
    return close
```

One candle's length comes from its timeframe.

Code: `src/trading/ata_spm_push.py, in TIMEFRAME_SECONDS`; `src/trading/ata_spm_push.py, in candle_close_ts`

```python
#: The seconds one candle of each timeframe key the scan reads covers;
#: ``MONTH_TIMEFRAME`` steps one calendar month in ``candle_close_ts``.
TIMEFRAME_SECONDS = {"5m": 300, "1h": 3600, "1d": 86400, "1w": 604800}
MONTH_TIMEFRAME = "1M"
```

A weekly candle closes seven days after it opens. The fetcher builds weekly candles that open on a Monday at 00:00 UTC, so each one closes the next Monday at 00:00 UTC. A monthly candle closes at the first instant of the next month.

Code: `src/trading/ata_spm_push.py, in candle_close_ts`; `src/exchange/market_inspector_fetcher.py, in weekly_rows_from_daily`

```python
#: 1970-01-01 is a Thursday; the first Monday, 1970-01-05, is four days on.
MONDAY_OFFSET_MS = 4 * DAY_MS
```

A venue may not yet have published the awaited candle. It is then read again 60 seconds later, up to five times, and then at the next close.

Code: `src/trading/ata_spm_push.py, in FollowUpWatch.take_outcome`; `src/trading/ata_spm_push.py, in FOLLOW_UP_RETRY_S`

```python
FOLLOW_UP_RETRY_S = 60.0
```

The tab's clock wakes once a second and hands every due timer to one worker thread. The worker reads the market's newest candles through the scan's own route, skipping the scan's cache, and judges the call. The outcome crosses back to the window thread. That thread writes the bucket entry, the zone, the Trading Gate Activity line and the emitter row.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._tick_follow_ups`; `src/gui/market_inspector.py, in MarketInspectorTab._read_follow_ups`; `src/gui/market_inspector.py, in MarketInspectorTab._take_follow_up_read`

```python
                candles = ata_spm.candles_for(source, call.symbol, call.timeframe)
                try:
                    outcome = self._push_board.read_outcome(timer, candles)
                except Exception as exc:
                    logger.warning(
                        FOLLOW_UP_UNREAD_LOG, call.symbol, call.timeframe, exc
                    )
                    outcome = self._push_board.read_outcome(timer, [])
```

The clock starts a new worker only after the last one has ended. One read has a time limit of 385.2 seconds for each crypto venue the read tries. That is 128.4 seconds for each of the three quote currencies, on each of those venues. A read with no answer by its limit is left behind. Its timer reads again 60 seconds later, and the other due timers go to a new worker. A read that raises an error counts as a read that found no candles.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._follow_up_limit_sec`; `src/gui/market_inspector.py, in MarketInspectorTab._follow_up_reading`; `src/gui/read_slot.py, in VENUE_CALL_SEC`

```python
        def _follow_up_limit_sec(self) -> float:
            """The longest one timer's read takes: one ask for each of ``DEFAULT_QUOTES``
            on each crypto venue ``sector_reads`` names."""
            from ..exchange.market_inspector_fetcher import DEFAULT_QUOTES
            from .main_tabs.market_inspector_surface import sector_reads
            from .read_slot import VENUE_CALL_SEC

            exchanges = max(
                1, len(sector_reads(ata_spm.CLASS_CRYPTO, self._scan_connectors()))
            )
            return len(DEFAULT_QUOTES) * exchanges * VENUE_CALL_SEC
```

The verdict counts closed candles only. It counts the candles opened at or after the call's bar whose close time is at or before the read. The call's own candle becomes candle one once it closes. A venue's unfinished bar is never read as a close.

Code: `src/trading/ata_spm_push.py, in follow_up_outcome`; `src/trading/ata_spm_push.py, in closed_candles`; `src/trading/ata_spm_push.py, in PushBoard.read_outcome`

```python
def closed_candles(candles: Any, timeframe: Any, closed_before: Any) -> list:
    """The candles whose close time is at or before ``closed_before``; every candle when it is None."""
    held = list(candles or [])
    if closed_before is None:
        return held
    limit = float(closed_before)
    return [
        one
        for one in held
        if candle_close_ts(getattr(one, "timestamp", NO_READ_TS), timeframe) <= limit
    ]
```

A read has three outcomes.

Code: `src/trading/ata_spm_push.py, in FollowUpOutcome`

```python
OUTCOME_CONFIRMED = "confirmed"
OUTCOME_FAILED = "failed"
OUTCOME_OPEN = "open"
```

A call is confirmed when price moves its way as far as the confirmation target. The target is a share of the move from the call's close to the Bollinger midline. The midline is worked out again on every candle after the call, not frozen at the call. The share is the Confirmation share % setting. A share of zero sets no target, and the read says so instead of claiming a result.

Code: `src/trading/ata_spm_push.py, in confirmation_target`; `src/trading/ata_spm.py, in midline_after`

```python
def midline_after(candles: Any, at: Any) -> list:
    """The Bollinger middle band at every candle after index ``at``.

    ``BollingerBands`` computes its published band on each window, so the
    target phase seven measures against moves with the market.
    """
```

A target exists only while the midline lies on the side the call expects: above a bullish close, below a bearish one. While the midline lies behind the call, the read stays open and says so.

Code: `src/trading/ata_spm_push.py, in midline_ahead`

```python
def midline_ahead(direction_text: Any, call_close: Any, midline: Any) -> bool:
    """Whether ``midline`` lies on the side of ``call_close`` the call expects the run to go."""
    if str(direction_text) == ata_spm.DIRECTION_BULLISH:
        return float(midline) > float(call_close)
    if str(direction_text) == ata_spm.DIRECTION_BEARISH:
        return float(midline) < float(call_close)
    return False
```

A call fails when the trend it called against carries on for three candles in a row. A trend carrying on is evidence against a reversal call, so the two outcomes have different shapes. The count is in the call's own timeframe and reads no wall clock, so a daily call cannot fail on the afternoon it was made.

Code: `src/trading/ata_spm_push.py, in continues_against`; `src/trading/ata_spm_push.py, in CONTINUATION_CANDLE_FLOOR`

```python
#: A reversal call fails when the trend it called against carries on for
#: this many candles in a row. The floor is the definition, not a setting.
CONTINUATION_CANDLE_FLOOR = 3
```

A call short of three such candles is not ready to fail. The read then says how far the trend has run against the call, and no candle is made up to reach three.

Code: `src/trading/ata_spm_push.py, in follow_up_detail`

```python
FOLLOW_UP_NOT_READY_FORMAT = (
    "the trend has held for {run} of the {floor} candles a failure needs, "
    "last close {close:g}, target {target:g} not reached"
)
```

A settled call is no longer watched, and an open one stays, so no call is posted on twice. A settled call's follow-up is one post per venue, and it lands in the bucket like the scan's own entries. A timer stops when its read settles the call, when its entry leaves the bucket, or when the operator deletes it.

Code: `src/trading/ata_spm_push.py, in FollowUpWatch.take_outcome`; `src/trading/ata_spm_push.py, in ReadyToSend.load_follow_ups`; `src/trading/ata_spm_push.py, in FollowUpWatch.keep_entries`

Each timer writes its status on the bucket entry and its lines in the Trading Gate Activity pane.

Code: `src/trading/ata_spm_push.py, in FollowUpTimer.status`; `src/trading/ata_spm_push.py, in FollowUpTimer.read_line`

```python
FOLLOW_UP_STATUS_OPEN_FORMAT = "open · next read {when}"
FOLLOW_UP_STATUS_SETTLED_FORMAT = "{state} · close {close:g}"
FOLLOW_UP_TIMER_LINE_FORMAT = (
    "ATA-SPM confirmation timer for {symbol} {label}: next read {when}"
)
FOLLOW_UP_READ_OPEN_LINE_FORMAT = (
    "ATA-SPM confirmation read for {symbol} {label}: {state}, next read {when}"
)
FOLLOW_UP_READ_SETTLED_LINE_FORMAT = (
    "ATA-SPM confirmation read for {symbol} {label}: {state}, close {close:g}"
)
```

### The timer tiles

Right of the Timeframe row, the scan line and the stepper, a region holds one tile per watched call, in both builds. A tile shows the market and its timeframe on its first line, with a small red cross at the right. Its second line counts down to the call's next read, once a second on the tab's own clock. At zero the read starts, and the tile reads "reading" until the outcome crosses back. An open call then counts down to its next close. A confirmed or failed call shows its outcome and its close. A settled call's tile stays until its entry leaves the bucket.

Now: the region sits right of the Timeframe heading, above the scan row.

Code: `src/trading/ata_spm_push.py, in PushBoard.timer_tiles`; `src/trading/ata_spm_push.py, in TimerTile.text`; `src/gui/market_inspector.py, in TimerTiles`

```python
#: One watched call's tile: the market and its timeframe on the first line,
#: the seconds to its next read counted down on the second, ``reading`` while
#: the read runs, and ``FOLLOW_UP_STATUS_SETTLED_FORMAT`` once it settles.
TIMER_PAIR_FORMAT = "{symbol} {label}"
TIMER_COUNTDOWN_FORMAT = "{hours:02d}:{minutes:02d}:{seconds:02d}"
TIMER_COUNTDOWN_DAYS_FORMAT = "{days}d {hours:02d}:{minutes:02d}:{seconds:02d}"
TIMER_READING_TEXT = "reading"
```

Tiles are 132 pixels wide and wrap by the region's width. The region is 110 pixels tall, three rows of tiles, and scrolls past that, so the tiles never push the stepper and the zone down. While no call is watched, the region reads "No confirmation timer running."

Now: the region is as tall as its tiles, up to 110 pixels, and scrolls past that. While no call is watched it is one line tall, so no empty band sits under the heading. Each row of tiles past that line moves the scan row and the stepper down.

Code: `src/gui/main_tabs/market_inspector_surface.py, in TIMER_TILE_WIDTH_PX`; `src/gui/main_tabs/market_inspector_surface.py, in TIMER_REGION_HEIGHT_PX`; `src/gui/market_inspector.py, in MarketInspectorTab._fit_timer_region`

```python
TIMER_TILE_WIDTH_PX = 132
TIMER_TILE_SPACING_PX = 4
#: The region's greatest height, three tile rows; past that the region scrolls.
TIMER_REGION_HEIGHT_PX = 110
#: The region paints no ground of its own, the page's region has none; the
#: tiles carry their own.
TIMER_REGION_STYLE = (
    "QScrollArea { background: transparent; border: none; } "
    "QScrollArea > QWidget > QWidget { background: transparent; }"
)
TIMER_TILES_EMPTY_TEXT = "No confirmation timer running."
```

The cross opens one pop-up naming the pair. No keeps the tile, its countdown and its timer. Yes removes that tile and its timer and nothing else. The call keeps its entry in the bucket, the bucket keeps its count, and every other tile keeps its countdown. The Trading Gate Activity pane records the removal.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._ask_drop_timer`; `src/trading/ata_spm_push.py, in PushBoard.drop_timer`

```python
        def _ask_drop_timer(self, value) -> bool:
            """Ask before deleting one tile's confirmation timer, and answer whether it went.

            A No leaves the timer and its tile as they were; a Yes drops the
            timer alone through ``PushBoard.drop_timer`` and redraws, so the
            call keeps its Ready to Send entry.
            """
```

The pop-up comes from the program in both builds, as the hit chime does, so both builds ask the same question.

Code: `src/gui/react_market_inspector_tab.py, in MarketInspectorReactTab`; `src/gui/main_tabs/market_inspector_surface.py, in TIMER_DROP_QUESTION_FORMAT`

```python
#: The small red x at each tile's top right, and the pop-up its press opens.
#: ``TIMER_CLOSE_VALUE_FORMAT`` is what the page's press carries back, so one
#: press names one market and one timeframe.
TIMER_CLOSE_PART = "timer-close"
TIMER_CLOSE_TEXT = "×"
TIMER_CLOSE_SIZE_PX = 14
TIMER_CLOSE_TOOLTIP = "Delete this confirmation timer."
TIMER_CLOSE_STYLE = (
    f"color: {ds.ERROR}; background: transparent; border: none; padding: 0px; "
    f"font-size: {ds.TYPE_CAPTION}px; font-weight: bold;"
)
TIMER_CLOSE_VALUE_FORMAT = "{symbol}|{timeframe}"
TIMER_CLOSE_VALUE_SPLIT = "|"
TIMER_DROP_TITLE = "Delete confirmation timer"
TIMER_DROP_QUESTION_FORMAT = (
    "Delete the confirmation timer for {pair}?\n\n"
    "The call keeps its entry in Ready to Send."
)
```

The Qt build draws the rows as frames. The page draws the same rows from its own skin, with the cross as its own button. On each clock tick the page receives the tile rows alone, so a countdown moves without the whole screen being sent again.

Code: `src/gui/market_inspector.py, in TimerTiles.show_tiles`; `src/gui/react_market_inspector_tab.py, in MarketInspectorReactTab._render_timer_tiles`

```python
        def _render_timer_tiles(self) -> None:
            """Hand the page the timer tile rows alone, the field a full push
            also carries, so a countdown moves without the whole payload."""
            rows = surface.timer_tile_rows(self._push_board)
            self._tiles_drawn = bool(rows)
            if self._page_ready:
                self._run(tile_push_script(rows))
```

The tile colours are fixed design-system colours. They cover the tile ground and border, the pair line, the countdown, and reading, confirmed and failed.

Code: `src/gui/main_tabs/market_inspector_surface.py, in TIMER_TILE_STYLE`; `src/gui/main_tabs/market_inspector_surface.py, in TIMER_STATE_STYLES`

```python
TIMER_TILE_STYLE = (
    f"background: {ds.SURFACE_INPUT}; border: 1px solid {ds.OUTLINE}; "
    "border-radius: 4px; padding: 2px 6px;"
)
TIMER_PAIR_STYLE = (
    f"color: {ds.TEXT_HIGH}; font-size: {ds.TYPE_CAPTION}px; font-weight: bold;"
)
TIMER_COUNTDOWN_STYLE = f"color: {ds.PRIMARY}; font-size: {ds.TYPE_CAPTION}px;"
TIMER_READING_STYLE = f"color: {ds.WARNING}; font-size: {ds.TYPE_CAPTION}px;"
TIMER_CONFIRMED_STYLE = f"color: {ds.SUCCESS}; font-size: {ds.TYPE_CAPTION}px;"
TIMER_FAILED_STYLE = f"color: {ds.ERROR}; font-size: {ds.TYPE_CAPTION}px;"
```

Each cross carries its own row's value. Both builds reach one method on the tab, which opens the pop-up and drops the timer on a Yes.

Code: `src/gui/web/market_inspector.js, in TimerClose`; `src/gui/main_tabs/market_inspector_surface.py, in timer_close_pair`

```javascript
  function TimerClose(props) {
    var skin = props.skin;
    var row = props.row;
    var style = styleOf(skin[TIMER_CLOSE_STYLE]);
    style.width = length(skin[TIMER_CLOSE_SIZE_PX]);
    style.height = length(skin[TIMER_CLOSE_SIZE_PX]);
    style.lineHeight = ONE;
    style.flex = FLEX_NONE;
    style.cursor = POINTER;
    var closeProps = {
      type: BUTTON_TAG,
      title: label(skin[TIMER_CLOSE_TOOLTIP]),
      style: style,
      onClick: function () {
        act(text(skin[TIMER_CLOSE_PART_FIELD]), text(row[TILE_CLOSE_VALUE]));
      }
    };
    closeProps[PART_ATTR] = text(skin[TIMER_CLOSE_PART_FIELD]);
    closeProps[NAME_ATTR] = text(row[TILE_PAIR]);
    closeProps[ARIA_LABEL] = label(skin[TIMER_CLOSE_TOOLTIP]);
    return element(BUTTON_TAG, closeProps, text(skin[TIMER_CLOSE_TEXT]));
  }
```

### The called markets the Charts tab keeps watching

Reaching the approval bucket does a second thing. The market joins a list the Charts tab keeps. So the operator can watch a called market long after its post has gone or been declined.

Code: `src/trading/ata_spm_push.py, in PushBoard.watched_markets`; `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._wire_ata_chart_list`

The list holds one row per market, never one per post. A market called on two timeframes is one market being watched. Its row carries the timeframes it is called on and the vote of the newest call.

Code: `src/trading/ata_spm_push.py, in WatchedMarket`

```python
@dataclass(frozen=True)
class WatchedMarket:
    """One market on the ATA-SMP chart list, and the call that queued it."""

    symbol: str
    vote: str = VOTE_NEITHER
    timeframes: tuple = ()
```

Three places hold a called market, and the list reads all three, oldest first. They are the calls phase seven has settled, the calls it still watches, and the posts in the bucket now. So filling the bucket from a new scan does not drop an older market from the list. The settled calls are read in a fixed order, so the list comes back in the same order every time.

Code: `src/trading/ata_spm_push.py, in PushBoard.watched_rows`

```python
    def watched_rows(self) -> list:
        """Every call under watch as symbol, timeframe and vote, oldest first.

        The settled calls are sorted by ``FollowUpCall.key`` so the order does
        not follow the dictionary.
        """
        rows = [
            [one.symbol, one.timeframe, one.vote]
            for one in sorted(self.follow_up.settled.values(), key=lambda c: c.key)
        ]
        rows.extend(
            [one.symbol, one.timeframe, one.vote] for one in self.follow_up.calls
        )
        rows.extend(
            [one.post.symbol, one.post.timeframe, one.post.vote]
            for one in self.bucket.posts
        )
        return rows
```

A watched call is told apart by its asset, its timeframe and the open time of its bar, and by nothing else. So a hit recorded under a class name that has since been retired still resolves and draws its tile.

Code: `src/trading/ata_spm_push.py, in FollowUpCall.key`

```python
    @property
    def key(self) -> tuple:
        """What tells two watched calls apart: the asset, its timeframe, its bar's open time."""
        return (self.symbol, self.timeframe, self.at_ts)
```

The screen hands this list's reader to the Charts tab when the tab is built. Nothing is copied across, so the two screens cannot disagree about which markets are called. What the Charts tab does with the list is on [the Charts tab page](asset-charts.md).

Code: `src/gui/market_inspector.py, in MarketInspectorTab.watched_markets`; `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._wire_ata_chart_list`

```python
        def watched_markets(self) -> list:
            """The markets ATA-SMP has called, for the Charts tab's second list.

            ``PushBoard.watched_markets`` is the one set phase seven also reads.
            """
            return self._push_board.watched_markets()
```

## Multi-Exchange Arbitrage

The zone names the exchanges connected and stops there. With one exchange connected, it names that exchange and says a second is needed to compare. The zone draws no arbitrage panel.

Code: `src/gui/main_tabs/market_inspector_surface.py, in arbitrage_text`

The tab proposes trades in three forms: opposing pairs, swarm topologies and arbitrage between exchanges. The first two are on the screen, and the third is not. A price monitor that compares exchanges and tracks their spreads sits in a folder the program does not load. No module of the program imports it.

Code: `unreached/trading/arbitrage.py, in ArbitrageMonitor`

In development.

## Phantom Bot HTF Signals

A phantom bot reads a bot's market on a second, longer timeframe and places no order. The zone reads the fleet and steps through one entry for each bot that runs a phantom timeframe, in fleet order. A bot with its phantom bots off gets no entry. The Indicator Voting Panel does the same, and adds no phantom row for that bot.

Code: `src/gui/main_tabs/market_inspector_surface.py, in phantom_entries`; `src/trading/phantom_balance.py, in PhantomBot._tick`; `src/gui/main_window.py, in MainWindow._refresh_dashboard`

```python
def phantom_entries(bots: Any) -> list:
    """One ``phantom_entry`` per bot of ``bots`` that runs a ``phantom_timeframe``,
    in fleet order."""
    return [phantom_entry(one) for one in bots or [] if phantom_timeframe(one)]
```

The tab builder hands the zone a way to look up a bot by its id. Each time the window redraws its dashboard with bots in the fleet, it hands the Inspector the bot list the other tabs get. The zone then draws its entries again. The window redraws on each fleet refresh, and every 2 seconds while no fleet refresh arrives.

Code: `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._build_market_inspector_tab`; `src/gui/main_window.py, in MainWindow._setup_refresh_timer`; `src/gui/market_inspector.py, in MarketInspectorTab.update_active_symbols`

```python
        self._market_inspector.set_phantom_source(self._fleet_bot)
```

One entry names the market, the bot's own timeframe and its phantom timeframe. The line under it gives Comp, the combined vote, and Conf, its confidence, for each of the two. The next line gives the gate sentence of each, in the words of the bot's own GATES line. Before the phantom's first read, its part reads "the phantom has not read yet."

Code: `src/gui/main_tabs/market_inspector_surface.py, in phantom_entry`

```python
#: One Phantom Bot HTF Signals entry: the bot's market and its two timeframes.
PHANTOM_HEADLINE_FORMAT = "{symbol} {primary} with phantom {phantom}"
PHANTOM_PANEL_LABEL_FORMAT = "{primary} with phantom {phantom}"
PHANTOM_PANEL_TOOLTIP_FORMAT = (
    "The Indicator Voting Panel of {symbol}, at the bot's timeframe and at its "
    "phantom's."
)
PHANTOM_READ_FORMAT = "{timeframe} Comp {comp} Conf {conf}"
PHANTOM_CONF_FORMAT = "{value:.0%}"
PHANTOM_PART_JOIN = " · "
PHANTOM_GATES_NAME_FORMAT = "{timeframe} gates"
PHANTOM_POSITION_NAME_FORMAT = "{timeframe} position"
PHANTOM_NOT_READ_TEXT = "the phantom has not read yet."
```

A click on the entry opens two grids. The first is the Indicator Voting Panel, with one row for each timeframe. The second is the eighteen gate lights, with the scrum bank's ten above the fold bank's eight, and one row for each timeframe. Each light takes the colour the History tab gives it.

Code: `src/gui/main_tabs/market_inspector_surface.py, in lights_panel`; `src/trading/gate_vocabulary.py, in gate_light_row`

The bot's row comes from its last tick, and the phantom's row comes from the phantom's last read. On each pass of its loop, the phantom runs both of the bot's gate chains over the candles it read, at the bot's own settings. That reading is the gate scan of the ATA-SMP section, run at the phantom's timeframe. Its band, FIRE and zone timing lights follow the scan's rules. MID does not block, because a phantom holds no lock of its own.

Code: `src/trading/phantom_balance.py, in PhantomBot._tick`; `src/trading/ata_gate_scan.py, in timeframe_gates`; `src/trading/ata_gate_scan.py, in PHANTOM_LOCKED`

```python
        self.last_gates = timeframe_gates(
            self.symbol, self.timeframe, candles, summary, self.settings
        )
```

The phantom's reading changes no trade. The bot reads a phantom only through its vote summary and its lock list.

Code: `src/trading/phantom_balance.py, in TimeframeCoordinator.get_higher_tf_bias`

```python
        higher = [p for p in registered if p.rank > base_rank and p.last_summary]
```

A longer timeframe reads the market, not the position. Five gates read the position: TGT, INT and OTD on the scrum side, and CEIL and OTD on the fold side. They do not run at the phantom read, so their lights stay dark, and the entry names them under the grid. The bot's own row holds those five.

Code: `src/trading/ata_gate_scan.py, in POSITION_BOUND_GATES`; `src/gui/main_tabs/market_inspector_surface.py, in PHANTOM_NOT_RUN_FORMAT`

```python
PHANTOM_NOT_RUN_FORMAT = (
    "Scrum {scrum} and Fold {fold} did not run. They read the bot's position, "
    "at {primary}."
)
```

The zone draws from these pieces.

Code: `src/gui/main_tabs/market_inspector_surface.py, in phantom_entry`

| Piece | Code |
| ----- | ---- |
| the bots the zone reads | `src/gui/main_tabs/market_inspector_surface.py, in phantom_fleet` |
| the one phantom timeframe a bot runs | `src/trading/phantom_balance.py, in one_active_phantom_timeframe` |
| the bot's own lights | `src/trading/scrumming/snapshots.py, in state_reading` |
| the phantom's lights | `src/trading/ata_gate_scan.py, in scan_reading` |
| the gate sentence | `src/trading/scrumming/snapshots.py, in bank_text` |
| Comp for each row | `src/trading/ata_gate_scan.py, in composite_rows` |
| the gate light grid | `src/gui/main_tabs/market_inspector_surface.py, in lights_panel` |

## The asset logo library

Each asset's mark is a small picture kept on disk. The library holds one folder for each asset class, with one folder for each sector inside it. The operator fills the library with a command run by hand. Making a bot reads the library and never fetches a picture.

Code: `src/trading/logo_library.py, in library_folder`; `src/core/asset_logos.py, in LOGO_CACHE_DIR`

```python
def library_folder(asset_class: Any, sector: Any = "") -> str:
    """``asset_class`` over ``sector`` as a ``kept_folder`` path, the class alone for an untagged asset."""
    return kept_folder(f"{asset_class}/{sector}")
```

An asset with no sector tag sits in its class folder, and the fill guesses no sector. Each character in a folder name other than a letter or a digit becomes a hyphen, the rule a file name follows too. A folder name is in lower case, and a sector named with a space becomes one hyphenated folder.

Code: `src/core/asset_logos.py, in kept_folder`

The library covers every asset the recorded exchanges list and every asset the asset maps hold. The maps hold 47 stock rows, 28 currency pairs and 14 commodity rows. The crypto assets come from the exchanges' recorded market lists, so their count moves as an exchange lists markets.

Code: `src/trading/logo_library.py, in library_targets`; `src/trading/ata_asset_maps.py, in MAPS`

The fill takes its asset list from the market rules already recorded for each exchange, not from a new exchange read. It asks no exchange or broker anything while it fills.

Code: `src/trading/logo_library.py, in venue_bases`

```python
def venue_bases(document: Optional[dict] = None) -> tuple[str, ...]:
    """Every base asset the recorded venues list, sorted, each folded by ``underlying_base``."""
    held = document if document is not None else load_document()
    raw: set[str] = set()
    for markets in held.values():
        if not isinstance(markets, dict):
            continue
        for symbol in markets:
            base = str(symbol).split("/")[0].split(":")[0].strip().upper()
            if base:
                raw.add(base)
    return tuple(sorted({underlying_base(one, raw) for one in raw}))
```

Some exchanges list a contract on a multiple of an asset, such as 1000 units in one contract. The fill folds such a name back onto the asset only when the rest of the name is an asset some source already lists. The fill shortens no name on a guess.

Code: `src/trading/logo_library.py, in underlying_base`

| The exchange lists | Filed as | When | Code |
| ------------------ | -------- | ---- | ---- |
| 1000 and the code of a recorded crypto asset | that code | the asset is recorded | `src/trading/logo_library.py, in underlying_base` |
| 1000MOG | MOG | MOG is a recorded asset | `src/trading/logo_library.py, in underlying_base` |
| 1000SHIB | SHIB | SHIB is a recorded asset | `src/trading/logo_library.py, in underlying_base` |
| 00 | 00 | nothing is left after the digits | `src/trading/logo_library.py, in underlying_base` |
| 1INCH | 1INCH | INCH is not a recorded asset | `src/trading/logo_library.py, in underlying_base` |
| 2Z | 2Z | Z is not a recorded asset | `src/trading/logo_library.py, in underlying_base` |

Nothing in the running program starts the fill. The operator runs it by hand with the first command below. The second lists the assets the library covers and the folders they fall under, and reads nothing.

Code: `src/trading/logo_library.py, in main`

```
python -m src.trading.logo_library --reads 40
python -m src.trading.logo_library --list
```

The fill refuses while the application runs and holds its lock on the runtime folder. The fill command asks for the lock before it reads anything. While the application holds the lock, the command reads nothing, writes nothing, prints the refusal and stops. The listing command asks for no lock. It reads the recorded market lists and the file of unresolved assets, and it writes nothing.

Code: `src/trading/logo_library.py, in main`; `src/trading/logo_library.py, in held_refusal`

```python
def held_refusal(config_dir: Optional[Path] = None) -> str:
    """``TRADING_REFUSAL`` while ``lock_is_held`` on ``config_dir`` or ``runtime_dir``, else empty."""
    directory = Path(config_dir) if config_dir else runtime_dir()
    if not lock_is_held(directory):
        return ""
    logger.warning(FILL_REFUSED_LOG, TRADING_REFUSAL)
    return TRADING_REFUSAL
```

Before the fill, the command runs a coin lookup for every crypto asset. The lookup runs when no coin index file exists yet, when the operator passes `--coin-index`, or when the operator names a project with `--name`. The fill asks for the lock again before its first read, so an application that starts during the lookup still stops the fill.

Code: `src/trading/logo_library.py, in main`; `src/trading/logo_library.py, in build_coin_index`; `src/trading/logo_library.py, in fill_library`

The fill keeps 0.5 seconds between two reads, the figure the market scan keeps for a host that publishes no limit. After a refusal for rate it holds 60 seconds. The coin lookup keeps 8 seconds between its reads and holds 70 seconds after a refusal.

Code: `src/trading/logo_library.py, in LOGO_PACE_S`; `src/trading/logo_library.py, in COIN_API_PACE_S`

```python
COIN_API_HOST = "coin-api"
COIN_API_PACE_S = 8.0
COIN_API_HOLD_S = 70.0
COIN_API_TRIES = 4
```

A run may read at most 40 addresses unless the operator names another figure. A run that stops keeps the marks it saved, and writes the assets that resolved nothing to a file beside them. The next run reads only what is left.

Code: `src/trading/logo_library.py, in DEFAULT_READ_LIMIT`; `src/trading/logo_library.py, in write_unresolved`

```python
UNRESOLVED_NAME = "unresolved.json"
```

The fill skips every asset that file names. A later coin lookup takes a crypto asset off the file once the coin data names its picture. The next fill then reads that asset again.

Code: `src/trading/logo_library.py, in fill_library`; `src/trading/logo_library.py, in _clear_unresolved`

A saved picture holds at least 100 bytes. Each read waits at most 10 seconds, and a run that has read every address it was allowed stops at once.

Code: `src/core/asset_logos.py, in LOGO_TIMEOUT_S`; `src/core/asset_logos.py, in LogoBudgetSpent`

```python
MIN_LOGO_BYTES = 100

LOGO_TIMEOUT_S = 10.0
LOGO_USER_AGENT = "Acervator"
```

### Where a mark is looked for

A crypto asset's mark takes two reads. The first names every coin and its id, and the second names the picture each id serves. Neither read goes to an exchange, and neither needs a key.

Code: `src/exchange/crypto_assets.py, in COIN_LIST_URL`; `src/exchange/crypto_assets.py, in COIN_MARKETS_URL`

```python
COIN_LIST_URL = "https://api.coingecko.com/api/v3/coins/list"
COIN_MARKETS_URL = (
    "https://api.coingecko.com/api/v3/coins/markets"
    "?vs_currency=usd&per_page={size}&page=1&ids={ids}"
)
```

Two or more coins can carry one ticker. The lookup then picks a coin by the project name on record first. Next it takes the only coin with a market rank, and last a coin whose rank is ten times better than the next one's. The lookup writes down a ticker it cannot settle, with its candidates and no address.

Code: `src/trading/logo_library.py, in choose_coin`; `src/trading/logo_library.py, in COIN_RANK_MARGIN`

```python
COIN_RANK_MARGIN = 10.0
```

A ticker is not a coin id, so an address built from a ticker is a guess. The asset records ask that address last. It answers a web page rather than a picture, so the fill refuses its body. A ticker the coin lookup could not settle gets no address at all.

Code: `src/exchange/crypto_assets.py, in AssetManager.logo_candidates`; `src/exchange/crypto_assets.py, in SYMBOL_ICON_URL`

```python
SYMBOL_ICON_URL = "https://www.cryptocompare.com/media/img/cc_icons/{symbol}.png"
```

The fill reads every other asset's mark from its organisation's own website. The asset maps name that site: the company behind a stock, the issuer behind a fund share, and the central bank behind a currency. The fill asks the two standard places a site keeps its icon. When neither answers a picture, it reads the site's own page and asks for the icons that page declares. Last, it asks for the page's share image. The fill asks no third party and holds no key, and nothing has to show on the screen.

Code: `src/trading/ata_asset_maps.py, in ORGANISATION_SITES`; `src/trading/ata_asset_maps.py, in ORGANISATION_ICON_FORMATS`; `src/core/asset_logos.py, in LogoCache.resolve`

```python
ORGANISATION_ICON_FORMATS: tuple[str, ...] = (
    "https://{domain}/apple-touch-icon.png",
    "https://{domain}/favicon.ico",
)
```

The share image is the picture a page names to show when the page is shared. The match ignores letter case, so a site that answers its own page at every icon address still gives one picture.

Code: `src/core/asset_logos.py, in SHARE_IMAGE_TAG`; `src/core/asset_logos.py, in declared_share_image`

```python
SHARE_IMAGE_TAG = re.compile(
    rb"""<meta\b[^>]*\b(?:property|name)\s*=\s*["'](?:og:image|twitter:image)["']"""
    rb"""[^>]*\bcontent\s*=\s*["']([^"']+)["']""",
    re.IGNORECASE,
)
```

The icons a page declares come from its own link tags, each made whole against the page's address.

Code: `src/core/asset_logos.py, in declared_icons`

```python
def declared_icons(page_url: str, body: bytes) -> tuple[str, ...]:
    """Every icon address ``body``'s own link tags declare, absolute against ``page_url``."""
```

A listing whose organisation the map does not name reads nothing, and the fill records the reason. A metal quote has no issuer, and a company that no longer trades publishes no mark.

Code: `src/trading/ata_asset_maps.py, in logo_absence`; `src/trading/ata_asset_maps.py, in asset_logo`

No logo read reaches a trading exchange's own website.

Code: `src/trading/ata_asset_maps.py, in VENUE_DOMAINS`

```python
VENUE_DOMAINS: frozenset[str] = frozenset({"coinbase.com", "sofi.com"})
```

A saved body must be a picture. The check reads the body's first bytes, not its length, so a web page never passes as a picture. A body passes when it starts like a PNG, JPEG, GIF, ICO or WebP picture, or holds an SVG tag. The check refuses a BMP picture.

Code: `src/core/asset_logos.py, in image_extension`; `src/core/asset_logos.py, in IMAGE_SIGNATURES`

```python
IMAGE_SIGNATURES: tuple[tuple[bytes, str], ...] = (
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"\xff\xd8\xff", "jpg"),
    (b"GIF87a", "gif"),
    (b"GIF89a", "gif"),
    (b"\x00\x00\x01\x00", "ico"),
)
```

The file name comes from the symbol, in upper case, with each character other than a letter or a digit turned into a hyphen. A currency pair is saved under a hyphenated name.

Code: `src/core/asset_logos.py, in kept_name`

```python
def kept_name(symbol: str) -> str:
    """``symbol`` as the file name stem a kept logo takes, every other character ``KEPT_NAME_GAP``."""
    text = str(symbol).strip().upper()
    return "".join(
        one if one.isascii() and one.isalnum() else KEPT_NAME_GAP for one in text
    )
```

The program reads a mark back by its symbol alone, at any depth in the library. The bot list and the Bot Wizards need no knowledge of the folders.

Code: `src/core/asset_logos.py, in LogoCache.kept_path`

### What the library holds

The library on disk holds 434 marks in 25 folders. Crypto keeps 274 of its marks in its own folder and 88 more in 18 sector folders.

Code: `src/trading/logo_library.py, in library_folder`; `src/trading/logo_library.py, in read_unresolved`

| Class | Folders | Marks kept | Recorded as resolving nothing | Code |
| ----- | ------- | ---------- | ----------------------------- | ---- |
| crypto | 19 | 362 | 87 | `src/trading/logo_library.py, in fill_library` |
| stocks | 1 | 38 | 9 | `src/trading/logo_library.py, in fill_library` |
| forex | 2 | 24 | 4 | `src/trading/logo_library.py, in fill_library` |
| commodities | 3 | 10 | 4 | `src/trading/logo_library.py, in fill_library` |
| total | 25 | 434 | 104 | `src/trading/logo_library.py, in fill_library` |

The 434 marks take 7,455,763 bytes. They are 311 PNG, 82 JPEG, 37 ICO and 4 WebP files, from 660 bytes to 118,236 bytes. They carry 395 different pictures, because 54 of the marks share 15 pictures. A fund share carries its issuer's mark, so funds from one issuer share one picture. A currency pair carries its central bank's mark, so the pairs of one currency share one picture.

Code: `src/trading/ata_asset_maps.py, in organisation_site`; `src/core/asset_logos.py, in LogoCache._keep`

Seven reasons cover every asset that resolves nothing.

Code: `src/trading/logo_library.py, in fill_library`

| Reason | Assets | Code |
| ------ | ------ | ---- |
| several coins carry the ticker at comparable market rank | 64 | `src/trading/logo_library.py, in COIN_AMBIGUOUS_REASON` |
| no coin record carries the ticker, or its name | 22 | `src/trading/logo_library.py, in COIN_ABSENT_REASON` |
| every address answered something that is not a picture | 7 | `src/core/asset_logos.py, in NO_ANSWER_REASON` |
| the company no longer trades | 4 | `src/trading/ata_asset_maps.py, in NO_COMPANY_REASON` |
| a metal quote with no issuer | 4 | `src/trading/ata_asset_maps.py, in NO_ISSUER_REASON` |
| the website belongs to a trading exchange | 2 | `src/trading/ata_asset_maps.py, in VENUE_DOMAIN_REASON` |
| several coins carry the ticker and none carries a market rank | 1 | `src/trading/logo_library.py, in COIN_UNRANKED_REASON` |

The 22 with no coin record are exchange index and derivative products. 43 of the 47 stock rows name their company's website. Two of those sites are trading exchanges, so 41 stock rows hold an address the fill reads a mark from. Four organisations refuse this program's own user agent, and one serves a certificate this machine cannot verify. The fill loosens nothing to reach any of them.

Code: `src/trading/ata_asset_maps.py, in logo_candidates`; `src/core/asset_logos.py, in LOGO_USER_AGENT`

### Opening an asset's own organisation

A click on a mark in the bot list opens the asset's own website in the browser. The bot list opens an https address with a host named, and nothing else. Every address offered for opening passes one check first, the check the program's guarded fetch uses. A refused address becomes an empty one that carries the reason. Some schemes open a local file or run a script instead of visiting a site, and an asset's address comes from outside this program.

Code: `src/gui/main_tabs/bot_status_table_surface.py, in opening_refusal`; `src/core/safe_url.py, in openable_url`

```python
def openable_url(
    url: object,
    allowed_schemes: Optional[Iterable[str]] = None,
) -> tuple[str, str]:
```

The file, javascript, vbscript and data schemes open nothing. An empty address answers that no address is known.

Code: `src/core/safe_url.py, in DEFAULT_ALLOWED_SCHEMES`; `src/core/safe_url.py, in NO_ADDRESS_REASON`

Every caller reads that reason. A mark whose address is refused says so on its own tooltip and writes the same line to the log. The coin index records the refusal against its ticker. The tooltip then tells a refused address apart from an asset that never had one.

Code: `src/gui/main_tabs/bot_status_table_surface.py, in organisation_address`; `src/gui/main_tabs/bot_status_table_surface.py, in REFUSED_ORGANISATION_TIP_FORMAT`; `src/trading/logo_library.py, in coin_site_answer`

### Where a mark is drawn

Every mark the program draws comes from the library through one of two readers, and neither reader fetches. The bot list draws a 32-pixel mark in its first column, in both builds. A row with no mark shows its symbol as text.

Code: `src/gui/main_tabs/bot_status_table_surface.py, in kept_logo_path`; `src/gui/main_tabs/bot_status_table_surface.py, in logo_cell`

```python
#: The size the first column draws a kept logo at, and the row that fits it.
LOGO_SIZE_PX = 32
#: The room a row keeps above and below its content, ``PM_FocusFrameVMargin``.
ROW_LOGO_MARGIN_PX = 2
ROW_HEIGHT_PX = LOGO_SIZE_PX + 2 * ROW_LOGO_MARGIN_PX
```

The three Bot Wizards draw a mark beside each market, one each for Live, Paper and the Simulator. The Qt Extractor bot table draws one too, and the Paper and Simulator Extractor tables draw through it. Each of these draws the kept file, or a lettered disc in the asset's colour where none is kept. The React Extractor tables draw the lettered disc alone.

Code: `src/gui/bot_wizard.py, in _get_coin_icon`; `src/gui/paper/paper_bot_wizard.py`; `src/gui/simulator/sim_bot_wizard.py`; `src/gui/widgets/extractor_bot_table.py, in ExtractorBotTable`; `src/gui/web/extractor_bot_table.js, in CoinDisc`

```python
#: One reader over the logo library; ``resolve`` is never called, so a wizard row
#: draws the kept file or the lettered disc and never waits on a network read.
KEPT_LOGOS = LogoCache()
```

6 of the 434 marks offer only 16 pixels, because their own source serves a 16-pixel icon. Those six draw at their own size in both builds. None of the kept pictures enters the repository, because git ignores the library folder.

Code: `src/gui/widgets/bot_status_table.py, in BotStatusTable._logo_icon`; `src/gui/web/bot_status_table.js, in AssetLogo`; `.gitignore`

## What the emitters write

Each row below is a record the Inspector writes as it works. The rows travel on two channels. The two Refresh topics go out on the program's event bus, and a declared contract names the fields each one carries. The ATA-SMP topics are pins of the emitter network, and each pin writes only when its event happens. The network expects no steady beat from these pins, so a quiet pin is not reported as a fault.

Code: `src/core/emit_contracts.py, in CONTRACTS`; `src/core/signal_contract.py, in _TOGGLE_PINS`; `src/core/signal_contract.py, in cadence_verdict`

| Topic | Written | Carries | Code |
| ----- | ------- | ------- | ---- |
| `market_inspector.scan_started` | once per Refresh | whether it was forced, the connection count, the active markets | `src/gui/main_tabs/market_inspector_surface.py, in SCAN_STARTED_TOPIC` |
| `market_inspector.scan_finished` | once per Refresh | market count, duration, signals, pairs, source, error | `src/gui/main_tabs/market_inspector_surface.py, in SCAN_FINISHED_TOPIC` |
| `inspector.ata.scan_pressed` | once per press | whether a scan thread started, against True | `src/gui/main_tabs/market_inspector_surface.py, in SCAN_PRESSED_PIN` |
| `inspector.ata.scan_started` | once per press | the thread's name, against the scan thread's name | `src/gui/main_tabs/market_inspector_surface.py, in SCAN_STARTED_PIN` |
| `inspector.ata.market_read` | once per market read | the candle count, against the vote floor | `src/gui/main_tabs/market_inspector_surface.py, in MARKET_READ_PIN` |
| `inspector.ata.scan_finished` | once per press | markets read, against markets listed | `src/gui/main_tabs/market_inspector_surface.py, in SCAN_FINISHED_PIN` |
| `inspector.ata.volume_order` | once per class read | markets with a volume figure, against markets listed | `src/gui/main_tabs/market_inspector_surface.py, in VOLUME_ORDER_PIN` |
| `inspector.ata.hit` | once per hit | the running count, against the target | `src/trading/ata_spm.py, in HIT_PIN` |
| `inspector.ata.ticker_resolved` | once per press with text typed | the class the text landed in, against the class chosen | `src/trading/ata_spm.py, in TICKER_RESOLVED_PIN` |
| `inspector.scan.progress` | every ten markets and at the end | class, read, total, hits | `src/gui/main_tabs/market_inspector_surface.py, in SCAN_PROGRESS_PIN` |
| `inspector.scan.list_source` | once per list read | class, source, count, the names not trading | `src/gui/main_tabs/market_inspector_surface.py, in LIST_SOURCE_PIN` |
| `inspector.ata.candidate` | once per new bucket entry | whether the image is on disk | `src/trading/ata_spm_push.py, in CANDIDATE_PIN` |
| `inspector.ata.image_size` | once per venue folder image | the written size, against the row's size | `src/trading/ata_venue_folders.py, in IMAGE_SIZE_PIN` |
| `inspector.ata.handoff` | once per post a press took | venue, route, outcome, destination | `src/trading/ata_spm_push.py, in HANDOFF_PIN` |
| `inspector.ata.sent` | once per request | venue, symbol, timeframe, status, message id, elapsed | `src/trading/ata_spm_send.py, in SENT_PIN` |
| `inspector.ata.chime` | once per chime | its cause, the hits it covers, whether the player took it | `src/gui/market_inspector.py, in CHIME_PIN` |
| `inspector.ata.follow_up_read` | once per read | candles counted, against candles the clock says have closed | `src/trading/ata_spm_push.py, in FOLLOW_UP_READ_PIN` |

One constant names each topic, so a topic and its writer cannot drift apart.

Code: `src/gui/main_tabs/market_inspector_surface.py, in SCAN_PRESSED_PIN`

```python
#: The pins one Scan Now press leaves on the signal handler, in order;
#: ``ata_spm.HIT_PIN`` sits between the order and the end.
SCAN_PRESSED_PIN = "inspector.ata.scan_pressed"
SCAN_STARTED_PIN = "inspector.ata.scan_started"
VOLUME_ORDER_PIN = "inspector.ata.volume_order"
MARKET_READ_PIN = "inspector.ata.market_read"
SCAN_FINISHED_PIN = "inspector.ata.scan_finished"
```

## Bridge

The bridge is how the Electron desktop shell asks the Python side of the program for a screen. The shell names a method, and the Python side answers with the screen's contents as plain values.

Code: `src/core/desktop_bridge.py, in build_registry`; `src/core/desktop_bridge.py, in serve`

Three methods serve this screen, and each page script names the method it asks.

Code: `src/core/desktop_bridge.py, in build_registry`

| Bridge method | Serves | Code |
| ------------- | ------ | ---- |
| `market_inspector.state` | the whole Market Inspector screen: its six zones, its controls and its settings | `src/gui/main_tabs/market_inspector_surface.py, in view_model` |
| `market_inspector_tab.state` | the Market Inspector tab of the Live Bot Settings window, for one bot | `src/gui/main_tabs/market_inspector_tab_surface.py, in view_model` |
| `market_inspector_topologies.state` | the Bot Swarm Topologies pane | `src/gui/main_tabs/market_inspector_topologies_surface.py, in view_model` |

The two builds draw the screen from these pieces.

Code: `src/gui/market_inspector.py, in MarketInspectorTab`; `src/gui/main_tabs/market_inspector_surface.py, in MarketInspectorScreenModel`

| Piece | What it is | Code |
| ----- | ---------- | ---- |
| the Qt tab | the Qt widgets and the zone steppers | `src/gui/market_inspector.py, in MarketInspectorTab` |
| the screen model | the same screen as plain values, which the React tab and the shell draw | `src/gui/main_tabs/market_inspector_surface.py, in MarketInspectorScreenModel` |
| the ATA-SMP settings | the six settings, the credential vault and the sign-in route, held by each build's push board | `src/trading/ata_spm_push.py, in AtaSpmSettings` |
| a sector scan | one sector's or one market's walk, and its result | `src/trading/ata_spm.py, in SectorScan` |
| a sign-in session | one sign-in's listener, its state value and its transport | `src/trading/ata_spm_signin.py, in SignInSession` |
| the page's own parts | the Scan Now button, the post chart, the timer tiles, a tile's close and the zone counter, drawn from the ATA-SMP part of the payload | `src/gui/web/market_inspector.js, in ScanNowButton`; `src/gui/main_tabs/market_inspector_surface.py, in ata_spm_skin` |
| the pane width page | the Qt page that hands its own width to its rows | `src/gui/market_inspector.py, in PaneWidthPage` |

When the operator moves the edge between the two halves, the Qt page hands its new width to its rows. The button row and the settings rows then stay inside their zone.

Now: the settings pages hand their width to their grids. Each wrapped row, the stepper rows among them, lays its lines again at its own new width.

Code: `src/gui/market_inspector.py, in PaneWidthPage.resizeEvent`; `src/gui/market_inspector.py, in WrapRow.resizeEvent`

```python
        def resizeEvent(self, event):  # noqa: N802 - Qt event name
            """Re-lay every grid on the page at the width the pane now gives."""
            super().resizeEvent(event)
            self._relay(self.width())
```

When a zone takes an old label, chart box or button off the screen, it hides it first and then removes it. A removed piece never shows on its own, so no stray window opens over the tab.

Code: `src/gui/market_inspector.py, in ProposalStepper._show_lines`; `src/gui/market_inspector.py, in ProposalStepper._drop_panel_box`; `src/gui/market_inspector.py, in ProposalStepper._show_actions`

```python
        def _drop_panel_box(self, held: list) -> None:
            """Take one panel's box off the entry, hidden before it is reparented."""
            box = held[0]
            box.hide()
            self.panel_box.removeWidget(box)
            box.setParent(None)
            box.deleteLater()
```

The tab builder hands the Inspector the Live tab's Trading Gate Activity pane, and each scan phase line goes there.

Code: `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._wire_ata_activity_log`

```python
    def _wire_ata_activity_log(self, inspector: Any) -> None:
        """Point ``inspector``'s scan phase lines at the Live tab's ``StatusLog``.

        The Live tab is built first, so ``_status_log`` is the pane every
        other Trading Gate Activity writer already calls.
        """
        pane = getattr(self, "_status_log", None)
        if pane is None or not hasattr(inspector, "set_activity_log"):
            logger.debug(
                "no Trading Gate Activity pane; ATA-SPM phase lines reach the log only"
            )
            return
        inspector.set_activity_log(pane.log)
```

The main window gathers the detectors' input each time the proposals pane asks. One function turns the pane into the values all three hosts draw. A finished scan's posts fill the Ready to Send bucket, beside the calls a confirmation timer still watches. A scan votes on one market and one timeframe at a time. When the exchange serves no weekly size, a Refresh builds its weekly candles from daily ones, one row for each calendar week.

Code: `src/gui/main_window.py, in MainWindow._build_topology_proposals`; `src/gui/main_tabs/market_inspector_topologies_surface.py, in pane_view`; `src/trading/ata_spm_push.py, in PushBoard.load_run`; `src/trading/ata_spm.py, in _vote_one`; `src/exchange/market_inspector_fetcher.py, in weekly_rows_from_daily`

### Which model answers, by host

Two kinds of host draw this screen, and each reads a model of its own.

Code: `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._build_market_inspector_tab`; `src/gui/main_tabs/market_inspector_surface.py, in pane_model`

| Host | The model it reads | Connected to the exchanges by | Code |
| ---- | ------------------ | ----------------------------- | ---- |
| the program's own window, in both builds | the tab's own model | the tab builder | `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._build_market_inspector_tab` |
| the Electron shell | the one screen model the bridge keeps between calls | nothing | `src/gui/main_tabs/market_inspector_surface.py, in pane_model` |

The tab builder is the only caller that connects the tab to the exchanges. The React tab grows out of the Qt tab and keeps that connection, so the one call connects both builds.

Code: `src/gui/market_inspector.py, in MarketInspectorTab.set_exchange_source`; `src/gui/react_market_inspector_tab.py, in MarketInspectorReactTab`

The React tab asks no bridge method. Its page writes each press as one console line, and the tab reads that line and runs the press itself. A Refresh press starts the fetch the React tab keeps from the Qt tab, with the tab's own exchange connection and scheduler.

Code: `src/gui/react_market_inspector_tab.py, in HOST_SCRIPT`; `src/gui/react_market_inspector_tab.py, in MarketInspectorPage.javaScriptConsoleMessage`; `src/gui/react_market_inspector_tab.py, in MarketInspectorReactTab.run_action`

```mermaid
flowchart LR
    press["Refresh pressed on the page"] --> line["the page writes one console line"]
    line --> read["the tab reads the line"]
    read --> fetch["the tab starts the fetch"]
    fetch --> rows["the scan's rows land in the tab's model"]
    rows --> push["the tab sends the whole screen to the page"]
    push --> page["the page draws it again"]
```

The scan's rows come back as a push, never as an answer to the press. The tab writes them into its own model and sends the whole screen to the page.

Code: `src/gui/react_market_inspector_tab.py, in MarketInspectorReactTab.push`; `src/gui/react_market_inspector_tab.py, in screen_push_script`

```python
def screen_push_script(model: dict) -> str:
    """The JS that hands ``model`` to the screen and reseats the pane."""
    return (
        "window.acervatorMarketInspector.setTab("
        + json.dumps(model, ensure_ascii=True)
        + ");window.acervatorMountTopologies();"
    )
```

The Bot Swarm Topologies pane goes to the page as a payload of its own. The React tab builds it from the pane's own model, so that pane draws from neither model in the table above.

Code: `src/gui/react_market_inspector_tab.py, in TopologiesPaneHost.view_model`; `src/gui/react_market_inspector_tab.py, in topology_push_script`

In the shell, the page asks for `market_inspector.state` itself, when it loads and on each press. That needs a host that supplies the bridge. The Electron shell supplies one, and the Qt web view does not.

Code: `src/gui/web/market_inspector.js, in loadScreen`; `src/gui/web/market_inspector.js, in acervatorMarketInspectorAction`

The page's own press function routes Scan Now, Scan All, the zone arrows and entries, the ticker field, and the Sector and Sub-sector buttons with their arrows. It also routes the timeframe buttons, a timer tile's close, the Ready to Send buttons, the credential fields and the settings. It has no branch for Refresh, so a Refresh press in the shell asks the bridge for nothing.

Code: `src/gui/web/market_inspector.js, in acervatorMarketInspectorAction`

### What a Refresh publishes about the connectors

A Refresh hands the scheduler the reads of every venue the crypto Sector reads. Each venue's reads come through its signed-in connection where one is held, and through its public reads where none is. The screen model keeps that same handoff in its list of scheduled fetches, and the published payload carries plain values in its place.

Code: `src/gui/main_tabs/market_inspector_surface.py, in MarketInspectorScreenModel.start_fetch`; `src/exchange/public_market.py, in venue_reader`; `src/gui/main_tabs/market_inspector_surface.py, in MarketInspectorScreenModel.fetch_call`

```python
    def fetch_call(self, reads: dict, force: bool) -> list:
        """What the screen hands the scheduler."""
        found = [reads, bool(force)]
        self.scheduled.append(found)
        return found
```

Each scheduled fetch publishes as one pair, the exchange's name and whether it is signed in, then the force flag. The name is the connection's own exchange id, or the name it was filed under when it answers none. A signed-in exchange draws as `[[["binance", true]], false]`.

Code: `src/gui/main_tabs/market_inspector_surface.py, in connector_states`; `src/gui/main_tabs/market_inspector_surface.py, in scheduled_fetch`

```python
def scheduled_fetch(found: Any) -> list:
    """One entry of ``MarketInspectorScreenModel.scheduled`` as published values.

    ``connector_states`` stands in for the live connector dictionary
    ``fetch_call`` holds, and every flag beside it publishes as a bool.
    """
    entry = list(found or [])
    if not entry:
        return []
    return [connector_states(entry[0])] + [bool(one) for one in entry[1:]]
```

| The screen reads | From | Code |
| ---------------- | ---- | ---- |
| the exchange's name | its exchange id, which every exchange connection declares | `src/exchange/base.py, in ExchangeInterface.exchange_id` |
| whether it is signed in | its connected state | `src/exchange/base.py, in ExchangeInterface.is_connected` |

No live object reaches the payload. The page checks only that the scheduled list is a list, and reads no entry in it.

Code: `src/gui/web/market_inspector.js, in checkShapes`

### A payload the bridge cannot write

The bridge writes each answer as one line of JSON text. When JSON has no way to write a value, the bridge writes a note in its place, so the rest of the answer still arrives.

Code: `src/core/desktop_bridge.py, in encode_frame`; `src/core/desktop_bridge.py, in json_writable`

```python
def json_writable(payload: Any) -> Any:
    """Return ``payload`` with every value ``json.dumps`` cannot write replaced.

    ``nan``, ``inf`` and ``-inf`` answer null, a value whose type has no
    encoder answers ``UNWRITABLE_FORMAT`` over that type's own name, and
    a dict key is replaced on the same terms as a value.
    """
    if isinstance(payload, dict):
        return {json_writable(k): json_writable(v) for k, v in payload.items()}
    if isinstance(payload, (list, tuple)):
        return [json_writable(one) for one in payload]
    if isinstance(payload, float) and not math.isfinite(payload):
        return None
    if isinstance(payload, WRITABLE_TYPES):
        return payload
    return UNWRITABLE_FORMAT.format(kind=type(payload).__name__)
```

| The answer holds | What is written | Code |
| ---------------- | --------------- | ---- |
| `nan`, `inf` or `-inf` | `null` in that field | `src/core/desktop_bridge.py, in json_writable` |
| a value whose type has no encoder | `<unwritable TypeName>` in that field | `src/core/desktop_bridge.py, in UNWRITABLE_FORMAT` |
| a circular reference | an error answer that carries the request's own id | `src/core/desktop_bridge.py, in unwritable_text` |

The encoder catches each of the three errors the JSON writer raises, logs the error's type and message, and writes a line for it. The desktop shell always has a line to read, and the screen answers instead of going silent.

Code: `src/core/desktop_bridge.py, in encode_frame`; `src/core/desktop_bridge.py, in UNWRITABLE_FRAME_LOG`

The story of the whole screen is on [the tabs page](../08-tabs.md). The tab index is on [the subsystem README](README.md).

Code: `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._build_market_inspector_tab`
