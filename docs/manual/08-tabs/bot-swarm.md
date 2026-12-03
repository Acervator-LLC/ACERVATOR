# Bot Swarm Tab

Reference. The capital reinforcement network: the nodes, the wires
between them, and the accounting that lands routed profit.

## What builds it

`BotSwarmTabMixin._build_bot_swarm_tab` in
`src/gui/main_tabs/bot_swarm_tab.py` constructs the visualizer and adds it to
the tab row. The tab holds three sub-tabs.

| Sub-tab | State |
| ------- | ----- |
| Bot Swarm | The live fleet |
| Simulator Swarm | Rows the Simulator registers while a run plays |
| Paper Swarm | Chrome only — see [paper-trader.md](paper-trader.md) |

The builder asks `variant_surface` for the tab class under the screen name
`BOT_SWARM`. A build stamped for Qt gets the old widget. Every other build gets
the React tab, which holds the whole screen in one web view. React is the
running choice.

`src/gui/main_tabs/bot_swarm_tab.py` — `BotSwarmTabMixin._build_bot_swarm_tab`

```python
from ..variant_surface import BOT_SWARM, surface_class

built = surface_class(BOT_SWARM)()
```

## The nodes

Each bot draws as one locust card, painted with QPainter. A theme module
supplies the palette and a particle module the drifting motes.

`src/gui/visualizer/bot_node.py` — `BotNodeWidget`

```python
class BotNodeWidget(QWidget):
    """Paint one bot as a locust, fed by set_bot_data and animate.

    paintEvent draws the wings, abdomen, thorax and head, then the
    symbol, the P/L and the bot_id as text.
    """
```

In the React build the card is drawn by `bot_node.js` from the payload
`bot_node_surface` publishes. The tab page carries that module beside the wire
canvas, the quick routing matrix and the theme palettes.

`src/gui/react_bot_swarm_tab.py` — `TAB_SCRIPT_ASSETS`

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

The grid of locust cards is the whole screen. The wire overlay covers it,
because the grid is the only surface whose coordinates a wire can be drawn
against.

## The live rows

A strip above the locust grid holds one dense row per live bot: the id, the
pair, the mode, the timeframe, the capital, the state, the price, the profit
and the trade count. The strip is hidden while the fleet is empty. The same
fleet load that draws the locusts fills it.

`src/gui/bot_visualizer.py` — `BotVisualizationTab._sync_live_rows`

```python
def _sync_live_rows(self, bot_statuses: list[dict]) -> None:
    """Hold one ``_live_bot_rows`` row per bot in one fleet load.

    A row is rebuilt when the identifier mask changes the id it
    shows, and a bot no longer in the load loses its row.
    """
```

The React build fills the same rows through `BotVisualizerModel.sync_live_rows`
and draws them in `LiveRows`.

`src/gui/main_tabs/bot_visualizer_surface.py` — `BotVisualizerModel.sync_live_rows`

```python
def sync_live_rows(self, bot_statuses: list) -> None:
    """Hold one ``self.live`` row per bot in one fleet load.

    A row is rebuilt when ``masked`` changes the id it shows, and a
    bot no longer in the load loses its row.
    """
```

A stored reading that is text, a bool, not finite or too large to hold reads
zero in a money or count column, so no stored value stops a row drawing. The
identifier privacy dot masks the id column in both builds.

## Drawing a wire

Drag from one node to another. Wires that arrive on the bus draw through the
same handler, which is the path the startup restore and the topology adopt both
take, so one subscription covers every source.

`src/gui/bot_visualizer.py` — `_on_external_wire_created`

```python
def _on_external_wire_created(self, event) -> None:
    """Add the ``wire.created`` event's wire to ``_wires`` when new.

    A repeated pair updates its pct and adds no second entry.
    """
```

The quick routing matrix is the bulk alternative: tick source bots, tick
destination bots, and every pair lands at once. Before that runs, the handler
refuses four things and says which.

`src/gui/visualizer/quick_routing.py` — `QuickRoutingMatrix._on_connect_clicked`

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

`_confirm_mass` puts a count and a description in front of the operator before
a bulk connect or disconnect runs.

## The flow along a wire

One `QTimer` on the Bot Swarm tab drives the whole animation.
`BotVisualizationTab._animate` in `src/gui/bot_visualizer.py` runs on every
tick: it moves each locust card on, adds the elapsed time to every wire's
phase, and asks the wire overlay to repaint. `_WireCanvas.paintEvent` in
`src/gui/visualizer/wire_canvas.py` draws the frame, and the travelling dot
sits at `pulse_percent(phase)` along the wire.

The timer's interval is `FRAME_INTERVAL_MS` in
`src/gui/main_tabs/bot_visualizer_surface.py`, worked out rather than written
down: the largest whole number of Windows scheduler ticks that fits inside one
frame at `TARGET_FRAMES_PER_S`. A wait is rounded up to the next
`SCHEDULER_TICK_MS`, so asking for the 33 ms that `1000 / 30` reads as
delivers 46.875 ms — 21 frames a second, not 30. Two ticks is 31.25 ms, so the
timer asks for 31 ms and the flow runs at 30 frames a second.

Every frame reports itself. `_WireCanvas.paintEvent` hands its start time and
its own duration to `FrameCadence`, and once a `CADENCE_WINDOW_S` window is
folded `BotVisualizationTab._report_frame_cadence` emits
`swarm.11.003.invariant.frame_cadence`. The record carries the window's frame
count, the mean, median, 95th and worst gap between paints, the median and
worst paint duration, and how many gaps ran past `FRAME_BUDGET_MS`. A stutter
is one long gap among short ones, so `FrameCadence.reading` reports the median
and the 95th apart — a mean alone hides it.

The React Bot Swarm page draws no flow. Its `wire-canvas` element is
`display: none`, `WireOverlay` in `src/gui/web/bot_visualizer.js` redraws only
when the wire list, the opacity or the theme changes, and no caller on the page
sends the `animate` action that `apply_action` in
`src/gui/main_tabs/bot_visualizer_surface.py` provides. Read on the running
page with 38 bots and 33 wires loaded, it calls `requestAnimationFrame` zero
times and `setInterval` zero times.

## Routing the profit

`SmartWireManager` in `src/trading/smart_wire.py` owns the topology and one
ledger per bot.

| Method | What it does |
| ------ | ------------ |
| `register_wire` | Adds an edge carrying its own percentage and its maker |
| `unregister_wire` | Drops one edge unless Dynamic ReWire asks to drop an operator wire, and gives back the dollars it carried |
| `get_outgoing_wires` | Answers one bot's targets and percentages, which the bot reads on each sale to move that percentage of the sale's Profit (`src/trading/scrumming/wire_routing.py, in WireRoutingMixin._route_scrum_proceeds_via_wires`) |
| `book_transfer` | Books one transfer onto both ledgers — the two wire totals and the target's provenance line for the funder |
| `export_wires`, `import_wires` | Carry the topology, each wire's maker and the dollars it carries through a save and a restart |
| `export_ledgers`, `import_ledgers` | Carry the provenance through the same |

Now: a sale and a detonation move a share along a wire, and no fold does. A wire moves dollars only between two bots on one exchange and one currency (`src/trading/scrumming/wire_routing.py, in WireRoutingMixin._shares_wallet`).

### What a sale sends along a wire

Now: each wire takes its percent of the sale's Profit. Profit is the sale's proceeds after the sale fee, less the dollars that buy its units back at the re-zero price with the buy fee, and never below zero (`src/trading/scrumming/sizing.py, in sale_profit_usd`).

Now: the re-zero price is the sale price less the distance the opposing-trade check reads. Today that is the Minimum Opposing Trade Distance with no band. The last check before a re-zero buy reads the same distance, so a wire never takes dollars the buy-back needs (`src/trading/otd_math.py, in DistanceSettings.rezero_pct`).

Now: a wire books whole cents. Its share joins the dollars the wire already carries. The whole cents of that total go to the target, and the rest stays carried on the wire. A share under one cent therefore carries until the carried total reaches one cent (`src/trading/smart_wire.py, in wire_booking`).

`src/trading/smart_wire.py` — `wire_booking`

```python
total_usd = carried_usd + share_usd
step = Decimal(repr(float(step_usd)))
booked_usd = (total_usd // step) * step if step > 0 else total_usd
return booked_usd, total_usd - booked_usd
```

Now: each share writes one line to the Trading Gate Activity on the selling bot. WIRE BOOKED names the whole cents that go out, WIRE CARRIED names a share that only joins the carried dollars, and WIRE HELD names a target that is missing or trades another wallet. A booking also writes WIRE INCOME on the receiving bot, and the credit lands in its fold tranches or in its Wire Credit bucket (`src/trading/scrumming/wire_routing.py, in WireRoutingMixin._route_one_wire`).

The lines of two sales whose Profit is $0.10, on a 5 % wire, read on a made-up fleet

```
WIRE CARRIED (SCRUM): $0.0050 for UNIT-B2, 5.00% of this sale's $0.1000 Profit, joins the $0.0000 the wire carried. The wire now carries $0.0050 and books it once it reaches $0.01.
WIRE BOOKED (SCRUM): $0.0100 to UNIT-B2, from 5.00% of this sale's $0.1000 Profit ($0.0050) and the $0.0050 the wire carried. $0.0000 stays carried on the wire.
WIRE INCOME: +$0.0100 from UNIT-A1 distributed evenly across 1 tranche(s) ($0.0100/tranche). Fold queue now $10.0100.
```

Now: the dollars a wire carries are saved in its row of the fleet file and come back at a restart (`src/trading/smart_wire.py, in WireCarries`). A wire that is removed by Disconnect, Disconnect All, a Dynamic ReWire pass or a bot removal gives its carried dollars back to the selling bot as wire credit, with one WIRE CARRY RETURNED line (`src/trading/scrumming/wire_routing.py, in WireRoutingMixin.take_back_wire_carry`).

Now: Paper and the Simulator split a sale's Profit the same way, in whole cents with the rest carried (`src/paper/paper_wire.py, in PaperWireManager.distribute_sale_profit` and `src/simulator/sim_wire.py, in SimWireManager.distribute_sale_profit`).

### Who made each wire

Each wire records who made it: the operator or Dynamic ReWire. A drag, Connect, a topology adopt and a push to Paper or the Simulator each make an operator wire, and a press on a Dynamic ReWire wire makes it an operator wire. Disconnect, Disconnect All and the right-click remove a wire of either maker (`src/gui/main_tabs/bot_visualizer_surface.py, in apply_routes`).

Dynamic ReWire may make a wire between two bots that have none, and may change or remove a wire it made. The wire manager refuses it any change or removal of an operator wire, and the refusal names the wire. No share, cap or booking changes.

