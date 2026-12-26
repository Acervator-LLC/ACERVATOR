# Bot Swarm Tab

(List View)

![](p30-i0.png)

Now: the Swarm tab has no list view and no View menu. It shows the bots as a grid of locust cards, with the Quick Routing column beside the grid.

Code: `src/gui/bot_visualizer.py, in BotVisualizationTab.__init__`

(Grid View)

![](p30-i1.png)

The Bot Swarm is a proprietary capital reinforcement network system that allows profit to be dynamically and strategically routed between positions. The primary intention of this is to accelerate accumulation curves. Smart Wires are dragged between active bots, or the quick connection matrix can be used to route multiple streams to different destinations. Each wire can carry a different percentage amount of profit. Profit sent over Smart Wires is registered at the destination as Wire Credits. These Wire Credits are then distributed into standing Fold Tranches which allow them to have a Surplus. That Surplus will be spent to increase the Target Balance up to the Maximum Growth Per Cycle. Yes, that is probably a mouthful, but hopefully the settings and names are, for the most part, self-explanatory.

Now: Wire Credits land only on the open Fold Tranches whose Min rebuy $ sits below the position's venue VWAP. They never land on a Standing Tranche. [Provenance](../05-novel-concepts.md#provenance) describes the rule.

Code: `src/trading/scrumming/sizing.py, in wire_credit_tranches`; `src/trading/scrumming/sizing.py, in wire_landing_shares`

Reference. The Bot Swarm tab shows the capital reinforcement network: the bots and the Smart Wires between them. This page also tells how the program books and lands the Profit a wire carries.

Code: `src/gui/bot_visualizer.py, in BotVisualizationTab`; `src/trading/smart_wire.py, in SmartWireManager`

## What builds it

