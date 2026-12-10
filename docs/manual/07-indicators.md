# Indicator Voting Panel

This panel shows the readings for each of the 12 as well the collated indices and confidence score.

TF Lock - To be re-evaluated.

The control is removed. `indicator_panel.py` builds no `_tf_lock_combo`, and
`indicator_panel_surface.py` publishes no `tf_lock` block, so nothing puts a
timeframe on `indicator.tf_lock_changed` any more. `main_window.py` still
subscribes to that topic; with no publisher, `_lock_timeframe` keeps whatever
the coordinator sets for itself.

`src/gui/indicator_panel.py` — the header, after the removal

```python
self._header = HeaderParts(ivp.HEADER, ivp.HEADER_ACCESSIBLE_NAME, self)
selector_part: QHBoxLayout = self._header.part("selector")
self._bot_selector = WrappedComboBox(
    ivp.SELECTOR_ACCESSIBLE_NAME,
    ivp.HEADER_TEXT_FONT_PX,
    self,
    text_alignment=ivp.SELECTOR_TEXT_ALIGNMENT,
)
```

The bot selector and its privacy dot close the header on the right. The pair
symbol and the vote tally that stood there are gone: `_symbol_label` and
`_summary_label` are not built, and the payload carries no `symbol_text` or
`summary_text`.

A drop-down of eleven entries: None, then Lock below each of ten timeframes from
5m to 1w. It opens on the fifth entry, Lock below 1h. Choosing one writes a
status line beside the box and puts the timeframe on the event bus.

The drop-down above is removed, so no such event reaches the main window, and
nothing sets a lock name on the coordinator. Each bot reads the lock from its
coordinator itself (`src/trading/scrumming_bot.py, in ScrummingBot._refresh_phantom_lock`). The tooltip on the box says the
lock feeds directly into active Scrumming Bots. Issue #155 carries this.

**The issue #155 clause above is overtaken.** It is not edited and not removed.
It read:

> The tooltip on the box says the lock feeds directly into active Scrumming
> Bots. Issue #155 carries this.

Issue #155 closed on 2026-10-22, so the pointer names no open work. The reading
above it still holds: the write reaches no reader. The name the window sets on
the coordinator and the name the Phantom Bots pages read are two different
names, and only the second is declared on the bot.

```
src/trading/scrumming_bot.py, in ScrummingBot._refresh_phantom_lock
    writes   bot._phantom_lock_timeframe
    readers  the three Phantom Bots pages below

src/trading/scrumming_bot.py        declares _phantom_lock_timeframe on the bot
src/gui/main_tabs/phantom_bots_tab_surface.py   LOCK_TIMEFRAME_ATTRIBUTE names that one
src/gui/live_settings/phantom_bots_tab.py       reads it off the bot
src/gui/paper/paper_phantom_bots_tab.py         reads it off the bot
src/gui/simulator/sim_phantom_bots_tab.py       reads it off the bot
```

Which of the two names the drop-down should set is a product choice, so nothing
here proposes one.

The handler below is gone from `src/gui/main_window.py`, and the bot reads the lock from its coordinator (`src/trading/scrumming_bot.py, in ScrummingBot._refresh_phantom_lock`).

```python
for bot in self._bot_manager._bots.values():
    if isinstance(bot, ScrummingBot) and hasattr(bot, "_coordinator"):
        bot._coordinator._lock_timeframe = tf
```

**The two clauses above are overtaken.** Neither is edited and neither is
removed. They read:

> The reading above it still holds: the write reaches no reader. The name the
> window sets on the coordinator and the name the Phantom Bots pages read are
> two different names, and only the second is declared on the bot.

> Which of the two names the drop-down should set is a product choice, so
> nothing here proposes one.

The choice is settled, and it is an implementation one. The name the three
Phantom Bots pages already read is the one that survives. The handler sets that
name on the bot and keeps setting the older name on the coordinator, so a reader
of the older spelling still finds its value.

The later handler below is gone from `src/gui/main_window.py` too, and the same bot method reads the lock (`src/trading/scrumming_bot.py, in ScrummingBot._refresh_phantom_lock`).

```python
for bot in self._bot_manager._bots.values():
    if not isinstance(bot, ScrummingBot):
        continue
    setattr(bot, LOCK_TIMEFRAME_ATTRIBUTE, tf)
    if hasattr(bot, "_coordinator"):
        bot._coordinator._lock_timeframe = tf
```

Driven on a hand-built record, with two different settings in one run, both
names hold the chosen timeframe and the lock row on the page carries it.

| lock set to | what the pages read | the page's SCRUM lock state row |
| ----------- | ------------------- | ------------------------------- |
| nothing yet | empty | LOCKED — SCRUM suppressed by  TF phantom |
| 4h | 4h | LOCKED — SCRUM suppressed by 4h TF phantom |
| 1d | 1d | LOCKED — SCRUM suppressed by 1d TF phantom |

The first row is what the page drew for every setting before this change: a gap
where the timeframe belongs.

Live, Paper and the Simulator read the one name, so all three draw the timeframe
once a value arrives. Only the Live window subscribes to the topic, and nothing
publishes it, so no press reaches any of the three today. Parity across the
three surfaces is not closed while the control is absent.

**Three clauses above are overtaken.** None is edited and none is removed. They
read:

> `main_window.py` still subscribes to that topic; with no publisher,
> `_lock_timeframe` keeps whatever the coordinator sets for itself.

> The handler sets that name on the bot and keeps setting the older name on the
> coordinator, so a reader of the older spelling still finds its value.

> Only the Live window subscribes to the topic, and nothing publishes it, so no
> press reaches any of the three today.

**The current reading.** The operator has ruled that the control is not coming
back to this panel and that the setting stays with the Phantom Bots page. The
handler and its subscription are therefore removed, and so is its write onto the
coordinator. The window subscribes to nothing on that topic, and the register in
`main_window_surface.py` no longer names either the topic or the handler.

The bot now reads the lock from the coordinator instead. One method on the bot
writes both names every tick, from the coordinator's own active lock list, and
clears both where the operator has phantom bots switched off.

**Which ticks reach it, measured.** The call sits on the main gate path, so it
runs on every tick that reaches the scrum flag and on no tick that returns
above it. A hand-built bot driven through the real tick ran eight full passes
and reached the call on none of them, because its position value equals its
target balance, which leaves no delta and returns at the interval guard. Twelve
returns sit above the call. Calling the method directly on the same bot moved
the flag to locked and the timeframe to the lock's own, so the zero is a fact
about the path that tick took and not about the reading.

`src/trading/scrumming_bot.py` — `ScrummingBot._refresh_phantom_lock`

```python
if not self._phantoms_enabled:
    self._phantom_locked = False
    self._phantom_lock_timeframe = ""
    return
timeframe = str(coordinator.active_lock_timeframe() or "")
self._phantom_locked = bool(timeframe)
self._phantom_lock_timeframe = timeframe
```

The timeframe comes from the lock itself, so the page names the timeframe that
suppressed the scrum rather than leaving the gap the first table row shows.

`src/trading/phantom_balance.py` — `TimeframeCoordinator.active_lock_timeframe`

```python
held = [str(one.get("source_tf") or "") for one in self.get_active_locks()]
if not held:
    return ""
return max(held, key=tf_rank)
```

**Driven.** A bot was built by hand with a stand-in venue that refuses every
order, and a lock was placed on its coordinator for a timeframe above the
parent. Four arms ran in one pass, and a second pair ran on a ripe row.

```
a lock on the coordinator, read at the bot and at the page

phantoms off, lock active      flag False   page UNLOCKED — SCRUM allowed
phantoms on, lock active       flag True    page LOCKED — suppressed by 1d
phantoms on, lock expired      flag False   page UNLOCKED — SCRUM allowed
phantoms on, no lock           flag False   page UNLOCKED — SCRUM allowed
```

The locking arm and the non-locking arm answer differently at the bot, at the
scrum flag and on the page, so the reading can see the lock. Before this change
all four arms answered alike, with the coordinator reporting the same active
lock.

Swept across the band from -0.3 to 1.3 in steps of 0.0005, which is 3,201 rows,
with phantom bots on and a lock held: the scrum flag changes on 1,601 rows and
the midline refusal appears on 801 more, between 0.5 and 0.9. The final scrum
decision changes on none of the 3,201 rows.

```
3,201 rows, phantoms on, a held lock against an expired one

scrum flag differs                      1,601
midline refusal differs                    801
final scrum decision differs                 0
fold decision differs, as a control          0
```

**Why no trade changes.** On a ripe row the ripe-harvest override removes the
midline refusal, and a row below the upper detect threshold is already refused
by band proximity. Driven on a ripe row at 0.95 with the lock held, the scrum
flag reads false, the blocked list is empty and the scrum fires. Whether the
band should hold a ripe scrum is the open decision on issue #1359.

With phantom bots switched off, every one of the 3,201 rows is identical before
and after the change, compared row by row on the scrum flag, the midline
refusal, the final scrum decision and the fold decision.

Live, Paper and the Simulator draw from one page model, and all three were
driven with the same locked bot. All three answer the identical sentence, and
all three answer the unlocked sentence when the lock expires, so parity across
the three is closed on that row. A Paper or Simulator page fed a stored record
rather than a running bot draws the unlocked sentence, because a saved record
carries the phantom settings and never a lock.

Nothing creates a lock on the coordinator yet, so the flag reads clear on every
running bot today. What should create one changes which trades fire and is the
operator's decision.

**The operator's ruling, 2026-10-27.** Asked what should create a phantom lock,
he answered:

> This is a strange question. A phantom bot is simply a higher timeframe read
> that is piped through a parallel trading gate logic chain. It is intended to
> improve rather than restrict ripe scrums or folds so it must work on both
> sides. It should be thought of as an optional guardian angel that may optimize
> trades.

On precedence he answered that where the phantom does hold, it holds ahead of
the ripe-harvest override.

**Three readings above are overtaken.** None is edited and none is removed. They
read:

> | 1d | 1d | LOCKED — SCRUM suppressed by 1d TF phantom |

> fold decision differs, as a control          0

> Nothing creates a lock on the coordinator yet, so the flag reads clear on
> every running bot today. What should create one changes which trades fire and
> is the operator's decision.

**The phantom read reaches both sides.** The fold flag now carries the same lock
term the scrum flag carries, written by the same method on the bot, taken from
the same active lock list, and read by the same gate on the other chain. The
term is optional per bot through the tick box the operator already has: with
phantom bots switched off, that method clears the flag and neither side reads
anything.

`src/trading/scrumming_bot.py` — `ScrummingBot.tick`, both flags

```python
self._refresh_phantom_lock()
if self.config.bb_midline_gate:
    scrum_ok = (bb_pos > 0.50) and not self._phantom_locked
    fold_ok_midline = (bb_pos < 0.50) and not self._phantom_locked
else:
    scrum_ok = not self._phantom_locked
    fold_ok_midline = not self._phantom_locked
```

**Driven through the real tick.** A bot was built by hand with a stand-in venue
that refuses every order, one tranche queued and a position above target, so the
tick reached both gate chains rather than returning above them. Four arms ran,
each of them twice: once with the fold's own technical-analysis tick box on, and
once with it cleared, which is a box the operator sets.

```
band position 0.11, the fold gate's own verdict, the TA box cleared

phantoms off, lock held        fold gate passes      fold fires
phantoms on,  lock held        fold gate refuses     fold held
phantoms on,  lock expired     fold gate passes      fold fires
phantoms on,  no lock          fold gate passes      fold fires
```

**Swept, before against after.** Each arm ran over 801 window levels from 0.800
to 1.200 in steps of 0.0005. That moved the real band position from -0.558 to
1.559 and put 398 of the 801 rows below the midline. Every row was compared on
eleven recorded verdicts. A second sweep of 2,001 rows at a step of 0.000001
covered the midline crossing on its own, reading band positions from 0.4737 to
0.5181, and the fold refusal appeared on exactly the 1,185 rows below 0.50 and
on none of the 816 at or above it.

```
801 rows an arm, eleven verdicts a row, two trees

phantoms off, lock held          every verdict identical
phantoms on,  no lock            every verdict identical
phantoms on,  lock expired       every verdict identical
phantoms on,  lock held          fold flag differs on            398
                                 fold gate refusal differs on    398
                                 fold decision differs on        362
                                 every scrum reading differs on    0
```

The 398 rows are the rows below the midline, where the band used to pass the
fold on its own. The 362 are the rows where no other gate was holding the fold,
so the lock is what changed the trade.

**The control on that reading.** Measured on the same rows after the change, a
held lock against no lock differs on 801 lock readings, 403 scrum flag readings,
398 fold flag readings and 362 fold decisions, so the comparison can report a
difference. The scrum side and three neighbouring fold gates were read in every
arm the same way and all of them are identical before and after. No venue socket
was attempted in either run, and the counter reached one on a single refused
attempt.

**Which surfaces it reaches.** Live reads the lock on both sides. Paper and the
Simulator compose both flags from the band alone and read no lock, before this
change and after it, so neither moved. The Simulator's replay of a Live record
does recover the lock, and it now applies it to both sides, so a replayed record
answers what Live answered.

`src/simulator/validation.py` — `rerun_context`, the replay's two flags

```python
if bot.bb_midline_gate:
    scrum_ok = (bb_pos > BB_MIDLINE) and not locked
    fold_ok_midline = (bb_pos < BB_MIDLINE) and not locked
else:
    scrum_ok = not locked
    fold_ok_midline = not locked
```

**Still the operator's.** What should create a lock on the coordinator. Nothing
creates one today, so the flag reads clear on every running bot. The naming has
not moved either: the flag, the page row quoted above and the log line all still
describe restriction rather than the guardian his ruling names.

Bot - Drop down menu for selecting which bot’s TA signals are displayed.

The list refills every tick and carries one entry per running bot, opening on a
placeholder until one is chosen. Choosing a bot is what makes the twelve
columns below read anything at all. Each entry is the bot's pair alone, and a
pair's later bots read the pair with #2, #3 and on, in the order the list holds
them. Each entry sits centred in its field, in the closed selector and in the
open list.

`src/gui/indicator_panel.py` — the selector

```python
self._bot_selector = WrappedComboBox(
    ivp.SELECTOR_ACCESSIBLE_NAME,
    ivp.HEADER_TEXT_FONT_PX,
    self,
    text_alignment=ivp.SELECTOR_TEXT_ALIGNMENT,
)
self._bot_selector.addItem(ivp.SELECTOR_PLACEHOLDER_TEXT, "")
self._bot_selector.currentIndexChanged.connect(self._on_bot_selected)
```

`src/gui/main_tabs/indicator_panel_surface.py` — each entry's words

```python
symbol = str(status.get("symbol") or DEFAULT_SYMBOL_TEXT)
rank = ranks.get(symbol, 0) + 1
label = symbol if rank == 1 else SELECTOR_REPEAT_FORMAT.format(symbol=symbol, rank=rank)
```

TF - Timeframe for the selected bot.

One row per timeframe, each row a separate verdict from the same twelve
voters. The rows are the bot's own timeframes and any phantom timeframes it
runs.

In development.

BB - Bollinger Bands - https://en.wikipedia.org/wiki/Bollinger_Bands

In Acervator, Bollinger Bands are used as the thresholds or boundaries at which trades are allowed to fire. Multiple market structure pieces are intertwined with our readings of the bands such as Landing Strip Detection (Heikin-Aishii Candle Consolidation Pattern) and Minimum Opposing Trade Distance. From a tactical standpoint, these represent the area or zone through which an investment position is passing.