`src/trading/smart_wire.py` — `WireMakers.refusal`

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

Each saved wire row keeps its maker, so a save, a restart and a fleet import change no maker. A saved row with no maker loads as an operator wire. The launch and the Qt build send each saved wire again with its saved maker (`src/trading/container/restore.py, in StateRestoreMixin.restore_smart_wires_from_state`). The Paper and Simulator wire managers keep the maker the same way.

`src/trading/smart_wire.py` — `SmartWireManager.export_wires`, one saved row

```python
{
    "source_id": str(src),
    "target_id": str(tgt),
    "pct": admitted_pct,
    MAKER_KEY: self._makers.maker_of(src, tgt),
}
```

### Dynamic ReWire

> Add Dynamic ReWire in the target area.  Will have entry field for hours.  Will automatically migrate smart wires credits from highest to lowest or lowest to highest profit within the chosen time frame.  Will create new wires as needed.  Will not remove user created wires.  Will also have a field for wire credit transfer rate.  Wiring methodologies shoudl be in a drop down menu.

> For the Dynamic ReWire timer, let's have a TF selector and a numeric entry field.  Default and minimum will be 1hr but can choose days, weeks, and months.

Now: a Dynamic ReWire group sits under the Rate field in the Quick Routing column, in both builds. The Qt group is drawn by `src/gui/visualizer/quick_routing.py, in QuickRoutingMatrix._build_rewire_group`, and the React group by `src/gui/web/quick_routing.js, in RewireGroup`.

Both groups draw the words and the values that one list names, and both save through one pass object (`src/gui/main_tabs/quick_routing_surface.py, in rewire_view`).

| Field | What it holds | At first |
| ----- | ------------- | -------- |
| Time frame | A whole number, never below 1, and a unit: Hours, Days, Weeks or Months. A month is a calendar month. | 1 Hours |
| Transfer rate | The share of each sale's Profit that every Dynamic ReWire wire carries, above 0 and at most 100 % | 25 % |
| Methodology | Highest to lowest profit, or Lowest to highest profit | Highest to lowest profit |
| On | Runs a pass at once, then once per time frame | Off |

A change is saved at once. A value the group cannot hold is refused with its reason, and the saved value stays. The Qt build shows the reason in a message box, and the React page shows it under the routing buttons. The settings file holds the group and the time of the last pass in one field (`src/core/settings.py, in AppSettings`).

`src/trading/dynamic_rewire.py` — `RewireSettings`

```python
enabled: bool = False
frame_count: int = FRAME_COUNT_MIN
frame_unit: str = HOURS
rate_pct: float = DEFAULT_RATE_PCT
methodology: str = HIGH_TO_LOW
last_run_s: float = 0.0
```

#### What one Dynamic ReWire pass does

A pass reads each live bot's realised profit over the time frame: the profit of its sells inside the frame, each sell matched first in first out against the buys before it. A live bot is a bot running in the live fleet. The figure comes from the fill history the bot's exchange walk already holds, so a pass makes no venue call. A bot whose fill history is not complete holds no reading, and the pass leaves it out.

`src/trading/scrumming/reconciliation.py` — `ReconciliationEngineMixin.realised_since`

```python
held = [*history.trades, *self._fills_since_walk]
asset = self.config.symbol.split("/")[0]
earlier = [one for one in held if float(one.timestamp or 0.0) < start_s]
whole = compute_position_health(held, asset).realized_pnl_usd
before = compute_position_health(earlier, asset).realized_pnl_usd
gained = float(whole) - float(before)
```

The pass ranks the bots of each wallet, highest profit first, and two equal profits rank by bot id. A wire moves dollars only between two bots on one exchange and one currency, so a bot never pairs with a bot in another wallet. The first bot pairs with the last, and the second with the second last. Each pair with a profit gap gets one Dynamic ReWire wire at the transfer rate. Under Highest to lowest profit the wire runs from the higher earner to the lower, and under Lowest to highest profit it runs the other way.

`src/trading/dynamic_rewire.py` — `planned_pairs`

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

Before it makes a wire, the pass removes each Dynamic ReWire wire between two ranked bots that no pair names. A Dynamic ReWire wire with an end that holds no reading stays. The pass then makes each named wire, or changes the share of its own wire. It skips a pair that an operator wire holds, and a share that would take the source past 100% of its Profit. Each skip writes one line to the Trading Gate Activity that names the reason. No operator wire changes, and the share cap and the booking are as they were.

Each change goes out on the bus with the maker Dynamic ReWire, as the two wire messages every press sends. The wire manager registers it, both grids draw it, and the fleet save writes it with its maker (`src/trading/dynamic_rewire.py, in DynamicRewire._send`).

The Trading Gate Activity lines of a pass, read on a made-up fleet

```
DYNAMIC REWIRE: skipped the wire UNIT-A1 -> UNIT-D4: the operator made a wire on this pair.
DYNAMIC REWIRE: skipped the wire UNIT-A1 -> UNIT-D4: This bot's wires would carry 125% of its Profit. Together they carry at most 100%. Lower a share or remove a wire first.
DYNAMIC REWIRE: 4 live bots ranked by realised profit over the last 1 hour, highest to lowest: 1 made, 0 changed, 0 removed, 1 skipped.
DYNAMIC REWIRE: no wallet holds two live bots with a profit reading over the last 1 hour, so no wire moves.
```

#### When a Dynamic ReWire pass runs

Turning the switch on runs a pass at once. While the switch is on, a timer asks each minute whether a pass is due, and a pass falls due one time frame after the last one. A pass that finds no wallet with two readings moves no wire, writes one Trading Gate Activity line, and is tried again at the next check. Turning the switch off stops the passes, and Dynamic ReWire's wires stay as they are.

`src/trading/dynamic_rewire.py` — `DynamicRewire.tick`

```python
held = self.settings()
if not held.enabled:
    return None
due = frame_due_s(held.last_run_s, held.frame_count, held.frame_unit)
if self._clock() < due:
    return None
return self.run_pass()
```

#### What a restart keeps of Dynamic ReWire

The settings file keeps the group and the time of the last pass. The fleet file keeps each Dynamic ReWire wire with its maker. After a restart both come back, and the next pass falls one time frame after the last pass saved before it. The launch builds the pass object before the window, so both groups open on the saved values.

`main.py` — the pass object and its timer

```python
rewire = install_rewire(DynamicRewire.for_fleet(settings, bot_manager, bus))
rewire_timer = QTimer()
rewire_timer.timeout.connect(rewire.tick)
rewire_timer.start(PASS_CHECK_MS)
```

#### Dynamic ReWire, read on a made-up fleet

Read in both builds, offscreen, on a made-up fleet of five bots in a scratch home, with every connection off the computer refused. Four bots share one wallet and the fifth trades in another. The transfer rate was 25 %, and every wire a pass made carried the maker Dynamic ReWire. Both builds read the same in every row.

| Realised profit over the last hour | What the pass did |
| ---------------------------------- | ----------------- |
| A 30, B 20, C 10, D 0; Highest to lowest | Made A to D and B to C. The bot in the other wallet stayed unwired. |
| The same; Lowest to highest | Removed those two, and made D to A and C to B |
| A 10, B 5, C 5, D 0 | Made A to D. B and C tie, so no wire joins them. |
| All four at 0, after a pass that wired A to D | Removed A to D. The operator wire B to C at 10 % stayed. |
| One bot | Moved no wire, and wrote one Trading Gate Activity line |
| A carries operator wires of 60 % and 40 % | Skipped A to D with the 100 % refusal, and made B to C |
| An operator wire A to D at 15 % | Skipped A to D. Its share and its maker stayed. |

Each time frame unit started the frame where it should: 1 hour back 3,600 s, 2 days back 172,800 s, 1 week back 604,800 s, and 1 month back from 31 March to 28 February. A sell just before the frame did not count. Typed into the time frame under each unit, 0, 0.5 and 1.5 were refused with the reason in both builds and the saved value stayed, and 1 and 24 were saved. With the switch off, no pass ran two hours after the last one. After a restart the group and the two wires came back, no pass ran half an hour after the last one, and a pass ran once the hour was up. No connection left the computer.

The group does not widen the Quick Routing column. Read offscreen on this computer, the Qt column asks a 438 pixel minimum width both with the group and without it.

### A bot's shares, read together

A save that would take one bot's wires past 100% of its Profit, or put a share below zero, is refused before anything is written. On the Qt build the drag box and Quick Routing each show the reason in a message box, and Quick Routing shows it before its confirm question. The fleet file's wire list refuses the same change as a backstop (`src/gui/main_tabs/bot_visualizer_surface.py, in routes_refusal`), and so do the live, Paper and Simulator wire managers.

`src/gui/main_tabs/bot_visualizer_surface.py` — `apply_routes`

```python
refusal = routes_refusal(state, add, remove)
if refusal:
    raise WireSetRefused(refusal)
```

The React page holds the same refusal. Its drag box opens again with the reason above the prompt, and its Quick Routing records the reason as a notice. Read on the running page at 1400 by 900 with a made-up fleet, the React page stores no dragged wire, and its Connect stops at the confirm question because the page sends no reply. The locust grid starts below the window and the routing panel is 0 pixels tall, so neither control can be reached there today.

`src/gui/main_tabs/bot_visualizer_surface.py` — `WireBoard.add`

```python
self.wires.append(wire)
self.emitted.append(
    [
        BOT_LOG_TOPIC,
        source_id,
        WIRE_CONNECTED_LOG_FORMAT.format(pct=pct, target=short_id(target_id)),
    ]
)
self.emitted.append([WIRE_CREATED_TOPIC, source_id, target_id, pct])
```

**The sentences this overtakes**, from the paragraph above. They are not edited and not removed:

> Read on the running page at 1400 by 900 with a made-up fleet, the React page stores no dragged wire, and its Connect stops at the confirm question because the page sends no reply. The locust grid starts below the window and the routing panel is 0 pixels tall, so neither control can be reached there today.

**The current reading.** The React page saves a wire the way the Qt page does. OK in the drag box writes the wire into the saved fleet before the page draws it, and a set the saved fleet refuses opens the box again with the reason. The drag box also refuses a share of 0, with the words Quick Routing uses for a rate of 0. Connect draws its question on the page: Yes saves the wires and No saves nothing. A page built again reads the saved wires back. Read on the running page at 1400 by 900 with a made-up fleet of 38 bots, the locust grid and the routing panel are each 836 pixels tall, and the pointer reaches all three routing buttons.

`src/gui/main_tabs/bot_visualizer_surface.py` — `BotVisualizerModel.answer_panel`

