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

A click on the entry opens it. An open entry adds four lines: the test, the window, the result, and why the entry is there. Every zone's open entry takes the same height, whatever buttons it carries.

Code: `src/gui/main_tabs/market_inspector_surface.py, in DETAIL_TEST_NAME`; `src/gui/main_tabs/market_inspector_surface.py, in zone_view`

```python
DETAIL_TEST_NAME = "Test"
DETAIL_WINDOW_NAME = "Window"
DETAIL_RESULT_NAME = "Result"
DETAIL_REASON_NAME = "Why it is here"
```

None of the four lines shows a name with nothing beside it. For a pair that passed, "Why it is here" names the limit the result cleared. For a pair that did not pass, it names the limit it missed. That limit is the p-value above the significance, the trace statistic short of its critical value, or both. "Result" names the statistic. A test that did not run has no statistic and no reason. Both lines then show a dash, the mark this tab shows for any figure it cannot state.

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
| ATA-SMP | "No sector added. Name one and press Scan Now." | `src/gui/main_tabs/market_inspector_surface.py, in ATA_SPM_NO_SECTOR_TEXT` |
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

The Opposing Trades zone carries a filter row at its top. The row holds the Refresh button, the "Include active markets" checkbox and a status line. Refresh reads the daily and weekly candles of the 100 markets with the most 24-hour trading volume on the named exchange. It always reads the markets a bot already trades as well.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._build_ui`; `src/gui/web/market_inspector.js, in FilterRow`; `src/exchange/market_inspector_fetcher.py, in DEFAULT_TOP_N`

The checkbox starts with no tick. It decides whether the list of scored markets keeps the markets a bot already trades. Neither build draws that list, so the checkbox changes nothing on the screen. The scored markets reach the screen only as the counts on the Opposing Trades line. The pairs show one at a time in the Opposing Trades zone.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._shown_signals`; `src/gui/market_inspector.py, in MarketInspectorTab._fill_signal_rows`; `src/gui/main_tabs/market_inspector_surface.py, in SHOW_ACTIVE_TOOLTIP`

```python
def _fill_signal_rows(self, signals: list) -> None:
    """Take the scored signals; no widget on this tab draws one."""
    del signals
    self._render_empty_notes()
```

### The ATA-SMP control row

The ATA-SMP zone carries its controls above its entry. The first line holds the ticker field, the class box and the Exchange box. A note line sits under the field when the field has something to say. Below it, the Timeframe heading sits over the four timeframe buttons. The last line holds Scan Now, Scan All and Settings. The confirmation timer tiles fill the space to the right of the buttons.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._build_ata_row`; `src/gui/market_inspector.py, in MarketInspectorTab._build_scan_line`; `src/gui/main_tabs/market_inspector_surface.py, in TIMEFRAME_TITLE`

```python
TIMEFRAME_TITLE = "Timeframe"
TIMEFRAME_BOX_TOOLTIP_FORMAT = "Scan this sector on {label}."
```

From a tab 700 pixels wide upward, every control fits inside the zone, with no scroll bar. Each group of buttons breaks onto a new line at the count the pane's own width holds. The Qt window and the page ask the same function, so both builds wrap at one count.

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

Code: `src/gui/main_tabs/market_inspector_surface.py, in BUTTON_COLUMNS`

A ticked timeframe, a held venue credential and the chosen asset class are one state, and they take one look. The button fills with the theme's primary colour, with a 1-pixel border in the same colour. The field's own lines take one size in both builds.

Code: `src/gui/main_tabs/market_inspector_surface.py, in CHECKED_BUTTON_STYLE`; `src/gui/main_tabs/market_inspector_surface.py, in DETAIL_STYLE`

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

### The asset classes and their sectors

Six asset classes ship. The class box lists them by their keys: crypto, stocks, commodities, forex, indices and futures_perps, the Futures / Perps class. The class box and every scan read all six.

Code: `src/trading/ata_spm.py, in ASSET_CLASSES`; `src/gui/market_inspector.py, in MarketInspectorTab._build_ticker_line`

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

The Exchange box beside the class box names the one venue a scan and a Refresh read. It lists every venue that serves the class. It opens on the one connected venue that serves the class. It opens on no venue when no venue, or more than one, is connected.

Code: `src/gui/main_tabs/market_inspector_surface.py, in venue_choices`; `src/gui/main_tabs/market_inspector_surface.py, in default_scan_venue`

```python
def default_scan_venue(asset_class: Any, connectors: Any) -> str:
    """The one connected venue ``scan_venues`` offers for ``asset_class``,
    empty where none or several are connected."""
    offered = set(scan_venues(asset_class))
    held = sorted(str(one) for one in (connectors or {}) if str(one) in offered)
    return held[0] if len(held) == 1 else ""
```

The classes follow published standards. The S&P GSCI methodology makes commodities an asset class with sectors under it. ISO 10962, the CFI standard, sorts each product by its own form, so a future is a form and not a class.

Code: `src/trading/ata_asset_maps.py, in MAP_SOURCES`; `src/trading/ata_asset_maps.py, in FORM_SOURCE`

A Futures / Perps scan walks the venue's list of contract markets, because that class holds every contract on a crypto underlying. An Indices scan walks the same list for a contract on an index. The asset maps answer an empty set for a class they hold no entry for, as they do for crypto.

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

This table gives the sectors each class holds, and how many markets the shipped map lists in each. A press reads the crypto list and the stocks list instead. Crypto comes from the venue's own product list, and stocks from the screener. Those two counts move with the venue.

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

For commodities, the line reads "agriculture, livestock: 0 market(s) listed, no fund listed in dollars holds them, and this map carries no futures." For forex, it reads "exotic: 0 market(s) listed, no pair is named for this tier yet."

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
| a portfolio equity or a screener quote | `equity` | `src/trading/ata_asset_maps.py, in FORM_EQUITY` |
| a dated venue contract | `future` | `src/trading/ata_asset_maps.py, in FORM_FUTURE` |
| a perpetual venue contract | `perpetual` | `src/trading/ata_asset_maps.py, in FORM_PERPETUAL` |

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
    "Name one market to read on demand. Typing offers the tickers the "
    "sector menu beside it holds."
)
```

Each offer names its class and its form. It also says whether a bot can deploy there, and whether a bot can size a scrum on it. The field offers at most eight names. Names that start with the typed text come first, the chosen class first among them. Names that hold the text later in the name follow.

Code: `src/gui/main_tabs/market_inspector_surface.py, in ticker_offers`; `src/gui/main_tabs/market_inspector_surface.py, in TICKER_OFFER_FORMAT`

```python
#: The most matches one typed value offers, so a one-letter entry cannot fill
#: the row with names.
TICKER_MATCH_LIMIT = 8
#: What one offer reads on the completer and the page's list: the symbol
#: and the class that lists it.
TICKER_OFFER_FORMAT = "{symbol}  ({asset_class} · {form} · {deploy} · {tradeable})"
```

The crypto names come from the last ticker read of the venue the Exchange box names, with the shipped lists. The other classes offer the names their own lists hold.

Code: `src/gui/main_tabs/market_inspector_surface.py, in class_names`; `src/gui/main_tabs/market_inspector_surface.py, in venue_tickers`

The field folds the typed text to upper case and strips the outer spaces. A hyphen, an underscore or an inner space reads as a slash. The folded text is then matched against each class's names, the chosen class first.

Code: `src/gui/main_tabs/market_inspector_surface.py, in fold_ticker`; `src/gui/main_tabs/market_inspector_surface.py, in name_in`

```python
TICKER_SEPARATORS = ("-", "_", " ")
TICKER_JOIN = "/"
```

In this table, A15 stands for a crypto name the named venue lists.

Code: `src/gui/main_tabs/market_inspector_surface.py, in placements_of`; `src/gui/main_tabs/market_inspector_surface.py, in pair_base`

| Typed | Resolves to | Class | Code |
| ----- | ----------- | ----- | ---- |
| `a15`, `a15/usd`, `a15-usd`, `a15usd` | A15 on the exchange | crypto | `src/gui/main_tabs/market_inspector_surface.py, in pair_base` |
| `gld`, `gld/usd` | GLD on the chart venue | commodities | `src/gui/main_tabs/market_inspector_surface.py, in name_in` |
| `eur/usd`, `eurusd`, ` eur usd ` | the euro against the dollar, on the chart venue | forex | `src/gui/main_tabs/market_inspector_surface.py, in fold_ticker` |
| `A15/EUR` | nothing, because that quote is not one the field reads | none | `src/exchange/market_inspector_fetcher.py, in DEFAULT_QUOTES` |
| `ZZZQ` | nothing, because no class lists it | none | `src/gui/main_tabs/market_inspector_surface.py, in placements_of` |

A name the chosen class does not hold, but another class does, moves the class box. The box moves to the class that holds the name, and the four timeframe buttons redraw for that class. One line goes to the Trading Gate Activity.

Code: `src/trading/ata_spm.py, in CLASS_MOVED_TEXT`; `src/gui/main_tabs/market_inspector_surface.py, in class_walk`

```python
CLASS_MOVED_TEXT = (
    "ATA-SPM ticker {ticker} is listed under {placed}; the class box moves "
    "from {chosen} to {placed}"
)
```

The class walk lists every class with the chosen class first, so the field matches a typed name against that class before any other.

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
    floor_usd = smallest_order_usd(rules, price)
    if floor_usd is None:
        return TRADEABLE_UNKNOWN
    return TRADEABLE_YES if floor_usd <= excess_usd else TRADEABLE_NO
```

| Answer | Drawn as | What it means | Code |
| ------ | -------- | ------------- | ---- |
| yes | `can size a scrum` | the smallest order the venue accepts costs no more than the excess | `src/trading/scrumming/sizing.py, in TRADEABLE_YES` |
| no | `cannot size a scrum` | it costs more, so a scrum would have nothing to submit | `src/trading/scrumming/sizing.py, in TRADEABLE_NO` |
| unknown | `size rules not read` | no market record is held, no price is known, or the venue published no size rule and no minimum cost | `src/trading/scrumming/sizing.py, in TRADEABLE_UNKNOWN` |

An unknown never counts as either of the other two, and such a market stays on the list. The field keeps a market that answers no off the offered list, and counts and names it.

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

The smallest order the venue accepts is its published minimum size at the venue's own last price. It never falls under the venue's minimum order cost. With no published size rule and no minimum cost, the floor is unknown rather than zero.

Code: `src/trading/scrumming/sizing.py, in smallest_order_usd`

```python
    cost = getattr(rules, "min_cost", None)
    cost_published = cost is not None and math.isfinite(cost)
    floor_usd = float(cost) if cost_published else 0.0
    amount = getattr(rules, "smallest_amount", None)
    if amount is None:
        return floor_usd if cost_published else None
    if price is None or not math.isfinite(price) or price <= 0.0:
        return None
    return max(floor_usd, float(amount) * float(price))