The cell prints a direction arrow and a confidence percentage. Direction comes
from the band position alone: under 0.15 or under 0.35 votes bullish, over 0.85
or over 0.65 votes bearish, and anything between the two middle figures votes
neutral. [Bollinger Bands](#bollinger-bands) carries the formula.

`src/trading/indicators/bollinger.py` — the vote

```python
if bb_pos < 0.15:
    direction = SignalDirection.BULLISH
    confidence = max(0.0, min(1.0, (0.15 - bb_pos) / 0.15 * 0.8 + 0.3))
elif bb_pos > 0.85:
    direction = SignalDirection.BEARISH
    confidence = max(0.0, min(1.0, (bb_pos - 0.85) / 0.15 * 0.8 + 0.3))
elif bb_pos < 0.35:
    direction = SignalDirection.BULLISH
    confidence = 0.2
elif bb_pos > 0.65:
    direction = SignalDirection.BEARISH
    confidence = 0.2
```

VTX - Vortex Indicator - https://en.wikipedia.org/wiki/Vortex_indicator

In my experience (which is entirely subjective), this particular indicator is unusually strong at flagging early trend reversals. For Acervator, we are generally looking for signal saturation or near-saturation in either polarity which, under optimum conditions, will align with Bollinger Band thresholds being hit.

The cell prints an arrow and a percentage. The crossover of the two lines
decides the vote, and then Acervator adds one reading of its own: the direction
is overwritten to bullish whenever the downward line reaches 1.30, whatever the
crossover said. [Vortex Indicator](#vortex-indicator) carries the formula.

`src/trading/indicators/vortex.py` — the ceiling that overwrites the vote

```python
VX_CEILING_PCT = 130.0
```

MACD - Moving Average Convergence Divergence - https://en.wikipedia.org/wiki/MACD

This is one of the oscillators used and, with it, we are looking for “top of the hill” formations in either polarity and these, under optimum conditions, will align with Bollinger Band thresholds being hit. Keep in mind that I do not approach any of these indicators from a mathematical standpoint as I am a purely visual trader without a quant or certified technical analysis background.

The cell prints an arrow and a percentage. A signal-line crossover decides the
vote first. Failing that, a histogram growing away from zero votes with its
own sign, and a histogram merely on one side of zero votes the same way with
less conviction. [MACD](#macd) carries the formula.

`src/trading/indicators/macd.py` — the crossover, tested first

```python
if prev_macd <= prev_signal and curr_macd > curr_signal:
    direction = SignalDirection.BULLISH
```

MACD - Interpretation refinement.  See attached picture.  When its bars first transition colors, this means the market has reversed momentum even if its not at the BB thresholds or with MOTD+BBex satisfied.  As such, considering / weighing this properly in conjunction with our BB proximity logic will improve this indicator function in the context of our reversal detection suite.

**The order of the vote in the paragraph above that opens "The cell prints an
arrow and a percentage" is overtaken on the bar where the histogram changes
colour.** It is not edited and not removed.

Now: on the first bar of a new histogram colour, the cell reads a momentum
reversal, inside the zone and outside it. A rising bar votes bullish and a
falling bar votes bearish. The percentage is the larger of two figures: the
MACD's own reading that way, and how near price stands to the band on that side
(`src/trading/vote_boost.py, in colour_turn_signals`).

SRsi - Stochastic RSI - https://en.wikipedia.org/wiki/Stochastic_oscillator

Our second oscillator and, like the vortex indicator, we are looking at initial maximizing or prolonged periods of saturation of the signal at either polarity and this will, under optimum conditions, align with other indicators to trigger a trade.

The cell prints an arrow and a percentage. The vote needs a crossover of the
two smoothed lines, and how deep in the range that crossover happens sets the
confidence: a bullish cross under 30 scores 0.8, under 50 scores 0.5, and
higher still scores less. [Stochastic RSI](#stochastic-rsi) carries the
formula.

`src/trading/indicators/stochastic_rsi.py` — the bullish crossover

```python
if prev_k <= prev_d and k > d:
    crossover = "bullish"
    if k < 30:
        direction = SignalDirection.BULLISH
        confidence = 0.8
```

Ichi - Ichimoku Cloud - https://en.wikipedia.org/wiki/Ichimoku_Kink%C5%8D_Hy%C5%8D

This particular indicator is one of the few ‘predicative’ indicators. In Acervator, we are focused on its additional ability to strengthen market reversal zone detection which is where we prefer to shave off or fold in funds.

The cell prints an arrow and a percentage. Several cloud readings add into one
score, and only a score past 0.08 either way casts a vote. The score doubles as
the confidence. [Ichimoku Cloud](#ichimoku-cloud) carries the formula.

`src/trading/indicators/ichimoku.py` — the vote

```python
if score > 0.08:
    direction = SignalDirection.BULLISH
    confidence = max(0.0, min(1.0, score))
elif score < -0.08:
    direction = SignalDirection.BEARISH
    confidence = max(0.0, min(1.0, abs(score)))
else:
    direction = SignalDirection.NEUTRAL
    confidence = 0.0
```

Net - Primary TF panel index collated from all 12 indicators.

The cell prints a signed figure to two decimals, green above zero and red
below. It is the weighted bullish total less the weighted bearish total, and an
abstaining voter adds nothing to either side.
[Net, Comp and Conf](#net-comp-and-conf) carries the arithmetic.

`src/gui/indicator_panel.py` — the Net cell

```python
net = tf_data.get("net_score", 0)
item = QTableWidgetItem(f"{net:+.2f}")
```

Comp - Composite TF panel index provided by the highest TF Phantom Bot that is active. Phantom bots are still in active development so any related features are not yet working.

The cell prints an em dash when no composite figure is present, which is what a
fleet with no active phantom shows.
[Net, Comp and Conf](#net-comp-and-conf) carries the arithmetic.

In development.

Conf - Confidence reading for the panel.

This is the ‘breadth’ of agreement between all 12 indicators.

The cell draws a ten-block bar and the percentage beside it. The bar fills one
block per tenth. Green from 0.6, amber from 0.3, grey below that.

`src/gui/indicator_panel.py` — the Conf cell

```python
conf = tf_data.get("confidence", 0)
conf_bar = "█" * int(conf * 10) + "░" * (10 - int(conf * 10))
item = QTableWidgetItem(f"{conf_bar} {conf:.0%}")
```

**The words "The bar fills one block per tenth. Green from 0.6, amber from 0.3, grey below that." above are overtaken.** They are not edited and not removed.

**The words "The cell draws a ten-block bar and the percentage beside it." above are overtaken.** They are not edited and not removed.

Now: the cell draws two lines. The first line is a painted bar across the whole cell, and the second line prints the percentage. The bar fills the percent the figure prints, to the nearest pixel, so a confidence of 0.13 fills 13% of the cell. The bar and the figure take the Conf pillar's colour: the gradient at the confidence, signed by the panel's direction. A row with no vote draws its figure and no bar (`src/gui/main_tabs/indicator_panel_surface.py, in conf_cell`).

```python
percent = round(_clamped(read) * PERCENT_SCALE)
color = conf_reading(tf_data).color
return {
    "text": CONF_FORMAT.format(percent=percent),
    "text_color": color,
    "tooltip": HEADER_TOOLTIPS["Conf"],
    "bar": conf_bar(percent, color, conf_voted(tf_data)),
}
```

In the Qt build, the table's cell painter draws the bar on the cell's first line and the figure on its second (`src/gui/widgets/conf_cell_bar.py, in paint_conf_cell`). Each page draws the same bar as a track with a fill at the printed percent, in `confBar`.

```python
filled = gradient.fill_px(bar["share"], line.width())
painter.fillRect(line.left(), top, filled, tall, QColor(str(bar["color"])))
```

The Market Inspector's grid prints the ten-block bar before its figure (`src/gui/main_tabs/indicator_panel_surface.py, in conf_block_cell`).

```python
cell["text"] = CONF_BLOCK_FORMAT.format(
    bar=confidence_bar(_clamped(read)), figure=cell["text"]
)
```

Sling - CM (Chris Moody) Slingshot -

https://www.tradingview.com/script/GE7tSQK1-CM-Sling-Shot-System/

Another excellent indicator for reversal detection and here it adds to our laser precision detection of such zones and structures.

The cell prints an arrow and a percentage. A squeeze breaking either way votes
first, and a band snapback votes when no squeeze is breaking.
[Slingshot](#slingshot) carries the formula and the attribution, which is
shared between three authors rather than one.

`src/trading/indicators/slingshot.py` — the squeeze, tested first

```python
if squeeze_bull:
    direction = SignalDirection.BULLISH
    confidence = squeeze_conf
    active_type = "squeeze_bull"
```

ADX - https://en.wikipedia.org/wiki/Average_directional_movement_index

This is a trend strength indicator but, as with the other indicators, we are using it to detect reversal by way of signal decreasing.

The cell prints the raw ADX value, 0 to 100, not a percentage. Below 20 the
cell reads Rng and the figure, with no arrow. The vote itself is decided by
which directional line is on top, at any ADX, so a ranging market still casts a
directional vote even though the cell shows no arrow.
[ADX and DMI](#adx-and-dmi) carries the formula.

`src/trading/indicators/adx.py` — the vote

```python
if bull_dominant and strong_trend:
    direction = SignalDirection.BULLISH
    confidence = max(0.0, min(1.0, (adx - 35) / 30 + 0.5))
elif bear_dominant and strong_trend:
    direction = SignalDirection.BEARISH
    confidence = max(0.0, min(1.0, (adx - 35) / 30 + 0.5))
elif bull_dominant:
    direction = SignalDirection.BULLISH
    confidence = max(0.0, min(0.5, adx / 70))
elif bear_dominant:
    direction = SignalDirection.BEARISH
    confidence = max(0.0, min(0.5, adx / 70))
else:
    direction = SignalDirection.NEUTRAL
    confidence = 0.0
```

STrd - https://www.tradingview.com/support/solutions/43000634738-supertrend/

Supertrend is based upon Average True Range and, unsurprisingly further assists in detecting reversals.

The cell prints an arrow and a percentage. The vote is simply which side of the
sticky band the price closed on, so this voter is never neutral once it reads
at all. A band that has fallen to zero makes it abstain instead.
[Supertrend](#supertrend) carries the formula.

`src/trading/indicators/supertrend.py` — the vote

```python
direction = SignalDirection.BULLISH if curr_bull else SignalDirection.BEARISH
```

ZSc - Z Score - https://www.tradingview.com/script/KSMvIkvh-Z-Score-Predictive-Zones-AlgoPoint/

Our current indicator is the basic or classic Z Score indicator but this will be upgraded. But, as before, we are after more data to confirm reversals.

The cell prints a signed z-value to one decimal, not a percentage, and issue
#316 made that value the smoothed one. Past the level the indicator remembers
the vote is strong and contrarian: high votes bearish, low votes bullish. Until
a turn is remembered that level is two deviations either way. Between 1.5 and 2
it votes the same way at a fixed 0.25 confidence, and inside 1.5 it casts no
vote.
[Z-Score](#z-score) carries the formula.

`src/trading/indicators/zscore.py` — the thresholds

```python
extreme_high = z > 3.0
strong_high = z > 2.0
mild_high = z > 1.5
extreme_low = z < -3.0
strong_low = z < -2.0
mild_low = z < -1.5
```

The cell now prints a smoothed z, and the vote compares it against levels the
market itself set. The indicator remembers where the z-score last turned
around, averages those turning points, and uses each average as the level that
decides a vote. Until it has remembered a turn, the fixed level of two
deviations decides, exactly as before. Each average is also projected back into
a price, which is the upper and lower zone the ATA-SMP sentence names
(`src/trading/ata_spm.py, in READINGS`).

`src/trading/indicators/zscore.py` — the level that decides, and its price

```python
target_z_high = self.reversal_threshold if peak_z is None else peak_z
target_z_low = -self.reversal_threshold if trough_z is None else trough_z

resistance_price = sma + target_z_high * std
support_price = sma + target_z_low * std
```

KER -

Kaufman Efficiency Ratio. It measures how much of the distance the price
travelled became progress in one direction. A reading near 1.0 is a straight
move and a reading near 0.0 is noise. A low ratio marks the market Acervator
prefers. The Efficiency Ratio Regime gate refuses a SCRUM at 0.70 and above,
and refuses one again at 0.05 and below.

RSI -

Relative Strength Index. It reports the share of recent movement that ran
upward, on a 0 to 100 scale. Above 70 votes bearish, below 30 votes bullish,
and between the two it casts no vote. It runs the same published Wilder
recursion as the Stochastic RSI above, computed separately inside its own
module. Its weight is 0.8, the lightest in the panel, which it shares with
Volume.

## The twelve voters

Reference. The operator's own reading of each column opens this part. What
follows is the code behind those columns.

**Functional.** One weight map names the twelve indicators that vote, and one
method builds exactly those twelve from it. The engine builds the list once and
runs it in order on every tick. "Candles needed" in the table below is the tape
length each indicator wants before it will read anything. Give it less and it
abstains outright rather than guessing.

`src/trading/ta_engine.py` — `VotingEngine._create_indicators`

```python
def _create_indicators(self) -> list:
    """Instantiate all indicator instances with configured weights."""
    return [
        BollingerBands(weight=self.weights.get("bollinger_bands", 1.0)),
        VortexIndicator(weight=self.weights.get("vortex", 0.9)),
        MACD(weight=self.weights.get("macd", 1.2)),
        StochasticRSI(weight=self.weights.get("stochastic_rsi", 1.0)),
        IchimokuCloud(weight=self.weights.get("ichimoku", 1.1)),
        VolumeAnalysis(weight=self.weights.get("volume", 0.8)),
        SlingshotIndicator(weight=self.weights.get("slingshot", 1.0)),
        ADXIndicator(weight=self.weights.get("adx", 1.0)),
        KaufmanERIndicator(weight=self.weights.get("kaufman_er", 1.0)),
        SupertrendIndicator(weight=self.weights.get("supertrend", 1.0)),
        ZScoreIndicator(weight=self.weights.get("zscore", 0.9)),
        RSIIndicator(weight=self.weights.get("rsi", 0.8)),
    ]
```

**Design intention.** The weights rank the voters by how much they are trusted.
MACD is heaviest at 1.2 and Ichimoku next at 1.1. RSI and Volume are lightest
at 0.8, RSI because it overlaps the Stochastic RSI and Volume because it is
meant to confirm rather than lead. Hand the engine a different map and the
panel retunes without an indicator being touched.

`src/trading/ta_engine.py` — `VotingEngine.__init__`

```python
self.weights = weights or DEFAULT_WEIGHTS.copy()
self._indicators = self._create_indicators()
```

| Panel column | Voter | Weight | Module under `src/trading/indicators/` | Candles needed |
| ------------ | ----- | ------ | -------------------------------------- | --------------- |
| BB | `bollinger_bands` | 1.0 | `bollinger.py` | 20 |
| VTX | `vortex` | 0.9 | `vortex.py` | 15 |
| MACD | `macd` | 1.2 | `macd.py` | 35 |
| SRsi | `stochastic_rsi` | 1.0 | `stochastic_rsi.py` | 36 |
| Ichi | `ichimoku` | 1.1 | `ichimoku.py` | 79 |
| Vol | `volume` | 0.8 | `volume.py` | 25 |
| Sling | `slingshot` | 1.0 | `slingshot.py` | 52 |
| ADX | `adx` | 1.0 | `adx.py` | 30 |
| STrd | `supertrend` | 1.0 | `supertrend.py` | 12 |
| ZSc | `zscore` | 0.9 | `zscore.py` | 51 |
| KER | `kaufman_er` | 1.0 | `kaufman_er.py` | 12 |
| RSI | `rsi` | 0.8 | `rsi.py` | 15 |

**Functional.** Count the files in the indicator folder and you get 23, not 12.
Eleven of them cast no vote. Two carry the shared maths and the signal
vocabulary. Three are measurements other code reads. Six are structural
detectors that feed the bot's own pattern reads rather than the panel. Twelve
is the count of voters, and twelve is the right count.

```
shared        helpers.py, types.py
measurements  atr.py, bb_proximity.py, heikin_ashi.py
detectors     fvg.py, landing_strip.py, m_top.py, w_bottom.py,
              spring.py, macd_taper.py
```

**Design intention.** One module holds one indicator, and a module that casts
no vote still lives here so the voters can read it.

### The per-module rule sentences, overtaken

True today: no check in the tree holds the rule. The repository tracks one
Python module under `tests/`, its own conftest, so the per-module check and its
two assertions are gone.

The package layout carries the rule instead. Each indicator is one module, and
`src/trading/ta_engine.py` imports each indicator class or detector function by
name from its own module.

Two imports cross between the indicator modules, and both reach a module in the
measurements row above rather than a voter. `bb_proximity.py` and
`landing_strip.py` each read the Heikin-Ashi measurement. Beside those, every
module reads the shared helpers and types. No voter imports another voter.

## Indicator formulae

Each block below carries the published formula for reference, then the code
that computes it, then what the code does today and what the reading is meant
to give the platform. The operator's own reading of each indicator opens this
part and is not repeated here.

Every indicator computes its own maths from candles alone.

True today: no voter borrows another voter's arithmetic, and no check in the
tree holds the rule. [The twelve voters](#the-twelve-voters) above names the
module layout that holds it instead.

Where the code departs from the published formula, the code is the defect.
[Departures](#departures-from-the-published-maths) lists the ones found.

### Shared terms

Every formula below uses these. All five live in
`src/trading/indicators/helpers.py`.

```
SMA(v, n)     mean of the last n values                          _sma_tail
sigma(v, n)   population deviation of the last n values          _stdev_tail
EMA(v, n)     seed = SMA(v, n) at index n-1, then                _ema
              EMA_t = (v_t - EMA_prev) * k + EMA_prev
              k = 2 / (n + 1)
              no value exists before the seed
TR_t          max(H_t - L_t, |H_t - C_prev|, |L_t - C_prev|)     _true_range
              the first bar's TR is H - L
Wilder(v, n)  seed = mean of the first n, then                   (per module)
              W_t = (W_prev * (n - 1) + v_t) / n
```

**Functional.** True Range gives one bar per candle. The first bar is simply
high minus low, because the other two ways of measuring it need a previous
close and the first bar has none. Each indicator then takes the slice its own
formula covers. ATR and Supertrend take the whole series. ADX and Vortex drop
the first bar, because directional movement needs a bar before it. The moving
average helper answers nothing at all below its seed, rather than zero, so
reading it too early fails loudly instead of returning a plausible wrong
number.

`src/trading/indicators/helpers.py` — `_true_range`

```python
tr = [candles[0].high - candles[0].low]
for i in range(1, len(candles)):
    c = candles[i]
    prev_close = candles[i - 1].close
    tr.append(
        max(c.high - c.low, abs(c.high - prev_close), abs(c.low - prev_close))
    )
return tr
```

**Design intention.** One definition per shared term, held in one place, so
five indicators cannot quietly drift apart on the same arithmetic. Slingshot is
the one deliberate exception. It computes its own true range, and its first bar
agrees with this one.

`src/trading/indicators/slingshot.py` — the exception, written out

```python
# Carter's Keltner leg needs True Range; `tr_all` computes it
# without `ATRIndicator`.
tr_all = [candles[0].high - candles[0].low]
```

### Bollinger Bands

Published formula, for reference:

```
Middle    = SMA(close, 20)
Upper     = Middle + 2.0 * sigma(close, 20)
Lower     = Middle - 2.0 * sigma(close, 20)
%B        = (close - Lower) / (Upper - Lower)
BandWidth = (Upper - Lower) / Middle
```

**Functional.** The vote is a reading of where the last close sits between the
two bands. Zero is the lower band, one is the upper, and the panel and the
gates both call that number the band position. A second method returns all
three bands for every candle so a chart can draw them, and answers nothing for
the first nineteen. Give it fewer than twenty closes, or a window with no range
at all, and it abstains.

`src/trading/indicators/bollinger.py` — `BollingerBands.compute`

```python
sma = _sma_tail(closes, self.period, tail=self.period)
std = _stdev_tail(closes, self.period, tail=self.period)

mid = sma[-1]
upper = mid + self.std_dev * std[-1]
lower = mid - self.std_dev * std[-1]
price = closes[-1]
# BandWidth = (Upper - Lower) / Middle. `candles_from_raw` admits
# only positive closes, so `mid` cannot be zero.
band_width = (upper - lower) / mid
```

**Design intention.** The bands are the boundary a trade fires at. That is the
operator's own reading, and the band position is the one number that carries it
into the engine. Four gates read it directly and both overrides arm on it, so
this reading has more reach into a trade decision than any other voter.

`src/trading/gate_chain.py` — two of the four, in the scrum chain

```python
MidlineGate(side="scrum"),
TargetFiresGate(),
BBProximityGate(side="scrum"),
```

`src/trading/gate_chain.py` — and the other two, in the fold chain

```python
MidlineGate(side="fold"),
SmartCeilingGate(),
BBProximityGate(side="fold"),
```

### Vortex Indicator

Published formula, for reference:

```
VM+_t = |H_t - L_(t-1)|
VM-_t = |L_t - H_(t-1)|
VI+   = sum(VM+, 14) / sum(TR, 14)
VI-   = sum(VM-, 14) / sum(TR, 14)
```

**Functional.** Three totals are taken over each fourteen-bar window: upward
movement, downward movement, and true range. A window whose true range totals
zero, which is what a halted market gives, is skipped rather than divided by.
The two movement totals are then divided by the true-range total, so both lines
are dimensionless and 1.0 is dead parity. The vote reads the crossover of the
two lines.

`src/trading/indicators/vortex.py` — `VortexIndicator.window_sums`

```python
for i in range(1, n_c):
    vm_plus.append(abs(candles[i].high - candles[i - 1].low))
    vm_minus.append(abs(candles[i].low - candles[i - 1].high))
```

`src/trading/indicators/vortex.py` — `VortexIndicator.lines`

```python
plus_series[i] = sum_vp / sum_tr_window
minus_series[i] = sum_vm / sum_tr_window
```

**Design intention.** The operator uses the Vortex to catch a reversal early,
and watches for the signal to saturate at one polarity or the other. The vote
follows the two published lines, and nothing overwrites it once the crossover
has decided. A saturated upward line caps the vote's confidence at 0.45 and
leaves the direction alone. The saturated downward line is published in the
reading's own detail, where nothing reads it, so Acervator adds no reading of
its own on top of the published lines here, and
[Departures](#departures-from-the-published-maths) no longer carries one.

`src/trading/indicators/vortex.py` — `VortexIndicator.compute`, the one cap the
vote carries

```python
if vip_at_ceiling:
    confidence = max(0.0, min(confidence, 0.45))
```

**The sentence above that says nothing reads the saturated downward line is
overtaken.** It is not edited and not removed.

Now: the vote and the two published lines do not change. Inside the BB
Tolerance zone, the zone timing reads the line of the move at its ceiling as
the turn: the downward line at the lower band, the upward line at the upper
band (`src/trading/indicators/vortex.py, in reversal_reading`).

### MACD

Published formula, for reference:

```
MACD Line = EMA(close, 12) - EMA(close, 26)
Signal    = EMA(MACD Line, 9)
Histogram = MACD Line - Signal
```

**Functional.** One method builds all three series and the vote reads the last
two bars of them. What you are looking at is the gap between a fast and a slow
average of the price, and how quickly that gap is changing. The signal line is
an average of the MACD line rather than of the candles, so its first real value
does not arrive until 33 bars into the tape. A series with a hole in the middle
raises rather than being handed on.

`src/trading/indicators/macd.py` — `MACD._lines`

```python
ema_fast = _ema(closes, self.fast)
ema_slow = _ema(closes, self.slow)
macd_line: _Line = [
    None if (f is None or s is None) else f - s
    for f, s in zip(ema_fast, ema_slow)
]
```

`src/trading/indicators/macd.py` — the signal line and the histogram

```python
signal_line: _Line = [None] * first
signal_line.extend(_ema(real, self.signal_period))
histogram: _Line = [
    None if (m is None or g is None) else m - g
    for m, g in zip(macd_line, signal_line)
]
```

**Design intention.** The operator watches for a top-of-the-hill shape in
either polarity, timed against a Bollinger band threshold. The histogram is the
series that shape reads from, and the vote reads the last two of its bars, so a
turn is caught on the bar it happens rather than a bar later.

`src/trading/indicators/macd.py` — the two bars the vote reads

```python
macd_line, signal_line, histogram = self._lines(closes)

curr_hist = histogram[-1]
prev_hist = histogram[-2]
curr_macd = macd_line[-1]
```

The confidence divides the histogram by a share of the last close, so the
same crossover scores the same on a four-figure asset and on one worth a few
millionths of a dollar.

Now: the vote publishes the bar before the last beside the last. Inside the BB
Tolerance zone, the zone timing reads a histogram that turns back toward zero
as the turn: rising below zero at the lower band, falling above zero at the
upper band (`src/trading/indicators/macd.py, in reversal_reading`).

**The words "the vote reads the last two bars of them" and "the vote reads the
last two of its bars" in the MACD passage above are overtaken.** They are not
edited and not removed.

Now: the MACD also reads the bar before the last two, and names the colour of
the last bar and of the bar before it. A colour is rising or falling, above or
below zero. A bar at zero counts as above zero, and a bar equal to the bar
before it counts as falling (`src/trading/indicators/macd.py, in histogram_colour`).
Where the two colours differ, the last bar is a momentum reversal: bullish when
it rises and bearish when it falls. A bar that keeps its colour reports none
(`src/trading/indicators/macd.py, in colour_turn`).

`src/trading/indicators/macd.py` — `colour_turn`

```python
if colour not in COLOURS or prev not in COLOURS or colour == prev:
    return None
if colour in RISING_COLOURS:
    return SignalDirection.BULLISH
return SignalDirection.BEARISH
```

Now: on that bar the vote counts the MACD the reversal's way, inside the zone
and outside it. Its confidence is the larger of two figures: the MACD's own
confidence that way, and how near price stands to the band on the reversal's
side. That nearness is the band position, 1.0 at or past the band and 0.0 at
the far band (`src/trading/vote_boost.py, in turn_proximity`). The three MACD
lines do not change. The Minimum Opposing Trade Distance and every other safety
hold still hold the trade.

`src/trading/vote_boost.py` — `colour_turn_signals`

```python
own = signal.confidence if signal.direction == way else 0.0
if not math.isfinite(own):
    own = 0.0
weighed = max(own, turn_proximity(band, way))
read.append(replace(signal, direction=way, confidence=weighed))
```

### Stochastic RSI

Published formula, for reference:

```
StochRSI = (RSI - min(RSI, 14)) / (max(RSI, 14) - min(RSI, 14))
%K       = SMA(StochRSI * 100, 3)
%D       = SMA(%K, 3)
```

**Functional.** The module runs Wilder's recursion over the closes to build its
own RSI series, then places each RSI value inside its own fourteen-value range.
The vote reads the crossover of the two smoothed lines. The result saturates at
0 and at 100 far more often than plain RSI does, and that saturation is what
the panel is watching for. A window whose RSI never moved is caught before the
division, and the vote abstains on it rather than dividing by that spread.

`src/trading/indicators/stochastic_rsi.py` — `StochasticRSI.rsi_values`

```python
avg_gain = (avg_gain * (self.rsi_period - 1) + gains[i]) / self.rsi_period
avg_loss = (avg_loss * (self.rsi_period - 1) + losses[i]) / self.rsi_period
```

`src/trading/indicators/stochastic_rsi.py` — `StochasticRSI.stoch_ratios`

```python
window = rsi_values[i - self.stoch_period + 1 : i + 1]
low = min(window)
ratios.append((rsi_values[i] - low) / (max(window) - low))
```

**Design intention.** This is the operator's second oscillator, and he looks
for a long run at one polarity to line up with the other voters. Rescaling RSI
against its own recent range is what makes those runs stand out at all. A
window that never moved is reported as flat rather than hidden, so the caller
can tell a real zero from a market that stood still.

`src/trading/indicators/stochastic_rsi.py` — what the caller is handed

```python
return start, ratios, flat
```

Now: inside the BB Tolerance zone, the zone timing reads %K saturated at that
band as the turn, whatever the crossover says: under 15 at the lower band,
over 85 at the upper band. The vote reads the same two lines when no crossover
decides it (`src/trading/indicators/stochastic_rsi.py, in reversal_reading`).

### Ichimoku Cloud

Published formula, for reference:

```
Tenkan   = (highest high 9  + lowest low 9)  / 2
Kijun    = (highest high 26 + lowest low 26) / 2
Senkou A = (Tenkan + Kijun) / 2        plotted 26 bars forward
Senkou B = (highest high 52 + lowest low 52) / 2   plotted 26 forward
Chikou   = close                       plotted 26 bars back
```

**Functional.** Every line here is a midpoint: the highest high and the lowest
low of a window, averaged. A window that has not closed yet answers nothing
rather than zero. Five values come back for each candle. Two of them draw the
cloud twenty-six bars ahead of the last candle, and that is the only
forward-looking reading anywhere in the panel. The lines are returned at their
own bar, so the twenty-six bar shift belongs to whatever draws them.

`src/trading/indicators/ichimoku.py` — `IchimokuCloud.lines`

```python
tenkan = self._span_mid(candles, i, self.tenkan)
kijun = self._span_mid(candles, i, self.kijun)
senkou_b = self._span_mid(candles, i, self.senkou_b)
senkou_a = (
    (tenkan + kijun) / 2.0
    if (tenkan is not None and kijun is not None)
    else None
)
out.append((tenkan, kijun, senkou_a, senkou_b, candles[i].close))
```

**Design intention.** The operator calls this one of the few predictive
indicators and uses it to sharpen reversal-zone detection. The forward cloud is
the half of the indicator that does that work. A window that has not closed
answers nothing rather than zero, so an unfinished cloud can never be mistaken
for a flat one.

`src/trading/indicators/ichimoku.py` — `IchimokuCloud._span_mid`

```python
if end < period - 1:
    return None
return self._mid(candles, end - period + 1, period)
```

The cloud thickness divides by the price bare. Every candle reaching this
point has already been refused unless its price is above zero, so the division
needs no guard of its own.

### Volume

Published formulae, for reference:

```
OBV_t  = OBV_prev + V_t   if C_t > C_(t-1)
         OBV_prev - V_t   if C_t < C_(t-1)
         OBV_prev         otherwise
TP_t   = (H_t + L_t + C_t) / 3
MF_t   = TP_t * V_t
MFI    = 100 - 100 / (1 + sum(MF where TP rose, 14)
                          / sum(MF where TP fell, 14))
CLV_t  = ((C_t - L_t) - (H_t - C_t)) / (H_t - L_t)
CMF    = sum(CLV * V, 20) / sum(V, 20)
A/D_t  = A/D_prev + CLV_t * V_t
```

**Functional.** The Volume column is the one voter the operator does not
describe in his list above, so this is its only description in the manual.
Three published measures are computed separately and scored together. The vote
answers one question: does the volume traded agree with the direction the price
moved. A price low that On-Balance Volume refuses to match is the divergence
this module scores highest. Where neither money-flow bucket was ever credited,
the Money Flow Index answers 50 rather than 100, so a market that never moved
does not read as maximum overbought.

Now: a candle the venue sent with no volume keeps its prices for every price
reading, and this module reads only the candles after it. On-Balance Volume and
A/D are running totals whose starting level is arbitrary, so they start again
after that candle. The Money Flow Index, Chaikin Money Flow and the volume ratio
need every volume in their windows, so the module abstains until enough candles
follow it.

`src/trading/indicators/volume.py, in VolumeAnalysis.compute`

```python
candles = reported_volume_run(candles)
```

`src/trading/indicators/volume.py` — `VolumeAnalysis._obv`

```python
obv = [0.0]
for i in range(1, len(candles)):
    if candles[i].close > candles[i - 1].close:
        obv.append(obv[-1] + candles[i].volume)
    elif candles[i].close < candles[i - 1].close:
        obv.append(obv[-1] - candles[i].volume)
    else:
        obv.append(obv[-1])
```

`src/trading/indicators/volume.py` — `VolumeAnalysis._mfi`

```python
if pos_mf <= 0.0 and neg_mf <= 0.0:
    return 50.0
if neg_mf <= 0.0:
    return 100.0
return 100.0 - 100.0 / (1.0 + pos_mf / neg_mf)
```

**Design intention.** Volume confirms or contradicts the other eleven. It does
not lead them. Its weight is 0.8, the lightest in the panel alongside RSI, and
that number is the intention written down.

`src/trading/ta_engine.py` — the weight that says so

```python
"volume": 0.8,
```

Both tests in the block above compare a money flow against zero. Money flow is
a price times a volume and carries no fixed scale, so only an exact zero can
stand as the test.

### Slingshot

Published formula, for reference:

```
UpperBB = SMA(close, 20) + 2.0 * sigma(close, 20)
LowerBB = SMA(close, 20) - 2.0 * sigma(close, 20)
UpperKC = SMA(close, 20) + 1.5 * SMA(TR, 20)
LowerKC = SMA(close, 20) - 1.5 * SMA(TR, 20)
sqzOn   = (LowerBB > LowerKC) and (UpperBB < UpperKC)
delta_t = C_t - (donchian_mid_20 + SMA(close, 20)) / 2
val     = linreg(delta, 20, 0)
```

**Functional.** The squeeze is on while the Bollinger band sits entirely inside
the Keltner Channel. When it opens again, a fitted momentum line gives the sign
of the release, and that sign is the vote. The module computes its own true
range rather than calling the shared helper, and its first bar agrees with the
shared one anyway.

`src/trading/indicators/slingshot.py` — `SlingshotIndicator.compute`

```python
rangema = trma_v[i] if trma_v[i] is not None else 0.0
up_kc = mid + rangema * self.kc_mult
lo_kc = mid - rangema * self.kc_mult
sqz_on = (lo > lo_kc) and (up < up_kc)
seg = [
    deltas[k] for k in range(max(delta_lo, i - self.bb_period + 1), i + 1)
]
val = self._linreg_endpoint(seg)
```

**Design intention.** The operator wants a precise reading of a reversal zone,
and he names Chris Moody's Slingshot system as the source. The code does not
implement that system. What is in the module is John Carter's TTM Squeeze, with
Bollinger's own rules 6 and 8 for the snapback. Moody's method is an EMA trend
and pullback with no band, no channel and no squeeze at all. The module says so
itself, in its own docstring. The column keeps the name he gave it, and the
name and the code are two different indicators.

`src/trading/indicators/slingshot.py` — the module stating it

```python
# LazyBear's KC shares the BB basis; rangema is the SMA of
# True Range over the same period.
```

In development. Which of the two indicators the column should hold is the
operator's decision, not a coding one, so nothing is proposed here.

### ADX and DMI

Published formula, for reference:

```
up_t   = H_t - H_(t-1)
down_t = L_(t-1) - L_t
+DM_t  = up_t   if up_t > down_t and up_t > 0     else 0
-DM_t  = down_t if down_t > up_t and down_t > 0   else 0
+DI    = 100 * Wilder(+DM, 14) / Wilder(TR, 14)
-DI    = 100 * Wilder(-DM, 14) / Wilder(TR, 14)
DX     = 100 * |+DI - -DI| / (+DI + -DI)
ADX    = Wilder(DX, 14)
```

**Functional.** One smoothing recursion carries every line in this indicator.
The reading tells you how committed a move is, and says nothing about which way
it points. Below 20 the market is ranging. Above 35 it is trending hard. The
indicator abstains when its smoothed true range is not above zero, so a market
that moved at all still gets a vote however little the asset costs.

`src/trading/indicators/adx.py` — `ADXIndicator._wilder_smooth`

```python
if len(values) < period:
    return [0.0] * len(values)
result = [0.0] * (period - 1)
result.append(sum(values[:period]) / period)
for v in values[period:]:
    result.append((result[-1] * (period - 1) + v) / period)
return result
```

**Design intention.** The operator reads ADX for trend strength, and he watches
it fall rather than rise, because a falling reading marks a trend running out
of road. The engine carries the other half of that: a strong trend holds a
scrum back rather than letting it fire into a move that is still running.

`src/trading/gate_chain.py` — `ADXTrendSuppressionGate.evaluate`

```python
if ctx.adx < self.adx_threshold:
    return GateResult(passed=True)
```

Now: the vote publishes whether ADX fell on the last bar. Inside the BB
Tolerance zone, the zone timing reads a falling ADX with the DI of the move on
top as the turn: -DI at the lower band, +DI at the upper band
(`src/trading/indicators/adx.py, in reversal_reading`).

Issue #414 owned the abstain threshold, the correction landed, and the issue is
closed.

### Supertrend

Published formula, for reference:

```
ATR     = Wilder(TR, 10)
hl2_t   = (H_t + L_t) / 2
rawUp   = hl2 + 3.0 * ATR
rawLow  = hl2 - 3.0 * ATR
Upper_t = rawUp  if rawUp < Upper_prev  or C_(t-1) > Upper_prev  else Upper_prev
Lower_t = rawLow if rawLow > Lower_prev or C_(t-1) < Lower_prev  else Lower_prev
bullish while C_t >= Lower_t; turns bullish again when C_t > Upper_t
```

**Functional.** A band here is sticky. It moves toward the price and refuses to
move away from it, unless the price closed past it last bar. What comes out is
a line that trails under the price in an uptrend and over it in a downtrend,
and the bar where price crosses that line is the flip.

`src/trading/indicators/supertrend.py` — `SupertrendIndicator.compute`

```python
final_ub = (
    raw_ub
    if raw_ub < prev_ub or candles[i - 1].close > prev_ub
    else prev_ub
)
final_lb = (
    raw_lb
    if raw_lb > prev_lb or candles[i - 1].close < prev_lb
    else prev_lb
)
```

**Design intention.** Supertrend rests on Average True Range and helps the
operator spot a reversal. The flip is the event that does that work, and the
line either side of it is context. The bullish test and the bearish test differ
on purpose, so a trend has to be broken outright before the line turns.

`src/trading/indicators/supertrend.py` — the asymmetric flip test

```python
prev_bull = st[-1]
if prev_bull:
    curr_bull = candles[i].close >= final_lb
else:
    curr_bull = candles[i].close > final_ub
```

The band this indicator measures distance from is derived rather than read off
the tape, and it can genuinely reach zero once the average true range passes
the midpoint over the multiplier. The indicator abstains outright on that bar
instead of dividing by it.

`src/trading/indicators/supertrend.py` — the abstention

```python
if st_line <= 0.0:
    return Signal(
        "supertrend",
        timeframe,
        SignalDirection.NEUTRAL,
        0.0,
        self.weight,
        abstained=True,
    )
```

### Z-Score

Published formula, for reference:

```
mean  = SMA(close, 50)
sigma = population deviation of the same 50 closes
Z     = (close - mean) / sigma
```

**Functional.** The reading is how many standard deviations the price sits from
its own fifty-bar mean, and the vote reads the extremes of that. Fifty bars is
longer than the twenty the Bollinger Bands use, so a stretch those bands have
already absorbed still shows up here. A window with almost no spread at all
abstains rather than dividing by it.

Now: the smoothing weights each score by its candle's volume. Where a candle in
that window came from the venue with no volume, the reading takes the score
before smoothing, the same answer the module gives a window with no volume.

`src/trading/indicators/zscore.py, in _vwma`

```python
if size is None:
    return None
```

`src/trading/indicators/zscore.py` — `ZScoreIndicator.compute`

```python
closes = [c.close for c in candles[-self.period :]]
sma = sum(closes) / self.period
variance = sum((c - sma) ** 2 for c in closes) / self.period
std = variance**0.5
```

**Design intention.** The operator calls this the classic Z-Score, asked for the
upgrade issue #316 landed, and uses it to confirm a reversal. The longer window
is why it earns a column of its own beside the Bollinger Bands.

One formula, written once, for both bars. The current bar and the previous bar
each divide by their own deviation bare, and a guard above each refuses a
deviation under the same threshold before the division runs.

`src/trading/indicators/zscore.py` — both divisions

```python
z = (candles[-1].close - sma) / std
```

```python
z_prev = (candles[-2].close - s2) / std2
```

**Published method.** The source the operator named publishes two formulae. The
first is the classic score above. The second turns a score back into a price,
so a level the market has reversed at can be drawn as a zone that widens and
narrows with the deviation.

```
Projected Price = Mean + (Target Z * Standard Deviation)
```

The same page names the noise reduction: the raw score is smoothed by a volume
weighted average before anything reads it. Turning points are then found in
that smoothed series, kept only when they reach a minimum score, and the last
few of each side are averaged into the two levels the vote uses.

Both bars now read one window through one expression, so the two spellings that
disagreed cannot come back. A window whose prices never moved returns nothing
at all, which is how the reading abstains rather than shifting.

`src/trading/indicators/zscore.py` — one window, one expression, every reader

```python
def _window_zscore(closes: list, close: float) -> Optional[tuple]:
    if _window_has_no_range(closes):
        return None
    count = len(closes)
    mean = sum(closes) / count
    deviation = (sum((c - mean) ** 2 for c in closes) / count) ** 0.5
    return mean, deviation, (close - mean) / deviation
```

**What the page does not publish.** It names four settings and gives a default
value for none of them. Three take a number this file already used or the page
itself quotes, and one is chosen here and marked as such.

| Setting | Value | Where the value comes from |
| --- | --- | --- |
| Z-Score Length | 50 | the period this file already used |
| Reversal Threshold | 2.0 | the strong level this file already used, and the level the page quotes as the classic one |
| Pivot bars | 1 | a turn against the bar each side; the page gives noise reduction to the smoothing instead |
| Lookback Depth | 5 | chosen here, because the page publishes no value and this file had none |

### Kaufman Efficiency Ratio

Published formula, for reference:

```
ER = |C_t - C_(t-10)| / sum(|C_i - C_(i-1)|, 10)
```

**Functional.** Net displacement divided by the distance travelled to get
there. 1.0 is a straight line, 0.0 is pure noise, and both halves read the same
eleven closes. A window where the price never moved travels exactly zero
distance, and the indicator abstains on that rather than reporting a regime it
never measured.

`src/trading/indicators/kaufman_er.py` — `KaufmanERIndicator.compute`

```python
closes = [c.close for c in candles[-(self.period + 1) :]]
net_change = abs(closes[-1] - closes[0])
price_travel = sum(
    abs(closes[i] - closes[i - 1]) for i in range(1, len(closes))
)
```

**Design intention.** A low ratio marks the market Acervator prefers, in the
operator's own words above. The engine acts on that at both ends: a scrum is
refused when the market is running too straight to mean-revert, and refused
again when it is too noisy to hold an edge.

The division that produces the ratio is bare. A guard four lines above returns
early when the distance travelled is not above zero, so the denominator is
already proved positive by the time the division runs.

`src/trading/indicators/kaufman_er.py` — the division

```python
er = net_change / price_travel
```

### RSI

Published formula, for reference:

```
gain_t  = max(C_t - C_(t-1), 0)
loss_t  = max(C_(t-1) - C_t, 0)
AvgGain = Wilder(gain, 14)
AvgLoss = Wilder(loss, 14)
RS      = AvgGain / AvgLoss
RSI     = 100 - 100 / (1 + RS)

AvgLoss = 0 and AvgGain > 0   ->  RSI 100
AvgLoss = 0 and AvgGain = 0   ->  no reading, the indicator abstains
```

**Functional.** The reading is the share of recent movement that ran upward, on
a 0 to 100 scale. Above 70 votes bearish, below 30 votes bullish, and anything
between casts no vote. A bar with neither a gain nor a loss abstains outright.

`src/trading/indicators/rsi.py` — `RSIIndicator.compute`

```python
if rsi > 70:
    direction = SignalDirection.BEARISH
elif rsi < 30:
    direction = SignalDirection.BULLISH
else:
    direction = SignalDirection.NEUTRAL
```

**Design intention.** RSI is the plainest voter in the panel, and it overlaps
the Stochastic RSI on purpose. Its weight is 0.8, which stops the same evidence
being counted twice at full strength.

One number is read one way here. The vote tests it, the overbought and oversold
flags in the same dictionary test it, and nothing cuts it before either of them,
so an RSI of 70.003 sets overbought and votes bearish on the same bar.

`src/trading/indicators/rsi.py` — the one index the dictionary carries

```python
return {
    "rsi": rsi,
    "rs_indeterminate": rs_indeterminate,
    "overbought": rsi > 70,
    "oversold": rsi < 30,
```

Rounding belongs to display, not to a comparison, and it is done where a figure
is drawn. Issue #414 carried this and is closed.

## Departures from the published maths

**Functional.** No departure from the published maths remains. Every
voter now reads the same on an asset worth four figures and on one worth a few
millionths of a dollar, because no division and no threshold in the twelve
carries an absolute constant against a quantity measured in the asset's own
price units. Where a denominator can genuinely reach zero the indicator
abstains on that bar rather than adding a constant to it.

- The Vortex direction follows the upward line against the downward one, and
  nothing overwrites it after the crossover has decided. The two lines
  themselves match Botes and Siepman exactly, and no reading of Acervator's own
  is laid on top of them.
- The RSI vote and the overbought and oversold flags beside it read one number.
  The index is not cut before any of them tests it, so the label and the vote
  cannot disagree about the same bar.

Supertrend is the one place an abstention stands in for a division. Its lower
band is derived from the average true range rather than read off the tape, so
it can reach zero on a real market, and the indicator refuses to vote on that
bar.

**Design intention.** An indicator has to read the same on every asset, because
one threshold serves the whole fleet.

### The four scale-invariance files, overtaken

OVERTAKEN, quoted whole:

> "Four test files hold that property for the twelve, one shape at a time, by
> running the same tape at several price scales and comparing the readings."

```
test_bollinger_and_slingshot_are_scale_invariant
test_vortex_and_landing_strip_are_scale_invariant
test_macd_and_kaufman_er_are_scale_invariant
test_the_last_eight_indicators_are_scale_invariant
```

True today: no check in the tree holds the property. None of the four files is
there, and the repository tracks one Python module under `tests/`, its own
conftest. The runs recorded in the entries further down this page hold the
property instead, each naming the scales it drove and the readings it compared.
The bounds the readings must stay inside are in `src/trading/ta_invariants.py`.

Issue #414 owned the two readings above and is closed. Each one now reports the
published maths with nothing added, so neither needs a replacement chosen for
it. The entries dated below record what each repair changed and what it was
measured on.

`src/trading/indicators/vortex.py` — `VortexIndicator.compute`, the crossover the
direction follows

```python
bullish_cross = prev_sep <= 0 and separation > 0
bearish_cross = prev_sep >= 0 and separation < 0
```

## 2026-09-08 15:12 - #414 - the ratio the gate reads

The published Efficiency Ratio is Kaufman's, unchanged here: the distance
between the first and last close of the window, divided by the distance the
price travelled to cover it. The [Kaufman entry](#kaufman-efficiency-ratio)
above states it and the code computes it.

```
ER = |C_t - C_(t-10)| / sum(|C_i - C_(i-1)|, 10)
```

The indicator gave three other parts of the platform that ratio rounded to four
decimal places. One of them is the Efficiency Ratio Regime gate, which refuses
a scrum at 0.05 and below and at 0.70 and above, so the gate compared a
shortened number against its two thresholds. The indicator now publishes the
ratio it computed.

`src/trading/indicators/kaufman_er.py` — what the reading carries

```python
details={
    "er": er,
    "er_prev": er_prev,
```

Three parts of the platform read that number and each builds the same gate
input from it: the live bot's tick, the Simulator's back test, and the ATA gate
scan. Nothing on any screen changes, because the panel cell, the hover text and
the ATA-SMP sentence each cut the number to two, three and four decimals of
their own.

`src/trading/scrumming_bot.py` — the gate input, one of the three

```python
efficiency_ratio=_extract_signal_detail(summary, "kaufman_er", "er", 0.0),
```

Measured over 71 recorded Coinbase tapes, run at a price of three millionths
of a dollar and again at a four-figure price. The run drove 37,380 readings
through the real voting engine and the real scrum chain. The gate changed its
mind on five of them, in both directions: three where the rounding had pulled a
ratio just above 0.05 down onto the threshold, and two where it had pulled a
ratio near zero onto the sentinel that tells the gate no reading arrived.

```
A22 2025, bar 264, both price scales
    before   gate reads 0.05                  scrum blocked
    after    gate reads 0.05001050640890935   scrum allowed

A22 2025, bar 263, both price scales
    before   gate reads 0.2257                scrum allowed
    after    gate reads 0.2256565656565654    scrum allowed

A14 2025, bar 233, both price scales
    before   gate reads 0.0                   scrum allowed
    after    gate reads 2.983774235682565e-05 scrum blocked
```

The same run read the other eleven voters back over one tape at 88 bars of each
price scale, and every reading is identical, which is what a repair to one
indicator has to look like.


## 2026-09-08 15:54 - #414 - when ADX first has something to say

Wilder's ADX needs two runs of bars before it exists. The first is fourteen
bars of true range and directional movement, which seed the smoothing. The
second is fourteen DX values, which the ADX is the average of. Twenty-eight
bars, and not one more. The [ADX and DMI entry](#adx-and-dmi) above states the
formula and the code computes it.

```
+DI    = 100 * Wilder(+DM, 14) / Wilder(TR, 14)
-DI    = 100 * Wilder(-DM, 14) / Wilder(TR, 14)
DX     = 100 * |+DI - -DI| / (+DI + -DI)
ADX    = Wilder(DX, 14)          first value at bar 28
```

The indicator refused to vote until thirty bars had arrived. The extra two came
from the first upload and never had a reason. On those two bars the market had
moved, the ADX existed, and the panel counted eleven voters instead of twelve.

`src/trading/indicators/adx.py` — when the indicator speaks

```python
n = len(candles)
# period bars seed the smoothed TR, and period DX values seed the ADX.
if n < self.period * 2:
```

The bar the ADX first exists on has no earlier ADX to compare against. The
module read a zero from the padding the smoothing writes ahead of its first
real value, so the rising flag on that bar was decided against a number that
was never a reading. The readings now start where the padding ends.

`src/trading/indicators/adx.py` — the previous reading

```python
adx_values = s_dx[self.period - 1 :]
adx = adx_values[-1] if adx_values else 0.0
p_adx = adx_values[-2] if len(adx_values) >= 2 else adx
```

The indicator also gave every reader its ADX cut to two decimal places, and the
directional lines with it. The ADX Trend Suppression gate is one of those
readers and compares the number against 30.0. The indicator now publishes what
it computed.

`src/trading/indicators/adx.py` — what the reading carries

```python
details={
    "adx": adx,
    "di_plus": di_plus,
    "di_minus": di_minus,
```

Eight parts of the platform read those three numbers. Three build the same gate
input: the live bot's tick, the Simulator's back test and the ATA gate scan.
Five display it and each cuts it themselves, so the panel cell still prints a
whole number and the ATA-SMP sentence still prints two decimals.

| reader | what it shows |
| --- | --- |
| `scrumming_bot.py` gate input | the full reading, `23.968874676972366` |
| `back_test.py` gate input | the full reading |
| `ata_gate_scan.py` gate input | the full reading |
| `ata_spm.py` sentence | `trend strength ADX 23.97`, unchanged |
| `indicator_panel.py` cell | `24`, unchanged |
| `indicator_panel_surface.py` cell | `24`, unchanged |
| `indicator_panel_surface.py` hover | `23.969`, was `23.970` |
| `snapshots.py` bot log line | `(adx 23.9689)`, was `(adx 23.97)` |

The bot log printed whatever the indicator published, so it now cuts a decimal
reading to four places of its own.

`src/trading/scrumming/snapshots.py` — the bot log cell

```python
reading = cell.get("detail")
if reading is not None:
    shown = f"{reading:.4f}" if isinstance(reading, float) else reading
```

Measured over 71 recorded Coinbase tapes, run at a price of three millionths of
a dollar and again at a four-figure price. The run drove 42,140 readings
through the real voting engine and the real scrum chain, from a window of
twenty-six bars upward.

```
abstentions   before 280 per price scale    after 140 per price scale
readings that moved
    the two recovered bars           280
    the published decimal places  41,580
scrum verdict changed
    the two recovered bars           136
    the published decimal places       0
```

Every abstention that remains is a window under twenty-eight bars, where
Wilder's ADX does not exist. Every one that ended is a window of twenty-eight
or twenty-nine bars, where it did.

```
A34 2021, window 27 bars, both price scales
    before   abstained     13 DX values, one short of the fourteen
    after    abstained     the same reason

A34 2021, window 28 bars, both price scales
    before   abstained     the guard asked for 30 bars
    after    ADX 21.847870255087297  bullish at 0.3121

A34 2023, window 28 bars, both price scales
    before   gate reads 0.0                 scrum allowed
    after    gate reads 74.20924187088121   scrum blocked
```

The last row is what the repair changes about a live reading. A bot that has
just started, or one whose exchange returned a short window, spent two bars
firing scrums into a trend the ADX could already measure. The panel felt it
too: on the A34 2021 bar the twelfth voter arriving moved the net score from
0.7437 to 1.0558 and the consensus confidence from 0.1352 to 0.1624, and across
the sweep the consensus direction itself changed on 58 readings.

The reading carries no price scale. Every number above is the same at three
millionths of a dollar and at a four-figure price, to the last few bits.

The same run read the other eleven voters back over one tape at 88 bars of each
price scale, and every reading is identical.

## 2026-09-08 16:22 - #414 - the MACD reading at a millionth of a dollar

Appel's three numbers are unchanged and the [MACD entry](#macd) above states
them. This repair touches what the indicator hands its readers, not how the
lines are built.

```
MACD Line = EMA(close, 12) - EMA(close, 26)
Signal    = EMA(MACD Line, 9)
Histogram = MACD Line - Signal
```

All three are prices. The indicator published them cut to six decimal places,
which is a fixed step of one millionth of a dollar. A market worth three
millionths of a dollar has a whole MACD smaller than that step, so every reader
was handed a zero. The same market shape at a four-figure price published real
numbers. One threshold serves the whole fleet, so one shape has to read the
same on both.

`src/trading/indicators/macd.py` — what the reading carries

```python
details={
    "macd_line": curr_macd,
    "signal_line": curr_signal,
    "histogram": curr_hist,
```

Measured over 71 recorded Coinbase tapes, run at a price of three millionths of
a dollar and again at a four-figure price. The run drove 3,750 readings through
the real voting engine and both real gate chains, from a window of thirty-six
bars upward.

```
readings publishing three zeros
    three millionths   before 1,834 of 1,875   after 0 of 1,875
    four figures       before     0 of 1,875   after 0 of 1,875
the MACD line over the histogram, the two scales agreeing
    before        0 of 1,875 pairs
    after     1,875 of 1,875 pairs
readings that moved             3,750 of 3,750
scrum and fold verdicts changed     0 of 3,750
```

One bar, at both prices, before and after:

```
A34 2021, bar 234, a bullish crossover
    before   three millionths   histogram  0.0
             four figures       histogram  1.651648
    after    three millionths   histogram  4.149197409777354e-09
             four figures       histogram  1.6516482592467057
the MACD line over the histogram
    before   three millionths   no value, the division is by zero
             four figures       -20.5541919344
    after    three millionths   -20.5541889248
             four figures       -20.5541889248
```

The confidence never carried a price scale and does not change here. It divides
the histogram by a share of the last close, a price over a price, and the two
shares now have names of their own.

`src/trading/indicators/macd.py` — the two shares the confidence divides by

```python
crossover_scale = abs(closes[-1]) * 0.001
momentum_scale = abs(closes[-1]) * 0.002
```

A close of zero leaves nothing to divide by. The indicator used to raise on such
a bar and take the whole voting run down with it, so the other eleven voters
never answered either. It now says it has no reading, which is what every other
voter does when its own denominator is empty.

`src/trading/indicators/macd.py` — the abstention that replaces the crash

```python
if crossover_scale == 0.0 or momentum_scale == 0.0:
    # No scale to divide by, so macd publishes no confidence here.
    return Signal(
        "macd",
        timeframe,
        SignalDirection.NEUTRAL,
        0.0,
        self.weight,
        abstained=True,
    )
```

The bound that checks the reading against itself allowed a slack of two
millionths. At three millionths of a dollar that slack is wider than any real
MACD, so the bound passed a histogram with the wrong sign and a histogram of
zero. It is exact now, and it holds on all 3,750 readings.

`src/trading/ta_invariants.py` — the bound on the reading

```python
lambda d: float(d["histogram"])
== float(d["macd_line"]) - float(d["signal_line"]),
```

Nine parts of the platform read this indicator. Two read the vote and its
strength rather than the numbers, and one builds its own series for the chart.

| reader | at three millionths of a dollar |
| --- | --- |
| `ta_invariants.py` bound | refuses a wrong histogram, where it passed one |
| `ta_engine.py` recorder | records the reading, where it recorded three zeros |
| `ata_spm.py` sentence | `histogram +4.1491974e-09`, was `histogram +0.000000` |
| `scrumming_v3_sim.py` flags | flip on 1,006 of 1,875 readings, 0 of 1,875 at four figures |
| `indicator_panel.py` hover | `macd_line: -0.000`, unchanged |
| `indicator_panel_surface.py` hover | `macd_line: -0.000`, unchanged |
| `scrumming_bot.py` position boost | reads the vote, unchanged |
| `ata_gate_scan.py` favour | reads the vote, unchanged |
| `native_chart.py` chart series | builds its own series, unchanged |

The ATA-SMP sentence printed six decimals of a price, so on a micro-priced
market it printed nothing but zeros. It now prints eight significant figures,
which reads the same at every price.

`src/trading/ata_spm.py` — the sentence one voter writes

```python
"macd": ("MACD", ("histogram",), "histogram {value:+.8g}"),
```

The two hover cells still show three zeros, because the panel cuts every voter's
numbers to three decimal places of its own. That format is shared by all twelve
and is not this repair.

No gate changes its mind. Neither chain reads these numbers; both read the
panel's consensus, and the consensus, the vote, its strength, the abstention
flag and the other eleven voters are identical on all 3,750 readings.

## 2026-09-08 16:52 - #414 - the money flow a halted market never traded

Quong and Soudack's index is published in two forms, and this repair needs both
of them.

```
TP_t = (H_t + L_t + C_t) / 3
MF_t = TP_t * V_t

positive money flow = sum of MF over the 14 bars where TP rose
negative money flow = sum of MF over the 14 bars where TP fell

MFI = 100 - 100 / (1 + positive / negative)
MFI = 100 * positive / (positive + negative)
```

The two lines give the same number. The second is defined on one input more
than the first. Where every falling bar in the window traded nothing, the
negative flow is zero: the first line divides by that zero, and the second
answers 100. One hundred is the right answer there, because every dollar that
moved was buying.

One input is left over, and neither published line answers it. A window that
credited neither bucket gives nothing over nothing. The index does not exist on
that bar.

**Functional.** The module answered 50 on that bar. Fifty is the middle of the
scale and it is a number, published to the voting panel, to the ATA-SMP post
and to the emitter recorder, about a market the indicator had measured nothing
on. Driven through the voting engine on a constructed seventy-minute halt at
three millionths of a dollar, the Volume column voted NEUTRAL and still counted
in the panel's denominator. On a window whose last fourteen bars traded nothing
at all, it voted BULLISH at 0.37 strength.

The index now reports that it has no reading, and the column abstains on that
bar. Abstaining is what this module already does when the window's average
volume is zero, and what Supertrend, ADX, the Efficiency Ratio and the MACD each
do at their own missing denominator.

`src/trading/indicators/volume.py` — `VolumeAnalysis._mfi`

```python
total_mf = pos_mf + neg_mf
if total_mf <= 0.0:
    return math.nan
return 100.0 * (pos_mf / total_mf)
```

`src/trading/indicators/volume.py` — `VolumeAnalysis.compute`

```python
mfi = self._mfi(candles, self.mfi_period)
if math.isnan(mfi):
    # `_mfi` has no money ratio; `mfi_ob` and `mfi_os` read False on nan.
    return Signal(
        "volume",
        timeframe,
        SignalDirection.NEUTRAL,
        0.0,
        self.weight,
        abstained=True,
    )
```

The item cites a money flow below 1e-09 read as zero, on two tests that answered
100 on it. Commit `b27c6cdb` removed both tests on 2026-09-04. Driven through
the voting engine on a window at three millionths of a dollar whose falling bars
carry a volume of 1e-05, the tree that still holds those tests answers 100.0 and
this tree answers 99.999001008.

A money flow can also reach zero by running out of double precision, and that is
the one route by which an absent reading could still print as the top of the
scale. Measured: at a price of three millionths of a dollar the product of price
and volume is exactly zero for any volume at or below 7.9688e-319. The smallest
volume in the 411 recorded tablets is 100. No order size the venue can express
comes within three hundred orders of magnitude of that threshold, and where the
falling side does underflow, the ratio puts the index at 100 to every digit a
double carries, which is the correct answer rather than an absent one.

The window with no money flow is not in the recorded data either. All 411
tablets hold daily bars; across 99,582 fourteen-bar windows not one credited
neither bucket, the typical price repeated on 127 of 104,925 bars, and the
longest run of repeats is five. The fleet computes on five-minute bars, which
the tablets do not contain, so the recorded data says nothing about whether a
seventy-minute flat window occurs live.

The reading was also published cut to one decimal place. The vote itself always
tested the computed number, so no gate ever read the short one, but the panel's
hover cell prints three decimals and was handed a number carrying one. It now
carries what the module computed.

`src/trading/indicators/volume.py` — the reading

```python
"mfi": mfi,
```

Six parts of the platform read this indicator.

| reader | at three millionths of a dollar |
| --- | --- |
| `ta_invariants.py` bound | bounds the computed number; no bound applies on an abstention |
| `ta_engine.py` recorder | records the computed number, and an empty reading on an abstention |
| `ata_spm.py` sentence | `Money Flow Index 56.5`, unchanged on all 3,750 readings |
| `indicator_panel.py` hover | `mfi: 56.450`, was `mfi: 56.500` |
| `indicator_panel_surface.py` hover | `mfi: 56.450`, was `mfi: 56.500` |
| the panel's consensus | loses one voter from its denominator on an abstention |

Neither gate chain is in that list. Both read the panel's consensus rather than
any voter's numbers.

No gate changes its mind. Over 71 recorded tapes at two price scales, 3,750
readings and 15,000 gate verdicts, the vote, its strength, the abstention flag,
the panel's consensus and the other eleven voters are identical, and both chains
fire the same way on every one. Swapping the published form of the ratio moved
the index on 1,907 of the 3,750 by at most 2.2e-14, which is the last bits of
double arithmetic and vanishes at one decimal place. Publishing it uncut moved
the hover cell on 3,710 of 3,750 and the ATA-SMP sentence on none of them.

## 2026-09-08 17:45 - #414 - the Vortex reports the Vortex

Botes and Siepman published two lines and one reading of them. The lines
measure upward and downward movement over the same fourteen bars, each divided
by the true range of those bars. The reading is the crossover: the upward line
above the downward one is a rising market, and the other way round is a falling
one. A downward line far above parity is the strongest falling reading the
indicator has.

```
VM+_t = |H_t - L_(t-1)|
VM-_t = |L_t - H_(t-1)|
VI+   = sum(VM+, 14) / sum(TR, 14)
VI-   = sum(VM-, 14) / sum(TR, 14)
```

**Functional.** The two lines above are exactly as published, and this repair
does not touch them. What came out is the four lines that ran after the vote had
already been decided. They read the downward line reaching 1.30, called it a
coming reversal, lifted the strength to at least 0.60 and rewrote the vote to
bullish.

`src/trading/indicators/vortex.py` — `VortexIndicator.compute`, removed

```python
if vim_at_ceiling:
    confidence = min(1.0, max(confidence, 0.60))
    direction = SignalDirection.BULLISH
```

Seventy-one recorded Coinbase tapes were run through the voting engine at three
millionths of a dollar and again at 1234.0, 3,750 readings in all. The downward
line reached 1.30 on 78 of them, spread over 30 tapes. On every one of those 78
the published lines said falling and the overwrite published rising. The
strength was already at or above 0.60 on all 78, so the 0.60 lift changed
nothing and only the vote moved.

```
3,750 readings, 71 tapes, two price scales
    VI- at or above 1.30                          78
    vote before the repair, all 78            BULLISH
    vote after the repair, all 78             BEARISH
    strength changed                                0
    votes moved the other way                       0
    VI- range on those rows          1.3014 to 1.4859
```

**Design intention.** An indicator carries one published set of sums and one
published reading of them, and nothing else rides on its name. The ceiling that
remains touches strength only and never the vote: an upward line at or above
1.30 caps the strength at 0.45. Both ceiling readings and both floor readings
are still published beside the vote, so the panel can show that a line is
saturated without the vote claiming the opposite of what the lines say.

`src/trading/indicators/vortex.py` — the ceiling that stayed

```python
VX_CEILING_PCT = 130.0

if vip_at_ceiling:
    confidence = max(0.0, min(confidence, 0.45))
```

Seven parts of the platform read this indicator.

| reader | on a VI- at or above 1.30 |
| --- | --- |
| the panel's consensus | one vote moves from rising to falling; moved on 78 |
| `indicator_panel.py` cell | the arrow turns from up to down |
| `indicator_panel_surface.py` cell | the arrow turns from up to down |
| `ata_spm.py` sentence | prints the gap between the lines; unchanged on all 78 |
| `ta_invariants.py` bound | bounds both lines at or above zero; unchanged |
| `ta_engine.py` recorder | records the vote it now casts |
| `scrumming_bot.py` position boost | pays only at the upper band or the middle, and never reached these rows |

`native_chart.py` is not in that list. It draws the two lines from
`VortexIndicator.lines`, which this repair does not touch.

The position boost is the one reader the overwrite could have reached and never
did. It pays a bullish Vortex 0.12 at the upper band and takes 0.05 back in the
middle. A downward line saturating means the price has fallen hard, and on all
78 rows the band position sat between -0.134 and 0.224, below both zones. The
boost paid nothing before the repair and nothing after it.

The gate changes its mind on four windows. Over 71 tapes at two price scales,
3,750 readings and 30,000 gate verdicts, eight verdicts move and every one of
them moves the same way: a fold that was refused now fires. No scrum verdict
moves. Both windows sit at or below the lower band, where the price is at the
bottom and the buy-back belongs.

```
30,000 gate verdicts, both chains, four flag states
    fold refused -> fold fires                      8
    fold fires -> fold refused                      0
    scrum verdicts changed                          0
    windows                                         4
        A22 2022, band position 0.1168, VI- 1.3276
        A23  2026, band position -0.1158, VI- 1.3014
    both windows identical at both price scales
```

Both moves need the fold's own bearish requirement switched on. With that
switch off the fold does not consult the panel at all and nothing moves.

The reading was also published cut to four decimal places. No vote and no gate
ever read the cut copy, because every branch inside the indicator tests the
number it computed. The panel's hover cell prints three decimals and was handed
a number carrying four, and the cell printed a different third decimal on 726 of
15,000 readings. It now carries what the indicator computed.

`src/trading/indicators/vortex.py` — the reading

```python
"vi_plus": vi_plus,
"vi_minus": vi_minus,
"separation": separation,
"sep_acceleration": sep_acceleration,
```

One example, from A34 2021: the downward line computed 1.0835408442150014 and
published 1.0835, so the cell printed `1.083` where the number is `1.084`. The
ATA-SMP sentence prints four decimals and matched the cut copy exactly, so it
reads the same on all 3,750.

## 2026-09-08 19:05 - #414 - the RSI label and the RSI vote read one number

Wilder publishes one quantity. It is the share of the last fourteen bars of
movement that ran upward, on a nought to a hundred scale. The same number
decides the label a reader sees and the vote the panel casts: above seventy is
overbought and below thirty is oversold.

```
gain_t  = max(C_t - C_(t-1), 0)
loss_t  = max(C_(t-1) - C_t, 0)
AvgGain = Wilder(gain, 14)
AvgLoss = Wilder(loss, 14)
RS      = AvgGain / AvgLoss
RSI     = 100 - 100 / (1 + RS)
```

**Functional.** The indicator held two copies of that quantity. It cut one to
two decimal places and published it, and it kept the whole one for the
overbought and oversold labels. The vote read the cut copy. A reading of 70.003
cuts to seventy exactly, and seventy is not above seventy, so the label said
overbought while the vote said neutral, and the two left the indicator together.

`src/trading/indicators/rsi.py` — the cut, removed

```python
return {
    "rsi": round(rsi, 2),
    "overbought": rsi > 70,
    "oversold": rsi < 30,
```

One number now leaves the indicator, and the label, the vote, the strength and
the published reading all read it. The code block in
the [RSI](#rsi) section above is the code in this tree. The rounding has gone
back to the two places that display a number: the confirming sentence prints two
decimals and the panel's hover cell prints three.

`src/trading/indicators/rsi.py` — the reading

```python
return {
    "rsi": rsi,
    "rs_indeterminate": rs_indeterminate,
    "overbought": rsi > 70,
    "oversold": rsi < 30,
```

The gap the two copies can disagree in is five thousandths of a point wide,
just above seventy and again just below thirty. Seventy-one recorded Coinbase
tapes were run through the voting engine at three millionths of a dollar and
again at 1234.0, 3,750 readings in all, and not one landed inside it. The
closest reading to seventy was 70.06, which was already voting bearish.

```
3,750 readings, 71 tapes, two price scales
    readings inside 70.000 to 70.005                0
    readings inside 29.995 to 30.000                0
    closest reading to seventy                  70.06
    closest reading to thirty                   29.97
    the index ran from                  12.6 to 89.45
```

One bar puts a market inside it. Take any recorded run of forty bars or more and
ask what final close lands the index on 70.003. Every one of the 2,901 runs
admits such a close, because the index rises with the last price. Most of those
bars are large, because most windows sit a long way from seventy: the middle one
needs a move of nearly twenty-six per cent. Seventy-two of the runs need a bar
of one per cent or less, and the smallest was half a basis point after 271 real
days of A21.

```
2,901 recorded runs, the final bar each one needs
    smallest                                   +0.0049%
    middle                                       25.70%
    largest                                     334.53%
    runs needing one per cent or less                72
    runs needing five per cent or less              272
```

The smallest is the one to read. Half a basis point is an ordinary tick on a
market that has already run up to the seventy line.

```
A21 2023, 271 recorded bars, then one bar of +0.0049%
    reading published, before                   70.00
    reading published, after                   70.003
    label, before and after                overbought
    vote, before                              NEUTRAL
    vote, after                               BEARISH
    identical at both price scales
```

**Design intention.** A number that decides something is the number that gets
published, and a display rounds it at the moment it is shown. Two copies of one
reading is the shape that lets a label and a vote say different things about the
same bar while both look correct on their own.

Nothing about the vote moved on the recorded tapes. The reading published now
differs from the cut copy on all 3,750, by at most five thousandths of a point;
the direction is the same on every one; the strength moves on 180 of them, by at
most one ten-thousandth. The panel's consensus moves on 24 readings and the
other eleven voters do not move at all.

```
3,750 readings, both price scales
    reading published differs from computed     3,750
    vote direction moved                            0
    vote strength moved                           180
    overbought or oversold moved                    0
    panel consensus moved                          24
    the other eleven voters                         0
```

No gate changes its mind. Over 30,000 verdicts — both chains, four states of the
two direction switches — 1,322 fire before the repair and the same 1,322 fire
after it. The repair only bites inside a window five thousandths wide, the
recorded tapes never enter it, and the largest strength move anywhere else is
one ten-thousandth against a confidence floor near a quarter.

Inside the window the gate does change its mind. Every one of the 2,901 runs was
walked in with its own final bar and put through both chains at both price
scales: 5,802 readings, and on every one of them the label said overbought while
the vote said neutral. After the repair not one of them disagrees. Of the 46,416
verdicts, 60 fire before the repair and six of those stop firing, all on the buy
side and all the same way.

```
5,802 constructed readings, 46,416 gate verdicts
    label disagreeing with the vote, before     5,802
    label disagreeing with the vote, after          0
    vote moved from neutral to bearish          5,802
    verdicts that fire before                      60
    scrum fires -> scrum refused                    6
    scrum refused -> scrum fires                    0
    fold verdicts changed                           0
    windows                                         3
        DOT 2023, consensus 0.2002 -> 0.1728, floor 0.1786
        A14 2022, consensus 0.2087 -> 0.1813, floor 0.1923
        MATIC 2022, consensus 0.2286 -> 0.1910, floor 0.1923
```

All six need the scrum's own bullish requirement switched on. The mechanism is
the panel: a bearish vote at 0.4001 in place of a neutral one at nought pulls
the bullish consensus below the confidence floor, and the sell of the surplus is
refused on a bar the RSI calls overbought.

Ten places read this indicator. Four read the vote and six read the published
number.

| reader | what its reading becomes |
| --- | --- |
| the panel's consensus | the vote and its strength, decided by the number the labels use; direction unchanged on all 3,750 |
| `ta_engine.py` recorder | records the computed number in place of the cut copy |
| the trading gate chain | reads the consensus the vote feeds; no verdict moved |
| `indicator_panel.py` cell | the arrow and the strength percentage; unchanged on all 3,750 |
| `indicator_panel.py` hover text | prints three decimals; moved on 3,356 of 3,750 |
| `indicator_panel_surface.py` hover text | moved on the same 3,356 |
| `ata_spm.py` sentence | prints two decimals; unchanged on all 3,750 |
| `ta_invariants.py` bound | holds the reading between nought and a hundred; unchanged |
| `phantom_balance.py` record | stores what the indicator published |
| `snapshots.py` bot.log line | its headline readings are ADX, Z-Score and Kaufman, so it prints the RSI name and strength only |

The bot's own position boost and the back test both ask a signal for a number,
and both ask only for ADX, Kaufman and Z-Score. Neither has ever asked this
indicator for one.

The reading was also published cut to two decimal places, and the panel's hover
cell prints three. On 3,356 of the 3,750 readings the third decimal the cell
printed was a nought that the indicator had not computed. The confirming
sentence prints two decimals, which is exactly what the cut copy carried, so it
reads the same on every one.

## 2026-09-09 19:37 - #414 - the band a millionth of a dollar wide

Item 6 of the issue names two epsilons, one in the Ichimoku and one in the
Supertrend. Neither is in this tree. Both came out on 2026-09-04, in the commit
that dropped the last eight absolute constants from price-scaled denominators.

```
b27c6cdb  fix(ta): drop the last eight absolute epsilons from scaled denominators
```

That makes eight items out of eight where the expression the issue quotes had
already been repaired, and where the defect still standing underneath it was a
rounded copy of the reading reaching a consumer. This entry closes that pattern
for the whole folder.

John Bollinger's bands are the worst of the set, because their width is what
the scrum ramp measures against. The published definition fixes no number of
decimal places, and a band is an ordinary price in the asset's own units.

```
Middle Band = SMA(period)
Upper Band  = Middle + std_dev * sigma(period)
Lower Band  = Middle - std_dev * sigma(period)
BandWidth   = (Upper - Lower) / Middle
```

The indicator published all three cut to six decimal places, a step of one
millionth of a dollar. A10 trades at three millionths, so the whole channel is
narrower than the step and the three bands land on one number.

`src/trading/indicators/bollinger.py` — the reading, before and after

```python
"upper": round(upper, 6),          "upper": upper,
"middle": round(mid, 6),           "middle": mid,
"lower": round(lower, 6),          "lower": lower,
```

Measured over 71 recorded Coinbase tapes, run at a price of three millionths of
a dollar and again at a four-figure price. Every window from 36 bars in steps
of 11 drove the real voting engine, and each reading built a gate context
through the shipped scan. Over 1,875 windows at the small price the distance
from the midline to the band read exactly zero on 1,014 of them, and on a
further 20 the lower band reached zero and the scan refused the channel
outright. At the four-figure price it read zero on none.

```
1,875 windows at 3.1e-06        1,875 windows at 1234.0
    half-span exactly 0.0           half-span exactly 0.0
        before  1,014                   before  0
        after   0                       after   0
    band refused outright           smallest half-span
        before  20                      before  7.76315
        after   0                       after   7.76315
```

The consequence is a decision, not a display. The ramp that arms a scrum
divides the price's travel by that half-span, and a floor of a millionth of a
millionth stands in when the span is zero. The ramp then walked a different
path on a cheap asset than on an expensive one holding the same shape.

`src/trading/ata_gate_scan.py` — the step that decides whether a scrum is armed

```python
span = max(abs(edge - middle), BAND_SPAN_FLOOR)
travel_frac = abs(price - middle) / span
```

The two price scales disagreed about that state on 162 of the 1,875 windows.
They now agree on all of them, which is the property the fleet needs: one
detect threshold serves every bot, whatever its asset costs.

```
target_fires compared between the two price scales
    before   agree 1,713   disagree 162
    after    agree 1,875   disagree 0
```

Both gate chains ran on every reading, in all four states of the two direction
switches. Of 30,000 verdicts, 1,322 fire before the repair and 58 change. All
58 are on the buy side, all 58 are at the small price scale, and every one sits
on a window where the ramp state moved. Nothing changed at four figures.

```
30,000 gate verdicts
    fire before the repair                 1,322
    changed                                   58
        scrum refused -> scrum fires          50
        scrum fires -> scrum refused           8
        fold verdicts changed                  0
    changed at 1234.0                          0
    changed at 3.1e-06                        58
    rows carrying them                        27
        rows where the ramp state moved       27
```

**The ramp step quoted above is overtaken.** It is not edited and not removed.

Now: the scan has no ramp step of its own. It reads the ramp the live tick
reads. The ramp is FIRE while price sits inside BB Tolerance of the band on the
chain's side, and SEARCH outside it. A scan holds no position, so its Target
Delta never reaches Max Cartridge Size and its ramp never reads TRACK.

`src/trading/ata_gate_scan.py, in side_zone`

```python
return zone, zone_ramp_mode(zone.upper or zone.lower, bool(cartridge_reached))
```

The same cut sat on every other indicator in the folder. Fifty-three calls
across thirteen files cut a reading where it was computed rather than where it
was shown, and all fifty-three are gone. None was kept.

```
zscore 7   ichimoku 6   bollinger 5   landing_strip 5   fvg 4   macd_taper 4
slingshot 9   supertrend 3   bb_proximity 3   atr 2   stochastic_rsi 2
volume 2   rsi 1
```

No display loses its shape, because every one of them already carries its own
format. The panel hover cell prints three decimals, the bot log line prints
four, and each confirming sentence in the ATA-SMP names its own width.

`src/trading/ata_spm.py` — one voter's sentence, formatted where it is shown

```python
"bollinger_bands": (
    "Bollinger Bands",
    (BAND_POSITION_KEY,),
    "band position {value:.4f}",
),
```

Item 6 also names two statements that compute a value and bind it to nothing.
The Ichimoku one is the third cloud state. The code named the other two and
then derived the third a second time where the reading is published, so one
expression now decides it.

```python
inside_cloud = not above_cloud and not below_cloud
...
"price_vs_cloud": (
    "inside" if inside_cloud else "above" if above_cloud else "below"
),
```

The volume one is the money-flow slope. It is published beside the
balance-volume slope the same indicator already publishes, so the value it
computes now reaches a reader.

```python
mfi_rising = mfi > mfi_prev
```

Across the 3,750 readings, 339,170 non-numeric readings were compared. None
moved and none was dropped. The cloud state is identical on every window, which
is what a pure rebinding has to look like, and its inside branch runs on 499 of
them rather than never. The money-flow slope takes both values.

```
price_vs_cloud   below 1,579   above 1,112   inside 499   absent 560
mfi_rising       True 2,025    False 1,725
```

Twelve places read these numbers, and the table below says what each one's
reading becomes.

| reader | what its reading becomes |
| --- | --- |
| the scan's scrum ramp | a real band width at any price; 58 of 30,000 verdicts move, all on the buy side |
| the live bot's scrum ramp | unchanged; it reads the proximity result, whose three band prices were never cut |
| the Z-Score gate | the computed z; it moved on 3,470 readings and crossed the two-deviation line on none |
| the ADX gate | unchanged; that reading was uncut already |
| the Efficiency Ratio gate | unchanged; that reading was uncut already |
| the confidence floor | the landing-strip boost, uncut; no consensus direction moved |
| the panel's twelve cells | direction and strength unchanged on all 3,750; strength moved on 358 votes |
| `indicator_panel.py` hover text | the computed number, printed to three decimals as before |
| `ata_spm.py` sentences | each keeps its own width, so every sentence reads as it did |
| `snapshots.py` bot log line | prints four decimals of the computed number |
| `phantom_balance.py` record | stores what the indicator published |
| `ta_invariants.py` bounds | no breach on any reading, before or after |

Three figures the page already carries need restating against this run. The
departures section above says two departures remain, the Vortex direction
overwrite and the RSI rounding. Both are repaired: the Vortex on 2026-09-08 and
the RSI on the same day, each in its own entry above.

### The debug-report citation, overtaken

OVERTAKEN, quoted whole:

> "The section also lists four scale-invariance test files. None is in the tree,
> which now holds its conftest and these debug reports and nothing else, so the
> property they held is held by the runs recorded in each entry instead."

```
the 2026-09-09 indicator-rounding debug report
```

True today: the four files are still absent, and so is the report named above.
The repository tracks one Python module under `tests/`, its own conftest, and no
directory of debug reports beside it. The runs recorded in the entries on this
page are the whole record of the property.

What changes for an operator: a bot on a market priced in millionths of a
dollar now sees a Bollinger channel with a real width instead of a flat line,
so its scrum arms on the same bars a bot on an expensive market would.

## Trading gate logic chain

The epigraph on the [title page](01-title.md) reads *dissolvendus
reformandusque*, dissolved and reformed. The chain below does exactly that,
once per tick: twelve separate readings dissolve into one signed number, and
the gates re-form that number into an order or a refusal.

### The chain

```mermaid
flowchart TD
    CANDLES[OHLCV candles] --> IND[The 12 indicator modules]
    IND -->|"Signal: direction, confidence, weight"| ENGINE[VotingEngine.compute_all]
    ENGINE --> AGG[VotingEngine._aggregate]
    AGG --> NET[VotingSummary.net_score]
    AGG --> CONF[VotingSummary.consensus_confidence]
    NET --> DEAD{"consensus_direction: deadband +/- 0.1"}
    DEAD --> DIR["BULLISH / BEARISH / NEUTRAL"]
    DIR --> EFF["ScrummingBot.tick: is_bullish, is_bearish"]
    CONF --> EFF
    FLOOR["_skewed_confidence_floor: 0.25 relaxed by the skew"] --> EFF
    CANDLES --> BBP[detect_bb_proximity]
    BBP --> BBPOS[bb_position]
    BBPOS --> DT{"band_zone: within BB Tolerance on the Target Delta's side"}
    CANDLES --> TOUCH{"touch_read: price or a wick at or past the live band on the Target Delta's side, and band_walk"}
    EFF --> CHAIN[build_scrumming_scrum_chain]
    DT --> CHAIN
    TOUCH --> CHAIN
    ADXD["adx signal detail 'adx'"] --> CHAIN
    ERD["kaufman_er signal detail 'er'"] --> CHAIN
    ZD["zscore signal detail 'z'"] --> CHAIN
    CHAIN --> RES{"ChainResult.should_fire"}
    RES -->|true| FIRE["_tick_execute_scrum, then _execute_sell, one sale"]
    RES -->|false| BLOCK["ChainResult.blocked, one message per gate"]
    FIRE --> ORDER[guarded_place_order]
```

Now: the OHLCV candles at the top of the chain are 100 candles of the bot's TA timeframe, fetched once per candle. An interval with no trade between two candles the venue sent reads at the close before it, with volume 0, and the bot's newest price closes the forming candle, so the vote and the live band read one copy. A forming candle the venue has not sent yet opens at the first price the bot read inside it, and New Trading Rule 1 reads that same open (`src/trading/band_touch.py, in vote_candles`). A read whose fetch failed, or that holds fewer than 30 intervals, gives no vote, and the chain does not run on that tick.

`src/trading/candle_feed.py, in fill_empty_intervals`

```python
series.extend(
    no_trade_candle(prior, prior.timestamp + timeframe_ms * step)
    for step in range(first, steps)
)
```

Now: between the twelve readings and the tally, the vote turns the MACD on the first bar of a new histogram colour, as the [MACD](#macd) entry describes (`src/trading/ta_engine.py, in VotingEngine.compute_all`).

`src/trading/ta_engine.py` — `VotingEngine.compute_all`

```python
from .vote_boost import colour_turn_signals

return self._aggregate(colour_turn_signals(signals), timeframe)
```

### Net, Comp and Conf

`VotingEngine._aggregate` in `src/trading/ta_engine.py` produces all three
panel aggregates from the twelve signals.

```
weighted_score = direction * confidence * weight        one per voter
bull_score     = sum of |weighted_score| over the BULLISH voters
bear_score     = sum of |weighted_score| over the BEARISH voters
net_score      = bull_score - bear_score                 the Net column
voted_weight   = sum of weight over the voters that did not abstain
confidence     = min(1.0, |net_score| / voted_weight)    the Conf column
```

**Functional.** Net is a direction bias, not a reversal signal. Positive means
the bullish voters outweighed the bearish ones. Conf is the breadth of that
agreement, not its force. Six voters agreeing strongly while six abstain reads
lower than twelve agreeing mildly, and the panel says the same thing in the
Conf column's own tooltip. An abstaining indicator is left out of the divisor,
so a short tape cannot water down the reading of the voters that did read. Net
is rounded to four decimals and Conf is capped at 1.0.

`src/trading/ta_engine.py` — `VotingEngine._aggregate`

```python
net = bull_score - bear_score
```

**On the panel.** Net, Comp and Conf are drawn as one pillar each, standing in
the last three columns of the shared grid. A pillar runs from the row-B plot
floor to the row-A plot ceiling, so it passes both tables and both bar graphs
and tops out on the line a voter at full confidence reaches. `collated_pillars`
in `indicator_panel_surface.py` names each pillar and takes its direction from
its own metric's sign, so Net follows `net_score`, Comp follows
`composite_net` and Conf follows the summary's direction.

`src/gui/main_tabs/indicator_panel_surface.py` — `collated_pillars`

```python
first = PANEL_COLUMN_COUNT - len(AGGREGATE_TITLES)
return [
    {"name": title, "direction": way, "column": first + at}
    for at, (title, way) in enumerate(zip(AGGREGATE_TITLES, directions))
]
```

A pillar carries no height reading. The value stays in the table cell above it,
and `AGGREGATE_TITLES` names the pillar once, at its base. `RULED_COLUMNS`
keeps the row partition, the plot baseline and the dotted increments on TF and
the twelve, so none of them crosses a pillar.

**The words "A pillar carries no height reading." above are overtaken.** They are not edited and not removed.

Now: each pillar stands at its own reading's share of the span. Net stands at Net's share of minus to plus the weight that voted on its row, half way up at zero. Comp does the same against the largest weight of the rows it blends. Conf stands at the confidence. Each takes the gradient's colour at its share, and Conf's colour is signed by the direction (`src/gui/main_tabs/indicator_panel_surface.py, in net_reading`).

```python
return gradient.bar_reading(
    gradient.NET_PILLAR,
    span_value(entry.get("net_score"), vote_span(entry)),
    SPAN_LOWEST,
    SPAN_HIGHEST,
)
```

**The words "each pillar stands at its own reading's share of the span", "Net stands at Net's share of minus to plus the weight that voted on its row, half way up at zero" and "Comp does the same against the largest weight of the rows it blends" above are overtaken.** They are not edited and not removed.

Now: the Net and Comp pillars start from a centre line across the middle of the span. Net fills up from the line while the bulls outweigh the bears, and down while the bears outweigh the bulls, by its share of the weight that voted on its row. Comp does the same against the largest weight of the rows it blends. A full reading reaches the end of the span, and a reading of 0 draws no fill. Conf still stands up from the row-B plot floor at the confidence (`src/gui/main_tabs/indicator_panel_surface.py, in collated_pillars`).

```python
(
    sign_direction(entry.get("net_score")),
    net,
    CENTRE_LINE_SHARE,
    span_signed_share(net),
),
```

**When a cell cannot read its figure.** `net_cell`, `comp_cell` and `conf_cell`
admit a reading through `as_finite_float` before printing it. A reading that is
not a finite number draws `ABSENT_CELL_TEXT` in `ABSENT_TEXT_COLOR`: the em dash
the Comp column has always drawn where there is no composite. An integer too
large to hold as a float is one such reading, and so is a NaN. No cell prints a
figure it did not read, and no cell carries a notice in place of one.

`src/gui/main_tabs/indicator_panel_surface.py` — `absent_cell`

```python
return {
    "text": ABSENT_CELL_TEXT,
    "text_color": ABSENT_TEXT_COLOR,
    "tooltip": tooltip,
}
```

**The grid holds one reading.** `timeframe_rows` settles every row — its
timeframe, its reading and the signals keyed by indicator — before the row
count is cut. The grid therefore holds the timeframes the fed reading holds and
no others. A value a row cannot read draws the em dash in that row's own cell,
so a refusal never leaves a row carrying the previous reading's numbers.
`vote_totals` sums the three vote counts through the same admission step, and
`lock_line` draws the em dash for a lock field it cannot read. The Paper and
Simulator panels draw their rows and their aggregate cells through the same
functions.

`src/gui/indicator_panel.py` — `IndicatorVotingPanel.update_data`

```python
rows = ivp.timeframe_rows(multi_tf_summary)
self._vote_totals = ivp.vote_totals(multi_tf_summary)
self._table_a.setRowCount(len(rows))
```

![The restyled panel](../audits/2026-09-07_units/indicator_panel_restyled_react.png)

`src/trading/ta_engine.py` — and the divisor beneath it

```python
voted_weight = sum(s.weight for s in signals if not s.abstained)
consensus_conf = abs(net) / voted_weight if voted_weight > 0.0 else 0.0
```

**Design intention.** Conf answers how many of the voters that could read
agree, not how loud they were. Dividing by the weight of the voters that
actually read, rather than by all twelve, is the arithmetic that says so. The
panel repeats the same rule to the reader in its own tooltip, so the screen and
the engine cannot tell two different stories.

`src/trading/ta_engine.py` — the rule, stated where it is applied

```python
# A weighted mean divides by the weight of the points included, and an
# abstention is not one; it is NEUTRAL, so it adds nothing to `net`.
```

### The deadband

`VotingSummary.consensus_direction` in `src/trading/indicators/types.py` turns
Net into a direction, and it holds a deadband of plus and minus 0.1.

```
net_score > +0.1   ->  BULLISH
net_score < -0.1   ->  BEARISH
otherwise          ->  NEUTRAL
```

`ScrummingBot.tick` then folds the direction and the Conf reading into one
boolean per side.

```
is_bullish = direction in (BULLISH, NEUTRAL) and confidence >= floor
is_bearish = direction in (BEARISH, NEUTRAL) and confidence >= floor
```

**Functional.** The confidence floor starts at 0.25 and the bot relaxes it when
the vote is skewed. A landing strip at the upper band sets the bullish flag
outright, and one at the lower band sets the bearish flag. A neutral direction
passes both sides, so a panel with no consensus does not on its own block a
trade. The floor and the gates below decide that.

`src/trading/indicators/types.py` — `VotingSummary.consensus_direction`

```python
def consensus_direction(self) -> SignalDirection:
    if self.net_score > 0.1:
        return SignalDirection.BULLISH
    elif self.net_score < -0.1:
        return SignalDirection.BEARISH
    return SignalDirection.NEUTRAL
```

**Design intention.** The deadband stops a near-zero Net reading as a
direction. Plus or minus 0.1 against a full voted weight of 11.7 is a very
small bias, and the band treats it as none at all. The bot then folds the
direction and the confidence into one boolean per side, and a neutral panel
passes both.

`src/trading/scrumming_bot.py` — the two booleans, in plain terms

```
is_bullish = direction in (BULLISH, NEUTRAL) and confidence >= floor
is_bearish = direction in (BEARISH, NEUTRAL) and confidence >= floor
```

**Current reading, how low the floor goes.** The bot relaxes the floor no
further than what two indicators reach. The engine runs the vote again with the
two heaviest voters at full confidence and the rest at none, at the bot's
weights on that tick. A relaxed floor stays above that figure and never rises
above 0.25, so a vote needs a third agreeing indicator wherever the plain floor
needs one. The DIST sale and the hedge top-up read a second floor, the same one
without hunger.

`src/trading/scrumming_bot.py` — `_skewed_confidence_floor`

```python
if denominator <= 1.0:
    return floor / denominator
past_two = math.nextafter(two_indicator_ceiling(signals), math.inf)
return min(floor, max(floor / denominator, past_two))
```

**Current reading, three agreeing at the floor and at a strip.** The floor now
stays above the two-indicator line at every skew, so it can rise over 0.25. A
landing strip sets its flag only when the vote tops the same line. A bot with
every weight at zero keeps its strip as before, because its vote has no line.
Live, the Market Inspector scan, Paper and the Simulator read one function for
both booleans.

`src/trading/ta_engine.py` — `vote_sides`, the strip and the floor

```python
if strip and not three_agree(confidence, signals):
    strip = ""
clears = confidence >= floor
```

### The band position

**Functional.** The band position is %B: zero at the lower band, one at the
upper. The two thresholds a scrum and a fold must clear come back in the same
terms, so both sides of every comparison are positions and neither side is a
price. The fraction is clamped to the 0 to 1 range, so a stored setting outside
0 to 100 cannot push a threshold outside the band. A missing setting falls back
to 75 through an explicit test for absence, so a stored zero stays zero.

The relationship in plain terms:

```
detect_frac  = scrum_detect_pct / 100          75% by default
upper_detect = 0.5 + detect_frac * 0.5         0.875
lower_detect = 0.5 - detect_frac * 0.5         0.125

SCRUM requires bb_pos >= upper_detect
FOLD  requires bb_pos <= lower_detect
```

`src/trading/scrumming/circuit_breakers.py` — `_bb_detect_thresholds`

```python
detect_frac = max(0.0, min(1.0, detect_pct / 100.0))
half = detect_frac * 0.5
return (0.5 - half, 0.5 + half)
```

**Design intention.** Working in band positions rather than in prices is what
lets one threshold serve the whole fleet. A bot on a four-figure asset and a
bot on an asset priced in millionths both read 0.875 and mean the same thing by
it. This is the pattern the constants listed above break. A missing setting is
tested for absence rather than for truthiness, so a deliberate zero survives
instead of being turned back into 75.

`src/trading/scrumming/circuit_breakers.py` — the absence test

```python
# None-sentinel default so a legitimate 0 isn't coerced to 75 by
# `or` truthiness.
_raw = getattr(self.config, "scrum_detect_pct", None)
```

**The detect threshold passages above are overtaken.** None is edited and none
is removed.

Now: Detect Threshold is retired, and its method went with it. The band gate,
the FIRE ramp, the first buy and the BB priority skew each read BB Tolerance,
in percent of price, on the side the Target Delta points to. The zone's own
line in band-position terms comes off the same reading (`src/trading/indicators/bb_proximity.py, in detect_bb_proximity`).

`src/trading/indicators/bb_proximity.py, in band_zone`

```python
if band is None:
    return (False, False)
return (bool(delta > 0 and band.near_upper), bool(delta < 0 and band.near_lower))
```

### The scrum chain gates

`src/trading/gate_chain.py` — `build_scrumming_scrum_chain`

```python
return GateChain(
    gates=[
        DeltaPositiveGate(),
        IntervalGate(),
        TADirectionGate(side="scrum"),
        TrendHoldGate(),
        MidlineGate(side="scrum"),
        TargetFiresGate(),
        BBProximityGate(side="scrum"),
        CircuitBreakerGate(side="scrum"),
        HTFDeferGate(side="scrum"),
        HysteresisGate(side="scrum"),
        ADXTrendSuppressionGate(),
        EfficiencyRatioRegimeGate(),
        ZScoreExtremityGate(side="scrum"),
        ZoneTimingGate(side="scrum"),
        ContinuingTrendGate(side="scrum"),
        CandleColourGate(side="scrum"),
    ],
    side="scrum",
)
```

**Functional.** Every gate in the list runs, and every refusal is collected.
The trade fires only when the refusal list is empty, so one blocked gate is
enough to hold it. The order of the list fixes the order the refusals appear
in, which is the order the log prints them.

`src/trading/gate_chain.py` — the verdict

```python
return ChainResult(
    should_fire=(not final_blocked),
    passed=passed,
    blocked=final_blocked,
    overrides_applied=overrides_applied,
)
```

**Design intention.** One gate holds one question, and each writes its own
refusal in its own words. Reading back a held trade is then a matter of reading
which name refused, rather than re-deriving the whole decision.

`src/trading/gate_chain.py` — `DeltaPositiveGate.evaluate`, the pattern every
gate follows

```python
def evaluate(self, ctx: GateContext) -> GateResult:
    if ctx.delta > 0:
        return GateResult(passed=True)
    return GateResult(passed=False, blocker_message="delta≤0")
```

| Gate | Passes when | Reads | Overridden by |
| ---- | ----------- | ----- | ------------- |
| `delta_positive` | the holdings sit above target | the target delta | none |
| `interval` | the delta clears the scrumming interval | the delta | none |
| `ta_bullish` | `is_bullish` | Net, Conf and the floor | `band_zone` |
| `trend_hold` | no sustained uptrend | more than 13 of the last 20 candles closing above their open | `band_zone` |
| `midline_scrum` | no phantom lock | the coordinator's locks | none |
| `target_fires` | the ramp is in FIRE, price inside the upper zone | the target ramp | none |
| `bb_proximity_scrum` | price inside BB Tolerance of the upper band on a surplus | `band_zone` | none |
| `circuit_breaker_scrum` | no soft trip on the scrum side | the breaker state | none |
| `htf_defer_scrum` | the higher timeframe is not bullish | the coordinator | `band_touch` |
| `hysteresis_scrum` | the price cleared the previous buy's price plus fees | the previous trade's fill price | none |
| `adx_trend_suppression` | ADX under 30.0 | the `adx` signal detail | `band_zone` |
| `efficiency_ratio_regime` | ER between 0.05 and 0.70 | the `er` signal detail | `band_zone` |
| `zscore_extremity` | Z above -2.0 | the `z` signal detail | `band_zone` |
| `zone_timing_scrum` | inside the upper zone, the vote does not read price going deeper | the vote, its line and the boost | none |
| `continuing_trend_scrum` | no touch of the upper band, or its two newest closed candles did not both touch it with the newer's body larger | the touch and the closed candles | none |
| `band_pace_scrum` | no touch of the upper band, or the band moves within 4.58 times its normal pace | the touch and its pace | none |
| `candle_colour_scrum` | the forming candle is not red | the read price and the forming candle's open | none |

**The "none" under Overridden by in the `zone_timing_scrum` row above is
overtaken at the band itself.** It is not edited and not removed. A touch of
the live upper band passes that gate by band_touch (`src/trading/gate_chain.py, in TOUCH_RELEASED_GATES`).

**The `band_pace_scrum` row above is overtaken.** It is not edited and not removed. The scrum chain holds no band-pace gate, so a touch of the live upper band fires at once, however fast the band moves (`src/trading/gate_chain.py, in build_scrumming_scrum_chain`).

Now: the `candle_colour_scrum` row still holds that touch while the forming candle is red (`src/trading/gate_chain.py, in CandleColourGate`).

**On a market that trades only whole units, the words "the delta clears the
scrumming interval" in the `interval` row above are overtaken.** They are not
edited and not removed.

Now: on such a market the `interval` gate passes once the delta clears the
larger of the scrumming interval and the Single Unit Tolerance, one unit's
price, and its refusal names both figures (`src/trading/gate_chain.py, in IntervalGate`).

**Functional.** Three of those gates skip the collated vote and read one
indicator's own number: ADX, the Efficiency Ratio and the Z-Score. The bot
fills each field from that indicator's signal on the tick. A reading of zero or
below is the not-populated marker, and all three pass on it.

`src/trading/gate_chain.py` — `EfficiencyRatioRegimeGate.evaluate`, one of the
three

```python
def evaluate(self, ctx: GateContext) -> GateResult:
    if ctx.efficiency_ratio <= 0.0:
        return GateResult(passed=True)
    if ctx.efficiency_ratio >= self.upper_threshold:
```

**Design intention.** These three describe the market regime rather than its
direction, which is why they reach the chain on their own instead of through
the vote. Passing on the marker keeps a bot that never filled the field from
being frozen by it. The cost is real and worth stating: a genuine zero reads
exactly the same as a missing one, and the gate cannot tell them apart.

In development. Separating the two would need a marker the field cannot
produce, and no shape for that has been chosen.

### The fold chain gates

`src/trading/gate_chain.py` — `build_scrumming_fold_chain`

```python
return GateChain(
    gates=[
        TADirectionGate(side="fold"),
        MidlineGate(side="fold"),
        SmartCeilingGate(),
        BBProximityGate(side="fold"),
        CircuitBreakerGate(side="fold"),
        HTFDeferGate(side="fold"),
        HysteresisGate(side="fold"),
        ZScoreExtremityGate(side="fold"),
        ZoneTimingGate(side="fold"),
        BandPaceGate(side="fold"),
        ContinuingTrendGate(side="fold"),
        CandleColourGate(side="fold"),
    ],
    side="fold",
)
```

**Functional.** The buy side runs twelve gates against the sell side's sixteen.
Six of the sell-side gates have no twin here, and the buy side adds two of its
own.

```
absent on the fold side   delta_positive, interval, trend_hold,
                          target_fires, adx_trend_suppression,
                          efficiency_ratio_regime
present only here         smart_ceiling, band_pace_fold
```

**The count "ten gates against the sell side's fourteen" above is overtaken.**
It is not edited and not removed. Each chain now ends with its band-pace gate,
so the buy side runs eleven gates against the sell side's fifteen (`src/trading/gate_chain.py, in BandPaceGate`).

**The words "Each chain now ends with its band-pace gate, so the buy side runs eleven gates against the sell side's fifteen" above are overtaken.** They are not edited and not removed.

Now: only the fold chain ends with its band-pace gate, so the buy side runs eleven gates against the sell side's fourteen. The band-pace gate is the third gate present only on the buy side (`src/trading/gate_chain.py, in build_scrumming_fold_chain`).

**The `TranchesQueuedGate()` entry in the block above, the name `tranches_queued` in the list after it and the count "eleven gates" in the Now line above are overtaken.** They are not edited and not removed.

Now: the fold chain holds no tranche gate, so the buy side runs ten gates against the sell side's fourteen, and no queued Fold Tranche, nor the lack of one, refuses or releases a fold (`src/trading/gate_chain.py, in build_scrumming_fold_chain`).

```python
    return GateChain(
        gates=[
            TADirectionGate(side="fold"),
            MidlineGate(side="fold"),
            SmartCeilingGate(),
            BBProximityGate(side="fold"),
            CircuitBreakerGate(side="fold"),
            HTFDeferGate(side="fold"),
            HysteresisGate(side="fold"),
            ZScoreExtremityGate(side="fold"),
            ZoneTimingGate(side="fold"),
            BandPaceGate(side="fold"),
            CandleColourGate(side="fold"),
        ],
        side="fold",
    )
```

**The count "ten gates against the sell side's fourteen" in the Now line above this block is overtaken.** It is not edited and not removed. Each chain now ends with its candle colour gate, so the buy side runs eleven gates against the sell side's fifteen (`src/trading/gate_chain.py, in CandleColourGate`).

**Design intention.** The two chains mirror each other, and two of the six
absences carry a written reason. The interval gate says in its own source that
it needs no fold twin, because the bot returns early on the same condition. The
trend-hold gate is declared sell-side only, and the config field that would arm
a buy-side twin is declared and unread.
[06-trading-tab.md](06-trading-tab.md#strategy-gate-flags-rows) lists the flags
the Strategy Gate Flags group holds.

**Functional.** That config field is now removed. The buy side holds no flag for
a trend hold and no gate for one, so the asymmetry is a plain absence rather
than a flag waiting on a gate. The sell-side gate is unchanged. On one tick with
twenty candles all closing above their open, the sell side reported
`trend_hold` and the buy side reported nothing.

`src/trading/gate_chain.py` — `IntervalGate`, stating its own case

```python
# No FOLD twin; ScrummingBot.tick returns early on below_interval when both
# its fold queue and distribution accumulator are empty.
```

**The words "when both its fold queue and" in the block above are overtaken.** They are not edited and not removed.

Now: the tick returns early below the interval while its distribution accumulator is empty, whatever Fold Tranches are queued (`src/trading/gate_chain.py, in IntervalGate`).

```python
    # No FOLD twin; ScrummingBot.tick returns early on below_interval while its
    # distribution accumulator is empty.
```

The other four absences carry no stated reason in the code at all. That is
worth knowing before anyone assumes the asymmetry is deliberate.

| Gate | Passes when | Overridden by |
| ---- | ----------- | ------------- |
| `tranches_queued` | at least one fold tranche is waiting | `band_zone` |
| `ta_bearish` | `is_bearish` | `band_zone` |
| `midline_fold` | no phantom lock | none |
| `smart_ceiling` | the position sits under the smart ceiling | none |
| `bb_proximity_fold` | price inside BB Tolerance of the lower band on a deficit | none |
| `circuit_breaker_fold` | no soft trip on the fold side | none |
| `htf_defer_fold` | the higher timeframe is not bearish | `band_touch` |
| `hysteresis_fold` | the price cleared the previous sale's price less fees | none |
| `zscore_extremity` | Z below +2.0 | `band_zone` |
| `zone_timing_fold` | inside the lower zone, the vote does not read price going deeper | none |
| `band_pace_fold` | no touch of the lower band, or the band moves within 4.58 times its normal pace | none |
| `continuing_trend_fold` | no touch of the lower band, or its two newest closed candles did not both touch it with the newer's body larger | none |
| `candle_colour_fold` | the forming candle is not green | none |

**The `tranches_queued` row in the table above is overtaken.** It is not edited and not removed. The fold chain holds no such gate (`src/trading/gate_chain.py, in build_scrumming_fold_chain`).

Now: both zone timing gates read the vote with each indicator's early reversal
reading counted as a vote for the turn. The reading is the zone timing's, so
the indicator's own vote and every gate outside the zone stay as they were
(`src/trading/vote_boost.py, in read_zone`).

**The words "so the indicator's own vote and every gate outside the zone stay
as they were" in the Now line above are overtaken for the MACD.** They are not
edited and not removed.

Now: on the first bar of a new MACD histogram colour, every gate reads the
MACD's vote turned the reversal's way, inside the zone and outside it
(`src/trading/vote_boost.py, in colour_turn_signals`).

**The "none" under Overridden by in the `zone_timing_fold` row above is
overtaken at the band itself.** It is not edited and not removed. A touch of
the live lower band passes that gate by band_touch (`src/trading/gate_chain.py, in TOUCH_RELEASED_GATES`).

### New Trading Rule 1

> New Trading Rule 1 - I want to codify our rule for not buying on green candles or selling on red ones.  This will further harder the platform against being able to execute incorrect trades.

Now: the last gate of each chain holds a buy while the bot's current candle is
green and a sale while it is red. The colour is the live price against the open
of the forming candle on the bot's own timeframe. A price exactly at the open is
neither colour, and it holds neither side (`src/trading/gate_chain.py, in CandleColourGate`).

`src/trading/gate_chain.py` — `candle_colour_refusal`

```python
colour = candle_colour(price, candle_open)
if colour == CANDLE_NO_PRICE:
    return CANDLE_NO_PRICE_HOLD.format(price=price)
if colour != RULE_ONE_HELD_COLOUR[side]:
    return ""
return RULE_ONE_HOLD_FORMATS[side].format(price=price, candle_open=candle_open)
```

Now: the open is the first price the bot reads at or after the candle's start.
The first read after each candle opens asks the venue for the new candle
(`src/exchange/data_pool.py, in CacheEntry.is_old`), and once the venue's candle
loads, its open takes the read one's place. The vote reads the same open, so a
scrum or fold the gates fire at a candle's start goes out
(`src/trading/band_touch.py, in held_open`).

```python
if candles and float(candles[-1].timestamp) >= start_ms:
    return FormingOpen(float(candles[-1].timestamp), float(candles[-1].open))
if held is not None and held.start_ms == start_ms:
    return held
if math.isfinite(price) and price > 0.0:
    return FormingOpen(start_ms, float(price))
```

Now: no zone, band touch or override passes this gate. The same reading holds
each trade the bot sends to fill at once outside the chains: the first buy,
Manual Fire, a Fold Tranche's Fire, the hedge buy, the DIST sale, the detonation
and the shadow detonation. Self Destruct and the expiry close still sell
everything. An open order that waits at its own price, such as a Stack Tranche,
is not held (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._rule_one_refusal`).

**The sentence "Self Destruct and the expiry close still sell everything." in the
Now line above on the trades this gate holds is overtaken.** It is not edited and
not removed.

Now: this gate holds neither Self Destruct nor the expiry close. Self Destruct
sells the asset's whole venue balance less the units in the open sales this bot
sent, and those open sales stay at the venue
(`src/trading/scrumming_bot.py, in ScrummingBot.self_destruct`).

Now: the expiry close sells the position less the units in the open sales this
bot sent, and those open sales stay at the venue
(`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_expiry_close`).

Now: a held trade writes one bot log line that names New Trading Rule 1 and no
other hold, and the line reads no Fold Tranche's dollars. The History tab's Gates
cell shows the same words, and the TA-IVP's Timing row names the hold Rule 1
(`src/gui/main_tabs/indicator_panel_surface.py, in ZONE_GATE_WORDS`).

### The zone release

**Functional.** A release rule, and any override gate, runs in a second pass and
force-passes gates that already refused. Its own verdict never appears in the pass list or the block
list. Each refusal it lifts has its message rewritten to name the override, and
the name is recorded separately, so the log tells you which gate was overridden
and by what.

`src/trading/gate_chain.py` — `GateChain.evaluate`, the second pass

```python
for rule, names in self.releases(ctx):
    for target_name in names:
        replace(target_name, rule)

for gate in self._override_gates:
    result = gate.evaluate(ctx)
    if not result.passed:
        continue
    for target_name in result.override_gates:
        replace(target_name, gate.name)
```

**Functional.** The record separates a refusal that stood from one an override
replaced, and it names the override in both cases. A replaced refusal is one
line naming the gate, the override that replaced it and the refusal text it
replaced. A refusal that stood from a gate an override covers says which
override did not apply, and a refusal from a gate no override covers names
none.

`src/trading/gate_chain.py` — the two forms a reader reads

```python
OVERRIDE_APPLIED_FORMAT = "{gate} overridden by {override}: {refusal}"
OVERRIDE_NOT_APPLIED_FORMAT = "{message} [override not applied: {overrides}]"
```

| Override | Arms on | Force-passes |
| -------- | ------- | ------------ |
| `band_zone`, a rule of `GateChain.releases` | price inside BB Tolerance on the Target Delta's side, or a late turn's read | on a scrum `ta_bullish`, `trend_hold`, `adx_trend_suppression`, `efficiency_ratio_regime` and `zscore_extremity`; on a fold `tranches_queued`, `ta_bearish` and `zscore_extremity` |
| `band_touch`, a rule of `GateChain.releases` | price at or past the live band on the Target Delta's side, while the band moves within 4.58 times its normal pace | every gate `band_zone` passes on that side, and `zone_timing_scrum` or `zone_timing_fold` |

**The name `tranches_queued` in the `band_zone` row above is overtaken.** It is not edited and not removed.

Now: on a fold, the zone release force-passes the bearish vote gate and the z-score gate alone (`src/trading/gate_chain.py, in ZONE_RELEASED_GATES`).

**Design intention.** At the band extreme, the band position outranks the vote,
and the vote sets only when the trade goes. The release touches neither the
circuit breaker, the hysteresis, the phantom lock nor the higher-timeframe
defer, so those keep their veto.

`src/trading/gate_chain.py` — `ZoneTimingGate.evaluate`, the wait inside the zone

```python
in_zone = ctx.bb_upper_zone if self.side == "scrum" else ctx.bb_lower_zone
if not (ctx.zone_deeper and in_zone):
    return GateResult(passed=True)
```

**The words "the vote sets only when the trade goes" above are overtaken at the
band itself.** They are not edited and not removed.

Now: at the band itself the vote sets nothing, because band_touch passes the
zone timing as well, so the first read at or past the band fires. Neither rule
touches the circuit breaker, the hysteresis, the phantom lock nor the
higher-timeframe defer (`src/trading/gate_chain.py, in GateChain.releases`).

```python
if in_zone:
    rules.append((BAND_ZONE_RELEASE, ZONE_RELEASED_GATES[self._side]))
if ctx.band_touch and not (ctx.band_racing and self._has_band_pace):
    rules.append((BAND_TOUCH_RELEASE, TOUCH_RELEASED_GATES[self._side]))
```

**The words "while the band moves within 4.58 times its normal pace" in the `band_touch` row of the override table above are overtaken on the scrum side.** They are not edited and not removed.

Now: `band_touch` arms on any touch of the upper band on a scrum, however fast the band moves, because the scrum chain holds no band-pace gate. On a fold it arms only while the band moves within 4.58 times its normal pace (`src/trading/gate_chain.py, in GateChain.releases`).

### The trend-hold override

**Functional.** A third override clears the uptrend hold, and it is not a gate
in either chain. It runs in `ScrummingBot.tick` before the chain is built, and
it fires on either of two conditions: the position is at least twice the
scrumming interval away from target in dollars, or Band Travel has raised its
own trigger. When it fires, the bot sells into a sustained uptrend that the
SCRUM holds in sustained uptrend box was set to hold through.

`src/trading/scrumming_bot.py` — the override in `ScrummingBot.tick`

```python
trend_override = abs(delta) >= _interval_usd * 2.0 or band_travel_triggered
if trend_hold and trend_override:
```

| Override | Arms on | What it clears |
| -------- | ------- | -------------- |
| `trend_hold_override` | the delta at twice the scrumming interval in dollars, or the Band Travel trigger | the uptrend hold, before the chain is built |

**Functional.** The operator sees it in three places. The bot log carries a
TREND-HOLD OVERRIDE line naming the trend share, the condition that cleared it
and the dollar figure behind that condition. The per-tick GATES line names TRND
under its overridden clause, so the TRND light paints the landing strip's cyan
rather than the passed green. The gate record carries one entry under
`overrides_applied`, written only when the box was set, so a tick with the box
clear reads apart from a tick the override acted on.

`src/trading/scrumming_bot.py` — the record entry, in `ScrummingBot.tick`

```python
if _trend_hold_cleared_by and _flag_hold_in_uptrend:
    _scrum_replaced.append(
        OVERRIDE_APPLIED_FORMAT.format(
            gate=_GATE_TREND_HOLD,
            override=TREND_HOLD_OVERRIDE,
            refusal=(
                f"trend_hold({trend_strength:.0%}) cleared by "
                f"{_trend_hold_cleared_by}"
            ),
        )
    )
```

**Design intention.** The override stays as it is. A move of twice the interval
is the profit the whole cycle exists to take, and holding it back to wait out a
trend forfeits it. What was missing was the record, not a different rule: the
hold was cleared and no screen said so.

**Functional.** The override is in the live engine alone. The back test and the
paper fleet build their gate inputs from the raw trend reading and never clear
it, so a Simulator tick and a Paper tick hold where a live tick sells. The
checkbox tooltip says so on all three screens.

`src/trading/scrumming_bot.py` — the only module the override is written in

```python
trend_override = abs(delta) >= _interval_usd * 2.0 or band_travel_triggered
```

### Where the armed flag comes from

**Functional.** The gate row's two armed flags are the chain's own verdict. One
chain decides per side, and the row carries that decision and the refusals that
produced it, so a row and a decision cannot disagree. Every refusal the gate row
names is a refusal a gate wrote, including the three indicator gates, which the
row reports under their own names.

`src/trading/scrumming_bot.py` — the row, written in `ScrummingBot.tick`

```python
self._last_gate_state["scrum_armed"] = bool(
    _scrum_chain_result.should_fire
)
self._last_gate_state["scrum_blockers"] = list(_scrum_blockers)
```

### The one effective-flag mapping

**Functional.** Five raw readings become five effective readings through one
function. A cleared require box passes its direction outright; a cleared hold or
defer box drops its block. Four readers call it: the live tick, the Market
Inspector's gate scan, the back test and the paper fleet.

`src/trading/gate_chain.py` — `effective_gate_flags`, the one mapping

```python
return EffectiveGateFlags(
    eff_is_bullish=bool(is_bullish) if require_bullish else True,
    eff_is_bearish=bool(is_bearish) if require_bearish else True,
    eff_trend_hold=bool(trend_hold) if hold_in_uptrend else False,
    eff_htf_blocks_scrum=bool(htf_blocks_scrum) if defer_scrum else False,
    eff_htf_blocks_fold=bool(htf_blocks_fold) if defer_fold else False,
)
```

| Reader | Where it calls the mapping |
| ------ | -------------------------- |
| Live | `src/trading/scrumming_bot.py`, in `ScrummingBot.tick` |
| Market Inspector | `src/trading/ata_gate_scan.py`, in `build_context` |
| Simulator | `src/simulator/back_test.py`, in `tape_context` |
| Paper Trader | `src/paper/paper_run.py`, in `paper_tape_context` |

### Which records name the override

**Functional.** Three records carry the name of the override that replaced a
refusal, one for each data source, and all three write it under the same key.
The key is spelled once, in `OVERRIDES_APPLIED_KEY`.

| Data source | The record | Where the name is written |
| ----------- | ---------- | ------------------------- |
| Live | the gate log row `ScrummingBot.tick` writes | `scrum_fixture.overrides_applied` |
| Paper | the gate row `paper_log.paper_row` writes | `scrum_fixture.overrides_applied` |
| Simulator | the `bot.gate_decision` event `SimBus` emits | `scrum_fixture.overrides_applied` |

**Functional.** The Paper Trader and the Simulator both read one record, the
one the shipped chains are evaluated into. A row where no override acted
carries an empty list; a row where one acted carries one entry per refusal it
replaced. A row that passed outright and a row an override passed therefore
read apart.

`src/simulator/validation.py` — `latch`, the record both of them read

```python
return {
    "scrum_armed": bool(scrum.should_fire),
    "fold_armed": bool(fold.should_fire),
    "scrum_blockers": [message for _name, message in scrum.blocked],
    "fold_blockers": [message for _name, message in fold.blocked],
    "scrum_overrides_applied": [str(one) for one in scrum.overrides_applied],
    "fold_overrides_applied": [str(one) for one in fold.overrides_applied],
}
```

**Not available.** The nineteen gate lights the Simulator's parity comparison
draws read the armed flag and the blocker list alone, so a replaced refusal
still reads there as a plain pass. Its two sides are a recorded row and a
rerun of the same inputs, and a row recorded before the key existed carries
none, so reading the override into those lights would move the parity verdict
on past rows.

**The count "nineteen" in the paragraph above is overtaken.** It is not edited and not removed.

Now: the parity comparison draws eighteen lights, ten scrum and eight fold (`src/simulator/validation.py, in light_states`).

`src/simulator/validation.py` — `light_states`, the four inputs it takes

```python
def light_states(
    scrum_armed: bool,
    fold_armed: bool,
    scrum_blockers: Sequence[str],
    fold_blockers: Sequence[str],
) -> list[dict]:
```

### Reading the chain after the fact

**Not available.** A trade already on the books keeps the reading that was
recorded beside it. Nothing recomputes the direction, the Net, the Conf, the
vote counts, an indicator's own vote or the band position for a past trade, so
a gate row that was never written stays missing.

**One writer.** A gate row reaches `gate.log` only when
`LogManager.log_gate_decision` writes it at the moment the gate decides.

`src/core/logging_engine.py` — the one call that records a decision

```python
def log_gate_decision(
    self,
    exchange: str,
    bot_id: str,
    symbol: str,
    scrum_armed: bool,
    fold_armed: bool,
    scrum_blockers: Optional[list] = None,
    fold_blockers: Optional[list] = None,
```

## 2026-09-24 22:50 - #202 - one admission rule for every panel reading

Four rules read a stored number and they disagreed. A saved flag read as the
number one on the panel and as nothing in the trading package. A 400-digit
saved number ended the panel's refresh, which left one timeframe's label above
the previous reading's numbers.

One rule reads every number now, and it is the trading package's own.

`src/trading/container/config.py` — the one admission rule

```python
def as_finite_float(value) -> Optional[float]:
    if type(value) is float:
        return value if math.isfinite(value) else None
    if type(value) is int and -_FLOAT_SAFE_INT <= value <= _FLOAT_SAFE_INT:
        return float(value)
    return None
```

It answers nothing for a saved flag, for a not-a-number, for either infinity,
for a number written as text and for an integer too large to be a float. It
never raises, so a refusal cannot end a refresh.

**What a refused reading draws.** Each cell says for itself. The panel draws
zero, so a refused Net reads `+0.00`, a refused Conf reads an empty bar at
`0%`, and a refused indicator cell reads its direction beside `0%`.

`src/gui/main_tabs/indicator_panel_surface.py` — the figure a refusal draws

```python
#: What a cell, bar, pillar or tint draws when as_finite_float refuses its reading.
REFUSED_READING: float = 0.0
```

**The words "a refused Conf reads an empty bar at `0%`" above are overtaken.** They are not edited and not removed.

Now: a refused Conf draws the em dash and no bar (`src/gui/main_tabs/indicator_panel_surface.py, in conf_cell`).

```python
read = as_finite_float((tf_data or {}).get("confidence"))
if read is None:
    return absent_cell(HEADER_TOOLTIPS["Conf"])
```

The Qt panel and the React panel now build one cell from one pair of builders,
`indicator_cell_text` and `indicator_cell_colors`, so the two draw the same
text and the same tint from the same reading.

**Three sentences the retired rules carried.** Each is quoted whole, and each
is overtaken by the sentence written under it.

> "One published reading as a float, or `fallback` when it is not one."

Overtaken. That rule read a saved flag as the number one and raised on a saved
integer too large to be a float. `as_finite_float` answers nothing for either,
and `REFUSED_READING` is the figure the panel draws in its place.

> "`value` as a float, or `fallback` when it is not one."

Overtaken, and this sentence stood in two files. Both read either infinity as a
dollar figure. `as_finite_float` answers nothing for either, and
`REFUSED_FIGURE` is the figure a Paper record and a Simulator record draw.

> "The number one market row carries, nothing where it carries no number."

Overtaken. That rule refused a saved flag and still raised on a saved number
too large to be a float. `as_finite_float` refuses both, and
`VOLUME_REFUSED_USD` is the volume a refused pair row sorts by.

## 2026-10-24 - #665 - a gate row carries the panel it was decided on

The gate log is how a past decision is read back. A row held the decision and
none of the numbers behind it, so the reasoning was unrecoverable. A row now
carries one cell per voter, and each cell holds that indicator's direction, its
confidence, its weight and its headline reading.

`src/trading/scrumming/snapshots.py` — the panel a row carries

```python
def _indicator_values(self) -> Optional[dict]:
    summary = getattr(self, "_last_summary", None)
    if summary is None:
        return None
    return _build_panel_snapshot(summary)
```

Both gate emitters pass it, so a fired trade and a refused tick are recorded
the same way. `src/trading/scrumming/snapshots.py, in
_emit_gate_decision_at_fire` writes the fired row, and
`_emit_gate_decision_at_quiet_tick` writes the refused one.

**An absent panel is not a row of zeros.** A tick that computed no panel leaves
the key off its row, so a reader can tell a panel that was never computed from
a panel whose indicators all read zero. `src/core/logging_engine.py, in
log_gate_decision` writes the key only when it is given one.

Three rows read back off a written gate log — one fired, one refused, one with
no panel:

```
trade_action SCRUM    adx BULLISH 0.71 weight 1.4 adx 27.5
                      z_score BEARISH 0.33 weight 0.9 z -1.82
                      kaufman_er NEUTRAL 0.00 weight 1.0 er 0.18
tick_exit gate-chain  the same three cells
tick_exit gate-chain  no indicator key at all, because no panel was computed
```

No gate decision moved. Both scrumming chains were driven over 1024 gate input
sets before and after the change: 32 scrum fires and 32 fold fires on each
side, and 0 of 1024 whole decisions differ.

## 2026-10-25 - #665 - the consolidation figure is declared once

Row 280. Landing Strip detection asks whether a Heikin-Ashi body is tight. The
figure it compares against is three percentage points of the candle's own
high-low range, and that figure was written in five places: the detector's own
parameter, a number typed at the live tick, a second number typed at initial
entry, a named copy in the gate scan, and a third named copy in the Simulator.

No control writes this figure. It is not an operator setting, and the Product
Manual named it under no spelling before this entry.

One declaration now serves every caller, and it sits beside the detector that
reads it.

`src/trading/indicators/bb_proximity.py, in detect_bb_proximity`

```python
CONSOLIDATION_THRESHOLD_PCT: float = 3.0


def detect_bb_proximity(
    candles: list[Candle],
    tolerance_pct: float = 1.0,
    consolidation_threshold: float = CONSOLIDATION_THRESHOLD_PCT,
    min_pattern_candles: int = 2,
```

Four callers read that one name. The live tick and the initial entry are the two
that reach real money.

```
src/trading/scrumming_bot.py, in tick
src/trading/scrumming/tick_phases.py, in _first_buy_read
src/trading/ata_spm.py, in proximity_of
src/simulator/validation.py, in bb_reading
```

The last of the four is read by the Paper build, the Simulator and the back
test, so Live, Paper and the Simulator now ask the same question of a candle.

Driven on one 222-candle tape, the reading is unchanged. The declaration was
then moved to a figure nothing uses and all four callers followed it together,
while the detector's other two opening figures did not move.

```
figure 3.0, the declaration
  gate scan reading     landing strip upper, 10 candles, strength 1.0000
  Simulator reading     landing strip upper, 10 candles, strength 1.0000

the one declaration moved 3.0 -> 0.77
  gate scan reading     no landing strip, 0 candles, strength 0.0000
  Simulator reading     no landing strip, 0 candles, strength 0.0000
  pattern candles       2      unmoved
  band tolerance        1.0    unmoved
```

Before the change the same move reached the detector's own parameter alone, and
all four callers kept reading three, because each passed its own copy. The file
is byte identical after the move was put back.
