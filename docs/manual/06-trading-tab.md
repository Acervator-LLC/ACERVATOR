# System Architecture and Features Catalogue

Acervator features a semi-modular / layered design that nests a hyper-vigilant trading engine capable of operating in multiple investment domains simultaneously and all from one terminal. The Main Window contains all of the various subsections found in each subsystem tab. As it stands, the existing and planned subsystem tabs are: Simulator, Paper Trading, Trading (Live), Market Inspector, Bot Swarm, Asset Charts, History, Console, Proof of Accumulation (PoA), and System Status. Most of these subsystems interact with each other to some degree. Key isolations exist between the three trading tabs and their wiring to Market Inspector, Bot Swarm, and History.

Now: the tab bar shows eleven tabs, and the PoA and Quint tabs open no screen. [Tab bar](08-tabs.md#the-tab-bar) lists every tab in its order.

Code: `src/gui/main_tabs/main_window_surface.py, in BAR_TAB_ORDER`

## The mark

![The Acervator mark, the sigil the splash screen paints at launch.](splash-mark.png)

The splash screen draws this mark when the application starts. It plays back a list of drawing steps, and one function writes the mark's steps.

Code: `main.py, in SplashScreen.paintEvent`; `src/gui/main_tabs/splash_screen_surface.py, in sigil_ops`

Under the mark and the ACERVATOR name, the splash screen shows the Latin phrase from the [title page](01-title.md). Then it fades to the English translation from the same page. The English line stays until the splash screen fades out. One line shows at a time, and both builds take the line from one list.

Code: `src/gui/main_tabs/splash_screen_surface.py, in phrase_line`

Each fade below holds two numbers: the second the fade starts, and how many seconds it lasts.

Code: `src/gui/main_tabs/splash_screen_surface.py, in LATIN_FADE`

```python
LATIN_FADE = (1.5, 0.8)
LATIN_FADE_OUT = (3.75, 0.4)
ENGLISH_FADE = (4.15, 0.4)
```

## Trading Tab

Here you see the first subsystem we are going to cover. This order will primarily be due to familiarizing the prospective investor or user with the core trading philosophy and strategies that drive Acervator. To begin, the platform runs locally on whichever hardware is selected. A single authorization phase requiring a purchased license key will be the only non-exchange communication the application will ever need. The user’s keys and secrets are stored locally and encrypted after API handshake verification passes, which allows the chosen exchange to be initialized. At a later development stage, I have plans for dedicated hardware that uses a hardware key for quick boot into a given user’s account. This hardware also allows the platform to run in isolation under Linux.

Now: the application has no license check. Beyond the exchanges, it calls news feeds, CoinGecko and Yahoo Finance. It also calls AI, alert and posting services when you turn them on.

Code: `src/gui/crypto_news_ticker.py, in fetch_one`

### Download and open the application

Every build is on the [Releases page](https://github.com/Acervator-LLC/ACERVATOR/releases). The newest release holds six files, two for each system, and nothing needs installing. Pick one file by how its name ends.

| the file ends with | your computer | interface |
|---|---|---|
| `-qt-windows.zip` | Windows | Qt |
| `-react-windows.zip` | Windows | React |
| `-qt.dmg` | macOS | Qt |
| `-react.dmg` | macOS | React |
| `-qt.AppImage` | Linux | Qt |
| `-react.AppImage` | Linux | React |

On Windows, right-click the zip, choose Extract All, open the folder it makes, and double-click the program inside. The first time, Windows says *Windows protected your PC*, because the program carries no paid code-signing certificate. Click More info, then Run anyway.

On macOS, double-click the disk image and drag Acervator to the Applications folder. Then macOS refuses the first launch, because the application carries no Apple Developer signature. On macOS 15 and later, open System Settings, choose Privacy & Security, click Open Anyway, then confirm. On macOS 14 and earlier, right-click the application, choose Open, then choose Open again.

On Linux, the file is for a standard 64-bit PC (x86_64). Right-click it and choose Properties to mark it as runnable. In GNOME Files, turn on Executable as Program. In other file managers, open Permissions and tick the box that lets the file run as a program. In a terminal, `chmod +x` on the file does the same. Then double-click it.

An AppImage opens through FUSE, which the `fuse3` package installs. Where FUSE is not available, start the file from a terminal with `--appimage-extract-and-run` after its name.

You take each of these first-launch steps once per download.

The release page names each file's system and interface from these two tables.

Code: `.github/workflows/release.yml, in PLATFORM`

```python
PLATFORM = {".zip": "Windows", ".dmg": "macOS", ".AppImage": "Linux"}
INTERFACE = {"qt": "Qt", "react": "React"}
```

![The Trading tab, with Privacy Mode on.](p15-i0.png)

1 - Add Exchange - User provides valid API key and secret for target exchange - Platform validates with an API handshake - Exchange Initializes

Now: you add the key on the Exchanges page of Settings. Where the exchange offers a key check, the page checks the key before it stores it. The exchange's tab appears when the Settings window closes. [Settings > Exchanges](08-tabs/settings.md#settings--exchanges) gives the steps.

Code: `src/gui/settings_dialog.py, in SettingsDialog._add_exchange`

After an exchange is connected to the platform, bots can be added to target entire or portions of existing positions. Bots can also use standing liquidity to enter positions for the first time. The two primary bots used by Acervator are known as Scrumming and Extractor, with the conceptual Modulus Bot to be added later. The first two are the active traders that continuously interact with the market. The Modulus Bot, by contrast, will be a macro-strategic interface designed to trigger portfolio-scale shifts in response to custom market signals. It can best be visualized as a modular synthesizer with investment and market-specific functions.

### Scrumming Bot

If Acervator has a crown jewel, this bot is it. The scrumming bot is what houses and executes the harvest-fold method, and the harvest-fold method is what led to the creation of the platform itself. All else stems from this origin point and the simple revelation that allowed the method to be discovered (or probably rediscovered) by nonmathematical eyes. Instead of paying attention to what my entire portfolio was doing, I opted to start focusing on a single position until I had found a strategy that was more reliable than Grid Bots or standard speculation. I was convinced such a method existed. I thought it absurd that price charts could not be played better when there was obviously so much room for improvement. You do not have to predict the market. You flow and mold your portfolio to it as time goes. Scrumming allows profits to be shaved off, held and reinvested in a cyclical, reliable manner. It sizes its trades in direct proportion to actual market movement as it relates to position value drift. Trading in this manner allows a fixed balance for a position to be maintained and asserts the truth that “Position X is Y value. Any deviation from Y is a Target Delta and is subject to a Scrum (Sell) or Fold (Buy).” The primary weaknesses to this strategy are not having an equal amount of liquidity to the position value (a $500 Scrumming Bot should be supported by $500 of liquidity when initialized) and severe market downturns with little or no short-term upside. Such downturns can lock most liquidity for the position into the Target Asset. Scrumming is a survival strategy and is directionally agnostic but also depends on the market to cycle. I also refer to this simply as Accumulation Trading.

### Scrumming Bot Terms

Target Balance - The initial value of the position to be taken or controlled by the Scrumming Bot. The bot will monitor the market for bullish or bearish conditions, check for Target Balance deviations (Target Delta), and re-zero back to the set point. It will repeat this until stopped by the user or some other market condition.

Target Delta - The amount by which a position value has drifted from the Target Balance. The Target Delta is denoted by the Ammo column under the Scrumming Bot list of the Trading Tab. This Target Delta is the amount of value that will be fired during the appropriate market conditions.

Now: once the Target Delta is past the Opposing Trade Interval, a scrum sells the whole Target Delta. A fold that the gates allow buys the whole Target Delta too. Only two things make a fold smaller. One is the Position Ceiling taper. The other is the hedge budget below the bot's average entry price, while Hedge Rebalance Active is ticked. A queued Fold Tranche never changes the size. [How a fold pays Fold Tranches](05-novel-concepts.md#how-a-fold-pays-fold-tranches) gives the rule.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_fold_target_delta`

A Whole Unit Scrumming bot trades only the whole units the Target Delta holds, as [Whole Unit Scrumming](05-novel-concepts.md#whole-unit-scrumming-and-its-single-unit-tolerance) states. When the taper leaves a fold under one whole unit, the fold holds. Its gate row then reads position-ceiling(fold-taper).

Code: `src/trading/scrumming/sizing.py, in tolerance_units`

Scrum - To sell an amount from an investment position that allows it to return to its initial price level. This never closes the position. This Scrum is the first half of the infinitely divisible circle that can persist for such positions in a healthy market.

Fold - To buy an amount for an investment position that allows it to return to its initial price level. This also drives Compounding Growth based on Local Volatility and is restricted by the Maximum Growth Per Cycle setting. That setting has been set to a conservative 1% globally for Acervator’s live test and development run.

Now: a fold pays each queued Fold Tranche whose price it reaches, as [How a fold pays Fold Tranches](05-novel-concepts.md#how-a-fold-pays-fold-tranches) states. Only the Fold Tranches whose Min rebuy $ sits below the position's venue VWAP grow the Target. The venue VWAP is the exchange's own average entry price for the coin, across the whole account. A Standing Tranche never grows the Target. Each Fold Tranche that grows it adds its share of the Surplus left after the fold's cost and fee. A Standing Tranche's share goes to Standing Profits, as [Standing Tranches and Standing Profits](05-novel-concepts.md#standing-tranches-and-standing-profits) states. The bot's own Max Target Growth % caps that growth, and a new bot starts at 1%. [Growth below the venue VWAP](05-novel-concepts.md#growth-below-the-venue-vwap) gives the rule.

Code: `src/trading/scrumming/sizing.py, in surplus_share_below_vwap`

A buy goes out only when the free balance of the currency it spends covers the price times the amount. The exchange connection reads that balance just before the send. If the balance falls short, nothing is sent, and the log names both figures. This last check leaves out the fee. A buy that fits only without its fee still reaches the exchange, and the exchange refuses it.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector.place_order`

Each exchange call of a buy goes ahead of the price reads in the exchange's call queue. That holds for every call, from the open-orders read to the send. A full queue never refuses these calls. When the exchange cannot confirm the bot's holding of the coin, the bot refuses the buy.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_buy`; `src/exchange/ccxt_connector.py, in SyncCall.to_venue`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._verify_buy_safe_or_refuse`

![The wizard's first page: Trading Mode, with Scrumming selected.](p16-i0.png)

When the +New Bot button is pressed, the above window appears. Currently there are two “trading mode” options (this name will be changed to Strategies). We are only interested in the Scrumming Bot at this point.

Now: the button reads +Bot. The first page offers the options that [Trading Mode page](#trading-mode-page) lists for each asset class.

Code: `src/gui/main_tabs/exchange_tab_surface.py, in ADD_BOT_LABEL`

![The wizard's asset page: exchange, base currency and target asset.](p17-i0.png)

After Scrumming / Accumulation is selected, next we are presented with Exchange, Base Currency, and Target Asset options.

Now: the page asks in grids: Exchange, Sector, Sub-sector, Base Currency and Target Asset. The Exchange grid holds only the venues whose API is active. The [Select Asset Pair page](#select-asset-pair-page) explains each grid.

Exchange - A privately and federally licensed financial platform that allows API interfacing for remote or automated trade execution.

Base Currency - This will be a National Currency, Stable Coin, or High Volume Crypto (BTC, ETH, BNB) for which multiple trading pairs are available on the selected exchange.

Now: the grid also offers a currency that the exchange quotes in only one market. The Base Currency grid of [Select Asset Pair page](#select-asset-pair-page) explains it.

Code: `src/gui/main_tabs/bot_wizard_surface.py, in base_items_for`

Target Asset - This is the asset in which the scrumming bot bases its position. If $50 and A05 are selected, it will strive to maintain and compound against a balance of $50 in A05 until it is shut down or some other adverse market condition occurs.

### Trading Parameters

Next, we come to the combined Scrumming Bot configuration page, which has several sections for fine-tuning how the specific instance behaves. Given that Acervator, at the time of this writing, is still in active development, the description for each setting should be seen as a design intention should any issues be encountered.

![The Trading Parameters group of the wizard's parameter page.](p18-i0.png)

Order Visibility - Trades are listed on the order books or tracked internally to the platform.

Now: Order Book sends limit orders, which show on the exchange's order book. Internal sends market orders. With either choice, a Stack Tranche keeps no open order of its own.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_sell`

Aggressive Trading - Trades are priced so that they fill immediately. Trading this way is a bit like guerrilla warfare. In and out before anyone notices.

Now: no bot offers this setting, so no wizard or settings tab shows it in either build. A saved bot that holds it loads without it.

Code: `src/trading/container/config.py, in _sanitize_deprecated_kwargs`

Stack Mode - Stack Mode enables Stack Tranches which operate on the Sell or Scrum side. This forms the “upside” of the organic ladder structure whereas Fold Tranches form its “downside”.

Now: every filled buy opens Stack Tranches above its fill price. That holds whether the exchange reports the fill in its first answer or at a later read. Each Stack Tranche holds the units that sit above the Target at its own price. A buy opens none while a scrum has left a Stack Tranche unfilled. A buy that opens none writes one line in the bot log that says why. [Stack Tranches](05-novel-concepts.md#stack-tranches) gives the rule.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._spawn_stack_from_fold`

A scrum or a distribution sale goes out as one order. It sells the units above the Target, less the units in every open sale this bot sent. Sometimes those open sales leave no units, or fewer than the exchange's minimum order. Then the SCRUM HELD or DIST HELD line names the open sale with the highest price.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._trade_room_units`

On a Whole Unit Scrumming bot, each Stack Tranche holds whole units. Its price is the higher of two prices: its ladder price, and the lowest price that sells those units. [Stack Tranches](05-novel-concepts.md#stack-tranches) gives the rule.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._spawn_stack_from_fold`

A buy grows the lowest-priced Stack Tranche that a scrum left unfilled. It grows that Stack Tranche no further than the units above the Target. A Stack Tranche that still holds an order at the exchange waits until the exchange closes that order. On a Whole Unit Scrumming bot, a buy grows none. The bot log says why.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._grow_unfilled_stack`

Each settled piece of a scrum uses up the waiting Stack Tranches at or under its price, lowest price first. A Stack Tranche used up in full reads filled. One used up in part keeps its open units.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._spend_rungs_by_sale`

Three reads check the bot's holdings against the exchange: the holdings audit, the start-up read and the boot handshake. Each one first books every filled piece of a Stack Tranche order. Only then does it read the balance. While an order cannot be read, none of them adopts any units.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._reconcile_resting_orders`

The size of a sale comes from this step: the holdings less the units in this bot's open sales, measured against the Target.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._trade_room_units`

```python
        return units_above_target(
            self._current_holdings - self._open_order_units("sell"),
            self._target_balance,
            price,
            float(self._quote_to_usd or 1.0),
        )
```

Split Distance - This setting determines the spacing between tranches if Tranche Spread (not available yet) is being used.

Now: Split Distance sets the percent gap between Stack Tranches while Stack Mode is on. No Tranche Spread row exists.

Code: `src/trading/stack_math.py, in ladder_offsets_pct`

Tranche Spread - This allows a given Scrum or Fold to divide its result X# of times across multiple incremented (as dictated by Split Distance) positions.

Now: no Tranche Spread row exists. Stack Mode splits a buy's units across rising prices, and a scrum goes out as one order.

Code: `src/trading/stack_math.py, in split_scrum_into_tranches`

Tranche Count - This can also be referred to as Spread Count. It determines how many pieces a given Scrum or Fold is split into and distributed across incremented tranches as opposed to just one.

Now: Tranche Count is the number of Stack Tranches one ladder aims for, from 2 to 20. A fold still buys in one order.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._spawn_stack_from_fold`

Spacing - This adds a scaling factor to Split Distance. It works in conjunction with Tranche Spread and Tranche Count to induce curves and more aggressive growth within the ladder structure.

Now: Spacing multiplies Split Distance tranche by tranche. Linear gives 1, 2, 3; Quadratic gives 1, 4, 9; Exponential gives 1, 2, 4. Each Spacing choice names its first four figures, in the wizard and on a running bot's Settings tab, in both builds.

Code: `src/trading/stack_math.py, in level_multipliers`; `src/gui/main_tabs/live_settings_tab_surface.py, in spacing_items`

Personal Hold - Setting to be removed.

Now: no Personal Hold row or setting exists. The bot drops a saved value when it loads.

Code: `src/trading/container/config.py, in _sanitize_deprecated_kwargs`

![The Scrumming Settings group.](p19-i0.png)

Scrolling down, we next find the first block of Scrumming Settings. These settings are the core or basic metrics for a Scrumming Bot.

Opposing Trade Interval - Establishes the minimum travel distance required by price action from the point of a given trade in order for the next trade of the opposite type to occur.

Now: a scrum or a fold needs a Target Delta of at least this share of the Target. An opposing trade also waits for price to move the Minimum Opposing Trade Distance from the last Scrum or Fold. That distance is this interval plus the fee, and never less than two fees. [The distance rule](05-novel-concepts.md#the-distance-rule) gives the rule.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_fold_target_delta`

A Fold Tranche's rebuy price sits under its sale price by that distance plus Band Travel. A fold pays each Fold Tranche whose rebuy price it reaches.

Code: `src/trading/scrumming/sizing.py, in eligible_fold_tranches`

BB Tolerance - Determines the minimum distance of the Bollinger Band extent price action must be in order for a trade action to occur.

Now: BB Tolerance sets how close price must sit to a Bollinger Band to count as at that band. It is a percent of price, on the band the Target Delta points to. The same figure also sets the Landing Strip. That stretch near the band is the band zone.

Code: `src/trading/indicators/bb_proximity.py, in band_zone`

Inside the band zone, the vote decides when the bot trades, never whether it trades. [What a trade needs from the vote](05-novel-concepts.md#what-a-trade-needs-from-the-vote) gives the rule. When price touches the band itself, one trade re-zeroes the whole Target Delta, whatever the vote reads.

Code: `src/trading/band_touch.py, in touch_read`

The touch uses the same Bollinger Bands as the voting panel, over the candles the bot already holds. The latest price read stands as the close of the forming candle, so the touch asks the exchange for nothing extra. A touch counts at the first read where price sits at or past the band on the Target Delta's side. The highest and lowest prices read inside the forming candle count too, so a wick between two reads still counts. A touch at the lower band is a fold, and a touch at the upper band is a scrum.

Code: `src/trading/band_touch.py, in touch_read`

A continuing trend holds the touch back. The hold stands while the two newest closed candles both touched that band. The newer one must also close the move's way, with a larger body than the older one. A touching candle with a smaller body or the other colour ends the hold. Then the next touch re-zeroes.

Code: `src/trading/band_touch.py, in band_walk`

On the fold side, a band that moves faster than its normal pace marks a large candle. The fold then waits for a read where the band steadies. The normal pace is the middle value of that band edge's moves over the last 20 closed candles. The hold stands while the edge's move since the last read, scaled to one candle, is over 4.58 times that pace.

Code: `src/trading/band_touch.py, in BAND_PACE_MULTIPLE`

A scrum at the upper band never waits for the band's pace, because only the fold side holds this check.

Code: `src/trading/gate_chain.py, in build_scrumming_fold_chain`

The vote reads the same candles as the live band, and the Z-Score also reads the 200 candles before them. After a stop, the Z-Score also reads the candles from the time the bot was stopped.

Code: `src/trading/ta_engine.py, in VotingEngine.compute_all`

Once per candle, the bot asks for the newest 300 candles of its TA Timeframe, in one request. Its first read after a stop also asks for the candles of the stopped time. A Robinhood bot builds its candles from Robinhood's own prices instead, as [Robinhood's candles](#robinhoods-candles) describes.

Code: `src/trading/candle_feed.py, in READ_CANDLES`; `src/exchange/price_minutes.py, in PriceMinutes`

Sometimes the exchange sends no candle for a span with no trades. That span then reads at the close before it, with volume 0. The latest price read closes the forming candle. When the exchange has not sent the forming candle yet, it opens at the first price the bot read inside it. New Trading Rule 1 reads that open.

Code: `src/trading/band_touch.py, in vote_candles`

The Z-Score also reads the turning points its chart remembers from earlier reads, the newest 25 on each side. Each read adds every turning point it finds whose next candle has closed.

Code: `src/trading/indicators/zscore.py, in chart_turns`

After a stop, the first read asks the exchange for the candles that no read saw. It adds their turning points too.

Code: `src/trading/candle_feed.py, in StopRead`

Inside the zone, four readings count as a vote for the turn:

- the Vortex line of the move, at its ceiling
- the MACD histogram, turning back toward zero
- the Stochastic RSI %K, pinned at that band
- a falling ADX, with the move's DI line on top

Code: `src/trading/vote_boost.py, in radar_signals`

On the first bar of a new MACD histogram colour, the MACD reads as a momentum reversal. The panel, Net, Comp and every gate read it that way, inside the zone and out. A rising bar votes bullish, and a falling bar votes bearish. Its strength is the larger of two figures: the MACD's own reading that way, and how near price stands to that band. Outside the zone, the panel, Net, Comp and every gate keep every other indicator's own vote.

Code: `src/trading/vote_boost.py, in colour_turn_signals`

Inside the zone, the band_zone rule lets a trade past four gates on either side: the TA gate, ADX, the efficiency ratio and the Z-Score. On a scrum, it also lets the trade past trend hold, the gate only the scrum side holds. At the band, the band_touch rule lets a trade past those gates, the zone timing and the higher-timeframe defer as well. At the band, only the continuing-trend gate then reads the trend. Each light a rule clears reads overridden, with that rule's name. [The zone release](07-indicators.md#the-zone-release) sets out the rule.

Code: `src/trading/gate_chain.py, in GateChain.releases`

Some checks still hold a trade, inside the zone and at the band alike:

- the phantom lock
- the Minimum Opposing Trade Distance and its two-fee floor
- New Trading Rule 1
- a circuit breaker
- a price more than 20 seconds old
- the Target Balance, on either side
- the exchange's minimum order and size step
- the cash for a fold
- an open order on the same side
- the position ceiling

Code: `src/trading/gate_chain.py, in HysteresisGate`

Inside the zone, the higher-timeframe defer still holds a trade as well. The bot log names each hold in one line. A sale must then clear the slippage check, as [A sale and the venue's book spread](#a-sale-and-the-venues-book-spread) sets out.

Code: `src/trading/gate_chain.py, in GateChain.releases`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._checked_sale`

A zone visit opens when price enters the zone on the Target Delta's side, with the Target Delta past the interval. A fill on that side closes the visit. A visit with no fill stays open for the first read after price leaves the zone. On that read, the bot takes the re-zeroing trade if the Target Delta is still past the interval. A safety hold can still stop it, and the log then reads LATE TURN.

Code: `src/trading/vote_boost.py, in zone_visit`

The gates the zone lets a trade past, for each side:

Code: `src/trading/gate_chain.py, in ZONE_RELEASED_GATES`

```python
ZONE_RELEASED_GATES: dict[str, tuple[str, ...]] = {
    "scrum": (
        TADirectionGate("scrum").name,
        TrendHoldGate.name,
        ADXTrendSuppressionGate.name,
        EfficiencyRatioRegimeGate.name,
        ZScoreExtremityGate.name,
    ),
    "fold": (
        TADirectionGate("fold").name,
        ADXTrendSuppressionGate.name,
        EfficiencyRatioRegimeGate.name,
        ZScoreExtremityGate.name,
    ),
}
```

Landing Strip Candles - Determines the strictness of Landing Strip detection. Minimum is three candles. Longer Landing Strips are historically more likely to indicate an impending market reversal than shorter ones, assuming the taper remains intact or grows tighter.

Now: the box runs from 2 to 10 candles and starts at 3. The bot reads it in two places. The band check uses it for the Landing Strip beside the band. Inside the band zone, a run of shrinking candle bodies adds to the vote only when it is at least this long.

Code: `src/trading/indicators/bb_proximity.py, in bb_tolerance_reading`; `src/trading/vote_boost.py, in landing_strip_steps`

TA Timeframe - This is the timeframe at which the bot operates and denotes the price chart it will monitor for trade decisions.

Target Balance - This is the intended starting and locked value for the investment position that the Scrumming Bot is controlling.

Now: Target Balance is the starting value and the anchor, and Apply Changes can move both. Only the Surplus of Fold Tranches below the position's venue VWAP grows the live Target above the anchor.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._apply_surplus_growth`

A Fold Tranche's Fire buys with that tranche's own sale dollars. It leaves Surplus in two cases. One is when it fills under its order price by more than the fee. The other is when the tranche holds a chunk's profit that a sale sent back. A Manual Fire buy pays the Fold Tranches whose price it reaches, a marked one among them. It adds to its order the growth that the Surplus of those below the venue VWAP books.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_manual_rebalance`

Max Entry Price - If the new bot does not detect the requisite amount (as dictated by Target Balance) of the Target Asset, this price threshold sets a limit at which it will attempt to perform the initiating Fold.

Now: every fold, hedge buy and entry buy is refused above this price. Sales and a bot row's Fire never read it, and 0 means no ceiling.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_buy`

Min Entry (Should Be Exit) Price - If the new bot detects a requisite amount (as dictated by the Target Balance) of the Target Asset, this price threshold sets a limit at which it will attempt to perform the initiating Scrum.

Now: every fold, hedge buy and entry buy is refused below this price. No sale reads it, and 0 means no floor.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_buy`

Trading Fee % - This allows the trading fee for the target exchange to be set. This fee is added to Minimum Opposing Trade Distance to further ensure buys / sells are properly distant. It also ensures that a given bot is not losing an excessive amount to fee chop in volatile but overly tight market regimes.

Now: the distance adds the larger of two fees: this box, and the highest fee the exchange has charged this bot. A box of 0 reads as 0.6, and the distance never falls under two fees.

Code: `src/trading/otd_math.py, in trading_fee_pct_from_config`

Max Target Growth % - This determines the maximum amount of growth the Target Balance can increase in a given Market Cycle. A cycle is a Fold / Scrum / Fold sequence. Essentially, any Fold preceded by a Scrum will be allowed to Fold an amount of profit back in. If Surplus remains after the Target Delta is re-zero’d, it can be used to increase Target Balance up to this hard limit for that cycle. This growth is the organic compounding mechanic.

Now: a fold grows the Target by no more than its own Surplus, and this figure sets the Cap Room that caps that growth in one cycle. Surplus past the Cap Room grows no Target, at that fold or a later one.

Code: `src/trading/scrumming/sizing.py, in target_growth_applied`

Only the Surplus of Fold Tranches whose Min rebuy $ sits below the position's venue VWAP grows the Target. A bot with no venue VWAP reading grows none, as [Growth below the venue VWAP](05-novel-concepts.md#growth-below-the-venue-vwap) states. A cycle ends at a plain scrum fill, or at the opposite band extreme. Only a fold spends wire credits.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_scrum_fill`

A Fold Tranche that a fold leaves partly filled stays queued. A later sale may sell that chunk at or past its transit price. Then the sale sends the chunk's dollars back to that Fold Tranche, and their profit grows it. [How a partially filled Fold Tranche grows](05-novel-concepts.md#how-a-partially-filled-fold-tranche-grows) gives the rule and the transit price. A later fold or Fire that pays that Fold Tranche counts the profit in its Surplus. This figure caps that Surplus too, the chunk's profit included.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._apply_fold_target_growth`

The cap applies no more than the fold's own Surplus, and no more than the room left in the cycle. The rest adds to the Surplus past the Cap Room, which grows nothing.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._apply_fold_target_growth`; `src/trading/scrumming/sizing.py, in target_growth_applied`

```python
        applied, past_cap = target_growth_applied(surplus_usd, cap_room)
        self._target_balance = float(self._target_balance) + applied
        self._fold_cycle_cap_consumed += applied
```

Scrum Fold Ratio - This precedes Surplus calculation as described under Max Target Growth %. It determines how much of a given trade’s profits will be redistributed to directly contribute to its own organic compounding. Note that this ratio does not interfere with normal Target Delta re-zeroing. It is intended to only serve as a “cushion” to slow runaway compounding when Wire Credits are being received from multiple sources.

Now: no screen offers the Scrum Fold Ratio. A sale's Fold Tranche therefore carries every unit it sold, and every dollar the sale leaves after the wires. A saved bot that holds a figure loads as if it read 100%.

Code: `src/trading/container/config.py, in _sanitize_deprecated_kwargs`

![The Advanced Scrumming and Hedge Rebalance groups.](p20-i0.png)

Next are the “advanced” Scrumming settings, which primarily affect when the bot is allowed to fire a trade. These settings can be thought of as “calibrating the scope”.

Detect Threshold - Intended as the point at which the bot “takes the safety off” and starts looking for a shot. To be re-evaluated.

Now: no bot offers Detect Threshold, and a saved bot that holds a figure loads without it.

Code: `src/trading/container/config.py, in _sanitize_deprecated_kwargs`

Among the retired settings the bot drops when it loads a saved bot are these four.

Code: `src/trading/container/config.py, in _DEPRECATED_KWARGS`

```python
"scrum_detect_pct",
"scrum_fire_pct",
"bb_midline_gate",
"scrum_read_rate_min",
```

Fire Threshold - The final Bollinger Band approach metric. Once satisfied, the bot can fire a trade.

Now: no bot offers Fire Threshold, and BB Tolerance is the one test of being at the band. The ramp reads FIRE while price sits inside the zone on the Target Delta's side. It reads TRACK while the Target Delta is at or past Max Cartridge Size, and SEARCH otherwise.

Code: `src/trading/scrumming/target_ramp.py, in zone_ramp_mode`

BB Midline Gate - This is another, perhaps redundant, layer of Bollinger Band travel protection. It is different in that it is concerned with distance from the midline instead of the entire local width.

Now: no bot offers BB Midline Gate. The midline gate holds a scrum or a fold only while a phantom lock is set, inside the zone and out.

Code: `src/trading/gate_chain.py, in MidlineGate.evaluate`

Read Rate - To be re-evaluated.

Now: Read Rate offers one candle size: the size the bot's voting panel refreshes on outside the band zone. It is 1m for 5m, 5m for 30m, 30m for 1h and 1h for 1d. For another TA Timeframe, it is the longest size below it that the exchange serves. Examples are 5m for 15m, 1h for 2h and 2h for 6h. Outside the zone, the bot runs its full check once per candle of that size, at the candle's start on the UTC clock. Inside the zone, it runs the check at each 5-second block, in every ramp mode.

Code: `src/exchange/timeframes.py, in refresh_timeframe`

An exchange that serves no candles offers no Read Rate in either build. Its bot runs the full check once per candle of its TA Timeframe. Sometimes a saved size is one the exchange does not serve. Then the settings page in both builds names the exchange, the saved size and the size the bot reads. The line stays until a new pick clears it.

Code: `src/exchange/timeframes.py, in read_rate_notice`

The sizes the voting panel refreshes on, for the four TA Timeframes that have a fixed pair:

Code: `src/exchange/timeframes.py, in REFRESH_BELOW`

```python
REFRESH_BELOW: dict[str, str] = {"5m": "1m", "30m": "5m", "1h": "30m", "1d": "1h"}
```

Band Travel - Previously described. To be re-evaluated.

BB Bullseye Check - If current price and Bollinger Band thresholds are equal, the user can opt to perform a double-sized trade.

Now: no bot offers BB Bullseye Check. A saved bot that holds it loads without it, and no trade doubles.

Code: `src/trading/container/config.py, in _sanitize_deprecated_kwargs`

The touch the setting was named for now counts on every bot. For BB Proximity Boost, a close within 0.5% of the band, or a wick within 0.2%, reads as the band edge. Price at or past the live band fires one trade that re-zeroes the Target Delta.

Code: `src/trading/vote_boost.py, in zone_side_boost`

Wire Inflow Stack - To be re-evaluated.

Now: no Wire Inflow Stack row or setting exists. Incoming wire credits land on the open Fold Tranches whose Min rebuy $ sits below the position's venue VWAP. They never land on a Standing Tranche. They wait in the bucket until such a Fold Tranche is open, as [Provenance](05-novel-concepts.md#provenance) states.

Code: `src/trading/scrumming/wire_routing.py, in WireRoutingMixin.apply_wire_income`

Hedge Rebalance Active - Determines if Current Price drifting below Initial Entry Price will have a limited amount of funds that can be used to keep re-zeroing the Target Delta at key bearish thresholds or areas of possible reversal.

Now: while the box is ticked, each buy this bot books below its average entry price takes its dollars off the hedge budget. Each sale it books adds its dollars back, up to the Hedge Balance. Once the budget reads $0.01 or less, no fold or hedge buy of this bot's own goes out. The fold's gate row then reads hedge-budget-spent(fold).

Code: `src/trading/scrumming_bot.py, in ScrummingBot._book_hedge_budget`

The hedge buy reads the same average entry price and buys only below it, from 1% under the Target. It also needs a band position under 0.40 and no bullish vote. New Trading Rule 1 holds it while the candle is green. A hedge buy that the exchange holds open writes HEDGE PLACED. While this bot has any open buy order, the hedge sends none and writes HEDGE HELD.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._tick_hedge_replenish`

With the box clear, the budget is frozen, and only the exchange's free cash limits a fold. Before every buy, the bot takes the free cash the exchange reports. It subtracts the orders sent and not yet answered, and the sales not yet settled. The buy and its fee must fit in what is left.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._buy_exceeds_free_cash`

A bot that owes its first buy waits for the first-buy read. That read clears at or past the live lower band, whatever the vote reads, as [The first buy](05-novel-concepts.md#the-first-buy) states.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._first_buy_read`

Hedge Balance - Sets a limit on the amount of additional liquidity a given bot is allowed to absorb when Current Price drifts below Initial Entry Price.

Now: Hedge Balance caps the hedge budget. Lowering the Hedge Balance also lowers a budget that sits above it.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.set_hedge_balance_live`

A restart restores the budget and the average entry price the bot saved. The restored budget stays at or under the Hedge Balance.

Code: `src/trading/scrumming/state_io.py, in StateSerializerMixin.import_scrumming_state`

Below the average entry price, one fold spends at most the budget that is left.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_fold_target_delta`

Each hedge buy spends up to half of the budget. The dollars leave the budget when the fill books, not when the order goes out.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._tick_hedge_replenish`

The budget never holds back or shrinks a Manual Fire or Fold Tranche Fire press. When that buy books below the average entry price, it still takes its dollars off the budget.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._announce_fill`

The average entry price is the unit-weighted buy price of this bot's lots. The bot works it out again only when a trade books, and saves it with the bot.

Code: `src/trading/scrumming/sizing.py, in average_entry_price`

The Status tab's Avg Entry (exchange) is the exchange's own figure for the whole account. Once the exchange answers during a run, Target growth and Wire Credits read that figure as the venue VWAP. The growth a Manual Fire adds to its order reads it too.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.venue_vwap`

A hedge buy or an entry buy holds its dollars as in flight until its send ends, so a second buy cannot spend them. Each exchange call of a hedge buy goes ahead of the price reads, and a full queue never refuses it.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_buy`

![The Circuit Breakers group.](p21-i0.png)

Now we arrive at some safety controls. Circuit Breakers are designed to fully inhibit trade actions for a given period should an extreme volatility (pump and dump) event occur. Soft Circuit Breakers have a candle-count based timer, whereas Hard Circuit Breakers require the user to clear the bot to continue trading.

Now: a soft breaker that trips on an up candle stops scrums for the cooldown. One that trips on a down candle stops folds. A hard breaker stops every order until you press Reset All Breakers.

Code: `src/trading/scrumming/circuit_breakers.py, in CircuitBreakerMixin._check_circuit_breakers`; `src/trading/scrumming/circuit_breakers.py, in CircuitBreakerMixin.order_hold_reason`; `src/trading/bot_container.py, in BotContainer.guarded_place_order`

Soft CB Threshold - The amount of instantaneous, single-candle price action required for the bot to pause trading for a number of candles denoted by Soft CB Cooldown.

Now: each breaker reads a candle once, when the shared candles first show it. It takes the high-to-low range the candle has reached by then, against its open. A move later in that candle is not read. The soft breaker shuts only that candle's side.

Code: `src/trading/scrumming/circuit_breakers.py, in CircuitBreakerMixin._check_circuit_breakers`

Hard CB Threshold - The amount of instantaneous, single-candle price action required for the bot to be hard stopped. At that point the user must re-authorize trading.

Now: a trip refuses every order until you press Reset All Breakers. The bot reads HELD and sends one alert. An order already at the exchange can still fill, and the bot books it. Fire and Self-Destruct say they were refused, and they keep nothing. Press them again after the reset. A trip that lands while one of them waits refuses it, even when the reset comes first. A detonation, an expiry close and a first entry decide again on the first tick after the reset.

Code: `src/trading/bot_container.py, in BotContainer.order_refusal`

Soft CB Cooldown - This is the number of candles that must close before the Soft Circuit Breaker opens again.

Now: the count falls by one each time the shared candles show a new newest candle, which means the one before it has closed. The side opens again at zero. No count falls while the hard breaker holds.

Code: `src/trading/scrumming/circuit_breakers.py, in CircuitBreakerMixin._read_breaker_candle`

Max Cartridge Size - This is the maximum amount of deviation allowed for the Target Delta. At this threshold, the bot is actively and aggressively looking for a trade opportunity.

Now: at this share of the Target Balance, Cartridge Boost is full and the ramp reads TRACK. The gate chain still decides every trade, and no order goes out on a cartridge path.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._note_cartridge_reach`

The bot reads at its Read Rate outside the band zone, and every 5 seconds inside it. That holds at this share as at any other.

Code: `src/exchange/fleet_clock.py, in block_runs_full`

Smart Cartridge - This allows the Max Cartridge Size to organically resize in response to current price range as defined by the current-candle Bollinger Band reading.

Smart Ceiling - To be re-evaluated.

Now: Smart Ceiling caps the Smart Cartridge figure, and it sells nothing.

Code: `src/trading/container/config.py, in smart_cartridge_ceiling_pct`

![The Risk Controls and Strategy Gate Flags groups.](p22-i0.png)

After Circuit Breakers, which help defend against extreme volatility, we come to Risk Controls. These controls are designed to cap the amount of profit or growth a given bot can earn before performing a full position exit.

Now: Risk Controls cap accumulation. Folds taper toward the ceiling and stop at it. A detonation sells what sits above the anchor, and the bot keeps trading.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_detonation`

Enable Position Ceiling - Enables a growth cap for a given position.

Ceiling Multiple - This setting caps the maximum amount of growth of a position at a multiple of the Target Balance (anchor). Once reached (and under higher timeframe bullish conditions with Detonation enabled), it will allow the entire position to be sold. The corresponding bot will pause all further operations. Without Detonation enabled, this becomes a user notification.

Now: folds taper from half the ceiling and stop at the ceiling, and the log records it. A detonation ignores the ceiling, and the bot runs on.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._check_detonation_trigger`

Enable Detonation - Enables an entire remaining position to be sold after the Ceiling Multiple growth threshold is crossed.

Now: a detonation sells only the units above the anchor, less the units in this bot's open sales. It fires on a new bullish turn of the higher timeframe, whether or not any ceiling is set or crossed, as [Detonation](05-novel-concepts.md#detonation) states. Sometimes those open sales leave no units, or fewer than the exchange's minimum order. Then nothing is sold, and the DETONATION HELD line names the open sale with the highest price.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_detonation`

Detonation TF - Selects the timeframe for the chart that is being evaluated for bullish conditions that will allow the detonation to occur.

Min Confidence - This is the minimum technical analysis confidence index (via the Indicator Voting Panel) that will allow the detonation to occur.

Now: a detonation also needs three agreeing indicators. A vote that only two indicators could reach waits, at any bar.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._check_detonation_trigger`

Next, we use the Strategy Gate Flags. These flags allow top-level trade restrictions to be enabled or disabled, thus relaxing or restricting the conditions under which a trade action can occur. The settings, in this case, are self-descriptive.

Now: in the wizard and on a running Scrumming bot, this group also holds three more controls. A Hunger tick box and a Hunger Pace box ease the scrum and fold vote floor over idle candles. An Accumulation Shadow tick box sends a bearish fold's extra units to a Shadow Tranche.

Code: `src/gui/main_tabs/bot_wizard_surface.py, in DETAILS_OPTIONS`; `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._add_hunger_rows`

![The Profit Routing group.](p22-i1.png)

Moving on to the final section, we have Profit Routing, which was intended to allow profits to be routed differently during initial setup. This group will be re-evaluated and potentially removed.

Now: the wizard has no Profit Routing group. You route profit with Smart Wires on the Swarm tab, by dragging between bot tiles or through Quick Routing.

Code: `src/gui/bot_wizard.py, in TradingParamsPage.set_mode`

Route - Destination for profits.

Now: no Route row exists. Each Smart Wire names its target bot and the percent of profit it carries.

Code: `src/trading/smart_wire.py, in SmartWireManager.register_wire`

Target bot ID - Field for manually entering a bot ID, which was intended to create a Smart Wire under the Bot Swarm tab.

Now: no Target bot ID row exists. Dragging from one bot tile to another opens the box that sets the wire's percent.

Code: `src/gui/bot_visualizer.py, in BotVisualizationTab._show_wire_config`

![The Phantom Bots page.](p23-i0.png)

Lastly, we have the selection for the Phantom (Balance) Bots. These bots are intended to provide trade action overrides from higher timeframe charts and indicator sets. These overrides, in turn, may result in an improved trade or prevent a premature one.

Now: a phantom watches one higher timeframe and only reads it. It feeds the Composite Net and the defer gates, so it can refuse a trade but never places one.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.tick`

### Extractor Bot (Partially Built; Untested)

The second type of bot offered within Acervator is the Extractor. These operate quite differently from Scrumming Bots and actually operate as Siblings of them. In fact, an Extractor Bot cannot even be called unless a corresponding Base Currency Scrumming Bot (e.g. BTC:US dollars or ETH:US dollars) is already active. This requirement is due to the core operating principle of the Extractor bot to acquire more of these base currencies by performing trades against available alternate currency pairings. It does this by using and blocking off a portion of the Parent’s position within an Extractor Tranche that represents an active position taken against one of the available alternate pairs. The Extractor Tranche remains open until its opposing accumulating (or Short Position if preferred by the user) or profit-taking trade is filled. Extractor Tranches can be of any size but should generally be a relatively small fraction of the Parent’s total position. A small fraction will allow the Extractor to take multiple positions if available and allowed by the specific user.

Now: the bot is created only when exactly one Scrumming Bot on that exchange holds the base currency. The Extractor then claims its chunk and buys fixed Artillery rounds. It never shorts.

Code: `src/gui/main_window.py, in MainWindow._extractor_parent_refusal`

![The Trading Mode page with the Extractor selected.](p24-i0.png)

![The Extractor Pool page.](p24-i1.png)

![The Extractor group of the parameter page, first nine rows.](p25-i0.png)

Chunk size (US dollars) - This determines the maximum amount of the parent’s pool that the Extractor can use.

Artillery size (US dollars) - This determines the individual size of Extractor Tranches.

Watch list top-N - This determines the number of Alternate Currency pairs the bot will scan for potential extraction.

The ranking passes over each pair whose coin a running Scrumming bot holds on the same exchange, and the entry scan passes over it too. One log line names each pair passed over and the bot that runs its coin. A pair that holds an open position stays on the list until the position closes.

Code: `src/trading/extractor_bot.py, in ExtractorBot._refresh_watch_list`; `src/trading/extractor_bot.py, in ExtractorBot._pair_passed`; `src/trading/coin_holder.py, in pair_holder`

Watch list refresh - This determines the rate at which the Extractor will scan its watched markets. This rate is the equivalent of a Timeframe for the Extractor but covers multiple pairs.

Now: this row sets how many candles pass before the bot ranks its list again. The bot reads the listed pairs about every five seconds.

Code: `src/trading/extractor_bot.py, in ExtractorBot._refresh_interval_seconds`

Pool Reserve - To be re-evaluated.

Now: no Pool Reserve row exists. A round fires while the free chunk still holds a round's size. Each exit refills the chunk with the round's cost, and its profit raises the parent's Target Balance, as [Extractor Tranches](05-novel-concepts.md#extractor-tranches) states.

Code: `src/trading/extractor_bot.py, in ExtractorBot._has_chunk_capacity`

Exit % - To be re-evaluated.

Max compounding tier - Allows the Extractor to attempt a number of compounding Swing Trades with a given Extractor Tranche with subsequent re-entries based upon the Parent Scrumming Bot’s Minimum Opposing Trade Distance + Trade Fee + Bollinger Band extension settings.

Now: no Max compounding tier row exists. Each exit returns the round's cost to the pool and hands its profit to the parent, and the pair enters again only on a later bearish signal.

Code: `src/trading/extractor_bot.py, in ExtractorBot._book_exit`

Max cost-basis multiple - To be re-evaluated.

Now: no Max cost-basis multiple row exists. The bot holds one position per pair, and it adds no round while that pair stays open.

Code: `src/trading/extractor_bot.py, in ExtractorBot.tick`

Direction - To be re-evaluated.

Now: no Direction row exists. The Extractor buys an alternate pair on a bearish signal. It sells on a bullish signal, but only when the sale nets more base currency after fees.

Code: `src/trading/extractor_bot.py, in ExtractorBot._evaluate_open_position`

![The Extractor group, remaining five rows.](p26-i0.png)

Standing alt units (inverted) - To be re-evaluated.

Now: no Standing alt units row exists. Every position starts from a bought round, and the bot keeps no alternate units outside a position.

Code: `src/trading/extractor_bot.py, in ExtractorBot._book_artillery`

Correction skip candles - To be re-evaluated.

Now: no Correction skip candles row exists. The bot adds no correction buys to an open position, and it only waits for the exit.

Code: `src/trading/extractor_bot.py, in ExtractorBot._evaluate_open_position`

Drawdown threshold - To be re-evaluated.

Now: no Drawdown threshold row exists. A position reads drawdown whenever its dollar value sits below its entry value, by any amount.

Code: `src/trading/extractor_bot.py, in ExtractorBot._is_in_drawdown`

Trend Strength Threshold - To be re-evaluated.

Now: no Trend Strength Threshold row exists. The Extractor reads only the bullish or bearish consensus, and it ignores trend strength.

Code: `src/trading/extractor_bot.py, in ExtractorBot._entry_signal_matched`

### Additional Main Window > Trading Tab Features

#### Trade Logic and Gate Activity

This spool displays the trading logic and gate activity.

![The Trading Gate Activity pane.](p26-i1.png)

Now: the pane's title reads Trading Gate Activity on the Live, Sim and Paper tabs, in both builds. An empty pane reads Trading Gate Activity... instead.

Code: `src/gui/main_tabs/trading_tab_surface.py, in ACTIVITY_LABEL_TEXT`; `src/gui/main_tabs/status_log_surface.py, in PLACEHOLDER_TEXT`

In the React build, each tab's page keeps every line sent to it while the page loads.

Code: `src/gui/main_tabs/status_log_surface.py, in waiting_models`

#### API Interaction Log

This spool displays API handshake information and data transfer speeds for these messages.

Now: this spool lists each call to the exchange with its reason, its endpoint and its result. Each line also holds the exchange's answer time in milliseconds, any wait for a worker, and a note on data use. Every line wraps inside the pane on the Live, Paper and Sim tabs, in both builds, and no line runs past the pane's right edge.

Code: `src/gui/main_tabs/main_window_surface.py, in api_event_block`; `src/gui/main_tabs/trading_tab_surface.py, in API_LOG_VIEW`

![The API Interaction Log pane.](p26-i2.png)

### Add Crypto Exchange Button (to be changed - Add Exchange)

Now: the button reads +Exchange on each exchange's row, where [One sub-tab per exchange](#one-sub-tab-per-exchange) places it. The Get Started card's button reads + Add, then the active class name, then Exchange or Broker. The Exchange menu item reads Add Exchange.

Code: `src/gui/main_tabs/exchange_tab_surface.py, in ADD_EXCHANGE_LABEL`; `src/gui/main_tabs/asset_class_surface.py, in add_exchange_label`

While the initial setup of Acervator requires at least one valid exchange API, additional exchanges can be added and have their own bot swarms. The current upper operational limit of Acervator is unknown. Multi-exchange testing has yet to be attempted as of 8/25/26 with API compatibility work pending. This button also currently opens the Settings Panel but on the incorrect ‘User’ Tab when it should be ‘Exchanges’.

Now: the button and the Exchange menu open Settings on the Exchanges page, as [How the window opens](08-tabs/settings.md#how-the-window-opens) lists. A first launch opens with no exchange.

Code: `src/gui/main_window.py, in MainWindow._run_settings_window`

![The Add Crypto Exchange button.](p27-i0.png)

## How to use the Trading tab

The Trading tab is the tab you trade from. Its label in the tab row reads Live. This part lists the tab's controls and figures, for lookup. Each table row names its code in its last column, and each paragraph names its code on the line under it.

Code: `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._build_trading_tab`; `src/gui/main_tabs/main_window_surface.py, in LIVE_TAB`

### Two builds of this tab

The tab comes in two builds, Qt and React. [Converting the Interface to React](08-tabs.md#converting-the-interface-to-react) says which build the app draws.

Code: `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._react_trading_page`

A press does the same thing in both builds. The React page hands each press to the tab, and the tab runs the same handler that the Qt button runs.

Code: `src/gui/react_trading_tab.py, in TradingTabReact.run_press`

### The menu row and the status bar

| Control | What it does | Code |
| --- | --- | --- |
| File > Settings | Opens Settings on its User page, as [How the window opens](08-tabs/settings.md#how-the-window-opens) lists. | `src/gui/main_window.py, in MainWindow._open_settings` |
| File > Reset All Settings | Asks Yes or No. Yes clears every setting and every stored exchange with its keys. The question names each stored exchange that holds open orders, with how many and which bots hold them. It warns that those orders stay at the exchange and that nothing will read their fills. The system log gets one line for each stored exchange: VENUE REMOVED after Yes, VENUE KEPT after No. | `src/gui/main_window.py, in MainWindow._reset_settings`; `src/gui/main_tabs/settings_dialog_surface.py, in reset_resting_words` |
| File > Exit | Closes the window. | `src/gui/main_window.py, in MainWindow._setup_menu` |
| Exchange > Add Exchange | Opens Settings on the Exchanges page, as [How the window opens](08-tabs/settings.md#how-the-window-opens) lists. For a class with no exchange, it writes that class's note in the log instead. | `src/gui/main_window.py, in MainWindow._add_exchange` |
| Theme | Repaints the window in one of five themes and remembers the choice. A press on the theme the window already wears only remembers it. It reads the stored theme and accent colour. | `src/gui/main_window.py, in MainWindow._switch_theme`; `src/gui/theme_engine.py, in ThemeManager.apply_to_windows` |
| Help > About | Shows the version and a list of features. | `src/gui/main_tabs/main_window_surface.py, in about_text` |
| API load pill | Names the exchange with the most load. It shows that exchange's calls per minute, its busy share, its slowest answer and any refused calls. It counts each call the exchange's worker ran in the last 60 seconds, a call still running among them. The busy share is the part of that time the worker spent on calls. An exchange with no worker is read from the API log. When the shared reads come less often than every 5 seconds, the pill adds "waits" and the seconds between two shared reads. | `src/exchange/api_load_monitor.py, in APILoadMonitor.sample`; `src/gui/main_tabs/main_window_surface.py, in api_pill` |
| AI state label | Shows AI: OFF, READY or NO PACKAGE, then AUTH or UNAUTH once feedback arrives. It reads the AI monitor settings and the AI feedback events. | `src/gui/main_window.py, in MainWindow._on_ai_feedback` |

The pill's colour follows the one colour scale that every bar on the screen uses. The load it colours is the larger of two shares: the calls per minute against the exchange's limit, and the busy share. With no load, the pill is white. As the load rises toward 75%, the colour moves through blue, green, yellow and orange. It turns full red at nine tenths of that 75% line and stays red above it. The mouse-over names the 75% line. New phantom sets are refused when the calls per minute would pass 75% of the exchange's limit.

Code: `src/gui/main_tabs/main_window_surface.py, in api_load_colour`; `src/gui/bar_gradient.py, in API_FIGURE`; `src/exchange/api_load_monitor.py, in APILoadMonitor.should_allow_new_phantom_set`

### The calls behind the API load pill

Each call the pill counts feeds one figure or one decision. A call runs only when something it feeds can have changed. The table names each kind of call, what it feeds and when it runs.

Code: `src/exchange/api_logger.py, in asked_because`

| Call | What it feeds | When it runs | Code |
| --- | --- | --- | --- |
| The shared price read | Each bot's stored price, Current Position Value, Target Delta and place against the bands | Every 5 seconds on the UTC clock, when the fleet clock's 5-second block begins. While a read runs long, the next read waits for a later block. | `src/trading/bot_container.py, in BotManager._refresh_exchange` |
| The shared account read | Each bot's stored balance, the holdings check and the cash check before a buy | Inside the price read, and only for a cause: a balance with no answer yet, an order of ours that ended a balance, or the block that starts the fastest TA-IVP rate on the exchange | `src/exchange/data_pool.py, in MarketDataPool.account_due_at` |
| A bot's check | Its decisions on the shared price and on the bands it holds | Every 5 seconds, once its exchange's block lands. It asks the exchange only for a price that the shared read left out, and for a balance that an order of ours ended. | `src/trading/bot_container.py, in BotContainer._run_with_guard`; `src/exchange/data_pool.py, in MarketDataPool.get_or_fetch_balance` |
| A bot's full check | The TA-IVP vote and the gates. It asks the exchange only through the other rows. | At its first check and at a Manual Fire. Every 5 seconds while price is in the band zone. For 60 seconds after its candle reads come back from an error. Outside the zone, once per candle of its Read Rate. | `src/trading/scrumming_bot.py, in ScrummingBot._block_check_runs_full`; `src/exchange/fleet_clock.py, in block_runs_full` |
| The open orders, the balance and the order book before a buy | The refusal of a buy that an open order holds, the position check and the spread check | Once for each buy attempt that passes its budget, the Position Ceiling and the free cash | `src/trading/scrumming/execution.py, in ExecutionEngineMixin._buy_exceeds_free_cash` |
| The open orders and the order book before a sale | The refusal of a sale that an open order holds, and the spread check | Once for each sale attempt | `src/trading/scrumming/execution.py, in ExecutionEngineMixin._book_spread_pct` |
| An order and its settled reads | The order, then its filled amount and average price | Once for each order, and up to 3 settled reads | `src/trading/bot_container.py, in SETTLE_REREADS` |
| An order read by its own id | An order whose send brought no order back | When the exchange refuses an order's id as already used, and at a holdings audit that finds units moved while an order we sent has no answer | `src/trading/bot_container.py, in BotContainer.guarded_place_order`; `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._settle_lost_order`; `src/exchange/ccxt_connector.py, in CCXTConnector.get_order_by_client_id`; `src/stocks/alpaca_connector.py, in AlpacaConnector.get_order_by_client_id` |
| Held orders and Stack Tranche orders | The booking of their fills | At each full check while an order of ours held unfilled units at the last answer | `src/trading/bot_container.py, in BotContainer._read_resting_orders` |
| A cancel | The end of an open order of ours | At a full check. It cancels an open order whose price left the zone it stood in. It also cancels a sale whose fill would take the holdings below the Target, and an open order a Stack Tranche holds. A full-check cancel waits while price stands in that order's zone. A Manual Fire that asks for it also cancels the open order holding the press, then reads that order. [An order's path](#an-orders-path) gives the rule. | `src/trading/scrumming_bot.py, in ScrummingBot._cancel_at_venue`; `src/trading/scrumming_bot.py, in ScrummingBot._sales_to_cancel`; `src/trading/bot_container.py, in BotContainer.cancel_resting_press` |
| A bot's candles | The TA vote and the band of each bot | At the first read of the market after the exchange opens a new candle of the bot's timeframe | `src/exchange/data_pool.py, in CacheEntry.can_serve` |
| The chart's candles | The candles of the market the Charts tab shows | Through the same candle store the bots read, which asks the exchange once after each candle closes. With no connection to that exchange, it asks nothing. | `src/gui/widgets/trade_charts_tab.py, in TradeChartsTab.fetch_chart_data`; `src/exchange/chart_data.py, in ChartDataFetcher.fetch` |
| The rate strip | The two rates of the strip, the Target cells counted in coins, and the header's two coin totals | When the rates it holds are more than 120 seconds old, through the shared price store | `src/exchange/currency_rate_monitor.py, in CurrencyRateMonitor.refresh_from_connectors`; `src/exchange/currency_rate_monitor.py, in DEFAULT_REFRESH_SECONDS` |
| A bot's fill windows | The trade count and the sold and bought dollars since 1 April 2026 | Every hour, when the hourly walk is due | `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.ytd_walk_due` |
| A bot's open orders | The counts of open buy and sell orders. This read and every other read of the open orders by the same bot set them from the exchange's list. | At the start, then at the first full check 300 seconds or more after the last one | `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.EXCHANGE_HEALTH_REFRESH_COOLDOWN_SEC`; `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.refresh_exchange_position_health` |
| The spot positions | The rates of the local total's currencies, each bot's Unrealised P/L and the exchange's cost basis | Once a minute at most. On Coinbase, one request for each portfolio once the first read has listed them. On a broker, one request to its positions route. | `src/trading/pnl_periods.py, in PnlReader._answer`; `src/stocks/broker_exchange.py, in BrokerExchange.get_spot_positions` |
| The total value | The header's six P/L figures, through each exchange's saved record | Once a minute for each active exchange | `src/trading/pnl_periods.py, in PnlReader._save_total` |
| The pairs scout | The two Target columns and the Target rows of the Detail window | While a screen reads the pairs: after a rest of 10 seconds, or of twice the time its answers took, whichever is longer. After a failed read, it rests at least 20 seconds. | `src/exchange/market_pairs_scout.py, in MarketPairsScout._read` |
| The Market Inspector | The 24-hour volumes, and a scan | Every 15 minutes, and a scan on a press | `src/exchange/market_inspector_fetcher.py, in DEFAULT_MIN_REFRESH_S` |
| The market list | Each market's trading rules | Once for each connect: Start, Restart, or a key check in Settings | `src/exchange/ccxt_connector.py, in CCXTConnector.sync_connect` |
| The market record | The market lists of +Bot, and the rules the Simulator and the Paper Trader size orders by | At start-up, after the fleet starts, every 24 hours for an exchange whose part is that old, and when an exchange is added. With the exchange's connection open, each call waits behind every queued order, then rests twice its answer time. Without one, each call runs at once. | `src/exchange/market_record.py, in VenueRead._step` |
| The trade history scan | The History tab and the stored fills | Once for each market at a connect, and for a market a bot names after the connect. Each request writes one API log line. | `src/exchange/ccxt_connector.py, in CCXTConnector._scan_trade_history` |
| A call asked again | What the first attempt fed | After a refusal that a later attempt can clear: up to 3 attempts for a read, 1 and 2 seconds apart | `src/exchange/ccxt_connector.py, in answer_can_change` |

A read is asked again only after a temporary refusal, or a call the exchange did not answer in time. The exchange library decides which refusals are temporary. An exchange error, such as a rejected key or a bad request, ends the read at once. The market list read at a connect follows the same rule.

Code: `src/exchange/ccxt_connector.py, in answer_can_change`

```python
if isinstance(exc, TurnMissed):
    return False
return isinstance(
    exc, _ccxt_error_types(("OperationFailed", "NetworkError")) + (TimeoutError,)
)
```

A buy first passes the checks on figures the bot already holds: its budget, the Position Ceiling and the free cash. Only then does it read the open orders, the balance and the order book. A buy short of free cash asks the exchange nothing at its next checks. Its log line says that it waits for the exchange's free cash to move. The bot writes that line once for each free-cash figure, and again at each press. The first check after the figure moves tries the buy again.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._buy_exceeds_free_cash`

The open-order read before a sale or a buy refuses the trade in two cases. In one, the exchange lists an open order on that side that this bot did not send. In the other, the list cannot be read. The bot's own open orders on that side count in the trade's size instead. The P0b STACKED line names the order that refuses the trade. That is the open sale with the highest price, or the open buy with the lowest price. A Fold Tranche's Fire is refused while any buy is open at the exchange, the bot's own included. Before a buy, the free-cash check runs first, then the open-order check.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._open_order_refusal`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_buy`

```python
if await self._buy_exceeds_free_cash(_cost_usd, price, _watch):
    return None
if self.held_by_age(_watch, "BUY") or await self._open_order_refusal(
    SIDE_BUY, price, _watch, own_orders_hold=_own_tranche
):
    return None
```

An order that the exchange accepts and leaves open joins the open-order count of its side. It joins on every bot on that exchange and market, as soon as the answer arrives. It leaves the count when a fill or a read finds it closed. It also leaves when the exchange takes the bot's cancel of that order, a sale or a buy. Each read of the exchange's open orders by a bot sets that bot's counts from the exchange's list. No extra read is made for the counts.

Code: `src/trading/bot_container.py, in BotContainer._note_open_order`; `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._take_listing`; `src/trading/scrumming_bot.py, in ScrummingBot._cancel_at_venue`

Open-order reads that wait at the same moment on one exchange share one call to it. Reads for one market share that market's call, on every exchange. Reads for different markets share one call that names no market, on each exchange whose own documentation says that call answers every market. Those exchanges are Coinbase, Kraken, OKX, OKX US, Gate, Bitfinex, Gemini, Poloniex and Crypto.com. Each read takes its own market's orders from the answer. On Coinbase, OKX and OKX US, that call reads up to 10 pages of 100 orders. A read takes a call of its own where the answer may hold fewer orders than the exchange has. That happens on Coinbase, OKX and OKX US when the answer fills its 10 pages or holds 100 orders of the read's market. It happens on Gate when the answer holds 100 orders of the read's market, and on Poloniex when it holds 500 orders. A read joins only a call that has not yet gone to the exchange, so each answer comes after the read asked. A read that finds no call it can join sends its own.

Code: `src/exchange/ccxt_connector.py, in EVERY_MARKET_OPEN_ORDERS`; `src/exchange/base.py, in SharedCall.ask`

```python
joined = self._joinable(key, order_line)
if joined is None:
    return await self._send(key, order_line, start)
```

The shared account read's third cause is the block that starts the fastest TA-IVP rate of any bot on that exchange. That read picks up changes made on the exchange's own site. A balance answer stays good until an order of ours ends it. A fill ends its balance, and the bot then reads that balance on its own. The read names its cause in this order:

Code: `src/exchange/data_pool.py, in MarketDataPool.account_due_at`

```python
if self._balance_unread(exchange_id):
    return "a balance this venue holds has no answer yet"
if self._venue_ended(exchange_id) > reads.account_ended:
    return "an order of ours ended a balance since the last account read"
if opens_interval(block_s, self.fastest_refresh_s(exchange_id)):
```

A bot's fill walk runs once an hour. Each fill the platform books moves the Trades count, the sold and bought dollars, realised P/L, fees and average entry at once. So the walk reads the exchange only for what the platform did not book. A fill made outside the platform moves the stored balance at the next account read, and these figures within the hour. A walk the exchange refuses runs again at the next position read.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.refresh_exchange_position_health`

Some exchanges document one fills call that answers every market: Coinbase, Kraken, Bitfinex and Alpaca. On those, the fill windows of every running bot on the exchange are read together, once an hour. One call reads each 30-day window for all their markets, and each bot counts its own market's fills from that answer. On Coinbase and Kraken, which take an end time, a window whose answer is full is read again in two halves. Each market reads its own window in two cases. One is where the halves would cost as many calls as the window has markets. The other is where one market fills a whole answer: 500 fills on Coinbase and Bitfinex, and 50 on Kraken. On Alpaca, an answer of 500 fills sends every market to its own call. Each bot's fill history keeps its own call. One call of the joint walk reads one window for all the markets:

Code: `src/trading/scrumming/reconciliation.py, in walk_ytd_together`; `src/exchange/ccxt_connector.py, in CCXTConnector.get_fills`; `src/stocks/broker_exchange.py, in BrokerExchange.get_fills`

```python
answered = await exchange.get_fills(
    markets,
    cursor,
    walk.YTD_TRADE_PAGE_LIMIT,
    {"paginate": True, "until": end_ms},
)
```

After the first walk of a run, each hourly walk asks only for fills from 7 days back to now. Those 7 days are the settle lag. Older windows cannot change on the exchange, so they replay from the fills this run already holds. A walk that starts inside a 30-day window splits that window at the settle lag. A fill that the exchange adds more than 7 days late is counted at the next start of the program.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._ytd_resume_point`

On eleven exchanges, the exchange library's fills read misses fills. There, a request that names only its end time gets a fixed span before that time. Or one request returns a capped page with nothing behind it. On those exchanges, the walk reads each window in spans that name both their start and their end. Each span is no wider than the exchange allows, and each asks for the exchange's documented page size. A span whose answer fills a whole page is read again as two spans. One is the span before the oldest fill of that answer, and the other is the span after its newest fill. Each bot's fill history there makes one such read from where its last whole read ended. The code below holds the eleven exchanges and their limits:

Code: `src/exchange/ccxt_connector.py, in WINDOWED_FILLS`

```python
WINDOWED_FILLS: dict[str, FillsWindow] = {
    "bitfinex": FillsWindow(widest_h=None, rows=1000, end_param="end"),
    "bybit": FillsWindow(widest_h=7 * 24, rows=100),
    "cryptocom": FillsWindow(widest_h=24, rows=100),
    "gateio": FillsWindow(widest_h=30 * 24, rows=1000),
    "huobi": FillsWindow(widest_h=48, rows=500, reach_h=120 * 24),
    "kraken": FillsWindow(widest_h=None, rows=50),
    "kucoin": FillsWindow(widest_h=7 * 24, rows=None),
    "mexc": FillsWindow(widest_h=None, rows=100, reach_h=30 * 24),
    "okx": FillsWindow(widest_h=None, rows=100, reach_h=90 * 24),
    "okxus": FillsWindow(widest_h=None, rows=100, reach_h=90 * 24),
    "poloniex": FillsWindow(widest_h=180 * 24, rows=1000),
}
```

A bot's candles run on one clock for each exchange: the moments the exchange opens a new candle. The first read of a market after a candle opens asks the exchange once for that market's candles. Every later read in that candle takes them from the store. On Robinhood, that first read takes the minute record of Robinhood's own prices instead, so no request goes to the exchange. [Robinhood's candles](#robinhoods-candles) describes that record. So every bot on one exchange refreshes after the same open, and each market asks once in each candle. Every vote after a candle closes reads the finished candle. The clock takes its opens from the newest candle the exchange sent. So an exchange that opens its daily candle at 16:00 UTC refreshes at 16:00 UTC.

Code: `src/exchange/data_pool.py, in CacheEntry.candle_open_s`

A read whose stored candles are older than one candle of the bot's timeframe asks the exchange before it votes. For 5-minute candles, that age is 300 seconds. So no vote reads candles older than one candle. After a refused candle read, that market waits 30 seconds before it asks again, and each further refusal doubles the wait, up to 300 seconds. While the exchange refuses every market, one test read goes out every 30 seconds, and its first answer ends every wait on that exchange. The store serves its candles only while they pass this check:

Code: `src/exchange/data_pool.py, in CacheEntry.can_serve`; `src/exchange/data_pool.py, in MarketDataPool._candle_wait`

```python
if self.is_stale or self.is_old(time.time()):
    return False
```

### The header strip

The window redraws the strip when each exchange's 5-second fleet block lands and every bot's check of that block is done, 4 seconds at most. So every figure moves at the same moment, with two exceptions. TRADING TIMER moves each second on its own timer, and CYCLE TIME also redraws when the selected bot changes. While no block has landed in the last 10 seconds, as with no live bot running, a 2-second timer redraws the strip:

Code: `src/gui/main_window.py, in MainWindow._on_fleet_refreshed`; `src/gui/main_window.py, in MainWindow._refresh_unfed_dashboard`; `src/gui/main_window.py, in MainWindow._write_header_strip`

```python
if time.monotonic() - self._fleet_refreshed_s > FLEET_REFRESH_LAPSE_S:
    self._refresh_dashboard()
```

[Portfolio Information Panels](08-tabs/portfolio-panels.md) describes the strip's halves, columns, segments and privacy dots, and the fleet each tab reads.

Code: `src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_header_strip`

| Cell | What it shows | Code |
| --- | --- | --- |
| SPENDABLE | The cash each exchange reports in US dollars and a dollar stablecoin, available plus held, added across exchanges. The mouse-over gives each exchange's figure, to check against that exchange's own screen. An exchange not read yet adds nothing, and its line in the mouse-over says no balance read yet. A dash shows until an exchange answers, and while cash and positions both read zero. | `src/trading/container/aggregation.py, in exchange_cash`; `src/gui/main_tabs/header_strip_surface.py, in exchange_cash_lines` |
| LOCKED | The dollar value of every position, added up. Each bot's value is its holdings times the price times the quote currency's dollar rate. Where the holdings or the price is not above zero, the bot's stored position value stands instead. A dash shows until cash or positions read above zero. | `src/trading/container/aggregation.py, in FleetAggregationMixin._bot_position_usd` |
| MATURE | The part of each position's value above three times its cost, added up. A bot counts once its exchange has answered. | `src/trading/container/aggregation.py, in FleetAggregationMixin._add_bot_stats`; `src/trading/smart_wire.py, in mature_profit_usd` |
| AMMO TOTAL | BUYERS plus SELLERS as drawn, in whole dollars. It is green when more bots sit above their Target than below, red when more sit below, and plain text when the two counts are equal. It shows a dash in the caption colour while the fleet gives no reading. The three AMMO figures count only the bots of the active Market Sector, read from the same rows the bot list draws. | `src/gui/main_tabs/header_strip_surface.py, in ammo_column`; `src/gui/main_tabs/header_strip_surface.py, in sector_ammo` |
| BUYERS | The dollars that the bots below their Target are short, added together, in whole dollars, in red. A dash while no bot sits below its Target. | `src/gui/main_tabs/header_strip_surface.py, in ammo_sides` |
| SELLERS | The dollars that the bots above their Target hold over it, added together, in whole dollars, in green. A dash while no bot sits above its Target. | `src/gui/main_tabs/header_strip_surface.py, in ammo_sides` |
| QUINT | The place of the Quint balance. It is drawn inactive, with no dot, and reads no balance until the Quint chain and its token are live. Its caption and its dash draw in the design system's disabled colour. | `src/gui/main_tabs/header_strip_surface.py, in KPI_COLUMNS` |
| FOLD TRANCHES | Every bot's Fold Tranche Budget, added: each Fold Tranche's dollars as its Fold Tranches row lists them, wire credits fed into it included, at the bot's dollar rate. It draws red while it is over the cash SPENDABLE reads, to the cent, and its mouse-over then says so. While a Fold Tranche's dollars cannot be read, it adds every other Fold Tranche and draws no red. Its mouse-over then counts the ones left out and names up to two of them. At each read of that cash, the oldest Fold Tranches are removed until the Fold Tranches of the bots with no open buy order fit it. [The Fold Tranche Budget within Spendable](05-novel-concepts.md#the-fold-tranche-budget-within-spendable) states the rule. | `src/trading/tranche_budget.py, in fleet_tranche_budget`; `src/gui/main_tabs/header_strip_surface.py, in tranche_check`; `src/trading/container/aggregation.py, in FleetAggregationMixin.fit_fold_budget` |
| STACK TRANCHES | Every bot's Stack Tranche Budget, added: each Stack Tranche's dollars as its Stack Tranches row lists them, at the bot's dollar rate. While a Stack Tranche's dollars cannot be read, it adds every other Stack Tranche. Its mouse-over then counts the ones left out and names up to two of them. | `src/trading/tranche_budget.py, in stack_tranche_usd`; `src/trading/tranche_budget.py, in unread_note` |
| TOTAL TRANCHE BUDGET | FOLD TRANCHES plus STACK TRANCHES as shown, to the cent, under one dot with them. It is never drawn red. Its mouse-over counts every tranche the two leave out and names up to two of them. The stored Wire Credits count in none of the three. | `src/trading/tranche_budget.py, in TrancheBudget` |
| TOTAL A15, TOTAL A14 | SPENDABLE plus LOCKED, counted in that coin: divided by the same rate that the bot list's Target column for that coin divides by. On Live, the rate is the rate strip's, and a rate that the stopped feed last read draws (held) after the figure. | `src/gui/main_tabs/header_strip_surface.py, in coin_total_cell`; `src/exchange/currency_rate_monitor.py, in live_coin_rates` |
| TOTAL and a currency's code | SPENDABLE plus LOCKED in one fiat currency, to two decimal places. Each press steps to the next currency that the portfolio scans find. [Portfolio Information Panels](08-tabs/portfolio-panels.md#the-totals) gives the order and the rates. | `src/gui/main_tabs/header_strip_surface.py, in local_total_cell`; `src/gui/main_tabs/header_strip_surface.py, in local_cycle` |
| P/L 1 HOUR, P/L 1 DAY, P/L 1 WEEK, P/L 1 MONTH, P/L 1 YEAR | How much the total value each exchange reports changed over the last hour, 24 hours, 7 days, 30 days and 365 days, added across exchanges. The figure is signed and drawn in the panel's plain text colour. No trade is read, and a deposit counts as a rise. The mouse-over names the time of the saved value the change starts from, on this computer's clock. A dash shows until each exchange's saved record covers the window's start. The mouse-over then says when the window fills, or that no value was saved near the window's start. An exchange that reports no total value adds nothing. The mouse-over names it, or counts such exchanges while the figure is hidden or the names would run too long. | `src/trading/pnl_periods.py, in window_sum`; `src/gui/main_tabs/header_strip_surface.py, in pnl_note_text`; `src/gui/main_tabs/header_strip_surface.py, in pnl_waits_text` |
| P/L YTD | The same change from midnight on 1 January of the current year, on this computer's clock. A dash shows until each exchange's saved record covers 1 January, and the mouse-over then says it fills on the next 1 January. | `src/trading/pnl_periods.py, in ytd_start_s`; `src/gui/main_tabs/header_strip_surface.py, in pnl_waits_text` |
| SCRUMMED, FOLDED | Dollars sold and bought since 00:00 UTC on 1 April 2026, read from the exchange's trade history. Where that fleet total reads zero, the figure shows the app's own running total. | `src/trading/container/aggregation.py, in figure_sums`; `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.sync_ytd_trade_count` |
| ACCUMULATED | Each bot's live Target less its anchor, added over every bot. | `src/trading/container/aggregation.py, in FleetAggregationMixin.get_aggregate_stats` |
| TRADE NOW | Running Scrumming bots whose order to re-zero the Target Delta the exchange answered on their newest read, a late turn and a Manual Fire press among them. Their Fire buttons glow solid. Their Timing row reads trade now, or late turn for an order a late turn sent. | `src/trading/zone_phase.py, in next_zone_count`; `src/gui/main_tabs/indicator_panel_surface.py, in counted_state` |
| WAITING | Running Scrumming bots whose count stands in Zone Travel with no order answered on their newest read: the vote reads deeper, or a gate, a later check or the large-candle hold holds the order. | `src/trading/zone_phase.py, in next_zone_count` |
| OUTSIDE | Running Scrumming bots whose MOTD + BBEx is unmet, whose price is in Zone Approach, or whose newest read has no phase or is not read yet. It also counts a bot on the reads after its order to re-zero went out, until a read stands in Zone Travel. A bot that is not running, and every Extractor bot, holds no count. | `src/trading/zone_phase.py, in running_count` |
| CYCLES TODAY | Cycles that ended since 00:00 on this computer's own clock and time zone, over every bot. A cycle is three points of a bot's zigzag of candles of its TA Timeframe that touch its Bollinger Bands. It ends as the first candle of its third point closes, and that point begins the next cycle. | `src/trading/market_cycles.py, in cycle_figures` |
| TOTAL CYCLES | Cycles since each bot was created, added over every bot. A bot whose save holds no creation time counts from the first candle its Stone Tablet holds. | `src/trading/market_cycles.py, in count_start_ms` |
| CYCLE TIME | Hours, minutes and seconds of the selected bot's mean cycle length. The selected bot is the one the bot list highlights and the TA-IVP's Bot selector shows. With no bot selected, it is the mean over every cycle of the bots in the active class. It changes when a cycle completes, at each change of selection and at each press of a class. It shows a dash while those bots hold no cycle, and with Sim or Paper in front. | `src/gui/main_tabs/header_strip_surface.py, in cycle_amount`; `src/gui/main_tabs/header_strip_surface.py, in cycle_bots` |
| TRADES / FILLS PER DAY | Orders filled since 00:00 on this computer's own clock and time zone, one per order. Each market a bot trades counts once, from the stored trade record. Where the orders hold more fills, the fills follow a slash. A + follows while a market has had no whole read since launch, and the mouse-over names it, with the trades no bot made. A refused order moves none of the Trades segment's three figures. | `src/trading/container/aggregation.py, in local_day_start_s` |
| TOTAL TRADES / FILLS | Orders filled since 00:00 on the [History start date](08-tabs/history.md#the-history-start-date), the day the platform first launched on this computer, one per order. It counts them as TRADES / FILLS PER DAY counts them, and its mouse-over names that day. | `src/exchange/history_store.py, in line_counts` |
| TRADING TIMER | Hours, minutes and seconds since the platform booked the newest fill of any live bot, on any exchange and in any sector. It counts up each second and starts again at each new fill. It shows a dash while no fill is on record, and while Sim or Paper is in front. For one second after a new fill, the figure takes the colour of that fill's Market Sector, on the tint the sector's own button wears when pressed. | `src/gui/main_tabs/header_strip_surface.py, in timer_cell`; `src/gui/main_window.py, in MainWindow._trading_timer_fill` |
| EXCHANGES | Exchange sub-tabs on the active layer. Its caption draws in the card caption colour and its figure in the neutral text colour, and its mouse-over is empty. | `src/gui/main_window.py, in MainWindow._refresh_header_strip` |
| BOTS | Running bots. | `src/trading/container/aggregation.py, in FleetAggregationMixin._read_one_bot` |
| ERRORS | Bot errors since the last reset. A press opens the Error Log, with Recent events, Per-bot snapshot and Reset all errors. | `src/gui/main_window.py, in MainWindow._build_error_log_dialog` |
| Round cell dots | Hide that cell behind asterisks. Filled shows and hollow hides. | `src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_header_strip` |

BUYERS and SELLERS come from the same per-bot readings that AMMO TOTAL reads. A bot at its Target counts in neither. Each side keeps its whole dollars. The dollars still needed to reach the rounded total go one at a time to the side with the larger part of a dollar left. So BUYERS plus SELLERS always equals AMMO TOTAL.

Code: `src/trading/target_bands.py, in fleet_ammo`; `src/gui/main_tabs/header_strip_surface.py, in ammo_sides`

```python
shares = [int(usd) if count else 0 for usd, count in zip(dollars, bots)]
left = abs(round(float(total))) - sum(shares)
larger_first = sorted(
    (at for at, count in enumerate(bots) if count),
    key=lambda at: dollars[at] - shares[at],
    reverse=True,
)
for at in larger_first[: max(left, 0)]:
    shares[at] += 1
```

AMMO TOTAL takes its colour from a count of bots, never from dollars. A bot inside its parking band, within 0.1% of its Target, still counts on its side here. Its own Ammo cell in the bot list draws grey.

Code: `src/gui/main_tabs/header_strip_surface.py, in majority_side`

Each bot's Unrealised P/L and the local total's rates come from the portfolio breakdown of each exchange that offers one. The breakdown is asked once a minute at most. The connection lists the portfolios at its first read and keeps the list. Each later read asks one breakdown for each portfolio and adds them together. A failed read drops the list, and the next read lists the portfolios again.

Code: `src/trading/pnl_periods.py, in PnlReader._answer`; `src/exchange/ccxt_connector.py, in CCXTConnector._portfolio_uuids`; `src/exchange/ccxt_connector.py, in CCXTConnector.get_spot_positions`

A broker answers from its own positions route, with one request held for the same minute. Each figure is the broker's own, and a figure its route does not publish has no reading. A stock bot's asset is its whole symbol.

Code: `src/stocks/broker_exchange.py, in BrokerExchange.get_spot_positions`; `src/trading/pnl_periods.py, in fleet_markets`

Alpaca names a crypto position by its pair, with or without the slash. The row is filed under the pair's first coin. A crypto bot's units are read on Alpaca's positions route under its coin's dollar pair, written with no slash.

Code: `src/stocks/alpaca_connector.py, in pair_symbol`; `src/stocks/alpaca_connector.py, in position_symbol`

The fiat cash rows of the same answer give the local total the dollar rate of each currency.

Code: `src/trading/pnl_periods.py, in fiat_rates`

Once a minute, the reader saves each active exchange's own total value in that exchange's record. The record is one file for each exchange, kept with the program's trade logs. It survives a restart. A window whose start falls in a time when the program was closed reads a dash until the record covers it again.

Code: `src/trading/pnl_periods.py, in PnlReader._save_total`

Each exchange's total value comes from its own documented call. An exchange that offers a portfolio breakdown, as Coinbase does, adds each holding's total balance from it. Kraken, Bybit, OKX, OKX US, Gate, HTX and Gemini each document a total. The request names dollars on Kraken, Gate, HTX and Gemini, and names no currency on Bybit, OKX and OKX US. Every other exchange's balances are valued at its own last prices in a dollar currency. A broker's total is its account equity. An exchange whose held currency has no such price reports no total.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector.get_total_value`; `src/exchange/venue_totals.py, in VENUE_TOTAL_CALLS`

The record keeps one value a minute for the last 25 hours. Further back, it keeps one value an hour up to 33 days, and one value a day up to 400 days. So it holds 2,637 values at most for each exchange. A window's start takes the newest value saved at or before it. That value is at most two steps older than the start. A step is the record's spacing at that age, so two steps are 2 minutes, 2 hours or 2 days.

Code: `src/trading/value_record.py, in TIERS`; `src/trading/value_record.py, in value_at`

```python
def value_at(values: list, start_s: float, now_s: float) -> Optional[tuple]:
    """The newest of ``values`` at or before ``start_s``, at most two ``step_at`` steps older, else None."""
    step = step_at(now_s - start_s)
    if step is None:
        return None
    index = bisect.bisect_right([at_s for at_s, _usd in values], start_s)
    if index == 0:
        return None
    at_s, usd = values[index - 1]
    return (at_s, usd) if start_s - at_s <= 2 * step else None
```

Each P/L segment carries a dot. Both dots name one field, so a press on either hides all six P/L figures.

Code: `src/gui/main_tabs/header_strip_surface.py, in KPI_COLUMNS`

The totals segment carries a dot of its own. A press on it hides its three figures.

Code: `src/core/privacy_mask_registry.py, in KPI_FIELD_IDS`

In the grey panel, a segment narrower than its text pushes the next dividing rule out by the least distance. Each caption and figure keeps its place where its segment still holds it. Where the segment does not, the caption or figure moves sideways by the least distance that keeps it inside. Where the panel is too narrow for every segment's least width, the segments with room to spare give that room back, the rightmost first. So every caption keeps its whole width on one line, and no segment to the left of the spare room moves. A money segment's least width counts its figure at 10 pixels, the size it draws at before it loses a digit.

Code: `src/gui/main_tabs/header_strip_surface.py, in counter_places`; `src/gui/main_tabs/header_strip_surface.py, in segment_needs`; `src/gui/main_tabs/header_strip_surface.py, in text_centre`

The panel is never drawn narrower than its floor. The floor takes the larger of two sums: each segment's least width, and each segment's widest caption in the font the window draws it in. The dividing rules and the inset come on top. Before a window exists, or on a machine with no installed font, the caption sum is a stored width measured in DejaVu Serif Bold.

Code: `src/gui/main_tabs/header_strip_surface.py, in counters_floor_w`

```python
floors = max(
    sum(segment_floor_w(segment) for segment in COUNTER_SEGMENTS),
    counter_text_floor_w(),
)
```

The Trades segment widens to the right as far as its captions need, and BOTS and ERRORS shift right beside it. In the money strip, each dividing rule between two columns takes 18 pixels.

Code: `src/gui/main_tabs/header_strip_surface.py, in kpi_places`

Both panels divide their height inside the border into seven rows of equal height. A segment of three figures uses rows 1 to 6, so each AMMO caption sits level with SCRUMMED, FOLDED or ACCUMULATED. A segment of one figure, QUINT among them, uses rows 3 and 4. Every caption draws on one line, at 10 pixels and weight 600, and every figure at 14 pixels, bold. A money figure draws smaller, down to 10 pixels, before it loses a digit.

Code: `src/gui/widgets/dashboard_stat_card.py, in StatSegment`; `src/gui/main_tabs/header_strip_surface.py, in line_rows`

One order can fill in several pieces. Each trade is one filled order. Where any order filled in more than one piece, the count of fills follows a slash. The exchange's statement lists one row for each fill, so its rows match the fills. Until the exchange's own fills of an order are read, each piece the bot booked counts as one fill. An order cancelled before any piece fills counts in neither figure. A figure is drawn this way:

Code: `src/exchange/history_store.py, in market_rows`; `src/exchange/history_store.py, in line_counts`; `src/exchange/history_store.py, in figure_text`

```python
text = str(counts.orders)
if counts.fills != counts.orders:
    text = f"{text} / {counts.fills}"
return text if complete else text + COUNTING_MARK
```

Every caption over such a figure takes its words from one name. Those captions are the header's two captions and the Exchanges window's two trade columns. They also include the bot list's Trades / Fills column, the Status tab's Total Trades / Fills row and the Swarm card's trades / fills line. The header's mouse-overs and the History tab's summary line count trades and fills in the same words.

Code: `src/exchange/history_store.py, in TRADES_FILLS_WORDS`

```python
TRADES_FILLS_WORDS = "Trades / Fills"
```

Each ZONE figure counts the running Scrumming bots by two things: the Timing row's phase on their newest read, and the orders they send. So the three figures add up to every running Scrumming bot. One function decides each bot's count. The header, the Fire button in both builds, the Timing row and the bot log all read it, on Live, Paper and Sim.

Code: `src/trading/zone_phase.py, in next_zone_count`

A bot counts in TRADE NOW on the read on which the exchange answers its order to re-zero the Target Delta. The next read starts it in OUTSIDE, because the order re-zeroes the Target Delta. It counts in WAITING only where that read stands in Zone Travel. A bot in Zone Travel counts in WAITING until a read shows price outside the zone, or back inside its MOTD + BBEx price. The function decides in this order:

Code: `src/trading/zone_phase.py, in next_zone_count`

```python
if sent_side in (SCRUM_SIDE, FOLD_SIDE):
    shown = fresh if fresh.phase else held.figures or fresh
    return ZoneCount(ZONE_TRADE_NOW, sent_side, shown.phase, read, shown)
if held.count == ZONE_TRADE_NOW:
    held = ZoneCount(read=held.read)
if read is held.read or keeps_count(held, read):
    return held
if fresh.phase == PHASE_TRAVEL:
    return ZoneCount(ZONE_WAITING, fresh.side, fresh.phase, read, fresh)
return ZoneCount(ZONE_OUTSIDE, "", fresh.phase, read, fresh)
```

A read with no price keeps each bot where it was. A read under the Scrumming Interval, with price still inside the zone, keeps a bot in WAITING. So neither that read nor a change of vote moves a bot out. A bot that is not running holds no count. A figure moves at the first refresh after a tick, a start or a stop changes it. Each figure's mouse-over lists its bots by phase, within twenty words, and names no bot while the dot hides the figure.

Code: `src/trading/zone_phase.py, in keeps_count`; `src/trading/zone_phase.py, in running_count`

With Paper or Sim in front, the ZONE figures count that mode's running Scrumming bots. Each bot counts by the count its newest Paper tick or Sim step carries.

Code: `src/trading/zone_phase.py, in counted_symbols`

A cycle is counted from the market, never from trades. Each bot reads the candles of its TA Timeframe from its market's Stone Tablet. Only a pair quoted in US dollars or a dollar stablecoin has a tablet, so a bot on any other pair counts no cycles. A candle touches the upper band when its high reaches the band, or comes within the bot's BB Tolerance of it. It touches the lower band when its low reaches that band, or comes within that reach of it. The band is the one the Voting panel draws, 20 closes and 2 deviations, over candles of the bot's timeframe. A candle within reach of both bands touches neither, and so does a candle whose last 20 closes are all one price.

Code: `src/trading/market_cycles.py, in tablet_market`; `src/trading/indicators/bb_proximity.py, in candle_band`; `src/trading/market_cycles.py, in contact`

The tablet holds 5-minute candles. For a larger timeframe, the reader joins them into candles of that size, with the join the tablet registry uses for each larger size. It reads a joined candle once the tablet holds that candle's last 5-minute candle. The 1-minute and 1-week sizes read tablets of their own size. A bot whose timeframe has no tablet counts no cycles.

Code: `src/trading/market_cycles.py, in timeframe_rows`; `src/trading/stone_tablets/registry.py, in stored_timeframe`

An interval with no candle takes a candle at the last close, as the vote fills one. All the candles of one swing that touch the same band count as one point, at the first of them. That holds even with candles inside the bands between them. A new point counts only once price touches the other band. With Sim or Paper in front, the CYCLES figures draw a dash.

Code: `src/trading/market_cycles.py, in advance`; `src/trading/market_cycles.py, in zigzag_points`

```python
points: list[tuple[int, str]] = []
for at_ms, band in touches:
    if not points or points[-1][1] != band:
        points.append((int(at_ms), band))
return tuple(points)
```

Three points make one cycle: lower, upper, lower, or upper, lower, upper. The third point ends the cycle and begins the next one, so each cycle after the first needs two more points. A cycle runs from the open of its first point's candle to the close of its third point's candle. The points after the last complete cycle wait for the next.

Code: `src/trading/market_cycles.py, in cycle_ends`; `src/trading/market_cycles.py, in cycle_spans`

A bot counts from the first candle that opens at or after it was created. A bot whose save holds no creation time counts from the first candle its tablet holds. Once a minute, the program reads each bot's new candles in the background. It counts a tablet again from its start when an older candle arrives, and when the bot's BB Tolerance, TA Timeframe or creation time changes.

Code: `src/trading/market_cycles.py, in CycleReader.read_bot`; `src/trading/market_cycles.py, in count_start_ms`

Each read that reads a new candle writes one line for the bot in the system log. The line reads CYCLE COUNT, then the bot's pair and timeframe, its points and its cycles. Then come the History store's trades and fills over the same span, and the span's start and end in local time. The span runs from the start of the count to the close of the newest candle read. A bot whose timeframe has no tablet writes one line at its first read after launch, and that line says no cycle is counted.

Code: `src/trading/market_cycles.py, in count_line`; `src/trading/market_cycles.py, in span_trades`

Each cycle that completes while the program runs, and holds none of the bot's fills, writes one line on the Trading Gate Activity. The line reads MISSED CYCLE, then the bot's pair, then the cycle's start and end in local time. A bot's cycles are judged once the bot has read its fills. Each cycle writes its line once, because the bot saves the end of the last cycle it judged. The first judgement after launch writes one line for the bot instead. That line reads MISSED CYCLES, then the pair, how many cycles held no trade, and the first start and the last end. The diagnostics log keeps the MISSED CYCLE line of each of those cycles.

Code: `src/trading/market_cycles.py, in write_missed`

```python
for span in missed:
    bus.emit(
        "bot.log",
        bot_id=bot.bot_id,
        message=missed_line(symbol, span),
        **{GATE_ACTIVITY_KEY: not backlog},
    )
if backlog and missed:
    bus.emit(
        "bot.log", bot_id=bot.bot_id, message=missed_count_line(symbol, missed)
    )
```

The History scan counts no cycles. Where it finds scrum and fold pairs, it prints them on the Console on their own line, Scrum and Fold pairs. The line also gives how many were profitable and the total advantage.

Code: `src/core/trade_historian.py, in HistoryAnalysis.summary`

### The Exchanges window

A press on any figure of the counters panel except ERRORS opens the Exchanges window. A press while the window shows brings it to the front, so only one window exists. The window shows the live fleet, also with Sim or Paper in front, and its title reads Exchanges (Live).

Code: `src/gui/main_tabs/venue_tree.py, in VenueTreeMixin._show_venue_tree`

The window is one table. Each row takes the Fold Tranche table's background, text colour, border and row height. The first column, EXCHANGE / BOT, names each row. The panel's fifteen figures follow in the panel's order, then API LOAD and FUNDS.

Code: `src/gui/main_tabs/venue_tree_surface.py, in STYLE`; `src/gui/main_tabs/venue_tree_surface.py, in columns`

Each exchange tab of the active class has one row. Each other exchange a bot trades on follows, and its EXCHANGES cell reads 0. A press on an exchange row's arrow shows one row for each bot on that exchange. An Other orders row follows where the trade record holds orders that no bot holds, on a market that a bot of that exchange trades. That row shows only the two trade figures. When the window first opens in a run, a lone exchange opens with its rows shown.

Code: `src/gui/main_tabs/venue_tree_surface.py, in build_view_model`; `src/gui/main_tabs/venue_tree_surface.py, in other_cells`; `src/gui/main_tabs/venue_tree_surface.py, in opened_at_start`

A bot row shows the panel's figures for that bot alone. An exchange row adds up the rows under it, and the exchange rows add up to the panel. Dollars, counts, trades, fills and errors add. CYCLE TIME is the mean of all their cycles, and TRADING TIMER counts from the newest fill among them. The panel's CYCLE TIME follows the selected bot, and that bot's row shows the same figure. The panel and every row read one function, from the same fleet figures. Each exchange row adds its bots and its Other orders row through that function:

Code: `src/trading/container/aggregation.py, in figure_sums`; `src/gui/main_tabs/venue_tree_surface.py, in build_view_model`

```python
venue_figures = [
    figure_sums(held + others, tree.starts, tree.year_totals)
    for _venue, held, others in groups
]
```

The three cycle lines of the panel and the three cycle cells of each row read one more function, in both builds. It gives CYCLES TODAY and TOTAL CYCLES as the sum above holds them. It gives CYCLE TIME as the mean of the cycles of the bots it is given: the selected bot or the active class on the panel, and the bots under a row in the window. At each header refresh, the window redraws from the same figures the panel just drew. So the panel and a bot's row cannot show two cycle times for that bot.

Code: `src/gui/main_tabs/header_strip_surface.py, in cycle_amount`; `src/gui/main_tabs/venue_tree.py, in VenueTreeMixin._feed_venue_tree`

```python
def cycle_amount(figures: Any, source_key: str, bot_ids: Any = None) -> Any:
    held = aggregate_amount(figures, source_key)
    if source_key not in PER_BOT_SOURCES:
        return held
    lengths = held if isinstance(held, dict) else {}
    named = list(lengths) if bot_ids is None else [str(one) for one in bot_ids]
    return mean_cycle_s(lengths[name] for name in named if name in lengths)
```

Each dollar figure draws whole cents. A row first takes the whole cents of its own figure. The cents still missing from the total above go one at a time to the rows with the most of a cent left. Where the whole cents already pass the total, a cent comes off the rows with the least of a cent left. The rows then add up to their total to the cent. So a row can differ by one cent from its own figure.

Code: `src/gui/main_tabs/venue_tree_surface.py, in cent_shares`

API LOAD shows each exchange's API reading in the words and colour of the status bar's pill, which itself shows only the busiest exchange. An exchange with no reading shows a dash. FUNDS shows the exchange's cash, available plus held, as its line in the SPENDABLE mouse-over shows it. An exchange whose cash has not answered yet shows no balance read yet. An exchange missing from the cash reading shows a dash.

Code: `src/gui/main_tabs/venue_tree_surface.py, in venue_cells`; `src/gui/main_tabs/main_window_surface.py, in api_load_text`; `src/gui/main_tabs/venue_tree_surface.py, in funds_text`

A press on a bot row's arrow lists the bot's executed orders, newest first, from the trade record that History reads. Each line shows the time of its last fill in UTC, the side, the size, the average price, the fee and the fills. A bot that has made no order from the [History start date](08-tabs/history.md#the-history-start-date) onward shows the words No executed order since, then that day. [The orders the Exchanges window lists](08-tabs/history.md#the-orders-the-exchanges-window-lists) says which bot holds each order.

Code: `src/gui/main_tabs/venue_tree_surface.py, in order_cells`; `src/gui/main_tabs/venue_tree_surface.py, in NO_ORDERS_TEXT`

The window redraws at each refresh of the header, from the live fleet's figures. The panel shows those same figures only while Live is in front. Its TRADING TIMER cells move each second, also while the panel's TRADING TIMER shows a dash with Sim or Paper in front. The window opens as wide as its columns, and tall enough for its column header and ten exchange rows, inside the screen.

Code: `src/gui/main_window.py, in MainWindow._refresh_header_strip`; `src/gui/main_window.py, in MainWindow._tick_trading_timer`; `src/gui/venue_tree_window.py, in VenueTreeWindow._fit`

A privacy dot that hides a panel figure hides that column too. The SPENDABLE dot hides FUNDS, the bot list's dots hide the bot names, and the Trades segment's dot hides the order lines. The window redraws when a dot changes.

Code: `src/gui/main_tabs/venue_tree_surface.py, in funds_text`; `src/gui/main_tabs/venue_tree_surface.py, in bot_name`; `src/gui/main_tabs/venue_tree_surface.py, in order_cells`; `src/gui/main_tabs/venue_tree_surface.py, in mask_marks`

### The asset class group

One square holds six segments: Crypto, Stock, Commodities, Forex, Indices and Futures / Perps. A press retitles the window, moves the Live tab to that class's layer, filters the tabs again, and keeps the class for the next launch. A class with no exchange draws Get Started and a greyed button that says so.

Code: `src/gui/main_tabs/header_strip.py, in HeaderStripMixin.select_asset_class`; `src/gui/main_tabs/class_filter_tab.py, in ClassFilterTabMixin`; `src/gui/main_tabs/asset_class_surface.py, in class_state`

A press on Stock, Forex, Commodities or Crypto does what a press on any sector does. Then the square shows that sector's layer in the same area. The layer holds 12 equal rectangles. Up to 11 of them hold the sector's groups, and the twelfth holds two small arrows. On the first page the left arrow is red. A press on it shows the six sectors again, and the sector stays active. The right arrow is blue while the layer has another page, and a press on it shows that page. On the last page the right arrow is greyed out. On the second page the left arrow is blue, and a press on it shows the first page again.

Code: `src/gui/main_tabs/asset_class_surface.py, in group_buttons`; `src/gui/main_tabs/asset_class_surface.py, in arrow_cell`; `src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_group_pages`; `src/gui/main_tabs/header_strip.py, in HeaderStripMixin.close_class_layer`

Stock has 11 groups on one page. Forex has three groups on one page: Major, Minor and Exotic. Commodities has five groups on one page: Energy, Industrial Metals, Precious Metals, Agriculture and Livestock. Crypto has 18 groups on two pages, one for each tag the sector map gives its coins. Indices and Futures / Perps have no groups, so a press on either opens no layer.

One function names the groups of each sector, and every place that shows or filters a group reads it. A second function gives the group of one market.

Code: `src/trading/sector_groups.py, in sector_groups`; `src/trading/sector_groups.py, in group_reader`

```python
    key = asset_class_named(asset_class)
    if key == CLASS_STOCKS:
        from .stock_groups import STOCK_GROUPS

        return tuple(STOCK_GROUPS)
    if key in (CLASS_FOREX, CLASS_COMMODITIES):
        from .ata_asset_maps import MAPS

        return tuple(key_words(name) for name in MAPS.get(key, {}))
    if key == CLASS_CRYPTO:
        return crypto_groups(crypto_tags())
    return ()
```

A market's group comes from its sector's own source. A stock takes the group that the Stocks list files it under. A currency pair is Major when both currencies are major currencies and one of them is the dollar. It is Minor when both are major currencies and neither is the dollar, and Exotic when only one is a major currency. A commodity takes the sector of its row in the commodity map, or the sector of its contract's root. A coin takes the tag that the sector map gives it.

Code: `src/trading/sector_groups.py, in forex_group`; `src/trading/sector_groups.py, in commodity_group`; `src/trading/sector_groups.py, in crypto_tags`

A press on a group filters the tabs again, as a sector press does. Each tab that follows the sector then keeps only the bots and trades whose market is in that group. The bot lists, Swarm, Charts, the header figures, Paper, Sim and History follow the group. The Inspector's scans follow its own Sector and Sub-sector buttons, so a group press here does not narrow them. A tab with nothing to show names the group in its note. A press on the sector again shows every group, and the red arrow does too. A press on a blue arrow changes the page and keeps the group.

Code: `src/gui/main_tabs/class_filter_tab.py, in ClassFilterTabMixin.select_class_group`; `src/gui/main_tabs/class_filter_surface.py, in rows_in_group`; `src/gui/main_tabs/class_filter_surface.py, in in_group`

```python
    kept = in_group(key, picked)
    return [one for one in held if isinstance(one, dict) and kept(one.get("symbol"))]
```

A stock's group comes from the Stocks list. When no stock is filed under a group yet, a press on Stock reads the Stocks list away from the window's thread. It uses the reader of the Inspector's Stocks scan. Then it files the stock of each Stock bot that the list does not hold. The status bar says what it waits for, and the tabs filter again when the read is done. A stock that no group holds stays under Stock, in no group. No SEC request goes out until the SEC contact is set. Only a press on Stock starts this read.

Code: `src/gui/main_tabs/class_filter_tab.py, in ClassFilterTabMixin._read_class_groups`; `src/gui/main_tabs/class_filter_surface.py, in files_stocks`; `src/gui/main_tabs/market_inspector_surface.py, in stocks_markets`

The Electron shell draws the same layers from the same cells, one page at a time. A press there redraws the shell's square, as a sector press there does. Each arrow's press carries the page it shows.

Code: `src/gui/main_tabs/header_strip_surface.py, in mode_card`; `src/gui/main_tabs/header_strip_surface.py, in arrow_press`; `src/gui/web/header_strip.js, in ArrowCell`

The Privacy Mode button sits under the square, level with the main tabs, and spans the square's width. It shows while the Live tab or the Paper tab is shown, so it hides on the Charts tab. A press hides every registered field, or shows them all again when all are hidden. The button reads Privacy: On only when all are hidden, and Privacy: Off otherwise. Its mouse-over starts with Privacy Mode.

Code: `src/gui/main_tabs/privacy_slot.py, in PrivacySlotMixin._on_privacy_slot_pressed`; `src/gui/main_tabs/exchange_tab_surface.py, in privacy_slot_label`

The button is 27 pixels tall in both builds. Both builds place it from the square's edges, centred in the height of the main tab row. In the Qt build, the row is the tab bar, and the button's margins come from the bar's top and height. In the React build, the row is the tab strip of the bar page, and the button sits at half its height. The window hands the square's edges to the tab row, and shows the button only on the Live and Paper tabs:

Code: `src/gui/main_tab_book.py, in PrivacySlot._fit`; `src/gui/web/main_window.js, in PrivacyButton`; `src/gui/main_tabs/privacy_slot.py, in PrivacySlotMixin`

```python
    def _place_privacy_slot(self, _left_x: Any = None) -> None:
        """Hand ``_main_tabs`` and each ``HEADER_HOSTS`` host the sector square's left and right edges, in window pixels."""
        square = self._class_group_widget
        left = square.mapTo(square.window(), QPoint(0, 0)).x()
        self._main_tabs.set_privacy_slot(left, left + square.width())
        anchors = header_anchors(left, left + square.width())
        for name in HEADER_HOSTS:
            show = getattr(getattr(self, name, None), "show_header_anchors", None)
            if callable(show):
                show(anchors)

    def _show_privacy_slot(self, tab_name: str) -> None:
        """Show the Privacy Mode button while ``tab_name`` is one of ``PRIVACY_SLOT_TABS``, and hide it otherwise."""
        self._main_tabs.set_privacy_shown(tab_name in PRIVACY_SLOT_TABS)
```

### The tab row

The tab row holds eleven tabs, in this order. At each press of a class, every tab that follows the class is filtered again to that class.

Code: `src/gui/main_tabs/main_window_surface.py, in BAR_TAB_ORDER`; `src/gui/main_tabs/class_filter_tab.py, in CLASS_TAB_ATTRS`

| Tab | What it does | Follows the class | Page |
| --- | --- | --- | --- |
| Sim | Replays bots on stored history. | Yes | [simulator.md](08-tabs/simulator.md) |
| Paper | Runs bots on live prices with a pretend balance. | Yes | [paper-trader.md](08-tabs/paper-trader.md) |
| Live | Trades on real venues with real orders. | Yes | this page |
| Charts | Draws one candlestick chart, stepped between markets. | Yes | [asset-charts.md](08-tabs/asset-charts.md) |
| Inspector | Scans markets and proposes topologies. | Yes | [market-inspector.md](08-tabs/market-inspector.md) |
| Swarm | Draws bots as nodes, with wires. | Yes | [bot-swarm.md](08-tabs/bot-swarm.md) |
| PoA | Draws on the bar, and no press opens it. | No | [proof-of-accumulation.md](08-tabs/proof-of-accumulation.md) |
| Quint | Draws on the bar for the Quintessence Wallet, and no press opens it. | No | [proof-of-accumulation.md](08-tabs/proof-of-accumulation.md) |
| History | Shows venue trades, paired and graded. | Yes | [history.md](08-tabs/history.md) |
| Status | Shows subsystem health. | No | [system-status.md](08-tabs/system-status.md) |
| Console | Shows every log line and signal check. | No | [console.md](08-tabs/console.md) |

Each tab's mouse-over says what the tab holds.

Code: `src/gui/main_tabs/main_window_surface.py, in TAB_TOOLTIPS`

The eleven tabs share the width from the bar's left edge to the Live tab's vertical bar. Each tab takes one equal share, with no gap between two tabs. They widen and narrow as the vertical bar moves. While another tab is shown, they keep the width the vertical bar last set. Each label keeps 4 pixels of space at each side. The bot pane never draws narrower than eleven tabs of 72 pixels, so no label is cut. Both builds take the shares from one function:

Code: `src/gui/main_tabs/main_window_surface.py, in tab_widths`; `src/gui/main_tabs/main_window_surface.py, in NARROWEST_TAB_SPAN_PX`

```python
def tab_widths(span_px: Any, count: int) -> list:
    """The ``count`` tab widths filling ``span_px``, the first ``span_px % count`` one pixel wider, or empty below a pixel each."""
    whole = int(span_px)
    if count < 1 or whole < count:
        return []
    base, extra = divmod(whole, count)
    return [base + 1 if at < extra else base for at in range(count)]
```

### One sub-tab per exchange

Each exchange has its own page on the Live tab. Two lines of text run across the top of the page: the news line, and the data pool line under it. Both lines end where the next-to-last main tab starts. The news line starts at the same left edge as the data pool line.

Code: `src/gui/widgets/exchange_tab.py, in ExchangeTab._place_add_buttons`

To the right of the two lines, three add buttons fill a block two tab places wide and two rows high. On the news line's row, the +Exchange button sits under the next-to-last main tab, and the +Bot button under the last one. The +Fleet button sits under the +Exchange button, on the data pool line's row. The exchange tab row holds no add button.

Code: `src/gui/main_tabs/exchange_tab_surface.py, in venue_layout`

All three buttons fill with the colour of the Market Sector the tab shows. Both builds take the buttons' look from one function:

Code: `src/gui/main_tabs/exchange_tab_surface.py, in add_button_style`

```python
def add_button_style(asset_class: Any) -> str:
    """The "+Exchange", "+Bot" and "+Fleet" sheet, filled with ``asset_class``'s ``CLASS_ACCENTS`` colour."""
    from .asset_class_surface import accent

    return ADD_BUTTON_STYLE_FORMAT.format(
        fill=accent(asset_class),
        text=ds.SURFACE_0,
        hover=ds.TEXT_MAX,
    )
```

The three buttons have one width and one height, in both builds. Each button is as wide as the narrower of the last two tab places, less 1 pixel at each side. That gap keeps two buttons of one colour apart. The buttons have no padding, so "+Exchange" fits whole on a tab of 72 pixels, the narrowest tab the bar draws.

Code: `src/gui/main_tabs/exchange_tab_surface.py, in venue_layout`; `src/gui/main_tabs/exchange_tab_surface.py, in ADD_CELL_INSET_PX`

The two button rows share the height of the news line's row and the data pool line's row. So each row stays as tall as its own line, and the buttons do not push the rows below them down. When you move the vertical bar, the block moves with the tabs.

Code: `src/gui/widgets/exchange_tab.py, in ExchangeTab._place_add_buttons`; `src/gui/widgets/exchange_tab.py, in ExchangeTab._place_to_edges`

A press on +Fleet opens the fleet menu on that exchange, in both builds. [The fleet menu](#the-fleet-menu) describes it. The React page hands the press to the program through one list of venue presses, which the Paper tab reads too.

Code: `src/gui/fleet_creation.py, in FleetCreationMixin._create_fleet`; `src/gui/main_tabs/exchange_tab_surface.py, in PRESS_PARAMS`; `src/gui/react_exchange_tab.py, in ExchangeTabReact.new_fleet`

The table lists the controls and lines on an exchange page.

Code: `src/gui/widgets/exchange_tab.py, in ExchangeTab`; `src/gui/react_exchange_tab.py, in ExchangeTabReact`

| Control | What it does | Code |
| --- | --- | --- |
| Get Started tab | Shows until the class has an exchange. It holds a heading that says no exchange is set up, an Add Exchange button and a hint. The Paper tab builds the same card. | `src/gui/main_tabs/trading_tab.py, in make_layer`; `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._build_trading_tab` |
| +Exchange | Sits under the next-to-last main tab, left of +Bot, in the Market Sector's colour. A press opens Settings on the Exchanges page. The button is grey when no exchange the platform supports serves the class. | `src/gui/main_window.py, in MainWindow._add_exchange`; `src/gui/main_tabs/asset_class_surface.py, in add_exchange_enabled` |
| Exchange sub-tabs | One page for each stored exchange, on every class layer the exchange serves. The tabs follow the stored exchange list, and they change when a Settings window closes. A press shows that exchange's page. | `src/gui/main_window.py, in MainWindow._sync_exchange_tabs`; `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._show_exchange_tab` |
| A page for an exchange a saved bot names | Comes even when Settings does not list the exchange. It comes at the next redraw: when the 5-second fleet block lands, or every 2 seconds while no block lands. | `src/gui/main_window.py, in MainWindow._refresh_dashboard`; `src/gui/main_window.py, in MainWindow._setup_refresh_timer` |
| A page with no exchange named | The desktop shell can ask for a page that names no exchange. Such a page lists no bot, and it asks the fleet for none. A page asked for an exchange with no name takes the exchange's id as its name. | `src/gui/main_tabs/exchange_tab_surface.py, in requested_venue`; `src/gui/main_tabs/exchange_tab_surface.py, in live_view_model` |
| Exchange tab arrows | Show in the last place of the exchange tab row while there are more exchange tabs than places. A press moves the row one tab. At either end, the arrow toward that end is grey and moves nothing. | `src/gui/main_tab_book.py, in ArrowSlot` |
| +Bot | Sits under the last main tab, right of +Exchange, in the Market Sector's colour. A press opens the Bot Wizard, titled Create Auto Trader, on this class. It refuses while the fleet is sealed, and while a batch or a pre-flight check is on its way. It also refuses when no stored exchange serves the class, or when the pressed exchange is not one of them. | `src/gui/main_window.py, in MainWindow._create_bot` |
| +Fleet | Sits under +Exchange, beside the data pool line, in the Market Sector's colour. A press opens the fleet menu on this exchange. It refuses in the same cases as +Bot. | `src/gui/fleet_creation.py, in FleetCreationMixin._create_fleet` |
| Data pool line | Shows, each second, the cache slots, the freshest and the oldest age, the stale count and the share of reads the cache answered. While an exchange refuses candle reads, the line also names the exchange, its error, when it started and how many candle slots wait. Those slots resume on their own. | `src/gui/main_tabs/exchange_tab_surface.py, in pull_rate_text`; `src/exchange/data_pool.py, in MarketDataPool.candle_waits_text` |
| DATA POOL STOPPED banner | A red line. It shows when this exchange made no calls in the last minute and its newest reading is over 60 seconds old. | `src/exchange/fetch_stall.py, in stall_seconds` |
| API ACCESS REQUIRED line | An amber line. It shows while Settings holds no API keys for this exchange. It counts the bots below that wait for the keys. | `src/gui/main_tabs/exchange_tab_surface.py, in access_wait_words` |
| News line | Shows one headline every 15 seconds, from ten news feeds read once an hour. A long headline wraps onto a second line. A headline longer than two lines, or over 220 characters, ends at a whole word with an ellipsis. Resting the mouse on the line pauses it, and a press opens the story. | `src/gui/crypto_news_ticker.py, in fitted_lines`; `src/gui/main_tabs/crypto_news_ticker_surface.py, in capped_title`; `src/gui/crypto_news_ticker.py, in open_story` |

### The exchange tab row

Each exchange tab takes the place and the height of the main tab above it, in both builds. When you move the vertical bar, the exchange tabs move with the main tabs. The React build reads the height from its main tab bar. The tabs touch, with no gap. Each tab keeps 4 pixels of space at each side of its name, as a main tab does. The Get Started tab takes the first place the same way.

Code: `src/gui/main_tab_book.py, in ExchangeTabBook._place`; `src/gui/web/trading_tab.js, in exchangeRow`

The last place, under the last main tab, holds two blue arrows. They have the glyphs, the height and the colours of the Bot selector's arrows on the TA-IVP, and they are 24 pixels wide. So ten exchange tabs fit in the row under the eleven main tabs.

Code: `src/gui/main_tab_book.py, in ArrowSlot`; `src/gui/main_tabs/trading_tab_surface.py, in exchange_row_view`

The arrows show only while there are more exchange tabs than places. A press on the right arrow moves the row one tab, and the left arrow moves it back. At either end, the arrow toward that end is grey, and a press moves nothing. Both builds work out the row from the main tabs' edges with one rule. The rule gives each tab's place, the arrows' place, the first tab in view and which arrows can move:

Code: `src/gui/main_tabs/trading_tab_surface.py, in exchange_row`; `src/gui/web/trading_tab.js, in exchangeRow`

```python
held = list(edges or [])
room = len(held) - 1 - ARROW_SLOT_PLACES
if room < 1:
    return {}
shown = max(0, int(count))
last = max(0, shown - room)
start = min(max(0, int(first)), last)
return {
    PLACE_RIGHTS: held[1 : room + 1],
    SLOT_EDGES: [held[room], held[-1]],
    FIRST_IN_VIEW: start,
    ARROWS_SHOWN: shown > room,
    BACK_LIVE: start > 0,
    ON_LIVE: start < last,
}
```

When the selected exchange is out of view, the row moves the fewest tabs that bring it into view. An exchange name wider than its place shrinks one pixel at a time, down to 9 pixels, as the figures in the bot tables do.

Code: `src/gui/main_tabs/trading_tab_surface.py, in first_showing`; `src/gui/main_tab_book.py, in ExchangeTabBar.fitted_px`

### The fleet menu

+Fleet opens the New Fleet menu over the exchange you pressed it on. The menu makes many bots at once, one for each asset you check. Its fields stand in this order: Base Currency, Target Balance, the Hedging box, Preset, the "Show targeted assets" box, and the asset matrix. The Qt build draws the menu with widgets, and the React build draws it in a page. Both read one model, which holds the field order:

Code: `src/gui/main_tabs/fleet_menu_surface.py, in FIELD_ORDER`; `src/gui/main_tabs/fleet_menu_surface.py, in FleetMenuModel`

```python
FIELD_ORDER = ("base", "target_balance", "hedging", "preset", "show_targeted", "matrix")
```

The Base Currency list and the asset matrix are the Bot Wizard's own lists for that exchange and sector. They come from the exchange's recorded markets. A Base Currency in which the exchange quotes no market shows the wizard's no-market line.

Code: `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.filter_assets`; `src/gui/main_tabs/fleet_menu_surface.py, in FleetMenuModel.empty_text`

While the "Show targeted assets" box is clear, the matrix leaves out each asset that a Scrumming bot of the fleet already trades. That holds for a bot on any exchange and in any Base Currency. The box is clear each time the menu opens. A tick in the box lists every asset again:

Code: `src/gui/main_tabs/fleet_menu_surface.py, in FleetMenuModel.shown`; `src/gui/main_tabs/fleet_menu_surface.py, in traded_assets`

```python
def shown(self) -> list:
    """The ``listed`` markets the matrix draws: untargeted ones, or all with ``show_targeted``."""
    return [
        one for one in self.listed() if self.show_targeted or not one["targeted"]
    ]
```

Target Balance takes a figure from 1 to 1,000,000 dollars, the same span as the wizard's own box. Zero, a negative figure, an empty box, a value that is not a number and an infinite figure each turn Create off. The line under the matrix then says why.

Code: `src/gui/main_tabs/fleet_menu_surface.py, in entered_figure`; `src/gui/main_tabs/fleet_menu_surface.py, in FleetMenuModel.create_refusal`

The Hedging box is ticked each time the menu opens. While a batch is on its way, the box is locked, as the other fields are.

Code: `src/gui/main_tabs/fleet_menu_surface.py, in FleetMenuModel.set_hedging`

Each bot a batch makes takes every setting of the Preset except its two hedging settings. From the menu it takes the exchange, the Base Currency, the asset, the Target Balance and the Hedging box. From the tab it takes the sector. Its Hedge Balance is its Target Balance. With the Hedging box ticked, the bot's hedging is on. With the box clear, the bot's hedging is off, whatever the Preset holds. Its voting weights start where a wizard bot's weights start. A phantom timeframe the wizard would refuse is dropped:

Code: `src/gui/main_tabs/fleet_menu_surface.py, in FleetMenuModel.bot_config`; `src/gui/main_tabs/fleet_menu_surface.py, in phantom_kept`

```python
target = self.target_balance()
config.update(
    {
        MODE_KEY: SCRUMMING_MODE,
        "exchange_id": self.exchange_id,
        "base_currency": self.base_currency(),
        "target_asset": market["asset"],
        "symbol": market["symbol"],
        "asset_class": self.sector,
        "target_balance": target,
        "hedge_rebalance_active": self.hedging,
        "hedge_balance": target,
    }
)
```

Create takes the checked markets one at a time, in matrix order. The menu names each market as made or refused. Each market first meets the wizard's own checks. The Preset must be readable and set to the Scrumming mode. The sector must offer its Scrumming variant. The wizard's market rule must not refuse the market. A refused market is skipped, and the rest of the batch goes on.

Code: `src/gui/fleet_creation.py, in FleetBatch`; `src/gui/main_tabs/fleet_menu_surface.py, in FleetMenuModel.market_refusal`

At its start, the batch reads the exchange's markets once. When that one read fails, every checked market is refused, with the error. The pre-flight check then reads each market from that one read.

Code: `src/gui/fleet_creation.py, in FleetBatch.start`; `src/gui/fleet_creation.py, in FleetBatch._load_failed`; `src/gui/preflight_check.py, in market_check`

A failed check refuses the market. A pre-flight warning and the phantom call-load warning refuse it too, because a batch asks no Yes or No question for one market. A market that passes becomes a new bot, stopped until you start it, through the wizard's own creation step:

Code: `src/gui/fleet_creation.py, in FleetBatch._checked`; `src/gui/main_window.py, in MainWindow._create_from_config`

```python
if not result.success:
    self._refuse(market, result.message)
elif result.warnings:
    self._refuse(market, WARNED_SEPARATOR.join(result.warnings))
else:
    from ..exchange.api_logger import get_api_log

    bot_id, refusal = self.window._create_from_config(
        config, self.model.exchange_id, get_api_log()
    )
```

When the batch ends with at least one bot made, the fleet file is written once.

Code: `src/gui/fleet_creation.py, in FleetBatch._finish`

While a batch is on its way, a press on +Fleet or +Bot opens nothing. It writes one line on the Trading Gate Activity pane instead. Close ends the batch. Each market not yet reached is named and is not made. Each bot already made stays.

Code: `src/gui/main_window.py, in MainWindow._held_preflight`; `src/gui/fleet_creation.py, in FleetBatch.end`

### The bot tables

Each exchange page has two bot tables: Scrumming Bots and Extractor Bots. On the Scrumming table, a press on a row shows that bot on the Indicator Voting Panel. A second press on the same row clears the panel. A press on a column label sorts by that column, and empty cells go to the bottom.

Code: `src/gui/main_tabs/bot_status_table_surface.py, in selection_after_press`; `src/gui/main_tabs/bot_status_table_surface.py, in order_statuses`

A press on an Extractor row only selects that bot for the command bar. While the hard breaker holds a bot, its Symbol cell turns red. The Symbol cell and the Fire button then name the hold in their mouse-over.

Code: `src/gui/react_exchange_tab.py, in ExchangeTabReact.select_extractor`; `src/gui/main_tabs/bot_status_table_surface.py, in held_tooltip`

The Extractor table draws its column labels, its selected row and its cells as the Scrumming table does, in both builds. A press on an Extractor column label sorts by that column. A second press turns the order around, and empty cells go to the bottom. Bot ID, Symbol, Trades, Pool and Liquid sort. A press on Mode, Fire or Detail changes nothing:

Code: `src/gui/main_tabs/extractor_bot_table_surface.py, in SORT_KIND_BY_COL`; `src/gui/main_tabs/extractor_bot_table_surface.py, in order_statuses`

```python
SORT_KIND_BY_COL = {
    COL_BOT_ID: SORT_KIND_TEXT,
    COL_SYMBOL: SORT_KIND_TEXT,
    COL_MODE: SORT_KIND_NONE,
    COL_TRADES: SORT_KIND_NUMBER,
    COL_POOL: SORT_KIND_NUMBER,
    COL_LIQUID: SORT_KIND_NUMBER,
    COL_FIRE: SORT_KIND_NONE,
    COL_DETAIL: SORT_KIND_NONE,
}
```

The columns of both tables line up with the edges of the main tabs, in both builds. When you move the vertical bar, the columns move with the tabs. The Scrumming table fills its row, with no empty space beside it. Its first seven columns take one tab place each. Ammo takes the places under Quint and History. Fire and Detail take the places under Status and Console, below +Exchange and +Bot.

Code: `src/gui/main_tabs/exchange_tab_surface.py, in filling_rights`; `src/gui/main_tabs/exchange_tab_surface.py, in venue_layout`

The Scrumming table runs to the frame line beside the vertical bar. When its rows are taller than the table, its scroll bar takes the right end of the place under Console. Detail then ends at the scroll bar's left edge. The Extractor table's eight columns take the first eight places.

Code: `src/gui/widgets/exchange_tab.py, in ExchangeTab._place_list`

In both tables, the first column starts on the first pixel inside the frame of the main tab book. That frame's line runs down from the first tab's left edge, so nothing lies between the line and the column. The Live page keeps no left margin, and in Qt the layer's tab book draws no left frame line. The last column of both tables draws its right rule in both builds. Each column gets a fixed width that ends on a tab edge:

Code: `src/gui/widgets/exchange_tab.py, in ExchangeTab._fix_columns`; `src/gui/web/exchange_tab.js, in TableSpace`

```python
left = table.viewport().mapTo(self.window(), QPoint(0, 0)).x()
header = table.horizontalHeader()
widths = spans(rights, left)[: table.columnCount()]
for column, width in enumerate(widths):
    header.setSectionResizeMode(column, QHeaderView.Fixed)
    table.setColumnWidth(column, max(1, int(width)))
for column in range(len(widths), table.columnCount()):
    header.setSectionResizeMode(column, QHeaderView.Stretch)
```

The Fire and Detail buttons fill their cells in both builds. Each button's border draws its column's lines, whatever look the Fire button takes. Where the Fire and Detail columns meet, the two borders touch. The rows keep their height. Each button reaches out over its cell's grid lines:

Code: `src/gui/widgets/bot_status_table.py, in GridLineButtonDelegate.updateEditorGeometry`; `src/gui/web/bot_status_table.js, in BodyCell`

```python
left = index.sibling(index.row(), index.column() - 1)
beside_widget = left.isValid() and view.indexWidget(left) is not None
reach_left = 0 if beside_widget else grid
rect = option.rect
editor.setGeometry(
    QRect(
        rect.x() - reach_left,
        rect.y(),
        rect.width() + reach_left + grid,
        editor.height(),
    )
)
```

Each figure in both tables shrinks its text as its digits grow, so the whole figure stays on one line in its cell. The figures are Value, Trades / Fills, Target, Target A15, Target A14 and Ammo, and the Extractor table's Trades, Pool and Liquid. A figure starts at its table's own text size. It steps down one pixel at a time, to 9 pixels at the least, and keeps 3 pixels clear of each cell edge. Both builds run the same rule. A figure still wider than its cell at 9 pixels draws on two lines in Qt, and ends with an ellipsis in React:

Code: `src/gui/main_tabs/bot_status_table_surface.py, in fitted_font_px`; `src/gui/main_tabs/bot_status_table_surface.py, in CELL_TEXT_PAD_PX`

```python
def fitted_font_px(width_at: Any, room_px: float, start_px: int) -> int:
    """The largest size from ``start_px`` down to ``CELL_MIN_FONT_PX`` whose ``width_at`` fits ``room_px``, else ``CELL_MIN_FONT_PX``."""
    if start_px <= CELL_MIN_FONT_PX:
        return start_px
    for size in range(start_px, CELL_MIN_FONT_PX, -1):
        if width_at(size) <= room_px:
            return size
    return CELL_MIN_FONT_PX
```

Every column label in the Scrumming table draws on one line, in both builds. The Trades column reads Trades / Fills, for the two figures it shows, and its mouse-over names both. The Current Position Value column reads Value:

Code: `src/gui/main_tabs/bot_status_table_surface.py, in COLUMN_LABELS`

```python
COLUMN_LABELS = (
    "Asset",
    "Symbol",
    "Value",
    TRADES_FILLS_WORDS,
```

The table lists what each Scrumming column shows.

Code: `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel`

| Scrumming Bots column | What it shows | Code |
| --- | --- | --- |
| Asset | The asset's logo, where one is kept, else its name. A press opens the asset's own website over https. An asset with no address opens nothing. | `src/gui/main_tabs/bot_status_table_surface.py, in organisation_address` |
| Symbol | The pair, coloured by the bot's state. A press opens the pair's chart on the exchange's website. | `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel._symbol_cell` |
| Value | The Current Position Value: the bot's units at a fresh exchange price. It is blank when the price is missing or more than 20 seconds old. An order reads the same limit, and no setting moves it. | `src/gui/main_tabs/table_cells_surface.py, in TableCellsModel.position_value_cell`; `src/core/price_age.py, in DEFAULT_PRICE_AGE_LIMIT_S` |
| Trades / Fills | The bot's trade count: its market's orders since the [History start date](08-tabs/history.md#the-history-start-date), from the stored trade record. Where the orders hold more fills, the fills follow a slash. A + follows while the market has had no whole read since launch. | `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel._write_row`; `src/exchange/history_store.py, in stats_figure` |
| Target | The balance the bot returns to: the grown Target, else the Target Balance. | `src/gui/main_tabs/bot_status_table_surface.py, in target_value` |
| Target A15, Target A14 | The Target counted in that coin, with its 24-hour drift. Blank when the bot's asset is that coin, a dash when the pair is not listed, and pending until the rate arrives. | `src/gui/main_tabs/table_cells_surface.py, in TableCellsModel.target_denom_cell` |
| Ammo | The distance from the Target, with no sign. Green above the Target, red below it, grey when the price is stale. It is the Current Position Value less the Target, from the same units. | `src/gui/main_tabs/table_cells_surface.py, in TableCellsModel.ammo_cell` |
| Fire | One press on one bot. [The Fire button](#the-fire-button) covers it. While the hard breaker holds the bot, a press is refused and nothing is kept, so press it again after Reset All Breakers. On a bot whose checks do not run, a press is refused the same way, so press it again after Start. A press the bot already reads as one that sends nothing is refused the same way, and the refusal says why. | `src/trading/bot_container.py, in BotManager.force_fire` |
| Fire, on an old price | When the price is past its age limit, the bot's check drops the press. Press it again once a fresh price is in. | `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_waits_for_price` |
| Detail button | Opens the bot's settings window and selects the row. | `src/gui/main_window.py, in MainWindow._on_bot_clicked` |
| Round header dots | Hide that column behind asterisks. A filled dot shows the column, and a hollow dot hides it. The three Target columns hide together, and so do Value and Ammo. | `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel.on_privacy_toggled` |

When the exchange confirms a fill, the units the Ammo cell reads move in the same step as the units Current Position Value prices. That holds on every fill path, so both cells show the fill in the same redraw.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._book_sale`

After a sale is booked, the bot reads the exchange once. Before that reading stands, the bot adds each fill of its own that the reading does not count yet.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.refresh_priced_figures_after_fill`

Only two reads can move the units the Ammo cell reads: the holdings audit and the start-up read. Each of them first adds the bot's own fills that the reading does not count yet. So a reading that still holds the units from before a sale cannot put the old figure back in the cell. Stop and Start leave the figure as it is. With no exchange price, the Ammo figure is marked stale.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._held_units`; `src/gui/main_tabs/table_cells_surface.py, in TableCellsModel.ammo_cell`

The bot keeps each fill it books in a list until a balance reading counts it, for up to 300 seconds. It saves the list with its state.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._note_uncounted_fill`

Each read of the coin's balance adds the newest fills that the reading does not count yet. These fills belong to this bot and to the other bots on the same coin at the same exchange. A reading that leaves fills out writes one VENUE BEHIND line on the bot log. The bot finds how many of the newest fills the reading leaves out:

Code: `src/trading/scrumming/reconciliation.py, in fills_left_out`; `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._units_caught_up`; `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._name_venue_behind`

```python
for left_out in range(len(units), -1, -1):
    gap = abs(reading + math.fsum(units[len(units) - left_out :]) - booked)
    if gap <= tolerance and (best is None or gap < best[0]):
        best = (gap, left_out)
```

The holdings audit and the start-up read hold back a reading that the fill of an open order can explain. They hold it until the order read reports that fill. So the order read books that fill once. They also hold back a reading that differs from the booked units while a fill on the coin is less than 300 seconds old.

Code: `src/trading/scrumming/reconciliation.py, in open_orders_explain`; `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._adoption_hold`

A hold keeps the holdings as booked and writes one ADOPTION HELD line on the bot log. The audit adopts at once a reading that neither a fill of the bot's own nor an unanswered send of another bot explains. It adopts a held reading after 300 seconds:

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._adoption_hold`; `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._emit_adoption_held`; `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._audit_holdings`

```python
if not open_orders_explain(reading, internal + siblings, moves, tolerance):
    self._venue_hold_since = 0.0
    return ""
if not self._venue_hold_since:
    self._venue_hold_since = now
if now - self._venue_hold_since >= FILL_COUNT_WAIT_S:
    return ""
```

Other bots can hold the same coin at the same exchange. Then the holdings audit and the start-up read compare the bot's booked units with this bot's share of the balance, not with the whole balance. The share is a range. Its low end takes off the units the other bots there hold, and the buys they sent with no answer yet. Its high end adds back every unit their unanswered sends may have moved.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._venue_share`

Where the booked units sit above the high end, the audit books the shortfall. Where they sit below the low end, the audit claims the surplus. A shortfall that no order explains goes to the first bot to audit, and so does such a surplus. Booked units inside the range stay as booked. So a buy or a sale that another bot sent with no answer yet waits for that bot's own audit to book it. Bots on another exchange never count:

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._audit_holdings`; `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._claimable_exchange_units`

```python
_drift_down = share.most <= internal_units
venue_units = share.most if _drift_down else share.least
drift_units = venue_units - internal_units
```

The start-up read sets the holdings to the high end of that share, but never above the booked units. Where that sits below the booked units, the next check runs the holdings audit before it decides.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._pull_exchange_state`

A bot that has never traded takes as its first position the units its exchange holds beyond what the other bots there hold.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_initialise`

When the exchange confirms a buy with Stack Mode on, the figures the fill settles are written first. The Trades count is one of them. The Stack Tranches open after them. So Trades moves in the same redraw as Current Position Value. The fill is announced once, after the Stack Tranches open, and the announcement names the ones it opened.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._book_then_ladder`

While a new bot's first buy waits, the mouse-over of its Symbol cell has one more line that names the hold. The line under the header of its Detail window names it too. An open Detail window reads it again at each check of the bot. The words change at the check where the hold changes. They clear at the check where the first buy goes out, where the position stops reading empty, or where the first buy reads made. The Symbol cell keeps its state colour:

Code: `src/gui/main_tabs/bot_status_table_surface.py, in symbol_tooltip`; `src/gui/main_tabs/bot_status_table_surface.py, in first_buy_line`

```python
held = held_tooltip(tooltip, status)
words = first_buy_hold_of(status)
if not words:
    return held
left = DESCRIPTION_WORD_LIMIT - len(held.split())
line = cause_fitted(FIRST_BUY_LINE_FORMAT, words, budget=left)
return fitted(held, TOOLTIP_LINE_GAP + line)
```

The table lists what each Extractor column shows.

Code: `src/gui/main_tabs/extractor_bot_table_surface.py, in ExtractorBotTableModel`

| Extractor Bots column | What it shows | Code |
| --- | --- | --- |
| Bot ID | The bot's id. | `src/gui/main_tabs/extractor_bot_table_surface.py, in row_values` |
| Symbol | The pool's Base Currency, with a coin mark. | `src/gui/main_tabs/extractor_bot_table_surface.py, in row_values` |
| Mode | The word extractor, coloured by the bot's state. | `src/gui/main_tabs/extractor_bot_table_surface.py, in row_values` |
| Trades | The bot's trade count. | `src/gui/main_tabs/extractor_bot_table_surface.py, in row_values` |
| Pool | The pool budget in dollars, from the bot's Chunk size setting. | `src/gui/main_tabs/extractor_bot_table_surface.py, in row_values` |
| Liquid | The share of the pool not in a position, in green, yellow or red. The mouse-over counts the positions. | `src/gui/main_tabs/extractor_bot_table_surface.py, in deployment_split` |
| Fire | Always off. Manual Fire sits on each position in the Detail window. | `src/gui/main_tabs/extractor_bot_table_surface.py, in buttons` |
| Detail button | Opens the bot's settings window. | `src/gui/main_window.py, in MainWindow._on_bot_clicked` |

### The Fire button

A press on Fire asks the bot to trade back to its Target at its next check, past the gates. A press does nothing while the distance sits inside 1% of the Target.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_manual_rebalance`; `src/trading/target_bands.py, in manual_fire_dust_band`

While the hard breaker holds a bot, a press queues nothing. The Trading Gate Activity pane names the breaker. The button reads Held, with a dotted border, and its mouse-over names the hold.

Code: `src/gui/main_tabs/bot_status_table_surface.py, in refused_fire`

A press is refused at once, with no fire sound and nothing queued, when the bot can already tell that it would send nothing. That happens in two cases. In the first, New Trading Rule 1 holds the side the press trades. In the second, a press that sells finds too few units above the Target, beyond the open sales this bot sent. Too few means none, or fewer than the exchange's minimum order. The Trading Gate Activity pane, the button's mouse-over and the trade line say why.

Code: `src/trading/bot_container.py, in BotManager.force_fire`; `src/trading/scrumming_bot.py, in ScrummingBot.manual_press_refusal`

A press that buys counts every open buy this bot sent, at any price. It buys the units below the Target, less those. It sends nothing while the exchange lists an open buy on the market that this bot did not send. It also sends nothing while that list cannot be read. The press then reads REFUSED, with why.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_manual_rebalance`

A press that buys spends the cash the exchange reports free. From that figure it takes off the orders sent and not answered yet, and the sale cash the exchange has not settled. No Fold Tranche's dollars and no wire credits count against it, this bot's or another bot's. A buy back to the Target is cut to that figure.

Code: `src/trading/container/order_watch.py, in OrderWatch.press_again`

A Fire on a Fold Tranche that the cash cannot cover is refused and keeps nothing. Its words ask you to press it again once the exchange reports the cash free. A press on a Fold Tranche whose fold still waits for the exchange's answer sends nothing and reads refused.

Code: `src/trading/container/order_watch.py, in PRESS_AGAIN_CASH`; `src/trading/bot_container.py, in BotContainer.guarded_place_order`

A press that sells takes the units above the Target, less every open sale this bot sent, at any price. Its open Stack Tranche orders count among those sales. The last check before the order leaves refuses the sale when a newer price shows that it would take the bot's units below the Target.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._resting_sales`; `src/trading/bot_container.py, in BotContainer.guarded_place_order`

A part of a press that the exchange leaves open counts as an open sale until one of four things happens. It fills, the exchange closes it, a Yes to a later press's question cancels it, or a read cancels it. [An order's path](#an-orders-path) sets out those steps. The exchange's unit count that a press checks leaves out the units other bots on that exchange hold.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._resting_sales`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_manual_rebalance`

Open Stack Tranche orders alone can leave a press that sells no units, or fewer than the exchange's minimum order. The button then reads No Trade, with a dotted border, and the mouse-over names the one with the highest price. With no open sale and no units above the Target, the mouse-over names that case. It reads "no units stand above the Target past the open sales this bot sent".

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._manual_sale_plan`

A press sends one order that fills at once. The table below names the order each market receives. An immediate-or-cancel limit order is priced from the exchange's own order book, read when the order is sent. A buy takes the offers and a sale takes the bids, from the best price on, until the prices read hold all its units. The exchange fills what it can at once and cancels the rest, so the press leaves no open order.

Code: `src/trading/bot_container.py, in BotContainer.guarded_place_order`; `src/trading/bot_container.py, in BotContainer._book_taker_price`

| Market | The order the exchange receives | Code |
| --- | --- | --- |
| A whole-unit spot buy on Binance, Bitget, Bybit, Coinbase, Gate, HTX, MEXC or Poloniex, whose market buy names a cash amount | An immediate-or-cancel limit buy in whole units. | `src/trading/scrumming/sizing.py, in whole_unit_buy_needs_limit` |
| Any other spot buy on those exchanges | A market buy of the cash its units cost at the exchange's last price. | `src/exchange/ccxt_connector.py, in CCXTConnector.prepare_order` |
| A market that takes no market order, such as Gemini and Interactive Brokers crypto | An immediate-or-cancel limit order of the same size. | `src/trading/scrumming/sizing.py, in market_replaces_market_order` |
| Every other market | A market order of the same size. | `src/trading/bot_container.py, in BotContainer.guarded_place_order` |

When the order book cannot be read, nothing goes out, and the press reads REFUSED, with why. A press on a US stock outside the regular trading session sends nothing. The press then reads REFUSED, the market is outside the venue's session.

Code: `src/trading/bot_container.py, in BotContainer._book_taker_price`; `src/trading/scrumming/sizing.py, in market_replaces_market_order`

Other orders that go at market follow the same table. They are Self-Destruct, the expiry close, detonation, the sale and the buy of a bot that trades invisible, and an Extractor's exit and buy. Each walks the book from the best price until the prices read hold its units:

Code: `src/trading/scrumming/sizing.py, in taker_limit_price`

```python
priced.sort(key=lambda level: level[0], reverse=side != SIDE_BUY)
held = 0.0
reached = priced[-1][0]
for price, size in priced:
    held += size
    if held >= wanted:
        reached = price
        break
return price_toward_side(reached, tick, side)
```

The Fire button's mouse-over starts with the newest press. It gives the time of the press and what became of it, in small letters: queued, sent, filled, held or refused. A refused press names its cause there, cut to fit the mouse-over's 20 words. The bot's Detail window shows the whole line under its header, with the outcome in capitals and why. Both builds show the same words. A held press names the earlier open order, its units and its price:

Code: `src/gui/main_tabs/bot_status_table_surface.py, in PRESS_LINE_FORMAT`; `src/gui/main_tabs/bot_status_table_surface.py, in press_tooltip`; `src/gui/main_tabs/bot_status_table_surface.py, in press_line`

```python
PRESS_LINE_FORMAT = "LAST FIRE PRESS {at}, {kind}: {words}."
```

When the bot has an earlier open order, a press asks first, in both builds. The order it asks about is an earlier press's order. Where none is open, it can be one of the open orders this bot sent on the press's side. That happens when those orders leave the press no units, or fewer than the exchange's minimum order. The box then names the one with the highest sale price or the lowest buy price. It never names an open Stack Tranche order:

Code: `src/trading/scrumming_bot.py, in ScrummingBot.press_covering_order`; `src/trading/bot_container.py, in BotContainer.order_holding_press`

```python
side = SIDE_BUY if buys else SIDE_SELL
at = as_finite_float(self.stats.current_price if price is None else price)
if self._target_trade_holder(buys, at or 0.0) is None:
    return None
return farthest_from_market(super()._open_orders_of(side), side)
```

Yes cancels that one order at the exchange, books what it filled, and sends this press at the bot's next check. The press then trades what the other open orders leave. No sends nothing, and the line reads HELD. A press that reaches the bot's check while such an order is open reads HELD too.

Code: `src/gui/main_window.py, in MainWindow._on_bot_fire`

Fire and Ammo use their colours in different ways. Ammo is green above the Target, and Fire is red to sell above the Target.

Code: `src/gui/main_tabs/table_cells_surface.py, in TERRITORY_COLORS`; `src/gui/main_tabs/bot_status_table_surface.py, in FIRE_STYLES`

The table lists each look of the Fire button.

Code: `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel._fire_button`

| What the button shows | What it means | Code |
| --- | --- | --- |
| Solid red, glowing | Above the Target, and the exchange answered the bot's order to sell back to the Target on its newest read. So the header counts the bot in TRADE NOW. A press sells what still stands above the Target, and the mouse-over says when nothing does. | `src/gui/main_tabs/bot_status_table_surface.py, in armed_fire` |
| Dashed red | Above the Target, and no order to sell went out on this read. A gate or a later check holds the sale, or the order went out on an earlier read. The mouse-over names any gate that holds the sale. For a refused sale it reads Auto-scrum refused, with the cause. A press sells anyway. | `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel._armed_fire` |
| Solid green, glowing | Below the Target, and the exchange answered the bot's order to buy back to the Target on its newest read. So the header counts the bot in TRADE NOW. A press buys what still stands below the Target, and the mouse-over says when nothing does. | `src/gui/main_tabs/bot_status_table_surface.py, in armed_fire` |
| Dashed green | Below the Target, and no order to buy went out on this read. A gate or a later check holds the buy, or the order went out on an earlier read. A press buys anyway. | `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel._armed_fire` |
| Dashed, red or green, on an old price | A press does not pass a price past its age limit. | `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_waits_for_price` |
| Muted, dashed, glowing | The Position Ceiling stops automatic buys. A press buys past it. | `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel._armed_fire` |
| Amber fill, amber text or red text | Parked at the Target: at the band, tracking or searching. A press does nothing. | `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel._armed_fire` |
| No Trade, dotted | A press will not act. The distance sits inside 1% of the Target, or the exchange disputes the bot's unit count. A press that sells also will not act while no units stand above the Target beyond the open sales this bot sent, or too few for the exchange's minimum order. The mouse-over names which. | `src/gui/main_tabs/bot_status_table_surface.py, in manual_fire_verdict` |
| Held, dotted | A press will not act. The hard breaker holds every order, and the mouse-over names the hold. | `src/gui/main_tabs/bot_status_table_surface.py, in manual_fire_verdict` |
| Grey, off | The bot is neither running nor paused. | `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel._fire_button` |

New Trading Rule 1 reads a press once, at the press, on the side the press trades. A press that sells while the forming candle is red is refused there. So is a press that buys while the candle is green. The button then reads No Trade, with a dotted border, and its mouse-over reads MANUAL FIRE WILL NOT ACT with the rule's words. A press the rule lets through is sent at the next check, whatever colour the candle turns before then.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.manual_press_refusal`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_manual_rebalance`

The open orders this bot sent can leave an automatic scrum or fold no units, or fewer than the exchange's minimum order. The Held by line of the Fire button's mouse-over then names one of those orders alone. It names the one with the highest sale price or the lowest buy price. The line gives its id, its side, its unfilled units and its price. The gate record and the bot log line name it in the same words, and both builds show the same words:

Code: `src/gui/main_tabs/bot_status_table_surface.py, in blockers_text`

```python
holds = open_order_holds(blockers)
if holds:
    return BLOCKERS_TIP_FORMAT.format(blockers=holds[0])
```

### An order and the age of its price

An order starts only on a price that is at most 20 seconds old. The age counts from the moment the exchange answered, whichever read brought the price. The bot's own read, the shared read and a price kept after a refused read all keep that moment. On Robinhood and on a broker, it is the moment the program read the answer.

Code: `src/exchange/data_pool.py, in TickerEntry.take`; `src/exchange/base.py, in Ticker`

Two clocks count the age, and the larger figure stands. So a computer clock that steps back cannot make a price look young.

Code: `src/core/price_age.py, in ReadMoment.age_s`

The bot reads the age when it decides, after each wait, and at the last moment before the order leaves. An order that waits behind other calls is read at its turn, and once more at its own request to the exchange.

Code: `src/exchange/ccxt_connector.py, in reads_hold_at_post`

Past the limit, the order does not start. Nothing is booked, spent or queued, and no error is counted. The bot's log reads HELD or PRICE WAIT, with the age and the limit, and the Fire button's mouse-over names the wait. The bot decides again at its next read of the price, which its Read Rate sets.

Code: `src/trading/bot_container.py, in BotContainer.order_refusal`

A bot whose pair is not quoted in dollars sizes its orders with the quote currency's dollar rate. That rate keeps the moment it was read, and the same limit holds the order.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.price_reads`

No setting moves the 20 second limit. The Current Position Value cell reads the same figure.

Code: `src/core/price_age.py, in DEFAULT_PRICE_AGE_LIMIT_S`

The table shows what each path does with a price past the limit.

Code: `src/core/price_age.py, in past_age_limit`

| Path | On a price past the limit | Code |
| --- | --- | --- |
| An order a check sends on its own | Not sent. | `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_waits_for_price` |
| Fire on a bot's row | Dropped by the check it asked for, and the Trading Gate Activity pane says to press it again. | `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_waits_for_price` |
| Fire on a queued Fold Tranche | Refused in words, and the tranche stays as it is. | `src/trading/scrumming_bot.py, in ScrummingBot._refuse_tranche_fire` |
| Self-Destruct, the expiry close | Sent at market, at any age. Where the market takes no market order, it goes as an immediate-or-cancel limit order, priced from the exchange's book read at the send. With no book read, nothing goes out. The close then tries again at the next check, and Self-Destruct reads failed and leaves the bot as it was. | `src/trading/bot_container.py, in BotContainer._book_taker_price` |
| The start handshake, the start-up pull, the holdings audit | No unit is adopted and no lot is booked at that price. The audit reads the price again first. Each says so and tries again. | `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._lot_price` |
| An Extractor's buy, exit and Fire | Held the same way. | `src/trading/extractor_bot.py, in ExtractorBot._fire_artillery` |
| A resend of an order with no answer | Waits, and keeps its id. | `src/exchange/idempotency.py, in IdempotencyLayer.withdraw_send` |
| A cancel | Always sent, because it carries no price. | `src/exchange/ccxt_connector.py, in CCXTConnector.cancel_order` |

### A sale and the venue's book spread

Before a sale goes out, the bot reads the exchange's best bid and best ask. The gap between them is the spread. The slippage check judges the spread against the tolerance of the asset's class.

Code: `src/core/execution_discipline.py, in verify_book_spread`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._judged_book_spread`

The class the check uses is the bot's class, the one its gate record names. Where the exchange records the market under the class the bot was created with, that class stands. Else it is the class the exchange recorded for the market. Else it is the class the bot was created with, and else crypto. No asset's name decides its class.

Code: `src/trading/bot_container.py, in BotContainer._asset_class`; `src/exchange/market_rules_store.py, in recorded_class`

Crypto tolerates a spread of 4% of the mid price, and stocks 2%. A class with no figure of its own tolerates 2%.

Code: `src/trading/scrumming/sizing.py, in class_tolerance`; `src/trading/scrumming/sizing.py, in SPREAD_TOLERANCE_BY_CLASS`

A saved bot whose settings name no class takes its exchange's class when the app restores it. That is stocks where the exchange's broker route serves stocks and none of its routes serves crypto. It is crypto on every other exchange.

Code: `src/exchange/api_access.py, in venue_class`

The table shows what the check does for each kind of sale.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._checked_sale`

| Sale | Order | What the check does | Code |
| --- | --- | --- | --- |
| A scrum, a distribution sale | A limit order at the bot's price, or a market order while the bot trades invisible. Where the exchange takes no market order, an immediate-or-cancel limit order. | Past the tolerance, the sale is not sent, and the log reads SELL CANCELED (VH). With no book read, the sale is held, and the log reads SELL HELD (no book spread). | `src/trading/scrumming/execution.py, in ExecutionEngineMixin._checked_sale` |
| A Fire press that sells | A market order, or an immediate-or-cancel limit order where the exchange takes no market order. | Past the tolerance, or with no book read, the press sends nothing. The log and the trade line read MANUAL FIRE WILL NOT ACT and say why. | `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_manual_rebalance` |
| Detonation, Self-Destruct, the expiry close | A market order, or an immediate-or-cancel limit order where the exchange takes no market order. | The log names the spread and the tolerance in a SPREAD line, or says no spread was read. The exit sells all the same. | `src/trading/scrumming/execution.py, in ExecutionEngineMixin._exit_spread_note` |

With no spread read, a scrum's check holds the sale:

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._checked_sale`

```python
judged = await self._counted_book_spread(price)
if judged.spread_pct is None:
    return SaleCheck(judged.status, None, SPREAD_UNREAD_REFUSAL)
```

A Stack Tranche sends no order of its own. The sale at its price is the scrum the gates call for, in the table's first row.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._open_fold_stack`

Each exchange's connection answers the book. An exchange reached through the exchange library answers its order book. Robinhood and each broker answer the best bid and ask of their quote, one level deep. A broker whose quote names no price answers no book, so a sale it would send is held.

Code: `src/stocks/broker_exchange.py, in BrokerExchange.get_orderbook`

Alpaca reads a crypto pair's quote and latest trade on its crypto data routes, at the location it names Alpaca US. It reads a stock's quote and latest trade on its stock data routes. A bot's price is the latest trade's price, and the bid and the ask are the quote's.

Code: `src/stocks/alpaca_connector.py, in AlpacaConnector.get_quote`

### A buy and the venue's book spread

Before a buy goes out, the bot reads the exchange's best bid and best ask too. The slippage check judges their spread against the same tolerance of the bot's class:

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._judged_book_spread`

```python
symbol = self.config.symbol
asset_class = self._asset_class(symbol)
tolerance = class_tolerance(asset_class)
kept, status, spread = verify_book_spread(
    price, await self._book_spread_pct(symbol), tolerance
)
```

The table shows what the check does for each kind of buy.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_buy`

| Buy | Order | What the check does | Code |
| --- | --- | --- | --- |
| A fold, an entry, a hedge buy, a Fire on a queued tranche | A limit order at the bot's price, or a market order while the bot trades invisible. Where the exchange takes no market order, an immediate-or-cancel limit order. | Past the tolerance, the buy is not sent, and the log reads BUY CANCELED (VH). With no book read, the buy goes out. | `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_buy` |
| A Fire press that buys | A market order, or an immediate-or-cancel limit order where the exchange takes no market order. | Past the tolerance, the press sends nothing. The log and the trade line read MANUAL FIRE WILL NOT ACT and say why. With no book read, the buy goes out. | `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_manual_rebalance` |

A refusal on either side names the class and the tolerance the check used. An example is "the venue book spread 5.0000% is past the crypto class tolerance of 4.00%". The same words show in the bot log, Trading Gate Activity, the gate log, the order log and the REFUSED trade line. They also show in the Fire button's mouse-over and the Detail window's LAST FIRE PRESS line. Each exit's SPREAD line names the same class and tolerance.

Code: `src/trading/scrumming/execution.py, in spread_refusal`; `src/trading/scrumming/execution.py, in SPREAD_PAST_TOLERANCE_FORMAT`

### An order's path

Every order a bot sends writes each step of its path to the order log. This holds on every venue, for an automatic order and for a Fire press. The order log is the file orders.log in the trade folder of the log folder.

Code: `src/trading/bot_container.py, in BotContainer.order_step`; `src/core/log_paths.py, in ORDER_LOG_NAME`

Each line names the step, the side and the market. It also names the order's id at the venue. Before the venue answers, it names the id the bot gave the order instead. A READ line reads many orders, so it names no single order.

Code: `src/trading/container/order_path.py, in step_line`; `src/trading/container/order_path.py, in STEP_LINE_FORMAT`

```python
STEP_LINE_FORMAT = "ORDER {step}: {head}: {words}."
```

The table lists each step and what its line says.

Code: `src/trading/container/order_path.py, in ORDER_STEPS`

| Step | What the line says | Code |
| --- | --- | --- |
| SENT | The order is about to leave for the venue. | `src/trading/bot_container.py, in BotContainer.guarded_place_order` |
| ANSWERED | The venue's answer: the order's status, the units it filled and their average price. An answer that is an error names the error. | `src/trading/bot_container.py, in BotContainer.guarded_place_order` |
| NO ANSWER | The call timed out or lost its connection. No order is known, so the bot keeps the order's id. The next send of the same decision reads the venue under that id. | `src/exchange/ccxt_connector.py, in send_unanswered` |
| OPEN | The venue holds the order open, with units not yet filled. | `src/trading/bot_container.py, in BotContainer._hold_resting_order` |
| FILLED | A fill the bot books: its units, its price and how it was booked. | `src/trading/bot_container.py, in BotContainer._announce_fill` |
| REFUSED | A check or the venue stopped the trade. The line names the cause. | `src/trading/bot_container.py, in BotContainer.refusal_step` |
| CANCEL SENT, CANCEL REFUSED | A cancel the bot sent, and whether the venue took it. | `src/trading/scrumming_bot.py, in ScrummingBot._cancel_at_venue`; `src/trading/bot_container.py, in BotContainer.cancel_resting_press` |
| CLOSED | The venue closed an open order the bot held. The line names what it filled. | `src/trading/bot_container.py, in BotContainer._retire_resting_order` |
| READ | A read of the venue's open orders that differs from the read before. It names each open order the read lists, each order the bot's record lacks, and each order the record holds that the read does not find. A read that fails names its error. | `src/trading/bot_container.py, in BotContainer._note_listing`; `src/trading/bot_container.py, in BotContainer._note_unread_listing` |
| RESTORED | An open order the bot takes back from its saved state when it starts. | `src/trading/bot_container.py, in BotContainer._import_resting_orders` |

A bot cancels an order it sent only when price stands outside the BB Tolerance zone on the order's side. For a sale that is the upper zone, and for a buy it is the lower zone. While price stands inside that zone, or while no band is read, the order stays open. A cancel that any check asks for then waits, and the bot log names the wait once, in a STAYS OPEN line. An order that a read found inside its zone is cancelled at the first read outside it. An order sent while price stood outside its zone stays until it fills, or until price enters its zone and leaves it again. A Yes to a Fire press's question cancels the one order it names, as [The Fire button](#the-fire-button) sets out.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._cancel_at_venue`; `src/trading/scrumming/sizing.py, in zone_cancel_wait`

```python
if in_zone is None:
    return ZONE_UNREAD
return ZONE_HOLDS_CANCEL if in_zone else ""
```

Each zone cancel of a scrum sale or a Fold buy counts one zone re-entry for that trade. The next order of the trade goes in one step nearer the far side of the book for each re-entry counted. A step is one third of the book spread the bot last read, in whole price steps, and never less than one price step. From the third re-entry on, the order stands at the far side: the best ask for a buy, and the best bid for a sale. With no spread read, the spread counts as one price step. With no price step published for the market, the order goes in at the last price.

Code: `src/trading/scrumming/reentry.py, in reentry_price`; `src/trading/scrumming_bot.py, in ScrummingBot._reentry_price`

```python
far = spread_steps(spread_frac, float(held), float(step))
each = -(-far // REENTRY_STEPS)
toward = 1 if side == SIDE_BUY else -1
for taken in range(min(reentries, REENTRY_STEPS), 0, -1):
    moved = float(held + toward * min(taken * each, far) * step)
```

The order re-zeroes the Target Delta at its own price. A sale sells the units above the Target Balance at its price, and a Fold buys the Target Delta read at its price. Where that price leaves no Target Delta to buy, the Fold goes in at the last price.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_calibrating_fold`; `src/trading/scrumming/reentry.py, in delta_at_price`

No step passes the Minimum Opposing Trade Distance line while that side holds one, and that line is never under two trading fees. No sale step goes under the average entry price raised by two trading fees. A step that would pass a line holds at the last step that does not. Where the first step would pass, the order goes in at the last price.

Code: `src/trading/scrumming/reentry.py, in reentry_bound`

```python
if side == SIDE_BUY:
    return fold_rebuy_price(pivot, distance_pct) if pivot > 0.0 else math.inf
floors = [0.0]
if pivot > 0.0:
    floors.append(opposing_sale_price(pivot, distance_pct))
if entry_price > 0.0:
    floors.append(opposing_sale_price(entry_price, ROUND_TRIP_FEES * fee_pct))
return max(floors)
```

A fill on a side sets that side's count back to zero. So does a read whose Target Delta no longer points to that side. The bot's saved state keeps the count, so a restored bot goes on from it. The CANCEL SENT line names the re-entry the trade's next order takes. The SENT line names how many price steps the order moved, or why it stayed at the last price.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._count_zone_cancel`; `src/trading/scrumming_bot.py, in ScrummingBot._end_reentry_trades`; `src/trading/scrumming/state_io.py, in StateSerializerMixin.import_scrumming_state`

Each order takes its own id, so the venue cannot hand back an order it has already answered. A lost send keeps its id for a retry of the same decision, at any size or price. The id stays until an order comes back for it, or until the holdings audit finds its units and books them. A send the venue refuses gives its id back, unless an earlier send under that id went unanswered. The log names each id as it ends.

Code: `src/exchange/idempotency.py, in IdempotencyLayer.derive_coid`; `src/exchange/idempotency.py, in IdempotencyLayer.withdraw_send`

A Manual Fire buy and a Fold buy re-zero the same Target Delta, so the two share one decision. While a send of either has no answer, the next buy of either goes out under the id of that send. The venue then answers with the earlier order and opens no second one. The earlier order books by its units.

Code: `src/trading/scrumming/sizing.py, in rezero_buy_decision`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._book_earlier_order`

The holdings audit books a lost Fold buy from the venue's own record of it, as it books a lost Manual Fire buy. That ends the id, so the next decision takes a new one.

Code: `src/trading/scrumming/sizing.py, in booked_at_audit`; `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._settle_lost_order`

When the venue answers a buy and its fill is not read yet, the buy stays an open buy of this bot. The next Fold buys only the Target Delta past that open buy. With hedging on, an open buy below the average entry price also holds its dollars of the hedging budget. The next Fold then spends only the budget left.

Code: `src/trading/scrumming/sizing.py, in hedge_held_usd`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_calibrating_fold`

A send counts as refused only where nothing can have reached the venue's book. That covers the venue's own no, a rate limit and a refused nonce. It also covers a send that the exchange library stops before the request, and a closed connection. A timeout, an unreachable venue, an unreadable answer and a plain venue error keep the id, because the order may be open at the venue.

Code: `src/exchange/ccxt_connector.py, in order_stayed_home`

A venue that refuses a used id answers with the earlier order, read by the id the bot gave it. Where that read fails, the id stays held. Each later try then reads that order and sends nothing.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector.place_order`; `src/trading/bot_container.py, in BotContainer.guarded_place_order`

A broker carries the same id in the field that its own order page names. Alpaca's answer carries the id back. The holdings audit reads the order of a lost send under that id, on Alpaca's own route. The other brokers publish no read by that id. The table names each broker's field and quotes its own order page.

Code: `src/stocks/broker_exchange.py, in BrokerExchange.place_order`; `src/stocks/alpaca_connector.py, in AlpacaConnector.get_order_by_client_id`

| Broker | The field | Its own order page | Code |
| --- | --- | --- | --- |
| Alpaca | `client_order_id` | "A unique identifier for the order. Automatically generated if not sent. (<= 128 characters)" | `src/stocks/alpaca_connector.py, in AlpacaConnector.place_order` |
| E\*TRADE | `clientOrderId`, the id's dash dropped | "This ID may be any value of 20 or less alphanumeric characters, but it must be unique within this account." | `src/stocks/etrade_connector.py, in client_order_id` |
| Interactive Brokers | `cOID` | "Client-configurable order identifier. The value must be unique for a 24 hour span." | `src/stocks/ibkr_connector.py, in order_body` |
| tastytrade | `external-identifier` | "External identifier for the order" | `src/stocks/tastytrade_connector.py, in order_body` |
| Webull | `client_order_id` | "Maximum length is 32 characters and must be unique per account." | `src/stocks/webull_connector.py, in client_order_id` |
| Robinhood, Schwab, Fidelity | none | The Robinhood route's fields hold no such name, and Schwab and Fidelity send no order. | `src/stocks/robinhood_broker.py, in ORDER_FIELD_NAMES`; `src/stocks/schwab_connector.py, in SchwabConnector.place_order`; `src/stocks/fidelity_connector.py, in FidelityConnector.place_order` |

A fold, or a Fire on a Fold Tranche, names the Fold Tranches it pays. An earlier order that comes back pays them by units. Another bot's audit leaves the units of this bot's unanswered buy alone. It also takes no shortfall that an unanswered sale of this bot may explain, so this bot's own audit books that sale.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._settle_lost_order`; `src/trading/container/aggregation.py, in FleetAggregationMixin.sum_sibling_tracked_units`; `src/trading/container/aggregation.py, in FleetAggregationMixin.sibling_unanswered_units`

A send that may have reached the venue, and brought no order back, writes ORDER LOST to the system log and the bot's log. The line names the decision and the id. While that id is held, an audit may read units past the book and book none of them as that order. That audit writes LOST ORDER UNMATCHED. When the id ends, LOST ORDER ENDED is written once. It names whether the venue answered a retry or the holdings audit booked the order, and how many audits met it unmatched first. Where the venue answered after one or more of those audits, the answer may hold units that an audit already took in. The next audit takes them out.

Code: `src/exchange/idempotency.py, in UnansweredSend.lost_line`; `src/exchange/idempotency.py, in UnansweredSend.ended_line`; `src/trading/bot_container.py, in BotContainer._audit_next_tick`

The fill a lost order books writes LOST ORDER SCRUM FILLED for a sale, and LOST ORDER FOLD FILLED for a buy. Each names the holdings audit as what booked it. A Manual Fire press writes MANUAL FIRE in that place.

Code: `src/trading/scrumming/execution.py, in fill_booker`

The venue's answer to that id first takes back what those audits moved on their own while the id was held. It takes back no more than the units the order filled. So the order books once, at the venue's price. A buy's units leave the reconciliation lots those audits wrote, newest first. A sale's units go back to every lot. The log writes LOST ORDER ANSWERED with the units.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._return_audit_adoption`

The holdings audit books a lost order only from the venue's own record of it, read by its id. Some venues, Coinbase among them, read an order only by the venue's own id. There the audit finds the order by the bot's id among that market's orders since the send. It books the order at its fill price, with the fee the venue charged. The record may not be read or found, may still be open, or may have moved other units. Then the audit books nothing as that order, and the id stays held.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._lost_order_read`

A refused trade names its cause in four places: the Fire button's mouse-over, Trading Gate Activity, the bot log and the gate log. The mouse-over of an automatic sale reads Auto-scrum refused, and of an automatic buy Auto-fold refused, each with the cause. On the gate row, the blocker carries the cause in brackets.

Code: `src/trading/gate_vocabulary.py, in refused_blocker`; `src/trading/gate_vocabulary.py, in REFUSED_BLOCKER_FORMAT`

```python
REFUSED_BLOCKER_FORMAT = "{label}({cause})"
```

A scrum or a fold that the gate chain arms, but that sends no order, writes one gate row. Its blocker names why. A fold's blocker reads below_interval(fold), fold-no-deficit, position-ceiling(fold-taper) or hedge-budget-spent(fold). It can also name the open order that holds the fold, or read fold-buy-refused with the cause in brackets. A scrum's blocker reads below-minimum(scrum), names the open order that holds it, or reads scrum-sale-refused with the cause in brackets. A fold that waits for the venue's minimum order reads below-minimum(fold).

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._record_fold_hold`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._record_scrum_hold`; `src/trading/gate_vocabulary.py, in FOLD_UNDER_INTERVAL`

An open order this bot sent can hold a scrum or a fold. It does so when the units left for the trade are none, or fewer than the venue's minimum order. The blocker then names that order: its id, its side, its unfilled units and its price. A scrum or a fold that an open order the bot did not send refuses names that order in the same words. A hold by an order this bot sent writes no REFUSED step, because nothing refused the trade. That order's own steps stand in the order log.

Code: `src/trading/gate_vocabulary.py, in open_order_hold`; `src/trading/gate_vocabulary.py, in OPEN_ORDER_HOLD_FORMAT`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_execute_scrum`

```python
OPEN_ORDER_HOLD_FORMAT = "open order {order_id}: {side} {units} at ${price}"
```

A refused Fire press writes a gate row of its own and one REFUSED trade line. Its mouse-over opens with the press time and the cause.

Code: `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._note_press_refusal_row`

A sale or a buy that the venue holds open with nothing filled is not refused. Its trade line reads PLACED and names that open order.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._note_unfilled_send`

A broker's refusal reads as a crypto venue's does. Two things read as a refusal. One is an answer that the broker's own documentation names a refusal. The other is an order that its connector stops before the order request goes out. Each reads REFUSED, with the cause, in all four places, and no ORDER LOST line follows. Any other answer keeps the send held, as a send with no answer does. The table names what reads as a refusal on each broker.

Code: `src/exchange/base.py, in answer_error`

| Broker | What reads as a refusal | Code |
| --- | --- | --- |
| Alpaca | Create Order answers 403 or 422. | `src/stocks/alpaca_connector.py, in ORDER_REFUSALS` |
| tastytrade | Submit Order answers 422. | `src/stocks/tastytrade_connector.py, in ORDER_REFUSALS` |
| E*TRADE | Place Order answers 400. | `src/stocks/etrade_connector.py, in ORDER_REFUSALS` |
| Interactive Brokers | The order route answers 400. | `src/stocks/ibkr_connector.py, in ORDER_REFUSALS` |
| Webull | The order route answers 401. | `src/stocks/webull_connector.py, in ORDER_REFUSALS` |
| Robinhood | HTTP 400, 401 or 403, a JSON-RPC request error, or a tool call that reports it failed. | `src/stocks/robinhood_broker.py, in ORDER_REFUSALS` |
| Schwab, Fidelity | Every order, before any request. Schwab serves its order fields only to a signed-in developer, and Fidelity publishes no order route. | `src/stocks/schwab_connector.py, in SchwabConnector.place_order`; `src/stocks/fidelity_connector.py, in FidelityConnector.place_order` |
| Every broker | Anything that stops the order while it is prepared, an E*TRADE preview with no preview id among them. | `src/stocks/broker_exchange.py, in BrokerExchange.place_order` |

Each read of the venue's open orders on the bot's market sets the Status tab's Active Buys and Active Sells from the venue's list. A read may find an order the bot's record lacks, or miss one the record holds. Then its READ line names each one on the bot log too.

Code: `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._take_listing`; `src/trading/bot_container.py, in BotContainer._note_listing`

The order log starts a new file at 50 MB and keeps five old files. An order the venue fills at once writes about 1.1 KB. A limit sale that waits open and then fills writes about 3 KB. A refusal writes one line of about 0.5 KB at most. A second refusal on the same side for the same cause writes nothing, until another step or another cause on that side comes first.

Code: `src/core/logging_engine.py, in NDJSONWriter`; `src/core/logging_engine.py, in LogManager.log_order_step`; `src/trading/bot_container.py, in BotContainer.refusal_step`

### A contract order's leverage and margin mode

Before a contract order goes out, the bot sets its leverage and its margin mode on that market, where the venue lets it choose them. It uses the venue's own call or order field, and then it sends the order. A spot order goes out with neither.

Code: `src/trading/container/config.py, in contract_margin`; `src/exchange/ccxt_connector.py, in CCXTConnector._run_contract_margin`

```python
leverage = (
    CONSERVATIVE_LEVERAGE
    if leverage_held(config)
    else stored_contract_leverage(config)
)
return ContractMargin(leverage=leverage, mode=stored_margin_mode(config))
```

The calls run on the first contract order of a market after the exchange connects, and again after either setting changes. An answer that the venue already holds the value counts as set.

Nothing is sent, and the order log names the cause, when any of these holds:

- The leverage is above the maximum the market publishes. Where the market publishes none, the venue's order page can set the maximum.
- Neither publishes a maximum, and the leverage is above 1x.
- No call, order field or venue setting is recorded for the venue's leverage and margin mode.
- The venue does not take the call.

A Gemini order carries no leverage, so the first two do not apply on Gemini.

When the venue refuses the order itself, the order log carries the venue's own words.

Code: `src/exchange/ccxt_connector.py, in contract_margin_refusal`; `src/exchange/ccxt_connector.py, in CCXTConnector.place_order`

| Venue | Margin mode | Leverage |
| --- | --- | --- |
| Coinbase | The order's margin_type. | The order's leverage. |
| Binance | Its Change Margin Type call. | Its Change Initial Leverage call. |
| Bybit | Its set-margin-mode call. | Its set-leverage call. |
| OKX | Its set-leverage call, and the order's tdMode. | Its set-leverage call. |
| Bitget | The marginMode on each order. | Its set-leverage call. |
| Gate | Its update-position-leverage call. Cross sends a leverage of 0 and a cross_leverage_limit. | The same call. |
| HTX | Its leverage call for the mode, and the order's margin mode. | The same call. A coin-margined order also names it as lever_rate. |
| Poloniex | Its set-leverage call, and the order's mgnMode. | Its set-leverage call. |
| Bitstamp | The order's margin_mode. | The order's leverage. |
| Crypto.com | The order's ISOLATED_MARGIN instruction. A cross order is refused. | The order's leverage. |
| KuCoin | The order's marginMode. | The order's leverage. A cross order sets its cross leverage by a call first. |
| Gemini | Gemini's own: the trading account's assets fund every position. The order names none. | Gemini's own account leverage, set under Manage accounts in Account Settings. The order names none. |
| Bitfinex | The margin mode of the Bitfinex wallet that holds the money. | The order's lev, on every contract order. Without it, Bitfinex uses 10x. |
| MEXC | Every contract order is refused, with the venue's reason. | Refused. |

Code: `src/exchange/ccxt_connector.py, in VENUE_ORDER_FORMS`

On Gemini and on Bitfinex, the bot sizes each order from its own money. So at 1x, the contracts it orders are worth no more than that money. A Gemini order's amount counts base units, so the bot reads no contract size for a Gemini market. The Bitfinex order page takes a lev of 1 to 100, so the Leverage box of a Bitfinex bot stops at 100x.

```
src/exchange/ccxt_connector.py, in account_margin
src/exchange/ccxt_connector.py, in bitfinex_margin
src/exchange/ccxt_connector.py, in venue_leverage_max
src/exchange/ccxt_connector.py, in market_rules
```

### A market's hours

Each market a bot trades carries a session, and the session sets the hours the market is open. One place answers for every session: whether the market is open at a moment, when it next opens, and when it next closes. The table names each session.

Code: `src/trading/scrumming/sizing.py, in session_open`; `src/trading/scrumming/sizing.py, in session_next_open`; `src/trading/scrumming/sizing.py, in session_next_close`

| Session | Open | Next open and next close | Where the hours come from | Code |
| --- | --- | --- | --- | --- |
| Continuous | At every moment. | None. The market does not close. | The venue's own words, for Alpaca's crypto and commodities, tastytrade's crypto and Webull's crypto. Also a Coinbase spot pair or perpetual, whose record holds no window. | `src/trading/scrumming/sizing.py, in CITED_VENUE_SESSIONS`; `src/exchange/ccxt_connector.py, in market_session` |
| US equity | 9:30 to 16:00 Eastern, Monday to Friday, and closed on an NYSE holiday. On an NYSE early-close day the market closes at 13:00, and the after-hours window at 17:00. | The next regular open and the next regular close. | NYSE's own calendar for 2026 to 2028, and ICE's notices for 2025. | `src/stocks/market_hours.py, in next_regular_open`; `src/stocks/market_hours.py, in US_MARKET_HOLIDAYS` |
| A dated contract | From the record's open time to its close time, and closed inside its maintenance span. | The record's open time, or the end of its maintenance, while still ahead. Then the start of its maintenance, or the record's close time. | The venue's product record. Coinbase is the venue whose record names these times. | `src/exchange/ccxt_connector.py, in market_session_window`; `src/exchange/ccxt_connector.py, in MARKET_RECORD_KEYS` |
| No session | Not known. | None. | Nothing names the hours. The futures sectors of five venues hold no session, because each venue sets the hours of each contract. Fidelity's crypto and metal desks hold none, because their hours fit neither session. | `src/trading/scrumming/sizing.py, in CITED_VENUE_SESSIONS` |

A moment that is not a number, or that is not finite, answers "not known". It is never read as open. The NYSE calendar runs to the end of 2028, so a holiday after that is not held.

Code: `src/trading/scrumming/sizing.py, in session_moment`; `src/stocks/market_hours.py, in US_MARKET_HOLIDAYS`

The order path reads this place at the last moment before an order leaves. A US equity order outside the regular session is held, and the next tick decides again. A paper order and a back-test order are held the same way. A bot does not sleep when its market closes.

Code: `src/trading/bot_container.py, in BotContainer.guarded_place_order`; `src/paper/paper_run.py, in apply_scrum`; `src/simulator/back_test.py, in apply_scrum`; `src/trading/scrumming/sizing.py, in outside_session`

```python
def outside_session(session: Optional[str], moment_s: Any) -> bool:
    """True only where ``session`` is ``SESSION_US_EQUITY`` and ``session_open``
    reads it closed at ``moment_s``; every other session holds nothing."""
    return session == SESSION_US_EQUITY and session_open(session, moment_s) is False
```

The table names the page each session's hours come from.

Code: `src/trading/scrumming/sizing.py, in CITED_VENUE_SESSIONS`

| Session | Source | Code |
| --- | --- | --- |
| US equity, 2026 to 2028 | https://www.nyse.com/markets/hours-calendars | `src/stocks/market_hours.py, in US_MARKET_HOLIDAYS` |
| US equity, 2025 | https://ir.theice.com/press/news-details/2022/NYSE-Group-Announces-2023-2024-and-2025-Holiday-and-Early-Closings-Calendar/default.aspx | `src/stocks/market_hours.py, in US_MARKET_HOLIDAYS` |
| US equity, the closure of 9 January 2025 | https://ir.theice.com/press/news-details/2024/The-New-York-Stock-Exchange-Will-Close-Markets-on-January-9-to-Honor-the-Passing-of-Former-President-Jimmy-Carter-on-National-Day-of-Mourning/default.aspx | `src/stocks/market_hours.py, in US_MARKET_HOLIDAYS` |
| A dated contract | https://docs.cdp.coinbase.com/api-reference/advanced-trade-api/rest-api/products/get-product | `src/exchange/ccxt_connector.py, in market_session_window` |
| Continuous, Alpaca crypto | https://docs.alpaca.markets/docs/crypto-trading | `src/trading/scrumming/sizing.py, in CITED_VENUE_SESSIONS` |
| Continuous, tastytrade crypto | https://tastytrade.com/crypto/ | `src/trading/scrumming/sizing.py, in CITED_VENUE_SESSIONS` |
| Continuous, Webull crypto | https://developer.webull.com/apis/docs/trade-api/crypto/ | `src/trading/scrumming/sizing.py, in CITED_VENUE_SESSIONS` |
| No session, Webull futures | https://developer.webull.com/apis/docs/trade-api/futures | `src/trading/scrumming/sizing.py, in CITED_VENUE_SESSIONS` |
| No session, E*TRADE futures | https://us.etrade.com/what-we-offer/investment-choices/futures | `src/trading/scrumming/sizing.py, in CITED_VENUE_SESSIONS` |

### The command bar

Each command acts on the selected row. With no row selected, it logs "Select a bot first." Hold SHIFT for the all-bots form.

Code: `src/gui/widgets/exchange_tab.py, in ExchangeTab._cmd`; `src/gui/main_tabs/exchange_tab_surface.py, in FLEET_COMMANDS`

Start, Pause, Stop, Restart and Delete each span two columns of the bot list. Each button stands on its columns' outer edges, with no gap between two buttons, in both builds. Start spans the first two tab places. Restart spans the seventh column and Ammo, which is three tab places. Delete spans Fire and Detail, the last two places. So the edge between Restart and Delete is the edge between the History and Status tabs.

Code: `src/gui/main_tabs/exchange_tab_surface.py, in venue_layout`; `src/gui/main_tabs/exchange_tab_surface.py, in filling_rights`

```python
COMMAND_RIGHTS: scrum[
    COMMAND_SPAN_COLUMNS - 1 : commands : COMMAND_SPAN_COLUMNS
],
```

| Button | What it does | Code |
| --- | --- | --- |
| Start | Connects to the exchange, then starts the bot. A bot whose exchange has no stored API keys is not started, as [A bot whose exchange has no keys](#a-bot-whose-exchange-has-no-keys) says. A bot keeps one tick loop in any state, so Start resumes the loop that a paused or errored bot already has. Start does not end a hard hold: the log names the breaker, and no RUNNING line is written. | `src/gui/main_window.py, in MainWindow._on_bot_command`; `src/trading/bot_container.py, in BotContainer.start`; `src/gui/main_window.py, in MainWindow._finish_start` |
| Pause, Stop | Pauses or stops the bot. A paused or stopped bot reads nothing and sends nothing on its own. A fill books at the first worked tick after Start. | `src/gui/main_window.py, in MainWindow._on_bot_command`; `src/trading/scrumming_bot.py, in ScrummingBot.tick_stop_reason` |
| Restart | Stops the bot, connects again and starts it. A bot whose exchange has no stored API keys is left as it is. | `src/gui/main_window.py, in MainWindow._on_bot_command` |
| Delete | Asks Yes or No first. Yes stops the bot and removes it. SHIFT changes nothing. | `src/gui/main_window.py, in MainWindow._on_bot_command`; `src/gui/main_tabs/exchange_tab_surface.py, in FLEET_COMMANDS` |
| SHIFT: Start All | Starts every idle or stopped bot, one at a time, with a progress window. Each bot gets up to 8 seconds to start, counted from its venue's answer, and the sequence waits 2 seconds before the next bot. A bot still not started is listed as timed out, and no bot is started a second time. A bot that a hard breaker holds is listed with its hold as soon as its venue answers. A bot whose exchange has no stored API keys is passed at once and listed as held: API Access Required. The window states these waits from the values the sequence reads, and its Cancel stops this run before its next bot. | `src/gui/main_window.py, in MainWindow.run_fleet_sequence`; `src/gui/main_tabs/start_all_progress_surface.py, in FLEET_SEQUENCE_VERIFY_TIMEOUT_S`; `src/gui/main_tabs/start_all_progress_surface.py, in FLEET_SEQUENCE_MIN_GAP_MS`; `src/gui/main_tabs/start_all_progress_surface.py, in SequenceRun`; `src/trading/container/config.py, in LIVE_FLEET_STATES` |
| SHIFT: Restart All | Restarts every bot the manager holds, one at a time. A bot whose exchange has no stored API keys is passed the same way. | `src/gui/main_window.py, in MainWindow.run_fleet_sequence`; `src/trading/container/config.py, in LIVE_FLEET_STATES` |
| SHIFT: Pause All, Stop All | Pause All takes every running bot, and Stop All takes every bot, on every exchange and class. | `src/gui/main_window.py, in MainWindow._global_bot_cmd`; `src/trading/bot_container.py, in BotManager.pause_all`; `src/trading/container/config.py, in LIVE_FLEET_STATES` |

Each button's mouse-over says what the button does to the selected bot, then which bots its SHIFT form takes. A SHIFT form and its words read one table, so the words change when the bots a form takes change. Pause reads "Pauses the selected bot. Hold SHIFT to pause every running bot, on every exchange and class." Delete reads "Deletes the selected bot. There is no all-bots form of Delete." The Paper and Sim tabs take their words from the same function.

Code: `src/gui/main_tabs/exchange_tab_surface.py, in command_tooltips`

The table holds the bot states that each SHIFT form takes. A form that the table leaves out takes every bot, in any state.

Code: `src/trading/container/config.py, in LIVE_FLEET_STATES`

```python
LIVE_FLEET_STATES = {
    "start": (BotState.IDLE, BotState.STOPPED),
    "pause": (BotState.RUNNING,),
}
```

Each command that reaches the handler writes one BOT COMMAND line to the system log. The line names the command, the route it came by, the branch that runs and the venue. The route reads the React Live page command bar, the Live tab command bar on the Qt build, or the fleet sequence. The fleet sequence runs at launch, and on Start All and Restart All. A command that no branch answers, or a bot the manager does not hold, writes BOT COMMAND WITH NO BRANCH.

Code: `src/gui/main_window.py, in MainWindow._on_bot_command`; `src/gui/main_tabs/exchange_tab_surface.py, in bot_command_line`

On the React build, the Live page then writes LIVE PAGE COMMAND. The line names the command, SHIFT, the venue and what the page did with the press. The press went to the bot handler or to the fleet handler, or was refused with no bot highlighted. A press that no venue page holds, or that has no handler, writes LIVE PAGE COMMAND DROPPED.

Code: `src/gui/react_trading_tab.py, in TradingTabReact.run_press`; `src/gui/main_tabs/exchange_tab_surface.py, in COMMAND_OUTCOMES`; `src/gui/main_tabs/exchange_tab_surface.py, in BOT_COMMAND_BRANCHES`

```python
#: Each command ``MainWindow._on_bot_command`` runs a branch for, keyed as it dispatches.
BOT_COMMAND_BRANCHES = (
    START_COMMAND,
    PAUSE_COMMAND,
    STOP_COMMAND,
    RESTART_COMMAND,
    DELETE_COMMAND,
    ADJUST_STACK_COMMAND,
)
NO_BRANCH = ""

#: The route each caller of ``MainWindow._on_bot_command`` names itself by.
REACT_LIVE_COMMAND_ROUTE = "the React Live page command bar"
LIVE_COMMAND_BAR_ROUTE = "the Live tab command bar"
FLEET_SEQUENCE_ROUTE = "the fleet sequence"
```

### A start that waits for its venue

A Start, a Restart, Start All, Restart All and the start at launch ask the venue away from the window's own thread. The window, its heartbeat and every running bot go on while the venue answers.

Code: `src/gui/main_window.py, in MainWindow._begin_venue_start`; `src/gui/main_window.py, in MainWindow._run_venue_start`

The connect loads the market list on the venue's own worker, and all of its tries end inside 307.2 seconds. The account read comes from the shared balance read where that read holds the bot's coins. Otherwise it comes from one read of its own. Each of these calls ends inside its own time limit. A venue that does not answer in time ends the start in its failure line, with the reason. Start All counts its 8 seconds for a bot from the moment the venue answers. While a bot waits, the progress window shows it as starting, and the sequence starts no other bot.

Code: `src/exchange/ccxt_connector.py, in CONNECT_LIMIT_SEC`; `src/gui/main_window.py, in MainWindow._connect_exchange_for_bot`; `src/gui/main_window.py, in MainWindow.run_fleet_sequence`

A second Start of a bot that waits writes one line and starts nothing. Pause, Stop, Restart, Delete, a fleet lock, a venue removal and a window close each end a start that waits. The line names the reason, nothing starts, and the next Start asks the venue again.

Code: `src/gui/main_window.py, in MainWindow._end_venue_starts`; `src/gui/main_window.py, in START_ON_WAY_FORMAT`

```python
START_ON_WAY_FORMAT = "Bot {bot_id} is already starting: it waits for {venue}."
#: The status line ``_end_venue_starts`` writes for each start it ends.
START_ENDED_FORMAT = (
    "Bot {bot_id}: its start waited for {venue} and ended: {reason}. "
    "Nothing was started."
)
```

### One running bot per coin on each exchange

A coin runs at most one bot on one exchange. The same market on another exchange can run a bot of its own. A Scrumming bot's coin is its target asset. An Extractor's coin is its base currency, and an Extractor is set beside other Extractors only, so it never blocks the Scrumming bot it sits beside.

Code: `src/trading/coin_holder.py, in running_holder`; `src/trading/coin_holder.py, in coin_bot`

A bot runs its coin from Start until Stop. So a paused bot, an errored bot, a cooling bot and a starting bot each run their coin, and so does a bot whose Start waits for its venue. Each of them goes back to running with no new Start.

Code: `src/trading/coin_holder.py, in HOLDING_STATES`

```python
HOLDING_STATES = frozenset(
    state.value for state in BotState if state not in LIVE_FLEET_STATES["start"]
)
```

Create Bot's Finish, +Fleet's Create and an adopt from the Inspector make no bot on a coin that another bot runs on that exchange. Start, Restart, Start All, Restart All and the start at launch start no such bot. The check runs at the press and again when the venue has answered.

Code: `src/gui/main_window.py, in MainWindow._coin_held`; `src/gui/main_window.py, in MainWindow._create_from_config`; `src/gui/main_window.py, in MainWindow._finish_start`

Each refusal writes one line on the Trading Gate Activity and one in the log. One pop-up lists every refusal of the press. The line names the press, the refused bot's market and exchange, and the running bot's market and id.

Code: `src/trading/coin_holder.py, in REFUSED_FORMAT`; `src/gui/widgets/coin_held_box.py, in CoinHeldBox`

```python
REFUSED_FORMAT = (
    "{path} refused {market} on {exchange}: {held_market} already runs on "
    "{exchange} as bot {held_id}."
)
```

The Start All window lists a refused bot as held, with the line as its hold, and goes on to the next bot. Paper and the Simulator refuse the same way, as [the Paper page](08-tabs/paper-trader.md#one-running-paper-bot-per-coin-on-each-exchange) and [the Sim page](08-tabs/simulator.md#one-running-sim-bot-per-coin-on-each-exchange) say.

Code: `src/gui/main_window.py, in MainWindow.run_fleet_sequence`

### A bot whose exchange has no keys

A bot waits when Settings holds no API keys for its exchange. The check reads the same stored fields that a Start reads.

Code: `src/exchange/api_access.py, in api_access_required`

```python
def api_access_required(settings: Any, exchange_id: Any, sector: Any = "") -> bool:
    """True where ``settings`` holds no ``exchange_id`` entry or leaves a ``start_key_fields`` field empty."""
    entry = settings.get_exchange(exchange_id) if settings is not None else None
    if not entry:
        return True
    return not all(entry.get(name) for name in start_key_fields(exchange_id, sector))
```

A waiting bot stays Idle. A press of its own Start or Restart writes one Trading Gate Activity line and opens no window. Start All, Restart All and the start at launch pass the bot at once. The progress window lists it as held: API Access Required, and the next bot starts.

Code: `src/gui/main_window.py, in MainWindow._on_bot_command`; `src/gui/main_window.py, in API_ACCESS_LINE_FORMAT`; `src/gui/main_window.py, in MainWindow.run_fleet_sequence`

Each exchange that a saved bot names gets its own sub-tab, so a waiting bot is always on a screen. The API ACCESS REQUIRED line on that sub-tab counts the bots that wait. An imported fleet brings no keys. So each of its exchanges that Settings does not already hold shows this line until its keys are saved.

Code: `src/gui/main_tabs/exchange_tab_surface.py, in access_wait_words`; `src/gui/main_window.py, in MainWindow._sync_exchange_tabs`

Saving an exchange's keys offers to start the bots that waited on it. The Settings window notes the waiting bots when it opens. When it closes after a save that gives their exchange keys, a box asks "Start the waiting bots?" The box names each bot on that exchange that waited with API Access Required. It names no bot on another exchange, and no running or paused bot. A save that leaves no bot waiting shows no box.

Code: `src/gui/main_window.py, in MainWindow._offer_released_starts`; `src/gui/main_tabs/exchange_tab_surface.py, in access_offer_words`

The box has two buttons. Start runs the named bots through the Start All sequence, one at a time, with its progress window. Not now starts none, and the bots stay Idle until Start or Start All. Each answer writes one Trading Gate Activity line. With either answer the API ACCESS REQUIRED line is gone, because the exchange now has keys.

Code: `src/gui/main_window.py, in MainWindow._offer_released_starts`; `src/exchange/api_access.py, in released_bots`

```python
def released_bots(
    waited: dict[str, list[str]], statuses: Iterable[dict], settings: Any
) -> dict[str, list[str]]:
    """Each exchange in ``waited`` to its bots that ``statuses`` still holds outside ``active_states`` and ``waiting_bots`` no longer names."""
    held = list(statuses)
    active = active_states()
    idle = {
        str(one.get("bot_id") or "") for one in held if one.get("state") not in active
    }
    still = waiting_bots(held, settings)
    released: dict[str, list[str]] = {}
    for venue, ids in waited.items():
        ready = [bid for bid in ids if bid in idle and bid not in still.get(venue, ())]
        if ready:
            released[venue] = ready
    return released
```

### The bars between the panes

The window opens maximized. Three bars divide the Live tab, and a drag moves each one. Each bar scales its two sizes to its own length, so each bar opens at the same share on a screen of any size. Nothing stores a bar's place, so each launch opens on these sizes again. The table names where each bar opens.

Code: `main.py, in main`; `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._build_trading_tab`

| Bar | Where it opens | What follows it | Code |
| --- | --- | --- | --- |
| Vertical bar, between the bot pane and the voting panel | The bot pane and the voting panel open at 949 to 566. The bot pane never draws narrower than 792 pixels, the width of the main tabs at their narrowest. In the React build, the voting panel keeps the width of the TA-IVP header's three parts side by side only where the bot pane's 792 pixels leave room for it. | The main tabs. | `src/gui/main_tabs/trading_tab_surface.py, in LIVE_TOP_SPLITTER_SIZES_PX`; `src/gui/main_tabs/main_window_surface.py, in NARROWEST_TAB_SPAN_PX`; `src/gui/web/trading_tab.js, in Splitter`; `src/gui/main_tab_book.py, in HandleEdgeFollower`; `src/gui/react_trading_tab.py, in TradingTabReact.show_bot_pane_edge` |
| Bar above the Trading Gate Activity and API logs | The panes above and below it open at 558 to 115. | Nothing else moves. | `src/gui/main_tabs/trading_tab_surface.py, in LIVE_MAIN_SPLITTER_SIZES_PX` |
| Bar between the two logs | Half to each log. | Nothing else moves. | `src/gui/main_tabs/trading_tab_surface.py, in LOG_SPLITTER_SIZES_PX` |

### The two log panes

| Control | What it does | Code |
| --- | --- | --- |
| Trading Gate Activity | Shows the bots' lines with their times, the gate lights and the system messages. The pane keeps the newest 5,000 entries and drops the oldest. | `src/gui/widgets/status_log.py, in StatusLog`; `src/gui/main_tabs/status_log_surface.py, in MAX_BLOCKS` |
| Pause Console | Holds new entries until Resume Console. It holds up to 2,000 entries, and when it is full it drops the newest. | `src/gui/widgets/status_log.py, in StatusLog.log`; `src/gui/main_tabs/status_log_surface.py, in StatusLogModel` |
| API Interaction Log | Shows one entry for each exchange call. Each entry takes two to seven lines, and each line wraps inside the pane. The pane keeps the newest 2,000 of those lines, so it holds between 285 and 1,000 entries. | `src/gui/main_tabs/main_window_surface.py, in api_event_block`; `src/gui/main_tabs/trading_tab_surface.py, in API_LOG_MAX_BLOCKS` |
| Pause API Log | Holds new entries until Resume API Log. It holds up to 2,000 entries, and when it is full it drops the oldest. | `src/gui/main_window.py, in MainWindow._on_api_event`; `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._build_trading_tab` |

Each pane's header row holds the pane's title at the left and its Pause button at the right. The title takes all the width between them, so no empty band sits between the title and the button. The Live and Paper tabs draw the row the same way, in both builds.

Code: `src/gui/main_tabs/trading_tab.py, in log_header_row`; `src/gui/web/trading_tab.js, in PaneLabel`

#### The stage word

A bot writes its trade lines to its bot log, and the Trading Gate Activity pane draws them. A trade line carries a stage after the pair, and the pane paints the line in the colour of that stage. A stage the colour table does not name paints in the error colour.

Code: `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._emit_trade_notification`; `src/gui/main_tabs/status_log_surface.py, in STAGE_COLORS`

```python
STAGE_COLORS = (
    ("FILLED", ds.SUCCESS),
    ("PLACED", ds.WARNING),
    ("SENT", ds.PRIMARY),
    ("REFUSED", ds.ERROR),
)
STAGE_DEFAULT_COLOR = ds.ERROR
```

| Stage | What the bot did | Code |
| --- | --- | --- |
| SENT | An order is about to reach the venue. | `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._emit_trade_notification` |
| PLACED | The venue holds the order open with nothing filled. | `src/trading/scrumming/execution.py, in ExecutionEngineMixin._note_unfilled_send` |
| FILLED | The venue reported the fill. | `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._emit_trade_notification` |
| REFUSED | A check stopped the trade, or the venue filled none of it. | `src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._emit_trade_notification` |

#### One line per reason per candle

The tick reads every gate on every pass, many times inside one candle. So each refusal line and each state line asks one guard before it writes. The guard answers yes on the first call for a reason, and when no candle is known. It answers yes on a candle other than the one the last call saw. It also answers yes once the price moves a tenth of a percent from the price the last call carried.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._refusal_is_new`; `src/trading/scrumming/execution.py, in REFUSAL_HOLD_MOVE_FRACTION`

```python
if held is None or bar <= 0.0:
    return True
held_bar, held_px = held
if held_bar != bar or held_px <= 0.0 or px <= 0.0:
    return True
return abs(px - held_px) / held_px >= REFUSAL_HOLD_MOVE_FRACTION
```

The guard holds back only the line. The gate refuses on the same inputs at the same threshold, so a bot that sits in a refusal stays visible. Each new candle writes the line once more, and a price move inside a candle writes it on the next pass.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._refusal_is_new`

Some lines keep their own count of passes instead of asking the guard. FOLD HOLD (Position Ceiling), INITIAL ENTRY BLOCKED and AT TARGET write once every 60 passes. HOLD SCRUM SUMMARY writes once every 50 passes. While Fold Tranches are queued, FOLD DIAG blocked writes when the fold chain's blockers change, and FOLD DIAG state writes once every 100 passes. FOLD DIAG levels writes once every 500 passes while no Fold Tranche prices its buy at or above the price. HEDGE REBALANCE and HEDGE BUDGET each follow a booked fill, so each writes once for that fill.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.tick`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_initial_entry`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_fold_diagnostics`; `src/trading/scrumming_bot.py, in ScrummingBot._book_hedge_budget`; `src/trading/scrumming_bot.py, in ScrummingBot._book_hedge_fill`

Each settled piece of a scrum writes one STACK TRANCHE SPENT BY THE SCRUM line on the bot log for each Stack Tranche it spends. The line names that Stack Tranche's index.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._spend_rungs_by_sale`

#### The state lines

Seven lines report the tick's state instead of a verdict, and each asks the same guard. A key that carried a moving reading would be new on every pass. So no key carries a price, a confidence, a delta or a band position. Each key is a fixed prefix plus the state the line names, so a change of that state writes the line at once.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._refusal_is_new`

| Line | Key | Values it can take | Code |
| --- | --- | --- | --- |
| DELTA | `state_delta_<pos\|neg>` | 2 | `src/trading/scrumming_bot.py, in ScrummingBot.tick` |
| READ | `state_read` | 1 | `src/trading/scrumming_bot.py, in ScrummingBot.tick` |
| TA VOTE | `state_ta_vote_<direction>` | 3 | `src/trading/scrumming_bot.py, in ScrummingBot.tick` |
| ZONE TIMING | `state_zone_timing_<SCRUM\|FOLD>_<deeper\|slipping>` | 4 | `src/trading/scrumming_bot.py, in ScrummingBot.tick` |
| LATE TURN | `state_late_turn_<scrum\|fold>` | 2 | `src/trading/scrumming_bot.py, in ScrummingBot.tick` |
| BULLSEYE FOLD | `state_bullseye_fold_<fires\|racing\|gate>` | 2, plus one for each fold gate | `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_bullseye_notices` |
| BULLSEYE SCRUM | `state_bullseye_scrum_<fires\|gate>` | 1, plus one for each scrum gate | `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_bullseye_notices` |

The tick writes the first five. The two BULLSEYE lines report a read at or past the live band. Each names the chain armed to fire, the band racing past its normal pace, or the gate that holds the trade. A scrum writes no racing line, because no band-pace gate holds a scrum. A side whose band price was touched writes no ZONE TIMING line.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.tick`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_bullseye_notices`

A parked bot writes its state once, then nothing until something moves. The ta.voting event that the Indicator Voting Panel reads is not held back. It comes on every pass and carries a silence budget. The bot log has no entry there, and so no silence budget, so a quiet pass raises no fault.

Code: `src/core/emit_contracts.py, in CONTRACTS`

#### The API Interaction Log lines

Each exchange call writes one API Interaction Log entry. Its reason names what the call feeds and why it is asked now, in the form `fetch_open_orders <market> for <what it feeds>; asked now because <the cause>`. A call that no caller named reads "no caller named what this read feeds or why it is asked now".

Code: `src/exchange/api_logger.py, in why_now`; `src/exchange/api_logger.py, in UNNAMED_CAUSE`

```python
if cause is None:
    return f"{what}; {UNNAMED_CAUSE}"
return f"{what} for {cause.feeds}; asked now because {cause.because}"
```

#### The candle lines

A bot past its interval whose vote cannot read writes one Trading Gate Activity line that says why. A failed candle fetch writes its error. A short answer writes the count of candles the read holds and the intervals they cover. A market listed or recorded fewer than 30 intervals ago waits, and its line says so.

Code: `src/trading/candle_feed.py, in FeedRead.line`

```python
if self.error:
    return (
        f"TA NOT READ: the {frame} candle fetch failed ({self.error}). "
        f"No vote and no trade until a fetch answers."
    )
```

A failed fetch names the venue, its error in plain words, since when, and the next read. A market whose reads fail while the venue answers other markets waits 30 seconds at first. The wait doubles, up to 300 seconds, while its fetches keep failing. While every market's candle reads on the venue fail, one read tests the venue every 30 seconds. Its first answer ends every market's wait.

Code: `src/trading/candle_feed.py, in FeedRead.line`; `src/exchange/data_pool.py, in MarketDataPool._candle_wait`

A venue candle that a read cannot use does not stop the read. The read names that candle once, by its open time, and goes on. A candle with no volume keeps its prices for the vote and the band. A candle whose prices do not read counts as an interval with no trade. No later read tries the same copy again, and a new copy from the venue takes its place. This adds no call to the venue.

Code: `src/trading/candle_feed.py, in CandleRepairs.read`; `src/trading/candle_feed.py, in BAD_CANDLE_KEPT_FORMAT`

```python
BAD_CANDLE_KEPT_FORMAT: str = (
    "TA CANDLE WITHOUT VOLUME: the venue's {frame} candle at {at} UTC came back "
    "with {reason}. The vote reads its prices, and the volume indicators read the "
    "candles after it. No read tries this copy again, and a new copy from the "
    "venue takes its place."
)
```

The market's next candle fetch asks the venue once more for a candle that a read could not use. That fetch runs anyway, after the next candle opens, and its window reaches back past the bad candle's open time. So the new ask adds no call. A copy that comes back bad again is never asked for again, because each later window starts after it.

Code: `src/exchange/data_pool.py, in CacheEntry.next_window`

```python
if self.bad_settled_ms:
    first_ms = max(self.bad_settled_ms) + period_ms
```

On every venue the platform trades, a candle field that the venue left out or left blank reaches the read as no number. The exchange library's own parser does this for the venues it serves, and one shared reader does it for the brokers. Robinhood's candles come from its minute record, which writes no blank field. Two candle paths take no start time: Gemini's candles and every broker's bars. There the venue may send a known-bad candle again, and the platform drops it before the store.

Code: `src/stocks/broker_base.py, in published_figure`; `src/stocks/broker_exchange.py, in BrokerExchange.get_ohlcv`

Alpaca reads a crypto pair's candles on its crypto data route, and a stock's candles on its stock data route. The table names each venue's candle sizes and how a bad candle is asked for again.

Code: `src/stocks/alpaca_connector.py, in bars_path`

| Venue | Candle sizes | Refresh of a bad candle | Code |
| --- | --- | --- | --- |
| Coinbase, Binance, Kraken, KuCoin, Bybit, OKX, OKX US, Gate, Bitget, HTX, MEXC, Bitfinex, Poloniex, Bitstamp, Crypto.com | Each venue's own list. Coinbase's nine sizes include 4h. A size outside the exchange library's map is refused before any request. | The window starts after a known-bad candle. | `src/exchange/ccxt_connector.py, in CCXTConnector.get_ohlcv`; `src/exchange/data_pool.py, in CacheEntry.next_window` |
| Gemini | 1m, 5m, 15m, 30m, 1h, 6h, 1d | The venue sends its whole set, and the parser drops the known-bad candle. | `src/exchange/timeframes.py, in available_timeframes` |
| Robinhood | 1m, 5m, 15m, 30m, 1h, 2h, 4h, 6h, 12h and 1d, built with no request from the minute record of Robinhood's best price, as [Robinhood's candles](#robinhoods-candles) sets out. | None: the record writes no bad candle. | `src/exchange/timeframes.py, in RECORDED_TIMEFRAMES` |
| Alpaca, IBKR, Webull | Each broker's own words in its record: Alpaca all eleven, IBKR 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d and 1w, and Webull nine. A size outside the record is refused before any request. | The bar count ends before a known-bad candle while no market close lies after it. | `src/stocks/broker_exchange.py, in BrokerExchange.get_ohlcv`; `src/exchange/timeframes.py, in VENUE_CANDLE_WORDS` |
| Robinhood stocks | Every size, its name sent to the route as spelled. | The bar count ends before a known-bad candle while no market close lies after it. | `src/stocks/robinhood_broker.py, in RobinhoodMcpBroker.get_bars` |
| E*TRADE, Schwab, Tastytrade | None: each record is empty, so every size is refused before any request. | None. | `src/exchange/timeframes.py, in VENUE_CANDLE_WORDS` |
| Fidelity | None: the connector answers no bar. | None. | `src/stocks/fidelity_connector.py, in FidelityConnector.get_bars` |

#### Robinhood's candles

Robinhood publishes no candle path, so the platform builds a Robinhood bot's candles from Robinhood's own prices. Each price read of a Robinhood market keeps the midpoint of its best bid and best ask. The last read in each UTC minute is that minute's price. The record sends no request of its own. A running bot reads its price at each 5-second block, and the record takes its minutes from those reads.

Code: `src/exchange/price_minutes.py, in PriceMinutes.note`

A candle's open, high, low and close are the first, highest, lowest and last minute price inside its span. Its volume is 0, because Robinhood's price record carries no volume, so the Volume voter never reads. A span with no minute price has no candle. A read for a number of candles answers the spans that end at the current one. So after a stop longer than that window, a Robinhood bot's vote waits until it holds 30 candles again.

Code: `src/exchange/price_minutes.py, in PriceMinutes.candles`

The record keeps one file per market, in the price_minutes folder inside the trade folder of the log tree. A restart reads the file back and goes on. The first read after one or more minutes with no answered read writes one PRICE RECORD GAP line. The line names the market and the missing minutes, and no other venue fills them. Each market keeps its newest 432,000 minutes, which is the 300 daily candles one read asks for. The record rewrites its file with them once it holds a day more.

Code: `src/core/log_paths.py, in get_price_minutes_dir`; `src/exchange/price_minutes.py, in RECORD_SPAN_S`

```python
#: Seconds of recorded minutes one market keeps: ``READ_CANDLES`` candles of ``LARGEST_SIZE``.
RECORD_SPAN_S = READ_CANDLES * TF_SECONDS[LARGEST_SIZE]
```

### The Indicator Voting Panel on this tab

![The Indicator Voting Panel, at the right of the Trading tab.](p27-i1.png)

The voting panel sits at the right of the Trading tab. Each indicator's formula is on [the Indicators page](07-indicators.md). The table lists each control of the panel.

Code: `src/gui/indicator_panel.py, in IndicatorVotingPanel._setup_ui`

| Control | What it does | Code |
| --- | --- | --- |
| Title | Reads TA-IVP at 15 pixels, centred in the room left of the Timing row. Text wider than its part wraps onto another line. On the React Sim page the two layer buttons share the title's room, and the vertical bar stops where they and the title fit whole. | `src/gui/main_tabs/indicator_panel_surface.py, in header_spans`; `src/gui/widgets/header_parts.py, in HeaderParts`; `src/gui/web/sim_trading_tab.js, in contentFloor` |
| Timing row | Shows the phase that the selected bot's last read stands in, with its bar and its percent, on one line, as [The Timing row](#the-timing-row) sets out. Its mouse-over also gives the zone timing's line, boost and waiting bar, and the vote and its confidence, as figures. After a switch of bot, the row reads no reading yet until that bot's next refresh. | `src/gui/main_tabs/indicator_panel_surface.py, in timing_payload`; `src/gui/main_tabs/indicator_panel_surface.py, in TIMING_TOOLTIP_FORMAT` |
| Bot selector | Picks the bot whose votes draw. It lists every Scrumming bot, on every class. Each entry is the bot's pair alone, with no bot id. Where two bots trade one pair, the later ones read the pair with #2, #3 and on, in the order the bot list holds them. On Live that is the order the bots were added. Each entry sits centred in its field, in the closed selector and in the open list, in both builds. The closed selector draws no drop-down arrow in either build. | `src/gui/indicator_panel.py, in IndicatorVotingPanel.update_bot_list`; `src/gui/main_tabs/indicator_panel_surface.py, in selector_labels`; `src/gui/main_tabs/indicator_panel_surface.py, in SELECTOR_TEXT_ALIGNMENT` |
| Previous, next | Step the selector one bot, and stop at each end. | `src/gui/indicator_panel.py, in IndicatorVotingPanel._step_bot` |
| Staleness label | An amber line that names the stored votes and their age, or the cause when no votes exist. | `src/gui/indicator_panel.py, in IndicatorVotingPanel.show_no_data` |
| Rate strip | The two base coins' prices in dollars, their small units per dollar and per cent, and the source. | `src/gui/indicator_panel.py, in IndicatorVotingPanel.update_currency_rates` |
| Privacy dot | Masks the selector text. The votes stay visible. | `src/gui/indicator_panel.py, in IndicatorVotingPanel._apply_privacy_mask` |
| TF column | One row per timeframe: the bot's own, plus its phantoms', shortest first. | `src/gui/main_tabs/indicator_panel_surface.py, in timeframe_rows` |
| Twelve voter columns | BB, VTX, MACD, SRsi, Ichi, Vol, Sling, ADX, STrd, ZSc, KER and RSI. Each cell shows the vote's direction and confidence. ADX, ZSc and KER show their raw readings instead. A cell's mouse-over shows its vote, then the readings that fit within twenty words. | `src/gui/main_tabs/indicator_panel_surface.py, in indicator_cell_text`; `src/gui/main_tabs/indicator_panel_surface.py, in indicator_cell_tooltip` |
| Net | The bullish votes' strength less the bearish votes' strength, for that row. A vote's strength is its confidence times its weight. | `src/gui/main_tabs/indicator_panel_surface.py, in net_cell`; `src/trading/ta_engine.py, in VotingEngine._aggregate` |
| Comp | The bot's own Net joined with the Net of each higher timeframe that a phantom watches. The bot's own row counts by its timeframe's rank. Each higher row counts by its rank times its confidence, and a row under 30% confidence is left out. A phantom at the same or a lower timeframe is left out and named in the cell's mouse-over. Phantom rows show a dash. | `src/gui/main_tabs/indicator_panel_surface.py, in comp_cell`; `src/gui/main_window.py, in MainWindow._refresh_dashboard` |
| Conf | A painted bar over the agreement percentage. The percentage is the size of Net as a share of the weight of every voter that voted, at most 100%. The bar spans the cell and fills the percent the figure prints, in the figure's colour. A row with no vote draws no bar. | `src/gui/main_tabs/indicator_panel_surface.py, in conf_cell`; `src/trading/ta_engine.py, in VotingEngine._aggregate` |
| Bars | One bar per voter, and one pillar each for Net, Comp and Conf, for the first timeframe the panel lists. | `src/gui/main_tabs/indicator_panel_surface.py, in collated_pillars` |
| Locks line | Reads No active timeframe locks. Nothing creates a lock, so the line stays as it is. | `src/gui/indicator_panel.py, in IndicatorVotingPanel._setup_ui`; `src/trading/phantom_balance.py, in TimeframeCoordinator.get_active_locks` |

The votes are the selected bot's own read at its TA timeframe, made at the top of each worked tick. A bot whose last candle fetch failed shows its stored votes with their age, and the staleness label names the fetch's error. A bot whose market holds fewer than 30 intervals names the intervals it holds, as the Trading Gate Activity line does.

Code: `src/gui/main_window.py, in MainWindow._ivp_empty_state_cause`

```python
feed = getattr(bot, "ta_feed", None)
feed_cause, feed_detail = feed.cause() if feed is not None else ("", {})
if feed_cause:
    detail.update(feed_detail)
    detail["symbol"] = getattr(bot.config, "symbol", "") or ""
    return feed_cause, detail
```

Inside a zone, the zone timing reads each indicator's early reversal reading. Vortex, MACD, Stochastic RSI and ADX each have one. At the upper band, a vote that still reads up but shows an early turn counts as a vote down. At the lower band the mirror holds: a vote that still reads down but shows an early turn counts as a vote up. The voter columns, Net and Comp keep each indicator's own vote. The one exception is the MACD's colour change. Every vote reads it, so the MACD cell shows that turn.

Code: `src/trading/vote_boost.py, in radar_signals`; `src/trading/vote_boost.py, in colour_turn_signals`; `src/trading/vote_boost.py, in zone_state`

While a venue refuses candle reads, the staleness label names the venue, its error in plain words and since when. It also says that reads resume on their own. Once the venue answers again, each bot whose read the refusal held reads at the next 5-second block. So its votes refresh within seconds.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._candle_reads_resume`

```python
pool = self._data_pool
if pool is None or not getattr(self.ta_feed, "error", ""):
    return False
ta_tf = self.config.ta_timeframe or "1h"
return pool.candles_resumed(self.config.exchange_id, symbol, ta_tf)
```

#### The Timing row

The Timing row names the phase that the bot's last read stands in, in the strategy's terms: MOTD + BBEx, Zone Approach or Zone Travel. It shows the phase's name, one bar and the percent, on one line. The bar takes the width that its third of the header leaves.

Code: `src/trading/zone_phase.py, in zone_phase`; `src/gui/main_tabs/indicator_panel_surface.py, in timing_payload`

The bar fills exactly the percent the figure prints, so 13% fills 13% of the bar. A phase not yet reached reads 99% at most. The bar's colour reads the one colour scale at its percent. It is white at 0% and red from 1% to 10%. It is orange at 30%, yellow at 50% and green at 70%. It is blue from 90% to 100%.

Code: `src/gui/main_tabs/indicator_panel_surface.py, in timing_bar_reading`; `src/gui/main_tabs/indicator_panel_surface.py, in timing_share`

```python
def timing_share(bar: dict) -> Optional[float]:
    """``bar``'s share at its printed whole percent: 1 once ``reached``, else at most ``TIMING_UNREACHED_CEILING`` percent; None while unreadable."""
    if bar.get("reached") is True:
        return gradient.FULL_SHARE
    read = gradient.bar_reading(gradient.TIMING_BAR, bar.get("share"))
    if not read.readable:
        return None
    percent = min(TIMING_UNREACHED_CEILING, gradient.whole(read.share * PERCENT_SCALE))
    return percent / PERCENT_SCALE
```

The table names where each phase starts and ends.

Code: `src/trading/zone_phase.py, in zone_phase`

| Phase | 0% | 100% | Code |
| --- | --- | --- | --- |
| MOTD + BBEx | The previous Scrum or Fold's price. | The Minimum Opposing Trade Distance from that price, when the next re-zero opposes the previous trade. Its BB Extension counts where the local band lies past that distance. When the next re-zero does not oppose it, the Scrumming Interval. | `src/trading/zone_phase.py, in zone_phase` |
| Zone Approach | The end of MOTD + BBEx, or the band's midline for a bot that knows no previous Scrum or Fold. | The zone's edge, where BB Tolerance first reads the zone. | `src/trading/zone_phase.py, in meter_anchor` |
| Zone Travel | The zone's edge. | The band price, touched or breached. A wick inside the forming candle counts. | `src/trading/zone_phase.py, in zone_phase` |

The row measures from the previous Scrum or Fold, on Live, Paper and Sim alike. MOTD + BBEx ends on the same read on which the Minimum Opposing Trade Distance and the Scrumming Interval let the trade through. So Zone Travel reads only once both are met, and a band contact reads Zone Travel 100%.

Code: `src/trading/zone_phase.py, in zone_phase`

A save may hold no previous Scrum or Fold price. A bot restored from it takes the fill price of the last Scrum or Fold its save names. It never takes the price of a later hedge, DIST sale or detonation. A bot that knows no previous Scrum or Fold starts at Zone Approach until its next Scrum or Fold. That is a new bot, or a restored one whose save names none. Where the zone's edge falls inside MOTD + BBEx, the Zone Approach bar does not show.

Code: `src/trading/scrumming/state_io.py, in restored_opposing_fill`; `src/trading/zone_phase.py, in meter_anchor`

Inside the zone, the mouse-over adds what the read did, in full words. A read that waits says waiting, and that the vote reads deeper. A read that trades says trade now, or late turn. A read that a gate holds names that gate in full, such as held by Minimum Opposing Trade Distance. A read whose gate chain fired with no answered order reads held by a check after the gate chain. The words read trade now or late turn only while the bot's ZONE count reads TRADE NOW. The header's count and the solid Fire button read the same way. Outside a phase, the row itself shows short words in place of the phase, such as outside the zone, or trade now.

Code: `src/gui/main_tabs/indicator_panel_surface.py, in timing_words`; `src/gui/main_tabs/indicator_panel_surface.py, in counted_state`

At the band, a fold that a large candle holds reads held by the band moving past its normal pace, a large candle. A scrum at the upper band is never held by band pace, because band pace holds only a fold.

Code: `src/gui/main_tabs/indicator_panel_surface.py, in HOLD_WORDS`; `src/gui/main_tabs/indicator_panel_surface.py, in ZONE_GATE_WORDS`

The row shows the phase that the bot's ZONE count stands on. So a read that tests no zone shows the phase the header kept. So does a read under the Scrumming Interval that keeps a bot in WAITING. A bot that the header counts in OUTSIDE never reads waiting, and a bot that is not running never reads trade now. The mouse-over opens with the side and the full words. An example is Scrum Zone Travel, from the zone's edge to the band, held by Minimum Opposing Trade Distance. Then it gives each bar's percent.

Code: `src/gui/main_tabs/indicator_panel_surface.py, in timing_reading`; `src/gui/main_tabs/indicator_panel_surface.py, in timing_payload`

Before a new bot's first buy, the row reads the first buy's own test of the lower zone. A racing band can hold a first buy, as it holds a later fold. The mouse-over then reads held by the band moving past its normal pace, a large candle. A trade that New Trading Rule 1 holds names Rule 1 as its hold. The mouse-over names the rule and the candle colour that holds the side. It reads no sale while the candle is red, and no buy while the candle is green.

Code: `src/gui/main_tabs/indicator_panel_surface.py, in ZONE_GATE_WORDS`

#### The panel header

The TA-IVP header lines up with the panels above it, in both builds, on the Live, Paper and Sim tabs. Those pages keep no right margin, and the main tab book draws no right frame line. So the panel's right edge meets the Market Sector square's right edge.

Code: `src/gui/main_tabs/trading_tab_surface.py, in CONTAINER_MARGINS_PX`; `src/gui/main_tab_book.py, in MAIN_PANE_STYLE`

The window hands each panel the square's left and right edges, as [The asset class group](#the-asset-class-group) shows. The privacy dot sits left of the square, 2 pixels from the left arrow. On Paper and Sim, the Bot: label takes the left arrow's place. The Timing row keeps its size, a third of the header. The title draws at 15 pixels, centred in the room left of the Timing row.

Code: `src/gui/main_tabs/indicator_panel_surface.py, in header_spans`

The title and the Timing row stand as far left as makes the gap after the title's words equal to the gap before the dot. The room that the title's words, the Timing row and their two 2-pixel gaps leave splits into three even pieces. One piece sits on each side of the title's words, and one before the dot.

Code: `src/gui/main_tabs/indicator_panel_surface.py, in header_spans`

Where the header leaves no such room, the Timing row ends 2 pixels left of the dot. Each React page places the three parts by the same rule.

Code: `src/gui/main_tabs/indicator_panel_surface.py, in header_spans`; `src/gui/web/indicator_panel.js, in headerSpans`

The selector part sits under the Market Sector square only while the square, the privacy dot and a 2-pixel gap lie wholly over the header. Where they do not, each build lays the header out as it does with no anchors. That happens when a 1024-pixel screen holds the window and the square sits past the window's right edge. Where the panel is narrower than the three parts side by side, the React page then stacks them in one column. So the selector and its arrows stay in view. Qt gives each part an even share.

Code: `src/gui/main_tabs/indicator_panel_surface.py, in square_over_header`

```python
def square_over_header(
    width_px: float, anchors: dict[str, float], lead_px: float = 0
) -> bool:
    """True while ``anchors`` put the sector square, ``lead_px`` and a gap wholly over a header ``width_px`` wide."""
    return (
        anchors["left_x"] - CONTAINER_SPACING_PX - lead_px >= HEADER_MARGINS_PX[0]
        and anchors["right_x"] <= width_px + HEADER_ANCHOR_SLACK_PX
    )
```

The selector is as tall as the Privacy Mode button, 27 pixels, and sits centred in the header's height. Each arrow is 14 pixels wide: its 10-pixel glyph, a 1-pixel border and 1 pixel clear on each side. The selector shows the chosen pair on one line at 10 pixels, or at 9 pixels where the pair needs 9 to fit. A pair still too wide at 9 pixels wraps onto a second line inside the selector. Each build measures the words in its own font, and one function decides the size. The Timing row keeps 10 pixels.

Code: `src/gui/main_tabs/indicator_panel_surface.py, in selector_text_px`; `src/gui/main_tabs/indicator_panel_surface.py, in SELECTOR_ARROW_WIDTH_PX`; `src/gui/main_tabs/indicator_panel_surface.py, in SELECTOR_HEIGHT_PX`

The header is as tall as its tallest part, with 2 pixels above and below. On Live and Paper, and on every React page, that part is the 27-pixel selector. On the Qt Sim page it is the pair of layer buttons. Text wider than its part does not make the header taller.

Code: `src/gui/widgets/header_parts.py, in AnchoredParts.sizeHint`

In the Qt build, the header lays out and draws again only when its words, its size or its text size change. A refresh that brings the words and the size the header already shows asks for no layout and no redraw. So with nothing changing, the window's main thread waits idle.

Code: `src/gui/widgets/header_parts.py, in WrappedComboBox.set_text_px`; `src/gui/widgets/zone_timing_row.py, in ZoneTimingRow.draw`

#### The bars

Every bar takes its colour from the one colour scale. The scale has five equal fifths: red, orange, yellow, green and blue, from bottom to top. Each colour is pure only at the middle of its fifth. Red is pure at a tenth, orange at three tenths and yellow at a half. Green is pure at seven tenths, and blue at nine tenths.

Code: `src/gui/bar_gradient.py, in GRADIENT_STOPS`

Between two middles, the colour blends in a straight line. Below the red middle it stays red, and above the blue middle it stays blue. A bar whose value is exactly 0 is white.

Code: `src/gui/bar_gradient.py, in gradient_rgb`; `src/gui/bar_gradient.py, in ZERO_COLOR`

A voter's bar reads the signed vote. So a strong bearish vote is red, a weak vote is yellow, a neutral vote is white, and a strong bullish vote is blue. The Net and Comp pillars each take the scale's colour at their share. The Conf pillar fills the confidence, and the Conf cell's bar fills the percent its figure prints. Both read the signed vote, as a voter's bar does. Each voter, Net, Comp and Conf figure draws in its own bar's colour. A reading the panel cannot read draws an empty bar and a grey figure.

Code: `src/gui/bar_gradient.py, in bar_reading`

Each voter's bar, and the Net and Comp pillars, start from a centre line across the middle of their space. This holds in both builds, on Live, Paper and Sim. A bullish reading fills up from the line, and a bearish one fills down. The fill is the reading's share of half the space, to the nearest whole pixel. So a full reading reaches the top or the bottom edge. A reading of 0 draws no fill, so its white shows in its figure alone, and a neutral vote reads 0. A reading under half a pixel draws no fill. The arrow inside a voter's bar keeps its direction. The Timing bar, the Conf pillar and the Conf cell's bar fill from their base.

Code: `src/gui/main_tabs/indicator_panel_surface.py, in fill_edges_px`

```python
line = base_px - gradient.fill_px(line_share, base_px - top_px)
read = as_finite_float(signed)
lean = (
    REFUSED_READING if read is None else _clamped(read, SPAN_LOWEST, SPAN_HIGHEST)
)
if lean > 0.0:
    return line - gradient.fill_px(lean, line - top_px), line
if lean < 0.0:
    return line, line + gradient.fill_px(-lean, base_px - line)
return line, line
```

A voter's space runs from its baseline up to the top dotted line. Each mini-table holds only the timeframe rows it shows, one or two. So the bar graph under a bot with one timeframe takes the room of a second row. The dotted lines mark the top edge of each fifth of the scale. They sit at a fifth, two fifths, three fifths and four fifths of the space, and at its top.

Code: `src/gui/main_tabs/indicator_panel_surface.py, in table_height_px`; `src/gui/main_tabs/indicator_panel_surface.py, in BARS_GRID_FRACTIONS`

The desktop shell, the Electron front end, draws the same Live page script as the React tab.

Code: `src/gui/react_trading_tab.py, in PANEL_MODULE`; `desktop/renderer/module_manifest.js`

![The Trading tab in the Electron shell](../audits/2026-09-07_units/trading_tab_electron.png)

## How to use the Bot Wizard

The wizard's title reads Create Auto Trader. [Converting the Interface to React](08-tabs.md#converting-the-interface-to-react) names the class each build draws. If the React wizard does not load, the program draws the Qt wizard.

Code: `src/gui/main_window.py, in MainWindow._create_bot`; `src/gui/bot_wizard.py, in BotCreationWizard`; `src/gui/main_tabs/bot_wizard_surface.py, in WINDOW_TITLE`

### The walk through the wizard

| Step | What it does | Code |
| --- | --- | --- |
| Scrumming order | The pages run Trading Mode, Select Asset Pair, Trading Parameters, Phantom Bots, then Finish. | `src/gui/bot_wizard.py, in BotCreationWizard.nextId`; `src/gui/main_tabs/bot_wizard_surface.py, in SCRUMMING_ROUTE` |
| Extractor order | The pages run Trading Mode, Extractor Pool, Trading Parameters, then Finish. | `src/gui/bot_wizard.py, in BotCreationWizard.nextId`; `src/gui/main_tabs/bot_wizard_surface.py, in EXTRACTOR_ROUTE` |
| Back, Next, Cancel | Back goes one page back and keeps your entries. Cancel closes the wizard and makes no bot. | `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.go_back` |
| Finish | Closes the wizard. The program makes the bot after the checks below. The new bot waits, IDLE, until you press Start. | `src/gui/main_window.py, in MainWindow._create_bot`; `src/gui/main_window.py, in MainWindow._create_from_config` |
| A market no bot can trade | Finish keeps the wizard open. It names why no built bot variant can trade that market. | `src/gui/bot_wizard.py, in BotCreationWizard.accept` |
| Pre-flight check | This check runs for a Scrumming bot only, after Finish. A missing venue, a missing market or a failed market read stops creation. A failed price read does not stop it. An inactive market asks Yes or No. So does a Target Balance under 3 times the venue's minimum order cost. The check runs away from the window's own thread, and the status bar says what it waits for. If no answer comes in 332.2 seconds, creation stops as a failed market read. A second +Bot press while it waits writes one line. If you close the window while it waits, no bot is made. +Fleet runs the same market check on each market of a batch, from one market read. | `src/gui/preflight_check.py, in check_symbol`; `src/gui/preflight_check.py, in market_check`; `src/gui/venue_wait.py, in VENUE_ASK_LIMIT_SEC`; `src/gui/main_window.py, in MainWindow._end_preflight` |
| Parent check | This check runs for an Extractor only, after Finish. It stops creation unless exactly one Scrumming bot holds the base currency. | `src/gui/main_window.py, in MainWindow._refuse_extractor_without_parent` |

### Trading Mode page

| Class | What it offers | Code |
| --- | --- | --- |
| Crypto | Two rows: Scrumming, ticked, and Base Currency Extractor (Multi-Target). | `src/gui/main_tabs/bot_wizard_surface.py, in mode_offer` |
| Stock, Commodities, Forex, Indices, Futures / Perps | One ticked row: that class's own Scrumming variant, such as Stock Scrumming. The Extractor is not offered. | `src/gui/main_tabs/bot_wizard_surface.py, in mode_offer`; `src/trading/bot_variants.py, in EXTRACTOR_SECTORS` |
| Every class | A line under the Scrumming row lists each Scrumming variant the class offers. Crypto lists Scrumming alone. Each of the other five lists its own variant, then Whole Unit Scrumming. | `src/gui/main_tabs/bot_wizard_surface.py, in variants_line` |

A variant comes from the order rules of its class, and it stays in that class. One function names the variants each class offers. The Trading Mode page and the Select Asset Pair page read it in Live, Paper and the Simulator, in both builds.

Code: `src/trading/bot_variants.py, in sector_offers`

```python
named = str(sector or "")
held = SECTOR_VARIANTS.get(named)
if held is None:
    return ()
offered = [held]
if named in WHOLE_UNIT_SECTORS:
    offered.append(VARIANT_WHOLE_UNIT)
if named in EXTRACTOR_SECTORS:
    offered.append(VARIANT_EXTRACTOR)
return tuple(offered)
```

Whole Unit Scrumming is offered in the five classes that have a venue whose published order rule takes whole units only. Crypto does not offer it. The Paper and Simulator pages open on the class the square of their own tab holds. If you press another class on the Select Asset Pair page and then press Back, the Trading Mode page lists the variants of that class.

Code: `src/trading/bot_variants.py, in WHOLE_UNIT_SECTORS`; `src/gui/pick_grid.py, in SectorModePage.offer`

### Select Asset Pair page

The page asks in grids, one under the other: Exchange, Sector, Sub-sector, Base Currency and Target Asset. Each grid draws its entries as the Exchange Status grid of the Settings window draws its venues. Each row holds four buttons, and each page holds 16. While a grid fills more than one page, a Page 1 of 2 button shows under it. A press on that button shows the next page, and a press on the last page shows the first again. One function lays out every grid, the Exchange Status grid among them. The Qt pages keep each pick in a drop-down that they do not show, as the Settings window keeps its venue list, and draw the grids from it.

Code: `src/gui/main_tabs/settings_dialog_surface.py, in grid_cells`; `src/gui/main_tabs/bot_wizard_surface.py, in asset_grid`; `src/gui/pick_grid.py, in PickGrid`

```python
held = max(int(count or 0), 0)
first = venue_page_offset(page, grid_page_count(held))
shown = min(VENUE_PAGE_HOLDS, max(held - first, 0))
return tuple((first + at, venue_cell(at, shown)) for at in range(shown))
```

| Grid | What it does | Code |
| --- | --- | --- |
| Exchange | Lists the stored venues that serve the class, and only those whose API is active. A venue is active while the venue answered its last authenticated call, the state the Exchange Status grid colours green. The grid changes with no press when a venue connects or drops, because the page follows the file that records each venue's state. If the picked venue drops, the page moves to the first active venue. With no active venue, the grid says so. When you press a venue, the page lists the markets [the market record](#the-market-record) holds for that venue in that class. It does this in both builds, and it asks the venue nothing. The Qt build reads the record away from the window's thread. Its status line says what it waits for, and Next waits until the rows arrive. | `src/gui/main_tabs/bot_wizard_surface.py, in exchange_grid_entries`; `src/gui/main_tabs/bot_wizard_surface.py, in venue_active`; `src/gui/pick_grid.py, in VenueStateWatch`; `src/gui/main_tabs/bot_wizard_surface.py, in recorded_market_rows` |
| Sector | Lists the classes the picked venue serves, and opens on the class the square holds. A press lists the markets of that class, and the bot is saved under it. Live reads the markets of each class from the market record. | `src/gui/main_tabs/bot_wizard_surface.py, in sector_grid_entries`; `src/gui/pick_grid.py, in PickGridsMixin._set_sector`; `src/gui/react_bot_wizard.py, in BotWizardReactDialog.markets_for` |
| Sub-sector | This grid shows for a sector with groups: Stock, Forex, Commodities and Crypto. It shows on the Live, Paper and Sim tabs, in both builds. It offers All sub-sectors, then the groups of the sector. It opens on the group pressed in the square, so Target Asset already lists only that group's markets. With no group pressed, it opens on All sub-sectors. A press keeps in Target Asset only the markets of that group. A stock the Stocks list does not hold shows under All sub-sectors only. When no stock is filed yet, the Live page reads the Stocks list away from the window's thread, and lists the markets again when the read is done. | `src/gui/main_tabs/bot_wizard_surface.py, in sub_sector_items`; `src/gui/main_tabs/bot_wizard_surface.py, in sub_sector_pick`; `src/gui/main_tabs/bot_wizard_surface.py, in markets_in_sub_sector`; `src/gui/pick_grid.py, in PickGridsMixin._refill_sub_sector` |
| No venue picked | +Bot refuses before the wizard opens when no stored venue serves the class. So only the Electron shell's bridge can ask for a wizard with no venue, and a wizard whose venues have all dropped holds none either. Then the page's checks say that no venue is named, and read no venue's rules. Finish refuses. | `src/gui/main_window.py, in MainWindow._create_bot`; `src/gui/main_tabs/bot_wizard_surface.py, in unnamed_venue_reason` |
| Base Currency | Lists seven fixed currencies first. Then it lists every other currency that the venue quotes a market in, even a currency with only one market. It opens on a currency the venue quotes. | `src/gui/main_tabs/bot_wizard_surface.py, in base_items_for`; `src/gui/main_tabs/bot_wizard_surface.py, in opening_base_index` |
| Target Asset | Lists the markets quoted in that base currency, each button named for its market and drawn with its coin's logo in the Qt build. A market the venue's record refuses, one in a sector with no built variant, or one whose variant its class does not offer takes the error colour, and its mouse-over says why. The list reads no price. When you press a market, the page reads that market's price once, and the dollar rate of its quote once. If they leave the market with no built variant, or with a variant its class does not offer, the Bot Variant row says why, and the status line counts it. | `src/gui/main_tabs/bot_wizard_surface.py, in target_grid_entries`; `src/gui/main_tabs/bot_wizard_surface.py, in market_reason`; `src/gui/main_tabs/bot_wizard_surface.py, in offer_reason`; `src/gui/main_tabs/bot_wizard_surface.py, in picked_reads` |
| Bot Variant | Shows when you pick a market. It names the variant the market trades under, at its price and at the Target Balance and Opposing Trade Interval of the Trading Parameters page. A spot market that steps in parts of a unit shows its class's variant, the name the Trading Mode page shows. For a market that no built variant fits, or whose variant its class does not offer, the row shows the reason instead, and Finish names the same reason. With no price read, the row names no variant and says why. | `src/gui/main_tabs/bot_wizard_surface.py, in variant_line`; `src/gui/bot_wizard.py, in AssetSelectionPage.write_picked`; `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.read_variant_line` |
| Information button | The Qt build opens the asset's description. The React build always answers that no description is available. | `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.show_info` |
| Status line | Counts the pairs, and counts the pairs that cannot carry a bot. | `src/gui/bot_wizard.py, in AssetSelectionPage._filter_assets` |

When you pick a market, the page asks for its price once, away from the window's thread. The price pool answers with no call to the venue while it holds a fresh price for that market. Otherwise the window's connection to the venue asks for one ticker. A venue that no bot has connected to gives no price. Its public reader would first read the venue's whole market list, which takes more than one call. A market that you pick again reads no second price. Both builds use this one read.

Code: `src/gui/main_tabs/bot_wizard_surface.py, in picked_price`

```python
slot = get_data_pool().get_ticker(named, asked)
if slot is not None and slot.is_fresh:
    return float(slot.last), EMPTY_TEXT
held = readable_bag(connectors)
shown = named.capitalize()
if held.get(named) is None:
    return None, NO_CONNECTION_FORMAT.format(venue=shown)
read = ConnectorMarket(named, lambda: held, schedule).ticker_read(asked)
```

A market quoted in a currency that is not a dollar also needs the dollar rate of that currency. With the price, the pick asks the same way for the price of the currency's dollar pair, such as the euro's dollar pair for a market quoted in euros. The price pool answers with no call while it holds a fresh price for that pair. Otherwise the window's connection asks for one more ticker. A market quoted in a dollar reads no rate.

Code: `src/gui/main_tabs/bot_wizard_surface.py, in picked_reads`

```python
price, note = picked_price(venue, symbol, connectors, schedule)
if price is None:
    return {MARKET_PRICE_NOTE_KEY: note}
held: dict = {MARKET_PRICE_KEY: price}
quote = rate_quote(str(symbol or EMPTY_TEXT))
if quote:
    rate, _unread = picked_price(venue, rate_symbol(quote), connectors, schedule)
```

Each market has a bot variant. It is the Scrumming variant of the market's class, such as Scrumming on the Crypto tab. Whole Unit Scrumming takes its place only on a market whose size step is one unit or more. There, it takes its place only while the smallest whole-unit order costs more than the bot's interval share. That share is the Opposing Trade Interval percent of the Target Balance. A dated contract, and a market that publishes its own order sizes, take the same test. The venue's minimum order cost never picks the variant. A spot market that steps in parts of a unit always keeps its class's variant.

Code: `src/trading/scrumming/sizing.py, in smallest_whole_order_over_excess`

```python
unit_usd = whole_unit_order_usd(rules, price)
return (
    unit_usd is not None
    and math.isfinite(excess_usd)
    and excess_usd > 0.0
    and unit_usd > excess_usd
)
```

Create Bot makes a bot only on a market whose variant its class offers, as the [Trading Mode page](#trading-mode-page) lists them. A Crypto market that would take Whole Unit Scrumming is refused, and the Bot Variant row and Finish say why. A bot already saved keeps the variant that each of its orders reads.

Code: `src/gui/main_tabs/bot_wizard_surface.py, in offer_reason`

On a contract market, the venue counts its smallest order in contracts. The program multiplies that count by the contract size, the units one contract stands for, and then by the price. So a contract that costs more than the interval share takes Whole Unit Scrumming, and one that costs less keeps its class's variant. Every reading of the smallest order takes this one figure: the variant, the tradeable answer and the floors that size an order.

Code: `src/trading/scrumming/sizing.py, in smallest_amount_units`

```python
amount = getattr(rules, "smallest_amount", None)
if amount is None:
    return None
return float(
    units_for_contracts(float(amount), getattr(rules, "contract_size", None))
)
```

The test sets the smallest order's cost against the interval share in dollars. The program prices the order in the market's quote currency, then turns that figure into dollars at the quote's dollar rate. Twelve quotes count as a dollar and turn at one: the dollar itself and eleven coins pegged to it, the list `is_usd_stable_quote` reads. The bot reads no rate for these. Any other quote turns at the price of its dollar pair, the market the bot's own rate read asks for. The live bot reads that rate itself. The Simulator and the Paper Trader read the rate the saved bot carries, and the wizard reads it with the pick.

Code: `src/trading/scrumming/sizing.py, in quote_rate`; `src/trading/scrumming/sizing.py, in quote_usd`

```python
quote = rate_quote(str(symbol or ""))
if not quote:
    return QuoteRate("", 1.0)
if type(rate) not in (int, float) or not math.isfinite(rate) or rate <= 0.0:
    return QuoteRate(quote, None)
return QuoteRate(quote, float(rate))
```

Some markets have no rate for their quote. Where the test prices such a market's smallest order, no built variant trades it. The reason names the order's cost in the quote currency and the dollar pair that no rate was read for. Each order on the market is refused. The Simulator, the Paper Trader, the Market Inspector's scan and the wizard's Bot Variant row name the same reason. The test does not price the smallest order of a spot market that steps in parts of a unit, so such a market needs no rate.

Code: `src/trading/scrumming/sizing.py, in variant_holds_market`; `src/trading/scrumming/sizing.py, in NO_QUOTE_RATE_FORMAT`

```python
if rate_unread(variant_test_cost(rules, price), rate):
    return False
```

A bot saves its rate only after it reads one. For a saved bot that holds no rate, the Simulator and the Paper Trader carry none.

Code: `src/trading/scrumming/state_io.py, in StateSerializerMixin.export_scrumming_state`; `src/paper/fleet_source.py, in paper_bot_from_record`

No built variant fits some contracts. Such a contract steps in parts of one contract, or publishes no step, and its smallest order costs more than the interval share. Each order on it is refused. The Simulator, the Paper Trader, the Market Inspector's scan and the wizard's Bot Variant row name the smallest order, the interval share and the step. An inverse contract's record carries no contract size, so the program prices it as it prices a spot market.

Code: `src/trading/scrumming/sizing.py, in contract_fits_no_variant`

```python
if not contract_size_divides(getattr(rules, "contract_size", None)):
    return False
if recorded_unit_rule(rules) == WHOLE_UNITS:
    return False
order_usd = smallest_amount_usd(rules, price, rate=rate)
```

Each order reads the variant again just before it goes out, with the bot's own Target Balance, interval and quote rate. An order under the venue's minimum is refused for that reason alone.

Code: `src/trading/bot_container.py, in BotContainer.guarded_place_order`

A scrum, a fold or a distribution sale that costs less than the venue's minimum order waits. The bot sends no order and tries none. It writes one line in the bot log when the wait begins, and no line at the ticks after. The line names the trade, its side, its units and their cost on the venue's step, the venue's minimum order and the Target Delta. At the first tick its size reaches the minimum, the trade goes out at the size that re-zeroes the Target Delta.

Code: `src/trading/scrumming/execution.py, in ExecutionEngineMixin._waits_for_minimum`; `src/trading/scrumming/sizing.py, in MINIMUM_WAIT_FORMAT`

```python
if not reading.under_minimum:
    self._minimum_waits.discard(trade)
    return False
if trade not in self._minimum_waits:
    self._minimum_waits.add(trade)
```

The wait reads the size as the check before an order reads it: on the venue's step, at the price the venue books. The check and the wait read the cost through one function. So a trade that the wait lets go is never refused for the minimum.

Code: `src/trading/scrumming/sizing.py, in minimum_reading`; `src/trading/scrumming/sizing.py, in under_min_cost`

```python
under = (
    units <= 0.0
    or sized.refusal in (BELOW_MINIMUM_AMOUNT, BELOW_ONE_UNIT)
    or under_min_cost(cost, rules)
)
```

A bot on a whole-unit market keeps its class's variant while its interval share covers the smallest order. The venue's step still rounds each of its orders down to whole units.

Code: `src/trading/scrumming/sizing.py, in sized_order`

One function names each bot's variant. An Extractor is the Base Currency Extractor. A Scrumming bot takes the variant above.

Code: `src/trading/bot_variants.py, in bot_variant`

One table names the variants that own each rule, option and message. Only a Whole Unit Scrumming bot runs the Single Unit Tolerance, the opening minimum, whole-unit Stack Tranches, the growth hold and Standing Tranches. Only that bot shows Open Position At. An Extractor's order reads no Scrumming variant.

Code: `src/trading/bot_variants.py, in ITEM_OWNERS`

Paper and a Portfolio Battery walk read the bot's variant the same way. There, a sale marks Standing Tranches, and a buy meets the opening minimum, only on a Whole Unit Scrumming bot. A bot's save holds Standing Profits only while the bucket holds money. It holds Open Position At only while that setting is above 0. A bot that the +Fleet menu makes from a preset takes the Open Position At of that preset only on a Whole Unit Scrumming market. The save of a bot of any other variant names neither of the two.

Code: `src/simulator/back_test.py, in variant_owns`; `src/trading/stack_math.py, in saved_standing_profits`; `src/trading/container/config.py, in saved_config`; `src/gui/main_tabs/fleet_menu_surface.py, in FleetMenuModel.takes_open_position_at`

If an item still reaches a bot of another variant, the program refuses it. It logs one VARIANT CROSSOVER REFUSED line that names both variants.

Code: `src/trading/bot_variants.py, in variant_reaches`

### The market record

Every market that each stored venue offers sits in the market record. The record files each market under its venue, and under the class the venue's own record names. A new market is filed the same way. +Bot lists each class's markets from it, in both builds. The Simulator and the Paper Trader size an order by the rules it holds. The record is the file `market_rules.json` in the program's home folder. Each venue's part keeps the time it was written.

Code: `src/exchange/market_rules_store.py, in store_path`; `src/exchange/market_rules_store.py, in record_venue`

| Moment | What reads the venues again | Code |
| --- | --- | --- |
| Start-up, and each restart | The program reads every stored venue once its loop runs. | `main.py, in main` |
| After the fleet starts | The fleet sequence reads every stored venue when its last bot is through. | `src/gui/main_window.py, in MainWindow.run_fleet_sequence` |
| Every 24 hours | A timer reads each stored venue whose part is 24 hours old. | `src/exchange/market_record.py, in due_venues` |
| A venue is added | When the settings window closes, the program reads each venue it added. | `src/gui/main_window.py, in MainWindow._read_added_venues` |

The program reads a ccxt venue's public market list, with no key. When the window holds that venue's connector, each call waits behind every queued order on the venue's one worker. After each call, the read rests for twice the time the call took. The program reads Robinhood and a broker only through the window's signed-in connector. It never signs in for the record. A read that fails leaves the venue's part as it was.

Code: `src/exchange/market_record.py, in VenueRead._step`; `src/exchange/market_record.py, in VenueRead._signed_in`; `src/exchange/market_record.py, in VenueRead.run`

A read follows a product list page by page, until the venue names no next page. It counts each product once, by the venue's own product id. The same code walks Coinbase's product pages, Robinhood's trading pair pages and Webull's instrument pages.

Code: `src/exchange/product_pages.py, in walk_pages`

Coinbase answers its stock list 1,000 products to a page. One walk to the last page returns part of the list, and the next walk returns a different part. A read walks the list again while each walk finds a product that the record can hold and does not hold yet.

Code: `src/exchange/product_pages.py, in read_list`

Then the read asks Coinbase by id for each recorded product that no walk returned. A product that Coinbase answers stays. A product that Coinbase does not answer leaves the record.

Code: `src/exchange/ccxt_connector.py, in fetch_products_by_id`

A read that gets an answer to every page and every question replaces the venue's part. A read in which a page or a question fails keeps every earlier market of the venue, and adds the markets it read.

Code: `src/exchange/market_rules_store.py, in record_venue`

```python
for symbol, row in (standing if isinstance(standing, dict) else {}).items():
    if not complete and symbol not in rows and isinstance(row, dict):
        rows[symbol] = row
```

When a stock and a crypto pair have the same symbol, the record holds a row for each. The crypto pair keeps the plain symbol. The stock's row adds its class to the symbol.

Code: `src/exchange/market_rules_store.py, in row_key`

Every reader of a market's rules names the bot's class. A stock bot reads the stock's row, and a crypto bot reads the crypto pair's row. +Bot lists each market under its own class.

Code: `src/exchange/market_rules_store.py, in recorded_rules`

A venue is due again 24 hours after the later of two times: when its part was last written, and when it was last asked.

Code: `src/exchange/market_record.py, in due_venues`; `src/exchange/market_record.py, in last_read_s`

```python
return [
    venue
    for venue in venues
    if now_s - last_read_s(venue, written, asked) >= REFRESH_S
]
```

### Trading Parameters rows

The first column gives each row's range and its opening value. Four rows open on the default you stored in Settings: Order Visibility, Target Balance, Enable Phantom Bots and Candles to lock.

Code: `src/gui/main_tabs/bot_wizard_surface.py, in NUMBER_FIELDS`; `src/gui/bot_wizard.py, in TradingParamsPage`; `src/gui/bot_wizard.py, in PhantomConfigPage`

On a running bot, the same rows wait for Apply Changes and reach the next tick. A running Scrumming bot's Settings and Phantom Bots tabs offer every row that the wizard shows for its market, in both builds.

Code: `src/gui/main_tabs/bot_wizard_surface.py, in DETAILS_OPTIONS`

| Row | What it does | Code |
| --- | --- | --- |
| Order Visibility (Order Book or Internal, Order Book) | Order Book sends limit orders, which show on the venue's order book. Internal sends market orders. With either choice, a Stack Tranche keeps no open order. | `src/trading/container/config.py, in BotConfig.visibility`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_sell` |
| Stack Mode (on) | Each filled buy opens Stack Tranches above its fill price, as [Stack Tranches](05-novel-concepts.md#stack-tranches) states. A scrum sells as one order and opens no ladder. A bot whose saved settings name no Stack Mode starts with it on, in Live, Paper and the Simulator. | `src/trading/container/config.py, in BotConfig.stack_mode`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_execute_scrum`; `src/trading/scrumming_bot.py, in ScrummingBot._spawn_stack_from_fold`; `src/trading/container/config.py, in bot_config_kwargs` |
| Split Distance (0.1 to 20%, 1%) | Sets the gap between Stack Tranches, in percent. | `src/trading/container/config.py, in BotConfig.split_distance`; `src/trading/stack_math.py, in ladder_offsets_pct` |
| Tranche Count (2 to 20, 3) | Sets how many Stack Tranches a ladder aims for. Fewer appear when a piece would fall under the venue's minimum order. Fewer also appear when two prices sit within 0.1% and merge. | `src/trading/container/config.py, in BotConfig.stack_tranche_count_target`; `src/trading/stack_math.py, in split_scrum_into_tranches` |
| Spacing (Linear, Quadratic or Exponential, Linear) | Picks how the gaps grow up the ladder. Each choice shows its first four multipliers. | `src/trading/container/config.py, in BotConfig.stack_spacing_mode`; `src/trading/stack_math.py, in level_multipliers`; `src/gui/main_tabs/live_settings_tab_surface.py, in spacing_items` |

### Scrumming Settings rows

On a running bot's Settings tab, this group's title names the bot's variant, such as Whole Unit Scrumming Settings.

Code: `src/gui/main_tabs/live_settings_tab_surface.py, in SETTINGS_GROUP_TITLE_FORMAT`

| Row | What it does | Code |
| --- | --- | --- |
| Opposing Trade Interval (0.1 to 20%, 1%) | Sets the Target Delta a scrum needs. It is also the base of the opposing trade distance. | `src/trading/container/config.py, in BotConfig.scrumming_interval_pct`; `src/trading/otd_math.py, in minimum_opposing_trade_distance_pct` |
| BB Tolerance (0.25 to 5%, 1%) | Sets how close price must be to a band to count as at that band, on the Target Delta's side. The figure is a percent of price. The band gate, FIRE and the Landing Strip read it. | `src/trading/container/config.py, in BotConfig.bb_tolerance_pct`; `src/trading/indicators/bb_proximity.py, in band_zone` |
| BB Proximity Boost (0 to 500%, 0%) | Inside the zone, the bot waits while the vote points deeper with enough strength. The bar starts just above what two indicators alone can reach. This boost raises the bar by its share, and a higher bar means less waiting. The share is the boost's percent, times how close price sits to the band edge. That measure is 0 at the zone's far side, and 1 at the edge or on a BB Bullseye touch. Past the edge, it grows past 1. | `src/trading/container/config.py, in BotConfig.proximity_boost_pct`; `src/trading/vote_boost.py, in proximity_scale`; `src/trading/vote_boost.py, in zone_timing` |
| Landing Strip Candles (2 to 10, 3) | Sets how many tight Heikin Ashi candles the band check needs. | `src/trading/container/config.py, in BotConfig.bb_landing_strip_candles`; `src/trading/indicators/bb_proximity.py, in detect_bb_proximity` |
| Landing Strip Boost (0 to 500%, 0.13%) | Inside the zone, raises the bar for waiting by this share for each tapering candle. The run must be at least Landing Strip Candles long. Then every candle of the run counts. | `src/trading/container/config.py, in BotConfig.landing_strip_boost_pct`; `src/trading/vote_boost.py, in landing_strip_steps` |
| TA Timeframe (the venue's list, 1h) | Sets the candle size for the votes, the bands and the breakers. The list holds the sizes the venue's own page documents. On Robinhood, it holds the sizes its minute record builds. For a venue that serves no candle, the wizard keeps the stored size, greyed out. The running bot's page then lists no size. Each shows a line saying the bot reads no candle. All of this holds in both builds. | `src/trading/container/config.py, in BotConfig.ta_timeframe`; `src/trading/scrumming_bot.py, in ScrummingBot.tick`; `src/exchange/timeframes.py, in available_timeframes`; `src/exchange/timeframes.py, in unserved_timeframe_notice` |
| Target Balance ($1 to $1,000,000, $200) | Sets the value the bot trades toward. On Apply, a figure above the anchor keeps the growth the bot has gained. A figure at or below the anchor moves both the anchor and the target. | `src/trading/container/config.py, in BotConfig.target_balance`; `src/trading/scrumming_bot.py, in ScrummingBot.set_target_balance_live` |
| Max Entry Price ($0 to $10,000,000, $0 off) | Refuses each buy above this price: a fold, a hedge buy, the first buy and a tranche Fire. | `src/trading/container/config.py, in BotConfig.max_entry_price`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_buy` |
| Min Entry Price ($0 to $10,000,000, $0 off) | Refuses the same buys below this price. | `src/trading/container/config.py, in BotConfig.min_entry_price`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_buy` |
| Trading Fee % (0 to 5%, 0.6%) | Sets the fee inside the opposing trade distance. A higher fee that the venue charged replaces it. | `src/trading/container/config.py, in BotConfig.trading_fee_pct`; `src/trading/otd_math.py, in trading_fee_pct_from_config` |
| Max Target Growth % (0 to 100%, 1%) | Caps only the Surplus that grows the Target in one cycle. At 0%, the Target does not grow. No fold reads it. | `src/trading/container/config.py, in BotConfig.max_target_growth_pct`; `src/trading/scrumming_bot.py, in ScrummingBot.cycle_growth_cap_usd` |
| Profit Folding Active (on) | Lets fold Surplus grow the Target. | `src/trading/container/config.py, in BotConfig.profit_folding_active`; `src/trading/scrumming_bot.py, in ScrummingBot._apply_fold_target_growth` |
| Unit lines under this group | Name the market's unit rule. A Whole Unit Scrumming market adds three notes: its minimum, its interval and its position. It also adds its Single Unit Tolerance. That is one unit's price in dollars at the current price: the most that each trade leaves the position away from the Target. | `src/gui/main_tabs/bot_wizard_surface.py, in unit_notes`; `src/gui/main_tabs/bot_wizard_surface.py, in tolerance_note` |

### Advanced Scrumming rows

| Row | What it does | Code |
| --- | --- | --- |
| Read Rate (one size the TA Timeframe sets, 30m under 1h) | Sets the candle size that spaces the full checks outside the band zone, in every ramp mode. The Read Rate line under [Trading Parameters](#trading-parameters) gives it. A venue that serves no candle lists no size. | `src/trading/container/config.py, in BotConfig.scrum_read_timeframe`; `src/exchange/timeframes.py, in refresh_timeframe`; `src/exchange/timeframes.py, in read_timeframes` |
| Band Travel (0 to 100%, 70%) | Widens the fold distance by this share of the band's width. It also lifts the trend hold after that much travel. 0 turns it off. | `src/trading/container/config.py, in BotConfig.band_travel_pct`; `src/trading/otd_math.py, in band_extension_pct` |
| Tranche Despawn Timer (0 to 365 days, Off) | On each tick, removes the Fold Tranches and Stack Tranches this old. It places no order, and a tranche with an open order stays. A hard hold removes nothing. Time under a hold does not count toward a tranche's age. | `src/trading/container/config.py, in BotConfig.tranche_despawn_days`; `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._despawn_aged_tranches` |

### Hedge Rebalance rows

| Row | What it does | Code |
| --- | --- | --- |
| Hedge Rebalance Active (on) | Turns the hedge budget on. Buys below the bot's average entry price spend it, and sales fill it again. Once it is spent, it holds the bot's own folds and hedge buys. Apply fills the budget when you tick the box, and freezes it when you untick it. | `src/trading/container/config.py, in BotConfig.hedge_rebalance_active`; `src/trading/scrumming_bot.py, in ScrummingBot.set_hedge_rebalance_active_live` |
| Hedge Balance ($0 to $999,999,999, $200) | Sets the hedge budget's ceiling. On Apply, a budget above the new figure drops to it. A lower budget stays as it is. | `src/trading/container/config.py, in BotConfig.hedge_balance`; `src/trading/scrumming_bot.py, in ScrummingBot.set_hedge_balance_live` |

### Circuit Breakers rows

| Row | What it does | Code |
| --- | --- | --- |
| Soft CB Threshold (0 to 100%, 25%, 0 off) | Shuts one side when a candle's range reaches this share of its open, at the one read of that candle. | `src/trading/container/config.py, in BotConfig.circuit_breaker_soft_pct`; `src/trading/scrumming/circuit_breakers.py, in breaker_move` |
| Hard CB Threshold (0 to 100%, 35%, 0 off) | Trips the hard breaker at this range, and every order stops until a reset. The bot reads HELD and sends one alert. Each candle is read once, when the shared candles first show it. A move after that read does not count. | `src/trading/container/config.py, in BotConfig.circuit_breaker_hard_pct`; `src/trading/scrumming/circuit_breakers.py, in CircuitBreakerMixin._check_circuit_breakers` |
| Soft CB Cooldown (1 to 100, 3) | Sets how many new candles the shared candles must show before the shut side opens again. When you reopen the app, the newest candle reads as new, so it uses one. | `src/trading/container/config.py, in BotConfig.circuit_breaker_cooldown_candles`; `src/trading/scrumming/circuit_breakers.py, in CircuitBreakerMixin._read_breaker_candle` |
| Max Cartridge Size (0 to 200%, 10%, 0 off) | At this share of the target, Cartridge Boost is full and the ramp reads TRACK. | `src/trading/container/config.py, in BotConfig.max_cartridge_size_pct`; `src/trading/scrumming/sizing.py, in cartridge_reached` |
| Cartridge Boost (0 to 500%, 0%) | Inside the zone, raises the bar for waiting by this share at Max Cartridge Size. It adds less while the Target Delta is under that size, and more as the Target Delta grows past it. | `src/trading/container/config.py, in BotConfig.cartridge_boost_pct`; `src/trading/vote_boost.py, in cartridge_scale` |
| Smart Cartridge (on) | Replaces the Max Cartridge Size percent with the Bollinger range of the last read, never less than the interval. Max Cartridge Size then moves with the band each candle. A new bot starts with "Calibrate to BB range" ticked in every bot wizard. A saved bot keeps its own setting. | `src/trading/container/config.py, in BotConfig.max_cartridge_smart`; `src/trading/scrumming/sizing.py, in smart_cartridge_pct` |
| Smart Ceiling (1 to 100%, 30%) | Caps the Smart Cartridge figure. | `src/trading/container/config.py, in BotConfig.max_cartridge_smart_ceiling_pct`; `src/trading/container/config.py, in smart_cartridge_ceiling_pct` |

### Risk Controls rows

| Row | What it does | Code |
| --- | --- | --- |
| Enable Position Ceiling (off) | From half the ceiling, each fold buys less as the position grows, down to a tenth of its size. At the ceiling, folds stop. Scrums go on. | `src/trading/container/config.py, in BotConfig.position_ceiling_enabled`; `src/trading/scrumming_bot.py, in ScrummingBot.fold_size_taper` |
| Ceiling Multiple (1 to 10x, 5x) | Sets the ceiling as a multiple of the anchor. | `src/trading/container/config.py, in BotConfig.position_ceiling_multiple`; `src/trading/scrumming/sizing.py, in position_ceiling` |
| Enable Detonation (off) | On a new bullish turn, sells the value above the anchor. Then it resets the target, the fold queue and the lots. New Trading Rule 1 holds that sale while the forming candle is red. A price past its age limit holds it too. After either hold, the next tick reads the turn again. | `src/trading/container/config.py, in BotConfig.detonation_enabled`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_detonation`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_detonation` |
| Detonation TF (1d or 1w, 1d) | Picks the chart that the hourly check reads. | `src/trading/container/config.py, in BotConfig.detonation_timeframe`; `src/trading/scrumming_bot.py, in ScrummingBot._check_detonation_trigger` |
| Min Confidence (0 to 1, 0.75) | Sets the bar for the bullish confidence. The confidence must also be more than any two indicators reach alone, so at least three agree. | `src/trading/container/config.py, in BotConfig.detonation_confidence_min`; `src/trading/scrumming_bot.py, in ScrummingBot._check_detonation_trigger` |

### Strategy Gate Flags rows

Inside the BB Tolerance zone, three flags pass: the two TA flags and the uptrend flag. There, the vote sets only when the trade goes. The two higher-timeframe flags still hold a trade inside the zone.

Code: `src/trading/gate_chain.py, in GateChain.releases`

| Row | What it does | Code |
| --- | --- | --- |
| SCRUM requires bullish TA (on) | Outside the BB Tolerance zone, asks for a bullish vote. Inside the zone, the vote sets when the scrum goes. | `src/trading/container/config.py, in BotConfig.scrum_require_ta_bullish`; `src/trading/gate_chain.py, in effective_gate_flags` |
| SCRUM holds in sustained uptrend (on) | Outside the BB Tolerance zone, holds the scrum while more than 13 of the last 20 candles closed up. | `src/trading/container/config.py, in BotConfig.scrum_hold_in_uptrend`; `src/trading/gate_chain.py, in TrendHoldGate` |
| SCRUM defers to higher-TF bullish (on) | Refuses a scrum while the phantom bias reads bullish, inside the BB Tolerance zone and outside it. | `src/trading/container/config.py, in BotConfig.scrum_defer_to_htf`; `src/trading/gate_chain.py, in HTFDeferGate` |
| FOLD requires bearish TA (on) | Outside the BB Tolerance zone, asks for a bearish vote. Inside the zone, the vote sets when the fold goes. | `src/trading/container/config.py, in BotConfig.fold_require_ta_bearish`; `src/trading/gate_chain.py, in effective_gate_flags` |
| FOLD defers to higher-TF bearish (on) | Refuses a fold while the phantom bias reads bearish, inside the BB Tolerance zone and outside it. | `src/trading/container/config.py, in BotConfig.fold_defer_to_htf`; `src/trading/gate_chain.py, in HTFDeferGate` |
| Hunger (off) | Eases the vote floor after idle candles past the opposing trade distance. It never lets two indicators alone trade. | `src/trading/container/config.py, in BotConfig.hunger_enabled`; `src/trading/scrumming_bot.py, in ScrummingBot._count_hunger_candle` |
| Hunger Pace (0 to 2,147,483,647 candles, 0) | Sets how many idle candles reach full hunger. At 0, the box shows a dash and hunger does nothing. | `src/trading/container/config.py, in BotConfig.hunger_pace_candles`; `src/trading/container/config.py, in hunger_gain_per_candle`; `src/gui/main_tabs/live_settings_tab_surface.py, in CONTROL_SPECS` |
| Accumulation Shadow (off) | In a bearish regime, each fold's extra units go to a Shadow Tranche. The Shadow Tranche holds them until a bullish regime. | `src/trading/container/config.py, in BotConfig.shadow_enabled`; `src/trading/scrumming/shadow.py, in ShadowTrancheMixin._mark_shadow_rows` |

### Phantom Bots rows

| Row | What it does | Code |
| --- | --- | --- |
| Enable Phantom Bots (on) | Starts one read-only observer when the bot sets itself up. It starts one again on the first worked tick after a Stop or a Restart. | `src/trading/container/config.py, in phantom_init_kwargs`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._start_phantom_set`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_initialise` |
| Timeframe boxes (one box, none ticked) | Picks one timeframe above the bot's own. A timeframe the venue does not serve is greyed out. | `src/gui/bot_wizard.py, in PhantomConfigPage._timeframe_refusal`; `src/gui/bot_wizard.py, in PhantomConfigPage._on_timeframe_toggled` |
| Candles to lock (1 to 10, 2) | Stores a lock length. Nothing creates a lock, so nothing uses it. | `src/gui/bot_wizard.py, in PhantomConfigPage`; `src/trading/phantom_balance.py, in TimeframeCoordinator` |

### Extractor rows

The Extractor Pool page sets the venue and the base currency. The Trading Parameters page sets the rest.

Code: `src/gui/bot_wizard.py, in ExtractorPoolPage.get_config`; `src/gui/bot_wizard.py, in TradingParamsPage.get_config`

| Row | What it does | Code |
| --- | --- | --- |
| Exchange | Lists the same stored venues. When you pick one, the page fills the alternate pair list again. | `src/gui/bot_wizard.py, in ExtractorPoolPage._on_exchange_changed` |
| Pool Base Currency (five currencies, opens on the first) | Sets what the pool grows, and which pairs it may trade. | `src/gui/bot_wizard.py, in ExtractorPoolPage._POOL_BASES`; `src/trading/extractor_bot.py, in ExtractorBot._pair_filter_matches` |
| Alternate pair list | A read-only view of the crypto pairs the market record holds, quoted in that base currency. The bot ranks its own pairs. | `src/gui/bot_wizard.py, in ExtractorPoolPage._fetch_markets`; `src/gui/bot_wizard.py, in ExtractorPoolPage._refresh_alt_list` |
| Trading Fee % (0 to 5%, 0.6%) | The first row of the Extractor group, in both builds. An exit sells only while its base currency units after this fee are more than its share of the cost. | `src/trading/container/config.py, in BotConfig.trading_fee_pct`; `src/trading/extractor_bot.py, in ExtractorBot._exit_is_profitable_in_base` |
| Chunk size, in US dollars ($10 to $10,000,000, $100) | The base currency the bot may put to work, priced in US dollars. On its first run, the bot turns it into base currency units. | `src/trading/container/config.py, in BotConfig.extractor_chunk_size_usd`; `src/trading/extractor_bot.py, in ExtractorBot.set_initial_chunk_rate` |
| Artillery size, in US dollars ($0.50 to $100,000, $5) | The size of every round, in US dollars. A round larger than the free part of the chunk does not fire. | `src/trading/container/config.py, in BotConfig.extractor_artillery_size_usd`; `src/trading/extractor_bot.py, in ExtractorBot._fire_artillery` |
| Watch list top-N (5 to 10, 8) | How many pairs with the most trading volume it watches. A pair it holds stays on the list as well. | `src/trading/container/config.py, in BotConfig.extractor_scan_top_n`; `src/trading/extractor_bot.py, in ExtractorBot._refresh_watch_list` |
| Watch list refresh (10 to 240 candles, 60) | The candles between two rankings of the list. | `src/trading/container/config.py, in BotConfig.extractor_scan_refresh_candles`; `src/trading/extractor_bot.py, in ExtractorBot._refresh_interval_seconds` |
| Exit % (10 to 100%, 100%) | The share of a position sold on a bullish exit. Below 100%, the rest stays open. | `src/trading/container/config.py, in BotConfig.extractor_exit_pct`; `src/trading/extractor_bot.py, in ExtractorBot._execute_bullish_exit` |

### Whole-Unit Market and Contract Expiry rows

Each group shows only for a market that needs it.

Code: `src/gui/bot_wizard.py, in TradingParamsPage.set_market`; `src/gui/bot_wizard.py, in TradingParamsPage._write_unit_notes`

| Row | What it does | Code |
| --- | --- | --- |
| Whole-Unit Market group | Shows while the picked market is a Whole Unit Scrumming market, at the Target Balance and interval the page holds. It hides again when a change to either one gives the market its class's variant. | `src/gui/main_tabs/bot_wizard_surface.py, in picked_variant`; `src/gui/main_tabs/bot_wizard_surface.py, in whole_unit_offered` |
| Open Position At (0 to 1,000 units, 0) | The opening size, in units. At 0 or 1, the two-unit minimum stands. A running Whole Unit Scrumming bot shows this row under Risk Controls. A bot's save holds it only while it is above 0. | `src/trading/container/config.py, in BotConfig.whole_unit_opening_units`; `src/trading/bot_variants.py, in OPEN_POSITION_AT`; `src/trading/container/config.py, in saved_config` |
| Contract Expiry group | Shows for a Scrumming market that has an expiry date. | `src/gui/main_tabs/bot_wizard_surface.py, in market_expires` |
| Expiry Close (Finish the sell ladder or Sell the whole position, Finish the sell ladder) | Inside the lead time, it finishes the sell ladder, or it sells the whole position. A sale of the whole position leaves out the units in this bot's open sales, which stay at the venue. If those sales leave no units, or fewer than the venue's minimum order, nothing is sold. Then the EXPIRY CLOSE HELD line names the open sale with the highest price. Either way, buys stop inside the lead time. The age of the price never stops a market sale of the whole position. | `src/trading/container/config.py, in BotConfig.expiry_close_action`; `src/trading/bot_container.py, in BotContainer.guarded_place_order`; `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_expiry_close`; `src/trading/bot_container.py, in BotContainer.exit_watch` |
| Expiry Lead Mode (Share of the contract's life or A number of days, Share of the contract's life) | Picks the lead time as a share of the contract's life, or as a number of days. | `src/trading/container/config.py, in BotConfig.expiry_lead_mode`; `src/trading/container/config.py, in expiry_lead_resolved_days` |
| Lead Fraction (0 to 1, 0.20) | The lead time, as a share of the contract's life left when the bot starts. 0 turns it off. | `src/trading/container/config.py, in BotConfig.expiry_lead_fraction`; `src/trading/container/config.py, in expiry_lead_resolved_days` |
| Lead Days (0 to 36,500, 11) | The lead time in days before expiry. It counts only in days mode. 0 turns it off. | `src/trading/container/config.py, in BotConfig.expiry_lead_days`; `src/trading/container/config.py, in expiry_lead_resolved_days` |
| Expiry Horizon (0 to 36,500 days, 365) | A contract that expires later than this counts as one that does not expire. 0 turns the close off. | `src/trading/container/config.py, in BotConfig.expiry_horizon_days`; `src/trading/container/config.py, in expiry_close_decision` |

### Contract Leverage rows

A running bot whose market is a contract shows these rows under Risk Controls, in both builds. The wizard does not offer them, so a new contract bot starts at 1x and isolated. [A contract order's leverage and margin mode](#a-contract-orders-leverage-and-margin-mode) says how each order carries them.

Code: `src/gui/main_tabs/live_settings_tab_surface.py, in bot_market_is_contract`; `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._add_contract_rows`

| Row | What it does | Code |
| --- | --- | --- |
| Leverage (1x up to the market's published maximum, 1x) | Sets the leverage each contract order carries. Where the venue publishes no maximum for the market, the box stops at 1x. A bot whose TA Timeframe is 5m or shorter trades at 1x until Override is ticked. | `src/trading/container/config.py, in BotConfig.contract_leverage`; `src/gui/main_tabs/live_settings_tab_surface.py, in leverage_box_top` |
| Margin Mode (Isolated or Cross, Isolated) | Isolated keeps the position's collateral apart from every other position. Cross shares the account's collateral across its positions. | `src/trading/container/config.py, in BotConfig.contract_margin_mode`; `src/trading/container/config.py, in stored_margin_mode` |
| Override the 1x hold at 5m and shorter (off) | Lets a bot whose TA Timeframe is 5m or shorter take the Leverage above 1x. | `src/trading/container/config.py, in BotConfig.leverage_override`; `src/trading/container/config.py, in leverage_held` |

Where the venue fixes a setting itself, its row names the venue's own setting in place of the box, in both builds. On a Gemini bot, the Leverage row names Gemini's account leverage and the Margin Mode row names Gemini's account margin. A Gemini order carries no leverage, so a Gemini bot shows no Override box. On a Bitfinex bot, the Margin Mode row names the margin mode of the wallet that holds the money.

Code: `src/gui/main_tabs/live_settings_tab_surface.py, in venue_setting_text`; `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._add_venue_setting_row`

### Presets

A Preset is a named set of bot settings. It holds one value for every bot setting but a few. It leaves out the venue, the Base Currency, the target asset, Target Balance, Max Entry Price and Min Entry Price. It also names the market class its bots trade in.

Code: `src/trading/bot_presets.py, in Preset`; `src/trading/bot_presets.py, in PRESET_FIELDS`

The store keeps each saved Preset by name, in one file in the home folder. A save under a name it already holds replaces that Preset. A value outside the range or list that a running bot's Settings tab offers is refused. A value of another kind is refused too. After a refusal, the file is not written. A read of a name the file does not hold answers that no such Preset is saved. A file that is not a Preset file is never written over.

Code: `src/trading/bot_presets.py, in PresetStore.save`; `src/trading/bot_presets.py, in PresetStore.read`; `src/trading/bot_presets.py, in admitted`

A Preset saved while it held a setting that no bot offers now, such as BB Bullseye Check, reads without that setting. A saved bot reads the same way.

Code: `src/trading/bot_presets.py, in preset_from_entry`

Ekthelius's Prototyping Baseline is never saved. Each read counts the settings of the bots the app has loaded. Each setting takes the value that most of those bots hold. On a tie, the app's own default wins when it is one of the tied values. Otherwise, the value of the bot loaded first wins. A setting that no bot holds takes the app's own default. A change on a running bot's Settings tab shows at the next read.

Code: `src/trading/bot_presets.py, in baseline_preset`; `src/trading/bot_presets.py, in majority_value`

The fleet menu lists Ekthelius's Prototyping Baseline first, then each saved Preset by name. Create reads the Preset the menu shows. [The fleet menu](#the-fleet-menu) gives the rest.

Code: `src/gui/fleet_creation.py, in FleetCreationMixin._fleet_menu`; `src/trading/bot_presets.py, in BASELINE_NAME`; `src/trading/bot_presets.py, in MENU_FIELDS`; `src/trading/bot_presets.py, in ONE_BOT_FIELDS`

```python
BASELINE_NAME = "Ekthelius's Prototyping Baseline"

#: ``BotConfig`` fields a ``Preset`` leaves to the fleet menu: market, Target Balance.
MENU_FIELDS = frozenset(
    {"exchange_id", "base_currency", "target_asset", "symbol", "target_balance"}
)

#: ``BotConfig`` fields naming one market: unserved timeframes and entry prices.
ONE_BOT_FIELDS = frozenset(
    {
        "ta_timeframe_unserved",
        "scrum_read_timeframe_unserved",
        "max_entry_price",
        "min_entry_price",
    }
)
```

## How to use a running bot

The Detail button opens the bot's settings window. A Scrumming bot's window has seven tabs: Status, Settings, Fold Tranches, Stack Tranches, Bot Swarm, Market Inspector and Phantom Bots. An Extractor's window has three: Status, Settings and Positions Held.

Code: `src/gui/main_window.py, in MainWindow._on_bot_clicked`; `src/gui/bot_live_settings.py, in BotLiveSettingsDialog._setup_ui`

### The window's own buttons

| Button | What it does | Code |
| --- | --- | --- |
| Apply Changes | Writes every waiting edit at once, with no restart. | `src/gui/bot_live_settings.py, in BotLiveSettingsDialog._apply_changes` |
| Close | Closes the window and drops the edits you have not applied. | `src/gui/bot_live_settings.py, in BotLiveSettingsDialog._setup_ui` |
| Prev, Next | Closes this window and opens the bot before or after it, on the same tab. The edits you have not applied are dropped. The walk covers every bot the manager holds, and wraps at both ends. Both buttons hide when there are fewer than two bots. Ctrl+Left and Ctrl+Right do the same. | `src/gui/bot_live_settings.py, in BotLiveSettingsDialog._navigate_to_sibling` |
| Pending line | Names the fields that wait for Apply. After Apply, it counts what Apply changed. | `src/gui/bot_live_settings.py, in BotLiveSettingsDialog._mark_changed` |
| Hold line | Shows under the header while a hard breaker holds the bot, while its first buy waits, or after a Fire press. It names each one. | `src/gui/main_tabs/bot_live_settings_surface.py, in hold_lines` |

### Rows only a running bot shows

These rows sit on the Settings tab, beside the rows the wizard offers.

Code: `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._create_settings_tab`

| Row | What it shows or does | Code |
| --- | --- | --- |
| Live target | The target the bot trades against, its anchor, and the growth it has gained, as they stood when the tab opened. With no growth, the row says the target never compounded. | `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._create_settings_tab` |
| Extractor Credit Spread (Evenly, Log, Lowest priced or Highest priced; Evenly) | Picks how an Extractor's profit spreads across this bot's pending Stack Tranches as Extractor Credits. It sits under Spacing, in both builds, and the engine reads it at each spread. Paper and the Simulator book no Extractor profit and show no such row. | `src/trading/container/config.py, in BotConfig.extractor_credit_spread`; `src/trading/extractor_credits.py, in spread_extractor_credit` |
| Log Spread (Shrink toward highest or Shrink toward lowest; Shrink toward highest) | While Extractor Credit Spread reads Log, it names the end whose shares shrink. | `src/trading/container/config.py, in BotConfig.extractor_credit_log_toward`; `src/gui/main_tabs/live_settings_tab_surface.py, in credit_spread_choices` |
| Surplus past the Cap Room | Fold Surplus that the Cap Room kept out of the Target Balance, added fold by fold. No fold reads it. | `src/trading/scrumming_bot.py, in ScrummingBot._apply_fold_target_growth` |
| Cycle growth budget | This cycle's cap, and how much of it the bot has used. | `src/trading/scrumming_bot.py, in ScrummingBot.cycle_growth_cap_usd` |
| Over-cap tranches | Shows when a Fold Tranche holds more dollars than one cycle's budget. It counts those tranches and adds up their dollars. | `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._create_settings_tab` |
| Target A15, Target A14 | The target priced in that asset, and its 24-hour change against the dollar pair. The rows refresh every 5 seconds. | `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._refresh_target_denom_rows` |
| Reset All Breakers | Clears both breakers at once. It is the only press that ends a hard hold. A bot the hard breaker paused runs again. A bot you paused stays paused, and a bot with no tick loop waits for Start. Hold SHIFT to clear every bot in the fleet, after Yes or No. | `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._on_cb_reset_all` |
| Self-Destruct | First you type SELF-DESTRUCT. Then it sells the asset's whole venue balance at market, less the units in this bot's open sales, which stay at the venue. It clears the fold queue and pauses the bot. If those open sales hold every unit, it sells nothing, and its refusal names the open sale with the highest price. The pause lands once the sale has gone to the venue, whether it filled, stays open or lost its reply. The pause holds until you press Start. When you reopen the app, the bot starts with the fleet. A later piece of the sale books after Start, and never pauses the bot again. A sale that lost its reply books at the first worked tick after Start, once the venue shows those units gone. A sale the venue refuses outright leaves the bot as it was, and the log says so. Shadow Tranches join the sale only once an order comes back. While the hard breaker holds, the press shows a box that names the hold. It changes nothing, and it says to press again after the reset. The age of the price never stops the sale. | `src/trading/scrumming_bot.py, in ScrummingBot.self_destruct`; `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._on_self_destruct_clicked`; `src/trading/bot_container.py, in BotContainer.exit_watch` |

### The window's other tabs

| Tab | What it holds | Code |
| --- | --- | --- |
| Status | Read-only figures, taken when the window opens. Realised profit and loss comes from the exchange, and reads "— (refresh pending)" until the first read. After that read, the tab also shows unrealised profit and loss, the average entry price, the total cost and the fees paid, each once it holds a figure. Then it shows Total Trades / Fills, Active Buys, Active Sells, Current Price, Uptime in seconds, and Last Error when there is one. | `src/gui/live_settings/status_tab.py, in StatusTabMixin._create_status_tab` |
| Fold Tranches | The queued Fold Tranches and their counters. Fire buys one tranche with that tranche's own sale dollars, and skips the vote and Target Delta gates. Fire refuses while price has not reached the tranche's rebuy price, because a fill there would not pay that tranche. Press it again once price reaches it. While the hard breaker holds, Fire refuses and leaves the tranche as it is. Press it again after the reset. On a price past its age limit, Fire refuses the same way. Press it again once a fresh price is in. On a paused bot, Fire still buys, and the tranche's Stack Tranches do not open. Each Clear button asks first and places no order. Delete clears that one tranche the way Clear Fold Tranches does, and asks first. | `src/trading/scrumming_bot.py, in ScrummingBot.manual_fire_tranche`; `src/trading/scrumming_bot.py, in ScrummingBot._refuse_tranche_fire`; `src/gui/live_settings/fold_tranches_tab.py, in FoldTranchesTabMixin._clear_fold_tranches` |
| Fold Tranches: Units, Status | Units shows the units assigned to the tranche. Status reads Reached with the percent price sits under the rebuy price, or Needs with the fall still needed. | `src/gui/main_tabs/fold_tranches_tab_surface.py, in units_cell`; `src/gui/main_tabs/fold_tranches_tab_surface.py, in status_cell` |
| Fold Tranches: the dollars column | Each Fold Tranche's dollars at the bot's dollar rate, with the wire credits fed into it. This is the figure that the Fold Tranche Budget and FOLD TRANCHES add up. A bot priced in another quote currency still lists dollars, never the quote figure. A Fold Tranche whose dollars cannot be read shows a dash. | `src/gui/main_tabs/fold_tranches_tab_surface.py, in fold_dollar_cell`; `src/gui/main_tabs/fold_tranches_tab_surface.py, in COLUMNS` |
| Fold Tranches: Projected Accumulation | The tokens that the fold paying a Fold Tranche gains at the Minimum Opposing Trade Distance, after the buy fee, held to Max Growth Per Cycle. Three kinds of row show 0: a Standing Tranche, a row whose Min rebuy $ sits at or above the venue VWAP, and each row of a bot with no venue VWAP read. Their mouse-over says which. A row with no figure shows a dash, and its mouse-over says why. | `src/gui/main_tabs/fold_tranches_tab_surface.py, in fold_projected_accumulation` |
| Fold Tranches: Surplus, Re-zero $, Cap room | Surplus is what the tranche keeps after it re-zeroes its units at Re-zero $, buy fee included. Re-zero $ is the tranche's rebuy price at the distance the bot re-zeroes at, which is the plain Minimum Opposing Trade Distance. If the tranche's dollars cannot buy its units back there, the row shows the lower price where they can. Cap room is the room Max Growth Per Cycle leaves this cycle. On a row below the venue VWAP, Projected Accumulation is the smaller of Surplus and Cap room, divided by Re-zero $ times one plus the buy fee. Each figure works from the value the row shows, so you can check the sum by hand. | `src/gui/main_tabs/fold_tranches_tab_surface.py, in held_projection` |
| Fold Tranches: Wire Credits column | The credits loaded into that tranche. | `src/gui/main_tabs/fold_tranches_tab_surface.py, in wire_cell` |
| Fold Tranches: Wire Credits field | The Fold-Tranche Cycle Health box shows the credits parked in the bot's Wire Credit bucket, over the credits loaded into its open Fold Tranches. The parked figure is the Pending wire credits figure on the Bot Swarm tab. The loaded figure is the sum of the Wire Credits column. | `src/gui/main_tabs/fold_tranches_tab_surface.py, in wire_credit_split` |
| Fold Tranches: Surplus past the Cap Room field | The Fold-Tranche Cycle Health box shows the Surplus that the Cap Room kept out of the Target Balance, added fold by fold. It grows no Target. | `src/gui/main_tabs/fold_tranches_tab_surface.py, in surplus_past_cap_text` |
| Fold Tranches: Standing Profits field | On a Whole Unit Scrumming bot, the Fold-Tranche Cycle Health box shows the dollars in the bot's Standing Profits bucket. It also shows how many of its open Fold Tranches are Standing Tranches. A standard Scrumming bot's box shows neither. | `src/gui/main_tabs/fold_tranches_tab_surface.py, in owns_standing_profits`; `src/gui/main_tabs/fold_tranches_tab_surface.py, in standing_profits_text` |
| Fold Tranches: tranche budgets | The Fold-Tranche Cycle Health box shows the Fold Tranche Budget, the Stack Tranche Budget and the Total Tranche Budget. Each adds up the dollars its side's rows list. Then it shows the Wire Credits field and the Surplus past the Cap Room field, and on a Whole Unit Scrumming bot the Standing Profits field. Last, it checks the Fold Tranche Budget against Spendable: Within, Over in red, or a dash. The dash shows while either figure is not read, or while a Fold Tranche's dollars cannot be read. A budget's mouse-over names each tranche it leaves out, in both builds. A Paper or Simulator bot checks against that tab's SPENDABLE. | `src/gui/main_tabs/fold_tranches_tab_surface.py, in budget_rows` |
| Fold Tranches: Order, Filter | Order sets the row order. Filter hides the rows that do not match. | `src/gui/live_settings/fold_chrome.py, in build_fold_row_controls` |
| Fold Tranches: Arbiter button | Flips one label on an Extractor tranche, and moves no money. | `src/gui/live_settings/fold_tranches_tab.py, in FoldTranchesTabMixin._on_arbiter_toggle_clicked` |
| Stack Tranches | The Stack Tranches and their counters. Clear keeps a tranche that holds an open order. Clear Lifetime Counters asks first. | `src/trading/scrumming_bot.py, in ScrummingBot.clear_stack_tranches` |
| Stack Tranches: buckets | The Stack-Tranche Cycle Health box shows the Fold, Stack and Total Tranche Budgets, the same rows the Fold Tranches tab shows. Then it shows an Extractor Credits row: the dollars of Extractor profit the bot's Stack Tranches hold, and how many hold some, or none yet. | `src/gui/main_tabs/stack_tranches_tab_surface.py, in stack_budget_rows` |
| Stack Tranches: Extractor Credits column | The dollars of Extractor profit spread onto that Stack Tranche, or a dash while it holds none. The profit already raised the Target Balance, and the credit sends no order. | `src/gui/main_tabs/stack_tranches_tab_surface.py, in credit_cell` |
| Stack Tranches: Fire | Sells the tranche's open units at market, held to the units above the Target Balance less this bot's open sales. Fire refuses while price sits under the tranche's price, while the hard breaker holds, on a price past its age limit, and while New Trading Rule 1 holds a sale. A refused Fire writes one MANUAL STACK FIRE REFUSED line. | `src/trading/scrumming_bot.py, in ScrummingBot.manual_fire_stack_tranche` |
| Stack Tranches: Delete | Clears that one tranche the way Clear Stack Tranches does, and asks first. It places no order. A tranche that holds an open order keeps its Delete off. | `src/gui/live_settings/stack_tranches_tab.py, in StackTranchesTabMixin._clear_stack_tranches` |
| Stack Tranches: Projected Accumulation | The tokens a Stack Tranche's sale gains, when its dollars buy the units back at its price less the Minimum Opposing Trade Distance, after both fees, held to Max Growth Per Cycle. This column comes after Age. A cancelled Stack Tranche and a Shadow Tranche show a dash, and the mouse-over says why. | `src/gui/main_tabs/stack_tranches_tab_surface.py, in stack_projected_accumulation` |
| Stack Tranches: the table | Each Stack Tranche is one row of a table drawn like the Fold Tranches table. It has the same header, row height, row colour, border and centred cells, in both builds. The columns are #, Target Price, Size, a dollars column, Mode, Status, Fill Price, Age, Projected Accumulation, Re-zero $, Extractor Credits, Fire and Delete. The dollars column holds the Stack Tranche's dollars at the bot's dollar rate. That is its unfilled units at its Target Price, with those of each order joined to it. It reads $0.0000 once the tranche is filled or cancelled. Re-zero $ is the Stack Tranche's sale price, less the distance the bot re-zeroes at. A Stack Tranche row shows no Surplus, Cap room or Wire Credits. The Status cell shows filled in green and cancelled in light red. | `src/gui/main_tabs/stack_tranches_tab_surface.py, in stack_table`; `src/gui/main_tabs/stack_tranches_tab_surface.py, in STACK_COLUMNS` |
| Stack Tranches: Shadow Tranches | A summary row, and one detail row for each Shadow Tranche the bot holds. | `src/gui/main_tabs/stack_tranches_tab_surface.py, in compose_shadow_rows` |
| Fold Tranches, Stack Tranches: layout | Every field of a tranche row sits centred, in a column as wide as its widest text. A column name breaks onto more lines at its spaces where its cells are narrower than the name. On both builds, the window opens wide enough to show a whole tranche row, up to the width of the screen. | `src/gui/main_tabs/bot_live_settings_surface.py, in page_open_width_px`; `src/gui/main_tabs/fold_tranches_tab_surface.py, in header_lines`; `src/gui/live_settings/fold_chrome.py, in fit_tranche_headers` |
| Bot Swarm | Read-only: the wires, the lifetime totals, the pending credits and the recent transfers. You change wires on the main Swarm tab. | `src/gui/live_settings/bot_swarm_tab.py, in BotSwarmTabMixin._create_bot_swarm_tab` |
| Market Inspector | Read-only: this bot's card from the Market Inspector's last scan. | `src/gui/main_tabs/market_inspector_tab_surface.py, in per_bot_view` |
| Phantom Bots | Three controls that wait for Apply, and the phantoms' state. A running phantom keeps its timeframe until the bot restarts. | `src/trading/scrumming_bot.py, in ScrummingBot.update_phantom_config` |

Fire on the Fold Tranches tab buys with the tranche's own sale dollars. Its confirmation shows that figure as Buy. New Trading Rule 1 refuses that Fire while the forming candle is green. Then the Manual Fire refused box names the rule, and says to press again when the candle's colour allows the trade.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.manual_fire_tranche`

When the venue holds a Fire's buy open with no fill yet, both builds show the Manual Fire placed box. It names that open order.

Code: `src/gui/main_tabs/fold_tranches_tab_surface.py, in FIRE_PLACED_TITLE`

The tab's Fold Tranche Budget reads the dollars of every open Fold Tranche, with the wire credits fed in. Clear Wire Credits asks first. Its box says that the press moves no money and places no order, and that the credit is no longer fed into a Fold Tranche.

Code: `src/gui/main_tabs/fold_tranches_tab_surface.py, in budget_rows`; `src/gui/live_settings/fold_tranches_tab.py, in FoldTranchesTabMixin._on_clear_wire_credits`

Each Fire that leaves the window shows the Manual Fire dispatched box, in both builds. The box names the bot's own venue as the one whose answer it waits for. It says that orders on that venue may take several seconds at busy times.

Code: `src/gui/main_tabs/fold_tranches_tab_surface.py, in fire_dispatched_text`

On both builds, the Status tab draws Active Buys and Active Sells from the bot's counts of open orders, each time it draws. Qt draws it when the window opens. The browser build draws it when the page loads, and after each press.

Code: `src/gui/react_bot_live_settings.py, in tab_payload`

The Status tab's trade row reads Total Trades / Fills on both builds. It shows the bot's trades and, after a slash, its fills, where an order filled in pieces. It takes those words from the name that the header and the bot list use.

Code: `src/gui/main_tabs/live_status_tab_surface.py, in TOTAL_TRADES_ROW_LABEL`

Each wire row on the Bot Swarm tab ends in a Carries money cell. Yes shows the dollars the wire takes out of the Profit of a sale the size of the scrumming interval. It also shows the dollars the wire carries now, until they reach a whole cent. No names why the wire carries nothing. Its target trades another wallet, or no bot with that id is in the fleet, or such a sale leaves no Profit.

Code: `src/gui/main_tabs/bot_swarm_tab_surface.py, in carry_text`

```python
if carry.idle_reason is None:
    return CARRIES_FORMAT.format(
        share=carry.share_usd, profit=carry.profit_usd, carried=carry.carried_usd
    )
return IDLE_FORMAT.format(reason=carry.idle_reason)
```

### A running Extractor

The Extractor's Settings tab draws Trading Fee % under Base Currency Extractor Settings. Then it draws the five Extractor rows, and no Scrumming row. The engine reads only those five rows and Trading Fee %.

Code: `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._create_extractor_settings_tab`; `src/trading/extractor_bot.py, in ExtractorBot.tick`

A started Extractor ranks its watch list when a refresh is due. It reads each watched pair's candles through its venue. On a bearish reading, it buys one round in the first such pair, once per tick. On a bullish reading of an open position, it sells the Exit % share of that position. It sells only while that sale returns more base currency units, after the fee, than that share's cost.

Code: `src/trading/extractor_bot.py, in ExtractorBot.tick`; `src/trading/extractor_bot.py, in ExtractorBot._fire_artillery`; `src/trading/extractor_bot.py, in ExtractorBot._evaluate_open_position`; `src/trading/bot_container.py, in BotContainer._get_ohlcv`

| Control | What it shows or does | Code |
| --- | --- | --- |
| Pool color | Green with nothing open. Yellow with positions open. Red with one or more positions in drawdown. | `src/trading/extractor_bot.py, in ExtractorBot.pool_color` |
| Chunk size, Chunk free | The chunk in base currency units and in dollars, and the base currency units that sit in no position. | `src/gui/live_settings/positions_held_tab.py, in PositionsHeldTabMixin._create_positions_held_tab` |
| Lifetime extracted | The running gain in base currency units from sales. | `src/trading/extractor_bot.py, in ExtractorBot._book_exit` |
| Position rows | Pair, state, units held and the dollar size at entry. Current and its change are priced at the average buy price, so neither follows the market. | `src/trading/extractor_bot.py, in ExtractorBot.positions_for_gui` |
| Fire, per position | After Yes, it sells the whole position at market and skips the profit check. A price past its age limit when the sale starts sells nothing, and the log says to press it again. | `src/gui/live_settings/positions_held_tab.py, in PositionsHeldTabMixin._on_fire_position`; `src/trading/extractor_bot.py, in ExtractorBot.manual_fire_position` |
| Reset All Breakers, Self-Destruct | An Extractor has neither, and its Settings tab draws neither button. | `src/gui/main_tabs/live_settings_tab_surface.py, in SCRUMMING_BUTTON_GROUPS` |

### Two mechanisms with no control on this tab

The Fair Value Gap reading has no control, and nothing builds it.

Code: `src/trading/indicators/fvg.py, in FVGIndicator`

Boost Fold has no control either. The crypto engine sets its fields to zero and reads none of them.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.__init__`
