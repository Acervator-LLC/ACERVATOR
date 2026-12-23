# Bot Swarm Tab

(List View)

![](p30-i0.png)

Now: the Swarm tab offers no list view; the grid of locust cards is the whole tab (`src/gui/bot_visualizer.py, in BotVisualizationTab`).

(Grid View)

![](p30-i1.png)

The Bot Swarm is a proprietary capital reinforcement network system that allows profit to be dynamically and strategically routed between positions with the primary intention of this being to accelerate accumulation curves. Smart Wires are dragged between active bots or the quick connection matrix can be used to route multiple streams to different destinations. Each wire can carry a different percentage amount of profit. Profit sent over Smart Wires are registered at the destination as Wire Credits and these are then distributed into standing Fold Tranches which allow them to have a Surplus that will be spent to increase the Target Balance up to the Maximum Growth Per Cycle. Yes, that is probably a mouth full but hopefully the settings and names are, for the most part, self-explanatory.

Now: Wire Credits land only on the open Fold Tranches whose Min rebuy $ sits below the position's venue VWAP, and never on a Standing Tranche, as [Provenance](../05-novel-concepts.md#provenance) states (`src/trading/scrumming/sizing.py, in wire_credit_tranches`).

Reference. The capital reinforcement network: the nodes, the wires between them, and the accounting that lands routed profit.

## What builds it

