# Novel Concepts and Patent Candidate Catalogue

Active development on Acervator began in early April of 2026. It began after realizing that the AI-assisted software development tools had achieved an inflection point with their capabilities. Prior to this, efforts were being made to learn traditional coding with little success that was mainly due to an inability to get into a grinding effort for whatever reasons. This has been particularly frustrating since other subjects seem to grab and others deflect. With the advent of Claude Code however, it feels like some of us have been given a decently priced door man and well-informed guide through this and other labyrinths.

Each entry below opens with the concept in the author's own words. The text under it says what the program does now and names the code that does it. A line that begins Now: says what the program does where it differs from the author's words. Where a concept has no code, the entry says so.

## 1 - Harvest-Fold / Scrumming

At the core of Acervator is what might not first appear as a multi-faceted concept designed to address or alleviate many of the mental pitfalls that can afflict a new trader. After having observed a number of people via Telegram and web approach the challenge of investment differently, I have come away convinced that all it only becomes as complex as the individual allows it to be. This is not to be reductive about economics or any other connected discipline but it is to say there are reliable, stable, consistent means of reading price charts and too many people are simply doing it too many different ways and this only compounds the complexity illusion further. Much of the uneasiness inflicted on the new trader surrounds the emotional desire or even personal need for the value of their positions to increase as soon as possible or show the midterm potential of becoming profitable. Those that adopt the HODL meme are, in my experience, quite crippled in their ability to sell positions even when the time is right, which is usually when most people are happiest about the market. The ironic truth is that however good a trade is, there is an equally bad one on the other side of it. Acervator attempts to respect the market by not taking profit all at once and absorbing or claiming ownership of its positions’ variance strictly based on the market local, organic price ranges. In other words, its trade actions are always proportionate to whatever the market is actually doing at the time the trade is executed. Over time, this ‘molds’ the position to the long term truth of the market and avoids the need to speculate entirely. The more bold hope for this approach is that it might add another tool for stabilizing macro-economic phenomena such as underpinning currency exchange rates between countries.

Acervator addresses ‘fundamental market unpredictability’ by allowing volatility to “orbit” around a set point we call the Target Balance. This element is what performs the first mental trick. It forces the trader to say and establish that “my position is worth X and I will support X with an equal amount of liquidity” i.e. a Target Balance of $50 is set and a total mental position of $100 is established. Trades will be executed to maintain the truth of the Target Balance always being X. After the initial entry is executed and filled, which Acervator will only do in the lower extent of the Bollinger Band on the chosen timeframe, the Scrumming Bot will persistently shave off and “Fold” back in Y% of profits through repeating Harvest-Fold operations that continue until the bot is deactivated or the market suffers a catastrophic collapse which can and do happen so don’t not leave it unmonitored. It should also be noted that the term ‘harvest’ came to replace ‘scrum’ for the sake of clarity but they may be used interchangeably throughout this text. Essentially a Scrum or Harvest is a sale of a position’s increased value over the Target Balance. The amount that the Scrumming Bot harvests or folds is pinned to the Target Delta or the amount of variation (%delta) from the most recent trade event. Much of the finer details of trade execution can be tuned by the user as expected for any professional application but the primary point here is that the amount of profit folded back is capped by the Maximum Target Growth Per Cycle setting while the ability of Acervator to prevent inverted (profit losing: buying higher than sold / selling lower than bought) trades we also have the Minimum Opposing Trade Distance rule which dictates the next trade must be Z distance from the most recent trade event. In addition, sells are not allowed to occur or be pushed below the Bollinger Band midline while buys are not allowed to occur or be pushed above the midline. As a result of just these few component features, we already have multiple soft, non-TA or non-traditional rules protecting the investor before we even start optimizing the trades themselves (pushing them as close to volatility extents as possible) via Technical Analysis and other inventions.

Now: a fold grows the Target Balance only by its Surplus, and only while Profit Folding Active is on for the bot. The Surplus is what the dollars of the Fold Tranches a fold pays have left after that fold's cost, buy fee included. Only the part that pays Fold Tranches with a Min rebuy $ below the venue's average entry price for the position grows the Target Balance. The Cap Room, which the Maximum Target Growth Per Cycle sets, caps that growth. Surplus past the Cap Room grows no Target Balance, at that fold or a later one. The midline rule no longer holds a trade. The midline gate holds a Scrum or a Fold only while a phantom lock is on. No part of the program turns one on.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._apply_surplus_growth`; `src/trading/scrumming/sizing.py, in target_growth_applied`; `src/trading/gate_chain.py, in MidlineGate.evaluate`

The harvest-fold method itself was manually executed and tested on a multiple cryptocurrency pairs throughout 2023~2026 but it has always been the aspiration to automate it and have it executed at a high rate of frequency with the operating theory that this approach to investment, being a hybrid a HODL and active trading, creates frontline area of support for whatever markets in which it participates long term. It does this by maintaining and, utilizing as directed, all earned profits. It turns any user into an active participant and liquidity provider.

After entering the space full time in 2017, I immediately began to parse and breakdown how price charts were being interpreted. This also allowed me to perform ever deeper introspections on my own response to how my mind was responding to the value of my portfolio fluctuating. I did myself absolutely no psychological favors in this pursuit but, as you will see, I had plenty of reasons to take this reckless approach. By this point, my undiagnosed and untreated military injuries had worn me down to the point where I realized I was running out of time to continue working as normal. I had, by then, been walking a torsioned pelvis for 17 years that had seized in place and, by 2020, would be causing enough pain to induce panic attacks. I could have joined the pill-mill club but I declined. In combination with the pain, the forced TA self-training, physical job, and broken marriage, I also assembled an entire GPU-based mining farm…alone. I had some business partners but their participation was basically nonexistent. The VA was providing no support and would not until 2022. The Navy and Pentagon had spit in my face by sending me PDBR paperwork that they had no intention of ever honoring no matter what I wrote down. My family more or less remained ignorant of all my turmoil while I kept the paychecks coming. So really the story of Acervator’s and Harvest-Fold is one of betrayal to a degree that allowed me to see through things more clearly than would otherwise have been possible. It has been invented out of necessity and it is my intuition that Acervator can become that necessary tool for other people as well.

#### The target and the two sides

The bot keeps one number, the Target Balance: the dollar value you set for the position. The Target Balance is one of the bot's settings. Each trade moves the position's value back toward it.

Code: `src/trading/container/config.py, in BotConfig`

Each time the bot checks the market, it compares the position's value with the Target Balance. A value above the Target Balance by more than the at-target band is a surplus to sell, a Scrum. A value below it by more than that band is a shortfall to buy, a Fold. Inside the band the bot does nothing.

The at-target band is one tenth of one percent of the Target Balance, and never less than one cent. At a Target Balance of $50 the band is $0.05. A position worth $60 then calls for a Scrum, and a position worth $40 calls for a Fold.

Code: `src/trading/target_bands.py, in target_territory`; `src/trading/target_bands.py, in at_target_dust_band`

```python
delta = target_delta(position_value, target_balance)
band = at_target_dust_band(target_balance)
if delta > band:
    return TERRITORY_SCRUM
if delta < -band:
    return TERRITORY_FOLD
return TERRITORY_AT_TARGET
```

#### The distance rule

After a Scrum, the next Fold must buy far enough below the Scrum's fill price to pay the fees of both trades. After a Fold, the next Scrum must sell far enough above the Fold's fill price. That distance is the Minimum Opposing Trade Distance: the Scrumming Interval plus the trading fee. A one percent interval with a 0.6 percent fee gives 1.60 percent. Where the interval is smaller than one fee, the distance is two fees, the fees a Scrum and its Fold pay together. The fee is the Trading Fee setting, or the highest fee the venue has charged this bot if that is higher. The distance never goes below 0 or above 50 percent.

Code: `src/trading/otd_math.py, in minimum_opposing_trade_distance_pct`; `src/trading/otd_math.py, in trading_fee_pct_from_config`

```python
interval, fee, extension = terms
if interval + extension < fee:
    return clamped_otd_pct(ROUND_TRIP_FEES * fee)
return clamped_otd_pct(interval + fee + extension)
```

A Fold Tranche's rebuy price also adds the band extension, read from the Bollinger Band at the time. The two-fee floor then compares the fee with the interval and the extension together. Entry 4 describes the band extension.

Code: `src/trading/otd_math.py, in DistanceSettings.distance_at_band`

Without this rule the bot could sell low and buy back higher, the one outcome the method exists to prevent. After a Scrum, the distance check starts once the position falls below the Target Balance. After a Fold, it starts once the position rises above it. The check measures from the fill price of the last Scrum or Fold, without the band extension. It refuses the opposite trade until price has moved the whole distance, and the refusal names the price it needs.

Code: `src/trading/gate_chain.py, in HysteresisGate.evaluate`; `src/trading/scrumming_bot.py, in ScrummingBot._update_opposing_hysteresis_state`

A bot started again from its save measures from the fill price of the last Scrum or Fold that the save names. Where the save names none, the check measures from the price at the moment it starts, until the next Scrum or Fold. The bot's log says so in a RESTORED DISTANCE line.

Code: `src/trading/scrumming/state_io.py, in restored_opposing_fill`; `src/trading/scrumming/state_io.py, in StateSerializerMixin._restore_opposing_fill`

#### Whole Unit Scrumming and its Single Unit Tolerance

A bot is a Whole Unit Scrumming bot while two things hold. Its market trades in steps of one whole unit or more. The smallest order on that market also costs more than the bot's Scrumming Interval share of its Target Balance. The Trading tab's [Select Asset Pair page](06-trading-tab.md#select-asset-pair-page) describes the same test.

Code: `src/trading/scrumming/sizing.py, in sector_variant`

A Whole Unit Scrumming bot waits to Scrum or Fold until the position's value is at least one unit's price away from the Target Balance. That distance is the Single Unit Tolerance. The tolerance equals one unit at the current price, so it moves with the price. Where the Scrumming Interval is wider than one unit, the bot waits for the interval.

Code: `src/trading/scrumming/sizing.py, in single_unit_tolerance_usd`; `src/trading/scrumming/sizing.py, in trade_trigger_usd`

```python
def single_unit_tolerance_usd(rule: Any, price: Any, quote_to_usd: Any = 1.0) -> float:
    if str(rule) != WHOLE_UNITS:
        return 0.0
    if type(price) not in (int, float) or type(quote_to_usd) not in (int, float):
        return 0.0
    if not (math.isfinite(price) and price > 0.0):
        return 0.0
    if not (math.isfinite(quote_to_usd) and quote_to_usd > 0.0):
        return 0.0
    unit_usd = float(price) * float(quote_to_usd)
    return unit_usd if math.isfinite(unit_usd) else 0.0
```

Each trade takes the whole units the Target Delta holds, rounded down. The position's value then lands within one unit's price of the Target Balance, and never past it. Take a bot holding 100 units with a Target Balance of $1,000. At a price of $10.05 it trades nothing. At $10.30 it sells 2 units, which leaves $1,009.40. At $9.70 it buys 3 units, which makes $999.10.

Code: `src/trading/scrumming/sizing.py, in tolerance_units`

No other bot runs the rules on this page that name Whole Unit Scrumming. The bot refuses a Whole Unit Scrumming rule that reaches a bot of another kind, and the log line names both kinds of bot. The Minimum Opposing Trade Distance and every other gate hold as on any market.

Code: `src/trading/bot_variants.py, in variant_reaches`

In both builds, the bot wizard's Whole-Unit Market notes show the Single Unit Tolerance in dollars at the current price.

Code: `src/gui/main_tabs/bot_wizard_surface.py, in tolerance_note`

On a Whole Unit Scrumming bot, a sale whose Fold Tranche cannot buy back its units plus one whole unit queues a Standing Tranche. Each Stack Tranche a buy opens holds whole units, at a price that sells them. [Standing Tranches and Standing Profits](#standing-tranches-and-standing-profits) and [Stack Tranches](#stack-tranches) describe both.

Code: `src/trading/scrumming/sizing.py, in short_of_whole_unit`; `src/trading/scrumming/sizing.py, in whole_unit_rungs`

#### The growth cap

The Maximum Target Growth Per Cycle caps how much the Target Balance can grow in one cycle. The cap is that percentage of the Target Balance less the growth this cycle has already added. Growth inside the cycle never raises the cap.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.cycle_growth_cap_usd`; `src/trading/scrumming/sizing.py, in cycle_growth_cap_usd`

```python
def cycle_growth_cap_usd(
    target_balance: float, consumed_usd: float, growth_pct: float
) -> float:
    """The per-cycle growth cap: ``growth_pct`` of ``target_balance`` less
    ``consumed_usd``, never below zero."""
    base = max(0.0, target_balance - consumed_usd)
    return base * (growth_pct / 100.0)
```

A cycle ends at each Scrum. Once the cycle has added growth, it also ends when price moves from one outer quarter of the Bollinger Band to the other. The cap then starts again.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_scrum_fill`; `src/trading/scrumming_bot.py, in ScrummingBot.tick`

The setting starts at 1 percent. A bot record that carries no such setting reads 1 percent as well.

Code: `src/trading/container/config.py, in target_growth_pct`

#### The gate lights

Each bot's row shows eighteen gate lights: ten on the Scrum side and eight on the Fold side. No light on the Fold side reads a tranche. The gate table on [the Indicator Voting Panel page](07-indicators.md#trading-gate-logic-chain) shows which gates each band rule lets through.

Code: `src/trading/gate_vocabulary.py, in _GATE_ORDER_SCRUM`; `src/trading/gate_vocabulary.py, in _GATE_ORDER_FOLD`

```python
_GATE_ORDER_SCRUM: tuple[str, ...] = (
    "TGT",
    "INT",
    "BB",
    "FIRE",
    "TA",
    "LS",
    "TRND",
    "HTF",
    "CB",
    "OTD",
)
```

#### The first buy

A bot has made its first buy once its own lots add up to its Target Balance. Each lot counts at the price the bot read when the lot joined its book, or else at its cost. The test allows a small gap: the largest of the at-target band, one size step and the trading fee's share of the Target Balance. A whole buy reads as made on any market, whatever the price does after the fill. The bot also needs at least one TA weight above zero.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_reaches_target`

The bot saves the fact that it made its first buy. No fill sets that fact, so it holds whatever way the coins reached the book. A bot that made its first buy and then lost the position does not owe another. A saved bot with no such record reads as made when it shows a fill or a tranche of its own. It also reads as made when it holds 1% of its Target Balance or more and has a weight above zero. At each start, every restored bot writes FIRST BUY MADE or FIRST BUY OWED in its log, with the reason.

Code: `src/trading/scrumming/state_io.py, in StateSerializerMixin.restore_first_buy_made`

