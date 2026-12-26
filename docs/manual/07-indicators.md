# Indicator Voting Panel

This panel shows the readings for each of the 12 as well the collated indices and confidence score.

TF Lock - To be re-evaluated.

Now: the panel holds no TF Lock control. The phantom settings sit on the Phantom Bots tab, and its lock row names the timeframe of the lock that holds the bot (`src/gui/main_tabs/phantom_bots_tab_surface.py, in LOCKED_TEXT_FORMAT`). [The phantom lock](05-novel-concepts.md#the-phantom-lock) states what the lock holds.

A tick that returns before the gate flags reads no lock (`src/trading/scrumming_bot.py, in ScrummingBot._refresh_phantom_lock`). With several locks active, the bot takes the timeframe of the highest-ranked one (`src/trading/phantom_balance.py, in TimeframeCoordinator.active_lock_timeframe`).

Live reads the lock on both chains, and so does a Back Test, which runs Live's bot. Paper, a Portfolio Battery walk and the Market Inspector scan build both midline flags with no lock (`src/trading/ata_gate_scan.py, in PHANTOM_LOCKED`). The Simulator's replay of a Live record takes the lock from the record's scrum flag and applies it to both sides, so a replayed record answers what Live answered.

`src/simulator/validation.py, in rerun_context`

```python
scrum_ok=not locked,
fold_ok_midline=not locked,
```

Bot - Drop down menu for selecting which bot’s TA signals are displayed.

The list refills every tick with one entry per accumulation bot, and it opens on a placeholder until one is chosen. Choosing a bot is what makes the twelve columns below read anything at all. Each entry is the bot's pair alone. A pair's second and later bots add their rank to the pair, in the format `{symbol} #{rank}`, in the order the list holds them. Each entry sits centred in its field, in the closed selector and in the open list.

The right end of the panel header holds the privacy dot, an arrow to the previous bot, the selector and an arrow to the next bot (`src/gui/indicator_panel.py, in IndicatorVotingPanel._setup_ui`).

`src/gui/main_tabs/indicator_panel_surface.py, in selector_labels`

```python
symbol = str(status.get("symbol") or DEFAULT_SYMBOL_TEXT)
rank = ranks.get(symbol, 0) + 1
label = (
    symbol
    if rank == 1
    else SELECTOR_REPEAT_FORMAT.format(symbol=symbol, rank=rank)
)
```

TF - Timeframe for the selected bot.

One row per timeframe, each row a separate verdict from the same twelve voters. The rows are the bot's own timeframe and any phantom timeframes it runs, shortest first. Every row is settled before any is drawn, so the grid holds the timeframes the fed reading holds and no others. A value a row cannot read draws the em dash in that row's own cell, so a refusal never leaves a row carrying the previous reading's numbers. The vote counts sum through the same admission step, and a lock field the panel cannot read draws the em dash. The Paper and Simulator panels draw their rows and their aggregate cells through the same functions.

`src/gui/main_tabs/indicator_panel_surface.py, in timeframe_rows`

```python
for timeframe in ordered_timeframes(summary):
    reading = summary.get(timeframe)
    reading = reading if isinstance(reading, dict) else {}
    built.append(
        {
            "timeframe": str(timeframe),
            "reading": reading,
            "signals": signals_by_indicator(reading),
        }
    )
```

BB - Bollinger Bands - https://en.wikipedia.org/wiki/Bollinger_Bands

In Acervator, Bollinger Bands are used as the thresholds or boundaries at which trades are allowed to fire. Multiple market structure pieces are intertwined with our readings of the bands such as Landing Strip Detection (Heikin-Aishii Candle Consolidation Pattern) and Minimum Opposing Trade Distance. From a tactical standpoint, these represent the area or zone through which an investment position is passing.

The cell prints a direction arrow and a confidence percentage. Direction comes from the band position alone: under 0.15 or under 0.35 votes bullish, over 0.85 or over 0.65 votes bearish, and anything between the two middle figures votes neutral. [Bollinger Bands](#bollinger-bands) carries the formula.

`src/trading/indicators/bollinger.py, in BollingerBands.compute`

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

The cell prints an arrow and a percentage. The vote follows the upward line against the downward one: a crossover first, then the side the upward line stands on, by a gap of any size. Either line at or above 1.30 caps the vote's confidence at 0.45 and leaves the direction alone. [Vortex Indicator](#vortex-indicator) carries the formula.

`src/trading/indicators/vortex.py, in VortexIndicator.compute`

```python
bullish_cross = prev_sep <= 0 and separation > 0
bearish_cross = prev_sep >= 0 and separation < 0
```

MACD - Moving Average Convergence Divergence - https://en.wikipedia.org/wiki/MACD

This is one of the oscillators used and, with it, we are looking for “top of the hill” formations in either polarity and these, under optimum conditions, will align with Bollinger Band thresholds being hit. Keep in mind that I do not approach any of these indicators from a mathematical standpoint as I am a purely visual trader without a quant or certified technical analysis background.

The cell prints an arrow and a percentage. A signal-line crossover decides the vote first. Failing that, a histogram growing away from zero votes with its own sign, and a histogram merely on one side of zero votes the same way with less conviction. On the first bar of a new histogram colour, the vote reads a momentum reversal, inside the BB Tolerance zone and outside it (`src/trading/vote_boost.py, in colour_turn_signals`). [MACD](#macd) carries the formula and the turn.

`src/trading/indicators/macd.py, in MACD.compute`

```python
if prev_macd <= prev_signal and curr_macd > curr_signal:
    direction = SignalDirection.BULLISH
```

SRsi - Stochastic RSI - https://en.wikipedia.org/wiki/Stochastic_oscillator

Our second oscillator and, like the vortex indicator, we are looking at initial maximizing or prolonged periods of saturation of the signal at either polarity and this will, under optimum conditions, align with other indicators to trigger a trade.

The cell prints an arrow and a percentage. A crossover of the two smoothed lines decides the vote first, and how deep in the range it happens sets the confidence: a bullish cross under 20 scores 0.8, under 50 scores 0.5, and a cross higher up scores 0.25. With no crossover, %K under 20 votes bullish and %K over 80 votes bearish. [Stochastic RSI](#stochastic-rsi) carries the formula.

`src/trading/indicators/stochastic_rsi.py, in StochasticRSI.compute`

```python
if prev_k <= prev_d and k > d:
    crossover = "bullish"
    if k < OVERSOLD_K:
        direction = SignalDirection.BULLISH
        confidence = 0.8
```

Ichi - Ichimoku Cloud - https://en.wikipedia.org/wiki/Ichimoku_Kink%C5%8D_Hy%C5%8D

This particular indicator is one of the few ‘predicative’ indicators. In Acervator, we are focused on its additional ability to strengthen market reversal zone detection which is where we prefer to shave off or fold in funds.

The cell prints an arrow and a percentage. Several cloud readings add into one score, and only a score past 0.08 either way casts a vote. The score doubles as the confidence. [Ichimoku Cloud](#ichimoku-cloud) carries the formula.

`src/trading/indicators/ichimoku.py, in IchimokuCloud.compute`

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

The cell prints a signed figure to two decimals, in the Net pillar's colour. It is the weighted bullish total less the weighted bearish total, and an abstaining voter adds nothing to either side. [Net, Comp and Conf](#net-comp-and-conf) carries the arithmetic.

`src/gui/main_tabs/indicator_panel_surface.py, in net_cell`

```python
read = as_finite_float((tf_data or {}).get("net_score"))
if read is None:
    return absent_cell(HEADER_TOOLTIPS["Net"])
return {
    "text": NET_FORMAT.format(value=read),
    "text_color": net_reading(tf_data).color,
    "tooltip": HEADER_TOOLTIPS["Net"],
}
```

Comp - Composite TF panel index provided by the highest TF Phantom Bot that is active. Phantom bots are still in active development so any related features are not yet working.

Now: Comp blends the bot's own Net with the Net of its active phantom timeframe, the highest one it holds. The bot's Net weighs its timeframe rank, and the phantom's Net weighs its rank times its confidence. A phantom under 0.30 confidence adds nothing, so Comp equals Net, and a phantom at or below the bot's own timeframe is left out and named in the cell's tool tip (`src/gui/main_window.py, in MainWindow._refresh_dashboard`).

The cell prints a signed figure to two decimals, and an em dash on a row that carries no composite figure. The Market Inspector scan computes Comp by the same rule (`src/trading/ata_gate_scan.py, in composite_net`). [Net, Comp and Conf](#net-comp-and-conf) carries the arithmetic.

`src/gui/main_window.py, in MainWindow._refresh_dashboard`

```python
num = parent_net * max(1, _tf_rank(tf))
den = max(1, _tf_rank(tf))
for p_tf, p_data in (pmulti or {}).items():
    if p_tf == tf:
        continue
    p_rank = _tf_rank(p_tf)
    if p_rank <= _tf_rank(tf):
        skipped.append(p_tf)
        continue
    p_conf = float(
        p_data.get("confidence", 0) or 0
    )
    if p_conf < 0.30:
        continue
    p_net = float(
        p_data.get("net_score", 0) or 0
    )
    num += p_net * p_rank * p_conf
    den += p_rank * p_conf
```

Conf - Confidence reading for the panel.

This is the ‘breadth’ of agreement between all 12 indicators.

The cell draws two lines. The first line is a painted bar across the whole cell, and the second line prints the percentage. The bar fills the percent the figure prints, to the nearest pixel, so a confidence of 0.13 fills 13% of the cell. The bar and the figure take the Conf pillar's colour: the gradient at the confidence, signed by the panel's direction. A row with no vote draws its figure and no bar.

`src/gui/main_tabs/indicator_panel_surface.py, in conf_cell`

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

In the Qt build the table's cell painter draws the bar on the cell's first line and the figure on its second (`src/gui/widgets/conf_cell_bar.py, in paint_conf_cell`). Each React page draws the same bar as a track with a fill at the printed percent. The Market Inspector's grid prints a ten-block bar before its figure and paints no bar (`src/gui/main_tabs/indicator_panel_surface.py, in conf_block_cell`).

Sling - CM (Chris Moody) Slingshot -

https://www.tradingview.com/script/GE7tSQK1-CM-Sling-Shot-System/

Another excellent indicator for reversal detection and here it adds to our laser precision detection of such zones and structures.

The cell prints an arrow and a percentage. A squeeze breaking either way votes first, and a band snapback votes when no squeeze is breaking. [Slingshot](#slingshot) carries the formula and the attribution, which is shared between three authors rather than one.

`src/trading/indicators/slingshot.py, in SlingshotIndicator.compute`

```python
if squeeze_bull:
    direction = SignalDirection.BULLISH
    confidence = squeeze_conf
    active_type = "squeeze_bull"
```

ADX - https://en.wikipedia.org/wiki/Average_directional_movement_index

This is a trend strength indicator but, as with the other indicators, we are using it to detect reversal by way of signal decreasing.

The cell prints the raw ADX value, 0 to 100, not a percentage. Below 20 the cell reads Rng and the figure, with no arrow. The vote itself is decided by which directional line is on top, at any ADX, so a ranging market casts a directional vote even though the cell shows no arrow. [ADX and DMI](#adx-and-dmi) carries the formula.

`src/trading/indicators/adx.py, in ADXIndicator.compute`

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

The cell prints an arrow and a percentage. The vote is simply which side of the sticky band the price closed on, so this voter is never neutral once it reads at all. A band that has fallen to zero makes it abstain instead. [Supertrend](#supertrend) carries the formula.

`src/trading/indicators/supertrend.py, in SupertrendIndicator.compute`

```python
direction = SignalDirection.BULLISH if curr_bull else SignalDirection.BEARISH
```

ZSc - Z Score - https://www.tradingview.com/script/KSMvIkvh-Z-Score-Predictive-Zones-AlgoPoint/

Our current indicator is the basic or classic Z Score indicator but this will be upgraded. But, as before, we are after more data to confirm reversals.

Now: the indicator carries the upgrade, the Z-Score Predictive Zones method of the page above. It votes on the close against the zone prices its turns project (`src/trading/indicators/zscore.py, in ZScoreIndicator.compute`). Each chart remembers the newest 25 turns of the volume-smoothed score on each side (`src/trading/indicators/zscore.py, in ChartTurns`). It keeps them from read to read, across a stop and through a restart.

The cell prints the smoothed z-value, signed, to one decimal, not a percentage (`src/gui/main_tabs/indicator_panel_surface.py, in indicator_cell_text`). Past a zone price the close votes strong and contrarian, bearish above and bullish below, with more confidence the farther past it is (`src/trading/indicators/zscore.py, in ZScoreIndicator.compute`).

Until a turn is remembered on a side, that side's level is the threshold, 1.5 deviations (`src/trading/indicators/zscore.py, in REVERSAL_THRESHOLD`). Past the threshold's own price and short of the zone price, the close votes the same way at a fixed 0.25 confidence, and inside it the indicator casts no vote (`src/trading/indicators/zscore.py, in ZScoreIndicator.compute`).

Each level also projects back into a price, the upper and lower zone the ATA-SMP sentence names (`src/trading/ata_spm.py, in READINGS`). [Z-Score](#z-score) carries the formula.

`src/trading/indicators/zscore.py, in ZScoreIndicator.compute`

```python
if in_resistance:
    direction = SignalDirection.BEARISH
    confidence = max(0.0, min(1.0, (z_raw - target_z_high) / 2.0 + 0.5))
elif in_support:
    direction = SignalDirection.BULLISH
    confidence = max(0.0, min(1.0, (target_z_low - z_raw) / 2.0 + 0.5))
elif past_threshold_high:
    direction = SignalDirection.BEARISH
    confidence = 0.25
elif past_threshold_low:
    direction = SignalDirection.BULLISH
    confidence = 0.25
else:
    direction = SignalDirection.NEUTRAL
    confidence = 0.0
```

KER -

Kaufman Efficiency Ratio. It measures how much of the distance the price
travelled became progress in one direction. A reading near 1.0 is a straight
move and a reading near 0.0 is noise. A low ratio marks the market Acervator
prefers. The Efficiency Ratio Regime gate refuses a SCRUM or a FOLD at 0.70
and above, and refuses one again at 0.05 and below.

Code: `src/trading/gate_chain.py, in EfficiencyRatioRegimeGate`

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

**Functional.** One weight map names the twelve indicators that vote, and one method builds exactly those twelve from it. The engine builds the list once, runs it in order on every tick, and builds it afresh when the weights change. "Candles needed" in the table below is the tape length each indicator wants before it will read anything. Give it less and it abstains outright rather than guessing.

`src/trading/ta_engine.py, in VotingEngine._create_indicators`

```python
def _create_indicators(self) -> list:
    """One indicator per DEFAULT_WEIGHTS key, in that order, at its weight.

    An absent key falls back to the DEFAULT_WEIGHTS figure, so this method
    holds no second copy of the twelve.
    """
    return [
        INDICATOR_CLASSES[name](weight=self.weights.get(name, default))
        for name, default in DEFAULT_WEIGHTS.items()
    ]
```

**Design intention.** The default weights rank the voters by how much they are trusted. MACD is heaviest at 1.2 and Ichimoku next at 1.1. RSI and Volume are lightest at 0.8, RSI because it overlaps the Stochastic RSI and Volume because it is meant to confirm rather than lead. Hand the engine a different map and the panel retunes without an indicator being touched (`src/trading/ta_engine.py, in VotingEngine.set_weights`).

| Panel column | Voter | Weight | Module under `src/trading/indicators/` | Candles needed |
| ------------ | ----- | ------ | -------------------------------------- | --------------- |
| BB | `bollinger_bands` | 1.0 | `bollinger.py` | 20 |
| VTX | `vortex` | 0.9 | `vortex.py` | 15 |
| MACD | `macd` | 1.2 | `macd.py` | 35 |
| SRsi | `stochastic_rsi` | 1.0 | `stochastic_rsi.py` | 36 |
| Ichi | `ichimoku` | 1.1 | `ichimoku.py` | 79 |
| Vol | `volume` | 0.8 | `volume.py` | 25 |
| Sling | `slingshot` | 1.0 | `slingshot.py` | 52 |
| ADX | `adx` | 1.0 | `adx.py` | 28 |
| STrd | `supertrend` | 1.0 | `supertrend.py` | 12 |
| ZSc | `zscore` | 0.9 | `zscore.py` | 145 |
| KER | `kaufman_er` | 1.0 | `kaufman_er.py` | 12 |
| RSI | `rsi` | 0.8 | `rsi.py` | 15 |

**Functional.** The indicator folder holds 21 modules, not 12. Nine of them cast no vote. Three carry the shared maths, the exact tie order and the signal vocabulary. Three are measurements other code reads. Three are structural detectors: the Market Inspector reads the three-layer Landing Strip, and nothing calls the FVG or the MACD taper detector. Twelve is the count of voters, and twelve is the right count.

```
shared        exact_quotes.py, helpers.py, types.py
measurements  atr.py, bb_proximity.py, heikin_ashi.py
detectors     fvg.py, landing_strip.py, macd_taper.py
```

Three more detectors are kept outside the program, and nothing calls them. Bollinger's W-bottom and M-top were replayed in their published form, each releasing its own side of the chain. Every bot ended both windows with the units the shipped chains leave it, so neither reaches a trade.

Code: `unreached/trading/indicators/w_bottom.py, in detect_w_bottom`; `unreached/trading/indicators/m_top.py, in detect_m_top`

Wyckoff's spring and its mirror, the upthrust, were replayed the same way, with the same result. The module the code named a spring held a band position under 0.20, a lower Landing Strip and an On-Balance Volume divergence, and none of the three is part of Wyckoff's spring.

Code: `unreached/trading/indicators/spring.py, in detect_volume_confirmed_spring`

**Design intention.** One module holds one indicator, and a module that casts no vote lives here too so the voters can read it. The engine imports each indicator class or detector function by name from its own module. Every module reads the shared helpers and types. ADX, Volume and Supertrend read the exact tie order as well. Beside those, the band proximity and landing strip modules read the Heikin-Ashi measurement. No voter imports another voter.

## Indicator formulae

Each block below carries the published formula for reference, then the code that computes it, then what the code does and what the reading is meant to give the platform. The operator's own reading of each indicator opens this part and is not repeated here.

Every indicator computes its own maths from candles alone. No voter borrows another voter's arithmetic, and the module layout in [The twelve voters](#the-twelve-voters) holds that rule.

Where the code departs from the published formula, the code is the defect. [Departures](#departures-from-the-published-maths) states what remains.

### Shared terms

Every formula below uses these. Four live in the shared helpers, the tie order lives in the exact quotes module, and each module that smooths by Wilder's rule writes that recursion itself.

Code: `src/trading/indicators/helpers.py`; `src/trading/indicators/exact_quotes.py, in quote_sign`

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
order(a, b)   -1, 0 or 1 as one sum of quoted prices is below,   quote_sign
              equal to or above another, in unrounded decimals
```

**Functional.** True Range gives one bar per candle. The first bar is simply high minus low, because the other two ways of measuring it need a previous close and the first bar has none. Each indicator then takes the slice its own formula covers. ATR and Supertrend take the whole series. ADX and Vortex drop the first bar, because directional movement needs a bar before it. The moving average helper answers nothing at all below its seed, rather than zero, so reading it too early fails loudly instead of returning a plausible wrong number.

`src/trading/indicators/helpers.py, in _true_range`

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

**Design intention.** One definition per shared term, held in one place, so five indicators cannot quietly drift apart on the same arithmetic. Slingshot is the one deliberate exception. It computes its own true range, and its first bar agrees with this one (`src/trading/indicators/slingshot.py, in SlingshotIndicator._bars`).

**Ties.** Some published formulas compare two moves, or two values worked out from prices. Each such comparison here runs on the decimals the venue quoted, never on their binary floats. Each price reads back as its shortest decimal, which is the quote itself. Those decimals add and subtract without rounding. A tie then reads as the formula states it, on an asset worth four figures and on one worth a few millionths of a dollar.

Code: `src/trading/indicators/exact_quotes.py, in quote_sign`

```python
with exact_context():
    gap = sum(map(quoted, plus), Decimal(0)) - sum(map(quoted, minus), Decimal(0))
return (gap > 0) - (gap < 0)
```

**Design intention.** One module reads every such tie, so binary rounding gives no tie to either side, on a sale or on a buy. ADX, the Money Flow Index and the close location order their two values through it. Supertrend works its bands out in the same unrounded decimals. RSI and On-Balance Volume compare two closes as the venue sent them, and that comparison is exact already.

Code: `src/trading/indicators/rsi.py, in RSIIndicator.lines`; `src/trading/indicators/volume.py, in VolumeAnalysis._obv`

### Bollinger Bands

Published formula, for reference:

```
Middle    = SMA(close, 20)
Upper     = Middle + 2.0 * sigma(close, 20)
Lower     = Middle - 2.0 * sigma(close, 20)
%B        = (close - Lower) / (Upper - Lower)
BandWidth = (Upper - Lower) / Middle
```

**Functional.** The vote is a reading of where the last close sits between the two bands. Zero is the lower band, one is the upper, and the panel and the gates both call that number the band position. A second method returns all three bands for every candle so a chart can draw them, and answers nothing for the first nineteen. Give it fewer than twenty closes, or a window with no range at all, and it abstains.

`src/trading/indicators/bollinger.py, in BollingerBands.compute`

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

**Design intention.** The bands are the boundary a trade fires at. That is the operator's own reading. The panel's Bollinger reading decides the BB Tolerance zone that the band gate, the FIRE ramp and the zone release read, so this reading has more reach into a trade decision than any other voter (`src/trading/indicators/bb_proximity.py, in panel_band`).

### Vortex Indicator

Published formula, for reference:

```
VM+_t = |H_t - L_(t-1)|
VM-_t = |L_t - H_(t-1)|
VI+   = sum(VM+, 14) / sum(TR, 14)
VI-   = sum(VM-, 14) / sum(TR, 14)
```

**Functional.** Three totals are taken over each fourteen-bar window: upward movement, downward movement, and true range. A window whose true range totals zero, which is what a halted market gives, is skipped rather than divided by (`src/trading/indicators/vortex.py, in VortexIndicator.window_sums`). The two movement totals are then divided by the true-range total, so both lines are dimensionless and 1.0 is dead parity.

`src/trading/indicators/vortex.py, in VortexIndicator.lines`

```python
plus_series[i] = sum_vp / sum_tr_window
minus_series[i] = sum_vm / sum_tr_window
```

**Design intention.** The operator uses the Vortex to catch a reversal early, and watches for the signal to saturate at one polarity or the other. The vote follows the two published lines, and nothing overwrites the direction once the crossover has decided. The reading publishes both lines, the gap between them and each line's ceiling and floor flags beside the vote (`src/trading/indicators/vortex.py, in VortexIndicator.compute`).

Between crossovers the vote takes the side the upward line stands on, as Botes and Siepman read the trend, and no gap is needed. The 1.30 ceiling and the 0.70 floor are the code's own levels, the same on both lines. The 0.90 and 1.10 levels StockCharts reads are not used. The converging flag reads a gap that is narrower than on the bar before.

Code: `src/trading/indicators/vortex.py, in VortexIndicator.compute`

```python
elif separation > 0.0:
    direction = SignalDirection.BULLISH
    confidence = max(0.0, min(0.6, abs(separation) * 2))
elif separation < 0.0:
    direction = SignalDirection.BEARISH
    confidence = max(0.0, min(0.6, abs(separation) * 2))

if vip_at_ceiling or vim_at_ceiling:
    confidence = max(0.0, min(confidence, 0.45))
```

Inside the BB Tolerance zone, the zone timing reads the line of the move at its ceiling as the turn: the downward line at the lower band, the upward line at the upper band (`src/trading/indicators/vortex.py, in reversal_reading`).

### MACD

Published formula, for reference:

```
MACD Line = EMA(close, 12) - EMA(close, 26)
Signal    = EMA(MACD Line, 9)
Histogram = MACD Line - Signal
```

**Functional.** One method builds all three series, and the vote reads the newest bars of them. What you are looking at is the gap between a fast and a slow average of the price, and how quickly that gap is changing. The signal line is an average of the MACD line rather than of the candles, so its first real value does not arrive until 33 bars into the tape. A series with a hole in the middle raises rather than being handed on.

`src/trading/indicators/macd.py, in MACD._lines`

```python
ema_fast = _ema(closes, self.fast)
ema_slow = _ema(closes, self.slow)
macd_line: _Line = [
    None if (f is None or s is None) else f - s
    for f, s in zip(ema_fast, ema_slow)
]
```

**Design intention.** The operator watches for a top-of-the-hill shape in either polarity, timed against a Bollinger band threshold. The histogram is the series that shape reads from, and the vote reads its newest bars, so a turn is caught on the bar it happens rather than a bar later.

The confidence divides the histogram by a share of the last close: 0.1% of it for a crossover and 0.2% for momentum. The same crossover therefore scores the same on a four-figure asset and on one worth a few millionths of a dollar. A close of zero leaves nothing to divide by, and the indicator abstains on that bar (`src/trading/indicators/macd.py, in MACD.compute`). The bound on the reading requires the histogram to equal the MACD line less the signal line exactly (`src/trading/ta_invariants.py, in INDICATORS`).

The vote names the colour of the last bar and of the bar before it. A colour is rising or falling, above or below zero. A bar at zero counts as above zero, and a bar equal to the bar before it counts as falling (`src/trading/indicators/macd.py, in histogram_colour`). Where the two colours differ, the last bar is a momentum reversal: bullish when it rises and bearish when it falls (`src/trading/indicators/macd.py, in colour_turn`).

On that bar every gate reads the MACD's vote turned the reversal's way, inside the BB Tolerance zone and outside it. Its confidence is the larger of two figures: the MACD's own confidence that way, and how near price stands to the band on the reversal's side (`src/trading/vote_boost.py, in colour_turn_signals`). That nearness is the band position, 1.0 at or past the band and 0.0 at the far band (`src/trading/vote_boost.py, in turn_proximity`). The three MACD lines do not change. The Minimum Opposing Trade Distance and every other safety hold can hold the trade.

Inside the BB Tolerance zone, the zone timing reads a histogram that turns back toward zero as the turn: rising below zero at the lower band, falling above zero at the upper band (`src/trading/indicators/macd.py, in reversal_reading`).

### Stochastic RSI

Published formula, for reference:

```
StochRSI = (RSI - min(RSI, 14)) / (max(RSI, 14) - min(RSI, 14))
%K       = SMA(StochRSI * 100, 3)
%D       = SMA(%K, 3)
```

**Functional.** The module runs Wilder's recursion over the closes to build its own RSI series (`src/trading/indicators/stochastic_rsi.py, in StochasticRSI.rsi_values`). It then places each RSI value inside its own fourteen-value range, and the vote reads the crossover of the two smoothed lines. The result saturates at 0 and at 100 far more often than plain RSI does, and that saturation is what the panel is watching for. A window whose RSI never moved is caught before the division, and the vote abstains on it rather than dividing by that spread.

`src/trading/indicators/stochastic_rsi.py, in StochasticRSI.stoch_ratios`

```python
window = rsi_values[i - self.stoch_period + 1 : i + 1]
low = min(window)
ratios.append((rsi_values[i] - low) / (max(window) - low))
```

**Design intention.** This is the operator's second oscillator, and he looks for a long run at one polarity to line up with the other voters. Rescaling RSI against its own recent range is what makes those runs stand out at all. A window that never moved is reported as flat rather than hidden, so the caller can tell a real zero from a market that stood still.

The vote reads Chande and Kroll's levels. %K under 20 is oversold, %K over 80 is overbought, and 50 is the centerline that grades a crossover. The saturated readings under 15 and over 85 are the code's own levels, inside those zones, and each mirrors the other.

Code: `src/trading/indicators/stochastic_rsi.py, in OVERSOLD_K`

```python
#: %K under this reads oversold, Chande and Kroll's 0.20.
OVERSOLD_K = 20.0

#: %K over this reads overbought, Chande and Kroll's 0.80.
OVERBOUGHT_K = 80.0

#: %K's centerline, Chande and Kroll's 0.50.
CENTERLINE_K = 50.0
```

Inside the BB Tolerance zone, the zone timing reads %K saturated at that band as the turn, whatever the crossover says: under 15 at the lower band, over 85 at the upper band. The vote reads the same two lines when no crossover decides it (`src/trading/indicators/stochastic_rsi.py, in reversal_reading`).

### Ichimoku Cloud

Published formula, for reference:

```
Tenkan   = (highest high 9  + lowest low 9)  / 2
Kijun    = (highest high 26 + lowest low 26) / 2
Senkou A = (Tenkan + Kijun) / 2        plotted 26 bars forward
Senkou B = (highest high 52 + lowest low 52) / 2   plotted 26 forward
Chikou   = close                       plotted 26 bars back
```

**Functional.** Every line here is a midpoint: the highest high and the lowest low of a window, averaged. Five values come back for each candle. Two of them draw the cloud twenty-six bars ahead of the last candle, and that is the only forward-looking reading anywhere in the panel. The lines are returned at their own bar, so the twenty-six bar shift belongs to whatever draws them.

`src/trading/indicators/ichimoku.py, in IchimokuCloud.lines`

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

**Design intention.** The operator calls this one of the few predictive indicators and uses it to sharpen reversal-zone detection. The forward cloud is the half of the indicator that does that work. A window that has not closed answers nothing rather than zero, so an unfinished cloud can never be mistaken for a flat one (`src/trading/indicators/ichimoku.py, in IchimokuCloud._span_mid`).

The cloud thickness divides by the price bare. Every candle reaching this point has already been refused unless its price is above zero, so the division needs no guard of its own. The reading names where price sits against the cloud, inside, above or below, from one expression (`src/trading/indicators/ichimoku.py, in IchimokuCloud.compute`).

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

**Functional.** The Volume column is the one voter the operator does not describe in his list above, so this is its only description in the manual. Three published measures are computed separately and scored together. The vote answers one question: does the volume traded agree with the direction the price moved. A price low that On-Balance Volume refuses to match is the divergence this module scores highest.

The Money Flow Index uses Quong and Soudack's second published form, 100 times the positive flow over the sum of both flows. It gives the same number as the form above, and it answers 100 where every falling bar traded nothing. Where the window credits neither flow, the index has no reading and the column abstains on that bar. The test compares the total flow against zero: money flow is a price times a volume and carries no fixed scale, so only an exact zero can stand as the test.

`src/trading/indicators/volume.py, in VolumeAnalysis._mfi`

```python
total_mf = pos_mf + neg_mf
if total_mf <= 0.0:
    return math.nan
return 100.0 * (pos_mf / total_mf)
```

A bar's money flow counts as positive when its typical price rose and as negative when it fell. A typical price that did not change counts on neither side, as Quong and Soudack state. The module compares the two typical prices through the quoted sums of each bar's high, low and close, so a tie stays a tie at every price scale.

Code: `src/trading/indicators/volume.py, in VolumeAnalysis._mfi`

```python
flow = quote_sign(
    (now.high, now.low, now.close), (before.high, before.low, before.close)
)
if flow > 0:
    pos_mf += mf
elif flow < 0:
    neg_mf += mf
```

The close location reads +1 at the bar's high and -1 at its low. A close on the exact middle of the bar reads 0, neither accumulation nor distribution, and so does a bar with no range. Chaikin Money Flow and the A/D line both read this one value.

Code: `src/trading/indicators/volume.py, in VolumeAnalysis._close_location`

```python
high, low, close = candle.high, candle.low, candle.close
if high - low <= 0 or quote_sign((close, close), (high, low)) == 0:
    return 0.0
return ((close - low) - (high - close)) / (high - low)
```

A candle the venue sent with no volume keeps its prices for every price reading, and this module reads only the candles after it (`src/trading/indicators/types.py, in reported_volume_run`). On-Balance Volume and A/D are running totals whose starting level is arbitrary, so they start afresh after that candle. The Money Flow Index, Chaikin Money Flow and the volume ratio need every volume in their windows, so the module abstains until enough candles follow it.

The score adds one term per reading, and each term has its twin on the other side of the market, as Wyckoff states both. A volume spike on a red bar that closes above the bar before is the selling climax, and it adds 0.20. A spike on a green bar that closes below the bar before is the buying climax, and it takes 0.20 off. A quiet green bar while On-Balance Volume trends up is a weak rally and takes 0.08 off. A quiet red bar while it trends down is a weak decline and adds 0.08.

Code: `src/trading/indicators/volume.py, in VolumeAnalysis.compute`

```python
capitulation = is_spike and candle_dn and obv_accel
buying_climax = is_spike and candle_up and obv_decel

weak_rally = candle_up and is_low and obv_rising
weak_decline = candle_dn and is_low and obv_falling
```

A bar that closes at its open is neither colour. A close equal to the close before moves On-Balance Volume neither way, so it confirms neither side. Two equal On-Balance Volume averages vote neither way.

A divergence that holds at both ends of the range reads neither side. Its one-percent margin is a share of the On-Balance Volume mark's size, so a mark below zero reads as one above zero does.

Code: `src/trading/indicators/volume.py, in VolumeAnalysis._detect_divergence`

```python
bullish = price_near_low and ind_higher
bearish = price_near_high and ind_lower
if bullish == bearish:
    return "none"
return "bullish" if bullish else "bearish"
```

**Design intention.** Volume confirms or contradicts the other eleven. It does not lead them, and its light weight is that intention written down (`src/trading/ta_engine.py, in DEFAULT_WEIGHTS`).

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

**Functional.** The squeeze is on while the Bollinger band sits entirely inside the Keltner Channel. When it opens again, a fitted momentum line gives the sign of the release, and that sign is the vote.

`src/trading/indicators/slingshot.py, in SlingshotIndicator._bars`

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

**Design intention.** The operator wants a precise reading of a reversal zone, and he names Chris Moody's Slingshot system as the source. The code does not implement that system. What is in the module is John Carter's TTM Squeeze, with Bollinger's own rules 6 and 8 for the snapback. Moody's method is an EMA trend and pullback with no band, no channel and no squeeze at all. The class says so itself, in its own docstring. The column keeps the name he gave it, and the name and the code are two different indicators.

In development. Which of the two indicators the column should hold is the operator's decision, not a coding one, so nothing is proposed here.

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

**Functional.** One smoothing recursion carries every line in this indicator. The reading tells you how committed a move is, and says nothing about which way it points. Below 20 the market is ranging. Above 35 it is trending hard. The ADX first exists at bar 28: fourteen bars seed the smoothing, and fourteen DX values seed the ADX. The indicator abstains under 28 bars, and when its smoothed true range is not above zero, so a market that moved at all gets a vote however little the asset costs (`src/trading/indicators/adx.py, in ADXIndicator.compute`). The rising and falling flags compare the last ADX with the ADX before it, never with the padding the smoothing writes ahead of its first real value.

`src/trading/indicators/adx.py, in ADXIndicator._wilder_smooth`

```python
if len(values) < period:
    return [0.0] * len(values)
result = [0.0] * (period - 1)
result.append(sum(values[:period]) / period)
for v in values[period:]:
    result.append((result[-1] * (period - 1) + v) / period)
return result
```

Wilder gives a move that ties up and down to neither side. When a bar's up move equals its down move, both +DM and -DM read 0 for that bar, at every price scale. Where both moves rise, the order comes from the quoted sum of the bar's high and low against the same sum one bar before. Where only one move rises, its sign alone decides, and that sign is exact.

Code: `src/trading/indicators/adx.py, in ADXIndicator.lines`

```python
up = h - ph
down = pl - l
if up > 0 and down > 0:
    split = quote_sign((h, l), (ph, pl))
else:
    split = (up > 0) - (down > 0)
dm_plus.append(up if split > 0 and up > 0 else 0.0)
dm_minus.append(down if split < 0 and down > 0 else 0.0)
```

**Design intention.** The operator reads ADX for trend strength, and he watches it fall rather than rise, because a falling reading marks a trend running out of road. The engine carries the other half of that: a strong trend holds a scrum or a fold back rather than letting it fire into a move that keeps running. The reading has no direction, so each side holds at the same 30.

Code: `src/trading/gate_chain.py, in ADXTrendSuppressionGate.evaluate`

Inside the BB Tolerance zone, the zone timing reads a falling ADX with the DI of the move on top as the turn: -DI at the lower band, +DI at the upper band (`src/trading/indicators/adx.py, in reversal_reading`).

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

**Functional.** A band here is sticky. It moves toward the price and refuses to move away from it, unless the price closed past it last bar. What comes out is a line that trails under the price in an uptrend and over it in a downtrend, and the bar where price crosses that line is the flip.

Each band, the average true range under it and every comparison are worked out on the quoted decimals, without rounding. A close equal to a band therefore reads as the published rule states it: an uptrend holds at the lower band, and a downtrend holds at the upper band. The line the chart draws and the distance the vote reads are the nearest float to each exact band.

Code: `src/trading/indicators/supertrend.py, in SupertrendIndicator.lines`

```python
if _below(basic_upper, upper) or _below(upper, prev_close):
    upper = basic_upper
if _below(lower, basic_lower) or _below(prev_close, lower):
    lower = basic_lower
close = (bars[i].close, Decimal(1))
bull = not _below(close, lower) if bull else _below(upper, close)
```

**Design intention.** Supertrend rests on Average True Range and helps the operator spot a reversal. The flip is the event that does that work, and the line either side of it is context. The bullish test and the bearish test differ on purpose, so a trend has to be broken outright before the line turns.

The band this indicator measures distance from is derived rather than read off the tape, and it can reach zero once the average true range passes the midpoint over the multiplier. The indicator abstains outright on that bar instead of dividing by it (`src/trading/indicators/supertrend.py, in SupertrendIndicator.compute`).

### Z-Score

Published formula, for reference:

```
mean  = SMA(close, 144)
sigma = population deviation of the same 144 closes
Z     = (close - mean) / sigma
```

**Functional.** The reading is how many standard deviations the price sits from its own 144-bar mean, and the vote reads the extremes of that. A 144-bar window is longer than the twenty bars the Bollinger Bands use, so a stretch those bands have already absorbed shows up here. Every bar's score comes from one expression, and a window whose prices never moved returns nothing, so the reading abstains rather than dividing by it.

`src/trading/indicators/zscore.py, in _window_zscore`

```python
def _window_zscore(closes: list, close: float) -> Optional[tuple]:
    """Mean, deviation and ``(close - mean) / deviation`` over ``closes``.

    ``None`` when ``closes`` has no range, so no caller divides by it.
    """
    if _window_has_no_range(closes):
        return None
    count = len(closes)
    mean = sum(closes) / count
    deviation = (sum((c - mean) ** 2 for c in closes) / count) ** 0.5
    return mean, deviation, (close - mean) / deviation
```

The smoothing weights each of the last twenty scores by its candle's volume, and it gives no value until twenty scores stand (`src/trading/indicators/zscore.py, in _vwma`). Where it gives no value, or a candle in that window came from the venue with no volume, the reading takes the score before smoothing and judges no turn on that read (`src/trading/indicators/zscore.py, in ZScoreIndicator.lines`).

The reading also publishes flags at 1.5, 2.0 and 3.0 deviations either way (`src/trading/indicators/zscore.py, in ZScoreIndicator.compute`).

**Design intention.** The operator calls this the classic Z-Score and uses it to confirm a reversal. The longer window is why it earns a column of its own beside the Bollinger Bands.

**Published method.** The source the operator named publishes two formulae. The first is the classic score above. The second turns a score back into a price, so a level the market has reversed at can be drawn as a zone that widens and narrows with the deviation.

```
Projected Price = Mean + (Target Z * Standard Deviation)
```

The same page names the noise reduction: the raw score is smoothed by a volume weighted average (`src/trading/indicators/zscore.py, in _vwma`). Turning points are found in that smoothed series, kept only when they reach the threshold, and the last of each side, up to the Lookback Depth, are averaged into the two levels (`src/trading/indicators/zscore.py, in _ReversalLevels`).

The page marks a signal when the price enters a zone, so the vote reads the close against the two zone prices (`src/trading/indicators/zscore.py, in ZScoreIndicator.compute`).

Each chart here, one venue, one market and one timeframe, keeps its newest 25 turns a side from one read to the next, as the page's script remembers its most recent reversals, up to the Lookback Depth, over every bar of its chart (`src/trading/indicators/zscore.py, in ChartTurns`). A turn is held once, by the time of its candle, and a read's own finding replaces what the memory held at that time (`src/trading/indicators/zscore.py, in ChartTurns.take`).

A turn found against the forming candle counts on that read, and the memory keeps it once that candle closes, as the script keeps a bar's data only when the bar closes (`src/trading/indicators/zscore.py, in _ReversalLevels.settled`). The bot's votes, its phantoms' and an Extractor's add the turns they keep to one memory for each chart, and the Charts tab draws from that memory (`src/trading/indicators/zscore.py, in chart_turns`).

A bot's save holds the turns of its market and the time of the newest candle each of its charts judged. Its restore joins them back, so the first read after a restart reads the stop as well (`src/trading/scrumming/state_io.py, in StateSerializerMixin`). Paper keeps each run's turns for that run (`src/paper/paper_run.py, in PaperRun`).

The memory keeps the time of the newest candle a read judged. A read whose own 300 candles start too late to judge the candle after it first asks the venue for the candles between. The first read after a stop is such a read. It asks for 300 candles at a time, newest first, and the Z-Score takes their turns with its own (`src/trading/candle_feed.py, in StopRead`). The asks end once the candles read hold 25 turns a side. No older turn can enter the newest 25, so the memory holds what one read of the whole chart holds. A Paper bot's first full check after a pause asks the same way (`src/paper/paper_run.py, in PaperRunner.stop_candles`).

Where the venue serves fewer candles than the stop missed, the Z-Score takes the turns of every candle served. It writes one line to the log that names the candles it could not judge (`src/trading/candle_feed.py, in STOP_UNREAD_FORMAT`). An ask that fails counts as no candle served, and the read still votes.

`src/trading/indicators/zscore.py, in ChartTurns.unread`

```python
def unread(
    self, first_ms: float, frame_ms: float, lead: int
) -> Optional[tuple[float, float]]:
    """Timestamps from ``lead`` candles before the one after ``judged_to`` to ``first_ms``, or None when ``first_ms`` is no later."""
    if not (
        math.isfinite(self.judged_to) and math.isfinite(first_ms) and frame_ms > 0
    ):
        return None
    since = self.judged_to + frame_ms * (1 - lead)
    return (since, first_ms) if since < first_ms else None
```

The Simulator builds a walk's turns from its tape (`src/simulator/back_test.py, in walk`). Its panel finds the turns of the whole tablet once for each tablet (`src/gui/main_tabs/simulator_tab_surface.py, in tablet_turns`).

The chart draws at each candle the zone prices of the turns up to that candle and the chart's memory before them (`src/gui/native_chart.py, in zscore_bars`).

`src/trading/indicators/zscore.py, in ChartTurns.take`

```python
def take(self, read: SettledTurns) -> None:
    """Hold the newest ``depth`` of ``read``'s turns and ``_unjudged`` of those held; ``judged_to`` reaches ``read.judged``."""
    self.peaks = _newest(_unjudged(self.peaks, read) + read.peaks, self.depth)
    self.troughs = _newest(_unjudged(self.troughs, read) + read.troughs, self.depth)
    self.judged_to = max(self.judged_to, max(read.judged, default=-math.inf))
```

**The settings.** The page's own input list gives each setting a default, and the code takes each one (`src/trading/indicators/zscore.py, in ZScoreIndicator.__init__`). Each read asks the venue for 300 candles in one request, and the first read after a stop also asks for the stop's candles (`src/trading/candle_feed.py, in READ_CANDLES`). The Z-Score reads them all, and every other voter reads the newest 100 (`src/trading/ta_engine.py, in VotingEngine.compute_all`).

| Setting | The page | The code |
| --- | --- | --- |
| Z-Score Length | 144 | 144 |
| Smoothing (VWMA) | 20 | 20 |
| Lookback Depth | 25 | 25 |
| Threshold | 1.5 | 1.5 |
| Pivot bars | not stated | 1 |

The page states no pivot width, no formula for each zone's two edges, and no zone before a turn is remembered (`src/trading/indicators/zscore.py, in PIVOT_BARS`). The code holds one price a side, the projection of the remembered level, and the threshold until a turn is remembered (`src/trading/indicators/zscore.py, in ZScoreIndicator.lines`).

### Kaufman Efficiency Ratio

Published formula, for reference:

```
ER = |C_t - C_(t-10)| / sum(|C_i - C_(i-1)|, 10)
```

**Functional.** Net displacement divided by the distance travelled to get there. 1.0 is a straight line, 0.0 is pure noise, and both halves read the same eleven closes. A window where the price never moved travels exactly zero distance, and the indicator abstains on that rather than reporting a regime it never measured.

`src/trading/indicators/kaufman_er.py, in KaufmanERIndicator.lines`

```python
window = closes[i - self.period : i + 1]
price_travel = sum(
    abs(window[k] - window[k - 1]) for k in range(1, len(window))
)
if price_travel <= 0.0:
    continue
out[i] = abs(window[-1] - window[0]) / price_travel
```

**Design intention.** A low ratio marks the market Acervator prefers. The engine acts on that at both ends: a scrum is refused when the market runs too straight to mean-revert, and when it is too noisy to hold an edge.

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

**Functional.** The reading is the share of recent movement that ran upward, on a 0 to 100 scale. Above 70 votes bearish, below 30 votes bullish, and anything between casts no vote. A bar with neither a gain nor a loss abstains outright.

`src/trading/indicators/rsi.py, in RSIIndicator.compute`

```python
if rsi > 70:
    direction = SignalDirection.BEARISH
elif rsi < 30:
    direction = SignalDirection.BULLISH
else:
    direction = SignalDirection.NEUTRAL
```

**Design intention.** RSI is the plainest voter in the panel, and it overlaps the Stochastic RSI on purpose. Its light weight stops the same evidence being counted twice at full strength.

One number is read one way here. The vote tests it, the overbought and oversold flags in the same dictionary test it, and nothing cuts it before either of them, so an RSI of 70.003 sets overbought and votes bearish on the same bar (`src/trading/indicators/rsi.py, in RSIIndicator._compute_metrics`).

## Departures from the published maths

**Functional.** One departure from the published method remains in the twelve, in the turns the Z-Score holds and not in its maths. The page's chart reads every bar it loads. A chart here holds the turns of its candles from its first read of 300 candles on (`src/trading/indicators/zscore.py, in ChartTurns`). After a stop, the first read takes the turns of the candles no read saw, save those the venue no longer serves (`src/trading/candle_feed.py, in StopRead`). Every voter reads the same on an asset worth four figures and on one worth a few millionths of a dollar, because no division and no threshold in the twelve carries an absolute constant against a quantity measured in the asset's own price units. Where a denominator can reach zero, the indicator abstains on that bar rather than adding a constant to it.

Every tie a published formula states reads on the quoted decimals, so binary rounding settles none of them, at any price scale. The tie rules are in [Shared terms](#shared-terms).

Code: `src/trading/indicators/exact_quotes.py, in quote_sign`

Each indicator publishes the numbers it computed, uncut. A display rounds a figure where it draws it. The panel's hover text prints three decimals, and the bot log line prints four (`src/trading/scrumming/snapshots.py, in _panel_line`). Each ATA-SMP sentence prints its own width (`src/trading/ata_spm.py, in READINGS`).

The bounds each reading must stay inside are in `src/trading/ta_invariants.py, in INDICATORS`. No test in the tree checks the scale invariance.

**Design intention.** An indicator has to read the same on every asset, because one threshold serves the whole fleet.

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
    FLOOR["confidence_floor: 0.25 relaxed by the skew"] --> EFF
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

The OHLCV candles at the top of the chain are one read of 300 candles of the bot's TA timeframe. The bot asks for them in one venue request once per candle, and a Robinhood bot asks the minute record of Robinhood's own prices, which sends no request ([Robinhood's candles](06-trading-tab.md#robinhoods-candles)). The first read after a stop also asks for the stop's candles, which only the Z-Score reads. Every voter but the Z-Score reads the newest 100 (`src/trading/candle_feed.py, in VOTE_CANDLES`). An interval with no trade between two candles the venue sent reads at the close before it, with volume 0, and the bot's newest price closes the forming candle, so the vote and the live band read one copy. A forming candle the venue has not sent yet opens at the first price the bot read inside it, and New Trading Rule 1 reads that same open (`src/trading/band_touch.py, in vote_candles`). A read whose fetch failed, or that holds fewer than 30 intervals, gives no vote, and the chain does not run on that tick.

`src/trading/candle_feed.py, in fill_empty_intervals`

```python
series.extend(
    no_trade_candle(prior, prior.timestamp + timeframe_ms * step)
    for step in range(first, steps)
)
```

Between the twelve readings and the tally, the engine turns the MACD's vote on the first bar of a new histogram colour, as [MACD](#macd) describes (`src/trading/ta_engine.py, in VotingEngine.compute_all`).

### Net, Comp and Conf

The engine produces all three panel aggregates from the twelve signals (`src/trading/ta_engine.py, in VotingEngine._aggregate`).

```
weighted_score = direction * confidence * weight        one per voter
bull_score     = sum of |weighted_score| over the BULLISH voters
bear_score     = sum of |weighted_score| over the BEARISH voters
net_score      = bull_score - bear_score                 the Net column
voted_weight   = sum of weight over the voters that did not abstain
confidence     = min(1.0, |net_score| / voted_weight)    the Conf column
```

**Functional.** Net is a direction bias, not a reversal signal. Positive means the bullish voters outweighed the bearish ones. Conf is the breadth of that agreement: the Net over the weight of the voters that read. An abstaining indicator is left out of the divisor, so a short tape cannot water down the reading of the voters that did read. Net is rounded to four decimals and Conf is capped at 1.0.

`src/trading/ta_engine.py, in VotingEngine._aggregate`

```python
voted_weight = sum(s.weight for s in signals if not s.abstained)
consensus_conf = abs(net) / voted_weight if voted_weight > 0.0 else 0.0
```

**Design intention.** Conf divides by the weight of the voters that read, not by all twelve, so an indicator with too short a tape lowers no one's agreement. The panel repeats the rule to the reader in the Conf column's own tooltip, so the screen and the engine tell one story.

#### The pillars

Net, Comp and Conf are drawn as one pillar each, in the last three columns of the shared grid. A pillar runs from the row-B plot floor to the row-A plot ceiling, so it passes both tables and both bar graphs and tops out on the line a voter at full confidence reaches. Each pillar takes its direction from its own metric's sign: Net follows the Net score, Comp the composite and Conf the summary's direction (`src/gui/main_tabs/indicator_panel_surface.py, in collated_pillars`).

The Net and Comp pillars start from a centre line across the middle of the span. Net fills up from the line while the bulls outweigh the bears, and down while the bears outweigh the bulls, by its share of the weight that voted on its row. Comp does the same against the largest weight of the rows it blends. A full reading reaches the end of the span, and a reading of 0 draws no fill. Conf stands up from the row-B plot floor at the confidence. Each pillar takes the gradient's colour at its share, and Conf's colour is signed by the direction.

The value stays in the table cell above each pillar, and the pillar's name sits once, at its base (`src/gui/main_tabs/indicator_panel_surface.py, in AGGREGATE_TITLES`). The row partition, the plot baseline and the dotted increments rule the TF column and the twelve, so none of them crosses a pillar (`src/gui/main_tabs/indicator_panel_surface.py, in RULED_COLUMNS`).

`src/gui/main_tabs/indicator_panel_surface.py, in collated_pillars`

```python
(
    sign_direction(entry.get("net_score")),
    net,
    CENTRE_LINE_SHARE,
    span_signed_share(net),
),
```

![The restyled panel](../audits/2026-09-07_units/indicator_panel_restyled_react.png)

#### A reading a cell cannot read

Every panel cell admits a stored number through one rule, the trading package's own. The rule answers nothing for a saved flag, a not-a-number, either infinity, a number written as text and an integer too large to be a float. It never raises, so a refusal cannot end a refresh.

Net, Comp and Conf draw the em dash for a reading the rule refuses, the mark the Comp column draws where there is no composite (`src/gui/main_tabs/indicator_panel_surface.py, in absent_cell`). An indicator cell draws its direction beside 0% (`src/gui/main_tabs/indicator_panel_surface.py, in REFUSED_READING`). No cell prints a figure it did not read.

The Qt panel and the React panel build one cell from one pair of builders, so the two draw the same text and the same tint from the same reading (`src/gui/main_tabs/indicator_panel_surface.py, in indicator_cell_text`).

The same rule reads a Paper or Simulator record's figures, which draw 0.0 where it refuses one (`src/paper/fleet_source.py, in REFUSED_FIGURE`). It reads a pair row's volume in the bot wizard too, and a refused volume sorts at 0.0 (`src/gui/bot_wizard.py, in VOLUME_REFUSED_USD`).

`src/trading/container/config.py, in as_finite_float`

```python
if type(value) is float:
    return value if math.isfinite(value) else None
if type(value) is int and -_FLOAT_SAFE_INT <= value <= _FLOAT_SAFE_INT:
    return float(value)
return None
```

### The deadband

Net becomes a direction through a deadband of plus and minus 0.1 (`src/trading/indicators/types.py, in VotingSummary.consensus_direction`). The bot then folds the direction and the Conf reading into one boolean per side, against the confidence floor below.

```
is_bullish = direction in (BULLISH, NEUTRAL) and confidence >= floor
is_bearish = direction in (BEARISH, NEUTRAL) and confidence >= floor
```

**Functional.** A neutral direction passes both sides, so a panel with no consensus does not on its own block a trade. The floor and the gates below decide that. Inside the BB Tolerance zone the bot sets the flag of that zone's side outright, because the zone timing sets when the trade goes there (`src/trading/scrumming_bot.py, in ScrummingBot.tick`).

A landing strip sets no side of the vote, because no caller hands the vote a band. Live, the Market Inspector scan, Paper and the Simulator read one function for both booleans (`src/trading/ta_engine.py, in vote_sides`).

`src/trading/indicators/types.py, in VotingSummary.consensus_direction`

```python
def consensus_direction(self) -> SignalDirection:
    if self.net_score > 0.1:
        return SignalDirection.BULLISH
    elif self.net_score < -0.1:
        return SignalDirection.BEARISH
    return SignalDirection.NEUTRAL
```

**Design intention.** The deadband stops a near-zero Net reading as a direction. Plus or minus 0.1 against the default full voted weight of 11.7 is a very small bias, and the band treats it as none at all.

### The confidence floor

Each side has its own floor. A bullish or neutral vote has to clear the sale's floor for a sale, and a bearish or neutral vote the buy's floor for a buy. Each floor starts at 0.25. It is divided by one plus that side's skew, which is that side's position boost and the hunger skew added together. It then rises to just above what two indicators reach on their own: the vote run with the two heaviest voters at full confidence and the rest at none, at the bot's weights on that read. A vote therefore needs a third agreeing indicator at every skew, and the floor can rise above 0.25. A skew at or below -1 gives an infinite floor. The DIST sale and the hedge top-up read the sale's floor without hunger.

Code: `src/trading/ta_engine.py, in three_indicator_floor`; `src/trading/ta_engine.py, in vote_sides`

One function gives both floors to every caller: a Live bot's tick, which a Back Test runs too, a Paper bot's check, a Portfolio Battery walk, the Validation replay and the Market Inspector scan. Each caller takes both position boosts from one function too, so each eases each side's floor by that side's boost on the same votes. Paper, the walk and the replay count each bot's hunger through the functions Live counts through. [Hunger and satiety](05-novel-concepts.md#hunger-and-satiety) states where their dead zone differs from Live's. The scan and the replay's stood-down run hold no position, so they read no hunger.

Code: `src/trading/vote_floor.py, in side_floors`; `src/trading/vote_floor.py, in side_boosts`; `src/trading/vote_floor.py, in confidence_floor`

```python
denominator = 1.0 + (boost + hunger)
if denominator <= 0.0:
    return math.inf
eased = (
    TA_CONFIDENCE_FLOOR
    if math.isnan(denominator)
    else TA_CONFIDENCE_FLOOR / denominator
)
return three_indicator_floor(eased, signals)
```

### The band position

**Functional.** The band position is %B: zero at the lower band, one at the upper. The BB Tolerance zone is price within BB Tolerance, in percent of price, of the band on the side the Target Delta points to: the upper band on a surplus, the lower band on a deficit. The zone reads the panel's own Bollinger reading. The band gate, the FIRE ramp, the first buy and the BB priority skew each read that zone. The zone's lines in band-position terms come off the band proximity reading of the same candles (`src/trading/indicators/bb_proximity.py, in detect_bb_proximity`).

The FIRE ramp reads FIRE inside the zone, TRACK outside it once the Target Delta passes Max Cartridge Size, and SEARCH otherwise (`src/trading/scrumming/target_ramp.py, in zone_ramp_mode`). The Market Inspector scan reads the same ramp. A scan holds no position, so its ramp never reads TRACK (`src/trading/ata_gate_scan.py, in side_zone`).

`src/trading/indicators/bb_proximity.py, in band_zone`

```python
if band is None:
    return (False, False)
reach = band_reach(band.close, tolerance_pct)
return (
    bool(delta > 0 and band.close >= band.upper - reach),
    bool(delta < 0 and band.close <= band.lower + reach),
)
```

Landing Strip detection reads one tightness figure: a Heikin-Ashi body at or under 3 percentage points of its candle's own high-low range is tight (`src/trading/indicators/bb_proximity.py, in CONSOLIDATION_THRESHOLD_PCT`). The live tick, the Market Inspector scan and the Simulator read it through one function, so Live, Paper and the Simulator ask the same question of a candle (`src/trading/indicators/bb_proximity.py, in bb_tolerance_reading`). [How the platform reads a Landing Strip](05-novel-concepts.md#how-the-platform-reads-a-landing-strip) describes the strip.

### The scrum chain gates

`src/trading/gate_chain.py, in build_scrumming_scrum_chain`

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
        ADXTrendSuppressionGate(side="scrum"),
        EfficiencyRatioRegimeGate(side="scrum"),
        ZScoreExtremityGate(side="scrum"),
        ZoneTimingGate(side="scrum"),
        ContinuingTrendGate(side="scrum"),
        CandleColourGate(side="scrum"),
    ],
    side="scrum",
)
```

**Functional.** Every gate in the list runs, and every refusal is collected. The trade fires only when the refusal list is empty, so one blocked gate is enough to hold it. The order of the list fixes the order the refusals appear in, which is the order the log prints them (`src/trading/gate_chain.py, in GateChain.evaluate`).

**Design intention.** One gate holds one question, and each writes its own refusal in its own words. Reading back a held trade is then a matter of reading which name refused, rather than re-deriving the whole decision.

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
| `hysteresis_scrum` | the price clears the Minimum Opposing Trade Distance from the previous Scrum or Fold | that trade's fill price | none |
| `adx_trend_suppression` | ADX under 30.0 | the `adx` signal detail | `band_zone` |
| `efficiency_ratio_regime` | ER between 0.05 and 0.70 | the `er` signal detail | `band_zone` |
| `zscore_extremity` | Z above -2.0 | the `z` signal detail | `band_zone` |
| `zone_timing_scrum` | inside the upper zone, the vote does not read price going deeper | the vote, its line and the boost | `band_touch` |
| `continuing_trend_scrum` | no touch of the upper band, or its two newest closed candles did not both touch it with the newer's body larger | the touch and the closed candles | none |
| `candle_colour_scrum` | the forming candle is not red | the read price and the forming candle's open | none |

On a market that trades only whole units, the interval gate passes once the delta clears the larger of the scrumming interval and the Single Unit Tolerance, one unit's price. Its refusal names both figures (`src/trading/gate_chain.py, in IntervalGate`).

**Functional.** Three of those gates skip the collated vote and read one indicator's own number: ADX, the Efficiency Ratio and the Z-Score. The bot fills each field from that indicator's published reading on the tick (`src/trading/scrumming_bot.py, in _extract_signal_detail`). A reading of zero is the not-populated marker, and all three pass on it (`src/trading/gate_chain.py, in EfficiencyRatioRegimeGate.evaluate`).

**Design intention.** These three describe the market regime rather than its direction, which is why they reach the chain on their own instead of through the vote. Passing on the marker keeps a bot that never filled the field from being frozen by it. A genuine zero reads the same as a missing one, and the gate cannot tell them apart.

In development. Separating the two needs a marker the field cannot produce.

### The fold chain gates

`src/trading/gate_chain.py, in build_scrumming_fold_chain`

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
        ADXTrendSuppressionGate(side="fold"),
        EfficiencyRatioRegimeGate(side="fold"),
        ZScoreExtremityGate(side="fold"),
        ZoneTimingGate(side="fold"),
        BandPaceGate(side="fold"),
        ContinuingTrendGate(side="fold"),
        CandleColourGate(side="fold"),
    ],
    side="fold",
)
```

**Functional.** The buy side runs fourteen gates against the sell side's sixteen. Four of the sell-side gates have no twin here, and the buy side adds two of its own. The fold chain holds no tranche gate, so no queued Fold Tranche, nor the lack of one, refuses or releases a fold.

```
absent on the fold side   delta_positive, interval, trend_hold,
                          target_fires
present only here         smart_ceiling, band_pace_fold
```

**Design intention.** The two chains mirror each other, and two of the four absences carry a written reason. The interval gate needs no fold twin, because the tick returns early below the interval while its distribution accumulator is empty, whatever Fold Tranches are queued (`src/trading/gate_chain.py, in IntervalGate`). The trend-hold gate is sell-side only, and the buy side holds no flag and no gate for a trend hold. [06-trading-tab.md](06-trading-tab.md#strategy-gate-flags-rows) lists the flags the Strategy Gate Flags group holds. The other two absences carry no stated reason in the code.

The band-pace gate stands on the buy side only, by the operator's ruling. A scrum at or past the upper band fires at once, however fast the band moves, and a fold waits while the lower band races, because a buy into a fast-falling candle is the risk the gate holds off.

Code: `src/trading/gate_chain.py, in build_scrumming_fold_chain`

ADX trend suppression and the Efficiency Ratio regime stand in both chains, at the same levels. Neither reading has a direction: each reads the same on a price series and on its mirror image, so 30 for ADX, and 0.05 and 0.70 for the ratio, are their own reflections.

Code: `src/trading/gate_chain.py, in ADXTrendSuppressionGate`; `src/trading/gate_chain.py, in EfficiencyRatioRegimeGate`

| Gate | Passes when | Overridden by |
| ---- | ----------- | ------------- |
| `ta_bearish` | `is_bearish` | `band_zone` |
| `midline_fold` | no phantom lock | none |
| `smart_ceiling` | the position sits under the smart ceiling | none |
| `bb_proximity_fold` | price inside BB Tolerance of the lower band on a deficit | none |
| `circuit_breaker_fold` | no soft trip on the fold side | none |
| `htf_defer_fold` | the higher timeframe is not bearish | `band_touch` |
| `hysteresis_fold` | the price clears the Minimum Opposing Trade Distance from the previous Scrum or Fold | none |
| `adx_trend_suppression` | ADX under 30.0 | `band_zone` |
| `efficiency_ratio_regime` | ER between 0.05 and 0.70 | `band_zone` |
| `zscore_extremity` | Z below +2.0 | `band_zone` |
| `zone_timing_fold` | inside the lower zone, the vote does not read price going deeper | `band_touch` |
| `band_pace_fold` | no touch of the lower band, or the band moves within 4.58 times its normal pace | none |
| `continuing_trend_fold` | no touch of the lower band, or its two newest closed candles did not both touch it with the newer's body larger | none |
| `candle_colour_fold` | the forming candle is not green | none |

Both zone timing gates read the vote with each indicator's early reversal reading counted as a vote for the turn. The reading is the zone timing's, so the indicator's own vote and every gate outside the zone stay as they are (`src/trading/vote_boost.py, in read_zone`). The MACD's colour turn is the one reading every gate takes, inside the zone and out, as [MACD](#macd) describes.

### New Trading Rule 1

The last gate of each chain holds a buy while the bot's current candle is green and a sale while it is red. The colour is the live price against the open of the forming candle on the bot's own timeframe. A price exactly at the open is neither colour, and it holds neither side. A read with no usable price or open holds both sides (`src/trading/gate_chain.py, in CandleColourGate`).

`src/trading/gate_chain.py, in candle_colour_refusal`

```python
colour = candle_colour(price, candle_open)
if colour == CANDLE_NO_PRICE:
    return CANDLE_NO_PRICE_HOLD.format(price=price)
if colour != RULE_ONE_HELD_COLOUR[side]:
    return ""
return RULE_ONE_HOLD_FORMATS[side].format(price=price, candle_open=candle_open)
```

The open is the first price the bot reads at or after the candle's start. The first read after each candle opens asks the venue for the new candle (`src/exchange/data_pool.py, in CacheEntry.is_old`), and once the venue's candle loads, its open takes the read one's place. The vote reads the same open, so a scrum or fold the gates fire at a candle's start goes out (`src/trading/band_touch.py, in held_open`).

No zone, band touch or override passes this gate. The same reading holds each trade the bot sends to fill at once outside the chains: the first buy, Manual Fire, a Fold Tranche's Fire, the hedge buy, the DIST sale, the detonation and the shadow detonation. An open order that waits at its own price, such as a Stack Tranche, is not held (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._rule_one_refusal`).

This gate holds neither Self Destruct nor the expiry close. Self Destruct sells the asset's whole venue balance less the units in the open sales this bot sent, and those open sales stay at the venue (`src/trading/scrumming_bot.py, in ScrummingBot.self_destruct`). The expiry close sells the position less the units in the open sales this bot sent, and those open sales stay at the venue (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_expiry_close`).

A held trade writes one bot log line that names New Trading Rule 1 and no other hold, and the line reads no Fold Tranche's dollars. The History tab's Gates cell shows the same words, and the TA-IVP's Timing row names the hold Rule 1 (`src/gui/main_tabs/indicator_panel_surface.py, in ZONE_GATE_WORDS`).

### The zone release

**Functional.** Each release rule, and any override gate, runs in a second pass and force-passes gates that already refused. Its own verdict never appears in the pass list or the block list. Each refusal it lifts becomes one line naming the gate, the rule that passed it and the refusal text it replaced, so the log names both the gate and the rule (`src/trading/gate_chain.py, in OVERRIDE_APPLIED_FORMAT`). A refusal from a gate an override gate covers names the overrides that did not apply, and a refusal from a gate no override covers names none (`src/trading/gate_chain.py, in OVERRIDE_NOT_APPLIED_FORMAT`).

| Override | Arms on | Force-passes |
| -------- | ------- | ------------ |
| `band_zone` | price inside BB Tolerance on the Target Delta's side, or a late turn's read | on a scrum the TA gate, `trend_hold`, `adx_trend_suppression`, `efficiency_ratio_regime` and `zscore_extremity`; on a fold the TA gate, `adx_trend_suppression`, `efficiency_ratio_regime` and `zscore_extremity` |
| `band_touch` | price, or a wick of the forming candle, at or past the live band on the Target Delta's side; on a fold, only while the band moves within 4.58 times its normal pace | every gate `band_zone` passes on that side, the zone timing gate and the higher-timeframe defer gate |

**Design intention.** At the band extreme, the band position outranks the vote. Inside the zone the vote sets only when the trade goes. At the band itself the vote sets nothing, because band_touch passes the zone timing as well, so the first read at or past the band fires. Neither rule passes the circuit breaker, the hysteresis or the phantom lock, so those keep their veto, and band_touch alone passes the higher-timeframe defer. On a scrum band_touch arms at any pace, because the scrum chain holds no band-pace gate. On a fold it arms only while the band moves within 4.58 times its normal pace (`src/trading/gate_chain.py, in GateChain.releases`).

`src/trading/gate_chain.py, in GateChain.releases`

```python
if in_zone:
    rules.append((BAND_ZONE_RELEASE, ZONE_RELEASED_GATES[self._side]))
if ctx.band_touch and not (ctx.band_racing and self._has_band_pace):
    rules.append((BAND_TOUCH_RELEASE, TOUCH_RELEASED_GATES[self._side]))
```

### The trend-hold override

**Functional.** A third override clears the uptrend hold, and it is not a gate in either chain. It runs in the bot's tick before the chain is built. It fires on a surplus of at least twice the scrumming interval in dollars, or when Band Travel raises its own trigger on a surplus. When it fires, the bot sells into a sustained uptrend that the SCRUM holds in sustained uptrend box is set to hold through.

`src/trading/scrumming_bot.py, in ScrummingBot.tick`

```python
trend_override = delta > 0 and (
    delta >= _interval_usd * 2.0 or band_travel_triggered
)
```

| Override | Arms on | What it clears |
| -------- | ------- | -------------- |
| `trend_hold_override` | a surplus of at least twice the scrumming interval in dollars, or the Band Travel trigger on a surplus | the uptrend hold, before the chain is built |

**Functional.** The operator sees it in three places. The bot log carries a TREND-HOLD OVERRIDE line naming the trend share and the condition that cleared it. The per-tick GATES line names TRND under its overridden clause, so the TRND light paints the landing strip's cyan rather than the passed green. The gate record carries one entry under the overrides applied, written only when the box is set, so a tick with the box clear reads apart from a tick the override acted on (`src/trading/gate_chain.py, in TREND_HOLD_OVERRIDE`).

**Design intention.** A move of twice the interval is the profit the whole cycle exists to take, and holding it back to wait out a trend forfeits it. The record names each hold the override clears.

**Functional.** The override is in the live engine alone, which a Back Test runs too. A Portfolio Battery walk and the paper fleet build their gate inputs from the raw trend reading and never clear it, so a walk's tick and a Paper tick hold where a live tick sells. The checkbox tooltip says so on all three screens.

### Where the armed flag comes from

**Functional.** The gate row's two armed flags are the chain's own verdict. One chain decides per side, and the row carries that decision and the refusals that produced it, so a row and a decision cannot disagree. The three indicator gates report under their own names. Where a refusal stands on the side the Target Delta points to, the row also names an open order on that side that leaves the trade to Target nothing (`src/trading/scrumming_bot.py, in ScrummingBot._bank_blockers`).

`src/trading/scrumming_bot.py, in ScrummingBot.tick`

```python
self._last_gate_state["scrum_armed"] = bool(_scrum_chain_result.should_fire)
self._last_gate_state["scrum_blockers"] = self._bank_blockers(
    _scrum_blockers, False, delta, float(ticker.last)
)
```

### The one effective-flag mapping

**Functional.** Five raw readings become five effective readings through one function. A cleared require box passes its direction outright; a cleared hold or defer box drops its block. Four readers call it: the live tick, which a Back Test runs too, the Market Inspector's gate scan, a Portfolio Battery walk and the paper fleet.

`src/trading/gate_chain.py, in effective_gate_flags`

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
| Live | `src/trading/scrumming_bot.py, in ScrummingBot.tick` |
| Market Inspector | `src/trading/ata_gate_scan.py, in build_context` |
| Simulator | `src/simulator/back_test.py, in tape_context` |
| Paper Trader | `src/paper/paper_run.py, in paper_tape_context` |

### Which records name the override

**Functional.** Three records carry the name of the override that replaced a refusal, one for each data source. All three write it in the scrum fixture, under one key (`src/trading/gate_chain.py, in OVERRIDES_APPLIED_KEY`).

| Data source | The record | Written by |
| ----------- | ---------- | ---------- |
| Live | the gate log row | `src/trading/scrumming_bot.py, in ScrummingBot.tick` |
| Paper | the paper gate row | `src/paper/paper_log.py, in paper_row` |
| Simulator | the gate decision event | `src/simulator/sim_bus.py, in RunEmitter.gate_decision` |

**Functional.** The Paper Trader and the Simulator both read one record, the one the shipped chains are evaluated into. A row where no override acted carries an empty list; a row where one acted carries one entry per refusal it replaced. A row that passed outright and a row an override passed therefore read apart. The record also names each blocked gate.

`src/simulator/validation.py, in latch`

```python
return {
    "scrum_armed": bool(scrum.should_fire),
    "fold_armed": bool(fold.should_fire),
    "scrum_blockers": [message for _name, message in scrum.blocked],
    "fold_blockers": [message for _name, message in fold.blocked],
    "scrum_held_by": [name for name, _message in scrum.blocked],
    "fold_held_by": [name for name, _message in fold.blocked],
    "scrum_overrides_applied": [str(one) for one in scrum.overrides_applied],
    "fold_overrides_applied": [str(one) for one in fold.overrides_applied],
}
```

**Not available.** The eighteen gate lights the Simulator's parity comparison draws, ten scrum and eight fold, read the armed flag and the blocker list alone, so a replaced refusal reads there as a plain pass (`src/simulator/validation.py, in light_states`). Its two sides are a recorded row and a rerun of the same inputs, and a recorded row can lack the key, so reading the override into those lights would move the parity verdict on past rows.

### Reading the chain after the fact

**Not available.** A trade on the books keeps the reading recorded beside it. Nothing recomputes the direction, the Net, the Conf, the vote counts, an indicator's own vote or the band position for a past trade, so a gate row the bot never wrote stays missing.

**One writer.** A gate row reaches the gate log only when the log manager writes it at the moment the gate decides.

Each row carries the panel behind its decision: one cell per voter, with its direction, its confidence, its weight and its headline reading (`src/trading/scrumming/snapshots.py, in _build_panel_snapshot`). A fired trade and a refused tick write the panel the same way. A tick that computed no panel leaves the key off its row, so a panel never computed reads apart from one whose voters all read zero (`src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._indicator_values`).

`src/core/logging_engine.py, in LogManager.log_gate_decision`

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