The bar labels this tab Swarm, sixth from the left (`src/gui/main_tabs/main_window_surface.py, in SWARM_TAB`). [The tab bar](../08-tabs.md#tab-bar) sets the order and the look of every tab.

The builder asks the variant registry for the class of the Bot Swarm screen. A build stamped for Qt gets the Qt tab. Every other build gets the React tab, which draws the whole screen in one web view, and React is the default (`src/_variant.py, in DEFAULT_VARIANT`). Where the React tab fails to build, the builder writes one warning and builds the Qt tab.

`src/gui/main_tabs/bot_swarm_tab.py, in BotSwarmTabMixin._build_bot_swarm_tab`

```python
from ..variant_surface import BOT_SWARM, surface_class

try:
    built = surface_class(BOT_SWARM)()
except Exception as exc:
    logger.warning("React Bot Swarm tab unavailable: %s", exc)
    from ..bot_visualizer import BotVisualizationTab

    built = BotVisualizationTab()
self._bot_viz = built
self._main_tabs.addTab(self._bot_viz, SWARM_TAB)
```

The tab holds three sub-tabs.

| Sub-tab | What it holds |
| ------- | ------------- |
| Bot Swarm | The live fleet as locust cards, its wires and Quick Routing |
| Simulator Swarm | Bench rows the operator adds, as [The bench rows](#the-bench-rows) states |
| Paper Swarm | Bench rows the operator adds, as [the Paper Swarm sub-tab](paper-trader.md#the-paper-swarm-sub-tab) states |

### The React page

The React tab holds the page in one web view (`src/gui/react_bot_swarm_tab.py, in BotSwarmReactTab`). Each press on the page goes to Python as one action. The surface applies it, and the page redraws from the payload it answers (`src/gui/react_bot_swarm_tab.py, in BotSwarmReactTab.take`).

A call the page makes for another screen's values goes through the bridge registry the Electron shell reads, so the page and the shell read one set of values (`src/gui/react_bot_swarm_tab.py, in BotSwarmReactTab._other_surface`).

The tab root takes the full height of the window, through `src/gui/web/bot_swarm_tab.css`. A pane that is not on show takes no space (`src/gui/web/bot_visualizer.js, in LayerPane`). The locust grid and the routing panel draw below the header row, so every control on the page is in reach.

The conversion check uses `bot_visualizer` as one of its controls, a Qt file paired with its React module (`tools/conversion_state.py, in CONTROLS`).

The page carries these scripts, in load order.

`src/gui/react_bot_swarm_tab.py, in TAB_SCRIPT_ASSETS`

```python
TAB_SCRIPT_ASSETS: tuple[str, ...] = (
    "vendor/react.production.min.js",
    "vendor/react-dom.production.min.js",
    "design_tokens.js",
    "shared_widgets.js",
    "header_strip.js",
    "visualizer_themes.js",
    "bot_node.js",
    "wire_canvas.js",
    "quick_routing.js",
    "bot_visualizer.js",
)
```

## The header row

The header row holds the title, the drag hint, the identifier privacy dot, the Privacy Mode button, Exchange, Theme and the Wires slider. The hint reads "Drag between bots to connect • Right-click wire to disconnect" (`src/gui/main_tabs/bot_visualizer_surface.py, in HEADER_HINT`). [Every control the tab carries](#every-control-the-tab-carries) lists what each control does.

Exchange lists only the exchanges the fleet trades on, so the filter returns to All when the last bot on an exchange leaves (`src/gui/main_tabs/bot_visualizer_surface.py, in BotVisualizerModel.set_exchange`). Theme offers Nebula, Matrix, Quantum Circuit and Deep Ocean, and opens on Quantum Circuit (`src/gui/main_tabs/bot_visualizer_surface.py, in THEME_KEYS`). The Wires slider opens at 100 %.

Below the header row the locust grid and the Quick Routing column sit side by side with no gap. The column takes every pixel the grid leaves.

`src/gui/bot_visualizer.py, in BotVisualizationTab.__init__`

```python
            inner_hbox = QHBoxLayout()
            # No gap: _quick_routing_matrix takes every pixel the grid leaves.
            inner_hbox.setSpacing(0)
            inner_hbox.addWidget(self._grid_widget)
            inner_hbox.addWidget(self._quick_routing_matrix, stretch=1)
```

### The dot and the Privacy Mode button read one register

One register holds 24 masks, and the Trading tab writes the same one (`src/core/privacy_mask_registry.py, in ALL_FIELD_IDS`). Both builds write it and read it back.

The dot flips the mask `bot_swarm.identifiers`. Its glyph turns from ● to ○, and the routing row labels turn from the symbol and the short id to `**** [********]`. The dot also rewrites the Privacy Mode button, which reads ON while any mask is on.

`src/gui/main_tabs/bot_visualizer_surface.py, in BotVisualizerModel.any_mask_on`

```python
def any_mask_on(self) -> bool:
    """Whether ``mask_registry`` holds any mask on.

    Answers ``masked`` or ``any_masked`` with no registry.
    """
```

## The locust cards

Each bot draws as one locust card, in a grid eight cards wide (`src/gui/main_tabs/bot_visualizer_surface.py, in GRID_COLS`). The Qt build paints the card with QPainter. The React build draws it with `bot_node.js`, from the payload the card surface builds.

A card is 88 pixels wide and 108 pixels tall. The locust, the symbol, the growth figure, the P/L and the bot id keep a box 78 pixels tall, and three lines of facts sit below that box (`src/gui/visualizer/bot_node.py, in CARD_HEIGHT_PX`).

`src/gui/visualizer/bot_node.py, in BotNodeWidget`

```python
class BotNodeWidget(QWidget):
    """Paint one bot as a locust, fed by set_bot_data and animate.

    paintEvent reads stage_for, draws the wings, abdomen, thorax and head
    in that stage's colours, then the symbol, the P/L, the growth_text
    figure and the bot_id as text.
    """
```

### What a card shows

Each card draws eight strings. The symbol sits above the locust. Below the locust sit the growth figure, the P/L and the first eight characters of the bot id. Under the body box sit the run state, the trades line and the last price. A one-letter stage badge sits in the top right corner (`src/gui/visualizer/bot_node.py, in BotNodeWidget.paintEvent`). The card face draws no mode, timeframe or budget.

The P/L draws in the palette's success colour at zero and above, and in its error colour below. The abdomen runs from the stage's body colour to its trim colour, and its alpha grows with the size of the P/L. The growth figure and the badge draw in the trim colour.

The palette sets the card ground, the wings, the antennae, the state colours and the P/L colours. It also sets the four corner brackets around each card, which draw in its second accent. The figure above sits on Quantum Circuit with Privacy Mode off, so the symbol and the id draw plain.

The mouse-over names the symbol, the state, the mode, the price, the volume, the P/L, the stage, the growth figure and the first twelve characters of the bot id. It leaves the trades line out, so it holds twenty words at most (`src/gui/main_tabs/bot_node_surface.py, in TOOLTIP_FORMAT`).

One field id masks the symbol, the short bot id and the mouse-over together, so a card is never half masked. The Qt card and the React card draw the same eight strings in the same places. The Qt module holds its own copy of the sizes, and both builds read the trades line, its fit and the mouse-over from one module.

`src/gui/visualizer/bot_node.py, in BotNodeWidget.paintEvent`

```python
p.drawText(
    QRectF(0, 2, w, 11),
    Qt.AlignCenter,
    _mask_or(symbol, "bot_swarm.identifiers"),
)
```

### The trades line fits the card

The trades line reads the bot's trades, then its fills after a slash where an order filled in pieces, then the words trades / fills. Where the line is wider than the card, its text shrinks by half a point at a time, from 5 points to 4 points at the least, so the whole line stays on the card in both builds.

`src/gui/main_tabs/bot_node_surface.py, in fitted_fact_pt`

```python
size = float(FACT_FONT_SIZE_PT)
while size > FACT_FONT_MIN_PT and width_at(size) > room_px:
    size -= FACT_FONT_STEP_PT
return max(size, FACT_FONT_MIN_PT)
```

### Four growth stages, keyed on realised profit

Each card sits in one of four stages. The stage comes from the bot's realised profit over its cost basis, both read from the exchange (`src/gui/visualizer/growth_stage.py, in stage_for`). The 200 % floor is the figure the Smart Wire maturity test reads.

| Stage | Realised growth | Dominant colour | Decoration |
| ----- | --------------- | --------------- | ---------- |
| Hopper | under 100 %, or no reading | grey and black | wing buds, two tergites |
| Fledgling | 100 to 199 % | red and white | three tergites |
| Immature adult | 200 to 299 % | silver | full grown, four tergites |
| Mature adult | 300 % and over | gold | three crown spines |

The stage names come from the FAO Desert Locust Guidelines, part one, Biology and behaviour, by Symmons and Cressman. That source names the hopper, the fledgling, the immature adult and the mature adult in that order (`src/gui/visualizer/growth_stage.py, in STAGE_SOURCE`).

`src/gui/visualizer/growth_stage.py, in MATURE_FLOOR_PCT`

```python
HOPPER_FLOOR_PCT = 0.0
FLEDGLING_FLOOR_PCT = 100.0
IMMATURE_FLOOR_PCT = MATURE_GROWTH_PCT
MATURE_FLOOR_PCT = 300.0
```

### Where the growth figure comes from

One function turns the two exchange figures into the percentage. It returns nothing when the basis is absent or not above zero, so a bot the venue has not answered for earns no stage.

A second function reads the stats the fleet load carries and refuses a bot whose exchange reading is stale. A card with no reading draws as a Hopper and prints an em dash where the percentage goes, never a zero (`src/gui/visualizer/growth_stage.py, in growth_pct_from_stats`).

The two figures reach the screen in the bot status snapshot, beside the year-to-date sums (`src/trading/bot_container.py, in BotContainer.get_status`).

`src/gui/visualizer/growth_stage.py, in realised_growth_pct`

```python
    if not math.isfinite(basis) or not math.isfinite(profit) or basis <= 0.0:
        return None
    return profit / basis * PCT_SCALE
```

### Every stage colour is a theme token

No card holds a colour of its own. Each app theme carries a body tone and a trim tone for each stage, and the bot id line reads its colour from the same place.

`src/gui/theme_engine.py, in ThemeTokens`

```python
    locust_hopper_body: str = "#4a4a52"
    locust_hopper_trim: str = "#9a9aa6"
    locust_fledgling_body: str = "#c4303f"
    locust_fledgling_trim: str = "#f2f2f7"
    locust_immature_body: str = "#9ea4ad"
    locust_immature_trim: str = "#e2e6ec"
    locust_mature_body: str = "#b8912c"
    locust_mature_trim: str = "#f0c64a"
    locust_id_text: str = "#8c8ca8"
```

### A still card repaints every eighth of a second

A card holding a trade ring or a speck repaints on every frame until they fade. A still card repaints once each 0.125 seconds, in both builds.

`src/gui/visualizer/bot_node.py, in BotNodeWidget.animate`

```python
            self._since_repaint += dt
            busy = bool(self._trade_pulses or self._particles)
            if not busy and self._since_repaint < REPAINT_INTERVAL_S:
                return False
            self._since_repaint = 0.0
            self.update()
            return True
```

## The wires on the grid

The wire overlay covers the grid, because the grid is the only surface whose coordinates a wire can be drawn against. It shows on the Bot Swarm sub-tab alone (`src/gui/main_tabs/bot_visualizer_surface.py, in canvas_shown_on_tab`). Each wire draws its own percentage in a rounded dark badge.

A wire reaches the overlay as a `wire.created` message on the bus. A drag, Quick Routing, the startup restore, a topology adopt and Dynamic ReWire all send it, so one subscription covers every source. A repeated pair updates its share and adds no second wire.

`src/gui/bot_visualizer.py, in BotVisualizationTab._on_external_wire_created`

```python
def _on_external_wire_created(self, event) -> None:
    """Add the ``wire.created`` event's wire to ``_wires`` when new.

    A repeated pair updates its pct and adds no second entry.
    """
```

### A wire hangs as a catenary

A wire takes the curve a cable makes when it hangs between two points. The cable is 18 % longer than the straight distance between the two bots, and the two wires of a pair that runs both ways hang at different depths (`src/gui/main_tabs/wire_canvas_surface.py, in slack_for_offset`). A wire between two bots in one column has no span, so it draws as the straight line between them.

One module holds the curve, the badge placement and the dot position, and both builds paint from it. A right-click in the Qt build measures against the same curve, so the wire the pointer finds is the wire on the screen (`src/gui/bot_visualizer.py, in BotVisualizationTab._wire_at_pos`).

`src/gui/main_tabs/wire_canvas_surface.py, in catenary_curve`

```python
    for at in range(count):
        x_at = x_from + span * at / (count - 1)
        points.append([x_at, lift - a * math.cosh((x_at - vertex_x) / a)])
```

### No two flow-rate labels overlap

The percentage badge goes where the curve is flattest, which is the lowest point of the hanging wire. Where that place is taken, the badge moves outward along the curve, and then down in 20-pixel steps until it is clear.

`src/gui/main_tabs/wire_canvas_surface.py, in place_badge`

```python
    for at in badge_order(points, flattest):
        box = badge_rect(points[at], advance_px)
        if not any(rects_overlap(box, one) for one in placed):
            return box
```

### The flow along a wire

One timer on the Qt tab drives the animation. On each tick it moves each card on, adds the elapsed time to each wire's phase and repaints the overlay. The travelling dot sits at `pulse_percent(phase)` along the wire (`src/gui/bot_visualizer.py, in BotVisualizationTab._animate`).

The timer interval is the largest whole number of Windows scheduler ticks that fits in one frame at 30 frames a second. A wait rounds up to the next 15.625 ms tick. The timer therefore asks for 31 ms, which is two ticks, and the flow runs at 30 frames a second. A request for 33 ms delivers 46.875 ms, which is 21 frames a second.

Every frame reports itself. Each paint hands its start time and its own duration to a cadence counter. Each five-second window, the tab emits `swarm.11.003.invariant.frame_cadence` with the frame count, the mean, median, 95th and worst gap between paints, the median and worst paint time, and the count of gaps past one and a half frames (`src/gui/bot_visualizer.py, in BotVisualizationTab._report_frame_cadence`). The median and the 95th report apart, so one long gap among short ones shows.

The React page draws no flow. Its wire canvas does not display, its wire overlay redraws only when the wire list, the opacity or the theme changes, and nothing on the page sends the animate action the surface offers (`src/gui/web/bot_visualizer.js, in WireOverlay`).

`src/gui/main_tabs/bot_visualizer_surface.py, in FRAME_INTERVAL_MS`

```python
FRAME_INTERVAL_MS = int(
    math.floor(MS_PER_S / TARGET_FRAMES_PER_S / SCHEDULER_TICK_MS) * SCHEDULER_TICK_MS
)
```

## Making and removing a wire

### Every control the tab carries

| Control | What it does | Behind it | React |
| ------- | ------------ | --------- | ----- |
| Bot Swarm, Simulator Swarm, Paper Swarm | Picks the layer on show | the sub-tab bar | yes |
| Identifier privacy dot | Masks the bot ids and the symbol labels together | `_toggle_bot_swarm_identifier_mask` | yes |
| Privacy Mode | Turns every mask on, or every mask off | `_on_privacy_mode_btn_clicked` | yes |
| Exchange | Narrows the swarm and the routing scope to one exchange | `_on_exchange_filter_changed` | yes |
| Theme | Picks one of the four palettes | `_on_theme_changed` | yes |
| Wires | Sets the overlay opacity, 0 to 100 % | `_on_wire_opacity_changed` | yes |
| Source ticks, Destination ticks | Pick the bots a routing press acts on | `_selected_sources`, `_selected_destinations` | yes |
| Rate | The share a new wire carries | `connect_clicked` | yes |
| Connect | Writes one wire per ticked pair into the stored wire list | `connect_clicked` | yes |
| Disconnect | Removes the stored wire on every ticked pair | `disconnect_clicked` | yes |
| Disconnect All | Empties the stored wire list | `disconnect_all_clicked` | yes |
| Drag between two bots | Makes a wire, or removes one | `_finish_wire_drag` | yes |
| Drag onto empty space | Removes one of the bot's own wires | `_show_disconnect_picker` | yes |
| Right-click a wire | Removes that wire | `_show_disconnect_menu` | no |
| Dynamic ReWire group | Sets the passes [Dynamic ReWire](#dynamic-rewire) runs | `_build_rewire_group` | yes |
| + Add Sim Bot, Run All, Stop All, and a bench row's controls | The Simulator bench, as [The bench rows](#the-bench-rows) states | `_create_sim_bot_row` | draws the three buttons, which act on nothing |
| + Add Paper Bot, Start All, Stop All, and a bench row's controls | The Paper bench | `_create_paper_bot_row` | draws the three buttons, which act on nothing |

### A drag between two bots

A drag between two bots opens the rate box. The box asks for a share from 1 to 100 % of realised profit and opens at 50 %. A drag between two bots already wired asks to disconnect them. A release on empty space asks to remove the bot's only outgoing wire, or offers its outgoing and incoming wires one entry each where it has more than one (`src/gui/main_tabs/bot_visualizer_surface.py, in WireBoard.finish_drag`).

A right-click on a wire in the Qt build offers Disconnect Wire, and Disconnect Both Directions where a wire runs back the other way. A drag that removes a wire asks first, opens on No and names the wire's rate (`src/gui/bot_visualizer.py, in BotVisualizationTab._confirm_wire_removal`). The right-click menu and the picker both remove the pair from the stored list as well as from the overlay (`src/gui/bot_visualizer.py, in BotVisualizationTab.remove_wire`).

One method decides what a release means, so both builds ask the same question in the same words.

`src/gui/main_tabs/bot_visualizer_surface.py, in BotVisualizerModel.finish_drag`

```python
    def finish_drag(self, source_id: str, target_id: str) -> Optional[dict]:
        """Set ``panel`` to what a wire drag from ``source_id`` asks for next.

        ``WireBoard.finish_drag`` decides the outcome; this turns it into
        the rate box, the disconnect confirmation or the wire picker the
        screen shows.
        """
```

### Quick Routing

The Quick Routing column holds three zones: the source list, the Rate field between them, and the destination list. [The Dynamic ReWire group](#dynamic-rewire) sits in the same column.

Connect, Disconnect and Disconnect All each ask first, and each question opens on No. Where the Connect or the Disconnect question cannot open, the press counts as No (`src/gui/visualizer/quick_routing.py, in QuickRoutingMatrix._confirm_mass`). The Connect question warns that existing rates on the ticked pairs are overwritten.

Every routing button refuses out loud rather than doing nothing. Connect checks the rate first, then its range, then the two columns, then a rate of 0, then the pairs left once a bot wired to itself drops out, then the 100 % rule (`src/gui/main_tabs/quick_routing_surface.py, in QuickRoutingModel.connect_clicked`). A rate that is not a number answers "Rate 'abc' is not a number. Enter a percentage between 0 and 100." Disconnect refuses no source, no destination, and pairs that are each one bot.

`src/gui/visualizer/quick_routing.py, in QuickRoutingMatrix._on_connect_clicked`

```python
if not (0.0 <= pct <= 100.0):
    self._reject(f"Rate {pct} is outside 0–100%.")
    return
if not sources:
    self._reject("No SOURCE bots are checked.")
    return
if not dests:
    self._reject("No DESTINATION bots are checked.")
    return
if pct <= 0:
    self._reject(
        "Rate is 0% — that would create wires that route " "nothing."
    )
    return
```

### The stored wire list

A wire is stored once, under `smart_wires` at the top level of the fleet file. Connect, Disconnect, the drag, the right-click and the picker all write that one list through one function. Connect adds a wire, a second Connect on the same pair replaces its share, and Disconnect drops it.

Disconnect All answers the pairs the list held. Each pair becomes one `wire.removed` on the bus, which the bot manager turns into an unregister on the wire manager (`src/trading/bot_container.py, in BotManager._on_wire_removed_mgr`). The overlay empties as the messages arrive, and the next launch paints nothing back.

A write is refused when the load it came from carries no fleet, because a failed read answers an empty load. The file stays as it is, and the log or the page names the refusal (`src/gui/bot_visualizer.py, in BotVisualizationTab._save_bot_state_dict`).

At launch each stored wire goes out again as `wire.created`, and the tab counts the wires the overlay took. A shortfall writes one warning line (`src/gui/bot_visualizer.py, in BotVisualizationTab._hydrate_wires_from_disk`).

`src/gui/main_tabs/bot_visualizer_surface.py, in apply_routes`

```python
def apply_routes(state: dict, add: list, remove: list) -> dict:
    """Write each ``add`` pair into ``WIRES_KEY`` and drop each ``remove`` pair.

    ``stored_wires``, ``clear_all_routes`` and ``hydration_plan`` read
    that same list, and ``WireSetRefused`` leaves it unwritten where
    ``routes_refusal`` names a reason.
    """
```

### A bot's shares, read together

A bot's wires together carry at most 100 % of its Profit, as [How a wire carries Profit](../05-novel-concepts.md#how-a-wire-carries-profit) states. A save that breaks that rule, or sets a share below zero, is refused before anything is written, and the screen says why.

In the Qt build the rate box and Quick Routing each show the reason in a message box, and Quick Routing shows it before its question. The React drag box opens again with the reason above the prompt, and it refuses a share of 0 in the words Quick Routing uses for a rate of 0. The stored wire list refuses the same change (`src/gui/main_tabs/bot_visualizer_surface.py, in routes_refusal`), and so do the live, Paper and Simulator wire managers.

`src/gui/main_tabs/bot_visualizer_surface.py, in BotVisualizerModel.answer_panel`

```python
refusal = (
    board_refusal(self.board.wires, source, target, share)
    or zero_share_refusal(share)
    or self._save_refusal([[source, target, share]], [])
)
```

### The React page saves a wire as the Qt tab does

The React host takes each wire message, made or removed, onto its board from build, and drops both subscriptions when the tab closes (`src/gui/react_bot_swarm_tab.py, in BotSwarmReactTab._subscribe_to_wires`). A page built again reads the saved wires back.

OK in the React drag box writes the wire into the saved fleet before the page draws it. Connect, Disconnect and Disconnect All draw their question on the page, in the words the surface publishes. Yes saves the change and No saves nothing, and a press that carries no reply is refused (`src/gui/main_tabs/quick_routing_surface.py, in LiveRoutingTab.ask`).

Each saved change goes out as the same two messages the Qt tab sends: one bot log line and one wire message.

`src/gui/react_bot_swarm_tab.py, in BotSwarmReactTab.take`

```python
for topic, named in surface.bus_messages(fresh):
    self._routes.emit(topic, **named)
```

### The bench rows

In the Qt build, + Add Sim Bot adds a Simulator bench row. A row holds an id from SIM-01, a pair, a preset, a capital from $10 to $999,999 that opens at $400, a status, a P/L dash, Run and a cross. Run flips the row's own label and status and starts no session. Run All and Stop All press each row's own Run, and the summary counts the rows running (`src/gui/bot_visualizer.py, in BotVisualizationTab._create_sim_bot_row`). The Paper bench works the same way with Start, as [the Paper Swarm sub-tab](paper-trader.md#the-paper-swarm-sub-tab) states.

The React page draws the six bench buttons and no bench row. No button carries a handler, and each mouse-over says so (`src/gui/main_tabs/bot_visualizer_surface.py, in LAYER_BUTTON_IDLE_TOOLTIP`). One surface declares both benches: the row ids, the summary lines and the answer to a row's Run press (`src/gui/main_tabs/bot_visualizer_surface.py, in bench_toggled`).

## Dynamic ReWire

A Dynamic ReWire group sits under the Rate field in the Quick Routing column, in both builds. The Qt group is drawn by `src/gui/visualizer/quick_routing.py, in QuickRoutingMatrix._build_rewire_group`, and the React group by `src/gui/web/quick_routing.js, in RewireGroup`.

Both groups draw the words and the values that one list names, and both save through one pass object (`src/gui/main_tabs/quick_routing_surface.py, in rewire_view`).

| Field | What it holds | At first |
| ----- | ------------- | -------- |
| Time frame | A whole number, never below 1, and a unit: Hours, Days, Weeks or Months. A month is a calendar month. | 1 Hours |
| Transfer rate | The share of each sale's Profit that every Dynamic ReWire wire carries, above 0 and at most 100 % | 25 % |
| Methodology | Highest to lowest profit, or Lowest to highest profit | Highest to lowest profit |
| On | Runs a pass at once, then once per time frame | Off |

A change is saved at once. A value the group cannot hold is refused with its reason, and the saved value stays. The Qt build shows the reason in a message box, and the React page shows it under the routing buttons. The settings file holds the group and the time of the last pass in one field (`src/core/settings.py, in AppSettings`).

`src/trading/dynamic_rewire.py, in RewireSettings`

```python
enabled: bool = False
frame_count: int = FRAME_COUNT_MIN
frame_unit: str = HOURS
rate_pct: float = DEFAULT_RATE_PCT
methodology: str = HIGH_TO_LOW
last_run_s: float = 0.0
```

### What one Dynamic ReWire pass does

A pass reads each live bot's realised profit over the time frame: the profit of its sells at or after the frame start, each sell matched first in first out against the buys before it. A live bot is a bot running in the live fleet. The figure comes from the fill history the bot's exchange walk already holds, so a pass makes no venue call. A bot whose fill history is not complete holds no reading, and the pass leaves it out (`src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.realised_since`).

A month counts on the calendar. A day past the end of a shorter month holds to that month's last day, so one month back from 31 March lands on the last day of February (`src/trading/dynamic_rewire.py, in frame_start_s`).

The pass ranks the bots of each wallet, highest profit first, and two equal profits rank by bot id. Each wallet ranks apart, because a wire moves dollars only inside one wallet, as [Routing the profit](#routing-the-profit) states. The first bot pairs with the last, and the second with the second last. Each pair with a profit gap gets one Dynamic ReWire wire at the transfer rate, and a pair with equal profits gets none. Under Highest to lowest profit the wire runs from the higher earner to the lower, and under Lowest to highest profit it runs the other way.

Before it makes a wire, the pass removes each Dynamic ReWire wire between two ranked bots that no pair names. A Dynamic ReWire wire with an end that holds no reading stays. The pass then makes each named wire, or changes the share of its own wire. It skips a pair that an operator wire holds, and a share that would take the source past 100 % of its Profit. Each skip writes one Trading Gate Activity line that names the reason, and no operator wire changes (`src/trading/dynamic_rewire.py, in plan_steps`).

Each change goes out on the bus with the maker Dynamic ReWire, as the two wire messages every press sends. The wire manager registers it, both grids draw it, and the fleet save writes it with its maker. A step the wire manager does not take writes one line (`src/trading/dynamic_rewire.py, in DynamicRewire._send`). Each pass ends with one line that counts the bots ranked and the wires made, changed, removed and skipped.

`src/trading/dynamic_rewire.py, in planned_pairs`

```python
for at in range(count // 2):
    high_id, high = ranked[at]
    low_id, low = ranked[count - 1 - at]
    if high <= low:
        continue
    if methodology == HIGH_TO_LOW:
        pairs.append((high_id, low_id))
    else:
        pairs.append((low_id, high_id))
```

### When a Dynamic ReWire pass runs

Turning the switch on runs a pass at once. While the switch is on, a timer asks each minute whether a pass is due, and a pass falls due one time frame after the last one. A pass that finds no wallet with two readings moves no wire and keeps the time of the last pass. It writes one Trading Gate Activity line for that due moment, and the next check tries again. Turning the switch off stops the passes, and Dynamic ReWire's wires stay as they are.

`src/trading/dynamic_rewire.py, in DynamicRewire.tick`

```python
held = self.settings()
if not held.enabled:
    return None
due = frame_due_s(held.last_run_s, held.frame_count, held.frame_unit)
if self._clock() < due:
    return None
return self.run_pass()
```

### What a restart keeps of Dynamic ReWire

The settings file keeps the group and the time of the last pass, and Dynamic ReWire's wires come back from the fleet file as [Who made each wire](#who-made-each-wire) states. After a restart the next pass falls one time frame after the last pass saved before it. The launch builds the pass object before the window, so both groups open on the saved values.

`main.py, in main`

```python
rewire = install_rewire(DynamicRewire.for_fleet(settings, bot_manager, bus))
rewire_timer = QTimer()
rewire_timer.timeout.connect(rewire.tick)
rewire_timer.start(PASS_CHECK_MS)
```

### Who made each wire

Each wire records who made it: the operator or Dynamic ReWire. A drag, Connect, a topology adopt and a push to Paper or the Simulator each make an operator wire, and a press on a Dynamic ReWire wire makes it an operator wire. Disconnect, Disconnect All and the right-click remove a wire of either maker (`src/gui/main_tabs/bot_visualizer_surface.py, in apply_routes`).

Dynamic ReWire may make a wire between two bots that have none, and may change or remove a wire it made. The wire manager refuses it any change or removal of an operator wire, and the refusal names the wire. The maker changes no share, cap or booking.

Each saved wire row keeps its maker, so a save, a restart and a fleet import change no maker. A saved row with no maker loads as an operator wire. The launch and the Qt build send each saved wire again with its saved maker (`src/trading/container/restore.py, in StateRestoreMixin.restore_smart_wires_from_state`). The Paper and Simulator wire managers keep the maker the same way.

`src/trading/smart_wire.py, in WireMakers.refusal`

```python
if type(maker) is not str or maker not in WIRE_MAKERS:
    return MAKER_UNREADABLE_FORMAT.format(
        maker=maker, operator=OPERATOR_MAKER, rewire=REWIRE_MAKER
    )
if (
    maker == REWIRE_MAKER
    and held
    and self.maker_of(source_id, target_id) == OPERATOR_MAKER
):
    return OPERATOR_WIRE_REFUSAL_FORMAT.format(
        act=act, source=source_id, target=target_id
    )
return None
```

## Routing the profit

What a wire carries, the outflow cap that keeps a funder's own growth, and the whole-cent booking are in [How a wire carries Profit](../05-novel-concepts.md#how-a-wire-carries-profit).

The wire manager owns the topology and one ledger per bot (`src/trading/smart_wire.py, in SmartWireManager`).

| Method | What it does |
| ------ | ------------ |
| `register_wire` | Adds an edge carrying its own percentage and its maker |
| `unregister_wire` | Drops one edge unless Dynamic ReWire asks to drop an operator wire, and gives back the dollars it carried |
| `get_outgoing_wires` | Answers one bot's targets and percentages, which the bot reads on each sale to move that percentage of the sale's Profit (`src/trading/scrumming/wire_routing.py, in WireRoutingMixin._route_scrum_proceeds_via_wires`) |
| `book_transfer` | Books one transfer onto both ledgers — the two wire totals and the target's provenance line for the funder |
| `export_wires`, `import_wires` | Carry the topology, each wire's maker and the dollars it carries through a save and a restart |
| `export_ledgers`, `import_ledgers` | Carry the provenance through the same |

A wire moves dollars only between two bots on one exchange and one currency (`src/trading/scrumming/wire_routing.py, in WireRoutingMixin._shares_wallet`).

Each wire's share is held to the outflow cap, split evenly across the bot's wires. The cap reads the target balance, the band edges, the cash the next fold needs, the cash on hand and the growth the cycle has not yet kept (`src/trading/scrumming/wire_routing.py, in WireRoutingMixin._outflow_cap_pct`).

### What a sale sends along a wire

The re-zero price a sale's Profit reads is the sale price less the Minimum Opposing Trade Distance with no band. The last check before a re-zero buy reads the same distance, so a wire never takes the dollars that buy needs (`src/trading/otd_math.py, in DistanceSettings.rezero_pct`).

Each share writes one line to the Trading Gate Activity on the selling bot (`src/trading/scrumming/wire_routing.py, in WireRoutingMixin._route_one_wire`).

- WIRE BOOKED names the whole cents that go to the target and the dollars that stay carried on the wire.
- WIRE CARRIED names a share that only joins the dollars the wire carries.
- WIRE HELD names a sale that leaves no Profit, a target missing from the fleet or trading another wallet, or a share the outflow cap brings to zero.
- WIRE OUT sums what left the bot across its wires and what it kept.

A booking also writes one WIRE INCOME line on the receiving bot. Where no open Fold Tranche's Min rebuy $ sits below its venue VWAP, it writes a WIRE INCOME PENDING line that names why.

Paper and the Simulator split a sale's Profit the same way, in whole cents with the rest carried (`src/paper/paper_wire.py, in PaperWireManager.distribute_sale_profit` and `src/simulator/sim_wire.py, in SimWireManager.distribute_sale_profit`).

`src/trading/scrumming/wire_routing.py, in WIRE_BOOKED_FORMAT`

```python
WIRE_BOOKED_FORMAT = (
    "WIRE BOOKED ({label}): ${booked:.4f} to {target}, from {pct:.2f}% of this "
    "sale's ${profit:.4f} Profit (${share:.4f}) and the ${before:.4f} the wire "
    "carried. ${after:.4f} stays carried on the wire."
)
WIRE_CARRIED_FORMAT = (
    "WIRE CARRIED ({label}): ${share:.4f} for {target}, {pct:.2f}% of this "
    "sale's ${profit:.4f} Profit, joins the ${before:.4f} the wire carried. The "
    "wire now carries ${after:.4f} and books it once it reaches ${step:.2f}."
)
```

### What a wire carries through a restart

The dollars a wire carries are saved in its row of the fleet file and come back at a restart. A wire that Disconnect, Disconnect All, a Dynamic ReWire pass or a bot removal takes away gives its carried dollars back to the selling bot as wire credit. One WIRE CARRY RETURNED line names them (`src/trading/scrumming/wire_routing.py, in WireRoutingMixin.take_back_wire_carry`).

`src/trading/smart_wire.py, in SmartWireManager.export_wires`

```python
{
    "source_id": str(src),
    "target_id": str(tgt),
    "pct": admitted_pct,
    MAKER_KEY: self._makers.maker_of(src, tgt),
    CARRY_KEY: float(self._carries.carried(src, tgt)),
}
```

### The percent a wire is allowed to carry

One rule decides whether a stored percent is a number. Every reader of the topology reads it through that rule, so a percent the Bot Swarm tab draws as an em dash can never route a share (`src/trading/smart_wire.py, in routable_pct`).

A bool is refused by name, because `float(True)` answers 1.0 and a saved `true` would stand as a one percent wire nobody set. The wire manager refuses that kind before it stores anything, a sale routes a share only from a percent the manager stored, and a save drops such a row and logs which route is gone. The Paper and Simulator wire managers read the same two functions, so the three engines admit and refuse the same values.

`src/trading/smart_wire.py, in pct_kind_refusal`

```python
if type(pct) is bool:
    return (
        f"pct must be a number, not a {type(pct).__name__}; "
        f"float({pct!r}) answers {float(pct)} and nothing stored "
        f"that figure"
    )
return None
```

## The per-bot ledger

Three readings on each bot's ledger answer where its capital came from and how much of it sits above the maturity threshold.

| Reading on `BotLedger` | Answers |
| ---------------------- | ------- |
| `predominant_source` | Which bot sent the most of what this one holds |
| `mature_profit_total` | The capital above the bot's maturity threshold |
| `mature_profit_available` | The mature figure less the allocated figure a saved ledger carries; no code writes that figure |

No code calls `src/trading/smart_wire.py, in SmartWireManager.record_profit`, the one method that adds to a ledger's profit, so a ledger's profit holds what its saved row carries. No screen draws the ledger's mature readings.

### Maturity

Maturity is a growth threshold, not an age and not a share. The threshold and the MATURE column that sums it across the fleet are in [Portfolio Information Panels](portfolio-panels.md).

One function decides maturity everywhere (`src/trading/smart_wire.py, in mature_profit_usd`). The per-bot ledger reads it against the bot's seed capital, and the header strip reads it against the exchange cost basis of each bot's holdings, so the two readings cannot disagree about what mature means.

`src/trading/smart_wire.py, in BotLedger.mature_profit_total`

```python
return mature_profit_usd(
    self.starting_balance, self.starting_balance + self.total_profit
)
```

### What the provenance breakdown counts

The breakdown is one line per funder, biggest amount first. A line is the running total that funder has supplied to this bot: the seed the bot started with, plus every wire transfer that funder has sent it since. The seed sits under the key `SEED` when no bot funded the creation, and under the funding bot's own id when one did.

One method writes the map, and it moves three figures together: the source ledger's outgoing total, the target ledger's incoming total, and the target's breakdown line for the source. Every sale, manual sale, detonation and Shadow exit books through the one wire router, so a transfer cannot reach the totals without reaching the breakdown (`src/trading/scrumming/wire_routing.py, in WireRoutingMixin._route_scrum_proceeds_via_wires`).

An amount no reading admits books nothing and answers False, so the totals and the breakdown a ledger holds stay readable. A breakdown line already unreadable keeps the figure it has, because adding to it would turn a line the tab draws as an em dash into one it draws as money.

The predominant funder row reads the largest line other than `SEED`. A bot no wire has funded has no such line, so the row reads — (SEED-funded only) (`src/trading/smart_wire.py, in BotLedger.predominant_source`).

Paper and the Simulator book the same three figures in their own managers, so the same wiring reads the same breakdown on all three screens (`src/paper/paper_wire.py, in PaperWireManager._book` and `src/simulator/sim_wire.py, in SimWireManager._book`).

`src/trading/smart_wire.py, in SmartWireManager.book_transfer`

```python
target_ledger = self._ledgers.get(str(target_id))
if target_ledger is not None:
    target_ledger.wired_in += amount
    try:
        held = float(target_ledger.provenance.get(funder, 0.0))
    except (TypeError, ValueError):
        held = math.nan
    if math.isfinite(held):
        target_ledger.provenance[funder] = held + amount
```

### The Provenance group

A bot's settings window carries a Bot Swarm tab, and its Provenance group draws three rows: the starting balance, the predominant funder and the provenance breakdown. The breakdown row keeps its own style and wraps its words. The funder row draws an em dash for a ledger that refuses to name a funder. The group draws no mature figure.

The summary box at the top of the tab is headed Swarm Connections & Capital Flow, and its words are declared in the same place as the Provenance heading. A Qt group box reads a single ampersand as a shortcut mark, so the three Qt screens read a doubled form, and the panel scripts read the plain title out of the payload. No drawing surface spells either heading, so changing a heading is one edit in one file.

| Screen | Where |
| ------ | ----- |
| Live | `src/gui/live_settings/bot_swarm_tab.py` |
| Paper | `src/gui/paper/paper_bot_swarm_tab.py` |
| Simulator | `src/gui/simulator/sim_bot_swarm_tab.py` |
| The shared model the panel reads | `src/gui/main_tabs/bot_swarm_tab_surface.py` |

`src/gui/main_tabs/bot_swarm_tab_surface.py, in SUMMARY_GROUP_TITLE`

```python
SUMMARY_GROUP_TITLE = "Swarm Connections & Capital Flow"
PROVENANCE_GROUP_TITLE = "Provenance"
# A QGroupBox title reads a single ampersand as a mnemonic mark, so Qt takes two.
SUMMARY_GROUP_TITLE_QT = SUMMARY_GROUP_TITLE.replace("&", "&&")
PROVENANCE_GROUP_TITLE_QT = PROVENANCE_GROUP_TITLE.replace("&", "&&")
```

## Landing the profit

An arriving credit lands on the receiving bot's Fold Tranches below its venue VWAP, never on a Standing Tranche, or waits in its pool, as [Provenance](../05-novel-concepts.md#provenance) states. Each arrival adds one detail entry to each Fold Tranche it lands on (`src/trading/scrumming/wire_routing.py, in WireRoutingMixin._add_wire_credits`). The bot bounds how many entries a Fold Tranche holds (`src/trading/scrumming/wire_routing.py, in WireRoutingMixin._compact_wire_credits`).

Credits waiting in the pool are routed income, never a Fold Tranche.

## The Fold Tranche queue

One mixin owns the queued Fold Tranches, the order a fold pays them in and the lifetime counters, and it places no orders (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin`). How a fold pays them is in [How a fold pays Fold Tranches](../05-novel-concepts.md#how-a-fold-pays-fold-tranches).

A fold from the tick runs four methods, in this order (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._reached_fold_plan`).

| Method | Step |
| ------ | ---- |
| `_fold_eligible_tranches` | Selects what may fold at the current price |
| `_fold_discharge_order` | Fixes the order they discharge in |
| `_reached_fold_plan` | Builds the plan from each Fold Tranche the fold's price reaches, a marked one only for a Manual Fire buy |
| `_pay_reached_tranches` | Books the share of each planned Fold Tranche the fill's own price reaches, through `_settle_fold_plan` |

### Merge, combine, despawn and clear

**Merge.** One sale that walks many lots queues one Fold Tranche, unless the trend is strong (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._bound_new_fold_tranches`). It moves dollars and loses none. A sale's dollars for a chunk it sells at or past the chunk's transit go back to the partially filled Fold Tranche, and its other dollars open its own Fold Tranche, as [How a partially filled Fold Tranche grows](../05-novel-concepts.md#how-a-partially-filled-fold-tranche-grows) states.

**Combine.** Two queued Fold Tranches within a tenth of a percent in price combine each time a sale queues one, as [How a Fold Tranche is built](../05-novel-concepts.md#how-a-fold-tranche-is-built) states (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._combine_fold_tranches_within_distance`). A marked Fold Tranche neither combines nor takes one in.

**Despawn.** An aged Fold Tranche leaves the queue outright, and the queue total recomputes from what is left. The count lands in the discarded counter, not the closed one, because a closed Fold Tranche is one that folded. Opened less closed less discarded therefore equals what is queued. A marked Fold Tranche stays at any age, one with no readable age stays, and nothing leaves while a hold is named.

An aged Stack Tranche that holds an open order on the venue stays and is counted, because removing it would leave that order with nothing tracking it. The threshold reads the same helper the settings box reads, so the sweep and the box cannot disagree about a stored value (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._despawn_threshold_days`).

Two removers touch the Stack Tranches: the age sweep and the operator's Clear. Both move the one discarded counter, and Clear also keeps a Stack Tranche that holds an open order (`src/trading/scrumming_bot.py, in ScrummingBot.clear_stack_tranches`).

**Clear.** Clear discards every queued Fold Tranche but a marked one and trades nothing. Holdings, the main lots, the target balance and the pooled wire credits all stay, and the report warns when pooled credits remain (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin.clear_fold_tranches`).

The sweep's report names its counts as the preview beside it does, and its line says removed.

`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._despawn_aged_tranches`

```python
report = {
    "threshold_days": _days,
    "fold_removed": 0,
    "stack_removed": 0,
    "stack_kept_live_order": 0,
    "ageless_kept": 0,
    "usd_removed": 0.0,
}
```

### One admission rule for every lifetime counter

Opened less closed less discarded equals what is queued only while every term reads the same way. One rule reads them all, and it admits a whole number and nothing else (`src/trading/container/config.py, in as_whole_count`). A stored flag, a text number, a not-a-number, an endless number, a fraction and a whole number too large for a float each answer "no usable count", and none of them raises. The header strip's count cells and the fleet totals read the same rule.

Seven counters read it: the four fold counters, the scrum-sells counter and the two stack counters.

| Reader | What a refused counter does there |
| ------ | --------------------------------- |
| `src/trading/scrumming/state_io.py, in admitted_counter` | Reads as zero and names the bot, the field and the stored type in the log |
| `src/gui/live_settings/fold_tokens.py, in fold_lifetime_counter` | Returns no count and logs the same three facts |
| `src/gui/live_settings/stack_tranches_tab.py, in StackTranchesTabMixin._stack_lifetime_counter` | The same, for the two stack counters |
| `src/gui/main_tabs/fold_tranches_tab_surface.py, in guarded_count` | The same reading, for the second build |
| `src/gui/main_tabs/stack_tranches_tab_surface.py, in lifetime_counter` | The same reading, for the second build |

The Paper and Simulator panels are forks of the Live ones and read the same rule. Both fold forks call `fold_lifetime_counter`, the one reader all three fold panels share. Each stack fork carries its own `_stack_lifetime_counter`, so no screen reaches from the Simulator into Live to read a count.

| Panel | Reader |
| ----- | ------ |
| `src/gui/paper/paper_fold_tranches_tab.py` | `fold_lifetime_counter` |
| `src/gui/simulator/sim_fold_tranches_tab.py` | `fold_lifetime_counter` |
| `src/gui/paper/paper_stack_tranches_tab.py` | `_stack_lifetime_counter` |
| `src/gui/simulator/sim_stack_tranches_tab.py` | `_stack_lifetime_counter` |

The Electron Fold Tranches panel takes its colours, sort orders, column tooltips, row heights and step names from one bridge method. That module reads no bot and no stored field, so no counter reaches its ratio (`src/gui/main_tabs/fold_tokens_surface.py, in view_model`).

The counter reader sits on both halves of the save path, so a counter the panel will not print is a counter the file will not store. A stored flag writes back as zero, and the log names the field.

On screen a refused counter draws an em dash and never a number. The Cycle close ratio row and the Fill ratio row each say a counter is unreadable rather than work out a share from the terms they can still read. The Clear Lifetime Counters button stays live and its confirmation prints the dash, so an unreadable count never stops the operator from zeroing the counters.

## Where the fleet comes from

One file is the only source of the bots, and of their wires, ledgers, Fold Tranches and Stack Tranches with them (`src/core/state_manager.py, in StateManager`). Two restore methods rebuild the fleet and its topology from it, and one save method writes it back (`src/trading/container/restore.py, in StateRestoreMixin.save_all_state`). A restored bot connects to nothing and places no order until the operator starts it.

The topology comes back through the wire restore, which sends each wire again on the bus (`src/trading/container/restore.py, in StateRestoreMixin.restore_smart_wires_from_state`). A save carries forward every bot record it does not hold in memory, so a bot's record leaves the file only through `src/core/state_manager.py, in StateManager.delete_bot`.

`src/trading/container/restore.py, in StateRestoreMixin.restore_bots_from_state`

```python
def restore_bots_from_state(self, state: dict) -> list[str]:
    """Recreate every persisted bot in IDLE state; return the ids restored.

    Connects to no exchange and places no order. Each restored bot carries
    a ``_restored`` flag and stays IDLE until the operator starts it, which
    is what triggers the exchange sync before any trading.
    """
```

### A sealed fleet

With no password set, the wire list sits at the top level of the fleet file. With a password set, each save moves the bots, the bot count, the wires and the ledgers into one sealed field, and the top level carries a plain-text latch in their place (`src/core/state_manager.py, in StateManager._sealed_for_disk`). A session that holds the key puts all four back on load (`src/core/state_manager.py, in unseal`).

A routing row label is the pair and the short id while the fleet is open. While the fleet is sealed there is no pair to read, so the row says SEALED, as in SEALED [UNIT-A1], instead of a question mark (`src/gui/main_tabs/quick_routing_surface.py, in LiveRoutingTab.state_symbol`). The Qt panel answers the same word (`src/gui/visualizer/quick_routing.py, in QuickRoutingMatrix._symbol_for`). The label is formatted before the panel takes its values, so both builds draw one string. The privacy dot still masks a sealed row.

A question mark stays for a bot the stored settings cannot answer for (`src/gui/main_tabs/quick_routing_surface.py, in UNKNOWN_SYMBOL`). A sealed fleet and a bot with no stored symbol are two readings, and the row draws them apart. A sealed load carries no bots, so a press on it writes no wire, as [The stored wire list](#the-stored-wire-list) states.

## Capital claims

When a bot places, resizes and loses its claim, and each line the claim registry writes, are in [Capital reservation lines](console.md#capital-reservation-lines).

One registry holds every bot's claim on an asset, counted in that asset's units (`src/trading/capital_reservation.py, in CapitalReservationRegistry`). A bot finds it through its own resolver (`src/trading/scrumming/capital_reservation_mixin.py, in CapitalReservationMixin._crr`).

A bot claims the units its target balance buys at the current price, plus a tenth, held to the holdings no other bot claims (`src/trading/scrumming/capital_reservation_mixin.py, in CapitalReservationMixin._compute_reservation_qty`). Each claim gets a token, which its bot holds to update or release it.

The figure free for one bot is the holdings less every other bot's claim on that asset, never below zero.

`src/trading/capital_reservation.py, in CapitalReservationRegistry.effective_available`

```python
others_reserved = sum(
    r.qty
    for r in self._reservations.values()
    if r.asset == asset and r.bot_id != bot_id
)
effective = total_holdings - others_reserved
```

## A bot's settings window

Clicking a bot row opens the bot's own settings window, and the build decides which window opens (`src/gui/main_window.py, in MainWindow._on_bot_clicked`). The React build draws the header, the tab strip and every tab inside one web view, and the Qt build draws the widget tree those tabs describe. The Simulator opens its own fork of the window (`src/gui/variant_surface.py, in _qt_sim_bot_detail`).

The window's Bot Swarm tab and its other tabs are in [the window's other tabs](../06-trading-tab.md#the-windows-other-tabs).

### How the window opens

The React window is a subclass, not a rewrite. It replaces only the method that builds the widgets, so an edit travels the same route into the bot (`src/gui/react_bot_live_settings.py, in BotLiveSettingsReactDialog`). The window records an edit against what the bot holds, and Apply writes it (`src/gui/bot_live_settings.py, in BotLiveSettingsDialog._apply_changes`).

Each box on the React Settings tab keeps the operator's edit until Apply. The window records an edit only where the Qt control could hold it, and a list pick as its item (`src/gui/main_tabs/live_settings_tab_surface.py, in admitted_edit`).

Each tab draws through its own renderer module into a named empty space the window leaves for it. One table pairs each tab with that space, its module and the surface that builds its payload from the bot.

`src/gui/react_bot_live_settings.py, in TAB_PLAN`

```python
("Status", "status-page", "acervatorLiveStatus", "live_status_tab_surface"),
(
    "Settings",
    "settings-page",
    "acervatorLiveSettingsTab",
    "live_settings_tab_surface",
),
```

### A tab that refuses costs one tab

On the Qt side each tab builds inside a guard. A refusal adds a page that names the kind that refused and the value, so the other tabs still open and the operator's click still reaches a window (`src/gui/bot_live_settings.py, in BotLiveSettingsDialog._install_guarded_tab`). On the React side a refusing surface answers a fault payload for its one space, with its import and its model lookup inside the same guard, because one loop fills every space (`src/gui/react_bot_live_settings.py, in tab_payload`).

The Electron renderer's Bot Swarm shell names a list module that no file defines. Each of its four reads is guarded, so its list region draws nothing and raises nothing (`src/gui/web/bot_swarm_tab.js, in listApi`).

`src/gui/bot_live_settings.py, in BotLiveSettingsDialog._add_guarded_tab`

```python
try:
    page = self._wrap_scrollable(build())
except Exception as tab_exc:
```

## Bridge

Six bridge methods serve this screen and the swarm and tranche tabs of a bot's settings window, and the renderer modules carry the matching names (`src/core/desktop_bridge.py, in build_registry`).

| Bridge method | Serves |
| ------------- | ------ |
| `bot_visualizer.state` | The whole tab |
| `bot_swarm_tab.state` | The Bot Swarm tab in a bot's settings window |
| `bot_node.state` | One locust card |
| `wire_canvas.state` | The wire overlay on the grid |
| `quick_routing.state` | The Quick Routing column |
| `fold_tranches_tab.state` | The Fold Tranches tab in a bot's settings window |

Back to [the subsystem index](README.md).