```python
refusal = (
    board_refusal(self.board.wires, source, target, share)
    or zero_share_refusal(share)
    or self._save_refusal([[source, target, share]], [])
)
```

### The percent a wire is allowed to carry

One rule decides whether a stored percent is a number, and every reader of the
topology reads it through that rule, so a percent the Bot Swarm tab draws as an
em dash can never route a share.

`src/trading/smart_wire.py` — `routable_pct` and `pct_kind_refusal`

```python
def routable_pct(value) -> Optional[float]:
    """One stored wire percent as a float, or None when no reading admits it."""
```

A bool is refused by name. `float(True)` answers 1.0, so a saved `true` would
otherwise stand as a one percent wire nobody configured. `register_wire` and
`import_wires` refuse that kind before they store anything,
`src/trading/scrumming/wire_routing.py, in WireRoutingMixin._route_scrum_proceeds_via_wires`
routes a share only from a percent those two stored, and
`export_wires` drops such a row from the save and logs which route is gone.
`PaperWireManager` and `SimWireManager` read the same two functions, so the
three engines admit and refuse the same values.

Three readings on the per-bot ledger answer where a bot's capital came from and
how much of it has aged enough to move on.

| Reading on `BotLedger` | Answers |
| ---------------------- | ------- |
| `predominant_source` | Which bot sent the most of what this one holds |
| `mature_profit_total` | Profit above the bot's maturity threshold |
| `mature_profit_available` | The mature figure less what a saved ledger recorded as allocated |

Maturity is a growth threshold, not an age and not a share. A bot's capital is
mature once it is worth more than three times what it started with, and the
mature figure is then the whole profit above that starting capital. Below the
threshold the figure is zero.

`src/trading/smart_wire.py` — `mature_profit_usd`

```python
MATURE_GROWTH_PCT: float = 200.0

if value < basis * (1.0 + MATURE_GROWTH_PCT / 100.0):
    return 0.0
return value - basis
```

One function decides maturity everywhere. The per-bot ledger reads it against
the seed capital, and the header strip reads it against the exchange cost basis
of each bot's holdings, so the two readings cannot disagree about what mature
means.

`src/trading/smart_wire.py` — `BotLedger.mature_profit_total`

```python
return mature_profit_usd(
    self.starting_balance, self.starting_balance + self.total_profit
)
```

### What the provenance breakdown counts

The breakdown is one line per funder, biggest amount first. A line is the
running total that funder has supplied to this bot: the seed the bot was created
with, plus every wire transfer that funder has sent it since. The seed sits
under the key `SEED` when no bot funded the creation, and under the funding
bot's own id when one did.

One method writes the map. Every live transfer books through
`src/trading/smart_wire.py`, in `book_transfer`, which moves three figures
together — the source ledger's outgoing total, the target ledger's incoming
total, and the target's breakdown line for the source. Both live transfer paths
call it: `src/trading/scrumming/execution.py`, in `_route_unfoldable_proceeds` on a
detonation and a Shadow exit, and `src/trading/scrumming/wire_routing.py`, in
`_route_scrum_proceeds_via_wires` on a scrum and a manual scrum.
A transfer cannot reach the totals without reaching the breakdown.

Now: a scrum or a manual scrum sends each wire its share of its Profit alone, a detonation sends each wire its share of its proceeds, each books whole cents and carries the rest, and a fold books no transfer (`src/trading/scrumming/wire_routing.py, in _route_scrum_proceeds_via_wires`).

`src/trading/smart_wire.py` — `book_transfer`

```python
def book_transfer(self, source_id: str, target_id: str, usd: float) -> bool:
    """Book one wire transfer onto the two ledgers it moves money between."""
```

An amount no reading admits books nothing and answers `False`, so the totals and
the breakdown a ledger already holds stay readable. A breakdown line already
unreadable keeps the figure it has, because adding to it would turn a line the
tab draws as an em dash into one it draws as money.

The predominant funder row reads the same map through
`src/trading/smart_wire.py`, in `BotLedger.predominant_source`, which answers
the largest line other than `SEED`. A bot no wire has funded has no such line,
so the row reads `— (SEED-funded only)`.

Paper and the Simulator book the same three figures in their own managers,
`src/paper/paper_wire.py`, in `PaperWireManager._book`, and
`src/simulator/sim_wire.py`, in `SimWireManager._book`. The same wiring reads
the same breakdown on all three screens.

### What the group draws now

The Provenance & Mature-Profit Spawn State group draws three rows: the starting
balance, the predominant funder and the provenance breakdown. It drew three more
— the mature profit total, the mature profit allocated to spawns and the mature
profit available — and those three came off every screen that shows the group.

The heading is written once, and the three screens in the table below read it
from there, so changing the heading is one edit. A single ampersand in a box
title is read as a keyboard shortcut mark, so the doubled form is what the three
boxes are given and one ampersand is what each screen draws. The Electron panel
reads the same words out of the shared model.

`src/gui/main_tabs/bot_swarm_tab_surface.py` — the heading and the three rows

```python
PROVENANCE_GROUP_TITLE = "Provenance & Mature-Profit Spawn State"
PROVENANCE_GROUP_TITLE_QT = PROVENANCE_GROUP_TITLE.replace("&", "&&")

STARTING_ROW_LABEL = "Starting balance (seed):"
PREDOMINANT_ROW_LABEL = "Predominant funder (PPS):"
PROVENANCE_ROW_LABEL = "Provenance breakdown:"
```

Each of the three could only ever read `$0.0000`. Nothing in the program works
out the allocated figure; three places write it and each only copies it back out
of a saved row, so a zero saved comes back as a zero. The total and the
available figure are worked out from a ledger's `total_profit`, and the only
method that adds to `total_profit` is called from one place that nothing calls.
A money figure that can only read zero tells the operator nothing, because he
cannot tell a true zero from a reading that was never fed.

The sum itself is sound and stays where it is. `mature_profit_usd`,
`BotLedger.mature_profit_total` and `BotLedger.mature_profit_available` are
unchanged, and the header strip still reads maturity against the exchange cost
basis of each bot's holdings. Only the three rows on the tab came off.

| Screen | Where |
| ------ | ----- |
| Live | `src/gui/live_settings/bot_swarm_tab.py` |
| Paper | `src/gui/paper/paper_bot_swarm_tab.py` |
| Simulator | `src/gui/simulator/sim_bot_swarm_tab.py` |
| The shared model the panel reads | `src/gui/main_tabs/bot_swarm_tab_surface.py` |

**The sentences this overtakes**, from the start of this section and from the
block above:

> The Provenance & Mature-Profit Spawn State group draws three rows: the starting
> balance, the predominant funder and the provenance breakdown.

> A single ampersand in a box title is read as a keyboard shortcut mark, so the
> doubled form is what the three boxes are given and one ampersand is what each
> screen draws.

> `PROVENANCE_GROUP_TITLE = "Provenance & Mature-Profit Spawn State"`

**The true sentences.** The heading is `Provenance`. It names the three rows the
group holds and names nothing else, because the clause that named mature-profit
spawn state named three readings that came off the box.

`src/gui/main_tabs/bot_swarm_tab_surface.py` — the heading and the three rows

```python
PROVENANCE_GROUP_TITLE = "Provenance"
PROVENANCE_GROUP_TITLE_QT = PROVENANCE_GROUP_TITLE.replace("&", "&&")

STARTING_ROW_LABEL = "Starting balance (seed):"
PREDOMINANT_ROW_LABEL = "Predominant funder (PPS):"
PROVENANCE_ROW_LABEL = "Provenance breakdown:"
```

The heading carries no ampersand, so the doubled form and the plain form are the
same word and every screen that shows the group draws `Provenance`. The three Qt
screens read `PROVENANCE_GROUP_TITLE_QT` and the two panel scripts read the title
out of the payload, so none of them spells the words and the three builds cannot
disagree about them.

The three rows are unchanged. Each keeps the label above, the breakdown row keeps
`PROVENANCE_STYLE` and its word wrap, the funder row draws
`— (SEED-funded only)` for a bot that only ever held its seed, and an em dash for
a ledger that refuses to name a funder.

The summary box at the top of the tab is headed `Swarm Connections & Capital
Flow`, and its words are declared in the same place as the provenance heading.

`src/gui/main_tabs/bot_swarm_tab_surface.py` — the two headings and the forms Qt
is given

```python
SUMMARY_GROUP_TITLE = "Swarm Connections & Capital Flow"
PROVENANCE_GROUP_TITLE = "Provenance"
# A QGroupBox title reads a single ampersand as a mnemonic mark, so Qt takes two.
SUMMARY_GROUP_TITLE_QT = SUMMARY_GROUP_TITLE.replace("&", "&&")
PROVENANCE_GROUP_TITLE_QT = PROVENANCE_GROUP_TITLE.replace("&", "&&")
```

The three Qt screens read `SUMMARY_GROUP_TITLE_QT`, and each panel script reads
its title out of the payload, so no drawing surface spells either heading. The
derived form is `Swarm Connections && Capital Flow`, so each box draws the same
words it has always drawn.

**The sentence this overtakes.** The page carried no sentence naming where the
summary heading is spelled. Changing either heading is one edit in one file, and
the doubled form stays correct for whatever wording the declaration holds.

One function bounds what a bot may send away. It reads the target balance, the
band edges, the ammunition the next fold needs and the cash on hand, and returns
the exportable share as a percentage. A bot never exports the capital it is
holding to buy the dip it is waiting for.

`src/trading/smart_wire.py` — `compute_safe_outflow_pct`

```python
def compute_safe_outflow_pct(
    scrum_profit_usd: float,
    target_balance_usd: float,
    current_price: float,
    band_lower: float,
    band_upper: float,
    next_fold_ammo_usd: float,
    current_cash_usd: float,
    compound_growth_pct: float,
    retained_this_cycle_usd: float,
) -> float:
```

## Landing the profit

The USD arrives at the destination and spreads evenly across the open fold
tranches. Where no tranche stands, it parks instead, and the parked pool drains
into the next tranche that opens. Parked credits are routed income, never a
tranche.

`src/trading/scrumming/wire_routing.py` — `apply_wire_income`

```python
def apply_wire_income(self, usd: float, source: str, ref: str = "") -> dict:
    """Apply incoming Smart Wire USD to this bot's fold queue.
```

Each tranche keeps its wire-credit provenance, held by three methods.

| Method | What it does |
| ------ | ------------ |
| `_add_wire_credits` | Appends one detail entry per arrival |
| `_compact_wire_credits` | Bounds how many entries a tranche holds |
| `_roll_wire_credit_overflow` | Folds everything past the cap into a rolled total that keeps the sums exact |

## The tranche book