```

The size rules and the price come off the market table the named venue has already loaded, one row per market. No venue is asked. The ticker field reads them for the venue the Exchange box names, and answers all three ways. The crypto rows a sector scan lists carry no size rules, so on that path every crypto row answers unknown.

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

The asset class sets which four timeframes the buttons offer. Each button shows as pressed while its timeframe has a tick. At the press, each button reads its timeframe from the row the class shows. Crypto has the fast set, and every other class shares the slower one.

Code: `src/trading/ata_spm.py, in timeframes_for`; `src/gui/market_inspector.py, in MarketInspectorTab._build_timeframe_grid`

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
| a ticker a class lists | that one market, on every ticked timeframe | `src/trading/ata_spm.py, in SectorBoard.compute` |
| a sector name the map lists | that sector's own markets | `src/trading/ata_spm.py, in sector_key_of` |
| empty | the class's markets in its own order, until the hit target lands | `src/trading/ata_spm.py, in hits_target` |

Code: `src/gui/main_tabs/market_inspector_surface.py, in SCAN_NOW_TOOLTIP`

```python
SCAN_NOW_LABEL = "Scan Now"
SCAN_NOW_TOOLTIP = (
    "Scan the ticked timeframes now. The field reads one market; empty, it "
    "reads the sector's own markets."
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

A second button sits beside Scan Now, at the same size, in both builds. One press walks every class the class box holds, in the box's order. It reads every timeframe that class scans, over every market its list holds. It stops at no hit count.

Code: `src/trading/ata_spm.py, in SectorBoard.compute_all`; `src/gui/main_tabs/market_inspector_surface.py, in SCAN_ALL_TOOLTIP`

```python
SCAN_ALL_LABEL = "Scan All"
SCAN_ALL_TOOLTIP = (
    "Scan every sector's markets on every timeframe, with no hit count to "
    "stop at. The walk takes minutes."
)
```

A Scan Now pressed after a Scan All drops the Scan All sectors before it walks. It then walks its own class, and not every class.

Code: `src/trading/ata_spm.py, in SectorBoard.compute`

While a walk runs, the counter names the class, its place among the classes, the markets read and the hits so far.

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

Scan All keeps a least gap between two reads on one host. On the named exchange the gap is 0.2 seconds, half of the ten requests a second Coinbase publishes for its public reads. On Yahoo Finance, the chart venue, the gap is 0.5 seconds, because Yahoo Finance publishes no limit and a refusal is its only signal.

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

### The order a walk reads

The walk takes every class largest first, by the figure that class publishes. The open entry's first line names the source of the order, the markets read in order, and the count not read.

Code: `src/gui/main_tabs/market_inspector_surface.py, in class_markets`; `src/trading/ata_spm.py, in order_line`

| Class | The figure the order uses | Code |
| ----- | ------------------------- | ---- |
| crypto | the 24-hour quote volume of the venue the Exchange box names | `src/gui/main_tabs/market_inspector_surface.py, in class_volumes` |
| stocks | the screener's own volume ranking | `src/gui/main_tabs/market_inspector_surface.py, in stocks_markets` |
| commodities | the last complete daily bar's volume times its close | `src/trading/ata_asset_maps.py, in venue_quote_volume` |
| forex | map order, because every pair's bar carries volume 0, so no figure exists | `src/trading/ata_spm.py, in MAP_ORDER_SOURCE_TEXT` |
| indices and futures_perps | the named venue's 24-hour quote volume for each contract | `src/gui/main_tabs/market_inspector_surface.py, in futures_markets` |

```python
def class_markets(asset_class: Any, reads: Any = None, pace: Any = None) -> Any:
    """Every market one class holds as an ``ata_spm.MarketOrder``, largest first.

    Crypto is ``crypto_markets`` and stocks ``stocks_markets``, every other
    mapped class ranks ``listing_volumes`` over its ``ata_asset_maps.MAPS``
    rows through ``pace``, and a ``FUTURES_CLASSES`` class then takes the
    contracts ``futures_markets`` reads off the venue through ``merge_orders``.
    """
```

A crypto order ends with no row in three cases: no venue named, a refused market list, or an empty one. The order line names which.

Code: `src/gui/main_tabs/market_inspector_surface.py, in crypto_markets`

```python
CRYPTO_REFUSED_SOURCE_FORMAT = "no market list: {refusal}"
CRYPTO_NO_MARKET_FORMAT = "{venue} lists no market against {quotes}"
```

A crypto order drops every stablecoin.

Code: `src/exchange/market_inspector_fetcher.py, in STABLECOIN_DENYLIST`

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

The scan refuses a candle size the named venue does not serve, before any request. The zone names the venue and the size. A market read that reaches it names the sizes that venue serves. A weekly read on a venue that serves no weekly candle reads that venue's daily candles and rolls them up into weeks.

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
    "ATA-SPM scan pressed: {asset_class} on {timeframes}, ticker '{ticker}', "
    "target {hits} hit(s)"
)
SCAN_BUSY_TEXT = "ATA-SPM scan pressed while a scan is running; press ignored"
SCAN_ALL_PRESSED_TEXT = (
    "ATA-SPM scan all pressed: {classes}, every timeframe, no hit target"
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

Two markets can move opposite each other for a year with no relationship between them. The test is cointegration, in both of its standard forms, taken from the statsmodels package. A pair passes only when both forms reject the null of no cointegration. Engle-Granger must read at a significance of 0.05 or below. Johansen must read above its 95 per cent critical value for rank zero.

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

The correlation test needs no package at all. One function works out the coefficient, and its two-sided p-value from the Student t distribution, with numpy alone.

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
    the venue in ``reads``.

    Serves that venue's ``_cached_result`` unless force_network is set, and no
    venue named answers ``NO_VENUE_TEXT``.
    """
```

Three helpers do the work inside it.

Code: `src/exchange/market_inspector_fetcher.py, in fetch_htf_universe`

| Helper | What it does | Code |
| ------ | ------------ | ---- |
| the market pick | ranks the named venue's tickers by 24-hour quote volume | `src/exchange/market_inspector_fetcher.py, in _pick_universe` |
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

Every read names one venue: the one the Exchange box on the ticker line names. The tab reads that venue through its signed-in connector where one is in reach, else through the venue's public reads. A ccxt venue's public reads use a ccxt instance built with no key. Robinhood and the brokers answer only through their signed-in connector. With none in reach, the tab refuses each read and names that cause.

Code: `src/exchange/public_market.py, in venue_reads`; `src/exchange/public_market.py, in venue_reader`

```python
def venue_reads(venue: Any, connectors: Any = None) -> dict:
    """The ``{venue: venue_reader}`` reads of one named venue, empty where none
    is named."""
    named = str(venue or "").strip()
    if not named:
        return {}
    return {named: venue_reader(named, dict(connectors or {}))}
```

The named venue's product list and its 24-hour volumes come through the same reads.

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

A product reaches a walk only while the named venue's market table lists it as trading. The tab reads each venue's record under that venue's own keys. On Coinbase, the status must read online, with trading disabled unset. A venue whose record names no such field reads the active flag ccxt takes from that venue's page.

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

The scan tries its sources in order and stops at the first that answers. A map row or a screener row reads its own venue. A crypto name takes a Refresh of the same venue under fifteen minutes old. Every other crypto name and every contract row reads the venue the Exchange box names. With no venue named, the scan reads nothing, and the market's line says so.

Code: `src/gui/main_tabs/market_inspector_surface.py, in sector_candle_read`

```python
def sector_candle_read(
    inspector: Any,
    symbol: Any,
    timeframe: Any,
    reads: Any = None,
    scan_venue: Any = "",
) -> tuple:
    """The source, the candles and the refusal for one scanned symbol.

    A map or screener row ``listing_of`` names reads through its own venue, a
    contract row and every crypto name through the venue in ``reads``, a
    crypto name taking ``inspector_candles`` while the universe scan of that
    venue, ``scan_venue``, is younger than ``CANDLES_FRESH_SECONDS``, and no
    venue named answers ``NO_VENUE_TEXT``.
    """
```

Code: `src/trading/ata_asset_maps.py, in listing_of`; `src/trading/ata_asset_maps.py, in venue_candle_read`

```python
def listing_of(symbol: Any) -> Optional[AssetListing]:
    """The row every map holds for one symbol, else the row the last
    ``screener_listings`` or ``futures_listings`` read holds for it, else None."""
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

At press time, the stocks list is the chart venue's predefined most-active screener. It needs no sign-in, it ranks by regular market volume, and each quote carries its sector.

Code: `src/trading/ata_asset_maps.py, in screener_listings`

```python
#: The predefined Yahoo screener the stocks list is read from at press time.
SCREENER_URL = "https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved"
SCREENER_ID = "most_actives"
#: The screener serves at most 250 quotes per call.
SCREENER_COUNT = 100
```

Where the screener refuses or answers no quote, the list is the portfolio equities the simulator holds. That list holds every non-crypto name the other maps do not carry: 47 names, in map order. The order line names which list the press read.

Code: `src/trading/ata_asset_maps.py, in STOCKS_PORTFOLIO`; `src/gui/main_tabs/market_inspector_surface.py, in STOCKS_PORTFOLIO_SOURCE_FORMAT`

```python
STOCKS_SCREENER_SOURCE_FORMAT = "{source}, {sectors} sector(s)"
STOCKS_PORTFOLIO_SOURCE_FORMAT = (
    "RA portfolio equities in map order, the screener refused: {refusal}"
)
```

### The futures list

Derivatives is not a class. A contract on a crypto underlying takes Futures / Perps, and every other contract takes the class of its underlying. The press reads the contract list from the venue the Exchange box names, through its signed-in connector or its public reads. The venue's own 24-hour quote volume ranks it. A venue that lists no contract market is named on the order line as offering none.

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

The pane reads the detectors again after each Refresh scan that ends with no error, and on each press of its own Refresh button. The Qt build also reads them every ten minutes. The React build runs no such timer, though both builds draw the footer "Auto-refresh: every 10 min".

Code: `src/gui/market_inspector.py, in MarketInspectorTab._fetch_and_analyze`; `src/gui/market_inspector_topologies.py, in AUTO_REFRESH_MS`; `src/gui/react_market_inspector_tab.py, in TopologiesPaneHost`; `src/gui/main_tabs/market_inspector_topologies_surface.py, in FOOTER_TEXT`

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

A read that raises an error writes a warning to the log, and the scan's own result stands.

Code: `src/gui/market_inspector.py, in MarketInspectorTab._refresh_proposals`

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
REFRESH_WIDTH_PX = 96
#: Both header lines wrap at a word rather than run past the zone's edge.
HEADER_WORD_WRAP = True
```

The tab can also hand the proposals on display to another screen. It answers nothing when the pane never built or refused the read. It answers a list when the pane answered, so an empty list means the pane holds no proposals. Nothing in the program asks for them.

Code: `src/gui/market_inspector.py, in MarketInspectorTab.current_topology_proposals`; `src/gui/main_tabs/market_inspector_surface.py, in MarketInspectorScreenModel.current_topology_proposals`

## Dismissal

Dismiss hides a proposal for one day. The Qt build first asks "Suppress this proposal for 24 h?" with Yes and No, and No is the default. The React build hides the proposal at once.

Code: `src/gui/market_inspector_topologies.py, in MarketInspectorTopologies._on_dismiss`; `src/gui/main_tabs/market_inspector_topologies_surface.py, in TopologiesPaneModel.on_dismiss`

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

The eight phases sit outside the screen. Phases one to three and phase eight run in
`src/trading/ata_spm.py`, and phases four to seven run in
`src/trading/ata_spm_push.py`. The screen reads what they produce and draws it; it
computes none of it.

`src/trading/ata_spm.py` — the phases one press runs

```python
def run(
    sectors: Any,
    asset_source: Optional[Callable] = None,
    candle_source: Optional[Callable] = None,
    engine: Optional[VotingEngine] = None,
    message_format: Optional[str] = None,
    clock: Optional[Callable] = None,
) -> AtaSpmRun:
    """Phases one, two, three and eight in order, as one ``AtaSpmRun``."""
```

| Phase | Module | What it produces |
| ----- | ------ | ---------------- |
| 1 Evaluate | `ata_spm.evaluate` | One scan per sector, per ticked timeframe |
| 2 Identify | `ata_spm.identify` | The votes carrying a reversal, strongest first |
| 3 Pull | `ata_spm.pull` | The chart, its bands, and one message per confirming voter |
| 4 Format | `ata_spm_push.format_post` | One post per push target |
| 5 Distribute | `ata_spm_push.distribute` | One delivery record per post |
| 6 Ready to Send | `ata_spm_push.ReadyToSend` | The bucket the operator approves from |
| 7 Follow-Up | `ata_spm_push.FollowUpWatch` | What the market did after a published call |
| 8 Timeframes | `ata_spm.agreement_for` | Every timeframe the asset voted on, and their verdict |

A run answers one readback line naming the sectors scanned, the calls found, the
charts pulled and the markets the gates refused.

`src/trading/ata_spm.py` — the line a finished run leaves

```python
PHASE_RUN_FORMAT = (
    "{phase}: {sectors} sector(s), {calls} call(s), {pulls} chart(s), "
    "{refused} refused by the gates"
)
```

Phase eight answers whether the other timeframes agree with the call. It walks
every vote the same asset produced in the run, names the direction each one read,
and lists the timeframes that read the opposite. A neutral vote is neither
agreement nor contradiction.

`src/trading/ata_spm.py` — the three verdicts phase eight can write

```python
AGREEMENT_AGREED_TEXT = "Every timeframe agrees."
AGREEMENT_SINGLE_TEXT = "Only one timeframe voted."
AGREEMENT_CONTRADICTED_FORMAT = "Contradicted on {labels}."
```

Phase eight also caps a scan. Each sector takes only as many timeframes as the
rounds so far show will fit inside one candle of the shortest timeframe the class
scans. The rest are recorded as deferred and named on the zone, so a shortened scan
is visible rather than silent.

### The gate chain over scanned prices

One judgement decides whether a market is charted and posted, and it is the live
trade gate chain. If the chain says Acervator would take the trade, the chart is
drawn and the post joins the approval bucket. If it does not, no chart is drawn and
nothing reaches the bucket.

Both chains the bots build are evaluated, unchanged, against contexts filled from
one market's candles and its voting summary. Each chain gets its own context, read
on its own side of the Target Delta: the scrum chain reads a surplus and the fold
chain reads a deficit, which is the side the stood-down delta gate assumes.
Nothing on the live path changes: the bots build the only two contexts inside
their own tick, and this is a third caller.

`src/trading/ata_gate_scan.py, in scan_gates` — both live chains, over scanned
prices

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

Twenty-six gates run across the two chains, fifteen on the scrum side and eleven on
the fold side. Twenty-one decide from price and settings alone. Five need a
position the scan does not hold, and the scan never invents one. Three of the five
stand down by name, and two publish a distance instead of a verdict.

`src/trading/ata_gate_scan.py, in POSITION_BOUND_GATES` — the five, split by what a
scan can honestly say

```python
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

The three stood-down gates appear in the expansion by name, marked as not run,
each with the reason. A post must never imply a gate latched when no gate ran.

`src/trading/ata_gate_scan.py, in NOT_APPLICABLE_REASONS` — the reason each
stood-down gate publishes

```python
NOT_APPLICABLE_REASONS = {
    "delta_positive": "a scan holds nothing, and no surplus exists to test",
    "interval": "the same surplus, and a scan holds none of it",
    "smart_ceiling": "a scan holds nothing, and any ceiling test passes",
}
```

The two hysteresis gates run against a hypothetical entry at the scanned price and
publish the price a reversal would have to reach, with no verdict attached. At the
instant of the scan the pivot equals the price, so both sides would refuse; the
number is the reading, and the refusal is not.

`src/trading/ata_gate_scan.py` — what a hypothetical row prints

```python
HYPOTHETICAL_FORMAT = (
    "entry at ${price:.8f} would need ${required:.8f}, "
    "{distance:.2f}% away; no gate ran"
)
```

Opposing Trade Distance is one sum: the bot's scrumming interval percentage plus
its trading fee percentage, clamped between 0 and 50. The sum keeps a floor of two
fees: where the interval sits under the fee, the distance is two fees. It is one
function over settings, and a scan calls the function a bot calls.

`src/trading/otd_math.py, in minimum_opposing_trade_distance_pct` — the whole
formula

```python
    interval, fee, extension = terms
    if interval + extension < fee:
        return clamped_otd_pct(ROUND_TRIP_FEES * fee)
    return clamped_otd_pct(interval + fee + extension)
```

A scan holds no fills and no band, so no venue fee raises the fee it reads from
its settings and no band extension enters the sum.

`src/trading/ata_gate_scan.py` — `build_context`

```python
held = settings if settings is not None else scan_settings(symbol)
distance_held = distance_settings(held)
```

Landing Strip is the second reading. The band-proximity detector reads whether
price has sat against a Bollinger band for a run of candles, and it answers a side.
An upper strip is a sell reversal and a lower strip is a buy reversal. The side is
published beside the distance.

`src/gui/main_tabs/market_inspector_surface.py` — the line carrying both readings

```python
GATE_DISTANCE_FORMAT = "opposing trade distance {pct:.2f}% · landing strip {strip}"
```

The zone, the ramp and the in-zone timing come from the bot's own functions, at
the bot's own settings. BB Tolerance is the one test of "at the band", and no
scan reads Detect Threshold, Fire Threshold or BB Midline Gate. A scan holds no
position, so it reads no cartridge and no phantom lock, and the midline gates
pass.

`src/trading/ata_gate_scan.py, in side_zone`

```python
return zone, zone_ramp_mode(zone.upper or zone.lower, bool(cartridge_reached))
```

The scan's TA confidence floor takes the favours a bot's floor takes and no strip
favour. No band reaches the vote, so a strip sets no side of the scan's vote.

`src/trading/ata_gate_scan.py, in build_context`

```python
is_bullish, is_bearish = vote_sides(
    direction, confidence, floor, None, getattr(summary, "signals", None) or []
)
```

A chart with too few candles produces no gate scan at all. The floor is 30
candles, `MIN_CANDLES_FOR_TA` in `src/trading/ta_engine.py`, and the line says so
rather than reporting an empty result as a clean one.

`src/gui/main_tabs/market_inspector_surface.py` — the two lines the expansion heads

```python
NO_GATE_TEXT = "No gate ran. The chart carried too few candles."
GATE_COUNT_FORMAT = (
    "{ran} of {total} gate(s) ran · {latched} latched · {blocked} blocked "
    "· {stood_down} did not run"
)
```

A refused market stays on the record. Its gate scan is kept, so a reader sees
that the scan judged the market, which gates blocked it and why.

`src/trading/ata_spm.py` — what is drawn and when

```python
    image = (
        render_pull_image(vote, candles, max_supporting_indicators, messages)
        if gates.would_fire
        else ChartImage()
    )
```

### What a scan shows of your circuit breakers

The scan reads both breaker thresholds and the soft cooldown off the settings it
is handed, through the one declaration the trading engine reads, and closes its
readings with a row named `circuit_breaker_hard`. The row carries no side, so no
chain verdict reads it.

`src/trading/ata_gate_scan.py` — the reading that row carries

```python
HARD_BREAKER_FORMAT = (
    "single-candle move {move:.2f}% against your hard {hard:.2f}% "
    "and soft {soft:.2f}% (cooldown {cooldown} candles, soft side {side})"
)
```

No store in the tree holds a breaker figure for a scan, so a scan started from
this tab reads the declared 25.0 % and 35.0 % until a caller hands it a record
carrying yours.

### The voting panel a called asset carries

ATA-SMP carries its own Indicator Voting Panel. It is a clone of the live one,
drawn inside an open entry, and it reads only the markets ATA-SMP scanned. No live
bot's market reaches it, and it reaches no live bot.

`src/gui/main_tabs/market_inspector_surface.py` — the panel and what feeds it

```python
def voting_panel(pull: Any) -> Optional[dict]:
    """The Indicator Voting Panel one scanned asset carries, as its rows.

    The rows are the timeframes ATA-SMP read for this asset alone, and
    every cell is drawn from ``indicator_panel_surface``.
    """
```

### The settings page

The Settings button swaps the zone for a page of buttons that takes the whole left
column, so nothing is squeezed into a strip and no scroll bar appears. That page is
Level 1. A press on a venue button opens that venue's own sign-in page, which is
Level 1A.

`src/gui/main_tabs/market_inspector_surface.py` — the two pages the zone shows

```python
LEVEL_ONE = "level-1"
LEVEL_ONE_A = "level-1a"
```

Level 1 carries three groups and a Back button. SM Accounts holds one button per
push target. Asset Category holds one button per asset class, and the pressed one
is the class a scan uses. Settings holds the six values a phase reads.

`src/gui/main_tabs/market_inspector_surface.py` — the three group names

```python
SM_ACCOUNTS_TITLE = "SM Accounts"
ASSET_CATEGORY_TITLE = "Asset Category"
ATA_SETTINGS_TITLE = "Settings"
```

| Setting | Which phase reads it | Starts at |
| ------- | -------------------- | --------- |
| Max posts per hour | The send ceiling | unset, and an unset ceiling releases nothing |
| Max supporting indicators | Phase four, capping the evidence lines and the chart overlays | unset, and every confirming voter is drawn |
| Confirmation share % | Phase seven, sizing the target a call must reach | 0, and a call reads open |
| Standardised message text | Phase three, wording each indicator message | the standard wording |
| Hits per scan | The walk's stop target | 3 |
| Confirmation read candles | Phase seven, spacing each read after the first | 3 |

A held venue credential, the asset class a scan uses and a ticked timeframe are one
state, painted in the theme's primary colour under its on-primary text in both
builds.

`src/gui/main_tabs/market_inspector_surface.py` — the setting keys and the rows they draw

```python
SETTING_CONFIRMATION_SHARE = "confirmation_share_pct"
SETTING_CONFIRMATION_CANDLES = "confirmation_candles"
SETTING_ROWS: tuple[tuple[str, str], ...] = (...)
COUNT_SETTINGS = (SETTING_HITS_PER_SCAN, SETTING_CONFIRMATION_CANDLES)

def setting_rows(settings: Any) -> list:
def set_setting(settings: Any, key: Any, typed: Any) -> None:
```

`SETTING_ROWS` names each row and `COUNT_SETTINGS` says which take a whole number, so
both hosts draw the page and write a value with no host code of their own. A count
read as text, or under one, takes its own default.

`src/trading/ata_spm_push.py` — the count read safely, and what persists

```python
def read_candles(asked: Any) -> int:
    """``asked`` as a whole number, or ``DEFAULT_CONFIRMATION_CANDLES`` below one."""

PERSISTED_SETTINGS = ("hits_per_scan", "confirmation_share_pct", "confirmation_candles")
```

Three settings persist. Hits per scan, the confirmation share and the confirmation
read candles are written on every change and read back when the page is built. The
other three live for the life of the process.

`src/trading/ata_spm_push.py` — where the persisted settings sit

```python
def settings_path() -> Path:
    """``Path.home() / STATE_DIR_NAME / ATA_SPM_SETTINGS_NAME``."""
```

A typed message format may carry four keys in braces. A format naming any other
key, or one the formatter cannot parse, does not stop the scan: the standard
wording is written and one warning names the key.

`src/trading/ata_spm.py` — the keys a message format may carry

```python
MESSAGE_FORMAT_KEYS = ("label", "reading", "direction", "confidence")
MESSAGE_FORMAT_REFUSED_LOG = (
    "ATA-SPM message format refused, %s; the standard wording is used. Keys: %s"
)
```

### The push targets

Ten targets ship. Adding one is adding a row: no phase names a target, and every
screen and folder writer reads the rows, so a new row needs no screen edit. Signal
publishes no way for a program to post into a group and is not a row.

| Target | Body ceiling | Title ceiling | Counted in | Image |
| ------ | ------------ | ------------- | ---------- | ----- |
| X | 280 | none | Weighted characters | 1200 by 675 |
| Instagram | 2200 | none | Characters | 1080 by 1350 |
| LinkedIn | 3000 | none | Characters | 1200 by 627 |
| TikTok | 4000 | 90 | UTF-16 runes | 1080 by 1920 |
| Facebook | none published | none | Characters | 1200 by 630 |
| Threads | 500 | none | UTF-8 with emoji | 1080 by 1350 |
| Reddit | 40000 | 300 | Characters | 1200 by 628 |
| Discord | 2000 | none | Characters | 1200 by 675 |
| Telegram | 1024 | none | Characters | 1280 by 720 |
| WhatsApp | 65536 | none | Characters | 1200 by 675 |

Every number came off the platform's own documentation. Where a platform
publishes no number, the row records that rather than carrying a guess, and phase
four applies no ceiling to it. TikTok's title is empty because the header alone is
over 90.

`src/trading/ata_spm_push.py, in NO_LIMIT_PUBLISHED` — the ceiling a row with no
published number carries

```python
#: A target whose platform publishes no text ceiling. No number is guessed.
NO_LIMIT_PUBLISHED = 0
```

Two other platforms are not rows, for one reason: a rendered chart has no route
in. One publishes an idea through its website and states that it has no API for
it. The other's upload endpoint accepts video only.

One row describes one target, and one tuple of rows is every screen's source.

`src/trading/ata_spm_push.py` — the row, and the names every screen reads

```python
@dataclass(frozen=True)
class PushTarget:
    """One push target: its sections, its ceilings, its header and its image size."""

PUSH_TARGETS: tuple[PushTarget, ...] = (...)
TARGET_NAMES = tuple(one.name for one in PUSH_TARGETS)
SECTION_CALL = "call"
SECTION_INDICATORS = "indicators"
COUNT_WEIGHTED = "weighted"
```

`src/trading/ata_spm_push.py` — the header one row takes, and the row that names its own

```python
TARGET_X = "X"
TARGET_WHATSAPP = "WhatsApp"

PushTarget(
    TARGET_X,
    (SECTION_CALL, SECTION_INDICATORS),
    body_limit=280,
    count_unit=COUNT_WEIGHTED,
    header=X_HEADER,
    image_width_px=1200,
    image_height_px=675,
)

def target_header(target: Any) -> str:
    """The row's own header, ``FIXED_HEADER`` where the row names none."""
```

### The post text

One routine writes every piece of post text. It puts the header on top, the
evidence under it, and the organisation address at the bottom. No caller supplies
the address and no caller can remove it. The body, the caption, the thread root and
the title all carry it, on every target.

`src/trading/ata_spm_push.py` — the post, written once

```python
def compose(lines: Any, header: Any = FIXED_HEADER) -> str:
    """``header`` over ``lines`` over ``ORGANIZATION_URL``.

    ``fit_to_target`` drops ``lines`` to reach a ceiling and reaches neither
    ``header`` nor ``ORGANIZATION_URL``.
    """
```

The header is a field on the venue's row, and every row takes the fixed header
unless it names its own. Nine rows take it and the X row names a short header. A
venue is changed by editing its row; nothing branches on a venue's name.

`src/trading/ata_spm_push.py` — the two headers and the address

```python
FIXED_HEADER = (
    "This is not investment advice. It is a demonstration of Ekthelius's "
    "proprietary TA engine housed in the Acervator governance execution "
    "platform."
)
X_HEADER = "Not investment advice. Acervator TA engine demonstration."
ORGANIZATION_URL = "https://github.com/Acervator-LLC"
```

The fixed header measures 144 in every unit, because it is plain ASCII. On X, with
the call line, the address at 23 weighted characters and two separators, the floor
is 122 of 280, leaving 158 for evidence. The short header measures 57 weighted
units and keeps three facts: that it is not investment advice, that it is
Acervator, and that it is a TA engine demonstration. The words are the operator's
to change; the three facts are not.

Phase four holds each body under its target's ceiling. It drops evidence lines,
longest first, and never the header or the address. A line drops whole, so no price
or band value is cut mid-digit, and the post says how many sentences it leaves out.

`src/trading/ata_spm_push.py` — what the fitter drops, and what it will not

```python
def fit_to_target(ranked: Any, target: Any) -> tuple:
```

Where a venue holds a title, the title stands on the first line, then a blank line,
then the body.

### The chart a post carries

The picture is drawn by the Charts tab's own renderer. Posts use no second drawing
engine, because two engines drift apart and only one of them is the screen the
operator watches. The renderer's drawing state and paint routine sit in
a plain object. The Charts tab's chart is that object with a window around it, and
a post image is that object with a picture file around it.

`src/gui/native_chart.py` — one paint routine, two places to send it

```python
class ChartPainter:
    """The chart's drawing state and its paint routine, with no window around it."""

        def paint_to(self, p: QPainter, w: int, h: int) -> None:
            """Draw the whole chart onto ``p`` over a ``w`` by ``h`` area.

            The painter's device is the caller's: a widget from ``paintEvent``
            and a ``QImage`` from ``render_chart_png``.
            """
```

The paint routine sits apart from the window because of where a scan runs. Scan
Now hands the work to a background worker so the screen keeps drawing, and the
drawing toolkit builds no window on a background worker: there it kills the
program rather than raise an error a caller can catch. A picture file has no such
rule, so the post image is drawn straight onto the file and no window is made.

`src/gui/market_inspector.py` — the worker the scan runs on

```python
            self._scan_thread = threading.Thread(
                target=self._compute_scan,
                args=(settings.message_format, settings.max_supporting_indicators),
                name=ATA_SCAN_THREAD_NAME,
                daemon=True,
            )
```

The indicators on the picture are the ones that voted for the call, not the ones
the Charts tab happens to have switched on. Each overlay in the chart's registry
names the voter it draws, so the picture is chosen by the vote. All twelve voters
carry an overlay, and the header line names any voter the cap cut.

`src/gui/native_chart.py` — the overlays one vote draws

```python
def overlays_for_voters(voters: Any, max_overlays: int = NO_OVERLAY_CAP) -> tuple:
    """The overlay keys drawing ``voters``, and the voters no overlay draws."""
```

`src/gui/native_chart.py` — the overlay names its voter

```python
    ChartOverlay(
        key="bb",
        label="BB",
        colour_field="chart_band",
        pane=PRICE_PANE,
        occludes=False,
        draw="_draw_bollinger",
        tooltip="Bollinger Bands (20, 2σ) with cloud fill",
        voter="bollinger_bands",
    ),
```

**Max supporting indicators** decides how many are drawn. One setting caps both
the confirming sentences a post carries and the overlays its chart draws, and an
unset value caps nothing.

`src/trading/ata_spm.py` — the unset cap, and the voters one call confirmed

```python
NO_INDICATOR_CAP = 0

def confirming_signals(vote: Any) -> list:
def timeframe_label(timeframe: Any) -> str:
```

`src/gui/native_chart.py` — what reached the picture and what did not

```python
@dataclass
class ChartImage:
    """One rendered chart on disk, and what the renderer could not draw.

    ``drawn`` and ``undrawn`` name voters: ``undrawn`` holds the ones no
    overlay draws and the ones ``max_overlays`` cut.
    """
```

The chart states the call. Three marks are drawn, and each one is earned. A badge
in the top right names the direction. A dashed rule and a triangle mark the last
bar, which is the bar the vote is made on. A strip under the time axis carries one
row per confirming voter: a square in the colour of the line that drew that voter,
and the sentence phase three wrote for it. A voter with no line still gets a row,
in the dim colour. Nothing is drawn that a voter did not read.

`src/gui/native_chart.py` — the direction and the readings the picture takes

```python
        def set_call(self, direction: str, readings=()) -> None:
            """Take one reversal direction and one reading line per voter.

            ``readings`` are ``(voter, text)`` pairs and ``_draw_call`` paints
            them under the time axis.
            """
```

A chart with no call set draws no badge, no bar mark and no strip, and keeps its
plain height. The Charts tab sets a call only while a market from its ATA-SMP list
is on screen.

Phase three answers one record per call, and that record carries the file.

`src/trading/ata_spm.py` — the picture the pull holds

```python
@dataclass
class ChartPull:
    """The chart one reversal call was made on, and its confirming messages.

    ``image`` is that chart rendered to a PNG, which the post's caption
    captions.
    """
```

A venue image whose caller names no theme paints in the theme the window is in, and
the message stamp at its foot takes that theme's own axis text colour. A venue
image carries no resize grip; only a chart in a window draws one.

`src/gui/native_chart.py` — the theme one image paints in

```python
painter.set_theme(tokens if tokens is not None else theme_in_force())
```

Each venue takes its image at the size that venue's own page publishes for a single
image post. The two Meta feeds take the tallest shape one of them accepts, which
gives the panes the most room.

`src/trading/ata_spm_push.py` — the two figures each row carries

```python
    image_width_px: int = DEFAULT_IMAGE_WIDTH_PX
    image_height_px: int = DEFAULT_IMAGE_HEIGHT_PX
```

A height the natural layout fits draws the natural layout, and any height left over
goes to the price pane. A height the layout does not fit compresses in one order:
each sub-pane shrinks from its readable height toward its fold height; then the
reading strip folds from one row per reading to one row of voter names with their
swatches; then the price pane shrinks from its layout floor toward its paint floor.
The strip folds because the caption already carries every reading's sentence.

`src/gui/main_tabs/native_chart_surface.py` — the four heights the fold moves between

```python
TAG_HEIGHT_PX = 14
SUB_PANE_PLOT_BANDS = 7
SUB_PANE_LABEL_PX = TAG_HEIGHT_PX
SUB_PANE_READABLE_PX = SUB_PANE_LABEL_PX + SUB_PANE_PLOT_BANDS * TAG_HEIGHT_PX
SUB_PANE_FOLD_PX = 28
PRICE_PANE_LAYOUT_FLOOR_PX = 220
PRICE_PANE_PAINT_FLOOR_PX = 120
```

A sub-pane's readable height is 112 pixels, a label row over seven plot bands, and it
folds to 28.

A height under the least layout is refused by name. The folder keeps its text file
and the emitter row for that venue reads not ok.

`src/gui/native_chart.py` — the refusal a short image takes

```python
NO_IMAGE_HEIGHT = 0

def strip_folded(width: int, height: int, readings: Any) -> bool:
def _least_height_for_panes(width_px: int) -> int:
def _minimum_height_for_panes(width_px: int) -> int:

IMAGE_TOO_SHORT_NOTE = (
    "{width}x{height} cannot hold the panes: {least} px is the least "
    "height at that width."
)
```

Each chart image carries its wording on it: the header, the call's own headline,
then the address. The message takes 55 pixels at the foot of the image, 8 of
padding above, 8 below and 13 for each of its three lines. A chart given no message
is 55 pixels shorter and carries none.

`src/trading/ata_spm.py` — the wording one image carries

```python
def post_caption(vote: AssetVote) -> str:
    """The header, the call's headline and the address, as the image's foot."""
```

Each bucket entry draws that picture scaled to the entry's width: a thumbnail closed
and a larger view open, each at the height its own shape needs. An entry whose post
names no file on disk draws a rectangle strip.

`src/gui/main_tabs/market_inspector_surface.py` — the two sizes one entry draws

```python
THUMBNAIL_WIDTH_PX = 120
THUMBNAIL_HEIGHT_PX = 36
PREVIEW_WIDTH_PX = 320
PREVIEW_HEIGHT_PX = 160
```

`src/gui/main_tabs/market_inspector_surface.py` — the picture one entry draws

```python
NO_IMAGE_SIZE = (0, 0)

def chart_image(path: Any) -> tuple:
    """The painter's PNG one post names, as a data address with its size.
```

The Qt entry decodes that address into an image; the page places one image element
with the same address in the same box. Both hosts read one `post_chart` payload.

### The venue folders

The chart root holds one folder per venue, named for it. Each venue folder holds
that venue's own version of every call: the chart with the venue's message at its
foot, the same message as plain text beside it, and for X and WhatsApp a compose
address as an Internet Shortcut.

`src/trading/ata_post_paths.py` — the root and one venue's folder

```python
ATA_POST_ROOT: Path = Path.home() / ".acervator_ata_posts"

def venue_post_root(venue: Any, root: Any = None) -> Path:
    """One venue's own folder under the post root."""
```

The files are written inside phase three from the candles already held, in the same
call that draws the root picture, so no venue is asked for a candle twice. A market
the live gate chains refuse writes nothing anywhere.

`src/trading/ata_venue_folders.py` — the folder write

```python
def write_venue_posts(vote: Any, candles: Any, posts: Any) -> dict:
def write_text(path: Path, body: str) -> None:
```

`src/gui/native_chart.py` — the wording the painter stamps at the foot

```python
        def set_caption(self, text: str) -> None:
```

`FormattedPost.folder_path` names the venue folder each post's files sit in.

`src/trading/ata_post_paths.py` — the files one venue folder holds

```python
POST_TEXT_SUFFIX = ".txt"

def get_ata_post_root() -> Path:
def post_image_path(symbol: Any, timeframe: Any, stamp: Any) -> Path:
def prune_post_images(path: Path) -> tuple:
```

`src/trading/ata_spm_push.py` — what one post names on disk

```python
@dataclass(frozen=True)
class FormattedPost:
    """One venue's post: its body, its title, and the files its folder holds."""

def venue_files(pull: Any, target: PushTarget) -> tuple:
```

`src/trading/ata_venue_folders.py` — the two compose addresses

```python
X_INTENT_FORMAT = "https://x.com/intent/post?text={text}"
WHATSAPP_INTENT_FORMAT = "https://wa.me/?text={text}"
INTENT_SHORTCUT_FORMAT = "[InternetShortcut]\nURL={url}\n"
```

The folder keeps the newest picture of each market and removes the older ones. A
market is one asset on one timeframe, so one asset on the hourly chart and the same
asset on the daily chart are two markets and each keeps its own newest picture.

`src/trading/ata_post_paths.py` — how many stay, and why that number

```python
#: ``ata_spm_push.format_run`` keys its pulls by symbol and timeframe, last
#: write winning, so one image per market is every image a post can name.
POST_IMAGES_KEPT_PER_MARKET = 1
```

Nothing in the application can name an older picture, so nothing loses one. Phase
seven does not need one either: it reads the chart again from the market data, never
from the folder, and the post it writes is text.

The trim happens on the same press that draws a picture, so the folder is never
larger than one scan's worth of pictures plus the newest of every market scanned
before. It reads one folder, the one its own file names, and goes no deeper. A file
whose name a post picture could not have produced is not touched. A picture being
written is never taken: the protection is the operating system's own refusal, and a
refused file survives, is reported as refused, and goes on the next press.

`src/trading/ata_post_paths.py` — the line every trim writes

```python
PRUNE_LOG = (
    "ATA post store: removed %d image(s), reclaimed %d byte(s), kept %d, refused %d"
)
```

The Chart Folder button opens the root, so every venue folder is in view, and the
press writes one Trading Gate Activity line naming the folder it opened. The folder's
address is handed to the operating system's own handler. No browser is driven and
nothing is typed into one.

`src/gui/main_tabs/market_inspector_surface.py` — the line and the hand-off

```python
CHART_FOLDER_OPENED_LOG = "ATA chart folder opened: %s"

def chart_folder_line(path: Any) -> str:
def page_links(board: Any) -> list:
def link_segments(text: Any) -> list:
```

`src/trading/ata_spm_push.py` — the hand-off to the operating system

```python
def open_path(path: Any) -> bool:
```

`page_links` is the whole list a press may name on the open page. Any other address
opens nothing and the window records the refusal.

### Sending

Every post waits in the approval bucket. The operator approves or declines each one,
and no button sends a declined post.

`src/gui/main_tabs/market_inspector_surface.py` — the five buttons the bucket carries

```python
APPROVE_LABEL = "Approve"
DECLINE_LABEL = "Decline"
POST_SELECTED_LABEL = "Post Selected"
POST_ALL_LABEL = "Post All"
FULL_AUTO_LABEL = "Send Bucket Full Auto"
```

The three send buttons share one width, the width the longest wording takes, and
wrap at the count the zone holds: one at a 700-pixel tab, two at 900,
three at 1400 and above.

`src/gui/main_tabs/market_inspector_surface.py` — the shared button width

```python
BUCKET_BUTTON_WIDTH_PX = 184
```

Each post takes one of three routes. The route is decided by the post's own venue
and what is held for it.

`src/trading/ata_spm_push.py` — the three routes

```python
ROUTE_API = "api"
ROUTE_INTENT = "intent"
ROUTE_FOLDER = "folder"
```

| Route | Which posts take it | What a press does |
| ----- | ------------------- | ----------------- |
| api | Discord and Telegram, once held and the ceiling is set | one request carrying the text and the picture |
| intent | X and WhatsApp | hands the shortcut to the operating system's handler; the picture is attached by hand |
| folder | every other venue | hands the venue folder to the operating system's handler |

Discord and Telegram are the two API senders. Both take a typed credential rather
than a browser sign-in.

`src/trading/ata_spm_send.py` — the two senders

```python
SEND_ROUTES = {
    TARGET_DISCORD: send_discord,
    TARGET_TELEGRAM: send_telegram,
}

def build_sender(settings: Any, transport: Any = None) -> ApiSender:
```

The two target names those keys use are declared beside the rows, in
`src/trading/ata_spm_push.py`.

`src/trading/ata_spm_push.py` — which route a post takes, and which targets a sender serves

```python
def route_for(post: FormattedPost, settings: AtaSpmSettings, sender: Any) -> str:
def deliver_one(
    post: FormattedPost,
    sender: Optional[Callable],
    settings: AtaSpmSettings,
    rate: SendRate,
    repost: RepostGuard,
    now: float,
) -> DeliveryRecord:
def sender_takes(sender: Any, target: Any) -> bool:
```

A sender serves every target while it names none of its own, which is what a
`RecordedDestination` does, and otherwise only the ones it names.

One request per post, as multipart form data, through the same address opener the
sign-ins use. A venue answering 429 is read for its wait. A 401 or 403 is read as
the credential refused, with what the venue said. A caption over its venue's ceiling
is refused before any request, with the ceiling and the measure named. Nothing
retries by itself; the post waits in the bucket for the next press.

`src/trading/ata_spm_send.py` — the three refusals a send reports

```python
RATE_LIMITED_FORMAT = "429, retry after {seconds:g} s"
CREDENTIAL_REFUSED_FORMAT = "{http}, the credential was refused: {said}"
HTTP_REFUSED_FORMAT = "{http}, {said}"
```

All three send routes obey one ceiling, counted over the hour ending now. The
ceiling starts unset, and an unset ceiling releases nothing: a fresh install cannot
publish until the operator sets a number.

`src/trading/ata_spm_push.py` — the ceiling every send route obeys

```python
def allows(self, now: float, ceiling: Any) -> bool:
    """Whether one more post fits under ``ceiling`` at ``now``."""
    limit = int(ceiling or NO_CEILING_SET)
    if limit <= NO_CEILING_SET:
        return False
    return self.sent_within_hour(now) < limit
```

`src/trading/ata_spm_push.py` — the two refusals a held post reports

```python
NO_CEILING_TEXT = "Max posts per hour is unset. Nothing leaves."
RATE_HELD_TEXT = "{sent} post(s) sent this hour, ceiling {ceiling}."
```

A second guard holds a repost back. A ticker reaches one push target once an hour,
whatever composed the post, so a second call on the same ticker is refused exactly
like a repeat of the first.

`src/trading/ata_spm_push.py` — the hour the guard measures

```python
def allows(self, now: float, symbol: Any, target: Any) -> bool:
    """Whether an hour has passed since ``symbol`` last reached ``target``."""
    gap = self.since(now, symbol, target)
    return gap is NO_SEND_RECORDED or gap >= SECONDS_PER_HOUR
```

`src/trading/ata_spm_push.py` — what a held post reports

```python
REPOST_HELD_FORMAT = (
    "{symbol} reached {target} {minutes:.0f} minute(s) ago; "
    "one post per ticker per hour."
)
```

Each bucket entry's status line carries its venue, its approval state, and then the
last press's outcome.

`src/trading/ata_spm_push.py` — the five outcomes a status line can carry

```python
STATUS_SENT_FORMAT = "sent · {destination}"
STATUS_NOT_SENT_FORMAT = "not sent · {detail}"
STATUS_IN_FOLDER_TEXT = "in folder"
STATUS_INTENT_OPENED_TEXT = "intent handed to the OS"
STATUS_INTENT_READY_TEXT = "intent ready"
```

Before any press the badge carries the confirmation timer's status instead.

`src/gui/main_tabs/market_inspector_surface.py` — the badge one entry's head row draws

```python
def bucket_badge(held: Any) -> str:
    """The head-row badge: the ``delivery`` of the last press that took the
    post, else the timer's ``follow_up`` status, so either reads without
    scrolling the entry."""
```

`src/trading/ata_venue_folders.py` — the text one post writes beside its picture

```python
def post_text(post: Any) -> str:
```

Every press runs on its own thread, one per press, and records cross back to the
window thread. A press made while one runs is refused on the Trading Gate Activity.

`src/gui/market_inspector.py` — the hand-off thread

```python
HAND_OFF_THREAD_NAME = "ata-smp-hand-off"
HAND_OFF_BUSY_TEXT = "ATA-SPM %s pressed while a hand-off is running; press ignored"
```

`src/trading/ata_spm_push.py` — the lines a press writes

```python
PRESS_LINE_FORMAT = "ATA-SPM hand-off: {line}"
NOTHING_APPROVED_TEXT = (
    "ATA-SPM Post All: no post is approved. Approve one, then press again."
)
FULL_AUTO_TOGGLED_FORMAT = "ATA-SPM Send Bucket Full Auto: {state}."
```

Every send writes one block on the Live tab's API Interaction Log naming the venue,
the action, the post, the text length, the image size and the message id or the
refusal. The recorded endpoint names the route with the token left out.

`src/trading/ata_spm_send.py` — the two recorded endpoints

```python
DISCORD_LOGGED_ENDPOINT = DISCORD_API_BASE + "/<id>/<token>?" + DISCORD_WAIT_QUERY
TELEGRAM_LOGGED_ENDPOINT = TELEGRAM_API_BASE + "/bot<token>/" + TELEGRAM_SEND_PHOTO
```

Every entry the connector records reaches that log from whatever thread made it.
The main window carries one signal and one receiver, and the Live tab registers the
receiver, so an entry from a scan thread crosses the signal and lands on the GUI
thread. The receiver refuses any other thread and writes a violation file instead.

`src/gui/main_window.py` — the crossing every API entry takes

```python
    apiEntryLogged = Signal(object)

    def _cross_api_event(self, entry: Any) -> None:
    def _on_api_event(self, entry: Any) -> None:
```

The scan's own progress and its failure cross the same way, and the tab hands the
inspector the Live tab's Trading Gate Activity pane. Where that pane is absent the phase
lines reach the log alone, and the tab says so.

`src/gui/market_inspector.py` — the three signals and the log the tab writes to

```python
    scanProgressed = Signal(object)
    scanFailed = Signal(str)
    ACTIVITY_INFO = "info"

    def _say(self, message: str, level: str = ACTIVITY_INFO) -> None:
    def _on_scan_progress(self, progress: Any) -> None:
    def _set_scan_busy(self, busy: bool) -> None:
    def set_activity_log(self, log: Any) -> None:
```

### The venue sign-in pages

Level 1A shows the venue name, the address it posts to, the permissions it asks for,
and one box per value that venue needs. It shows no other venue's boxes.

`src/trading/ata_spm_push.py` — what one press opens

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

Each venue row declares two sets. The fields are the values the operator types,
which a venue hands him when he registers an application. The issued set is the
values the sign-in obtains, which are never typed.

| Venue | Boxes on its page | The sign-in issues | Posts to |
| ----- | ----------------- | ------------------ | -------- |
| X | Client ID, Client secret | Access token, Refresh token | `https://api.x.com/2/tweets` |
| Instagram | App ID, App secret | Instagram user id, Access token | `/<IG_ID>/media` then `/<IG_ID>/media_publish` |
| LinkedIn | Client ID, Linkedin-Version | Access token | `https://api.linkedin.com/rest/posts` |
| TikTok | Client key, Client secret, Verified URL prefix | Open id, Access token, Refresh token | `/v2/post/publish/content/init/` |
| Facebook | App ID, App secret | Page id, Page access token | `/<page_id>/feed` and `/<page_id>/photos` |
| Threads | App ID, App secret | Threads user id, Access token | `/<threads-user-id>/threads` then `/threads_publish` |
| Reddit | App ID, App secret, Subreddit, User agent | Access token, Refresh token | `https://www.reddit.com/api/v1/access_token` then `/api/submit` |
| Discord | Webhook URL | none | the channel's own webhook |
| Telegram | Bot token, Chat id | none | the bot's `sendPhoto` |
| WhatsApp | none | none | the Click-to-Chat address in the venue folder |

Every value came off that platform's own published documentation.

Seven venues use three-legged OAuth: not one issues a working token from an app id
and a secret alone. The operator sends himself to the venue in a browser, approves
there, and the venue sends a code back to the program. A venue reads as held on
Level 1 only once both sets are in the vault, so the button turns on when the
sign-in has actually run.

| Venue | Approval address | Token address |
| ----- | ---------------- | ------------- |
| X | `https://x.com/i/oauth2/authorize` | `https://api.x.com/2/oauth2/token` |
| Instagram | `https://www.instagram.com/oauth/authorize` | `https://api.instagram.com/oauth/access_token` |
| LinkedIn | `https://www.linkedin.com/oauth/native-pkce/authorization` | `https://www.linkedin.com/oauth/v2/accessToken` |
| TikTok | `https://www.tiktok.com/v2/auth/authorize/` | `https://open.tiktokapis.com/v2/oauth/token/` |
| Facebook | `https://www.facebook.com/v25.0/dialog/oauth` | `https://graph.facebook.com/v25.0/oauth/access_token` |
| Threads | `https://threads.com/oauth/authorize` | `https://graph.threads.com/oauth/access_token` |
| Reddit | `https://www.reddit.com/api/v1/authorize` | `https://www.reddit.com/api/v1/access_token` |

X, LinkedIn and TikTok require PKCE for a desktop program, so those three send a
`code_challenge` on the approval call and a code verifier on the token call. Every
route sends its own `redirect_uri` on both calls.

Three venues take a second call after the exchange: Instagram and Threads trade the first
token for one that lasts sixty days, and Facebook trades for a long-lived user
token and then reads the Page token off the account. Reddit authenticates with HTTP
Basic, refuses a generic user agent, and issues no refresh token unless the request
asks for a permanent duration. TikTok names its client field `client_key`.
LinkedIn's native address takes no client secret at all.

| Venue | How it renews |
| ----- | ------------- |
| X | by itself, refresh token grant, which needs `offline.access` |
| Reddit | by itself, refresh token grant |
| TikTok | by itself, refresh token grant, valid 365 days |
| Instagram | by itself, once the token is 24 hours old |
| Threads | by itself, once the token is 24 hours old |
| Facebook | no renewal; a long-lived Page token carries no expiry date |
| LinkedIn | does not renew; partner-only, and he approves again every 60 days |

Six of the seven bind a loopback listener. It binds the loopback address and
nothing else, serves exactly one request, refuses a reply carrying a state it did
not generate, and closes. It never outlives one sign-in.

`src/trading/ata_spm_signin.py` — the listener, and the two ports

```python
LOOPBACK_HOST = "127.0.0.1"
EPHEMERAL_PORT = 0
FIXED_CALLBACK_PORT = 8723
CALLBACK_TIMEOUT_SECONDS = 180.0
TRANSPORT_TIMEOUT_SECONDS = 30.0
```

Four venues check the redirect character for character and publish no wildcard, so
no address a random port produces can ever match. Those four bind one declared
port, and Level 1A prints it. LinkedIn asks a native client for a random port and
TikTok publishes a wildcard port, so those two keep the operating system's port.

| Venue | The redirect to register |
| ----- | ----------------------- |
| X | `http://127.0.0.1:8723/callback` |
| Instagram | `http://127.0.0.1:8723/callback` |
| LinkedIn | nothing; its native page asks for no registered address |
| TikTok | `http://127.0.0.1:*/callback` |
| Facebook | `https://www.facebook.com/connect/login_success.html` |
| Threads | `http://127.0.0.1:8723/callback` |
| Reddit | `http://127.0.0.1:8723/callback` |

Facebook is the seventh, and it opens no listener. Meta requires HTTPS for an OAuth
redirect and publishes one desktop address, and it answers a desktop app in the
fragment of that address rather than with a code. A fragment never leaves the
browser, so the program draws the browser itself, for one sign-in at a time.

`src/trading/ata_spm_signin.py` — the desktop reply Facebook sends

```python
DESKTOP_RESPONSE_TYPE = "token"
FACEBOOK_DESKTOP_REDIRECT = "https://www.facebook.com/connect/login_success.html"
```

`src/gui/sign_in_view.py` — the browser the program draws

```python
class SignInView(QDialog):
    """One modal sign-in view, one web view, no address bar and no context menu."""
```

The sign-in view reaches exactly two addresses: the venue's approval address and
the venue's published redirect. Every other host ends the sign-in on the spot. It
opens no second window, cancels every download the venue's page asks for, and
empties the cookie jar of the off-the-record profile it held. Reaching the redirect
ends the sign-in and the reply's fragment is read. The operator closing the window
ends it, and so does 180 seconds passing.

`src/trading/ata_spm_signin.py` — the two hosts one sign-in may reach

```python
def sign_in_hosts(authorize_url: Any, redirect_address: Any) -> tuple:
    """The only two hosts one sign-in view may load."""
```

Discord and Telegram issue no token, so Connect checks that the typed value reads
as the form the venue's own page prints. It opens no browser and reaches no venue.
A webhook address or a bot token in another form is refused on the page, with the
form named. WhatsApp needs no sign-in at all.

`src/gui/main_tabs/market_inspector_surface.py` — the two wordings a typed venue carries

```python
SIGN_IN_TYPED_TEXT = (
    "Connect checks what you typed and holds it. No browser opens and no "
    "venue is reached."
)
SIGN_IN_NONE_TEXT = (
    "No sign-in. The post goes through the venue folder and the compose address."
)
```

Level 1A returns to Level 1 by itself only when the venue accepts. An empty box, a
missing route and a refusal from the venue each keep the page open and print what
failed.

`src/trading/ata_spm_push.py` — the four wordings Connect can print

```python
CONNECT_OK_FORMAT = "{target} accepted the credential."
CONNECT_FAILED_FORMAT = "{target} refused the sign-in: {error}"
MISSING_FIELD_FORMAT = "{label} is empty."
NO_CONNECTOR_FORMAT = "No sign-in route wired for {target}."
```

A refusal names the venue's own reason. The published standard puts that reason in
two fields, and only those two are read out.

`src/trading/ata_spm_signin.py` — the three refusal wordings

```python
HTTP_REFUSAL_FORMAT = "HTTP {status} {reason}"
VENUE_SAID_FORMAT = "{http}, and the venue said {said}"
VENUE_REASON_FORMAT = "{error}: {description}"
```

Every outcome writes one log line naming the target, whether it succeeded, and the
detail. The message line takes one colour per outcome, read by both builds: no
colour before a press, the theme's error colour on a refusal, and its success
colour on an acceptance.

`src/gui/main_tabs/market_inspector_surface.py` — the colour one outcome takes

```python
NO_COLOR = ""
MESSAGE_REFUSED_COLOUR = ds.ERROR
MESSAGE_ACCEPTED_COLOUR = ds.SUCCESS

def message_colour(answered: Any) -> str:
    """``NO_COLOR`` before a press, else the refused or the accepted colour."""
```

A pasted value is trimmed before it is judged and before it reaches a venue, and a
box holding only spaces is still reported empty.

`src/trading/ata_spm_push.py` — what Connect reads, and what it answers

```python
def connect_credentials(self) -> Optional[ConnectResult]:
def missing_field(self, target: Any) -> Optional[CredentialField]:
def typed_credential(self, target: Any) -> dict:
def set_credential_text(self, target: Any, field: Any, typed: Any) -> None:
def store_credential(self, target: Any, typed: Any) -> bool:
def set_connector(self, connector: Optional[Callable]) -> None:
def set_vault(self, vault: Any) -> None:
CONNECT_RESULT_LOG = "ATA-SPM sign-in on %s: accepted=%s, %s"
```

`src/trading/ata_spm_signin.py` — the two typed routes, and how a refusal is read

```python
REFUSAL_BODY_LIMIT = 4096

class SignInError(Exception):
    """A venue's own refusal, carrying ``refusal_text``."""

def sign_in_discord(typed: Any, session: Any) -> Any:
def sign_in_telegram(typed: Any, session: Any) -> Any:
def urlopen_transport(request: Any) -> Any:
```

Each host builds the session those routes run in, through `sign_in_session` on its own
side.

A refusal body is read up to that limit and no further.

`src/gui/sign_in_view.py` — what the sign-in view refuses

```python
class SignInPage(QWebEnginePage):
    def createWindow(self, kind: Any) -> None:
        """None, so no second window opens."""

    def _refuse_download(self, item: Any) -> None:
    def _release(self) -> None:
    def reach(self, url: Any) -> bool:
```

### The credential vault

The tokens are kept in one file outside the repository, encrypted under the same
passphrase every other stored credential in the product uses.

`src/core/encryption.py` — where the tokens sit

```python
DEFAULT_VAULT_PATH = Path.home() / ".acervator" / "ata_spm_credentials.json"
```

A keystroke writes memory and a finished box writes the vault. A box is finished
when the operator leaves it. A held value stores under its own key and an emptied
box deletes that key. A vault write runs the key derivation at the published
iteration count, which is why a write on leaving the box costs one such write rather
than one per keystroke.

`src/core/encryption.py, in KDF_ITERATIONS` — the derivation cost, the OWASP
PBKDF2-HMAC-SHA256 figure

```python
KDF_ITERATIONS = 600_000
```

`src/trading/ata_spm_push.py` — the key one value is held under

```python
VAULT_KEY_FORMAT = "{target}:{field}"

def vault_key(target: Any, field_key: Any) -> str:
```

`src/core/encryption.py` — the vault, and the two reads the page makes on every paint

```python
class CredentialVault:
    def store(
        self,
        exchange: str,
        api_key: str,
        api_secret: str,
        passphrase: Optional[str] = None,
    ) -> None:
    def delete(self, exchange: str) -> None:
    def has_exchange(self, exchange: str) -> bool:

class FileVault(CredentialVault):
    """A ``CredentialVault`` whose entries are kept in a file between runs.

def default_vault() -> FileVault:
def vault_phrase(username: str) -> str:
def encrypt(plaintext: str, passphrase: str) -> str:
```

`has_exchange` answers whether a value is held without decrypting one, which is why
Level 1A can ask it on every paint.

Nothing typed on the page reaches a view model, a render or a log. The page
publishes each box as a name and a wording and no value, plus the keys the vault
holds something for. A held box's wording says so, and typing into it replaces what
is held when the operator leaves it.

`src/gui/main_tabs/market_inspector_surface.py` — what one page publishes

```python
def credential_page(board: Any) -> dict:
    """Every value one push target's Level 1A page is drawn from.
```

`src/trading/ata_spm_push.py` — the keys the vault holds something for

```python
def held_fields(self, target: Any) -> tuple:
```

`src/gui/main_tabs/market_inspector_surface.py` — the wording a held box carries

```python
CREDENTIAL_HELD_PLACEHOLDER = "Held · type to replace"
```

`src/trading/ata_spm_push.py` — what a credential row on Level 1 publishes

```python
CREDENTIAL_HELD_TEXT = "held"
CREDENTIAL_MISSING_TEXT = "not held"
```

A page the operator filled before a restart takes Connect without being typed
again. There is no Save credentials control: Connect is what stores. The exchange
keys sit in the settings file and the push-target tokens in the vault file, two
files under one passphrase.

### What each venue needs before its page can work

Every platform issues these values only to an application the operator has
registered with that platform. The software cannot obtain a registration, so each
page names what is needed and where to register.

| Venue | Where to register | Review and cost |
| ----- | ----------------- | --------------- |
| X | `https://console.x.com` | no review; a paid usage plan, about $0.015 a post and about $0.20 with a link |
| Instagram | `developers.facebook.com/apps/creation/` | no review, free; a professional account on a Page, and a role on his own app |
| LinkedIn | `www.linkedin.com/developers/apps` | two tiers of review; a registered company, a verified Page, a screencast, and LinkedIn must switch on its native flow by hand |
| TikTok | `developers.tiktok.com/apps` | audit for a public post, free; until the audit, only he can see what it posts |
| Facebook | `developers.facebook.com/apps/creation/` | no review, free; a Page he administers and a role on his own app |
| Threads | `developers.facebook.com/apps/creation/` | no review, free; a Threads profile and a role on his own app |
| Reddit | `www.reddit.com/prefs/apps` | no review, free; register an app and pick a subreddit |

Meta grants standard access to every permission automatically, and it reaches any
account holding a role on the app, so Instagram, Facebook and Threads need no app
review. TikTok restricts every post an unaudited client makes to private viewing.
LinkedIn is the one venue that may refuse him outright, and its page states both
gates rather than offering a Connect that looks like it will work.

A word on a page becomes a link only where it names a host and a path. Every address
the open page publishes reaches the browser, and every address it does not publish
opens nothing and is recorded as refused. Nothing the operator typed and nothing a
venue answered is ever a link.

`src/gui/main_tabs/market_inspector_surface.py` — which words are links

```python
def link_address(word: Any) -> str:
    """``word`` as an openable address where it names a host and a path, else empty."""
```

### The hit chime

A hit sounds one chime the moment the window learns of it. A confirmation sounds one
more. A failed call sounds nothing. The tone is the Audio Suite's own generator, one
preset in its table, rendered once per process to a short wav with a decay
applied and played through one output on the tab.

`src/gui/audio_suite.py` — the chime

```python
CHIME_PRESET = "Hit Chime"
CHIME_PARTIALS = [(1.0, 0.45), (2.0, 0.18), (3.0, 0.09), (4.16, 0.05)]
CHIME_SECONDS = 0.6
CHIME_BASE_HZ = 880.0
```

The chime plays at 0.5, the volume the suite's music player opens at. The Audio
Suite holds no mute control, so the chime has no mute and no slider of its own.

### The confirmation read timer

Each hit starts its own timer the moment it lands in the approval bucket. The first
read waits for the hit's own candle to close. Every read after it waits a
count of closed candles of the hit's own timeframe, and that count is a setting
starting at three. A daily hit reads again three days on; a weekly hit three weeks
on.

`src/trading/ata_spm_push.py` — the grid each read lands on

```python
DEFAULT_CONFIRMATION_CANDLES = 3
ONE_CANDLE = 1

def next_read_ts(
    at_ts: Any, timeframe: Any, now: Any, candles: Any = ONE_CANDLE
) -> float:
```

The grid is anchored at the first close, so a read the venue delayed and a retry both
land back on it. A changed count re-anchors a running timer: it keeps the grid
beginning at the hit's own candle close and takes the new step.

`src/trading/ata_spm_push.py` — the seconds one candle takes

```python
TIMEFRAME_SECONDS = {"5m": 300, "1h": 3600, "1d": 86400, "1w": 604800}
MONTH_TIMEFRAME = "1M"
```

A weekly candle closes at Monday 00:00 UTC, the instant the fetcher's rollup and
the chart venue both stamp a week with. A monthly candle closes at the first instant
of the month.

A venue that has not published the awaited candle is read again after a short wait,
a bounded number of times, then at the next close.

`src/trading/ata_spm_push.py` — the retry

```python
FOLLOW_UP_RETRY_S = 60.0
FOLLOW_UP_RETRY_CAP = 5
```

The tab's own clock wakes once a second and hands every due timer to one worker
thread. The worker reads the market's newest candles through the scan's own route
and judges the call. The outcome crosses back to the window thread, which writes the
entry, the field, the Trading Gate Activity and the emitter row.

The clock starts that thread only after the thread before it has ended. One read has a
limit: 128.4 seconds for each of the three quotes at each connected exchange, 385.2
seconds with one exchange. A read with no answer at its limit is left behind. Its
timer reads again after 60 seconds, and the other due timers go to a new thread. A
read that raises an error counts as a read with no candles.

`src/gui/market_inspector.py, in MarketInspectorTab._follow_up_limit_sec`

```python
exchanges = max(1, len(self._connectors_now() or {}))
return len(DEFAULT_QUOTES) * exchanges * VENUE_CALL_SEC
```

The verdict counts closed candles and reads no clock; the timer reads the clock only
to choose when to read. The candles counted are those opened at or after the call's
bar open whose close time is at or before the read, so the call's own candle is
candle one once it closes. A venue's partial bar is never read as a close.

`src/trading/ata_spm_push.py` — the candles one read counts

```python
def closed_candles(candles: Any, timeframe: Any, closed_before: Any) -> list:
    """The candles whose close time is at or before ``closed_before``; every candle when it is None."""
```

Three outcomes exist.

`src/trading/ata_spm_push.py` — the three verdicts

```python
OUTCOME_CONFIRMED = "confirmed"
OUTCOME_FAILED = "failed"
OUTCOME_OPEN = "open"
```

Price moving the favourable way as far as the confirmation target confirms the call.
The target is a share of the run from the call's close to the Bollinger midline, and
the midline is recomputed on every candle after the call rather than frozen at it.
The share is the confirmation share setting, and a share of zero sets no target, so
the read says so instead of claiming a result.

`src/trading/ata_spm.py` — the moving target phase seven measures against

```python
def midline_after(candles: Any, at: Any) -> list:
    """The Bollinger middle band at every candle after index ``at``.

    ``BollingerBands`` computes its published band on each window, so the
    target phase seven measures against moves with the market.
    """
```

A target exists only while the midline lies on the side the call expects the run to
go: above a bullish close, below a bearish one. While the midline lies behind the
call, the read stays open and says so.

`src/trading/ata_spm_push.py` — whether a target exists yet

```python
def midline_ahead(direction_text: Any, call_close: Any, midline: Any) -> bool:
    """Whether the midline lies on the side the call expects the run to go."""
```

The trend carrying on for three candles in a row fails the call. A continuation is
evidence against a reversal call, so the two outcomes are not the same shape. The
count is in the call's own timeframe, and no wall clock is read, so a daily call
cannot fail on the afternoon of the call.

`src/trading/ata_spm_push.py` — the candles a failure needs

```python
CONTINUATION_CANDLE_FLOOR = 3
```

A call short of that floor is not ready. The read then says how far the trend has
run against the call instead of claiming a result, and no candle is invented to
reach the floor.

`src/trading/ata_spm_push.py` — the wording a call under the floor carries

```python
FOLLOW_UP_NOT_READY_FORMAT = (
    "the trend has held for {run} of the {floor} candles a failure needs, "
    "last close {close:g}, target {target:g} not reached"
)
```

A settled call stops being watched and an open one stays, so no call is posted on
twice. A settled call's follow-up post is one per venue and lands in the bucket as
the scan's own entries do. A timer stops when its read settles the call, or when its
entry leaves the bucket.

`src/trading/ata_spm_push.py` — the status a timer publishes

```python
BUCKET_META_FOLLOW_UP_FORMAT = "{target} · {state} · {follow_up}"
FOLLOW_UP_STATUS_OPEN_FORMAT = "open · next read {when}"
FOLLOW_UP_STATUS_SETTLED_FORMAT = "{state} · close {close:g}"
```

`src/trading/ata_spm_push.py` — the lines a timer and a read write

```python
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

The region right of the Timeframe row, the scan line and the stepper holds one tile
per watched call, in both builds. A tile reads the market and its timeframe on its
first line, with a small red cross at the right, and the time to the call's next
read on its second, counted down once a second on the tab's own clock. At zero the
read fires and the tile reads `reading` until the outcome crosses back. An open call
then counts down to its next close; a confirmed or failed call reads its outcome and
its close. A settled call's tile stays until its entry leaves the bucket.

`src/trading/ata_spm_push.py` — what a tile reads

```python
TIMER_PAIR_FORMAT = "{symbol} {label}"
TIMER_COUNTDOWN_FORMAT = "{hours:02d}:{minutes:02d}:{seconds:02d}"
TIMER_COUNTDOWN_DAYS_FORMAT = "{days}d {hours:02d}:{minutes:02d}:{seconds:02d}"
TIMER_READING_TEXT = "reading"
```

Tiles wrap by the region's width at 132 pixels each, the width the widest pair a
class lists takes at the caption size. The region is 110 pixels tall, three tile
rows, and scrolls past that, so the tiles never push the stepper and the field down
the zone. While no call is watched the region reads "No confirmation timer
running."

The cross opens one pop-up naming the pair. No keeps the tile, its countdown and
its timer. Yes removes that tile and its timer and nothing else: the call
keeps its entry in the bucket, the bucket keeps its count, and every other tile
keeps its countdown. The Trading Gate Activity records the removal.

`src/gui/main_tabs/market_inspector_surface.py` — the cross and its question

```python
TIMER_CLOSE_PART = "timer-close"
TIMER_CLOSE_TEXT = "×"
TIMER_DROP_TITLE = "Delete confirmation timer"
```

The pop-up comes from the host in both builds, the way the hit chime does, so both
builds ask the same question.

`src/trading/ata_spm_push.py` — the rows the region draws, and what a removal takes

```python
@dataclass
class TimerTile:
    """One watched call as the zone's tile draws it: the pair line, the
    countdown or outcome line, and the state the line's colour follows."""

@dataclass
class FollowUpTimer:
    """One watched call's confirmation read timer: its next read and its last outcome.

def timer_tiles(self) -> list:
def drop_timer(self, symbol: Any, timeframe: Any) -> Optional[FollowUpCall]:
    """Delete one market and timeframe's confirmation timer, and answer its call.
def watch_run(self, run: Any, now: Any = None, candles: Any = ONE_CANDLE) -> list:
def take_outcome(
    self, key: Any, outcome: FollowUpOutcome
) -> Optional[FollowUpTimer]:
def after_scan(self, run: Any) -> tuple:
def candle_close_ts(open_ts: Any, timeframe: Any) -> float:
```

The Qt widget draws those rows as frames and the page draws the same rows from its
own skin, with the cross as its own element. The clock's tick hands the page the rows
alone, so a countdown moves without the whole payload.

The tile takes its colours from the theme's own tokens, so a theme change moves them.

```python
tile ground     SURFACE_INPUT      border        OUTLINE
the pair        TEXT_HIGH          countdown     PRIMARY
reading         WARNING            confirmed     SUCCESS      failed  ERROR
```

Each cross carries that row's own value, and both hosts reach one method on the
tab, which opens the pop-up and drops the timer on a Yes.

`src/gui/market_inspector.py` — the Qt tiles and the question

```python
class TimerTiles:
    def _build_tile(self, row: Any) -> QFrame:
    def show_tiles(self, rows: Any) -> None:

    def _ask_drop_timer(self, value: Any) -> None:
```

`src/gui/web/market_inspector.js` — the page's own cross

```javascript
function TimerClose({ closeValue }) { ... }
```

### The called markets the Charts tab keeps watching

Reaching the approval bucket does a second thing. The market joins a list the Charts
tab keeps, so the operator can watch a called market long after the post about it
has gone or been declined.

The board answers one row per market, never one per post. A market called on two
timeframes is one market being watched, and the row carries the timeframes the
market is called on and the vote of the most recent call.

`src/trading/ata_spm_push.py` — the row the Charts tab reads

```python
@dataclass(frozen=True)
class WatchedMarket:
    """One market on the ATA-SMP chart list, and the call that queued it."""

    symbol: str
    vote: str = VOTE_NEITHER
    timeframes: tuple = ()
```

Three places hold a called market and the board reads all three, oldest first: the
calls phase seven has settled, the calls it is still watching, and the posts sitting
in the bucket now. Filling the bucket from a new scan therefore does not drop an
older market from the chart list. The settled calls are read in key order, so the
list comes back in the same order every time.

A watched call is told apart by its asset, its timeframe and its bar's open time,
and by nothing else, so a hit recorded under a retired class name resolves and
draws its tile.

`src/gui/market_inspector.py` — what this screen offers the Charts tab

```python
def watched_markets(self) -> list:
    """The markets ATA-SMP has called, for the Charts tab's second list.

    ``PushBoard.watched_markets`` is the one set phase seven also reads.
    """
    return self._push_board.watched_markets()
```

The screen hands that reader to the Charts tab when it is built. Nothing is copied
across, so the two screens cannot disagree about which markets are called. What the
Charts tab does with the list is on [the Charts tab page](asset-charts.md).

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
| 1000A10 | A10 | A10 is a recorded asset | `src/trading/logo_library.py, in underlying_base` |
| 1000MOG | MOG | MOG is a recorded asset | `src/trading/logo_library.py, in underlying_base` |
| 1000PEPE | PEPE | PEPE is a recorded asset | `src/trading/logo_library.py, in underlying_base` |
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

The fill refuses while the application runs and holds its lock on the runtime folder.

Code: `src/trading/logo_library.py, in fill_library`

```python
TRADING_REFUSAL = (
    "the application is running and holds the instance lock; close it first"
)
```

Before the fill, the command runs a coin lookup for every crypto asset. The lookup runs when no coin index file exists yet, when the operator passes `--coin-index`, or when the operator names a project with `--name`. The lookup does not check the application's lock.

Code: `src/trading/logo_library.py, in main`; `src/trading/logo_library.py, in build_coin_index`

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

The fill reads no mark from the regulator's company page, because that page answers the regulator's own mark. The asset maps can build that page's address from a ticker, but no screen offers it.

Code: `src/trading/ata_asset_maps.py, in organisation_page`; `src/trading/ata_asset_maps.py, in organisation_url`; `src/gui/main_tabs/bot_status_table_surface.py, in organisation_address`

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

Code: `src/gui/market_inspector.py, in PaneWidthPage.resizeEvent`; `src/gui/market_inspector.py, in MarketInspectorTab._relay_bucket_row`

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

The page's own press function routes Scan Now, Scan All, the zone arrows and entries, the ticker field, the class box and the Exchange box. It also routes the timeframe buttons, a timer tile's close, the Ready to Send buttons, the credential fields and the settings. It has no branch for Refresh or for the Include active markets checkbox, so a Refresh press in the shell asks the bridge for nothing.

Code: `src/gui/web/market_inspector.js, in acervatorMarketInspectorAction`

### What a Refresh publishes about the connectors

A Refresh hands the scheduler the reads of the one exchange the Exchange box names. Those reads come through the signed-in connection where one is held, and through the exchange's public reads where none is. The screen model keeps that same handoff in its list of scheduled fetches, and the published payload carries plain values in its place.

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