The tab bar names this tab Swarm. At each start, Swarm is the sixth tab from the left. [The tab bar](../08-tabs.md#the-tab-bar) sets the order and the look of every tab.

Code: `src/gui/main_tabs/main_window_surface.py, in SWARM_TAB`; `src/gui/main_tabs/main_window_surface.py, in BAR_TAB_ORDER`

The main window builds the Swarm tab once, during its own build. The Qt build gets the Qt tab. Every other build gets the React tab, which is the default. The React tab draws the whole screen in one web view. If the React tab fails to build, the window writes one warning and builds the Qt tab.

Code: `src/gui/main_tabs/bot_swarm_tab.py, in BotSwarmTabMixin._build_bot_swarm_tab`; `src/_variant.py, in DEFAULT_VARIANT`

```python
def _build_bot_swarm_tab(self) -> None:
    """Build the Bot Swarm tab and add it to the main tab widget."""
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

Code: `src/gui/main_tabs/bot_visualizer_surface.py, in TAB_TITLES`

| Sub-tab | What it holds | Code |
| ------- | ------------- | ---- |
| Bot Swarm | The live fleet as locust cards, the wires between them, and the Quick Routing column | `src/gui/bot_visualizer.py, in BotVisualizationTab.__init__` |
| Simulator Swarm | Bench rows the operator adds in the Qt build, as [The bench rows](#the-bench-rows) describes | `src/gui/bot_visualizer.py, in BotVisualizationTab._create_sim_bot_row` |
| Paper Swarm | Bench rows the operator adds in the Qt build, as [the Paper Swarm sub-tab](paper-trader.md#the-paper-swarm-sub-tab) describes | `src/gui/bot_visualizer.py, in BotVisualizationTab._create_paper_bot_row` |

### The React page

The React tab holds the page in one web view. Each press on the page goes to the tab as one action. The tab applies the action, and the page draws again from the values the tab sends back.

Code: `src/gui/react_bot_swarm_tab.py, in BotSwarmReactTab`; `src/gui/react_bot_swarm_tab.py, in BotSwarmReactTab.take`

Sometimes the page asks for values that belong to another screen. Those questions go through the same list of named requests that the desktop shell reads. The desktop shell is the Electron front end. As a result, the page and the shell read one set of values.

Code: `src/gui/react_bot_swarm_tab.py, in BotSwarmReactTab._other_surface`; `src/core/desktop_bridge.py, in build_registry`

The page fills the full height of the window. A sub-tab that is not on show takes no space. The locust grid and the Quick Routing column sit below the header row, so every control on the page stays in reach.

Code: `src/gui/react_bot_swarm_tab.py, in TAB_STYLE_ASSETS`; `src/gui/web/bot_visualizer.js, in LayerPane`

A developer tool tracks how far each screen has moved to React. It uses this tab as one of its known-good examples: a Qt file with its React module beside it.

Code: `tools/conversion_state.py, in CONTROLS`

The page loads these scripts, in this order.

Code: `src/gui/react_bot_swarm_tab.py, in TAB_SCRIPT_ASSETS`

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

This row starts with the title, the drag hint and the identifier privacy dot. To the right sit the Privacy Mode button, the Exchange menu, the Theme menu and the Wires slider. The hint reads "Drag between bots to connect • Right-click wire to disconnect". [Every control the tab carries](#every-control-the-tab-carries) lists what each control does.

Code: `src/gui/main_tabs/bot_visualizer_surface.py, in HEADER_HINT`

The Exchange menu lists only the exchanges the fleet trades on. When the last bot on an exchange leaves, the menu goes back to All.

Code: `src/gui/main_tabs/bot_visualizer_surface.py, in BotVisualizerModel.set_exchange`

The Theme menu offers four palettes: Nebula, Matrix, Quantum Circuit and Deep Ocean. It opens on Quantum Circuit. The Wires slider sets how solid the wires look, and it opens at 100 %.

Code: `src/gui/visualizer/themes.py, in THEMES`; `src/gui/main_tabs/bot_visualizer_surface.py, in THEME_START_INDEX`; `src/gui/main_tabs/bot_visualizer_surface.py, in OPACITY_START_PCT`

Below the header row, the locust grid and the Quick Routing column sit side by side, with no gap between them. The column takes all the width the grid leaves.

Code: `src/gui/bot_visualizer.py, in BotVisualizationTab.__init__`

```python
            inner_hbox = QHBoxLayout()
            # No gap: _quick_routing_matrix takes every pixel the grid leaves.
            inner_hbox.setSpacing(0)
            inner_hbox.addWidget(self._grid_widget)
            inner_hbox.addWidget(self._quick_routing_matrix, stretch=1)
```

### The dot and the Privacy Mode button read one register

The register holds 25 masks, and the Trading tab writes to the same register. Each mask hides one kind of value on the screen. Both builds write the register and read it back.

Code: `src/core/privacy_mask_registry.py, in ALL_FIELD_IDS`

The dot turns one mask on and off: the mask over this tab's bot ids and market symbols. While that mask is on, the dot shows ○ in place of ●. The cards hide their bot ids and symbols, and each Quick Routing row reads `**** [********]`. The dot also redraws the Privacy Mode button. That button reads ON while any mask is on.

Code: `src/gui/main_tabs/bot_visualizer_surface.py, in BotVisualizerModel.toggle_identifier_mask`; `src/gui/main_tabs/bot_visualizer_surface.py, in BotVisualizerModel.any_mask_on`

```python
def any_mask_on(self) -> bool:
    """Whether ``mask_registry`` holds any mask on.

    Answers ``masked`` or ``any_masked`` with no registry.
    """
```

## The locust cards

Each bot draws as one locust card, in a grid eight cards wide. The Qt build paints each card itself. The React build draws the same card from the values the tab sends for it.

Code: `src/gui/main_tabs/bot_visualizer_surface.py, in GRID_COLS`; `src/gui/main_tabs/bot_node_surface.py, in build_view_model`

A card is 88 pixels wide and 108 pixels tall. Its top 78 pixels hold the locust, the market symbol, the growth figure, the P/L and the bot id. Three lines of facts sit below them.

Code: `src/gui/visualizer/bot_node.py, in CARD_HEIGHT_PX`

In the Qt build, one class paints each card.

Code: `src/gui/visualizer/bot_node.py, in BotNodeWidget`

```python
class BotNodeWidget(QWidget):
    """Paint one bot as a locust, fed by set_bot_data and animate.

    paintEvent reads stage_for, draws the wings, abdomen, thorax and head
    in that stage's colours, then the symbol, the P/L, the growth_text
    figure and the bot_id as text.
    """
```

### What a card shows

Each card draws eight pieces of text. The market symbol sits above the locust. Below the locust sit the growth figure, the P/L and the first eight characters of the bot id. Below the locust's box sit three lines: the run state, the trades line and the last price. A one-letter stage badge sits in the top right corner. The card shows no mode, timeframe or budget.

Code: `src/gui/visualizer/bot_node.py, in BotNodeWidget.paintEvent`

The palette from the Theme menu sets the card's background, the wings, the antennae, the run state colours and the P/L colours. It also sets the four corner brackets around each card. The figure above shows the Quantum Circuit palette with Privacy Mode off.

Code: `src/gui/visualizer/themes.py, in THEMES`

The P/L draws in the palette's success colour at zero and above, and in its error colour below zero. The locust's body shades from the stage's body colour to its trim colour. The bigger the P/L, the more solid the body looks. The growth figure and the badge draw in the trim colour.

Code: `src/gui/visualizer/bot_node.py, in BotNodeWidget.paintEvent`

When the pointer rests on a card, a box gives the bot's details. It names the market symbol, the run state, the mode, the price, the volume and the P/L. It also names the stage, the growth figure and the first twelve characters of the bot id. The box leaves the trades line out, so it holds twenty words at most.

Code: `src/gui/main_tabs/bot_node_surface.py, in TOOLTIP_FORMAT`

One mask hides the symbol, the bot id and the pointer box together, so a card is never half hidden. The Qt card and the React card draw the same eight pieces of text in the same places. The Qt card keeps its own copy of the sizes. Both builds take the trades line, its text size and the pointer box from one shared module.

Code: `src/gui/visualizer/bot_node.py, in BotNodeWidget.paintEvent`; `src/gui/main_tabs/bot_node_surface.py, in trades_text`

```python
p.drawText(
    QRectF(0, 2, w, 11),
    Qt.AlignCenter,
    _mask_or(symbol, "bot_swarm.identifiers"),
)
```

### The trades line fits the card

The trades line shows the bot's trade count. Where an order filled in pieces, the count of fills follows after a slash. The words trades / fills close the line. A plus sign after the count means the stored trade record does not yet hold the bot's whole history, so the count can still grow.

Code: `src/exchange/history_store.py, in figure_text`; `src/gui/main_tabs/bot_node_surface.py, in trades_text`

Where the line is wider than the card, its text gets smaller, half a point at a time. It starts at 5 points and stops at 4 points. The whole line then stays on the card, in both builds.

Code: `src/gui/main_tabs/bot_node_surface.py, in fitted_fact_pt`

```python
size = float(FACT_FONT_SIZE_PT)
while size > FACT_FONT_MIN_PT and width_at(size) > room_px:
    size -= FACT_FONT_STEP_PT
return max(size, FACT_FONT_MIN_PT)
```

### Four growth stages, set by realised profit

Each card sits in one of four growth stages. The stage comes from the bot's realised profit as a share of its cost basis. The exchange reports both figures. The 200 % line between the second and the third stage is the same figure that decides when a bot is mature.

Code: `src/gui/visualizer/growth_stage.py, in stage_for`; `src/trading/smart_wire.py, in MATURE_GROWTH_PCT`

| Stage | Realised growth | Main colours | Body | Code |
| ----- | --------------- | ------------ | ---- | ---- |
| Hopper | under 100 %, or no reading | grey and black | wing buds and two body bands | `src/gui/visualizer/growth_stage.py, in STAGE_FLOOR_PCT`; `src/gui/visualizer/growth_stage.py, in TERGITE_COUNT` |
| Fledgling | 100 to 199 % | red and white | three body bands | `src/gui/visualizer/growth_stage.py, in STAGE_FLOOR_PCT`; `src/gui/visualizer/growth_stage.py, in TERGITE_COUNT` |
| Immature adult | 200 to 299 % | silver | full size, four body bands | `src/gui/visualizer/growth_stage.py, in STAGE_FLOOR_PCT`; `src/gui/visualizer/growth_stage.py, in BODY_SCALE_RATIO` |
| Mature adult | 300 % and over | gold | three crown spines | `src/gui/visualizer/growth_stage.py, in STAGE_FLOOR_PCT`; `src/gui/visualizer/growth_stage.py, in CROWN_SPINE_COUNT` |

The four stage names come from the FAO Desert Locust Guidelines, part one, Biology and behaviour, by Symmons and Cressman. That guide names the hopper, the fledgling, the immature adult and the mature adult, in that order.

Code: `src/gui/visualizer/growth_stage.py, in STAGE_SOURCE`

The four stage floors sit together in one module.

Code: `src/gui/visualizer/growth_stage.py, in MATURE_FLOOR_PCT`

```python
HOPPER_FLOOR_PCT = 0.0
FLEDGLING_FLOOR_PCT = 100.0
IMMATURE_FLOOR_PCT = MATURE_GROWTH_PCT
MATURE_FLOOR_PCT = 300.0
```

### Where the growth figure comes from

One function turns the two exchange figures into the percentage. It gives no figure when the cost basis is missing or is not above zero.

Code: `src/gui/visualizer/growth_stage.py, in realised_growth_pct`

```python
    if not math.isfinite(basis) or not math.isfinite(profit) or basis <= 0.0:
        return None
    return profit / basis * PCT_SCALE
```

A second function reads the two figures from the bot's status. A bot with no exchange reading yet gets no percentage. Its card draws as a Hopper and shows a dash where the percentage goes, never a zero.

Code: `src/gui/visualizer/growth_stage.py, in growth_pct_from_stats`; `src/gui/visualizer/growth_stage.py, in growth_text`

The two figures reach the screen in each bot's status, beside its year-to-date totals.

Code: `src/trading/bot_container.py, in BotContainer.get_status`

### Every stage colour comes from the theme

No card holds a colour of its own. Each app theme carries a body colour and a trim colour for each stage. The bot id line takes its colour from the same theme.

Code: `src/gui/theme_engine.py, in ThemeTokens`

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

A new trade adds a ring and a few sparks to a card. While they show, the card repaints on every frame until they fade. A still card repaints once every 0.125 seconds, in both builds.

Code: `src/gui/visualizer/bot_node.py, in BotNodeWidget.animate`; `src/gui/main_tabs/bot_node_surface.py, in REPAINT_INTERVAL_S`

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

The wires draw on a clear layer over the locust grid. The layer takes mouse presses, so it covers the grid and nothing more. A wider layer would catch presses meant for the controls beside the grid. The layer shows on the Bot Swarm sub-tab and no other. Each wire shows its own percentage in a small, rounded dark badge.

Code: `src/gui/bot_visualizer.py, in BotVisualizationTab._reposition_wire_canvas`; `src/gui/main_tabs/bot_visualizer_surface.py, in canvas_shown_on_tab`

A new wire reaches the layer as one message on the program's message bus. The message bus carries messages from one part of the program to another. A drag, Quick Routing, the restore at start, an adopted topology and Dynamic ReWire all send the same message. The tab listens for that one message, so it hears about every new wire. A message for a pair that already has a wire changes that wire's share and adds no second wire.

Code: `src/gui/bot_visualizer.py, in BotVisualizationTab._on_external_wire_created`

```python
def _on_external_wire_created(self, event) -> None:
    """Add the ``wire.created`` event's wire to ``_wires`` when new.

    A repeated pair updates its pct and adds no second entry.
    """
```

The main window hears the same message, in both builds. For each new wire whose sending bot is in the fleet, it writes one line on the Live tab's Trading Gate Activity pane. The line names the sending bot, the receiving bot and the wire's share, such as "at 50% of each sale's Profit". While the sending bot's Profit Folding is off, the line adds a warning. It says that the bot's sales still send the wire its share, and that its folds grow no Target Balance.

Code: `src/gui/main_window.py, in MainWindow._on_wire_created`; `src/trading/scrumming_bot.py, in ScrummingBot._apply_fold_target_growth`

A sale sends each wire its share of that sale's Profit. A fold sends nothing along a wire.

Code: `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._route_scrum_proceeds_via_wires`

### A wire hangs as a catenary

A hanging cable takes a curve called a catenary, and each wire takes that curve. Its cable is 18 % longer than the straight distance between the two bots. Where two bots have a wire each way, the two wires hang at different depths, so both show. A wire between two bots in one column has no width to hang across, so it draws as a straight line.

Code: `src/gui/main_tabs/wire_canvas_surface.py, in slack_for_offset`; `src/gui/main_tabs/wire_canvas_surface.py, in CATENARY_SLACK_RATIO`

One module works out the curve, the badge place and the dot place, and both builds paint from it. A right-click in the Qt build measures against the same curve, so the pointer finds the wire that shows on the screen.

Code: `src/gui/main_tabs/wire_canvas_surface.py, in catenary_curve`; `src/gui/bot_visualizer.py, in BotVisualizationTab._wire_at_pos`

```python
    for at in range(count):
        x_at = x_from + span * at / (count - 1)
        points.append([x_at, lift - a * math.cosh((x_at - vertex_x) / a)])
```

### No two flow-rate labels overlap

Each percentage badge goes where its curve is flattest, which is the lowest point of the hanging wire. If another badge already sits there, the badge moves out along the curve. If no place on the curve is clear, the badge moves down in 20-pixel steps until it finds a clear place.

Code: `src/gui/main_tabs/wire_canvas_surface.py, in place_badge`

```python
    for at in badge_order(points, flattest):
        box = badge_rect(points[at], advance_px)
        if not any(rects_overlap(box, one) for one in placed):
            return box
```

### The flow along a wire

In the Qt build, one timer drives the movement. On each tick it moves each card's motion on and moves each wire's travelling dot. While any wire shows, or a drag is in progress, it also repaints the wire layer. The travelling dot slides back and forth along its wire.

Code: `src/gui/bot_visualizer.py, in BotVisualizationTab._animate`; `src/gui/main_tabs/wire_canvas_surface.py, in pulse_percent`

The timer waits 31 milliseconds between ticks. Windows rounds every timer wait up to its next scheduler tick, and one scheduler tick is 15.625 milliseconds. A wait of 31 milliseconds fits two ticks, so the flow keeps at least 30 frames a second. A wait of 33 milliseconds would round up to three ticks, 46.875 milliseconds, which is only 21 frames a second.

Code: `src/gui/main_tabs/bot_visualizer_surface.py, in FRAME_INTERVAL_MS`; `src/gui/main_tabs/bot_visualizer_surface.py, in SCHEDULER_TICK_MS`

```python
FRAME_INTERVAL_MS = int(
    math.floor(MS_PER_S / TARGET_FRAMES_PER_S / SCHEDULER_TICK_MS) * SCHEDULER_TICK_MS
)
```

Each paint of the wire layer reports when it started and how long it took. Every five seconds the tab writes one health check for the Status tab, `swarm.11.003.invariant.frame_cadence`. It holds the frame count and the mean, middle, 95th and worst gaps between paints. It also holds the middle and the worst paint times, and the count of gaps longer than one and a half frames. The middle gap and the 95th gap report apart, so one long gap among short ones shows.

Code: `src/gui/bot_visualizer.py, in BotVisualizationTab._report_frame_cadence`; `src/gui/main_tabs/bot_visualizer_surface.py, in FrameCadence.reading`

The React page shows the wires standing still. It redraws them only when the wire list, the Wires slider or the theme changes. The tab offers a step that moves the dots, and nothing on the page asks for it.

Code: `src/gui/web/bot_visualizer.js, in WireOverlay`; `src/gui/main_tabs/bot_visualizer_surface.py, in ACTIONS`

## Making and removing a wire

### Every control the tab carries

The table lists each control on the tab, what it does, and whether the React page has it.

Code: `src/gui/bot_visualizer.py, in BotVisualizationTab`; `src/gui/main_tabs/bot_visualizer_surface.py, in ACTIONS`

| Control | What it does | React page | Code |
| ------- | ------------ | ---------- | ---- |
| Bot Swarm, Simulator Swarm, Paper Swarm | Picks the sub-tab on show | yes | `src/gui/main_tabs/bot_visualizer_surface.py, in TAB_TITLES` |
| Identifier privacy dot | Hides the bot ids and the market symbols together | yes | `src/gui/bot_visualizer.py, in BotVisualizationTab._toggle_bot_swarm_identifier_mask` |
| Privacy Mode | Turns every mask on, or every mask off | yes | `src/gui/bot_visualizer.py, in BotVisualizationTab._on_privacy_mode_btn_clicked` |
| Exchange | Narrows the swarm and the Quick Routing lists to one exchange | yes | `src/gui/bot_visualizer.py, in BotVisualizationTab._on_exchange_filter_changed` |
| Theme | Picks one of the four palettes | yes | `src/gui/bot_visualizer.py, in BotVisualizationTab._on_theme_changed` |
| Wires | Sets how solid the wires look, from 0 to 100 % | yes | `src/gui/bot_visualizer.py, in BotVisualizationTab._on_wire_opacity_changed` |
| Source ticks, Destination ticks | Pick the bots a Quick Routing press acts on | yes | `src/gui/visualizer/quick_routing.py, in QuickRoutingMatrix._selected_sources` |
| Rate | The share a new Quick Routing wire carries | yes | `src/gui/main_tabs/quick_routing_surface.py, in QuickRoutingModel.connect_clicked` |
| Connect | Saves one wire for each ticked pair | yes | `src/gui/main_tabs/quick_routing_surface.py, in QuickRoutingModel.connect_clicked` |
| Disconnect | Removes the saved wire of each ticked pair | yes | `src/gui/main_tabs/quick_routing_surface.py, in QuickRoutingModel.disconnect_clicked` |
| Disconnect All | Removes every saved wire | yes | `src/gui/main_tabs/quick_routing_surface.py, in QuickRoutingModel.disconnect_all_clicked` |
| Drag between two bots | Makes a wire, or removes one | yes | `src/gui/bot_visualizer.py, in BotVisualizationTab._finish_wire_drag` |
| Drag onto empty space | Removes one of the bot's own wires | yes | `src/gui/bot_visualizer.py, in BotVisualizationTab._show_disconnect_picker` |
| Right-click a wire | Removes that wire | no | `src/gui/bot_visualizer.py, in BotVisualizationTab._show_disconnect_menu` |
| Dynamic ReWire group | Sets the passes [Dynamic ReWire](#dynamic-rewire) runs | yes | `src/gui/visualizer/quick_routing.py, in QuickRoutingMatrix._build_rewire_group` |
| + Add Sim Bot, Run All, Stop All, and a bench row's controls | The Simulator bench, as [The bench rows](#the-bench-rows) describes | the three buttons only, and they do nothing | `src/gui/bot_visualizer.py, in BotVisualizationTab._create_sim_bot_row` |
| + Add Paper Bot, Start All, Stop All, and a bench row's controls | The Paper bench | the three buttons only, and they do nothing | `src/gui/bot_visualizer.py, in BotVisualizationTab._create_paper_bot_row` |

### A drag between two bots

Drag from one bot and release on another to open the rate box. The box asks for a share from 1 to 100 % of each sale's Profit, and it opens at 50 %. A drag onto a bot that already takes a wire from the first bot asks to disconnect them. A release on empty space asks to remove the bot's only outgoing wire. Where the bot has more than one outgoing wire, a menu lists its outgoing and incoming wires, one entry each.

Code: `src/gui/main_tabs/bot_visualizer_surface.py, in WireBoard.finish_drag`; `src/gui/bot_visualizer.py, in BotVisualizationTab._show_wire_config`

In the Qt build, a right-click on a wire offers Disconnect Wire. Where a wire also runs back the other way, it offers Disconnect Both Directions too. A drag that removes a wire asks first. The question opens with No selected and names the wire's rate. The right-click menu and the wire menu remove the pair from the saved wire list, as well as from the screen.

Code: `src/gui/bot_visualizer.py, in BotVisualizationTab._show_disconnect_menu`; `src/gui/bot_visualizer.py, in BotVisualizationTab._confirm_wire_removal`; `src/gui/bot_visualizer.py, in BotVisualizationTab.remove_wire`

The Qt tab and the React page each decide what a release means in their own code. Both ask the same questions in the same words.

Code: `src/gui/bot_visualizer.py, in BotVisualizationTab._finish_wire_drag`; `src/gui/main_tabs/bot_visualizer_surface.py, in WireBoard.finish_drag`

On the React page, one method turns the release into the next box: the rate box, the question or the wire menu.

Code: `src/gui/main_tabs/bot_visualizer_surface.py, in BotVisualizerModel.finish_drag`

```python
    def finish_drag(self, source_id: str, target_id: str) -> Optional[dict]:
        """Set ``panel`` to what a wire drag from ``source_id`` asks for next.

        ``WireBoard.finish_drag`` decides the outcome; this turns it into
        the rate box, the disconnect confirmation or the wire picker the
        screen shows.
        """
```

### Quick Routing

The Quick Routing column has three parts: the source list, the Rate box between the lists, and the destination list. [The Dynamic ReWire group](#dynamic-rewire) sits under the Rate box.

Code: `src/gui/visualizer/quick_routing.py, in QuickRoutingMatrix`

Connect, Disconnect and Disconnect All each ask first, and each question opens with No selected. If the Connect or the Disconnect question cannot open, the program takes No as the answer. The Connect question warns that it overwrites the rates of the ticked pairs.

Code: `src/gui/visualizer/quick_routing.py, in QuickRoutingMatrix._confirm_mass`; `src/gui/main_tabs/quick_routing_surface.py, in CREATE_WARNING`

A routing button that cannot act always says why. Connect makes its checks in this order. First, the rate must read as a number from 0 to 100. Next, the operator must tick a source and a destination. Then the rate must be above 0. After that, a pair must remain once each bot wired to itself drops out. Last, each bot's wires must stay within 100 % of its Profit. If the rate does not read as a number, Connect answers "Rate 'abc' is not a number. Enter a percentage between 0 and 100." Disconnect refuses when no source or no destination carries a tick, or when each ticked pair names one bot twice.

Code: `src/gui/main_tabs/quick_routing_surface.py, in QuickRoutingModel.connect_clicked`; `src/gui/main_tabs/quick_routing_surface.py, in QuickRoutingModel.disconnect_clicked`

The Qt column checks the rate and the ticks in the same order.

Code: `src/gui/visualizer/quick_routing.py, in QuickRoutingMatrix._on_connect_clicked`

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

The fleet file saves each wire once, in one list at its top level. Connect, Disconnect, a drag, the right-click menu and the wire menu all change that list through one function. Connect adds a wire. A second Connect on the same pair replaces its share. Disconnect removes it.

Code: `src/gui/main_tabs/bot_visualizer_surface.py, in apply_routes`; `src/gui/main_tabs/bot_visualizer_surface.py, in WIRES_KEY`

```python
def apply_routes(state: dict, add: list, remove: list) -> dict:
    """Write each ``add`` pair into ``WIRES_KEY`` and drop each ``remove`` pair.

    ``stored_wires``, ``clear_all_routes`` and ``hydration_plan`` read
    that same list, and ``WireSetRefused`` leaves it unwritten where
    ``routes_refusal`` names a reason.
    """
```

Disconnect All empties the list. Each pair the list held goes out as one wire-removed message on the message bus. The bot manager then removes that wire from the wire manager. The wire layer empties as the messages arrive, and the next start draws no wire.

Code: `src/gui/main_tabs/bot_visualizer_surface.py, in clear_all_routes`; `src/trading/bot_container.py, in BotManager._on_wire_removed_mgr`

The tab refuses to save when the fleet it read holds no bots, because a failed read gives an empty fleet. The file then stays unchanged. The log, or the page, names the refusal.

Code: `src/gui/bot_visualizer.py, in BotVisualizationTab._save_bot_state_dict`; `src/gui/main_tabs/quick_routing_surface.py, in LiveRoutingTab.save`

At start, the tab sends each saved wire out again as a new-wire message. It then counts the wires the layer took. If any wire is missing, one warning line names the shortfall.

Code: `src/gui/bot_visualizer.py, in BotVisualizationTab._hydrate_wires_from_disk`

### A bot's shares, read together

A bot's wires together carry at most 100 % of its Profit, as [How a wire carries Profit](../05-novel-concepts.md#how-a-wire-carries-profit) describes. The program refuses a change that would break that rule, or set a share below zero, before it saves anything. The screen says why.

Code: `src/trading/smart_wire.py, in wire_set_refusal`

In the Qt build, the rate box and Quick Routing each show the reason in a message box. Quick Routing shows it before its question. The React drag box opens again with the reason above its prompt. It refuses a share of 0 in the same words Quick Routing uses for a rate of 0. The saved wire list refuses the same change, and so do the live, Paper and Simulator wire managers.

Code: `src/gui/main_tabs/bot_visualizer_surface.py, in BotVisualizerModel.answer_panel`; `src/gui/main_tabs/bot_visualizer_surface.py, in routes_refusal`

```python
refusal = (
    board_refusal(self.board.wires, source, target, share)
    or zero_share_refusal(share)
    or self._save_refusal([[source, target, share]], [])
)
```

### The React page saves a wire as the Qt tab does

The React tab listens for new-wire and wire-removed messages from the moment the window builds it. It stops listening when the tab closes. A page built again reads the saved wires back.

Code: `src/gui/react_bot_swarm_tab.py, in BotSwarmReactTab._subscribe_to_wires`; `src/gui/react_bot_swarm_tab.py, in BotSwarmReactTab._hydrate_saved_wires`

OK in the React drag box saves the wire to the fleet file before the page draws it. Connect, Disconnect and Disconnect All draw their question on the page, in the words the tab sends. Yes saves the change, and No saves nothing. The tab refuses a press that carries no answer.

Code: `src/gui/main_tabs/bot_visualizer_surface.py, in BotVisualizerModel.answer_panel`; `src/gui/main_tabs/quick_routing_surface.py, in LiveRoutingTab.ask`

Each saved change goes out as the same two messages the Qt tab sends: one bot log line and one wire message.

Code: `src/gui/react_bot_swarm_tab.py, in BotSwarmReactTab.take`

```python
for topic, named in surface.bus_messages(fresh):
    self._routes.emit(topic, **named)
```

### The bench rows

In the Qt build, + Add Sim Bot adds a row to the Simulator bench. A row holds an id from SIM-01 up, a market pair, a preset and a capital. The capital runs from $10 to $999,999 and opens at $400. The row also holds a status, a P/L dash, a Run button and a cross. Run changes the row's own button and status, and starts no session. Run All and Stop All press each row's own Run. The summary counts the rows running. The Paper bench works the same way with Start, as [the Paper Swarm sub-tab](paper-trader.md#the-paper-swarm-sub-tab) describes.

Code: `src/gui/bot_visualizer.py, in BotVisualizationTab._create_sim_bot_row`; `src/gui/bot_visualizer.py, in BotVisualizationTab._update_sim_summary`

The React page draws the six bench buttons and no bench row. No button does anything, and each button's pointer box says so. One module holds the words of both benches: the row ids, the summary lines and the answer to a row's Run press.

Code: `src/gui/main_tabs/bot_visualizer_surface.py, in LAYER_BUTTON_IDLE_TOOLTIP`; `src/gui/main_tabs/bot_visualizer_surface.py, in bench_toggled`

## Dynamic ReWire

A Dynamic ReWire group sits under the Rate box in the Quick Routing column, in both builds.

Code: `src/gui/visualizer/quick_routing.py, in QuickRoutingMatrix._build_rewire_group`; `src/gui/web/quick_routing.js, in RewireGroup`

Both groups draw the words and values that one function names. Both save through the one Dynamic ReWire object the program builds at start.

Code: `src/gui/main_tabs/quick_routing_surface.py, in rewire_view`; `src/trading/dynamic_rewire.py, in active_rewire`

The group has four fields.

Code: `src/gui/main_tabs/quick_routing_surface.py, in REWIRE_UNIT_LABELS`; `src/gui/main_tabs/quick_routing_surface.py, in REWIRE_METHOD_LABELS`

| Field | What it holds | At first | Code |
| ----- | ------------- | -------- | ---- |
| Time frame | A whole number, never below 1, and a unit: Hours, Days, Weeks or Months. A month is a calendar month. | 1 Hours | `src/trading/dynamic_rewire.py, in FRAME_COUNT_MIN`; `src/trading/dynamic_rewire.py, in FRAME_UNITS` |
| Transfer rate | The share of each sale's Profit that every Dynamic ReWire wire carries, above 0 and at most 100 % | 25 % | `src/trading/dynamic_rewire.py, in DEFAULT_RATE_PCT` |
| Methodology | Highest to lowest profit, or Lowest to highest profit | Highest to lowest profit | `src/trading/dynamic_rewire.py, in METHODOLOGIES` |
| On | Runs a pass at once, then once per time frame | Off | `src/trading/dynamic_rewire.py, in DynamicRewire.update` |

A change saves at once. The group refuses a value it cannot hold, gives the reason, and keeps the saved value. The Qt build shows the reason in a message box. The React page shows it under the routing buttons. The settings file keeps the group and the time of the last pass in one field.

Code: `src/trading/dynamic_rewire.py, in changes_refusal`; `src/core/settings.py, in AppSettings`

One record holds the saved group and the time of the last pass.

Code: `src/trading/dynamic_rewire.py, in RewireSettings`

```python
enabled: bool = False
frame_count: int = FRAME_COUNT_MIN
frame_unit: str = HOURS
rate_pct: float = DEFAULT_RATE_PCT
methodology: str = HIGH_TO_LOW
last_run_s: float = 0.0
```

### What one Dynamic ReWire pass does

A pass reads each live bot's realised profit over the time frame. A live bot is a bot running in the live fleet. The figure is the profit of the bot's sells at or after the start of the time frame. The pass matches each sell against the buys before it, the oldest buy first. The figure comes from the fill history the bot already holds from the exchange, so a pass makes no exchange call. A bot whose fill history is not complete has no reading, and the pass leaves it out.

Code: `src/trading/container/registry.py, in BotRegistryMixin.live_readings`; `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.realised_since`

A month counts on the calendar. A day that a shorter month lacks moves to that month's last day. For example, one month back from 31 March lands on the last day of February.

Code: `src/trading/dynamic_rewire.py, in frame_start_s`; `src/trading/dynamic_rewire.py, in shift_months`

The pass ranks the bots of each wallet, highest profit first. A wallet is one exchange and one currency. Two equal profits rank by bot id. Each wallet ranks on its own, because a wire moves dollars only inside one wallet, as [Routing the profit](#routing-the-profit) describes. The first bot pairs with the last, and the second with the second last. Each pair with a profit gap gets one Dynamic ReWire wire at the transfer rate. A pair with equal profits gets none. Under Highest to lowest profit, the wire runs from the higher earner to the lower. Under Lowest to highest profit, it runs the other way.

Code: `src/trading/dynamic_rewire.py, in planned_pairs`; `src/trading/dynamic_rewire.py, in wallet_rankings`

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

Before it makes a wire, the pass removes each Dynamic ReWire wire between two ranked bots that no pair names. A Dynamic ReWire wire with an end that has no reading stays. The pass then makes each named wire, or changes the share of its own wire. It skips a pair that already holds a wire the operator made. It also skips a share that would take the source past 100 % of its Profit. Each skip writes one Trading Gate Activity line that names the reason. A wire the operator made never changes.

Code: `src/trading/dynamic_rewire.py, in plan_steps`

Each change goes out as one wire message, made or removed, marked with the maker Dynamic ReWire. The wire manager registers it, both grids draw it, and the fleet save writes it with its maker. A change the wire manager does not take writes one line. Each pass ends with one line that counts the bots ranked and the wires made, changed, removed and skipped.

Code: `src/trading/dynamic_rewire.py, in DynamicRewire._send`; `src/trading/dynamic_rewire.py, in SUMMARY_LINE_FORMAT`

### When a Dynamic ReWire pass runs

Turning the switch on runs a pass at once. While the switch is on, a timer asks once a minute whether a pass is due. A pass is due one time frame after the last one. A pass that finds no wallet with two readings moves no wire and keeps the time of the last pass. It writes one Trading Gate Activity line for that due time, and the next check tries again. Turning the switch off stops the passes. Dynamic ReWire's wires stay as they are.

Code: `src/trading/dynamic_rewire.py, in DynamicRewire.tick`; `src/trading/dynamic_rewire.py, in PASS_CHECK_MS`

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

The settings file keeps the group and the time of the last pass. Dynamic ReWire's wires come back from the fleet file, as [Who made each wire](#who-made-each-wire) describes. After a restart, the next pass is due one time frame after the last pass saved before it. The program builds the Dynamic ReWire object before the window, so both groups open on the saved values.

Code: `main.py, in main`

```python
rewire = install_rewire(DynamicRewire.for_fleet(settings, bot_manager, bus))
rewire_timer = QTimer()
rewire_timer.timeout.connect(rewire.tick)
rewire_timer.start(PASS_CHECK_MS)
```

### Who made each wire

The program records who made each wire: the operator or Dynamic ReWire. A drag, Connect, an adopted topology and a push to Paper or the Simulator each make an operator wire. A press on a Dynamic ReWire wire makes it an operator wire. Disconnect, Disconnect All and the right-click remove a wire of either maker.

Code: `src/gui/main_tabs/bot_visualizer_surface.py, in apply_routes`; `src/trading/smart_wire.py, in WIRE_MAKERS`

Dynamic ReWire may make a wire between two bots that have none. It may change or remove a wire it made. The wire manager refuses it any change or removal of a wire the operator made, and the refusal names the wire. The maker changes no share, no cap and no booking.

Code: `src/trading/smart_wire.py, in WireMakers.refusal`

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

Each saved wire row keeps its maker, so a save, a restart and a fleet import change no maker. A saved row with no maker loads as an operator wire. At start, the program and the Qt tab send each saved wire again with its saved maker. The Paper and Simulator wire managers keep the maker the same way.

Code: `src/trading/container/restore.py, in StateRestoreMixin.restore_smart_wires_from_state`; `src/trading/smart_wire.py, in read_maker`

## Routing the profit

[How a wire carries Profit](../05-novel-concepts.md#how-a-wire-carries-profit) describes what a wire carries. It also describes the outflow cap, which protects a sending bot's own growth, and the booking in whole cents.

Code: `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._route_scrum_proceeds_via_wires`

The wire manager holds the wires between the bots and one ledger for each bot.

Code: `src/trading/smart_wire.py, in SmartWireManager`

| What the wire manager does | Code |
| -------------------------- | ---- |
| Adds a wire, with its own percentage and its maker | `src/trading/smart_wire.py, in SmartWireManager.register_wire` |
| Removes one wire, unless Dynamic ReWire asks to remove a wire the operator made, and gives back the dollars the wire carried | `src/trading/smart_wire.py, in SmartWireManager.unregister_wire` |
| Answers one bot's wires and their percentages. The bot reads them on each sale, to send each wire its percentage of the sale's Profit. | `src/trading/smart_wire.py, in SmartWireManager.get_outgoing_wires`; `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._route_scrum_proceeds_via_wires` |
| Books one transfer on both ledgers: the two wire totals, and the receiving bot's provenance line for the sender | `src/trading/smart_wire.py, in SmartWireManager.book_transfer` |
| Carries the wires, each wire's maker and the dollars each wire carries through a save and a restart | `src/trading/smart_wire.py, in SmartWireManager.export_wires`; `src/trading/smart_wire.py, in SmartWireManager.import_wires` |
| Carries the provenance through a save and a restart | `src/trading/smart_wire.py, in SmartWireManager.export_ledgers`; `src/trading/smart_wire.py, in SmartWireManager.import_ledgers` |

A wire moves dollars only between two bots on one exchange and one currency.

Code: `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._shares_wallet`

The outflow cap holds each wire's share, split evenly across the bot's wires. The cap reads the bot's Target Balance and the band edges. It also reads the cash the next fold needs, the cash on hand, and the growth the cycle has not yet kept.

Code: `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._outflow_cap_pct`; `src/trading/smart_wire.py, in compute_safe_outflow_pct`

### What a sale sends along a wire

The program measures a sale's Profit against its re-zero price: the sale price less the Minimum Opposing Trade Distance, with no band. The last check before a re-zero buy reads the same distance. As a result, a wire never takes the dollars that buy needs.

Code: `src/trading/otd_math.py, in DistanceSettings.rezero_pct`

Each share writes one line to the Trading Gate Activity of the selling bot.

Code: `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._route_one_wire`

- WIRE BOOKED names the whole cents that go to the receiving bot, and the dollars that stay carried on the wire.
- WIRE CARRIED names a share that joins the dollars the wire carries, because the total is still under one cent.
- WIRE HELD names a sale that leaves no Profit, or a share the outflow cap brings to zero. It also names a receiving bot that is missing from the fleet or trades another wallet.
- WIRE OUT adds up what left the bot across its wires, and what the bot kept.

Code: `src/trading/scrumming/wire_routing.py, in WIRE_OUT_FORMAT`; `src/trading/smart_wire.py, in wire_booking`

A booking also writes one WIRE INCOME line on the receiving bot. If no open Fold Tranche there has its Min rebuy $ below the venue VWAP, it writes a WIRE INCOME PENDING line that names why.

Code: `src/trading/scrumming/wire_routing.py, in WireRoutingMixin.apply_wire_income`

Paper and the Simulator split a sale's Profit the same way, in whole cents, with the rest carried on the wire.

Code: `src/paper/paper_wire.py, in PaperWireManager.distribute_sale_profit`; `src/simulator/sim_wire.py, in SimWireManager.distribute_sale_profit`

Two of these lines read as follows.

Code: `src/trading/scrumming/wire_routing.py, in WIRE_BOOKED_FORMAT`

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

The fleet file saves the dollars a wire carries in that wire's row, and a restart brings them back. A wire can go away through Disconnect, Disconnect All, a Dynamic ReWire pass or a bot's removal. Its carried dollars then go back to the selling bot as Wire Credit. One WIRE CARRY RETURNED line names them.

Code: `src/trading/scrumming/wire_routing.py, in WireRoutingMixin.take_back_wire_carry`

Each saved wire row holds its two bots, its percentage, its maker and the dollars it carries.

Code: `src/trading/smart_wire.py, in SmartWireManager.export_wires`

```python
{
    "source_id": str(src),
    "target_id": str(tgt),
    "pct": admitted_pct,
    MAKER_KEY: self._makers.maker_of(src, tgt),
    CARRY_KEY: float(self._carries.carried(src, tgt)),
}
```

### The percent a wire may carry

One rule decides whether a saved percent reads as a number. Every reader of the wires reads the percent through that rule. As a result, a percent the Bot Swarm tab shows as a dash can never send a share.

Code: `src/trading/smart_wire.py, in routable_pct`

The wire manager refuses a true-or-false value by name. Read as a number, true becomes 1, so a saved true would stand as a 1 % wire nobody set. The wire manager refuses that kind of value before it saves anything. A sale sends a share only from a percent the wire manager saved. A save drops a row it cannot read and logs which wire it dropped. The Paper and Simulator wire managers read the same two rules, so all three engines take and refuse the same values.

Code: `src/trading/smart_wire.py, in pct_kind_refusal`; `src/trading/smart_wire.py, in SmartWireManager.register_wire`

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

Three readings on each bot's ledger tell where its capital came from, and how much of it sits above the maturity line.

Code: `src/trading/smart_wire.py, in BotLedger`

| Reading | What it answers | Code |
| ------- | --------------- | ---- |
| The predominant source | Which bot sent the most of what this bot holds | `src/trading/smart_wire.py, in BotLedger.predominant_source` |
| The mature total | The capital above the bot's maturity line | `src/trading/smart_wire.py, in BotLedger.mature_profit_total` |
| The mature amount free | The mature total less the allocated amount a saved ledger carries. No code writes the allocated amount. | `src/trading/smart_wire.py, in BotLedger.mature_profit_available` |

Nothing in the program calls the one method that adds to a ledger's profit. As a result, a ledger's profit holds only what its saved row carries. No screen shows the ledger's mature readings.

Code: `src/trading/smart_wire.py, in SmartWireManager.record_profit`

### Maturity

A bot's maturity is a growth line, not an age and not a share. [Portfolio Information Panels](portfolio-panels.md) describes the line and the MATURE column that adds it up across the fleet.

Code: `src/trading/smart_wire.py, in mature_threshold_usd`

One function decides maturity everywhere. The per-bot ledger reads it against the bot's starting capital. The header strip reads it against the exchange cost basis of each bot's holdings. As a result, the two readings cannot disagree about what mature means.

Code: `src/trading/smart_wire.py, in BotLedger.mature_profit_total`; `src/trading/smart_wire.py, in mature_profit_usd`

```python
return mature_profit_usd(
    self.starting_balance, self.starting_balance + self.total_profit
)
```

### What the provenance breakdown counts

The breakdown is one line for each sender, largest amount first. A line is the running total that sender has supplied to this bot. The line holds the starting capital the bot began with, plus every wire transfer that sender has sent it since. The starting capital sits under the name SEED when no bot funded the new bot. When a bot funded it, the capital sits under that bot's own id.

Code: `src/trading/smart_wire.py, in SmartWireManager.register_bot`; `src/gui/main_tabs/bot_swarm_tab_surface.py, in provenance_entries`

One method writes the breakdown. It moves three figures together: the sender's total out, the receiver's total in, and the receiver's breakdown line for the sender. Every sale, manual sale, detonation and Shadow exit books through the one wire router. As a result, a transfer cannot reach the totals without reaching the breakdown.

Code: `src/trading/smart_wire.py, in SmartWireManager.book_transfer`; `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._route_scrum_proceeds_via_wires`

An amount the rules cannot read books nothing and reports a failure, so the totals and the breakdown a ledger holds stay readable. A breakdown line that is already unreadable keeps the figure it has. Adding to it would turn a line the tab shows as a dash into one it shows as money.

Code: `src/trading/smart_wire.py, in SmartWireManager.book_transfer`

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

The predominant funder row shows the largest line other than SEED. A bot no wire has funded has no such line, so the row reads — (SEED-funded only).

Code: `src/trading/smart_wire.py, in BotLedger.predominant_source`; `src/gui/main_tabs/bot_swarm_tab_surface.py, in NO_PREDOMINANT_TEXT`

Paper and the Simulator book the same three figures in their own wire managers. As a result, the same wires read the same breakdown on all three screens.

Code: `src/paper/paper_wire.py, in PaperWireManager._book`; `src/simulator/sim_wire.py, in SimWireManager._book`

### The Provenance group

A bot's settings window has a Bot Swarm tab. Its Provenance group shows three rows: the starting balance, the predominant funder and the provenance breakdown. The breakdown row keeps its own style and wraps its words. The funder row shows a dash for a ledger that cannot name a funder. The group shows no mature figure.

Code: `src/gui/main_tabs/bot_swarm_tab_surface.py, in BotSwarmTabModel._provenance`

The summary box at the top of that tab carries the heading Swarm Connections & Capital Flow. One module sets that heading and the Provenance heading. A Qt group box reads a single & as a keyboard shortcut mark, so the three Qt screens use a doubled &&. The React panels read the plain heading from the values the program sends. No screen spells either heading itself, so a heading changes with one edit in one file.

Code: `src/gui/main_tabs/bot_swarm_tab_surface.py, in SUMMARY_GROUP_TITLE`

| Screen | Code |
| ------ | ---- |
| Live | `src/gui/live_settings/bot_swarm_tab.py, in BotSwarmTabMixin` |
| Paper | `src/gui/paper/paper_bot_swarm_tab.py, in PaperBotSwarmTabMixin` |
| Simulator | `src/gui/simulator/sim_bot_swarm_tab.py, in SimBotSwarmTabMixin` |
| The shared model the React panel reads | `src/gui/main_tabs/bot_swarm_tab_surface.py, in BotSwarmTabModel` |

The two headings sit together in one module.

Code: `src/gui/main_tabs/bot_swarm_tab_surface.py, in SUMMARY_GROUP_TITLE`

```python
SUMMARY_GROUP_TITLE = "Swarm Connections & Capital Flow"
PROVENANCE_GROUP_TITLE = "Provenance"
# A QGroupBox title reads a single ampersand as a mnemonic mark, so Qt takes two.
SUMMARY_GROUP_TITLE_QT = SUMMARY_GROUP_TITLE.replace("&", "&&")
PROVENANCE_GROUP_TITLE_QT = PROVENANCE_GROUP_TITLE.replace("&", "&&")
```

## Landing the profit

A Wire Credit that arrives lands on the receiving bot's Fold Tranches below its venue VWAP, never on a Standing Tranche. If none can take it, it waits in the bot's pool, as [Provenance](../05-novel-concepts.md#provenance) describes. Each arrival adds one detail entry to each Fold Tranche it lands on.

Code: `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._spread_wire_usd_over_fold_queue`; `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._add_wire_credits`

A Fold Tranche keeps its 20 newest detail entries. Older entries fold into one running total, kept for each sender, so the record keeps every dollar. At each start, the bot applies the same limit to the Fold Tranches it restores.

Code: `src/trading/scrumming/wire_routing.py, in _roll_wire_credit_overflow`; `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._compact_wire_credits`

Credits that wait in the pool count as routed income, never as a Fold Tranche.

Code: `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._park_wire_credits`

## The Fold Tranche queue

One part of the bot owns the queued Fold Tranches, the order a fold pays them in, and the lifetime counters. It places no orders. [How a fold pays Fold Tranches](../05-novel-concepts.md#how-a-fold-pays-fold-tranches) describes how a fold pays them.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin`

A fold from the tick takes these steps, in this order.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._reached_fold_plan`

| Step | What it does | Code |
| ---- | ------------ | ---- |
| 1 | Removes each queued Fold Tranche that holds no sale price | `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._drop_malformed_fold_tranches` |
| 2 | Funds each Standing Tranche it can with one whole unit from Standing Profits | `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._fund_standing_tranches` |
| 3 | Selects the Fold Tranches that may fold at the current price | `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._fold_eligible_tranches` |
| 4 | Puts them in the order they pay out, highest sale price first | `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._fold_discharge_order` |
| 5 | Builds the plan from each one the fold's price reaches. A Fold Tranche marked for a shadow joins only for a Manual Fire buy. A Fold Tranche whose dollars would not buy back its units at the ask stays out, and so does one with no units or no dollars. | `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._reached_fold_plan`; `src/trading/scrumming/sizing.py, in tranche_short_at_fill` |
| 6 | Pays the share of each planned Fold Tranche that the fill's own price reaches | `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._pay_reached_tranches`; `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._settle_fold_plan` |

### Merge, combine, despawn and clear

**Merge.** One sale that sells from many lots queues one Fold Tranche, unless the trend is strong. The merge moves dollars and loses none. Part of a sale may sell a chunk a fold bought, at or past that chunk's transit. Those dollars go back to the partly filled Fold Tranche. The sale's other dollars open its own Fold Tranche, as [How a partially filled Fold Tranche grows](../05-novel-concepts.md#how-a-partially-filled-fold-tranche-grows) describes.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._bound_new_fold_tranches`; `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._queue_sale_tranches`

**Combine.** After each sale queues a Fold Tranche, the bot looks for queued Fold Tranches within a tenth of a percent of each other in price. It combines each such pair into one, as [How a Fold Tranche is built](../05-novel-concepts.md#how-a-fold-tranche-is-built) describes. A Fold Tranche marked for a shadow, and a Standing Tranche, neither combines nor takes one in.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._combine_fold_tranches_within_distance`; `src/trading/scrumming/sizing.py, in merge_fold_tranches_within_distance`

**Despawn.** A Fold Tranche past the age limit leaves the queue outright. The queue's total then counts only the Fold Tranches that remain. The count goes to the discarded counter, not the closed one, because a closed Fold Tranche is one that folded. The split keeps opened less closed less discarded equal to the number in the queue. A Fold Tranche marked for a shadow stays at any age. One with no readable age stays too. Nothing leaves while the bot names a hold on its orders.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._despawn_aged_tranches`

An aged Stack Tranche that holds an open order on the exchange stays, and the sweep counts it. Removing it would leave that order with nothing tracking it. The sweep reads the age limit through the same helper the settings box reads. This way, the sweep and the box cannot disagree about a saved value.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._despawn_threshold_days`

Two removers touch the Stack Tranches: the age sweep and the operator's Clear. Both move the one discarded counter. Clear also keeps a Stack Tranche that holds an open order.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.clear_stack_tranches`

**Clear.** Clear discards every queued Fold Tranche except one marked for a shadow. It trades nothing. The holdings, the main lots, the Target Balance and the pooled Wire Credits all stay. The report warns when pooled credits remain.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin.clear_fold_tranches`

The sweep's report names its counts the same way the preview beside it does, and its line says removed.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._despawn_aged_tranches`; `src/trading/container/config.py, in despawn_preview`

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

### One rule reads every lifetime counter

Opened less closed less discarded equals the number in the queue only while every count reads the same way. One rule reads them all, and it takes a whole number and nothing else. The rule gives no usable count for a saved true-or-false value, a number written as text, or a not-a-number. It does the same for an infinity, a fraction, and a whole number too large for the program to hold. None of them stops the program. The header strip's count cells and the fleet totals read the same rule.

Code: `src/trading/container/config.py, in as_whole_count`

The save reads nine counts through the rule. Seven of them are the lifetime counters: the four Fold Tranche counters, the scrum-sells counter and the two Stack Tranche counters.

Code: `src/trading/scrumming/state_io.py, in admitted_counter`

Each reader treats a count the rule refuses as the table shows.

Code: `src/trading/container/config.py, in as_whole_count`

| Reader | What a refused count does there | Code |
| ------ | ------------------------------- | ---- |
| The save and the restore | Reads as zero, and the log names the bot, the field and the kind of value saved | `src/trading/scrumming/state_io.py, in admitted_counter` |
| The Fold Tranches tab, Qt build | Shows no count, and logs the same three facts | `src/gui/live_settings/fold_tokens.py, in fold_lifetime_counter` |
| The Stack Tranches tab, Qt build | The same, for the two Stack Tranche counters | `src/gui/live_settings/stack_tranches_tab.py, in StackTranchesTabMixin._stack_lifetime_counter` |
| The Fold Tranches tab, React build | The same reading, with no log line | `src/gui/main_tabs/fold_tranches_tab_surface.py, in guarded_count` |
| The Stack Tranches tab, React build | The same reading, with no log line | `src/gui/main_tabs/stack_tranches_tab_surface.py, in lifetime_counter` |

The Paper and Simulator panels are copies of the Live ones and read the same rule. Both Fold Tranches copies call the one reader that all three Fold Tranches panels share. Each Stack Tranches copy carries its own reader, so no screen reaches from the Simulator into Live to read a count.

Code: `src/gui/live_settings/fold_tokens.py, in fold_lifetime_counter`

| Panel | Reader | Code |
| ----- | ------ | ---- |
| Paper Fold Tranches | the shared Fold Tranches reader | `src/gui/paper/paper_fold_tranches_tab.py, in PaperFoldTranchesTabMixin` |
| Simulator Fold Tranches | the shared Fold Tranches reader | `src/gui/simulator/sim_fold_tranches_tab.py, in SimFoldTranchesTabMixin` |
| Paper Stack Tranches | its own Stack Tranches reader | `src/gui/paper/paper_stack_tranches_tab.py, in PaperStackTranchesTabMixin` |
| Simulator Stack Tranches | its own Stack Tranches reader | `src/gui/simulator/sim_stack_tranches_tab.py, in SimStackTranchesTabMixin` |

The Electron shell's Fold Tranches panel takes its colours, sort orders, column notes, row heights and step names from one bridge method. That module reads no bot and no saved field, so no counter reaches its ratio.

Code: `src/gui/main_tabs/fold_tokens_surface.py, in view_model`

The counter rule sits on both halves of the save path. As a result, a counter the panel will not print is also a counter the file will not store. A saved true-or-false value writes back as zero, and the log names the field.

Code: `src/trading/scrumming/state_io.py, in admitted_counter`

On screen, a refused counter shows a dash and never a number. The Cycle close ratio row and the Fill ratio row each say that a counter is unreadable. They do not work out a share from the counts they can still read. The Clear Lifetime Counters button stays live, and its question shows the dash. As a result, an unreadable count never stops the operator from zeroing the counters.

Code: `src/gui/main_tabs/fold_tranches_tab_surface.py, in counters_stand`; `src/gui/main_tabs/fold_tranches_tab_surface.py, in counter_text`

## Where the fleet comes from

One file is the only source of the bots. Their wires, ledgers, Fold Tranches and Stack Tranches come from it too. Two restore methods rebuild the fleet and its wires from the file, and one save method writes it back. A restored bot connects to nothing and places no order until the operator starts it.

Code: `src/core/state_manager.py, in StateManager`; `src/trading/container/restore.py, in StateRestoreMixin.save_all_state`

The wires come back through the wire restore, which sends each wire again on the message bus. A save keeps every bot record on disk that it does not hold in memory. As a result, a bot's record leaves the file only when its bot leaves the fleet.

Code: `src/trading/container/restore.py, in StateRestoreMixin.restore_smart_wires_from_state`; `src/core/state_manager.py, in StateManager.delete_bot`

The bot restore starts every bot idle.

Code: `src/trading/container/restore.py, in StateRestoreMixin.restore_bots_from_state`

```python
def restore_bots_from_state(self, state: dict) -> list[str]:
    """Recreate every persisted bot in IDLE state; return the ids restored.

    Connects to no exchange and places no order. Each restored bot carries
    a ``_restored`` flag and stays IDLE until the operator starts it, which
    is what triggers the exchange sync before any trading.
    """
```

### A sealed fleet

With no password set, the wire list sits at the top level of the fleet file. With a password set, each save moves the bots, the bot count, the wires and the ledgers into one sealed field. The top level then carries a plain-text latch in their place. A session that holds the key puts all four back when it loads the file.

Code: `src/core/state_manager.py, in StateManager._sealed_for_disk`; `src/core/state_manager.py, in unseal`

A Quick Routing row names the bot's market symbol and its short id while the fleet is open. While a password seals the fleet, the program cannot read the symbol. The row then says SEALED, as in SEALED [UNIT-A1], in place of a question mark. The Qt column shows the same word. The program makes the label before the column takes its values, so both builds show one text. The privacy dot still hides a sealed row.

Code: `src/gui/main_tabs/quick_routing_surface.py, in LiveRoutingTab.state_symbol`; `src/gui/visualizer/quick_routing.py, in QuickRoutingMatrix._symbol_for`

A question mark stays for a bot whose saved settings name no symbol. A sealed fleet and a bot with no saved symbol are two different readings, and the row shows them apart. A sealed fleet holds no bots, so a press on it saves no wire, as [The stored wire list](#the-stored-wire-list) describes.

Code: `src/gui/main_tabs/quick_routing_surface.py, in UNKNOWN_SYMBOL`

## Capital claims

[Capital reservation lines](console.md#capital-reservation-lines) describes when a bot places, resizes and loses its claim, and each line the claim register writes.

Code: `src/trading/capital_reservation.py, in CapitalReservationRegistry`

One register holds every bot's claim on an asset, counted in that asset's units. A bot finds the register through its own lookup.

Code: `src/trading/capital_reservation.py, in CapitalReservationRegistry`; `src/trading/scrumming/capital_reservation_mixin.py, in CapitalReservationMixin._crr`

A bot claims the units its Target Balance buys at the current price, plus a tenth. The bot holds the claim to the holdings that no other bot claims. Each claim gets a token, which its bot keeps to update or release the claim.

Code: `src/trading/scrumming/capital_reservation_mixin.py, in CapitalReservationMixin._compute_reservation_qty`; `src/trading/scrumming/capital_reservation_mixin.py, in CapitalReservationMixin._ensure_capital_reservation`

The amount free for one bot is the holdings less every other bot's claim on that asset, and never less than zero.

Code: `src/trading/capital_reservation.py, in CapitalReservationRegistry.effective_available`

```python
others_reserved = sum(
    r.qty
    for r in self._reservations.values()
    if r.asset == asset and r.bot_id != bot_id
)
effective = total_holdings - others_reserved
```

## A bot's settings window

A click on a bot row opens that bot's own settings window, and the build decides which window opens. The React build draws the header, the tab strip and every tab inside one web view. The Qt build draws the same tabs as Qt controls. The Simulator opens its own copy of the window.

Code: `src/gui/main_window.py, in MainWindow._on_bot_clicked`; `src/gui/variant_surface.py, in _qt_sim_bot_detail`

[The window's other tabs](../06-trading-tab.md#the-windows-other-tabs) describes the window's Bot Swarm tab and its other tabs.

Code: `src/gui/react_bot_live_settings.py, in TAB_PLAN`

### How the window opens

The React window builds on the Qt window and replaces only the step that builds the controls. As a result, an edit takes the same route into the bot in both builds. The window records each edit against what the bot holds, and Apply writes it.

Code: `src/gui/react_bot_live_settings.py, in BotLiveSettingsReactDialog`; `src/gui/bot_live_settings.py, in BotLiveSettingsDialog._apply_changes`

Each box on the React Settings tab keeps the operator's edit until Apply. The window records an edit only where the Qt control could hold it. The window records a pick from a list as the item picked.

Code: `src/gui/main_tabs/live_settings_tab_surface.py, in admitted_edit`

Each tab draws through its own script into a named empty space the window leaves for it. One table pairs each tab with that space, its script and the module that builds its values from the bot.

Code: `src/gui/react_bot_live_settings.py, in TAB_PLAN`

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

In the Qt build, each tab builds inside a guard. If a tab refuses to build, the window adds a page in its place that names the kind of error and its value. The other tabs still open, and the operator's click still opens a window. In the React build, a tab whose module refuses answers a fault for its one space. Its import and its build sit inside the same guard, because one loop fills every space.

Code: `src/gui/bot_live_settings.py, in BotLiveSettingsDialog._install_guarded_tab`; `src/gui/react_bot_live_settings.py, in tab_payload`

The Electron shell's Bot Swarm page names a list module that no file defines. A guard wraps each of its four reads, so its list area draws nothing and raises no error.

Code: `src/gui/web/bot_swarm_tab.js, in listApi`

Each Qt tab builds inside this guard.

Code: `src/gui/bot_live_settings.py, in BotLiveSettingsDialog._add_guarded_tab`

```python
try:
    page = self._wrap_scrollable(build())
except Exception as tab_exc:
```

## Bridge

Eight bridge methods serve this screen and the swarm and tranche tabs of a bot's settings window. A bridge method is a named request that the Electron shell sends to the program. The shell's own scripts carry the matching names.

Code: `src/core/desktop_bridge.py, in build_registry`

| Bridge method | What it serves | Code |
| ------------- | -------------- | ---- |
| `bot_visualizer.state` | The whole Swarm tab | `src/gui/main_tabs/bot_visualizer_surface.py, in view_model` |
| `bot_swarm_tab.state` | The Bot Swarm tab in a bot's settings window | `src/gui/main_tabs/bot_swarm_tab_surface.py, in view_model` |
| `bot_node.state` | One locust card | `src/gui/main_tabs/bot_node_surface.py, in view_model` |
| `wire_canvas.state` | The wire layer over the grid | `src/gui/main_tabs/wire_canvas_surface.py, in view_model` |
| `quick_routing.state` | The Quick Routing column | `src/gui/main_tabs/quick_routing_surface.py, in view_model` |
| `fold_tranches_tab.state` | The Fold Tranches tab in a bot's settings window | `src/gui/main_tabs/fold_tranches_tab_surface.py, in view_model` |
| `fold_tokens.state` | The colours, sizes and words of the Fold Tranches panel | `src/gui/main_tabs/fold_tokens_surface.py, in view_model` |
| `stack_tranches_tab.state` | The Stack Tranches tab in a bot's settings window | `src/gui/main_tabs/stack_tranches_tab_surface.py, in view_model` |

Back to [the subsystem index](README.md).