While a bot owes its first buy, its Fold and its hedge top-up wait for the first-buy check. Price must sit within BB Tolerance of the lower Bollinger Band. There, the first buy waits only while zone timing reads price still going deeper. When price, or the low of the forming candle, reaches the lower band, the first buy goes ahead whatever the vote reads. Two things can still hold it. A band that moved more than 4.58 times its normal pace since the last check holds it, as it holds every Fold. [New Trading Rule 1](07-indicators.md#new-trading-rule-1) holds it while the forming candle is green.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._first_buy_read`; `src/trading/band_touch.py, in touch_read`

```python
touched = touch.side == FOLD_SIDE
racing = touched and touch.racing
lower = zone.lower or touched
waits = zone.fold_deeper and not touched
```

A new bot starts with all twelve TA weights at zero, so it has no vote. It makes no first buy until you press Save on Live's TA Weights page, and its log says so. With twelve zero weights, no holding makes a bot read as made. After Save, a bot that finds its whole Target Balance at the venue reads as made at its next check. A bot that finds less waits, and then a Fold buys the rest. A bot saved as made keeps that reading. Once the first-buy check clears, the Fold goes out as entry 11 describes under How a fold pays Fold Tranches.

Code: `src/trading/ta_engine.py, in new_bot_weights`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._first_buy_standing`

A bot that holds less than 1% of its Target Balance makes its first entry after the same check. It buys its Target Delta, the Target Balance less what it holds. Its wallet must hold that buy and its trading fee, after what the other bots on the exchange claim.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_initial_entry`

Paper and a Portfolio Battery walk make no first buy. Each opens a bot that already holds its Target Balance. A Back Test's bot also opens holding its Target Balance, on the Simulator's venue.

Code: `src/paper/paper_run.py, in opening_balance`; `src/simulator/back_test.py, in opening_position`

The Fold and the first entry both refuse to buy while the venue holds more of the coin than the bot's book shows. The bot first takes off what other bots on that venue hold. A gap of 1% of the Target Balance or less refuses nothing. A venue reply that leaves the coin out also refuses the buy. The bot corrects the venue's count for its own fills that the venue has not counted yet. A sale the venue has not counted yet refuses no buy.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._verify_buy_safe_or_refuse`; `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._held_units`

Each venue check writes one line in the bot's log, once in a stretch: VENUE COMPARE CLEAR, or the refusal. Both lines name what the venue holds past other bots, what the book shows, and the gap in dollars against the band. The refusal also says that the next holdings audit counts the extra coins first.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._unbooked_coin_refusal`

Each first-buy check writes one line in the bot's log. The line ends with the Max Cartridge Size the check ran under. When the check ran the vote, the line also names each weight above zero that the vote used.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._first_buy_terms`

A check that clears writes FIRST BUY READ CLEARED before the Fold or the hedge top-up, and INITIAL ENTRY before the first entry. Each line names why the check cleared. Either price sits at or past the lower band, whatever the vote reads, or zone timing reads price slipping. A check that a fast-moving band holds writes how many times its normal pace the band moved. That line also says the buy waits for a check where the band steadies.

Code: `src/trading/scrumming/tick_phases.py, in FirstBuyRead.cleared_by`

While a hold is in force, the bot's row names it, as the log does. One table gives each of the 17 holds its own line of words. The bot's status carries the words for the hold in force.

Code: `src/trading/gate_vocabulary.py, in FIRST_BUY_HOLD_WORDS`

## 2 - The Phantom Bot

While the Harvest-Fold method housed with the Scrumming Bot addresses several persistent and nagging questions around any given investment position (Should I buy more? Should I sell some? When? How much?), it does have the weakness of operating on a single timeframe. The Phantom Bot is another feature intended to optimize trade execution position. In this specific case, it allows a single Scrumming Bot to be inhibited by a higher timeframe signal with the intention of capturing alignments or disagreements so that trades are not being executed prematurely. The design intention here is that, for example, a 5m TF bot can be inhibited by a 15m, 30m or 1hr signal while maintaining a volatility watch on its primary TF. The intention is to build out this feature so that it obviates or reduces the need for multi-screen monitoring of individual assets.

#### What a phantom reads

A phantom watches the bot's market on a slower chart, its phantom timeframe. Each time it reads, it runs the same twelve indicators as its bot, at the bot's weights, and keeps their vote. It places no order and holds no coins. It reads once when it starts, and then once a minute, on the minute.

Code: `src/trading/phantom_balance.py, in PhantomBot._tick`; `src/trading/phantom_balance.py, in PhantomBot._run_loop`

A phantom asks for its candles the same way its bot does, through the shared candle store. The store answers from the set it holds until a new candle of that timeframe opens. A set that the bot or another reader already asked for is not asked for again. [The candles a phantom reads](08-tabs/history.md#the-candles-a-phantom-reads) describes the store.

Code: `src/trading/bot_container.py, in BotContainer._get_ohlcv`; `src/exchange/data_pool.py, in MarketDataPool.get_or_fetch_ohlcv`

Each read, the phantom also runs the bot's Scrum and Fold gate checks over its own candles, at the bot's own settings. It keeps what each gate says. Its band, FIRE and zone timing gates judge the band by the bot's BB Tolerance setting. The Scrum check reads the market as if the position stood above the Target Balance, and the Fold check as if it stood below. Five gates read the position, so they do not run there. The two Minimum Opposing Trade Distance gates among them show only the price a trade from the current price would need. No timeframe above the phantom's own counts, and the reading decides no trade. The Market Inspector shows the phantom's vote and gate readings in [the Phantom Bot HTF Signals zone](08-tabs/market-inspector.md#phantom-bot-htf-signals).

Code: `src/trading/ata_gate_scan.py, in timeframe_gates`; `src/trading/ata_gate_scan.py, in side_zone`; `src/trading/ata_gate_scan.py, in read_chain`; `src/trading/ata_gate_scan.py, in POSITION_BOUND_GATES`

```python
held = settings if settings is not None else scan_settings(symbol)
return scan_gates(
    symbol, timeframe, candles, summary, band_reading(candles, held), None, held
)
```

#### The higher-timeframe hold

Each time the bot checks the market, it asks its phantom set for the higher-timeframe reading. A phantom counts only when its timeframe is above the bot's own TA Timeframe and its vote has a confidence of 0.30 or more. Each phantom that counts weighs its confidence times the rank of its timeframe, and the heavier side gives the reading. A bot with no phantom running, or whose phantom has not read yet, gets no reading and no hold.

A bullish reading holds the Scrum, and a bearish reading holds the Fold. The settings SCRUM defers to higher-TF bullish and FOLD defers to higher-TF bearish turn each hold on or off, and both start on. The hold writes its cause where the bot lists what holds it: HTF-bullish on the Scrum side, HTF-bearish on the Fold side. The HTF gate light shows the hold.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.tick`; `src/trading/phantom_balance.py, in TimeframeCoordinator.get_higher_tf_bias`; `src/trading/gate_chain.py, in effective_gate_flags`; `src/trading/gate_chain.py, in HTFDeferGate.evaluate`

```python
blocks = (
    ctx.eff_htf_blocks_scrum
    if self.side == "scrum"
    else ctx.eff_htf_blocks_fold
)
if not blocks:
    return GateResult(passed=True)
label = "HTF-bullish" if self.side == "scrum" else "HTF-bearish"
return GateResult(passed=False, blocker_message=label)
```

When price, or the forming candle's high or low, reaches the band on the trade's side, the touch lets the trade past this hold. On the Fold side, the touch does so only while the band moves no faster than 4.58 times its normal pace.

Code: `src/trading/gate_chain.py, in GateChain.releases`; `src/trading/gate_chain.py, in TOUCH_RELEASED_GATES`

[The Indicator Voting Panel](07-indicators.md) shows the phantom's vote on its own row, beside the bot's own timeframe. Its Comp column blends the two votes.

Code: `src/gui/main_window.py, in MainWindow._refresh_dashboard`

#### The phantom lock

A phantom lock would hold both the Scrum and the Fold, inside the BB Tolerance zone and out, even at a touch of the band. The midline gate on each side holds while a lock is on. Each time the bot checks the market, it reads the locks of its own phantom set. It reads no lock while its phantom bots are off. No part of the program makes a lock, so no bot is ever locked. [The Indicator Voting Panel page](07-indicators.md) says where the lock shows.

Code: `src/trading/gate_chain.py, in MidlineGate.evaluate`; `src/trading/scrumming_bot.py, in ScrummingBot._refresh_phantom_lock`; `src/trading/phantom_balance.py, in TradeLock`; `src/trading/scrumming_bot.py, in ScrummingBot.tick`

```python
self._refresh_phantom_lock()
scrum_ok = not self._phantom_locked
fold_ok_midline = not self._phantom_locked
```

#### One phantom timeframe per bot

A bot runs one phantom timeframe at a time: the highest of the timeframes it holds. It sets the rest aside. Each bot has its own phantom set, so two bots on one asset each run their own phantom. The Phantom Bots tab names the set-aside timeframes on their own row, and the bot's log names them when its phantom starts. The save keeps the running timeframe and the set-aside ones, so no timeframe you chose is lost.

Code: `src/trading/phantom_balance.py, in one_active_phantom_timeframe`; `src/trading/phantom_balance.py, in PhantomBalanceManager.create_phantom_set`; `src/trading/scrumming_bot.py, in ScrummingBot.__init__`; `src/trading/bot_container.py, in BotContainer.get_full_state`

```python
active = max(ranked, key=tf_rank)
set_aside = sorted(
    [one for one in held if one != active],
    key=tf_rank,
)
return [active], set_aside
```

A timeframe you change while the bot runs takes effect the next time the bot starts its phantom. A running phantom keeps its timeframe until then. The Phantom Bots tab and the Simulator pick the running timeframe by the same rule.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.update_phantom_config`; `src/gui/main_tabs/phantom_bots_tab_surface.py, in chosen_timeframe`; `src/simulator/back_test.py, in phantom_timeframes_for`

#### The saved phantom settings

A bot whose save names no phantom timeframe takes the next timeframe above its own TA Timeframe that its venue serves. A bot drops any saved timeframe its venue does not serve. Its log names the dropped timeframes when its phantom starts. A bot whose only saved timeframe is dropped runs no phantom.

Code: `src/trading/phantom_balance.py, in default_phantom_timeframes`; `src/trading/scrumming_bot.py, in ScrummingBot.__init__`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._start_phantom_set`

```python
above = [
    one
    for one in TIMEFRAME_ORDER
    if one in allowed and is_higher_tf(one, parent_timeframe)
]
return above[:1]
```

A saved bot keeps three phantom settings: whether its phantom bots are on, the lock candle count, and its phantom timeframes. The save writes the timeframes only while the bot holds one. Paper and Simulator bots made in the bot wizard keep the same three. A save with no list of phantom timeframes is read for a single phantom timeframe instead.

Code: `src/trading/bot_container.py, in BotContainer.get_full_state`; `src/trading/container/config.py, in _restored_phantom_timeframes`; `src/paper/fleet_source.py, in wizard_record`; `src/simulator/fleet_source.py, in wizard_record`

An older save may carry a retired phantom setting that nothing writes now. Live, Paper and the Simulator still load that bot with its Target Balance intact. Each load keeps only the settings a bot still has.

Code: `src/trading/container/restore.py, in StateRestoreMixin.restore_bots_from_state`; `src/trading/container/config.py, in bot_config_kwargs`

The eleven timeframe names, from 1m to 1w, are written once in the program. The phantom's timeframe order, the bot wizard, the Settings window, the Phantom Bots tab and the Comp column all read that one list.

Code: `src/exchange/timeframes.py, in ALL_TIMEFRAMES`; `src/trading/phantom_balance.py, in TIMEFRAME_ORDER`; `src/gui/main_tabs/bot_wizard_surface.py, in PHANTOM_TIMEFRAMES`; `src/gui/main_tabs/settings_dialog_surface.py, in PHANTOM_TIMEFRAMES`; `src/gui/main_tabs/phantom_bots_tab_surface.py, in TIMEFRAMES`; `src/gui/main_tabs/indicator_panel_surface.py, in TIMEFRAME_ORDER`

#### The Phantom Bots tab

The tab's status box shows seven rows. The first two say whether phantom bots are on and whether they have started. The third lists the timeframes the bot holds. The fourth and fifth list the timeframes the venue dropped and the timeframes set aside. The sixth lists the timeframes at or below the bot's own TA Timeframe. The seventh shows the lock state. Paper and the Simulator build the tab with Live's own builder, so their bots show the same rows.

Code: `src/gui/main_tabs/phantom_bots_tab_surface.py, in PhantomBotsTabModel.build`; `src/gui/main_tabs/bot_live_settings_surface.py, in tab_bot`; `src/gui/paper/paper_phantom_bots_tab_surface.py, in build_view_model`; `src/gui/main_tabs/phantom_bots_tab_surface.py, in BOT_REQUEST_ROW`

```python
BOT_REQUEST_ROW: tuple = (
    (REQUEST_ENABLED, ENABLED_ATTRIBUTE, False),
    (REQUEST_STARTED, STARTED_ATTRIBUTE, False),
    (REQUEST_TIMEFRAMES, TIMEFRAMES_ATTRIBUTE, None),
    (REQUEST_DROPPED, DROPPED_ATTRIBUTE, None),
    (REQUEST_SET_ASIDE, SET_ASIDE_ATTRIBUTE, None),
    (REQUEST_LOCKED, LOCKED_ATTRIBUTE, False),
    (REQUEST_LOCK_TIMEFRAME, LOCK_TIMEFRAME_ATTRIBUTE, DEFAULT_LOCK_TIMEFRAME),
)
```

Two rows list timeframes left out of the higher-timeframe reading: the ones the venue dropped, and the ones at or below the bot's TA Timeframe. The Comp column's tool tip lists that second group too.

Code: `src/gui/main_tabs/phantom_bots_tab_surface.py, in below_parent_timeframes`; `src/gui/main_tabs/indicator_panel_surface.py, in comp_skipped_tooltip`

Above the timeframe picker, a note in both builds gives the one-phantom rule and lists the candle sizes the bot's venue offers. The tab refuses a pick at or below the bot's TA Timeframe, and a pick the venue does not offer. A line under the picker then says why. The same line names a saved timeframe the venue does not offer. It also names a saved timeframe the tab does not list, with the timeframe the picker shows in its place. Both builds draw that line.

Code: `src/gui/main_tabs/phantom_bots_tab_surface.py, in timeframe_hint`; `src/gui/main_tabs/phantom_bots_tab_surface.py, in timeframe_refusal`; `src/gui/main_tabs/phantom_bots_tab_surface.py, in stored_timeframe_notice`

In the React build, a change the tab cannot take shows a line at the top of the tab. The line names the setting and says nothing moved. The same refused change, sent again, replaces that line instead of adding a second one. The Qt build has no such line. A change the tab takes shows neither line.

Code: `src/gui/main_tabs/phantom_bots_tab_surface.py, in step_refusal_text`; `src/gui/main_tabs/phantom_bots_tab_surface.py, in PhantomBotsTabModel.note_steps`

The P&L column shows a dash. A phantom places no order and holds no coins, so it reports no profit. The dash is the same mark the Comp column shows for a reading it cannot make. A profit figure that did arrive would print, a profit of exactly zero as $+0.0000. A figure that is not a usable number shows the dash.

Code: `src/trading/phantom_balance.py, in PhantomBot.get_status`; `src/gui/main_tabs/phantom_bots_tab_surface.py, in phantom_pnl_text`

The per-phantom table shows one row for each phantom. A phantom that fails to answer, or answers nothing, still gets a row, with a question mark for its timeframe and its state. The Configured timeframes row reads the same for a running Live bot as for a Paper or Simulator bot.

Code: `src/gui/main_tabs/phantom_bots_tab_surface.py, in phantom_status`; `src/gui/main_tabs/phantom_bots_tab_surface.py, in phantom_row`; `src/gui/main_tabs/phantom_bots_tab_surface.py, in configured_timeframes`

## 3 - The Landing Strip

Perhaps the earliest assumption that hit me the most and really presented the catalyzing challenge to creating all of my alternate trading methods, is that you cannot predict what the market will do and after only a short while of actively trading I asked the questions: “But what if I don’t have to?” “What if I decide that I do not have to speculate at all?” I do not remember exactly when I first used the term but I think it was when I was trading ADA and XLM some years ago while participating in a Telegram group with some psytrance friends and associations called the Better Bitcoin Bureau. The name changed a few times but this is the one I recall.

The concept emerged from my persistent use of Heikin-Aishii candles. I had decided on this candle style early just by intuition. I could say it was because I “felt it looked nicer” but that does not quite capture the magnetism. To me, they just structurally make more sense and are less sloppy than traditional candles. What I began to observe over and over was the propensity for crypto markets to form long, tapering structures from these candles and that the likelihood of market reversal could be pinned to 1) the landing strip length and 2) its proximity to the Bollinger Band. Further, I found that those markets that formed these on 1D or higher timeframes would often have explosive breakouts like a volcano that had charged up to blow out. These findings can be historically verified and back tested. I manually performed this observation all the way down to 1 minute trading and found that it was only at this lowest TF that it started to exhibit sub-50% reliability. Given this, the concept has been transposed into Acervator as a core component and trading logic gate with the number of candle strip candles being a user configurable setting.

Now: the Landing Strip holds no trade, and its LS gate light never names a hold. Inside the BB Tolerance zone, a longer strip makes the bot trade sooner. The Landing Strip Candles setting sets the shortest strip that counts.

Code: `src/trading/vote_boost.py, in landing_strip_steps`; `src/trading/vote_boost.py, in read_zone`; `src/trading/gate_vocabulary.py, in gate_light_row`

This is also where I should mention that I am not at all a quant or mathematical trader. I consider myself a visual or tactical trader that focuses on market reversals. I have taught myself to visually interpret price chart structure using a given set of indicators used by countless other technical analysts. When looking at some of the labeling within Acervator, however, one will readily see military references and hints at how I view asset accumulation as something akin to progressive territory capture on a perpetual gameboard. The less skilled traders are surrendering it with every cycle of the market.

#### How the platform reads a Landing Strip

Each time the bot checks the market, it places price inside the Bollinger Band. It marks a Landing Strip when price sits within BB Tolerance of one band or past it, but not of both bands at once. The newest Heikin Ashi candles must also be tight. A candle is tight when its body is at most 3 percent of its own high-to-low range. The strip needs at least the Landing Strip Candles count of tight candles in a row, newest first. The bot's log then writes a LANDING STRIP line that names the band and the count.

Code: `src/trading/indicators/bb_proximity.py, in bb_tolerance_reading`; `src/trading/indicators/bb_proximity.py, in detect_bb_proximity`; `src/trading/indicators/bb_proximity.py, in CONSOLIDATION_THRESHOLD_PCT`; `src/trading/scrumming_bot.py, in ScrummingBot.tick`

Inside the BB Tolerance zone, the bot waits while the vote says price is still going deeper. Near the upper band that vote is bullish, and near the lower band it is bearish. It waits only while the vote's confidence reaches a bar. When the vote turns, or its confidence falls under the bar, the zone timing lets the trade go. The bar starts at the line entry 5 describes, just above what the two heaviest indicators reach alone.

Code: `src/trading/vote_boost.py, in read_zone`; `src/trading/vote_boost.py, in zone_timing`

The Landing Strip raises that bar. The bot counts the newest run of shrinking Heikin Ashi bodies, each under 90 percent of the one before it. Once the run reaches the Landing Strip Candles count, each candle in it raises the bar by the Landing Strip Boost setting. That setting starts at 0.13 percent. So a longer strip makes the bot trade sooner.

Code: `src/trading/vote_boost.py, in landing_strip_steps`; `src/trading/indicators/landing_strip.py, in tapering_run`; `src/trading/container/config.py, in LANDING_STRIP_BOOST_PCT_DEFAULT`

```python
def landing_strip_steps(run: int, minimum: int) -> int:
    """``run`` tapering candles as Landing Strip steps; 0 under Landing Strip Candles ``minimum``."""
    return int(run) if int(run) >= max(1, int(minimum)) else 0
```

A strip does not make the vote bullish or bearish, and it adds nothing to the confidence floor. The LS gate light lights in the Scrum row for a strip at the upper band. It lights in the Fold row for a strip at the lower band. It stays dark while that row's TA light shows a hold or an override. It never holds a trade. The Market Inspector finds strips with its own detector, on the charts it scans.

Code: `src/trading/ta_engine.py, in vote_sides`; `src/trading/gate_vocabulary.py, in gate_light_row`; `src/trading/market_inspector.py, in MarketInspector._analyze_tf`

Closed candles near the band raise the bar too. A candle counts when it closes within BB Tolerance of the band or past it, or its wick reaches the band. Each must have a smaller body in the move's direction than the one before it. From the second such candle in a row, the bar rises by 500 percent, and by 500 percent more for each candle after that. At 500 percent the bar sits above any confidence a vote can reach. For a bot with any weight above zero, the line it starts from is never under what two of the twelve indicators reach. So from the second such close, the bot trades at once, unless another hold such as the Minimum Opposing Trade Distance stops it.

Code: `src/trading/band_touch.py, in zone_close`; `src/trading/vote_boost.py, in close_steps`; `src/trading/vote_boost.py, in close_step_share`; `src/trading/container/config.py, in BOOST_PCT_MAX`

A body as large as the one before it ends the run, so a trend that keeps going adds no step. Near the lower band, the same count reads falling candles for a Fold.

Code: `src/trading/band_touch.py, in move_body`; `src/trading/band_touch.py, in successive_closes`

```python
for candle, band in zip(reversed(closed), reversed(bands)):
    body = move_body(candle, side)
    if not zone_close(candle, band, side, tolerance_pct):
        break
    if later is not None and not later < body:
        break
    run += 1
    later = body
return run
```

## 4 - Bollinger Band Travel Detection

Allowing a strategy to “see” where it is in relation to local width of the Bollinger Band is another aspect of treating the immediate market as a region on a map through which a stack of tokens is traveling. Along the route, we are able to offload surplus at the peaks and pick up additional supplies in the next valley. This is used in combination with Minimum Opposing Trade Distance. The complete question then becomes “Has the market traveled 70% (default), is current price X% distant from the most recent trade event, and is Target Delta not zero? When combining these gates with the (Technical Analysis) Indicator Voting Panel and Landing Strip Detection, you have a full market structure detection suite that is able to incrementally adjust a position’s size and generate recurring profits or growth with each market cycle.

Now: band travel counts only while the Target Delta is above zero, a surplus to sell. There it lifts the trend hold, so a Scrum can go out. The Fold side reads no band travel. There, the Band Travel setting instead widens the distance a Fold Tranche's rebuy price sits below the Scrum that opened it.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.tick`; `src/trading/otd_math.py, in band_extension_pct`

#### Band travel

Each time the bot checks the market, it measures how far price has moved since the bot's last trade. It compares that move with the distance between the lower and upper bands. When the move reaches the Band Travel share of that distance, and the Target Delta is above zero, the bot marks band travel. Band Travel starts at 70 percent, and the bot wizard offers 0 to 100.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.tick`; `src/trading/container/config.py, in BotConfig`; `src/gui/main_tabs/bot_wizard_surface.py, in NUMBER_FIELDS`

Band travel lifts the trend hold. That hold stops a Scrum while more than 13 of the last 20 candles closed up. The setting SCRUM holds in sustained uptrend turns it on or off, and it starts on. A surplus of twice the Scrumming Interval lifts the hold too. Inside the BB Tolerance zone the trend hold does not hold at all, so band travel matters outside the zone. Band travel has no gate light of its own.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.tick`; `src/trading/gate_chain.py, in effective_gate_flags`; `src/trading/gate_chain.py, in ZONE_RELEASED_GATES`; `src/trading/gate_vocabulary.py, in _GATE_ORDER_SCRUM`

Band Travel also widens the distance a Fold Tranche waits for. A Fold Tranche buys back at or below a rebuy price under the price of the Scrum that opened it. That gap is the Minimum Opposing Trade Distance with the band extension added. The band extension is the Band Travel share of the distance between the bands, as a percentage of the middle band. With bands 4 percent of the middle band apart, a Band Travel of 70 percent adds 2.8 percent. A Band Travel of 0 adds nothing. Where the interval and the extension together are less than one fee, the distance is two fees. So a narrow band never brings the distance under the fees of a sale and its buy-back.

Code: `src/trading/scrumming/sizing.py, in tranche_rebuy_price`; `src/trading/otd_math.py, in DistanceSettings.distance_at_band`; `src/trading/otd_math.py, in band_extension_pct`

```python
span = float(upper) - float(lower)
price = float(reference_price)
travel = float(travel_pct)
if travel <= 0.0 or span <= 0.0 or price <= 0.0:
    return BAND_EXTENSION_ABSENT_PCT
return span * (travel / 100.0) / price * 100.0
```

## 5 - Position-Aware Technical Analysis

Traditional TA treats a signal (e.g., RSI > 70) as context-independent. Position-Aware TA encodes the current Bollinger Band position as context: RSI > 70 near the upper band confirms overbought (sell bias), but RSI > 70 near the lower band is a failed oversold — a trap for mean-reversion buyers. The system applies this inversion systematically across all oscillator signals. In other words, it attempts to strengthen the price to Bollinger Band relationship by reading additional indicators with relation to it. If you have the landing strip, band travel, opposing trade distance, and a bullish or bearish confidence score from the Indicator Voting Panel, it is likely a trading event will occur. In the end, many of these functions were layered in one after the other until I saw the platform take most trades that I would myself manually execute most of the time.

Now: the band position does not turn every oscillator signal around, and the program never reads RSI against the band. After the vote, where price sits in the band eases or tightens the confidence each side's trade needs. That reading uses the Vortex, MACD, Stochastic RSI and Ichimoku votes and the recent swing. Inside the BB Tolerance zone, four indicators' own reversal readings count as votes for the turn.

Code: `src/trading/vote_floor.py, in position_boost`; `src/trading/vote_boost.py, in radar_signals`

#### The band position on the vote

The band position is where price sits between the lower band, at 0, and the upper band, at 1. It reads under 0 below the lower band and over 1 above the upper band. After the indicators vote, each side of the market works out its own boost from that position and the votes. The sale's boost looks at the upper quarter of the band, a position over 0.75. The buy's boost is its mirror and looks at the lower quarter, under 0.25. Both also look at the middle of the band, from 0.35 to 0.65.

For the sale, a bullish Vortex vote over 0.5 confidence adds 0.12 at the upper band. A bullish Vortex vote in the middle takes 0.05 away. A bullish MACD vote over 0.3 confidence adds 0.08 at the upper band, and a bullish MACD vote in the middle takes 0.03 away. A Stochastic RSI vote over 0.7 confidence adds 0.10 when bearish, and takes 0.08 away when bullish, wherever price sits. An Ichimoku vote adds 0.05 when bullish, and takes 0.05 away when bearish, wherever price sits. The swing counts once the bot holds 60 candles. It compares the newest 20 candles with the 20 before them. A higher high and a higher low add 0.05 at the upper band and take 0.08 away in the middle. A lower high and a lower low add 0.05 wherever price sits.

For the buy, each term is the mirror. A bearish Vortex vote over 0.5 confidence adds 0.12 at the lower band, and a bearish Vortex vote in the middle takes 0.05 away. A bearish MACD vote over 0.3 confidence adds 0.08 at the lower band, and takes 0.03 away in the middle. A Stochastic RSI vote over 0.7 confidence adds 0.10 when bullish, and takes 0.08 away when bearish, wherever price sits. An Ichimoku vote adds 0.05 when bearish, and takes 0.05 away when bullish, wherever price sits. A lower high and a lower low add 0.05 at the lower band and take 0.08 away in the middle. A higher high and a higher low add 0.05 wherever price sits.

Code: `src/trading/indicators/bb_proximity.py, in detect_bb_proximity`; `src/trading/vote_floor.py, in position_boost`; `src/trading/vote_floor.py, in side_frame`; `src/trading/vote_floor.py, in VOTER_FAVOURS`; `src/trading/vote_floor.py, in swing_favour`

```python
deeper, turn = DEEPER_WAY[side], TURN_WAY[side]
position = float(band_position)
if side == SCRUM_SIDE:
    at_band = position > UPPER_ZONE_FLOOR
else:
    at_band = position < LOWER_ZONE_CEILING
in_middle = MIDDLE_ZONE[0] <= position <= MIDDLE_ZONE[1]
```

A Live bot and the Market Inspector scan both work out the boost this way. A Paper bot and a Portfolio Battery walk do so through the Simulator's vote reader. A Back Test and a Validation run do so in the Simulator's copy of Live's bot. So every one of them moves each side's floor by that side's boost, on the same votes.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.tick`; `src/trading/ata_gate_scan.py, in build_context`; `src/simulator/back_test.py, in ta_direction`

Each side's boost eases or tightens the confidence that side's trade needs, its confidence floor. The floor is 0.25 divided by one plus the boost. A sale needs a bullish or neutral vote at or above the sale's floor. A buy needs a bearish or neutral vote at or above the buy's floor. A boost of plus 0.12 gives a floor of 0.2232, and a boost of minus 0.05 gives 0.2632. Without the hunger skew that entry 8 describes, the terms above keep each boost between minus 0.29 and plus 0.40. The terms alone then put the floor between 0.1786 and 0.3521.

Code: `src/trading/vote_floor.py, in confidence_floor`; `src/trading/ta_engine.py, in vote_sides`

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

The floor never falls to the line, the confidence the two heaviest indicators reach when they agree fully and every other indicator reads nothing. The line uses the bot's own weights, and it leaves out any indicator that sits the vote out. At equal weights the line is 0.1667, and at the default weights it is 0.1966. A floor that would fall to the line or under it sits just above the line instead. So no two indicators can clear a floor alone. At equal weights the line reaches 0.25 once four of the twelve indicators sit the vote out. At the default weights it does so once the three lightest sit out. A bot whose weights are all zero has a line of zero, so the line never moves its floor.

Code: `src/trading/ta_engine.py, in two_indicator_ceiling`; `src/trading/ta_engine.py, in three_indicator_floor`; `src/trading/ta_engine.py, in DEFAULT_WEIGHTS`

Each indicator votes from its own candles. Of the indicators, only the Bollinger Band, band proximity and Landing Strip readings work out where price sits in the band. RSI and Stochastic RSI never read the band. Inside the BB Tolerance zone, the zone timing reads four indicators again: Vortex, MACD, Stochastic RSI and ADX. One that votes for price going deeper counts as a vote for the turn when its own reversal reading shows the turn starting. [The BB Tolerance rows on the Trading Tab page](06-trading-tab.md#trading-parameters) describe the zone timing.

Code: `src/trading/vote_boost.py, in radar_signals`; `src/trading/vote_boost.py, in REVERSAL_READINGS`

On the first bar after the MACD histogram changes colour, every vote reads the MACD the way the new colour points. Rising bars read bullish, and falling bars read bearish. Its confidence is its own reading that way, or how near price sits to the band that turn moves away from, whichever is larger.

Code: `src/trading/vote_boost.py, in colour_turn_signals`; `src/trading/vote_boost.py, in turn_proximity`; `src/trading/indicators/macd.py, in colour_turn`

## 6 - Market Inspector

This addition was, like the Phantom Bot above, a move towards making Acervator “hyper-vigilant” of hypothetical opportunities that take the form of oppositional trades (assets that move inversely to one another) and bot swarm network topologies. The bot swarm itself will be covered in a moment but basically this feature allows for the creation of custom capital reinforcement networks where profits are configured to flow between positions in a manner that can potentially strengthen a portfolio faster than just focusing on single, isolated bot instances.

The Market Inspector is designed to analyze the broader market for groups of assets from which to build topologies and identify non-active assets that could be traded in opposition to active positions. Its findings can be pushed to the Simulator for historical back testing, to the Paper Trader for live market and real time validation, and, of course, Live Trading should the user choose to do so.

Now: the Inspector pairs any long-signal market with any short-signal market, whether or not a bot trades either one. Live takes no push from the Inspector. Adopt on a topology makes its live bots and wires instead.

Code: `src/trading/market_inspector.py, in MarketInspector._find_opposing_pairs`; `src/gui/main_tabs/market_inspector_surface.py, in candidate_push_actions`; `src/gui/main_window.py, in MainWindow._adopt_topology_proposal`

#### What the Inspector finds and where it sends it

Each Refresh reads the busiest markets on every connected crypto venue, else on the public reads of the platform's public exchange. It reads each market's daily candles, and its weekly candles too. Where a venue serves no weekly candles, the program builds them from the daily ones. [Fetching](08-tabs/market-inspector.md#fetching) describes the read.

Code: `src/exchange/market_inspector_fetcher.py, in fetch_htf_universe`; `src/exchange/market_inspector_fetcher.py, in _fetch_one_symbol`; `src/exchange/market_inspector_fetcher.py, in weekly_from_daily`

The Inspector scores each market on each timeframe it read. A market reads long or short only when two of its timeframes sit at the same extreme of the Bollinger Bands. A long-signal market and a short-signal market make a candidate pair when their 30-day returns move against each other. A test for a long-run balance between their two prices then decides the pair. [Opposing Pairs](08-tabs/market-inspector.md#opposing-pairs) describes both tests.

Code: `src/trading/market_inspector.py, in MarketInspector._score_market`; `src/trading/market_inspector.py, in MarketInspector._find_opposing_pairs`

The topology pane proposes small groups of bots joined by wires, from what the last Refresh read. [Right half: topology proposals](08-tabs/market-inspector.md#right-half-topology-proposals) describes them.

Code: `src/trading/topology_proposals.py, in detect_all_topologies`

Push to Sim and Push to Paper send an open pair or topology to the Simulator or the Paper Trader. Adopt opens the Bot Wizard for each new bot of a topology, then draws its wires on the live fleet. [Push to the Simulator, the Paper Trader and Live](08-tabs/market-inspector.md#push-to-the-simulator-the-paper-trader-and-live) and [Adopt](08-tabs/market-inspector.md#adopt) describe the presses.

Code: `src/gui/main_tabs/market_inspector_surface.py, in candidate_push_actions`; `src/gui/main_window.py, in MainWindow._adopt_topology_proposal`

## 7 - Bot Swarm and Smart Wire Network w/ Provenance Tracking

The Bot Swarm, which is how I presented the concept to Claude, is my version of a capital reinforcement network. At the Exchange level (swarms cannot be connected across multi-API boundaries) profit from individual bots can be routed to others with such outputs being termed Wire Credits since they are sent and received along Smart Wires which connect the bots. Each such wire can have its own flow rate. The network nodes are designed to protect a given bot from excessive outflows which would cripple its own growth capacity. The other piece of this is that Wire Credits are Provenance tracked which allows outflows to eventually start sending profits back to the originating bot with the over-arcing philosophy being long-term investment with accumulation and position strengthening rather than just sitting around waiting for a good outcome that might not arrive.

Now: a wire moves money only between bots on one exchange and in one currency. A wire to a bot on another exchange, or in another currency, can be drawn, and it carries nothing. A wire's money arrives as Wire Credit, and only a fold spends it. Each credit keeps the id of the bot that sent it. No part of the program sends Profit back to that bot.

Code: `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._shares_wallet`; `src/trading/scrumming/sizing.py, in settle_fold_plan`; `src/trading/smart_wire.py, in SmartWireManager.book_transfer`

In combination with the Market Inspector, the Bot Swarm can receive and deploy groups of pre-configured and pre-connected bot clusters that immediately begin participating in the market. This layer, along with future portfolio-level algorithms, will enable the fully automated and persistent execution of complex trading strategies from a single terminal window.

Now: Adopt in the Market Inspector makes the bots of a topology, one Bot Wizard at a time. It then draws the wires, as entry 6 describes.

Code: `src/gui/main_window.py, in MainWindow._adopt_topology_proposal`

#### How a wire carries Profit

The wire manager holds the wires and one ledger for each bot. A wire names a sending bot, a receiving bot and a percentage.

Code: `src/trading/smart_wire.py, in SmartWireManager`; `src/trading/smart_wire.py, in SmartWireManager.register_wire`

A scrum and a Manual Fire sale send each wire its percentage of the sale's Profit. The Profit is what the sale's dollars hold past the cost of buying back the units it sold. That buy-back is priced at the Minimum Opposing Trade Distance below the sale, with the buy fee. The Profit is never below zero. The wires together never take more than the whole Profit.

Code: `src/trading/scrumming/sizing.py, in sale_profit_usd`; `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._route_scrum_proceeds_via_wires`

A detonation and the exit of a Shadow Tranche queue no buy-back, so every dollar of their sale counts as Profit. The distribution sale and a fold send nothing along a wire.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._route_unfoldable_proceeds`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_dist_fill`

An outflow cap can lower each wire's percentage, so the sending bot keeps what its own next fold and growth need. The cap holds back two amounts from the sale's Profit. The first is the cash a fold of one Scrumming Interval would lack, times a factor. The factor is 0.2 when the sale price is at the top of the bot's Bollinger band, and it rises in a straight line to 2.0 at the bottom. It is also 2.0 while the bot has read no band. The cash is the venue's free dollar balance on Live and the bot's own cash in Paper. The second is the part of the Maximum Target Growth Per Cycle that the bot's sale dollars do not yet cover. That count holds the dollars of its scrums and Manual Fire sales since its last fold. A fold from the tick and a Manual Fire buy each start that count again at zero. Paper keeps the same count for its own sales, and each of its folds starts it again. The part of the Profit left after both, as a percentage, is the cap. Each wire's percentage stays at or under the cap divided by the number of wires. A cap under 1 percent sends nothing. Live and Paper read the cap through one function, each from its own bot's figures.

Code: `src/trading/smart_wire.py, in wire_outflow_cap_pct`; `src/trading/smart_wire.py, in compute_safe_outflow_pct`; `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._outflow_cap_pct`; `src/paper/paper_wire.py, in PaperWireManager.distribute_sale_profit`; `src/trading/scrumming_bot.py, in ScrummingBot.reset_swos_cycle`

A wire books whole cents and carries the rest. A share under one cent waits on the wire until the carried total reaches one cent. Each wire writes one line in the bot log for each sale, and that line shows in the Trading Gate Activity pane.

Code: `src/trading/smart_wire.py, in wire_booking`; `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._route_one_wire`

A bot's wires together carry at most 100 percent of its Profit, and no share is below zero. The drag box and Quick Routing refuse a save that breaks either rule, and say why on the screen. The wire manager refuses it again before it keeps the wire.

Code: `src/trading/smart_wire.py, in wire_set_refusal`; `src/gui/main_tabs/bot_visualizer_surface.py, in board_refusal`; `src/gui/main_tabs/bot_visualizer_surface.py, in routes_refusal`; `src/trading/smart_wire.py, in SmartWireManager.register_wire`

```python
total = wire_total_pct(held)
if total > WHOLE_PCT:
    return SET_PAST_WHOLE_FORMAT.format(total=total, whole=WHOLE_PCT)
return None
```

A saved set of wires past 100 percent still loads. Each sale then scales every share by 100 over the total, so the wires carry the whole Profit and no more. The Bot Swarm tab of a bot's settings window shows whether each wire carries money, as [the window's other tabs](06-trading-tab.md#the-windows-other-tabs) state.

Code: `src/trading/smart_wire.py, in scaled_wire_pct`; `src/trading/scrumming/wire_routing.py, in WireRoutingMixin.wire_carry`

#### Provenance

An arriving Wire Credit lands only on Fold Tranches whose Min rebuy $ sits below the position's venue VWAP. No setting sizes it. Each open Fold Tranche except a Standing Tranche takes an even share. The share of one at or above the VWAP goes down to the highest-priced one below it.

Code: `src/trading/scrumming/wire_routing.py, in WireRoutingMixin.apply_wire_income`; `src/trading/scrumming/sizing.py, in wire_landing_shares`

```python
below = [at for at, one in enumerate(thresholds) if below_vwap(one, vwap)]
shares = [0.0] * count
if not below:
    return shares
top = max(below, key=lambda at: float(thresholds[at]))
for at in range(count):
    shares[at if at in below else top] += 1.0 / count
```

Where no Fold Tranche sits below the VWAP, or no venue VWAP was read in this run, the credit waits in the pool. The pool lands by the same rule after each sale that queues Fold Tranches, and after each venue read of the VWAP. A Fold Tranche whose own sale dollars are spent gives its credits back to the pool.

Code: `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._park_wire_credits`; `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._land_pending_wire_credits`; `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._return_wire_credits_to_pool`

A Standing Tranche takes no credit. A credit that finds only Standing Tranches open waits in the pool, and the bot log says why.

Code: `src/trading/scrumming/sizing.py, in wire_credit_tranches`; `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._wire_wait_reason`

Each credit on a Fold Tranche keeps the id of the bot that sent it. No part of the program sends Profit back by that id. A Fold Tranche keeps its 20 newest credit entries. Older ones fold into one running total, kept for each sender, so the sums stay exact.

Code: `src/trading/scrumming/wire_routing.py, in _roll_wire_credit_overflow`

No part of the program funds a new bot out of another bot's profit. Each new bot's ledger names only its own starting capital, as SEED.

Code: `src/trading/smart_wire.py, in SmartWireManager.register_bot`; `src/trading/container/registry.py, in BotRegistryMixin.register`

## 8 - Hunger and Satiety Indices

These elements were implemented as part of an effort to boost accumulation and scrumming performance in longer term bearish or bullish conditions that might not latch all logic gates to trigger a fold or scrum despite the Target Delta not being zero. This piece adds a factor to the bot that makes it more aggressively evaluate subsequent candles and will increase its likelihood of executing the re-zeroing action. This allows for trades to be executed in the hypothetical ‘dead zone’ between Minimum Opposing Trade Distance and the lower or upper Bollinger Band extent if the candle structure begins to float or cruise within it for too long.

#### Hunger and satiety

Hunger is off on every bot until its Hunger box is ticked. Hunger counts the candles that pass in the dead zone while the position is off target and nothing fills. Satiety sets the count back to zero. The higher the count, the lower the TA confidence floor, so after a long idle stretch a weaker vote clears it.

Each Scrumming bot in Live, Paper and the Simulator has a Hunger tick box and a Hunger Pace box. The pace is the number of idle candles that takes hunger to its ceiling of 0.20. Each idle candle adds the ceiling divided by the pace. While the box is not ticked, or no pace is typed, a candle adds nothing.

Code: `src/trading/container/config.py, in hunger_gain_per_candle`

Each time the bot checks the market, each new candle of its TA timeframe adds one to the count, but only in the dead zone. The first candle there only starts the count. The dead zone needs three things. The Target Delta is large enough to trade. The Minimum Opposing Trade Distance does not hold the trade. Price has not reached the band on that side: under the upper band for a Scrum, over the lower band for a Fold.

Code: `src/trading/vote_floor.py, in count_hunger_candle`; `src/trading/vote_floor.py, in in_hunger_zone`; `src/trading/scrumming_bot.py, in ScrummingBot._count_hunger_candle`

```python
if not distance_clear or band is None:
    return False
if delta > 0:
    return price < band.upper
if delta < 0:
    return price > band.lower
return False
```

A candle outside the dead zone adds nothing, and the count stays. While a hard circuit breaker holds the bot, the count does not grow. A fill sets the count to zero, and so does a return to the at-target band. The count lives in memory, so a restart starts it at zero.

Code: `src/trading/scrumming/circuit_breakers.py, in CircuitBreakerMixin._tick_breaker_holds`; `src/trading/scrumming_bot.py, in ScrummingBot._sate_hunger`

A Paper bot and each step of a Portfolio Battery walk count by the same rule. Each sets the count to zero at its own fill and inside the at-target band. Paper and the walk keep no Minimum Opposing Trade Distance, so for them the dead zone starts at the interval.

Code: `src/trading/vote_floor.py, in next_hunger`; `src/simulator/back_test.py, in tape_hunger`

The holding replay counts by the same rule in each run that holds a position. It reads the Minimum Opposing Trade Distance as Live does. A recorded fill and a fill the replay makes each set the count to zero.

Code: `src/simulator/holding_replay.py, in holding_read`

The hunger skew is the count times the gain, and it never goes above the ceiling. It adds to each side's position boost, so each side's floor is 0.25 divided by one plus their sum. A floor that would fall to the two-indicator line still sits just above it, as entry 5 describes. Hunger at its 0.20 ceiling, with no boost, puts the floor at 0.2083.

Code: `src/trading/vote_floor.py, in hunger_skew`; `src/trading/vote_floor.py, in side_floors`; `src/trading/vote_floor.py, in confidence_floor`

Hunger eases the floor of the Scrum chain and the Fold chain only. The distribution sale and the hedge top-up read the floor without it. Inside the BB Tolerance zone, zone timing decides when the bot trades, against a line hunger does not move. Hunger acts only on a trade the vote decides outside the zone.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.tick`

The bot log names hunger while it acts. A HUNGER line gives the count and the floor that hunger alone sets. A SATIETY line names the fill, or the return to target, that ended it.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._count_hunger_candle`; `src/trading/scrumming_bot.py, in ScrummingBot._sate_hunger`

## 9 - Accumulation Shadows

The Accumulation Shadow was invented as a means of taking maximum advantage of long term and bearish conditions. It allows for a Scrumming to create a Shadow of itself that focuses on accumulating a smaller chunk of the target asset during a bearish regime. The shadow is allowed to accumulate downward but does not scrum. It was a bullish regime to be dedicated and then detonates thereby claiming all of its profits at once. Shadows operate in parallel with their parent bots and will be listed as Shadow Tranches once they are fully implemented.

Now: off on every bot until its Accumulation Shadow box is ticked. A scrum in a bearish regime then marks the Fold Tranches it queues. A fold from the tick pays a marked Fold Tranche that its price reaches. The units that the Fold Tranche's own sale dollars buy, past the units its scrum sold, go to a Shadow Tranche. A bullish regime sells each Shadow Tranche once price reaches its floor. The bot's Stack Tranches tab lists each Shadow Tranche, with SHADOW in its Mode column.

Code: `src/trading/scrumming/shadow.py, in ShadowTrancheMixin._mark_shadow_rows`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_calibrating_fill`; `src/trading/scrumming/shadow.py, in ShadowTrancheMixin._tick_shadow`; `src/gui/main_tabs/stack_tranches_tab_surface.py, in compose_shadow_rows`

#### The switch and the regime

A shadow is a kind of tranche, not a second bot. The switch is a tick box on the Settings tab of a Live Scrumming bot, and the Bot Wizard offers the same box. Paper and the Simulator open no shadow, so their Settings tabs do not draw it.

Code: `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._add_shadow_row`; `src/gui/main_tabs/bot_wizard_surface.py, in DETAILS_CHECK_FIELDS`

The regime is a vote on the bot's Detonation Timeframe, read at most once an hour. The bot reads 300 candles of that timeframe. Every voter but the Z-Score reads the newest 100. The Z-Score also reads the turns that timeframe's chart remembers, with those of the candles a stop left.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._read_shadow_regime`

A vote that leans bearish reads as a bearish regime, because that reading only marks a Fold Tranche and places no order. A vote reads as a bullish regime only when three indicators agree, because that reading sells.

Code: `src/trading/scrumming/shadow.py, in regime_of`

```python
def regime_of(summary: Any) -> str:
    direction = summary.consensus_direction
    if direction == SignalDirection.BEARISH:
        return REGIME_BEARISH
    if direction == SignalDirection.BULLISH and three_agree(
        summary.consensus_confidence, summary.signals
    ):
        return REGIME_BULLISH
    return REGIME_NONE
```

#### Marked Fold Tranches

While the box is ticked, a scrum in a bearish regime marks each Fold Tranche it queues. A Manual Fire sale and the distribution sale mark none. A merge, a despawn and a clear all skip a marked Fold Tranche, so it stays through a long regime. In every other way it acts as a Fold Tranche.

Code: `src/trading/scrumming/shadow.py, in ShadowTrancheMixin._mark_shadow_rows`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_scrum_fill`; `src/trading/scrumming/sizing.py, in merge_fold_tranches_within_distance`; `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._despawn_aged_tranches`; `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin.clear_fold_tranches`

```python
if not shadow_switched_on(self.config):
    return 0
if self._shadow_regime != REGIME_BEARISH:
    return 0
fresh = self._fold_tranches[first_new_index:]
for row in fresh:
    row[TRANCHE_KIND_KEY] = SHADOW_KIND
```

While the box is ticked, a fold from the tick pays a marked Fold Tranche that its price reaches, as it pays any other. While the box is not ticked, the fold from the tick leaves a marked one queued. A Manual Fire press pays a marked one like any other, and the units it buys stay with the parent. A Shadow Tranche takes no Wire Credit.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_calibrating_fold`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._reached_fold_plan`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_manual_rebalance`

At each settled piece of that fold, some units move onto a Shadow Tranche. They are the units that a paid marked Fold Tranche's own sale dollars bought, past the units its scrum sold. Units that its Wire Credits bought stay with the parent. The rest of the fill joins the parent's lots. The Stack Tranches the fill opens take their size from that rest. The bot log names the move in a SHADOW ACCUMULATED line.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_calibrating_fill`; `src/trading/scrumming/sizing.py, in shadow_take_units`; `src/trading/scrumming/shadow.py, in ShadowTrancheMixin._book_shadow_take`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._book_then_ladder`

```python
shadow_units = self._shadow_take(
    bought_units, asked, fold_slices(reached, float(buy_cost))
)
self._book_shadow_take(shadow_units, fill_price)
kept_units = bought_units - shadow_units
```

#### The exit

A bullish regime sends every Shadow Tranche at or over its floor through the detonation sale, in one order. The floor is the Shadow Tranche's buy price plus the Minimum Opposing Trade Distance. One under its floor waits. The sale sells only the part of each Shadow Tranche worth more than it cost.

Code: `src/trading/scrumming/shadow.py, in shadow_rows_clearing`; `src/trading/scrumming/shadow.py, in shadow_sale_units`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_detonation`

The units left are worth what the Shadow Tranche paid. They join the lots at the fill price. While Profit Folding Active is on, their value grows the Target Balance under the cycle growth cap.

Code: `src/trading/scrumming/shadow.py, in ShadowTrancheMixin._book_shadow_detonation`; `src/trading/scrumming_bot.py, in ScrummingBot._apply_fold_target_growth`

The exit sends each wire its percentage of the whole sale, as a detonation does, because the exit queues no buy-back. New Trading Rule 1 holds the order while the candle is red. The regime then keeps its reading, so a later read can send it. A self-destruct or an expiry close first returns every Shadow Tranche to the lots, so that exit sells them too.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._route_unfoldable_proceeds`; `src/trading/scrumming/shadow.py, in ShadowTrancheMixin._tick_shadow`; `src/trading/scrumming/shadow.py, in ShadowTrancheMixin._return_shadows_to_lots`

The bot log names each step: SHADOW REGIME, SHADOW OPENED, SHADOW ACCUMULATED, SHADOW HELD, SHADOW DETONATION, SHADOW DETONATED and SHADOW RETURNED. A fill from the exit reads SHADOW_DETONATION.

Code: `src/trading/scrumming/shadow.py, in ShadowTrancheMixin._book_shadow_detonation`

## 10 - Charge Up Permission Gate

This is client-side trade batching. It operates in conjunction with the Fold and Stack Tranches (explained later) to allow these individual positions to be combined into a single trade action in response to a given market trend.

Now: not built. No part of the program batches Fold or Stack Tranches into one order. Neither the Scrum chain nor the Fold chain holds a gate that reads a tranche, and the facts the gates read count none. Each fold from the tick buys the whole Target Delta, whatever Fold Tranches are queued, as entry 11 describes.

Code: `src/trading/gate_chain.py, in build_scrumming_scrum_chain`; `src/trading/gate_chain.py, in build_scrumming_fold_chain`; `src/trading/gate_chain.py, in GateContext`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_fold_target_delta`

In development.

## 11 - Fold, Stack, Extractor, and Shadow Tranches / Provenance Queue

The term tranche emerged in Acervator as the concept of placing soft boundaries around where an opposing trade 1) can initially happen in terms of price level, 2) denote the amount of the position expected to be transacted once the price thresholds are met or exceeded, 3) allows wire credits to be fed into Fold Tranches (Buys) and Extractor Tranche profits to be distributed across Stack Tranches (Scrums / Sells) for additional accumulation and profit optimization. For the sake of clarity, Fold Tranches spawn after a Scrum (Sell) occurs; Stack Tranches spawn after a Fold (Buy) occurs; and Extractor Tranches spawn when an Extractor Bot finds a favorable Alternate Currency entry on its chosen timeframe and these tranches remain until the acquired Alternate Currency stack is sold by either the Extractor Bot (Sibling) or its corresponding Scrumming Bot (Parent). All Tranches will persist under a bot’s Details > Tranches Tab.

Now: each Scrum and each Manual Fire sale opens Fold Tranches. A distribution sale opens them while Profit Folding Active is on. A Fold Tranche carries the sale's price, the sale's dollars and the units the sale sold. No Fold Tranche or Stack Tranche sets when a Scrum or a Fold goes out, or how much it trades. Each Scrum and each Fold trades the Target Delta that the gates call for. A Fold pays the Fold Tranches its price reaches, as [How a fold pays Fold Tranches](#how-a-fold-pays-fold-tranches) states. On a Stack Mode bot, every filled buy can open Stack Tranches, not a Fold alone, as [Stack Tranches](#stack-tranches) states. Wire Credits feed only the Fold Tranches whose Min rebuy $ sits below the venue's average entry price for the position. They never feed a Standing Tranche, as [Provenance](#provenance) states. On its exit, an Extractor hands the profit it gained to its parent bot. The parent raises its Target Balance by that profit's dollar value, and spreads the profit across its pending Stack Tranches as Extractor Credits, as [Extractor Tranches](#extractor-tranches) states. Only that exit closes an Extractor Tranche. The Details window draws Fold Tranches and Extractor Tranches on its Fold Tranches tab, and Stack Tranches on its Stack Tranches tab. On a Whole Unit Scrumming bot, a sale can open a Standing Tranche, as [Standing Tranches and Standing Profits](#standing-tranches-and-standing-profits) states.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._queue_sale_tranches`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_dist_fill`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_fold_target_delta`; `src/trading/scrumming_bot.py, in ScrummingBot._spawn_stack_from_fold`; `src/trading/scrumming/sizing.py, in wire_landing_shares`; `src/trading/scrumming_bot.py, in ScrummingBot.apply_extractor_tranche_return`; `src/trading/extractor_bot.py, in ExtractorBot._book_exit`; `src/trading/extractor_credits.py, in spread_extractor_credit`; `src/gui/live_settings/fold_tranches_tab.py, in FoldTranchesTabMixin._create_fold_tranches_tab`; `src/gui/live_settings/stack_tranches_tab.py, in StackTranchesTabMixin._create_stack_tranches_tab`

#### What a tranche holds and decides

A tranche holds, reserves and controls no money. No Fold Tranche or Stack Tranche decides whether a Scrum or a Fold goes out.

Each buy the bot sends must fit the cash the venue reports free. Before the check, the bot takes off the cash of orders sent and not yet answered. It also takes off the cash of sales the venue has not settled. A Fold from the gates, the first entry, a hedge top-up and a tranche's Fire all make this check. A Manual Fire buys only what that cash covers.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._free_cash`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._buy_exceeds_free_cash`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_manual_rebalance`

No Fold Tranche's dollars or Wire Credits count against that cash, for this bot or any other. No queued Fold Tranche holds a Fold back, or lets one go. No function sets dollars aside for a Fold Tranche, and no log line or screen says that one does. A buy that the free cash cannot cover writes one BUY REFUSED (free cash) line. That line names only the venue's free cash, the orders in flight and the sales the venue has not settled.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_fold_target_delta`; `src/trading/scrumming/sizing.py, in free_cash_shortfall`

A Fold reads its Fold Tranches for two things: which of them it pays, and the Surplus their dollars leave after its cost. The bot also reads its tranches to draw the Tranches tabs, to write its logs, and to save and restore its state.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._reached_fold_plan`; `src/trading/scrumming/sizing.py, in tranche_surplus_usd`; `src/trading/scrumming/state_io.py, in StateSerializerMixin.export_scrumming_state`

#### How a fold pays Fold Tranches

Each Fold from the tick buys the whole Target Delta once the shortfall passes the trade trigger, whatever Fold Tranches are queued. The trade trigger is the Scrumming Interval, or the Single Unit Tolerance where that is larger. The Position Ceiling taper can make the buy smaller, and the units in this bot's open buys come off it. While Hedge Rebalance Active is ticked and price sits under the average entry price, the buy spends no more than the hedge budget left.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_fold_target_delta`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_calibrating_fold`

Before the buy, the bot lists the queued Fold Tranches that the price reaches, highest sale price first. Price reaches a Fold Tranche at or under its Min rebuy $. A Fold Tranche stays off the list while its dollars cannot buy back its units at the ask. While the Accumulation Shadow box is unticked, a Shadow Tranche stays off it too. While the box is ticked, the list takes each marked Fold Tranche the price reaches, and the Fold moves that tranche's units onto a Shadow Tranche. The Fold leaves each Fold Tranche that is off the list queued as it was.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._reached_fold_plan`; `src/trading/scrumming/sizing.py, in tranche_short_at_fill`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._book_then_ladder`

```python
reached = [
    one
    for one in self._fold_discharge_order()
    if id(one) in eligible
    and (with_marked or not is_shadow(one))
    and not tranche_short_at_fill(one, distance, ask)
    and units_at_scrum(one) > 0.0
    and (as_finite_float(one.get("usd")) or 0.0) > 0.0
]
```

A touch is the first read where price, or a wick of the forming candle, reaches the live lower band. At a touch, the Fold buys the same whole Target Delta, whatever the vote reads. A continuing trend holds it back. A band that moves faster than its normal pace holds it back as well. [New Trading Rule 1](07-indicators.md#new-trading-rule-1) holds every Fold while the forming candle is green. [The BB Tolerance rows on the Trading Tab page](06-trading-tab.md#trading-parameters) give the rules of the touch.

Code: `src/trading/gate_chain.py, in TOUCH_RELEASED_GATES`; `src/trading/gate_chain.py, in BandPaceGate.evaluate`; `src/trading/gate_chain.py, in CandleColourGate.evaluate`

A Fold Tranche counts as paid only where the fill's own price reaches its Min rebuy $ as well. One that the fill price sits above stays queued as it was, and its Surplus and Wire Credits stay unused. The bot log names such Fold Tranches in one FOLD TRANCHE NOT REACHED line.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._fill_reaches`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._pay_reached_tranches`

```python
threshold = self._fold_threshold(tranche)
return threshold is not None and float(fill_price) <= threshold
```

A Fold Tranche's Fire is refused while price has not reached its Min rebuy $, and nothing is sent. New Trading Rule 1 holds a Fire while the forming candle is green.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.manual_fire_tranche`

Paper and a Portfolio Battery walk read the same reach at their own fill price, and each pays the Fold Tranches it reaches in full. Paper fills a Fold at the ask.

Code: `src/simulator/back_test.py, in paid_fold_plan`; `src/paper/paper_run.py, in apply_fold`; `src/simulator/back_test.py, in walk`

#### Growth below the venue VWAP

A Fold grows the Target Balance only by the Surplus of the Fold Tranches whose Min rebuy $ sits below the position's VWAP. The VWAP is the venue's average entry price for the position, its Avg Entry. The bot reads it again in each run, from the venue's position view, or else from the bot's whole fill history at the venue. A run has no VWAP until that read.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.venue_vwap`; `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.refresh_exchange_position_health`

The Min rebuy $ is the price at which a Fold reaches the Fold Tranche. It is the sale price less the Minimum Opposing Trade Distance, with the BB Extension at the band. Where the Fold Tranche's own dollars buy back its units only at a lower price, the Min rebuy $ is that lower price.

Code: `src/trading/scrumming/sizing.py, in tranche_rebuy_price`

Each Fold Tranche a fill pays takes a part of the fill's Surplus, by the dollars the fill paid it. A Standing Tranche's part goes to Standing Profits and grows nothing, as [Standing Tranches and Standing Profits](#standing-tranches-and-standing-profits) states. The parts of the Fold Tranches below the VWAP grow the Target Balance, up to the Cap Room. The other parts grow nothing. With no VWAP read, no fill grows the Target Balance.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._apply_surplus_growth`; `src/trading/scrumming/sizing.py, in surplus_share_below_vwap`

```python
total = math.fsum(max(0.0, as_finite_float(usd) or 0.0) for _t, usd in paid)
if total <= 0.0:
    return 0.0
below = math.fsum(
    max(0.0, as_finite_float(usd) or 0.0)
    for threshold, usd in paid
    if below_vwap(threshold, vwap)
)
return min(1.0, below / total)
```

The bot log names the split in one TARGET GROWTH BELOW VWAP or TARGET GROWTH HELD line. It writes that line where a paid Fold Tranche sits at or above the VWAP, or where no VWAP is read. A Manual Fire adds to its buy only the growth that this test leaves. Wire Credits go to Fold Tranches by the same test, as [Provenance](#provenance) states.

Code: `src/trading/scrumming_bot.py, in vwap_growth_line`; `src/trading/scrumming_bot.py, in ScrummingBot._preview_fold_growth`

Paper and a Portfolio Battery walk open the VWAP at the opening fill. A buy moves it, and a sale leaves it where it was, as the venue's Avg Entry does. Each run writes the VWAP into its record, and that tab's Fold Tranches table reads it there.

Code: `src/simulator/back_test.py, in book_vwap_fill`; `src/simulator/back_test.py, in stats_snapshot`; `src/simulator/back_test.py, in walk`

#### Surplus first, then the Cap Room

A fold grows the Target Balance by no more than its own Surplus. The Cap Room then caps that growth. The Cap Room is the cycle's cap, which Max Target Growth % sets, less the growth that the cycle has already applied. Surplus past the Cap Room grows no Target Balance, at that fold or a later one.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._apply_fold_target_growth`; `src/trading/scrumming/sizing.py, in target_growth_applied`; `src/trading/scrumming/sizing.py, in fold_cap_remaining_usd`

```python
cap_room = fold_cap_remaining_usd(cycle_cap, consumed)
applied, past_cap = target_growth_applied(surplus_usd, cap_room)
self._target_balance = float(self._target_balance) + applied
```

The bot adds the Surplus past the Cap Room of each fold to one figure. The Fold-Tranche Cycle Health panel and the Settings tab show that figure as Surplus past the Cap Room. No fold reads it, and a Detonation clears it. The save holds it, so it comes back after a restart.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._apply_fold_target_growth`; `src/trading/container/config.py, in saved_surplus_past_cap`

The bot works out the Surplus at each fold, from the figures of that fold's own fill. Each Fold buys the whole Target Delta. The further price sits below a Fold Tranche's price, the more the re-zero costs, and the less Surplus is left of the tranche's dollars. Where the re-zero costs more than those dollars, the Surplus is 0 and the Target Balance does not move.

Code: `src/trading/scrumming/sizing.py, in tranche_surplus_usd`; `src/trading/scrumming/sizing.py, in gain_after_fees_usd`

Each fold writes one TARGET GROWN, TARGET-GROW HELD or COMPOUND SKIPPED line in the bot log. The line names the order, each Fold Tranche that paid the Surplus by the sale that opened it, and the share of each. It also names the part of the Surplus past the Cap Room, and the figure after it.

Code: `src/trading/scrumming_bot.py, in target_growth_line`; `src/trading/scrumming_bot.py, in surplus_shares`

#### How a Fold Tranche is built

In Live, one function builds the Fold Tranches of each sale. It takes the units the sale sold from the bot's lots, highest buy price first. Each lot it takes from gives one Fold Tranche, and the sale's dollars are shared out by units. No Fold Tranche can then carry dollars that the sale did not produce. The Scrum, the distribution sale and a Manual Fire sale all call it.

Each Fold Tranche carries its dollars, its units, the sale's price, the buy price of its lot and the time of the sale. It also carries the sale's identity, and the units and dollars of the whole sale. Where the sale sent dollars down a wire, it carries the share the wires took as well. Units the lots do not cover write one FOLD ALIGNMENT SHORT line, and no Fold Tranche buys them back.

Code: `src/trading/scrumming/sizing.py, in fold_tranche_records`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_scrum_fill`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_dist_fill`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._book_manual_sale`

The bot then joins one sale's Fold Tranches into one. The joined Fold Tranche adds up their dollars and units, keeps the sale's price, and takes the buy price weighted by units. One FOLD TRANCHE BOUND line names it. In a strong trend, where more than 13 of the last 20 candles closed up, the sale keeps one Fold Tranche for each lot. Its line then reads FOLD TRANCHE BOUND LIFTED.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._bound_new_fold_tranches`

```python
_ref = _refs.pop() if len(_refs) == 1 else (_usd / _at_sale)
_merged = dict(_fresh[0])
_merged["usd"] = _usd
_merged["units"] = _units
_merged["ref"] = _ref
_merged["initial_buy_price"] = _cost / _units
```

Two Fold Tranches within a tenth of a percent of each other in price then combine. One function holds that distance for Fold Tranches and Stack Tranches alike. The Fold Tranche that remains keeps the lower sale price. It adds up the dollars, the units and the cycle profit of both, and takes the buy price weighted by units. It also names both sales, and it keeps the Wire Credits of both. A Standing Tranche or a Shadow Tranche never combines. After each sale, the bot runs this on the whole queue. Where any combine, it writes one FOLD TRANCHE COMBINED line and lowers the opened count by that number.

Code: `src/trading/stack_math.py, in within_merge_distance`; `src/trading/scrumming/sizing.py, in merge_fold_tranches_within_distance`; `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._combine_fold_tranches_within_distance`

A Fold pays the queue in order of sale price, highest first. It leaves out a Fold Tranche whose price or units is not a finite number. The bot removes a Fold Tranche with no price above zero, writes one FOLD GUARD line, and counts it as discarded.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._fold_discharge_order`; `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._drop_malformed_fold_tranches`

Each Wire Credit rides on the Fold Tranche it feeds, with the id of the bot that sent it. That record is the provenance in the entry's title.

Code: `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._spread_wire_usd_over_fold_queue`

Paper and a Portfolio Battery walk build their own Fold Tranches at each Scrum, one for each lot the sale takes from. Each carries its dollars, its units, the sale's price, the buy price of its lot and the time. They join none and combine none.

Code: `src/paper/paper_run.py, in apply_scrum`; `src/simulator/back_test.py, in apply_scrum`

#### How a partially filled Fold Tranche grows

A Fold Tranche that no Fold has paid grows past its sale's dollars in two ways only. Wire Credits grow it, and so does the one whole unit that Standing Profits funds on a Standing Tranche.

A Live Fold whose order fills in part pays the same part of each Fold Tranche it reaches. Each such Fold Tranche stays queued, and the Fold writes that chunk on it. The chunk holds the dollars the Fold paid, the units they bought, the units the chunk restored, the Fold's price and its MOTD + BBEx transit. The transit is the Fold's price plus the Minimum Opposing Trade Distance, with the BB Extension at the band the bot last read.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._pay_reached_tranches`; `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._note_filled_part`

Each later sale sells the oldest chunks first. A sale can sell a chunk's units at a price at or past the chunk's transit. Then those units send their share of the sale's dollars back to that Fold Tranche. Those dollars are after the fee and any wires, and the units the chunk restored go back with them. The dollars above what the Fold paid for those units count as that Fold Tranche's cycle profit. A chunk sold under its transit sends nothing back, and the sale's own Fold Tranche keeps those units. Each chunk a sale sells writes one FILLED PART BACK TO ITS FOLD TRANCHE line, or one FILLED PART SOLD SHORT OF ITS TRANSIT line.

Code: `src/trading/scrumming/sizing.py, in route_filled_parts`; `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._queue_sale_tranches`

```python
reached = transit is not None and 0.0 < transit <= at and rate > 0.0
usd = take * rate if reached else 0.0
profit = max(0.0, usd - part_usd)
```

The sale's own Fold Tranche carries the rest of the sale's dollars and units. A sale that sells only chunk units at or past their transit then queues no Fold Tranche of its own. The cycle profit sits apart from the Fold Tranche's own sale dollars. A later Fold that pays the Fold Tranche counts the profit in its Surplus. Max Target Growth % then caps a Surplus with that profit in it, as [the Trading Parameters rows](06-trading-tab.md#trading-parameters) state.

Paper and a Portfolio Battery walk pay each Fold Tranche they reach in full, so no Fold Tranche there is partially filled.

Code: `src/paper/paper_run.py, in apply_fold`; `src/simulator/back_test.py, in apply_fold`

#### Standing Tranches and Standing Profits

On a Whole Unit Scrumming bot, some Fold Tranches are Standing Tranches. A sale's Fold Tranche is one when its dollars cannot buy back its units plus one whole unit. The test prices those units at the Fold Tranche's Min rebuy $, with the buy fee. The bot marks it when the sale books, and it writes one STANDING TRANCHE line. That line names its dollars, the cost of its units plus one, and the cost of the one unit that funds it. A sale whose Fold Tranche can buy back its units plus one whole unit queues a normal Fold Tranche.

Code: `src/trading/scrumming/sizing.py, in short_of_whole_unit`; `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._mark_standing_tranches`

A Fold pays a Standing Tranche as it pays any Fold Tranche. The Standing Tranche's part of the fill's Surplus goes to Standing Profits and grows no Target Balance. The bot log names it in one STANDING PROFITS line. Standing Profits is a bucket, as the Wire Credit pool is, and no tranche holds its dollars.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._apply_surplus_growth`; `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._credit_standing_profits`

Standing Profits funds the Standing Tranches one whole unit each, lowest Min rebuy $ first. Once it holds the price of one whole unit at a Standing Tranche's Min rebuy $, buy fee included, those dollars move onto that Standing Tranche. It is then a normal Fold Tranche, and the dollars count as its cycle profit. Funding stops at the first Standing Tranche whose one unit costs more than Standing Profits holds, and Standing Profits keeps the rest. Each funding writes one STANDING TRANCHE FUNDED line. A funded Fold Tranche grows the Target Balance by the test of [Growth below the venue VWAP](#growth-below-the-venue-vwap).

Code: `src/trading/scrumming/sizing.py, in standing_funding`; `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._fund_standing_tranches`

```python
funded: list[tuple[dict, float]] = []
for record, unit_usd in priced:
    if held < unit_usd:
        break
    funded.append((record, unit_usd))
    held -= unit_usd
return funded, held
```

The bot runs the funding after each sale queues its Fold Tranches, and after each fill adds to Standing Profits. It runs it again before each Fold lists the Fold Tranches it reaches. A Standing Tranche takes no Wire Credit and joins no merge, as [Provenance](#provenance) states. The save holds Standing Profits while the bucket holds money, and the mark on each Standing Tranche, so both come back after a restart. A save with no Standing Profits restores the bucket empty.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._reached_fold_plan`; `src/trading/scrumming/state_io.py, in StateSerializerMixin.export_scrumming_state`; `src/trading/stack_math.py, in saved_standing_profits`

Paper and a Portfolio Battery walk mark, credit and fund Standing Tranches the same way. They read the bot's variant before a sale marks any, so only a Whole Unit Scrumming bot marks one.

Code: `src/simulator/back_test.py, in mark_standing_tranches`; `src/simulator/back_test.py, in grow_target`; `src/simulator/back_test.py, in fund_standing_tranches`; `src/simulator/back_test.py, in variant_owns`

The Fold Tranches tab of a Whole Unit Scrumming bot shows a Standing Profits field, with the bucket's dollars and the count of Standing Tranches. The tab of a standard Scrumming bot shows no Standing Profits field and no Standing Tranche count. A Standing Tranche's Projected Accumulation reads zero. Its mouse-over says its Surplus goes to Standing Profits, as [the window's other tabs](06-trading-tab.md#the-windows-other-tabs) state.

Code: `src/gui/main_tabs/fold_tranches_tab_surface.py, in owns_standing_profits`; `src/gui/main_tabs/fold_tranches_tab_surface.py, in standing_profits_text`; `src/gui/main_tabs/fold_tranches_tab_surface.py, in fold_projected_accumulation`

#### Stack Tranches

On a bot with Stack Mode on, every filled buy opens Stack Tranches above its fill from the units it bought, less any units a Shadow Tranche takes: a fold, a tranche Fire, the first buy, a hedge buy, a Manual Fire and a lost buy the holdings audit books, whether the venue reports the fill in its first answer or at a later read of the order. Each new Stack Tranche is sized to the units above the Target at its own price, and one under the venue's minimum is not placed (`src/trading/scrumming/sizing.py, in sales_within_target`). Each fill writes one bot log line: FOLD SPAWNED STACK, FOLD STACK NOT OPENED naming why none opened, such as no units left above the Target at the new prices, or FOLD STACK SPAWN FAILED where opening them raised (`src/trading/scrumming_bot.py, in ScrummingBot._fold_ladder`). Where a sale left a Stack Tranche unfilled, the next buy grows the lowest-priced one by that sale's profit against the buy, in units, opens no new Stack Tranches, and its line reads CYCLE SPAWNING PROTECTION.

On a Whole Unit Scrumming bot, each Stack Tranche holds whole units. Its price is the higher of its ladder price and the lowest price at which the units above the Target, past those the bot's other Stack Tranches and open sales already offer, cover its own units and those of each new Stack Tranche below it, rounded up to the venue's price step, so the higher sale price wins (`src/trading/scrumming/sizing.py, in whole_unit_rungs`). Such a Stack Tranche takes no Surplus and no compounding: where a sale left one unfilled, the next buy grows none, and its CYCLE SPAWNING PROTECTION line says that sale's profit stays in the position (`src/trading/scrumming_bot.py, in ScrummingBot._grow_unfilled_stack`).

Paper and the Simulator open no Stack Tranche. Each of their folds on a bot whose record holds Stack Mode on writes FOLD STACK NOT OPENED saying so (`src/paper/paper_run.py, in apply_fold`, `src/simulator/back_test.py, in walk`).

The ladder splits one buy's units across rising prices, and Tranche Count and Spacing set its shape, as [the Trading Parameters rows](06-trading-tab.md#trading-parameters-rows) state. A new Stack Tranche joins a queued one within a tenth of a percent only where both carry the same floor reference, the buy price of the fill that opened them, and one that holds a venue order is never joined (`src/trading/stack_math.py, in merge_into_pending_tranches`).

Every piece must reach the venue's smallest order size and its minimum order cost at the ladder's own base price, so a small ladder holds fewer and larger pieces (`src/trading/scrumming/sizing.py, in rung_floor_units`). Where the venue publishes no size rule the floor is unknown, the split is refused rather than sized against a guess, and the fold's units stay in the position. The check reads the smallest piece the ladder holds, so a merged ladder of unequal pieces cannot hide one under the floor (`src/trading/stack_math.py, in _apply_min_order_size`).

A Stack Tranche keeps no open order of its own in either visibility, and a buy's Stack Tranches send no order. The sale is the scrum the gates and the Target Delta call for. In Order Book visibility it goes out as a limit order at the price the bot read, listed on the venue's order book, and in Internal visibility as a market order (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_sell`). In Internal mode each settled piece of a scrum spends the pending Stack Tranches at or under its price, lowest price first, by the units it sells (`src/trading/stack_math.py, in sale_rung_spend`).

When a Stack Tranche fills, its units leave the bot's lots in the same booking that lowers the holdings, highest-priced lot first, so lots and holdings stay equal (`src/trading/scrumming_bot.py, in ScrummingBot._take_filled_units_off_lots`). A Stack Tranche keeps the size the venue fills and books each piece of its fill once, and a scrum read counts a pending one by the units it has open, its size less the units already filled (`src/trading/stack_math.py, in rung_open_units`).

An open Stack Tranche order counts against a scrum, a distribution sale and a Manual Fire sale, at any price, as every other open sale this bot sent does: each sale takes the units above the Target less the units in those open sales. No sale cancels a Stack Tranche or its order before it goes out, and a Stack Tranche that holds no venue order counts in no sale (`src/trading/scrumming_bot.py, in ScrummingBot._open_orders_of`).

Each read, the first after a restart included, cancels a Stack Tranche that holds a venue order and a Stack Tranche a sale opened. After the first tick has counted the held units, each read also cancels each other Stack Tranche whose fill would take the held units below the Target, weighing the Stack Tranches that hold no venue order together, lowest price first. It weighs each open scrum, distribution or Manual Fire sale this bot sent apart from them, so a Stack Tranche never takes a sale's room. Until then no read cancels a sale for the Target, so a restart keeps every pending Stack Tranche (`src/trading/scrumming_bot.py, in ScrummingBot._sales_to_cancel`). A read also cancels an open sale that stood in its zone once price has left it, and every venue cancel goes out only on a read where price stands outside the order's zone, as [An order's path](06-trading-tab.md#an-orders-path) states. When the venue closes a cancelled Stack Tranche order, the read books what it filled, and the Stack Tranche keeps its unfilled units with no order (`src/trading/scrumming_bot.py, in ScrummingBot._close_rung`).

Once, at the first tick after the held units are counted, each bot reads its Stack Tranche cancel lines in the diagnostics log from 23:25:10 to 23:30:00 UTC on 16 December 2026, where a restart cancelled them before the held units were counted. It matches each of its cancelled Stack Tranches that holds no venue order to one such line by units, price and reason. It checks the matched ones against the Target with the held units, lowest price first, beside the other pending Stack Tranches each read checks. One whose fill keeps the held units at or above the Target, and takes no other Stack Tranche past it, reads pending again and writes a RESTORED line in the bot log. One that would take the held units below the Target stays cancelled and writes a STAYS CANCELLED line. A line that matches no Stack Tranche, and a Stack Tranche two lines match, are named in the bot log and left alone. No order is sent, no units move, and no other Stack Tranche changes. The bot's saved state records that the restore ran, so it never runs twice. Where no diagnostics file can be read, nothing changes, and the restore runs at the next launch (`src/trading/scrumming/restart_restore.py, in restore_restart_cancels`).

Each Stack Tranche carries the identity of the buy that opened it and the two amounts that buy produced. The Stack-Tranche Cycle Health box reads the queued size against what those buys acquired, counts the units a later buy's profit added as produced, and draws red while the queued size passes it (`src/gui/main_tabs/stack_tranches_tab_surface.py, in compose_event_alignment_row`).

A pending Stack Tranche also holds the Extractor Credits its parent spread onto it, in dollars and in base units, as [Extractor Tranches](#extractor-tranches) states. A credit stays on its Stack Tranche once that tranche fills. No sale, cancel or merge reads a credit.

`src/trading/scrumming_bot.py, in ScrummingBot._sales_to_cancel`

```python
        ordered, unanswered, weighed = self._split_stack_sales()
        held = self._held_sales()
        units = self._current_holdings
        target = self._target_balance
        rate = float(self._quote_to_usd or 1.0)
        past = (
            sales_past_target(weighed, units, target, rate)
            + sales_past_target(held, units, target, rate)
            if self._initialised
            else []
        )
```

#### The distribution sale

Each fold that buys more units than its scrum sold queues those extra units beside the price it paid. They sell only at that price raised by the Minimum Opposing Trade Distance, or higher. New Trading Rule 1 holds the sale while the candle is red, and the units stay queued for the next read (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_distribute`). A fold whose own Stack Tranches open adds nothing to the distribution sale, because those Stack Tranches already offer its extra units.

`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_distribute`

```python
clearing = dist_sets_clearing(self._dist_sets, price, otd_pct)
if not clearing:
    self._hold_dist_sets(price, otd_pct)
    return
```

#### Extractor Tranches

The Extractor opens a position on an alternate pair and names the Extractor Tranche with an id that survives a restart: the bot id, the pair and the time the position opened. Shadow Tranches hold the units entry 9 describes.

`src/trading/extractor_bot.py, in ExtractorBot.tranche_id_for_position`

```python
return (
    f"{self.bot_id}|{position.pair}|" f"{float(position.opened_at or 0.0):.6f}"
)
```

On each exit, the Extractor works out its profit: the base currency the sale returned, less that share of the position's cost. The cost goes back to the Extractor's pool, and the profit goes to the parent Scrumming Bot. The parent adds the profit's units to its holdings and raises its Target Balance by the profit's dollar value in the same step. So its Target Delta does not move, and it sells none of the profit back out as surplus. A sale at a loss hands nothing to the parent.

The dollar value comes from the venue where the venue states it. Coinbase states a dollar value for each fill of an order in its List Transactions call, so the Extractor reads the exit order's fills there. On every other venue, and where Coinbase has not listed the fill yet, the profit is priced at the venue's own dollar price for the base currency. A base currency pegged to the dollar is priced at 1.

Code: `src/trading/extractor_credits.py, in profit_raise`; `src/exchange/ccxt_connector.py, in ledger_fill_dollars`; `src/trading/scrumming_bot.py, in ScrummingBot.apply_extractor_tranche_return`

`src/trading/extractor_credits.py, in profit_raise`

```python
usd, units = positive_figure(stated_usd), positive_figure(stated_units)
if usd is not None and units is not None:
    return ProfitRaise(
        profit * usd / units,
```

The parent spreads the profit across its pending Stack Tranches as Extractor Credits, by its Extractor Credit Spread setting. Evenly gives each the same share. Lowest priced and Highest priced give the whole profit to that one Stack Tranche. Log ranks the Stack Tranches by price and gives rank k a share of log(1 + 1/k) over log(n + 1), so the shares shrink toward one end. The Log Spread setting names that end: the highest priced or the lowest priced. A credit is a figure on its Stack Tranche, and no credit sizes, prices, sends or refuses an order. With no pending Stack Tranche, the Target Balance still rises and no Stack Tranche shows a credit.

One bot log line, EXTRACTOR TRANCHE CONTAINED, names the profit, its dollar value, where that value came from, the Target Balance before and after, and each Stack Tranche's share.

Code: `src/trading/extractor_credits.py, in spread_extractor_credit`; `src/trading/scrumming_bot.py, in ScrummingBot._credit_stack_tranches`

`src/trading/extractor_credits.py, in _spread_weights`

```python
elif mode == SPREAD_LOG:
    ranked = rising if toward == TOWARD_HIGHEST else rising[::-1]
    for rank, at in enumerate(ranked, start=1):
        weights[at] = math.log1p(1.0 / rank)
```

#### The Tranches tabs

The Fold Tranches table draws every Fold Tranche, each row with its own Fire and Delete buttons, none hidden, and its row count is the Fold Tranches plus the Extractor rows (`src/gui/live_settings/fold_tranches_tab.py, in FoldTranchesTabMixin._create_fold_tranches_tab`). The # column is the Fold Tranche's place in the queue, and the Fire and Delete buttons quote that number back. The table's own row header is hidden on the Live, Paper and Simulator screens (`src/gui/live_settings/fold_tokens.py, in configure_tranche_row_numbers`).

Every figure the table draws from a saved Fold Tranche passes one admission rule, a finite whole or decimal number. A true-or-false value, a not-a-number, an endless value, text, and a whole number too large to hold draw an em dash, never a quantity, a price or an age. The Extractor row reads its Age, Units and marked value through that rule, and its tooltip reads the leased amount and the alt holding the same way (`src/gui/main_tabs/fold_tranches_tab_surface.py, in extractor_row_cells`). The Units cell shows the units assigned to the Fold Tranche, and its mouse-over names the sale that opened it and the units that sale sold (`src/gui/main_tabs/fold_tranches_tab_surface.py, in units_cell`).

The Clear fold tranches confirmation counts only the Fold Tranches the Clear removes, and states their dollars and units, so a marked Fold Tranche that stays queued is in none of the three (`src/gui/main_tabs/fold_tranches_tab_surface.py, in clear_fold_figures`). A total shows only when every Fold Tranche it counts is readable, else an em dash, and a missing key counts as nothing. With none to remove, the press shows a note instead of the question (`src/gui/main_tabs/fold_tranches_tab_surface.py, in NO_FOLD_TRANCHES_TEXT`).

The box after the Clear states the dollars it discarded, read the same way, so a marked Fold Tranche that stays queued stays out of that figure. The confirmation also warns while the bot holds pooled Smart Wire credit. The Clear leaves that credit in the pool for the next Fold Tranche below the venue VWAP. A credit that cannot be read counts as a credit present and keeps the warning and the Clear Wire control, and a credit of nothing draws no warning (`src/gui/main_tabs/fold_tranches_tab_surface.py, in parked_credit_stands`).

A row's Delete button runs the same Clear on that one Fold Tranche. It asks the same question for that tranche, moves the same discarded count and writes the same FOLD TRANCHES CLEARED line. A Fold Tranche marked for a Shadow Tranche draws its Delete button off, because the Clear keeps it. Merge, despawn and clear stay the only three ways a tranche leaves the queue.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin.clear_fold_tranches`; `src/gui/live_settings/fold_tranches_tab.py, in FoldTranchesTabMixin._clear_fold_tranches`; `src/gui/main_tabs/fold_tranches_tab_surface.py, in fold_delete_allowed`

The Stack Tranches table gives each Stack Tranche row a Fire button and a Delete button; a Shadow Tranche row carries neither. Its Delete runs Clear Stack Tranches on that one Stack Tranche, with the same question, the same discarded count and the same STACK TRANCHES CLEARED line. A Stack Tranche that holds a venue order draws its Delete button off, because the Clear keeps it.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.clear_stack_tranches`; `src/gui/live_settings/stack_tranches_tab.py, in StackTranchesTabMixin._clear_stack_tranches`; `src/gui/live_settings/stack_tranches_tab.py, in install_stack_row_buttons`

A Stack Tranche's Fire sells that tranche's open units now, at market. It takes the Fold Fire's press checks in the same order: the hard breaker, the age of the price, and New Trading Rule 1 on the Scrum side. It is refused while price sits under the Stack Tranche's price, because a sale there would not spend it, and while the tranche holds no open units or a venue order. It then takes the Manual Fire sale's own steps. It reads the venue's balance, holds the sale to the units above the Target Balance less this bot's open sales, checks the spread, and sends through the one order door that refuses any sale past the Target Balance. So no Stack Fire takes the held units below the Target Balance. Where those steps leave nothing to sell, one MANUAL STACK FIRE REFUSED line names why. The sale books as a Manual Fire sale does, opens its Fold Tranches, and spends that one Stack Tranche by the units it sold.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.manual_fire_stack_tranche`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._send_manual_sale`; `src/trading/scrumming_bot.py, in ScrummingBot._spend_fired_rung`

`src/trading/scrumming/execution.py, in ExecutionEngineMixin._manual_sale_plan`

```python
units = self._trade_room_units(price)
if cap_units is not None:
    units = min(units, max(0.0, cap_units))
```

Each Fold Tranches tab draws three budgets from the bot's tranches. The Fold Tranche Budget adds each Fold Tranche's dollars as its row lists them, the wire credits fed into it included. The Stack Tranche Budget adds each Stack Tranche's dollars as its row in the Stack Tranches tab lists them: its unfilled units while it is pending, with those of each pending order joined to it, at its own price, and nothing once it is filled or cancelled. The Total Tranche Budget adds the two as shown, to the cent. A row and its budget read one function per side, at the bot's dollar rate, and the stored Wire Credits and Standing Profits count in none of them (`src/trading/tranche_budget.py, in fold_tranche_usd`, `src/trading/tranche_budget.py, in stack_tranche_usd`).

The Stack Tranches tab's Stack-Tranche Cycle Health box draws the same three budgets from the same rows, then an Extractor Credits row. That row adds the Extractor Credits the bot's Stack Tranches hold and counts the Stack Tranches holding one, and it reads none yet until an Extractor's profit spreads there. Each Stack Tranche row shows its own credit in the Extractor Credits column, after Re-zero $, in Live, Paper and the Simulator and in both builds (`src/gui/main_tabs/stack_tranches_tab_surface.py, in credit_cell`). The box has no Wire Credits, Surplus past the Cap Room or Standing Profits row, because those belong to the Fold side (`src/gui/main_tabs/stack_tranches_tab_surface.py, in stack_budget_rows`).

A tranche whose dollars cannot be read shows a dash in its row. Each budget adds every other tranche and names that one in its mouse-over, in both builds. The system log names the tranches the fleet read leaves out each time that list changes, and says when every tranche reads again (`src/trading/tranche_budget.py, in log_unread_change`).

The last budget row compares the Fold Tranche Budget with Spendable, the cash the exchanges report, to the cent, through the same check the fit below reads. It reads Within at or under Spendable, Over in red above it, and a dash while either figure is not read or while the Fold Tranche Budget leaves out a Fold Tranche, as the fit below does (`src/trading/tranche_budget.py, in fold_check`). A Paper or Simulator bot's check reads that tab's SPENDABLE. The header strip draws the fleet's three budgets as one segment, and FOLD TRANCHES draws red while it is over that cash, as [the header strip](06-trading-tab.md#the-header-strip) states.

No code resets the lifetime counters but the Clear Lifetime Counters control on each Fold Tranches tab (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin.clear_lifetime_tranche_counters`). A merge lowers the opened count, as the Lifetime tranches opened tooltip states. The cycle close ratio is the closed count over the opened count less the discarded count. Where a merge pushes the closed count past that, the cell draws a dash with the two counts beside it, never a share above one hundred percent.

The ratio cell draws red under a half, amber under four fifths, green above, and no colour while fewer than five Fold Tranches are openable, and it decides on the counts themselves. The Qt panel reads the same declared names as the Electron page (`src/gui/main_tabs/fold_tokens_surface.py, in compose_cycle_close_ratio`). A row on the panel reports the queued Fold Tranches against the sales that opened them, and a count above the sales draws red. A bot whose save holds no sale count draws a dash, and the Paper and Simulator panels draw the same row (`src/gui/live_settings/fold_tokens.py, in compose_scrum_sells_row`).

The allotment cell draws red when the queue marks more units than the bot holds. A bot that scrums several times without folding holds the units of each sale in its queue and only the remainder in its position, so this ratio climbs on every scrum and falls on every fold. A ratio above one is therefore not by itself a Fold Tranche whose amount no sale produced; the alignment sweep on load reads that.

Each Fold Tranche row's Projected Accumulation, Surplus, Re-zero $, Cap room and Wire Credits fields, each Stack Tranche row's Projected Accumulation and Re-zero $ fields, and the opening width of the Details window, are on [the window's other tabs](06-trading-tab.md#the-windows-other-tabs). In the Qt window the despawn preview line wraps, so the Fold Tranches tab fits a 1920 by 1080 display (`src/gui/live_settings/fold_chrome.py, in install_despawn_rows`).

`src/gui/main_tabs/fold_tranches_tab_surface.py, in cycle_close_ratio`

```python
if int(closed) < denominator * RATIO_RED_BELOW:
    return [text, FOLD_RATIO_RED_FG_HEX]
if int(closed) < denominator * RATIO_AMBER_BELOW:
    return [text, FOLD_RATIO_AMBER_FG_HEX]
```

#### The alignment sweep on load

When a bot's state is restored, two sweeps read its queued tranches (`src/trading/scrumming/state_io.py, in StateSerializerMixin.import_scrumming_state`). Pooled wire credit stays in the pool until the run's first venue read of the VWAP lands it (`src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.refresh_exchange_position_health`). The first drops each queued Fold Tranche whose amount no sale produced and keeps the aligned ones (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin.retire_unaligned_tranches`). Every Fold Tranche a sale queues after load is built from that sale's own figures, so the sweep has only the queue it finds to judge.

One relation holds across every Fold Tranche a sale queues: its dollars, less the Wire Credit dollars and the dollars a later sale's profit added, equal its units times its sale price, less the trading fee and the share a wire took. The window carries one merge distance of slack at each edge, so at a 0.6 percent fee a Fold Tranche is kept from 0.99301 to 1.00100 of price times units. A Fold Tranche that holds fewer dollars than that is kept, because it waits until its dollars restore its units (`src/trading/scrumming/sizing.py, in unaligned_fold_tranches`). The sweep takes off the Wire Credit dollars first, because wire money reaches a Fold Tranche with no units behind it, and it answers why no sale produced an amount (`src/trading/scrumming/sizing.py, in unproduced_fold_amount`).

A Fold Tranche with no price, with no lot behind its units, or with no readable figure is dropped at every fee. A drop counts as discarded and never as closed, so the panel's opened less closed less discarded equals what is queued, and the bot log names the dropped Fold Tranche's price, units, dollars and the reason. Where a Trading Fee % lowered by more than a tenth of a point moves every Fold Tranche the earlier sales queued below the window at once, the sweep spares one that shares its implied fee with another, and one where none passed the window at all. The log names the fee and how many it spared.

On the stack side one buy's units spread over several Stack Tranches, so each is tested by size and price alone. A Stack Tranche that holds a venue order is kept whatever it reads (`src/trading/stack_math.py, in unproduced_stack_amount`).

```mermaid
flowchart TD
    A[a bot's state is restored] --> B[the alignment sweep drops what no sale produced]
    B --> C[the held-total sweep drops the oldest beyond the held total]
```

#### The held-total sweep on load

The second sweep keeps the aligned tranches up to the held total and drops the oldest beyond it, so the units the queue marks never exceed the units the bot holds (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin.retire_tranches_above_held`). This is not a limit on how many tranches are queued. Many may be queued on either side, and only their sum is bounded. It runs straight after the alignment sweep.

The held total is the sum of the units of the bot's restored lots, because the exchange supplies the holdings on the next tick. A lot with no readable units figure is counted beside the total, never added as zero (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._held_units_now`). A held total of zero or less refuses the whole sweep, every tranche is kept, and the log names the figure.

A Fold Tranche dates by its created stamp and a Stack Tranche by its opened stamp (`src/trading/scrumming/sizing.py, in FOLD_AGE_KEY`). The sweep sorts the queued tranches oldest first and drops from the front while the rest mark more than the held total, so the newest are kept (`src/trading/scrumming/sizing.py, in tranches_beyond_held_total`). A tranche whose stamp is not a positive finite number sorts as the oldest and is counted, and the log states how many the order could not place. One sale stamps every Fold Tranche it queues with one time, so a tie keeps the queue's own order.

A queue that equals its held total is left alone. The sum is exactly rounded, and the dust read scales with the held figure, because one bit of a figure above ten thousand units is wider than the absolute dust (`src/trading/scrumming/sizing.py, in units_dust_at`).

The two queues are read separately against the one held total. A Fold Tranche's units left the position when its sale sold them, and a pending Stack Tranche's units are in it. Only a pending Stack Tranche marks units: a filled one's units left with its sale, and a cancelled one sold nothing. The sweep reads the stack queue on its pending Stack Tranches alone and drops only pending ones, and the log counts how many sat outside the stack total. A Stack Tranche that holds a venue order is kept and charged against the held total first, and where those alone mark more than the bot holds, the log says so.

A Fold Tranche dropped here is units the bot sold and will not buy again at that price. A Stack Tranche dropped here is units the bot holds and will not sell at that price. Each drop is written to the bot log with its price, units, dollars, age in days and reason, and counts as discarded. No order is placed or cancelled, and holdings, cost basis and target balance keep their figures. After a load the sweep ran on, the allotment row reads at or below 1.00x and draws no red, unless a venue order kept a Stack Tranche or the held total cannot be read (`src/gui/main_tabs/fold_tokens_surface.py, in compose_units_marked_row`).

`src/trading/stack_math.py, in rung_is_pending`

```python
def rung_is_pending(record: dict) -> bool:
    """Does `record` read `pending` as its `status`; a filled or cancelled rung
    marks no units."""
    return str(record.get(STACK_STATUS_KEY, "")) == STACK_STATUS_PENDING
```

#### The Fold Tranche Budget within Spendable

The Fold Tranche Budget of the whole fleet never stays over Spendable. At each fleet read of an exchange's account, the fleet's oldest Fold Tranches are removed first, one at a time, until the dollars the rest mark fit Spendable to the cent (`src/trading/container/aggregation.py, in FleetAggregationMixin.fit_fold_budget`). Those dollars are the ones the Fold Tranche Budget adds, wire credits included. A Fold Tranche with no date counts as the oldest. While any Fold Tranche's dollars cannot be read, or Spendable reads below zero, nothing is removed.

A sale's dollars after the fee and the wires go to its own Fold Tranche, or back to the partially filled Fold Tranche whose chunk it sells at or past the transit, and the same fill adds those dollars to the cash. So a sale alone never takes the budget past Spendable. The budget passes Spendable when a buy spends the cash and pays no Fold Tranche, whether this bot or another bot on the account sends it. While an order of this platform has ended since the account last answered, the fit waits for the next read, because that answer does not yet count the fill's cash (`src/exchange/data_pool.py, in MarketDataPool.answers_current`).

An open buy order on the venue keeps its cash in Spendable, because the venue counts the cash it holds for the order. The venue can fill that order before its bot books the fill and pays the Fold Tranches it reaches. So while a bot has an open buy order, the fit leaves that bot's Fold Tranches out, and no other bot's Fold Tranche is removed in their place (`src/trading/bot_container.py, in BotContainer.holds_resting_buy`). The line of a removal in that time names how many bots it left out.

Each removal writes FOLD TRANCHE BUDGET OVER SPENDABLE in its bot's log. The line names the price, units, dollars and age of each Fold Tranche removed, and the removal counts as discarded, never as closed (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin.retire_tranches_over_spendable`). No order is placed or cancelled. Holdings, cost basis and the Target Balance keep their figures. The Fold Tranches a restart restores meet the first read the same way.

Paper removes the oldest Fold Tranches of its fleet after each bot's check, against Paper Spendable. While Paper Spendable reads below zero, Paper removes none and writes FOLD TRANCHE BUDGET FIT HELD once. A Portfolio Battery walk holds one bot. After each fill it removes that bot's oldest Fold Tranches, against the sum of the run's Target Balances (`src/simulator/back_test.py, in walk_spendable_usd`).

`src/trading/tranche_budget.py, in oldest_over_spendable`

```python
for index in order:
    if spendable_check(math.fsum(figures[i] for i in kept), cash) != OVER_SPENDABLE:
        break
    kept.discard(index)
    gone.append(held[index])
```

## 12 - Technical Analysis Indicator Confidence Tiers

Most TA systems stack indicators additively. The Tier-4 suite organizes signals into four confidence tiers with cumulative weighting: Tier-1 (structural, highest weight), Tier-2 (confirmation, medium weight), Tier-3 (momentum), Tier-4 (context). Entries require Tier-1 + Tier-2 alignment; Tier-3/4 scale confidence but cannot override. This tier system arose out of queries with Claude Code while it was roleplaying as a TA Archetype and is only one such example where most of the other such contributions deal with bug fixes.

#### No tiers, one weight per indicator

**Not built as tiers.** The four-tier scheme is a design. The engine has no tier: a signal carries an indicator name, a timeframe, a direction, a confidence, a weight, a details map, a timestamp and an abstention flag, and nothing else (`src/trading/indicators/types.py, in Signal`). No field names a tier, no code groups the voters into tiers, and no rule requires a Tier-1 and Tier-2 alignment before an entry.

What runs is a flat weight per indicator. Each of the twelve voters carries one number between 0.8 and 1.2, and a signal's score is its direction times its confidence times that weight. Every vote can move the total, and none can veto another. A new bot starts with all twelve at 0.0 (`src/trading/ta_engine.py, in new_bot_weights`), and the published figures below are the start figures of the TA Indicators sliders. The first buy, under entry 1, states what twelve zeros hold.

`src/trading/ta_engine.py, in DEFAULT_WEIGHTS`

```python
DEFAULT_WEIGHTS = {
    "bollinger_bands": 1.0,
    "vortex": 0.9,
    "macd": 1.2,
    "stochastic_rsi": 1.0,
    "ichimoku": 1.1,
    "volume": 0.8,
    "slingshot": 1.0,
    "adx": 1.0,
    "kaufman_er": 1.0,
    "supertrend": 1.0,
    "zscore": 0.9,
    "rsi": 0.8,
}
```

#### The build this specifies

A tier is a second map beside the weights, and the veto is one test in the aggregator: with tier alignment required, a vote whose leaning voters hold no Tier-1 and Tier-2 pair reads zero confidence. The signal grows one field, and it goes last, because the signal is built by position and a field placed earlier would re-bind an existing argument.

*Proposed, not present, in `src/trading/ta_engine.py`:*

```python
DEFAULT_TIERS = {
    "bollinger_bands": 1,
    "ichimoku": 1,
    "supertrend": 1,
    "macd": 2,
    "vortex": 2,
    "adx": 2,
    "stochastic_rsi": 3,
    "rsi": 3,
    "slingshot": 3,
    "volume": 4,
    "kaufman_er": 4,
    "zscore": 4,
}
```

#### What a trade needs from the vote

Outside the BB Tolerance zone, a trade the vote decides needs three agreeing indicators: the vote must top what the two heaviest voters reach at full confidence. The rule passes a bot with every weight at zero, and such a bot sends no first buy and no first entry, because the first-buy read refuses it before any vote (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._first_buy_read`). Inside the zone the vote sets only when the bot trades. The bot waits while the vote reads price going deeper and tops the zone's line raised by the boost, and trades otherwise (`src/trading/vote_boost.py, in zone_timing`).

`src/trading/ta_engine.py, in three_agree`

```python
if not any(sig.weight > 0.0 for sig in signals):
    return True
return confidence > two_indicator_ceiling(signals)
```

## 13 - Initial-Purchase-Price Floor on Folds

This rule asserts that a subsequent Fold occurring after a Scrum MUST be less than sell. This, of course, is asserted by Bollinger Band Travel, Minimum Opposing Trade Distance, Target Balance Not Zero, etc.

Now: every fold path pays a Fold Tranche only at or under its own sale price less the distance, with Wire Credits or without. Every Fold Tranche reads one distance, the bot's distance settings at the tick's band, and one whose own dollars cannot restore its units at that distance waits for the lower price where they can (`src/trading/scrumming/sizing.py, in tranche_rebuy_price`).

#### The floor on each Fold Tranche

Every Fold Tranche stores the price of the sale that queued it. The rebuy factor is one minus the distance. A one percent interval with a six tenths fee gives a distance of 1.60 percent and a factor of 0.984, so a Fold Tranche a sale at $100.00 queued is paid at $98.40 or lower. The factor clamps its own percentage, so a negative percentage cannot lift it above 1.0 and the guide cannot read above the price it starts from.

The same distance holds in three places, so the rule cannot be true for the bot and false for a Fold Tranche: the hysteresis gate, each Fold Tranche's rebuy price, and the price of each new Stack Tranche. A distance setting that holds no number refuses the scrum and the fold, and the bot log names the setting (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._refuse_unreadable_distance`). The fold diagnostic line also counts the Fold Tranches eligible against each one's original cost (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_fold_diagnostics`).

`src/trading/otd_math.py, in fold_rebuy_factor_from_pct`

```python
def fold_rebuy_factor_from_pct(otd_pct: float) -> float:
    return 1.0 - (clamped_otd_pct(otd_pct) / 100.0)
```

#### The units a Fold Tranche restores

A Fold Tranche can take money from more than one sale: a later sale sends a chunk's dollars back to it, and two Fold Tranches within a tenth of a percent combine. A chunk sent back leaves its sale price unchanged, and the dollars the chunk's profit added sit apart from its own sale dollars. Where a saved Fold Tranche carries a blend rate, the checks that hold its dollars against its sale read that rate instead of its sale price, and no path writes one (`src/trading/scrumming/sizing.py, in tranche_sale_rate`).

A fold's extra is the units it bought less the units the Fold Tranche's sale sold. The sell fee does not count as extra, and a cycle that ends with fewer units books no gain.

`src/trading/scrumming/sizing.py, in units_at_scrum`

```python
units = as_finite_float(record.get("units", 0.0))
if units is None or units <= 0.0:
    return 0.0
return units
```

#### Where a Fold Tranche's rebuy guide is placed

The guide starts from the price the Fold Tranche's sale sold at, its Sell ref, and never from the price first paid. A guide above the cost basis is normal, because a bot that sold high can fold above its own cost and still gain units. The Fold Tranches table carries no Original cost column, and the price first paid shows in the Fire confirmation, as [the window's other tabs](06-trading-tab.md#the-windows-other-tabs) state.

The distance is the scrumming interval plus the trading fee, both declared in the bot's config, plus the band extension at the tick's band (`src/trading/otd_math.py, in minimum_opposing_trade_distance_pct_from_config`). With a $100 Sell ref and no band extension, a 1.0% interval and a 2.9% fee give a distance of two fees, 5.80%, and a guide of $94.20. A 7.3% interval and a 0.6% fee give 7.90% and $92.10.

`src/trading/otd_math.py, in fold_rebuy_price`

```python
def fold_rebuy_price(sell_ref_price: float, otd_pct: float) -> float:
    return float(sell_ref_price) * fold_rebuy_factor_from_pct(otd_pct)
```

#### What the row's guide and percentage mean

The Status cell states the move the live price must make to reach the guide, so the figure carries a minus while the price sits above it. With a $100 Sell ref and a distance of 1.60%, a price of $110 reads Needs -10.55% and a price of $90 reads Reached +9.33%. The Min rebuy tooltip names both prices the guide sits between: *A guide, not a trigger: sell ref $100.00000000 less 1.60% is $98.40000000. A fold-back still needs TA.*

Each row's guide and status read the bot's one distance, so a Fold Tranche with Wire Credits shows the same price as one without, and one short of dollars shows the lower price at which its own dollars restore its units (`src/gui/main_tabs/fold_tranches_tab_surface.py, in rebuy_guide`). The Live, Paper and Simulator panels and both React pages draw the Min rebuy and Status cells from this one module, and the page model derives the factor from the percentage.

`src/gui/main_tabs/fold_tranches_tab_surface.py, in status_move_pct`

```python
def status_move_pct(price: float, threshold: float) -> float:
    return (threshold - price) / price * 100.0
```

## 14 - Position Ceiling and Detonation

This setting allows a total profit cap to be set for a given position before it sells its entire or a large portion of its total value.

#### The position ceiling

The entry covers two mechanisms on opposite sides of the cycle, and both start off. The ceiling brakes buying. It is the anchor target times a multiple clamped between one and ten, five by default. A fold's size tapers as the position nears it: full size below half the ceiling, a linear taper from full to a tenth across the upper half, and a hard stop at the ceiling. The taper multiplies the dollars a fold spends and never the interval between folds, and the ceiling starts no sale (`src/trading/scrumming_bot.py, in ScrummingBot.fold_size_taper`).

`src/trading/scrumming/sizing.py, in fold_size_taper`

```python
def fold_size_taper(ratio: float) -> float:
    if ratio >= 1.0:
        return 0.0
    if ratio < TAPER_START_RATIO:
        return 1.0
    return 1.0 - (ratio - TAPER_START_RATIO) / TAPER_START_RATIO * TAPER_DROP
```

#### Detonation

Detonation sells. It needs the feature on, a position above the anchor, and a bullish vote at or above the confidence minimum on the detonation timeframe, one day by default, where three indicators agree. The vote reads the bot's own twelve weights. The check is edge triggered, so one bull reversal fires it once, and it runs at most once an hour. The executor market-sells the surplus above the anchor, clears the Fold Tranches and reseeds the lots, so it takes the excess above the anchor and not the whole position (`src/trading/scrumming_bot.py, in ScrummingBot._check_detonation_trigger`). New Trading Rule 1 holds the sale while the candle is red, and the held check gives back its edge, so the next tick reads it again (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_detonation`).

The minimum can be set from 0.00 to 1.00 in the Min Confidence box. The box and the saved bot open at one declared figure, 0.75 (`src/trading/container/config.py, in DETONATION_CONFIDENCE_MIN_DEFAULT`). The minimum reaches the status every screen reads, so the Fire tooltip on a Bot Swarm row names the figure a vote has to clear.

The ceiling and detonation settings reach the bot (`src/trading/container/config.py, in _BOT_CONFIG_SCRUMMING_ONLY_FIELDS`). The edge flag is saved with the bot and read back on load, so a restart does not present a bull run the check already fired on as a fresh one (`src/trading/scrumming/state_io.py, in StateSerializerMixin.export_scrumming_state`).

`src/trading/scrumming_bot.py, in ScrummingBot._check_detonation_trigger`

```python
clears_bar = (
    summary.consensus_direction == SignalDirection.BULLISH
    and summary.consensus_confidence >= conf_min
)
is_bullish = clears_bar and three_agree(
    summary.consensus_confidence, summary.signals
)

fired = is_bullish and not self._detonation_last_signal_bullish
self._detonation_last_signal_bullish = is_bullish
```

## 15 - Proof of Accumulation (PoA)

This is another one of the larger and more distinguishing features of the platform. At this point, it is a design proposal for a blockchain that provides certified trade performance between competitors without revealing their specific strategy tunings within Acervator or their identity. When this blockchain is initiated, ZERO tokens for it will exist in the world. I intend it to be, much like BTC to 1) have a fixed supply, 2) mean something through its generation and acquisition. Tokens are only created through the PoA tournaments and defeating Token Beasts or inflicting the most damage to them in a colosseum format. Additional functions would allow PoA tokens to be socketed into the platform to change its appearance and identify a user as a victor.

Now: no Proof of Accumulation code is in the tree. The bar draws a PoA tab and a Quint tab between Swarm and History, and neither one opens (`src/gui/main_tabs/main_window_surface.py, in INACTIVE_TABS`).

In development.

## 16 - Technical Analysis, Goodness of Fit, and the Confidence Index

The Confidence Index is the collated result of the 12-indicator Voting Panel and emulates the concept of a set of features (market structures / indicators) being read by a system having similar measurements for a given or expected or past action i.e. a Fold will always have a certain number of indicators voting bearish before its released for execution.

#### The Confidence Index

The voting engine builds twelve voters and holds twelve weights. The net is the bullish score minus the bearish score, and the confidence is the absolute net divided by the summed weight of the voters that did not abstain. Two bulls at weights one and two against one bear at weight one give a net of 2.0 and a confidence of 0.5. A single bull beside an abstainer of weight three gives 1.0, not 0.25, because the abstainer leaves the denominator.

Confidence counts the breadth of agreement across the panel, not the strength of one reading. An abstention is declared rather than inferred: an indicator with too little history returns a made-up middle reading, and counting it would dilute a real consensus. A signal's score is its direction times its confidence times its weight (`src/trading/indicators/types.py, in Signal.weighted_score`). The API Interaction Log and the Stocks window's New Accumulation Bot box both name the twelve voters the engine builds.

`src/trading/ta_engine.py, in VotingEngine._aggregate`

```python
net = bull_score - bear_score

voted_weight = sum(s.weight for s in signals if not s.abstained)
consensus_conf = abs(net) / voted_weight if voted_weight > 0.0 else 0.0
```

#### Goodness of fit

Goodness of fit compares the Simulator against the live platform. Its criterion is the Validation baseline: the Simulator's copy of each bot answers each candle where a recorded trade occurred as the Live bot that made the trade did (`src/simulator/validation.py, in bot_baseline`). A candle that differs names its first difference: a setting, an indicator vote or a gate (`src/simulator/validation.py, in missing_order_difference`).

Each Portfolio Battery run writes one report, a page and a sidecar (`src/simulator/parity_report.py, in ParityReport`). Each Back Test writes one report page, with a row for each bot (`src/simulator/user_back_test.py, in report_text`). Each Validation run writes its list to the run's own log, each row naming the run (`src/simulator/validation.py, in log_list`).

## 17 - Tiered Strategy Validation and Workflow

Acervator has many unique characteristics and many of these are rooted in attempting to protect an investor from themselves. As such, I have designed a means of self-contained strategy testing that is meant to educate and validate before any attempt at using the platform against actual personal funds is ever attempted. Some may be confident or skilled enough to skip these protective steps. That is an individual user choice. I did not follow this workflow while developing it but I know exactly how my strategy works and when it is not. Given this, the intended workflow for a new user of Acervator should be Simulator > Paper Trader > Live. The system is configured so that the relevant operational elements, such as the Market Inspector, can inject Simulator and Paper equivalents into the appropriate Bot Swarm layers or bot fleet under the respective tab.

#### The four stages

All four stages are built, each on its own tab: the Market Inspector, the Simulator, the Paper Trader and Live. Live is the tab the part list calls Trading, and it is third in the tab order (`src/gui/main_tabs/main_window_surface.py, in CANONICAL_TAB_ORDER`). The Simulator and Paper each load a fleet from the saved bots, and the Inspector pushes a candidate to the Simulator, the Paper Trader or Live on a press, as [the Market Inspector page](08-tabs/market-inspector.md#push-to-the-simulator-the-paper-trader-and-live) states. The workflow runs Market Inspector, then Simulator, then Paper, then Live.

Paper proves a strategy against the real market in real time before real money reaches it, and it runs at the market's own pace. It shares one trading logic with Live and the Simulator over three data sources, and it does not import the live stateful shells. The shelved stock window's model defaults to no Paper Trader tab and names a module that does not exist (`src/gui/main_tabs/stock_main_window_surface.py, in StockMainWindowModel.__init__`).

`src/gui/main_tabs/main_window_surface.py, in CANONICAL_TAB_ORDER`

```python
CANONICAL_TAB_ORDER = (
    SIM_TAB,
    PAPER_TAB,
    LIVE_TAB,
    CHARTS_TAB,
    INSPECTOR_TAB,
    SWARM_TAB,
    POA_TAB,
    QUINT_TAB,
    HISTORY_TAB,
    STATUS_TAB,
    CONSOLE_TAB,
)
```