`FoldTrancheAccountingMixin` in `src/trading/scrumming/fold_tranches.py` owns
the queued fold tranches, the discharge order the buy path reads, and the
lifetime counters. It places no orders.

Four methods carry the fold through, in this order.

| Method | Step |
| ------ | ---- |
| `_fold_eligible_tranches` | Selects what may fold at the current price |
| `_fold_discharge_order` | Fixes the order they discharge in |
| `_plan_fold_consumption` | Builds the plan |
| `_settle_fold_plan` | Books it |

**The `_plan_fold_consumption` row in the table above is overtaken.** It is not
edited and not removed.

Now: a fold from the tick carries the fold through these four methods, in this
order (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._reached_fold_plan`).

| Method | Step |
| ------ | ---- |
| `_fold_eligible_tranches` | Selects what may fold at the current price |
| `_fold_discharge_order` | Fixes the order they discharge in |
| `_reached_fold_plan` | Builds the plan from each tranche the fold's price reaches, a marked one only for a Manual Fire buy |
| `_pay_reached_tranches` | Books the share of the plan the fill paid, through `_settle_fold_plan` |

### Merge, despawn, clear

Three functions collapse or remove a tranche. No other code path does.

**Merge.** `_top_up_remnant_fold_tranches` folds a new sell's USD into
part-spent tranches instead of opening more records, and
`_bound_new_fold_tranches` merges one sell's fresh slice back to a single
record when the fill arrived as many lots. Both reduce the record count and
move USD; neither loses any.

### A fourth function combines a standing pair within a tenth of a percent

**The sentence at the head of this subsection is overtaken.** It is not edited
and not removed. It read:

> Three functions collapse or remove a tranche. No other code path does.

A fourth now does. `src/trading/scrumming/fold_tranches.py`, in
`_combine_fold_tranches_within_distance`, combines two standing fold tranches
whose reference prices sit inside a tenth of a percent of each other. It runs
each time a sale queues a tranche, after the top-up.

`src/trading/scrumming/sizing.py`, in `merge_fold_tranches_within_distance`,
holds the arithmetic, and `src/trading/stack_math.py`, in
`within_merge_distance`, holds the figure. The Stack ladder read that same
declaration already.

The survivor keeps the lower reference price, which is the stricter fold
threshold, sums the cash and the units, takes the units-weighted original cost
and names both events. It moves USD and loses none, as the two merges above it
do, and it brings the opened counter down by what it combined so
`created - closed - discarded == standing` still holds.

Driven on a hand-built pair in one run: refs 0.05 percent apart combined, two
records into one carrying $100.0000 and 1.000000 units at a cost basis of
85.00000000; refs 0.5 percent apart stayed as two.

A standing Stack rung also combines with a new rung inside the same distance,
through `src/trading/stack_math.py`, in `merge_into_standing_rungs`. A rung
holding a venue order is never a candidate, since combining it would need that
order cancelled.

**Despawn.** Aged tranches are removed outright. The record leaves the book,
the queue total recomputes from what is left, and the count lands in the
discarded ledger rather than the closed one, because a closed tranche is one
that folded. That split holds one invariant true.

`src/trading/scrumming/fold_tranches.py` — `_despawn_aged_tranches`

```python
def _despawn_aged_tranches(self, now: Optional[float] = None) -> dict:
    """Remove tranches older than ``config.tranche_despawn_days``.

    Removing a fold tranche recomputes ``_fold_queue_usd``, the
    derived aggregate behind the tick's ``_fold_queue_usd == 0``
    short-circuit and the panel's "Parked USD", and counts the
    record in ``_tranches_discarded_lifetime``, never in
    ``_tranches_closed_lifetime``, because a closed tranche is one
    that FOLDED. That split keeps
    ``created - closed - discarded == standing`` true.
```

**The words "the tick's ``_fold_queue_usd == 0`` short-circuit and the panel's "Parked USD"" in the block above are overtaken.** They are not edited and not removed.

Now: the queue total stands behind the panel's Fold queue USD alone. The tick's early return below the interval reads its distribution accumulator, not the fold queue (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._despawn_aged_tranches`).

An aged stack tranche still holding a resting limit order is kept and counted
separately, since removing it would leave that order on the book with nothing
tracking it. The threshold reads the same shared helper the settings spinbox
reads, so the sweep and the control cannot disagree about what a stored value
means.

The sweep's report now names its counts the way the preview beside it already
did, so the two agree on the word as well as on the number. The key set below
replaces the one in the block above, and the line the operator reads says
removed where it used to say delisted. Nothing outside the sweep read the old
names.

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

Two removers touch the stack ledger, not one. The age-driven sweep is one and
the operator's own clear is the other, and both move the same discarded counter.

```python
def clear_stack_tranches(self, reason: str = "operator") -> dict:
    """Discard this bot's standing Stack tranches, trading nothing."""
```

**Clear.** `clear_fold_tranches` discards every queued tranche and trades
nothing. Holdings, the main lots, the target balance and the parked wire
credits all survive it, and the report warns when parked credits remain.

### One admission rule for every lifetime counter

The invariant above holds only while every term of it is read the same way.
One rule reads them all: `as_whole_count`, in
`src/trading/container/config.py`. It admits a whole number and nothing else.
A stored flag, a text number, a not-a-number, an endless number, a fraction
and a whole number too large for a float each answer "no usable count", and
none of them raises.

Seven counters read it: the four fold counters, the scrum-sells counter and
the two stack counters.

| Reader | What a refused counter does there |
| ------ | --------------------------------- |
| `src/trading/scrumming/state_io.py`, in `admitted_counter` | Lands zero and names the bot, the field and the stored type in the log |
| `src/gui/live_settings/fold_tokens.py`, in `fold_lifetime_counter` | Returns no count and logs the same three facts |
| `src/gui/live_settings/stack_tranches_tab.py`, in `_stack_lifetime_counter` | The same, for the two stack counters |
| `src/gui/main_tabs/fold_tranches_tab_surface.py`, in `guarded_count` | The same reading, for the second build |
| `src/gui/main_tabs/stack_tranches_tab_surface.py`, in `lifetime_counter` | The same reading, for the second build |

The Paper and Simulator panels are forks of the Live ones and read the same
rule. Both fold forks call `fold_lifetime_counter` in
`src/gui/live_settings/fold_tokens.py`, the one module all three fold panels
share. Each stack fork carries `_stack_lifetime_counter`, matching the Live
panel's own, so no screen reaches across from the Simulator into Live to read
a count.

| Panel | Reader |
| ----- | ------ |
| `src/gui/paper/paper_fold_tranches_tab.py` | `fold_lifetime_counter` |
| `src/gui/simulator/sim_fold_tranches_tab.py` | `fold_lifetime_counter` |
| `src/gui/paper/paper_stack_tranches_tab.py` | `_stack_lifetime_counter` |
| `src/gui/simulator/sim_stack_tranches_tab.py` | `_stack_lifetime_counter` |

`src/gui/main_tabs/fold_tokens_surface.py` holds a third copy of
`compose_cycle_close_ratio`, and no counter reaches it. That module reads no
bot and no stored field: `src/core/desktop_bridge.py` registers its
`view_model` as the handler for the `fold_tokens.state` method, and
`src/gui/web/fold_tokens.js` draws that payload's colours, sort orders, column
tooltips, row heights and step names. Its ratio copy answers only a request
that names the step and carries its own three numbers.

`admitted_counter` sits on both halves of the save path, so a counter the
panel will not print is also a counter the file will not store. A stored flag
used to be written back as the count one, which made the fault permanent;
it is now written back as zero, with the field named in the log.

On screen a refused counter draws an em dash and never a number. The Cycle
close ratio row and the Fill ratio row each say a counter is unreadable rather
than work out a share from the terms they can still read. The Clear Lifetime
Counters button stays live and its confirmation prints the dash, so an
unreadable count is never the reason an operator cannot zero the ledger.

## Where the fleet comes from

One file is the only source of the bots, and of their wires, ledgers and
tranches with them. `StateManager` in `src/core/state_manager.py` reads and
writes it. Two restore methods rebuild the fleet and its topology from it, and
one save method writes it back. A restored bot connects to nothing and places
no order until the operator starts it.

`src/trading/container/restore.py` — `StateRestoreMixin.restore_bots_from_state`

```python
def restore_bots_from_state(self, state: dict) -> list[str]:
    """Recreate every persisted bot in IDLE state; return the ids restored.

    Connects to no exchange and places no order. Each restored bot carries
    a ``_restored`` flag and stays IDLE until the operator starts it, which
    is what triggers the exchange sync before any trading.
    """
```

`restore_smart_wires_from_state` in the same mixin rebuilds the topology.
`delete_bot` is the only path that removes a record.

## Capital claims

One reservation per bot stands against a wallet. A total above the wallet
figure is refused whole, and the free figure reports what is left. The claims
settle against the venue, because the exchange is the authority.

The dollar registry's file and its reservation method are gone.
The claims table lives in one registry now, and
`src/trading/capital_reservation.py, in CapitalReservationRegistry.reserve`
takes a claim. It stores a reservation record and returns its token rather than
a granted figure, and
`src/trading/capital_reservation.py, in CapitalReservationRegistry.effective_available`
answers what is left. The block below records the older contract.

```python
"""Create or replace ``bot_id``'s ``Reservation`` and return
``(granted, reason, granted_usd)``.

A total above the ``_wallet_usd`` figure is refused whole with
``granted_usd`` 0, and a ``_wallet_usd`` of None grants unchecked.
"""
```

The dollar registry's table reached the frontend through its own bridge method,
named in the table at the foot of this file. A Qt panel beside it was declared
and no screen built it, and the section below records that both are gone.

### The dollar registry and its table are gone

The paragraph above describes a subsystem the tree no longer holds. Nothing
imported the dollar registry, so nothing built one, and the table it fed could
draw no row.

Four modules are removed: the registry in `capital_registry`, the
Qt table in `capital_registry_panel`, the view model in
`capital_registry_surface`, and the renderer page in
`src/gui/web/capital_registry.js`.

The bridge no longer offers the method. `build_registry` in
`src/core/desktop_bridge.py` returns 72 methods, and none of them starts with
`capital_registry`. The renderer manifest lists 68 modules, and every one has a
file on disk.

The slot that held the dollar registry is removed with it. `BotManager` carried
a `_capital_registry` attribute, a setter with no caller, and five methods that
read it. Every method they called on it — `request_reservation`,
`release_reservation`, `grow_reservation`, `get_reservations` and
`reconcile_with_exchange` — has no definition anywhere in the tree, so filling
the slot would have raised on the first call. The attribute, the setter and the
five readers are gone.

Claims in asset units are a different mechanism and they stay.
`CapitalReservationRegistry` in `src/trading/capital_reservation.py` holds one
claim per bot in target-asset units. The saved claim state held 38 of them on
2026-09-13. A bot resolves that registry itself, through
`CapitalReservationMixin._crr`, and claims on its first tick.

## Bridge

Seven methods serve this screen, and the renderer modules carry the matching
names.

| Bridge method | Serves |
| ------------- | ------ |
| `bot_visualizer.state` | The whole tab |
| `bot_swarm_tab.state` | The three sub-tabs and the header row |
| `bot_node.state` | One locust card |
| `wire_canvas.state` | The wire overlay on the grid |
| `quick_routing.state` | The quick routing matrix |
| `capital_registry.rows` | The reservation table |
| `fold_tranches_tab.state` | The tranche book |

The row for `capital_registry.rows` names a method the bridge no longer offers.
Six methods serve this screen now. `build_registry` in
`src/core/desktop_bridge.py` is the table that decides, and it registers the
other six.

## 2026-09-07 15:58 - no issue recorded - ten single-word tabs, each on its own ground

The Bot Swarm is a proprietary capital reinforcement network system that allows profit to be dynamically and strategically routed between positions with the primary intention of this being to accelerate accumulation curves. Smart Wires are dragged between active bots or the quick connection matrix can be used to route multiple streams to different destinations. Each wire can carry a different percentage amount of profit. Profit sent over Smart Wires are registered at the destination as Wire Credits and these are then distributed into standing Fold Tranches which allow them to have a Surplus that will be spent to increase the Target Balance up to the Maximum Growth Per Cycle. Yes, that is probably a mouth full but hopefully the settings and names are, for the most part, self-explanatory.

The tab is now called Swarm. It sits sixth on the bar, on the gold ground
with red text.

Each bot draws as one locust card on the grid, and wires drag between nodes.

`src/gui/visualizer/bot_node.py` — `BotNodeWidget`

```python
class BotNodeWidget(QWidget):
    """Paint one bot as a locust, fed by set_bot_data and animate.

    paintEvent draws the wings, abdomen, thorax and head, then the
    symbol, the P/L and the bot_id as text.
    """
```

`SmartWireManager` in `src/trading/smart_wire.py` owns the topology and one
ledger per bot. One function bounds what a bot may export, reading the target
balance, the band edges and the ammunition the next fold needs, which stops a
bot sending away the capital it holds for its own dip.

`src/trading/smart_wire.py` — `compute_safe_outflow_pct`

```python
def compute_safe_outflow_pct(
    scrum_profit_usd: float,
    target_balance_usd: float,
    current_price: float,
    band_lower: float,
    band_upper: float,
    next_fold_ammo_usd: float,
    current_cash_usd: float,
    compound_growth_pct: float,
    retained_this_cycle_usd: float,
) -> float:
```

At the far end, arriving USD spreads across the open fold tranches, or parks as
a pending wire credit while no tranche stands.

`src/trading/scrumming/wire_routing.py` — `apply_wire_income`

```python
def apply_wire_income(self, usd: float, source: str, ref: str = "") -> dict:
    """Apply incoming Smart Wire USD to this bot's fold queue.
```

Three functions collapse or remove a tranche and no others: merge, despawn and
clear. Despawn removes an aged record outright rather than holding it in a
delisted state, and the count lands in the discarded ledger rather than the
closed one.

`src/trading/scrumming/fold_tranches.py` — `_despawn_aged_tranches`

```python
_days = self._despawn_threshold_days()
report = {
    "threshold_days": _days,
    "fold_delisted": 0,
    "stack_delisted": 0,
    "stack_kept_live_order": 0,
    "ageless_kept": 0,
    "usd_delisted": 0.0,
}
```

The fleet, and its wires, ledgers and tranches with it, comes from one state
file alone. A restored bot connects to nothing and places no order until the
operator starts it.

`src/trading/container/restore.py` — `StateRestoreMixin.restore_bots_from_state`

```python
def restore_bots_from_state(self, state: dict) -> list[str]:
    """Recreate every persisted bot in IDLE state; return the ids restored.
```

Three sub-tabs open the screen: Bot Swarm, Simulator Swarm and Paper Swarm. The
header row holds the drag hint, an identifier privacy dot that masks the bot
hashes and the symbol labels together, the Privacy Mode button, and three
controls. Exchange filters both the swarm and the quick routing scope. Theme
lists the four palettes. The Wires slider sets wire opacity from 0 to 100 %.

The quick routing matrix fills the right half in three zones: the source list,
the Rate field between them, and the destination list. Every checked source
wires to every checked destination at that rate, and four conditions are
refused out loud before anything is created.

`src/gui/visualizer/quick_routing.py` — `QuickRoutingMatrix._on_connect_clicked`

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

A confirmation puts the count in front of the operator before Connect,
Disconnect or Disconnect All runs.

(Grid View)

![](p30-i1.png)

Each card carries the symbol above, the realised profit below it, and the
first eight characters of the bot id at the foot. The profit colour is the
theme's success colour at zero and above and the error colour below, and the
abdomen gradient takes that same colour with its alpha scaled by the size of
the figure.

Privacy Mode is off in the figure, so the symbol and the id both draw plain.
One field id covers all three readings on a card, the symbol, the short bot id
and the tooltip, so a card is never half masked.

`src/gui/visualizer/bot_node.py` — the symbol, drawn through the one mask

```python
p.drawText(
    QRectF(0, 2, w, 11),
    Qt.AlignCenter,
    _mask_or(symbol, "bot_swarm.identifiers"),
)
```

Now: the line under the bot's state reads its trades, then its fills after a slash where an order filled in pieces, then the words trades / fills. Where the line is wider than the card, its text shrinks by half a point at a time, to 4 points at the least, so the whole line stays on the card, in both builds. The card's mouse-over leaves that line out, so it holds twenty words at most.

`src/gui/main_tabs/bot_node_surface.py, in fitted_fact_pt`

```python
size = float(FACT_FONT_SIZE_PT)
while size > FACT_FONT_MIN_PT and width_at(size) > room_px:
    size -= FACT_FONT_STEP_PT
return max(size, FACT_FONT_MIN_PT)
```

Theme names the palette the canvas paints in. The module declares four, and the
figure sits on Quantum Circuit. The palette decides the locust body, the
success and error colours the profit line takes, and the four corner brackets
around each card, which draw in the second accent at low alpha.

`src/gui/visualizer/themes.py` — the palette the figure is on

```python
"quantum": {
    "name": "Quantum Circuit",
    "bg": QColor(10, 15, 25),
    "accent": QColor(0, 200, 255),
    "accent2": QColor(0, 255, 200),
    "success": QColor(0, 255, 136),
    "warning": QColor(255, 180, 0),
    "error": QColor(255, 50, 80),
```

The wires cover the grid, because the grid is the only surface whose
coordinates a wire can be drawn against. Each wire carries its own percentage,
drawn beside it. Drag between two nodes to create a wire, and right-click a
wire to remove it.

A wire's percentage sits in a rounded dark badge at the midpoint of the curve,
so a wire crossing a card still reads. The Wires slider at the top right sets
the opacity of the whole overlay rather than of any one wire.

`src/gui/visualizer/wire_canvas.py` — the badge under the label

```python
label = f"{pct}%"
font = QFont("Consolas", 8, QFont.Bold)
p.setFont(font)
fm = p.fontMetrics()
tw = fm.horizontalAdvance(label) + 8
badge = QRectF(label_pt.x() - tw / 2, label_pt.y() - 9, tw, 18)
```

React draws this tab. The choice is made in one place, under the screen name
`BOT_SWARM`. A build stamped for Qt gets the old widget. Every other build gets
the web one, which holds the tab's page in a single view and answers the calls
the main window already made.

`src/gui/main_tabs/bot_swarm_tab.py` — `BotSwarmTabMixin._build_bot_swarm_tab`

```python
    def _build_bot_swarm_tab(self) -> None:
        """Build the Bot Swarm tab and add it to the main tab widget."""
        from ..variant_surface import BOT_SWARM, surface_class

        try:
            built = surface_class(BOT_SWARM)()
```

Every header control reports back to Python. The privacy dot, the Privacy Mode
button, the Exchange and Theme pickers and the Wires slider each send one
action. The screen then redraws from the answer.

`src/gui/react_bot_swarm_tab.py` — `BotSwarmReactTab.take`

```python
        def take(self, params: dict) -> dict:
            """Apply one action to the model, push the payload and return it."""
            answer = surface.apply_action(self._state, params)
            self._last_model = answer
            if self._page_ready:
                self._run(push_script(answer))
            return answer
```

A drag between two bots opens the rate box. A drag between two bots already
wired opens the disconnect confirmation. A drag released on empty space offers
the source bot's outgoing wires. One method decides which of the three it is,
so both screens ask the same question in the same words.

`src/gui/main_tabs/bot_visualizer_surface.py` — `BotVisualizerModel.finish_drag`

```python
    def finish_drag(self, source_id: str, target_id: str) -> Optional[dict]:
        """Set ``panel`` to what a wire drag from ``source_id`` asks for next.

        ``WireBoard.finish_drag`` decides the outcome; this turns it into
        the rate box, the disconnect confirmation or the wire picker the
        screen shows.
        """
```

### The window a bot row opens

Clicking a bot opens its own settings window. Which window opens depends on the
build. The React build draws the header, the tab strip and every tab inside one
embedded browser; the Qt build draws the widget tree those tabs describe. The
Simulator opens the same window from its own bot rows.

`src/gui/main_window.py` — `_on_bot_clicked`

```python
from .variant_surface import BOT_LIVE_SETTINGS, surface_class

_cls = surface_class(BOT_LIVE_SETTINGS)
dlg = _cls(current_bot, self._bot_manager, self)
```

The React side is a subclass, not a rewrite. It replaces only the method that
builds the widgets, so an edit still travels the same route into the bot.
`_mark_changed` records the field against what the bot holds now, and
`_apply_changes` writes it. The window carries no second copy of that logic.

Now: each box on the React Settings tab keeps the operator's edit until Apply, and the window records it only where the Qt control could hold it, a list pick as its item (`src/gui/main_tabs/live_settings_tab_surface.py, in admitted_edit`).

`src/gui/react_bot_live_settings.py` — `BotLiveSettingsReactDialog.apply_edit`

```python
field = field_for(str(asked.get("name") or ""))
if not field:
    return
self._mark_changed(field, asked.get("value"))
```

Each tab is drawn by its own renderer module into a named empty space the
window leaves for it. `TAB_PLAN` pairs the tab with that space, its module and
the surface that builds its payload from the bot. A tab whose surface refuses
the bot draws the reason in that space rather than nothing.

`src/gui/react_bot_live_settings.py` — `TAB_PLAN`, the first two rows

```python
("Status", "status-page", "acervatorLiveStatus", "live_status_tab_surface"),
(
    "Settings",
    "settings-page",
    "acervatorLiveSettingsTab",
    "live_settings_tab_surface",
),
```

A refusing tab costs one tab, never the window. On the Qt side
`_add_guarded_tab` and `_install_guarded_tab` build each tab and, on a refusal,
add a page naming the kind that refused and the value, so the other six tabs
still open and the operator's click still reaches a window. On the React side
`tab_payload` answers a fault payload for that one space, with its import and
its model lookup inside the same guard, because `redraw` fills every space in
one loop.

`src/gui/bot_live_settings.py` — `_add_guarded_tab`

```python
try:
    page = self._wrap_scrollable(build())
except Exception as tab_exc:
```

## 2026-09-09 22:12 - #128 - one view, growth stages, and wires that hang

List View is gone. The header row now holds the drag hint, the identifier
privacy dot, the Privacy Mode button, Exchange, Theme and the Wires slider. The
View picker between Theme and Wires is removed, and the grid of locust cards is
the whole left pane.

`src/gui/bot_visualizer.py` — the grid goes straight into the row

```python
            inner_hbox = QHBoxLayout()
            # No gap: _quick_routing_matrix takes every pixel the grid leaves.
            inner_hbox.setSpacing(0)
            inner_hbox.addWidget(self._grid_widget)
            inner_hbox.addWidget(self._quick_routing_matrix, stretch=1)
```

### The card is smaller and the grid is wider

A card asks for 88 by 78 pixels, down from 112 by 98. That is 6,864 pixels of
area against 10,976, a drop of 37 per cent, and the grid fits eight columns
where it fitted six. The three text rows are measured in points rather than in
card units, so they survive the smaller card unchanged; the insect body scales
by the same ratio as the card.

`src/gui/visualizer/bot_node.py` — the card size

```python
CARD_WIDTH_PX = 88
CARD_HEIGHT_PX = 78
```

### Four growth stages, keyed on realised profit

Each card sits in one of four stages. The stage comes from the bot's realised
profit measured against its cost basis, both pulled from the exchange, and the
200 per cent floor is the same number the Smart Wire maturity test reads.

| Stage | Realised growth | Dominant colour | Decoration |
| ----- | --------------- | --------------- | ---------- |
| Hopper | 0 to 99 % | grey and black | wing buds, two tergites |
| Fledgling | 100 to 199 % | red and white | three tergites |
| Immature adult | 200 to 299 % | silver | full grown, four tergites |
| Mature adult | 300 % and over | gold | three crown spines |

The stage names are the published ones. They come from the FAO Desert Locust
Guidelines, part one, Biology and behaviour, by Symmons and Cressman, which names
the hopper, the fledgling, the immature adult and the mature adult in that order.
The module records that source beside the names.

`src/gui/visualizer/growth_stage.py` — the source and the floors

```python
STAGE_SOURCE = (
    "FAO Desert Locust Guidelines 1. Biology and behaviour, Symmons and Cressman"
)

HOPPER_FLOOR_PCT = 0.0
FLEDGLING_FLOOR_PCT = 100.0
IMMATURE_FLOOR_PCT = MATURE_GROWTH_PCT
MATURE_FLOOR_PCT = 300.0
```

One function turns the two exchange figures into the percentage. It returns
nothing at all when the basis is absent or not above zero, which is how a bot the
venue has not answered for is kept out of a stage it has not earned.

`src/gui/visualizer/growth_stage.py` — `realised_growth_pct`

```python
    if not math.isfinite(basis) or not math.isfinite(profit) or basis <= 0.0:
        return None
    return profit / basis * PCT_SCALE
```

A second function reads the stats dict the fleet load carries and refuses a bot
whose exchange reading is stale. A card with no reading draws as a Hopper and
prints an em dash where the percentage goes, never a zero.

`src/gui/visualizer/growth_stage.py` — `growth_pct_from_stats`

```python
    if fresh <= 0.0:
        return None
    return realised_growth_pct(stats.get(BASIS_KEY), stats.get(REALISED_KEY))
```

The two figures reach the screen through the bot status snapshot, which now
carries them beside the year-to-date sums.

`src/trading/bot_container.py` — `get_status`, the three added stats

```python
                "realized_pnl_exchange": round(
                    float(getattr(self.stats, "realized_pnl_exchange", 0.0) or 0.0), 4
                ),
                "cost_basis_total_exchange": round(
                    float(getattr(self.stats, "cost_basis_total_exchange", 0.0) or 0.0),
                    4,
                ),
                "exchange_data_fresh_ts": float(
                    getattr(self.stats, "exchange_data_fresh_ts", 0.0) or 0.0
                ),
```

### Every stage colour is a theme token

No card holds a colour of its own. Each theme carries a body tone and a trim tone
for each stage, and the trim is also the colour the growth figure is printed in.
The bot id line reads its colour from the same place.

`src/gui/theme_engine.py` — the stage tokens on `ThemeTokens`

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

Every text colour on a card was measured against every canvas ground. One
hundred and sixty readings were taken, five app themes by four canvas palettes by
eight text roles, and all one hundred and sixty clear the WCAG AA floor of
4.5 to 1. On the Quantum Circuit ground the symbol reads 13.35 to 1, the positive
P/L 14.30 to 1, the negative P/L 5.32 to 1 and the bot id 5.87 to 1. The four
growth figures read 6.89, 17.18, 15.31 and 11.76 to 1.

`tools/design_system.py` — the measure used

```python
def validate_contrast(fg: str, bg: str, large_text: bool = False) -> tuple[bool, float]:
```

### What the card says without a hover

Four readings, in the order they are drawn. The symbol names the market. The P/L
is the realised figure in dollars. The growth figure beneath it is the percentage
that placed the card in its stage. The short bot id at the foot separates two
bots on one market. A one-letter stage badge sits in the top right corner.

`src/gui/visualizer/bot_node.py` — the growth figure and the badge

```python
            p.drawText(
                QRectF(0, h - 31, w, 9),
                Qt.AlignCenter,
                growth_text(growth_pct),
            )
```

The tooltip carries the stage in words and the same percentage, so the colour on
the card is never the only place the stage is stated.

### The animation repaints eight times less often

Every coroutine in this application runs on the window's own thread, so a card
that repaints on every frame of the 33 millisecond timer spends that thread. A
still card now repaints every fourth frame. Measured over 300 frames, both builds
repaint a still card 75 times, which is 7.58 times a second. A card holding a
trade ring or a speck still repaints on every frame until they fade. Across a
fleet of 38 cards that is 288 repaints a second where it was 1,152.

`src/gui/visualizer/bot_node.py` — `animate`

```python
            self._since_repaint += dt
            busy = bool(self._trade_pulses or self._particles)
            if not busy and self._since_repaint < REPAINT_INTERVAL_S:
                return False
            self._since_repaint = 0.0
            self.update()
            return True
```

### A wire hangs as a catenary

A wire is no longer a curve bent through a midpoint. It is the curve a cable
makes when it hangs between two points, which has a published equation. The wire
carries 18 per cent more cable than the straight distance between the two bots,
and the two wires of a bidirectional pair hang at different depths.

`src/gui/main_tabs/wire_canvas_surface.py` — `catenary_parameter`

```python
    wanted_ratio = math.sqrt(length * length - drop * drop) / span
    ceiling_ratio = math.sinh(CATENARY_U_MAX) / CATENARY_U_MAX
    if wanted_ratio >= ceiling_ratio:
        return None
```

Driven on a 200 pixel span, the sampled curve measures 1.17972 times its chord
against the 1.18 asked for, sags 55.03 pixels, and lands exactly on both bots. A
wire between two bots in the same column has no span, and falls back to the
straight line between them.

`src/gui/main_tabs/wire_canvas_surface.py` — `catenary_curve`, the sample loop

```python
    for at in range(count):
        x_at = x_from + span * at / (count - 1)
        points.append([x_at, lift - a * math.cosh((x_at - vertex_x) / a)])
```

### No two flow-rate labels overlap

The percentage badge goes where the curve is flattest, which is the lowest point
of the hanging wire. Where that place is already taken, the badge walks outward
along the curve and then downward in 20 pixel steps until it is clear.

`src/gui/main_tabs/wire_canvas_surface.py` — `place_badge`

```python
    for at in badge_order(points, flattest):
        box = badge_rect(points[at], advance_px)
        if not any(rects_overlap(box, one) for one in placed):
            return box
```

Measured on a grid of 38 bots carrying 152 wires, with the real 33 pixel width of
a printed rate label: 114 pairs of badges sit on each other at the flattest
point, and none does after the walk. Both numbers come from the same run, so the
zero is a result rather than an empty instrument.

One painter each side reads one set of geometry. The Qt sheet imports the curve
and the placement from the same module the React payload is built from, so the
two cannot drift.

`src/gui/visualizer/wire_canvas.py` — what the Qt sheet imports

```python
from ..main_tabs.wire_canvas_surface import (
    arrow_points,
    catenary_curve,
    label_text,
    place_badge,
    point_at,
    pulse_percent,
    slack_for_offset,
)
```

Right-clicking a wire measures against the same curve, so the wire the pointer
finds is the wire on the screen.

### Qt against React

Twenty-two measured values were read off the Qt tab and out of the React payload
and compared: the card size, the grid columns and spacing, the repaint interval,
the theme count, the opacity slider, the absence of a View control, the tooltip,
the four stage names, labels, initials and floors, the tergite counts, the crown
spines, the wing spreads, the body scales, the stage colour table, the bot id
colour and the absent-growth text. Twenty-two of twenty-two matched. The
comparison reported one real difference on its first run, a grid of eight columns
on the Qt side against six on the React side, which is what it exists to catch.

## 2026-09-09 22:12 - #128 - the Swarm tab loses List View

The Swarm tab no longer offers a choice of view. The grid of locust cards is the
whole screen, and the View picker that used to sit between Theme and Wires is
gone from both builds. The table below carries the row for every file the change
touched; the rows in the table above are the state before it.

| Qt file | React module | Uses React | Bridge | Manifest | Registers in Electron | Ships in the build | RENDERS | Scope |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `bot_swarm_list` | removed | - | - | - | - | - | - | deleted |
| `src/gui/bot_visualizer.py` | `bot_visualizer.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/visualizer/bot_node.py` | `bot_node.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/visualizer/wire_canvas.py` | `wire_canvas.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/visualizer/growth_stage.py` | shared, no module of its own | - | - | - | - | yes | yes | in scope |
| `src/gui/react_bot_swarm_tab.py` | host for `bot_visualizer.js` | yes | yes | yes | yes | yes | yes | in scope |
| `src/gui/theme_engine.py` | `design_tokens.js` | - | yes | yes | yes | yes | yes | in scope |

The Qt widget file went. `BotListView` and `LaneWireCanvas` had one caller, the
Swarm tab, and nothing else built either of them. The live bot settings window
draws its own wire table from `QTableWidget`, so it lost nothing.

The List View module is deleted, and these are the three classes it held.

```python
class BotListView(QTableWidget):
class LaneWireCanvas(QWidget):
class BotSwarmLaneAllocator:
```

List View is removed whole. Its Qt surface and its renderer module are deleted
with it. The bridge method, the manifest line and the renderer page's script tag
that reached them are gone. The grid of locust cards is the whole tab
(`src/gui/bot_visualizer.py, in BotVisualizationTab`).

`src/gui/web/bot_swarm_tab.js` — the shell that still names the list globals

```javascript
  var LIST_API = "acervatorSwarmList";
  var LIST_LOADER = "acervatorLoadBotSwarmList";
```

Nothing defines those two globals now. The bot settings shell reads them in
four places and guards every read, so the list region draws nothing and
raises nothing.

`src/gui/react_bot_swarm_tab.py` — `TAB_SCRIPT_ASSETS`, the tail

```python
    "quick_routing.js",
    "bot_visualizer.js",
)
```

One control in `tools/conversion_state.py` named the deleted file. A control
pointed at a file that no longer exists reports `born React` rather than
`paired`, which reads as a pass and proves nothing, so it now names a Qt file
that is still paired.

`tools/conversion_state.py` — `CONTROLS`

```python
CONTROLS = ("bot_visualizer", "theme_engine", "design_tokens")
```

Both builds were opened with the change in place. Qt draws eight main tabs and
React draws ten, the same counts as before, and the Swarm tab in each carries no
View picker, no row list and no lane sheet.

## 2026-09-23 - #239 - Disconnect All clears the key the fleet is stored under

### Every control the tab carries

The tab holds three sub-tabs, six header controls and three routing buttons. A
wire also carries two menus of its own.

| Control | What it does | Behind it |
| ------- | ------------ | --------- |
| Bot Swarm, Simulator Swarm, Paper Swarm | Picks the layer on show | the sub-tab bar |
| Identifier privacy dot | Masks the bot hashes and the symbol labels together | `_toggle_bot_swarm_identifier_mask` |
| Privacy Mode | Turns every mask on, or every mask off | `_on_privacy_mode_btn_clicked` |
| Exchange | Filters the swarm and the routing scope | `_on_exchange_filter_changed` |
| Theme | Picks one of the four palettes | `_on_theme_changed` |
| Wires | Sets the overlay opacity, 0 to 100 % | `_on_wire_opacity_changed` |
| Connect | Wires every ticked source to every ticked destination | `connect_clicked` |
| Disconnect | Removes the wire on every ticked pair | `disconnect_clicked` |
| Disconnect All | Removes every wire in the swarm | `disconnect_all_clicked` |
| Right-click a wire | Offers that wire, and both directions when both are wired | `_show_disconnect_menu` |
| Drag onto empty space | Offers the bot's own wires, one entry each | `_show_disconnect_picker` |

Every one of the three routing buttons refuses out loud rather than doing
nothing. With no bot ticked, Connect and Disconnect both answer **"No SOURCE
bots are checked."**

**The sentence this overtakes**, from the start of this section. It is not edited
and not removed:

> The tab holds three sub-tabs, six header controls and three routing buttons.

**The current reading.** Under the Rate field the Quick Routing column also holds
the Dynamic ReWire group: the time frame number, its unit, the transfer rate, the
methodology dropdown and the On switch. The section on Dynamic ReWire above
describes each one.

### What Disconnect All clears

A wire is stored once, at the top level of the fleet file, under `smart_wires`.
`StateManager.save_state` writes that list from `SmartWireManager.export_wires`,
and `restore_smart_wires_from_state` reads it back at the next launch.

`src/gui/main_tabs/bot_visualizer_surface.py` — the key a wire is stored under

```python
WIRES_KEY = "smart_wires"
SOURCE_KEY = "source_id"
TARGET_KEY = "target_id"
```

`clear_all_routes` empties that list and answers the pairs that were in it. Both
builds call it: the Qt tab through `_clear_all_routes_in_state`, and the React
page through `LiveRoutingTab.clear_all_routes`. Each answered pair becomes one
`wire.removed` on the bus, which `BotManager._on_wire_removed_mgr` turns into an
`unregister_wire` on the topology's owner. The canvas empties as those messages
arrive, and the next launch reads an empty list and paints nothing back.

`src/gui/main_tabs/bot_visualizer_surface.py` — `clear_all_routes`

```python
def clear_all_routes(state: dict) -> list:
    """Empty ``WIRES_KEY`` and report the pairs ``stored_wires`` found.

    Each reported pair is one ``wire.removed`` the caller emits.
    """
```

**The sentence this overtakes.** The page carried no sentence naming the key
Disconnect All cleared. The older wording that describes the routes a wire is
stored as lives on in `apply_routes`, which Connect and Disconnect still use;
only the clear and the paint read `smart_wires`.

### The question, on both screens

The Qt build puts the question in a message box. The React page now draws the
same two sentences itself, from the words the surface already published to it,
and sends the operator's reply back with the press. A press that carries no
reply is refused, because a bulk change nobody confirmed must not go through.

`src/gui/main_tabs/quick_routing_surface.py` — `LiveRoutingTab.ask`

```python
def ask(self, title: Any, body: Any) -> bool:
    """Take the next reply in ``answers``, or no once they run out."""
```

### The React page takes the wires onto its board

The React host subscribes to `wire.created` and `wire.removed` at build, the two
messages every wire reaches a screen as, and retracts both subscriptions when
the tab closes. Before that it held none, so its wire board drew nothing however
many wires the fleet carried.

`src/gui/react_bot_swarm_tab.py` — `BotSwarmReactTab._subscribe_to_wires`

```python
for topic, action in (
    (surface.WIRE_CREATED_TOPIC, "wire_created"),
    (surface.WIRE_REMOVED_TOPIC, "wire_removed"),
):
```

## 2026-09-23 - #239 - every control read on the running program

### What each control does, in both builds

The Qt tab carries **33** controls and the React page carries **21**. Every one was pressed or
read on the running program, against a read-only copy of the saved fleet: 38 bots, 33 wires, 51
ledgers.

| Control | What it does | Qt | React |
| ------- | ------------ | -- | ----- |
| Bot Swarm, Simulator Swarm, Paper Swarm | Picks the layer on show | yes | yes |
| Identifier privacy dot | Masks the bot hashes and the symbol labels together, in the shared register | yes | yes |
| Privacy Mode | Turns every mask in the shared register on, or every one off | yes | yes |
| Exchange | Narrows the swarm and the routing scope to one exchange | yes | yes |
| Theme | Picks one of the four palettes | yes | yes |
| Wires | Sets the overlay opacity, 0 to 100 % | yes | yes |
| Source ticks, Destination ticks | Pick the bots a routing press acts on | yes | yes |
| Rate | The share a new wire carries, 0 to 100 % | yes | yes |
| Connect | Writes one wire per ticked pair into the stored wire list | yes | yes |
| Disconnect | Removes the stored wire on every ticked pair | yes | yes |
| Disconnect All | Empties the stored wire list | yes | yes |
| Drag between two bots | Asks for a share, then stores that wire | yes | yes |
| Right-click a wire | Removes that wire, and offers both directions when both are wired | yes | **absent** |
| Drag onto empty space | Offers the bot's own wires, one entry each | yes | yes |
| + Add Sim Bot, Run All, Stop All | Adds a Simulator bench row, and flips every row's own button | yes | **draws, acts on nothing** |
| + Add Paper Bot, Start All, Stop All | Adds a Paper bench row, and flips every row's own button | yes | **draws, acts on nothing** |
| A bench row's asset, preset and capital | The values that row carries | yes | **absent** |
| A bench row's Run or Start | Flips that row's own button and status | yes | **absent** |
| A bench row's cross | Drops that row | yes | **absent** |

The three routing buttons refuse out loud rather than doing nothing. Read on the running
program: no source answers **"No SOURCE bots are checked."**, no destination answers **"No
DESTINATION bots are checked."**, a rate that is not a number answers **"Rate 'abc' is not a
number. Enter a percentage between 0 and 100."**, a rate of 0 answers **"Rate is 0% — that
would create wires that route nothing."**, and a rate of 140 answers **"Rate 140.0 is outside
0–100%."**

**A `yes` in the React column means the control acts when it is pressed.** It does not mean the
operator can reach it: only the sub-tab bar and the header strip paint on that page today. The
section on how wide the tab has to be carries the measurement.

**The sentence this overtakes**, from the paragraph above. It is not edited and not removed:

> It does not mean the operator can reach it: only the sub-tab bar and the header strip paint on that page today.

**The current reading.** The locust grid and the routing panel paint below the header strip, so the operator reaches every control the React column marks yes. Each one that changes a wire saves it as the Qt tab does: the drag, the disconnect question, the picker, Connect, Disconnect and Disconnect All. Each saved change then goes out as the same two messages the Qt tab sends.

`src/gui/react_bot_swarm_tab.py` — `BotSwarmReactTab.take`

```python
for topic, named in surface.bus_messages(fresh):
    self._routes.emit(topic, **named)
```

**The sentence this overtakes**, from the start of this section. It is not edited
and not removed:

> The Qt tab carries **33** controls and the React page carries **21**.

**The current reading.** The Dynamic ReWire group adds five controls to the Quick
Routing column of each build. Each was driven on the running program in both
builds, and each change reached the one saved group.

| Control | What it does | Qt | React |
| ------- | ------------ | -- | ----- |
| Time frame number | How many units each pass reads back, a whole number from 1 | yes | yes |
| Time frame unit | Hours, Days, Weeks or Months | yes | yes |
| Transfer rate | The share each Dynamic ReWire wire carries | yes | yes |
| Methodology | Highest to lowest profit, or Lowest to highest profit | yes | yes |
| On | Runs a pass at once and once per time frame; off stops the passes | yes | yes |

### The key every connectivity press writes

**The sentence this overtakes**, from the section above:

> The older wording that describes the routes a wire is stored as lives on in `apply_routes`,
> which Connect and Disconnect still use; only the clear and the paint read `smart_wires`.

**The true sentence.** `apply_routes` now writes `WIRES_KEY`, so every connectivity press reads
and writes the one list `stored_wires`, `clear_all_routes` and `hydration_plan` already read.
Connect adds a record, a second Connect on the same pair replaces its share rather than adding
a second record, and Disconnect drops it. Each record Connect writes names the operator as its maker. Read on the running program with 33 wires stored: a
Connect takes the list to **34** and a Disconnect takes it to **32**.

`src/gui/main_tabs/bot_visualizer_surface.py` — `apply_routes`

```python
def apply_routes(state: dict, add: list, remove: list) -> dict:
    """Write each ``add`` pair into ``WIRES_KEY`` and drop each ``remove`` pair.

    ``stored_wires``, ``clear_all_routes`` and ``hydration_plan`` read
    that same list.
    """
```

The Qt tab calls the same function, so the widget and the page store a wire the same way. The
right-click menu and the drag picker both land in `remove_wire`, which now drops the pair from
the store as well as from the canvas, and the drag that makes a wire stores it when the
operator accepts the share.

A direct write is refused when the load it came from carries no fleet, because
`_load_bot_state_dict` answers an empty dict when the read fails. Read on the running program:
a write from an empty load leaves the file byte-identical and logs the refusal; the same call
from a real load moves the file.

### The dot and the Privacy Mode button read one register

`PrivacyMaskRegistry` owns all 19 masks and the Trading tab writes the same one. Both builds now
write it and both read it back.

- The dot flips `bot_swarm.identifiers`, the glyph turns from `●` to `○`, and the routing row
  labels turn from the symbol and short id to `**** [********]`.
- Privacy Mode sets all 19 masks on, or all 19 off, and its own word follows.
- **The dot also rewrites the Privacy Mode button.** Before this unit the button read
  `Privacy Mode: OFF` while one mask was on.

`src/gui/main_tabs/bot_visualizer_surface.py` — `any_mask_on`

```python
def any_mask_on(self) -> bool:
    """Whether ``mask_registry`` holds any mask on.

    Answers ``masked`` or ``any_masked`` with no registry.
    """
```

### What the page does not carry yet

The page draws the six bench layer buttons and no bench row. Each button carries no handler, so
pressing all six leaves the row count at 0. The page has no right-click menu on a wire either:
nothing under `src/gui/web/` binds a context menu. The Simulator bench belongs to #117 and the
Paper bench to #19; a bench row's own Run and Start buttons flip a label and a status and start
no session in either build.

**The issue #117 and issue #19 clause above is overtaken.** It is not edited and
not removed. It read:

> The Simulator bench belongs to #117 and the Paper bench to #19; a bench row's
> own Run and Start buttons flip a label and a status and start no session in
> either build.

Issue #117 closed on 2026-09-19 and issue #19 closed on 2026-09-26, so neither
pointer names open work. One surface declares both benches now, and the React
page names the bench eleven times.

```
src/gui/main_tabs/bot_visualizer_surface.py
    SIM_BENCH_ID_FORMAT      "SIM-{idx:02d}"
    PAPER_BENCH_ID_FORMAT    "PAP-{idx:02d}"
    in sim_summary           the three lines under the Simulator bench rows
    in paper_summary         the same for Paper, with the bench capital
    in bench_id_text         a row's own id
    in bench_toggled         what a row's Run press answers
    in bench_status_style_sheet   the status colour

src/gui/web/bot_visualizer.js   names the bench on 11 lines
```

Whether a bench row starts a session is a product choice, so nothing here
proposes one.

### How wide the Swarm tab has to be

The Qt tab refuses to draw narrower than **1086 px**: the locust grid asks 786 px across its
eight columns and the Quick Routing panel asks 278. Asked for 700 or for 900 the tab is 1086
wide both times, so in a pane under 1086 px the Wires slider and the three routing buttons sit
past the right edge. At 1400 the whole tab draws — 38 locusts, 33 wires with their share
labels, the two tick columns, the Rate box and the three buttons.

The React page fits every width sideways and **none of it downwards**. At 700, 900 and 1400 the
body needs no sideways scroll and every header control and routing button reports its right
edge inside the viewport. Read down the page instead: `tab-body` is 873 px tall and stacks all
three layer panes in the flow — 287 + 293 + 293 — because a pane's own `display: flex` beats
the `hidden` attribute. Inside the 287 px that leaves, `header-row` measures 900 px tall over
children of 17 to 24 px, so `inner-row` starts at y = 931 with a height of 0, `quick-routing`
has a height of 0, a routing button sits at y = 1754, and `wire-canvas` is `display: none`.
The captured page shows the tab bar and the header strip and nothing under them. The locust
grid, the wires and the routing panel are in the document and are not on the screen.

**The sentences this overtakes**, from the paragraph above. They are not edited and not removed:

> The React page fits every width sideways and **none of it downwards**.

> The locust grid, the wires and the routing panel are in the document and are not on the screen.

**The current reading.** Only the tab root takes the height of the window, and a layer pane that is not on show takes no space. Read at 1400 by 900 with a made-up fleet of 38 bots, the header row is 24 pixels tall and the locust grid and the routing panel are each 836 pixels tall. 37 of the 38 source rows and all three routing buttons sit on the screen.

`src/gui/web/bot_swarm_tab.css` — the tab root

```css
.acervator-swarm-tab[data-part="tab"] {
  height: 100vh;
}
```

**The sentence this stands beside**, from the first paragraph of this section. It
is not edited and not removed:

> At 1400 the whole tab draws — 38 locusts, 33 wires with their share labels, the two tick columns, the Rate box and the three buttons.

**The current reading.** Under the Rate box each build also draws the Dynamic
ReWire group. The group does not widen the Quick Routing column, as the section on
Dynamic ReWire above records.

### Where the wire list sits once a password is set

**The sentence this overtakes**, from the section on what Disconnect All clears:

> A wire is stored once, at the top level of the fleet file, under `smart_wires`.

**The true sentence.** That is where the wire list sits on an install carrying no
password. With a password set, `smart_wires` moves inside one sealed field and
the top level carries a plain-text latch in its place.
`src/core/state_manager.py, in _sealed_for_disk` moves `bots`, `bot_count`,
`smart_wires` and `smart_wire_ledgers` into that field on every save, and
`in unseal` puts all four back for a session holding the key. Read on a state
file saved with a password: the top level holds five fields — `fleet_sealed`,
`sealed_fleet`, `saved_at`, `saved_at_human` and `version` — and not one of the
four fleet fields. Read on the same material saved with no password: the same
seven fields the page describes, and no latch.

### What a routing row reads while the fleet is sealed

**The sentence this stands beside**, from the section on the privacy dot. It is
not edited and not removed:

> The dot flips `bot_swarm.identifiers`, the glyph turns from `●` to `○`, and the
> routing row labels turn from the symbol and short id to `**** [********]`.

**The current reading.** A row label is the pair and the short id while the
fleet is open. While the fleet is sealed there is no pair to read, and the row
says so in a word instead of drawing a question mark.
`src/gui/main_tabs/quick_routing_surface.py, in SEALED_SYMBOL` holds that word
and `in LiveRoutingTab.state_symbol` returns it when
`src/core/state_manager.py, in fleet_sealed` answers True.
`in QuickRoutingModel.symbol_for` carries it into the label, and
`src/gui/visualizer/quick_routing.py, in QuickRoutingMatrix._symbol_for` answers
the same word on the Qt panel.

Read on a hand-built fleet of two, once sealed with a password and once saved
without one:

```
the file   privacy dot   symbol_for    the drawn row label
sealed     off           SEALED        SEALED [UNIT-A1]
sealed     on            SEALED        **** [********]
plain      off           AAA/BBB       AAA/BBB [UNIT-A1]
plain      on            AAA/BBB       **** [********]
```

The privacy dot still masks a sealed row, so the sentence above holds unchanged
for what the dot does.

`?` is what the row reads for a bot the stored settings cannot answer for, and
that case is still a question mark.
`src/gui/main_tabs/quick_routing_surface.py, in UNKNOWN_SYMBOL` holds it. A
sealed fleet and a bot with no stored symbol are two different readings and the
row no longer draws them alike.

Both builds draw the word. The label is formatted before the panel is handed
its values, so the React page draws `SEALED [UNIT-A1]` from the same string the
Qt panel draws.

**Owed, one line.** `docs/Acervator-Product-Manual.pdf` needs a rebuild for this
page, `docs/manual/08-tabs/bot-swarm.md`. Another branch holds that binary and
this change does not touch it.

### The grid is the only surface that draws a bot's figures

**The sentences this overtakes**, from the section on the live rows:

> A strip above the locust grid holds one dense row per live bot: the id, the
> pair, the mode, the timeframe, the capital, the state, the price, the profit
> and the trade count. The strip is hidden while the fleet is empty. The same
> fleet load that draws the locusts fills it.

**The true sentences.** No swarm tab draws a one-line bot row. The locust grid
is the only surface that draws a bot's figures and it carries them under the
icon. Driven with a six-bot fleet, Bot Swarm, Simulator Swarm and Paper Swarm
build no row between them.

Each locust draws eight strings. The pair sits above the icon. Under the icon
sit the realised growth figure, the profit and loss, the short id, the run
state, the trade count and the last price. The mode, the candle length and the
budget are not on the card, because the running-bot window already shows them.

The card is 88 by 108 pixels. It grew downward by three lines and the locust
did not move: `BODY_BOX_HEIGHT_PX` pins the body box at the former card height,
so the body centre and the body scale read what they read before.

`src/gui/main_tabs/bot_node_surface.py, in BotNodeModel.paint`

```python
cx, cy = width / 2, BODY_BOX_HEIGHT_PX / 2
scale = min(width, BODY_BOX_HEIGHT_PX) / SCALE_DIVISOR * BODY_SCALE_RATIO[stage]
```

The three new lines are drawn at five point Consolas, each in a rectangle the
full width of the card and ten pixels tall. The widest string each field can
produce, measured with the machine's own Consolas loaded:

| line | longest string | width |
| ---- | -------------- | ----- |
| pair | thirteen characters | 65 px |
| profit and loss | sign, seven digits, four decimals | 80 px |
| run state | `COOLDOWN` | 32 px |
| trade count | four digits, a slash, four digits, the counting mark and the word | 76 px |
| last price | eight decimals, or seven digits | 52 px |

Every one fits the 88-pixel card. The Qt card and the React card take the same
sizes from `bot_node_surface`, so the two builds draw the same eight strings in
the same places.

## CITED AS ABSENT

The path below is named on this page only to record which renderer page the
dollar registry used before its removal. It does not open on disk.

- `src/gui/web/capital_registry.js` — the renderer page the dollar registry fed.
  Commit `d72f69cf` removed the registry, its Qt table, its view model and this
  page together. The renderer manifest names 68 modules and every one has a file
  on disk.

Back to [the subsystem index](README.md).
