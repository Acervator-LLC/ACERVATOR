# System Architecture and Features Catalogue

Acervator features a semi-modular / layered design that nests a hyper-vigilant trading engine capable of operating in multiple investment domains simultaneously and all from one terminal. The Main Window contains all of the various subsections found in each subsystem tab. As it stands the existing and planned subsystem tabs are: Simulator, Paper Trading, Trading (Live), Market Inspector, Bot Swarm, Asset Charts, History, Console, Proof of Accumulation (PoA), and System Status. Most of these subsystems interact with each other to some degree with key isolations existing between the three trading tabs and their wiring to Market Inspector, Bot Swarm, and History.

Now: the bar draws eleven tabs in this order: Sim, Paper, Live, Charts, Inspector, Swarm, PoA, Quint, History, Status and Console, and PoA and Quint open no screen (`src/gui/main_tabs/main_window_surface.py, in BAR_TAB_ORDER`).

## The mark

![The Acervator mark, the sigil the splash screen paints at launch.](splash-mark.png)

The splash screen paints this mark at launch (`src/gui/main_tabs/splash_screen_painter.py, in compose_still`).

## Trading Tab

Here you see the first subsystem we are going to cover and this will primarily be due to familiarizing the prospective investor or user with the core trading philosophy and strategies that drive Acervator. To begin, the platform runs locally on whichever hardware is selected. A single authorization phase requiring a purchased license key will be the only non-exchange communication the application will ever need. The user’s keys and secrets are stored locally and encrypted after API handshake verification passes which allows the chosen exchange to be initialized. At a later development stage, I have plans for dedicated hardware that uses a hardware key for quick boot into a given user’s account and also allows the platform to run in isolation under Linux.

Now: no license check exists, and beyond the exchanges the app calls news feeds, CoinGecko and Yahoo Finance, plus AI, alert and posting services when you switch them on (`src/gui/crypto_news_ticker.py, in fetch_one`).

### Download and open the application

Every build is on the
[Releases page](https://github.com/Acervator-LLC/ACERVATOR/releases). The
newest release holds six files, two for each system, and nothing needs
installing. Pick one file by how its name ends.

| the file ends with | your computer | interface |
|---|---|---|
| `-qt-windows.zip` | Windows | Qt |
| `-react-windows.zip` | Windows | React |
| `-qt.dmg` | macOS | Qt |
| `-react.dmg` | macOS | React |
| `-qt.AppImage` | Linux | Qt |
| `-react.AppImage` | Linux | React |

On Windows, right-click the zip, choose Extract All, open the folder it makes,
and double-click the program inside. Windows says *Windows protected your PC*
the first time, because the program carries no paid code-signing certificate.
Click More info, then Run anyway.

On macOS, double-click the disk image and drag Acervator to the Applications
folder. macOS refuses the first launch, because the application carries no
Apple Developer signature. On macOS 15 and later, open System Settings, choose
Privacy & Security, click Open Anyway, then confirm. On macOS 14 and earlier,
right-click the application, choose Open, then choose Open again.

On Linux, the file is for a standard 64-bit PC (x86_64). Right-click it and
choose Properties to mark it as runnable. In GNOME Files, turn on Executable as
Program. In other file managers, open Permissions and tick the box that lets
the file run as a program. In a terminal, `chmod +x` on the file does the same.
Then double-click it.

An AppImage opens through FUSE, which the `fuse3` package installs. Where FUSE
is not available, start the file from a terminal with
`--appimage-extract-and-run` after its name.

You take each of these first-launch steps once per download.

`.github/workflows/release.yml, in the publish job`

```python
PLATFORM = {".zip": "Windows", ".dmg": "macOS", ".AppImage": "Linux"}
INTERFACE = {"qt": "Qt", "react": "React"}
```

![The Trading tab, with Privacy Mode on.](p15-i0.png)

1 - Add Exchange - User provides valid API key and secret for target exchange - Platforms validates with an API handshake - Exchange Initializes

Now: most crypto exchanges must pass a live balance check before the key is saved, most broker keys save unchecked, and blank key rows add the exchange with no key. Its tab appears when the Settings window closes (`src/gui/settings_dialog.py, in SettingsDialog._add_exchange`, `src/gui/main_window.py, in MainWindow._sync_exchange_tabs`).

After an exchange is connected to the platform, bots can be added to target entire or portions of existing positions as well as using standing liquidity to enter positions for the first time. The two primary bots used by Acervator are known as Scrumming and Extractor with the conceptual Modulus Bot to be added later. The first two are the active traders that continuously interact with the market whereas the Modulus Bot will be a macro-strategic interface designed to trigger portfolio-scale shifts in response to custom market signals and it can best be visualized as a modular synthesizer with investment and market-specific functions.

### Scrumming Bot

If Acervator has a crown jewel, this is it. The scrumming bot is what houses and executes the harvest-fold method and the harvest-fold method is what leads to the creation of the platform itself. All else stems from this origin point and the simple revelation that allowed the method to be discovered (or probably rediscovered) by nonmathematical eyes. Instead of paying attention to what my entire portfolio was doing, I opted to start focusing on a single position until I had found a strategy that was more reliable than Grid Bots or standard speculation. I was convinced such a method existed and thought it absurd that price charts could not be played better when there was obviously so much room for improvement. You do not have to predict the market. You flow and mold your portfolio to it as time goes. Scrumming allows profits to be shaved off, held and re-investment in a cyclical, reliable manner that sizes its trades in direct proportion to actual market movement as it relates to position value drift. Trading in this manner allows a fixed balance for a position to be maintained and asserts the truth that “Position X is Y value. Any deviation from Y is a Target Delta and is subject to a Scrum (Sell) or Fold (Buy).” The primary weaknesses to this strategy are not have an equal amount of liquidity to the position value (a $500 Scrumming Bot should be supported by $500 of liquidity when initialized) and severe market downturns will little or no short term upside which can lock most liquidity for the position into the Target Asset. Scrumming is a survival strategy and is directionally agnostic but also depends on the market to cycle. I also refer to this simply as Accumulation Trading.

### Scrumming Bot Terms

Target Balance - The initial value of the position to be taken or controlled by the Scrumming Bot. The bot will monitor the market for bullish or bearish conditions, check for Target Balance deviations (Target Delta), and re-zero back to the set point. It will repeat this until stopped by the user or some other market condition.

Target Delta - The amount by which a position value has drifted from the Target Balance. The Target Delta is denoted by the Ammo column under the Scrumming Bot list of the Trading Tab. This is the amount of value that will be fired during the appropriate market conditions.

Now: a scrum fires the Target Delta, and so does a calibrating fold inside the zone with no tranche queued; an ordinary fold fires its queued tranche dollars instead (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_execute_fold`).

**The Now line above is overtaken.** It is not edited and not removed.

Now: a scrum fires the Target Delta, and so does every fold the gate chain arms. The fold buys the whole Target Delta once it is past the Scrumming Interval, whatever Fold Tranches are queued, and they stay queued unchanged. Only the Position Ceiling taper sizes it down (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_fold_target_delta`).

**The words "and they stay queued unchanged" in the Now line above are overtaken.** They are not edited and not removed.

**On a market that trades only whole units, the words "a scrum fires the Target Delta", "The fold buys the whole Target Delta once it is past the Scrumming Interval" and "Only the Position Ceiling taper sizes it down" above are overtaken.** They are not edited and not removed.

Now: on a market that trades only whole units, a scrum and a fold wait until the Target Delta reaches the larger of the Scrumming Interval and the Single Unit Tolerance, one unit's price. Each then trades the whole units the Target Delta holds, rounded down, so the position lands within one unit's price of the Target and never past it. Where the Position Ceiling taper leaves less than one whole unit, the fold holds and names position-ceiling(fold-taper) (`src/trading/scrumming/sizing.py, in tolerance_units`).

Now: the fold pays each unmarked queued Fold Tranche whose rebuy price its price reaches. A Fold Tranche whose rebuy price sits under the fold's price stays queued unchanged, and no Fold Tranche changes the size of the fold (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._reached_fold_plan`).

Scrum - To sell an amount from an investment position that allows it to return to its initial price level. This never closes the position. This is the first half of the infinitely divisible circle that can persist for such positions in a healthy market.

Fold - To buy an amount for an investment position that allows it to return to its initial price level. This also drives Compounding Growth based on Local Volatility and is restricted by the Maximum Growth Per Cycle setting which has been set to a conservative 1% globally for Acervator’s live test and development run.

Now: each fold spends queued tranche dollars whose rebuy price the market has reached, up to the growth room left this cycle, so the Target Delta does not size it (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_execute_fold`). A buy goes out only when the venue's free balance of its quote currency, read just before the send, covers the buy's price times its amount; otherwise nothing is sent and the log names both figures (`src/exchange/ccxt_connector.py, in CCXTConnector.place_order`). The fee is not counted, so a buy that fits only without its fee still reaches the venue, which refuses it. Every venue call of a fold's buy, from its open-orders read to its send, waits its turn in the venue's call queue, and a full queue does not refuse it; a balance the venue does not confirm still refuses the buy (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_buy`).

**The first sentence of the Now line above is overtaken.** It is not edited and not removed.

Now: a fold buys the whole Target Delta. Queued Fold Tranches neither hold it nor size it, and they stay queued unchanged, so a fold from the tick pays no Fold Tranche back and grows no Target (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_calibrating_fold`).

**The words "and they stay queued unchanged, so a fold from the tick pays no Fold Tranche back and grows no Target" in the Now line above are overtaken.** They are not edited and not removed.

Now: a fold from the tick spends the dollars of each queued Fold Tranche its price reaches, at its own fill price. What those dollars hold past the fold's cost and fee is Surplus, and only Surplus grows the Target, under Max Target Growth %. A marked Fold Tranche stays queued, and a fold that reaches no Fold Tranche grows no Target (`src/trading/scrumming/sizing.py, in tranche_surplus_usd`).

`src/trading/scrumming/sizing.py, in gain_after_fees_usd`

```python
    fee = as_finite_float(buy_fee_pct)
    if fee is None:
        return 0.0
    return max(0.0, dollars_usd - restore_cost_usd(units, price, fee))
```

Now: a fold that the gate chain arms and that sends no order writes one gate row. Its fold blocker names why: below_interval(fold), fold-no-deficit, position-ceiling(fold-taper), the open order that holds it, or fold-buy-refused with the refusal's cause in brackets (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._record_fold_hold`, `src/trading/gate_vocabulary.py, in refused_blocker`).

Now: a scrum that the gate chain arms and that sends no order writes one entry in the gate record too. Its scrum blocker names why: below-minimum(scrum), the open order that holds it, or scrum-sale-refused with the refusal's cause in brackets (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._record_scrum_hold`).

```python
self._last_gate_state.update(scrum_armed=False, scrum_blockers=[hold])
```

Now: an open order this bot sent holds a scrum or a fold when the units it leaves the trade are none, or fewer than the venue's minimum order. The blocker in the gate record then names that order: its id, its side, its unfilled units and its price. A scrum or a fold that an open order the bot did not send refuses names that order in the same words (`src/trading/gate_vocabulary.py, in open_order_hold`).

`src/trading/gate_vocabulary.py, in OPEN_ORDER_HOLD_FORMAT`

```python
OPEN_ORDER_HOLD_FORMAT = "open order {order_id}: {side} {units} at ${price}"
```

![The wizard's first page: Trading Mode, with Scrumming selected.](p16-i0.png)

When the +New Bot button is pressed, the above window appears. Currently there are two “trading mode”

options (this will be change to Strategies). We are only interested in the Scrumming Bot at this point.

Now: the button reads +Bot (`src/gui/main_tabs/exchange_tab_surface.py, in ADD_BOT_LABEL`). The first page offers two options on the Crypto class, and every other class offers only its own Scrumming option (`src/gui/main_tabs/bot_wizard_surface.py, in mode_offer`).

![The wizard's asset page: exchange, base currency and target asset.](p17-i0.png)

After Scrumming / Accumulation is selected, next we are presented with Exchange, Base Currency, and Target Asset options.

Exchange - A privately and federally licensed financial platform that allows API interfacing for remote or automated trade execution.

Base Currency - This will be a National Currency, Stable Coin, or High Volume Crypto (A15, A14, BNB) for which multiple trading pairs are available on the selected exchange.

Now: the drop-down lists seven declared currencies first, then every other currency the venue quotes a market in, even with one pair (`src/gui/main_tabs/bot_wizard_surface.py, in base_items_for`).

Target Asset - This is the asset in which the scrumming bot bases its position. If $50 and A05 are selected, it will strive to maintain and compound against a balance of $50 in A05 until it is shut down or some other adverse market condition occurs.

### Trading Parameters

Next we come to the combined Scrumming Bot configuration page which has several sections for fine tuning how the specific instance behaves. Given that Acervator, at the time of this writing, is still in active development the description for each setting should be seen as a design intention should any issues be encountered.

![The Trading Parameters group of the wizard's parameter page.](p18-i0.png)

Order Visibility - Trades are listed on the order books or tracked internally to the platform.

Now: each order takes its own id, so the venue cannot hand back an order it has already answered. A lost send keeps its id for a retry of the same decision at any size or price, until an order comes back for it or the holdings audit finds its units and books them. A send the venue refuses gives its id back unless an earlier send under that id went unanswered, and the log names each id as it ends. A rate limit, a refused nonce, a send ccxt stops before the request and a closed connector count as refusals, while a timeout, an unreachable venue, an unreadable answer and a plain venue error keep the id, as the order may stand (`src/exchange/ccxt_connector.py, in order_stayed_home`). A fold or a tranche fire names the tranches it buys, and an earlier order that comes back pays the queue by units (`src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._settle_lost_order`). Another bot's audit leaves the units of an unanswered buy alone (`src/trading/container/aggregation.py, in FleetAggregationMixin.sum_sibling_tracked_units`). A venue that refuses a used id answers with that earlier order, read by client id. Where the read fails, the id stays held and each later try reads and sends nothing (`src/exchange/ccxt_connector.py, in CCXTConnector.place_order`).

A send that may have reached the venue and brought no order back writes ORDER LOST to the system log and the bot's log, naming its decision and id. An audit that reads units past the book while that id is held, and books none of them as that order, writes LOST ORDER UNMATCHED. The id's end writes LOST ORDER ENDED once, naming whether the venue answered a retry or the holdings audit booked it, and how many audits met it unmatched first (`src/exchange/idempotency.py, in UnansweredSend.ended_line`). Where the venue answered after one or more of those audits, the answer may hold units an audit already adopted, and the next audit takes them out (`src/trading/bot_container.py, in BotContainer._audit_next_tick`).

The venue's answer to that id first takes back what those audits moved on their own while it was held, up to the units the order filled, so the order books once at the venue's price. A buy's units leave the reconciliation lots those audits wrote, newest first, a sale's units go back to every lot, and the log writes LOST ORDER ANSWERED with the units (`src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._return_audit_adoption`). The holdings audit books a lost order only as the venue's own record of it, read by its id or, where the venue reads an order only by its own id as Coinbase does, found by its id among that market's orders since the send, at that order's fill price and with the fee the venue charged, and where that record cannot be read or found, still rests or moved other units, it books nothing as that order and the id stays held (`src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._lost_order_read`).

Aggressive Trading - Trades are priced so that they fill immediately. Trading like this is a bit like guerilla warfare. In and out before anyone notices.

Now: only Stack tranches in Order Book mode change, each going out as an immediate-or-cancel limit at its ladder price, and every other order ignores this box (`src/trading/scrumming_bot.py, in ScrummingBot._open_fold_stack`).

**The words "only Stack tranches in Order Book mode change, each going out as an immediate-or-cancel limit at its ladder price, and" in the Now line above are overtaken.** They are not edited and not removed.

Now: no bot offers this setting. A Stack Tranche sends no order of its own in either visibility, so the box changed no order, and it is gone from every wizard and settings tab in both builds. A saved bot that holds the setting loads without it (`src/trading/container/config.py, in _sanitize_deprecated_kwargs`).

Stack Mode - Stack Mode enables Stack Tranches which operate on the Sell or Scrum side. This forms the “upside” of the organic ladder structure whereas Fold Tranches form its “downside”.

Now: every filled buy ladders the units it bought above its fill, the first buy, a hedge, a Manual Fire and a calibrating fold among them. A buy that opens no ladder writes one bot log line that names why (`src/trading/scrumming_bot.py, in ScrummingBot._spawn_stack_from_fold`).

Now: a scrum sells the units above the Target as one sale, which re-zeroes the Target Delta, and it opens no Stack Tranche; only a buy opens them. No automatic sale takes the held units below the Target. Each new Stack Tranche is sized to the units above the Target at its own price, one under the venue's minimum is not placed, and each read cancels a resting one whose fill would cross the Target, lowest price first, before any other order goes out (`src/trading/scrumming/sizing.py, in units_above_target`).

Now: a Detonation sells down to the anchor Target and lowers the Target to it, and a Smart Ceiling sells nothing. Self Destruct and a dated contract's expiry close sell as they did before (`src/trading/scrumming_bot.py, in ScrummingBot.guarded_place_order`).

Now: New Trading Rule 1 holds a Detonation while the candle is red. Self Destruct and the expiry close still sell on any candle, because each exit sells everything (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_detonation`).

Now: a Manual Fire press that sells takes only the units above the Target at its read, past the bot's open sale orders at or under the price, as every automatic sale does. It first cancels each open Stack Tranche order whose fill after the sale would take the held units below the Target. With no such units, or fewer than the venue's minimum order, it sends nothing, and the bot log and its REFUSED line name why (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._manual_sale_plan`).

Now: New Trading Rule 1 refuses a Manual Fire press that would sell on a red candle or buy on a green one, and a Fold Tranche's Fire that would buy on a green one. Nothing is sent, the bot log line names the rule, and the press can be made again on a later read (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_manual_rebalance`).

Now: a filled Stack rung takes its units off the bot's lots in the same booking that lowers its holdings, in Order Book mode and in Internal mode, so the next buy's Layer 1 check reads the two in step (`src/trading/scrumming_bot.py, in ScrummingBot._reconcile_stack_tranches_visible`).

Now: each Stack rung records the size the venue rests after the market's size step, and books each piece of its fill once, when the venue first reports it. The holdings audit, the start-up read and the boot handshake book those pieces before they read the balance, and they adopt nothing while an order cannot be read (`src/trading/scrumming_bot.py, in ScrummingBot._reconcile_resting_orders`).

Now: in Internal mode, each settled piece of a scrum spends the pending Stack Tranches at or under its price, lowest price first, by the units it sells. A Stack Tranche the sale spends in full reads filled. One it spends in part keeps its open units, and the next read cancels them where their fill would take the held units below the Target. An Order Book Stack Tranche fills on the venue, and the scrum sells around it (`src/trading/scrumming_bot.py, in ScrummingBot._spend_rungs_by_sale`).

**The words "past the bot's open sale orders at or under the price" in the Manual Fire Now line above, and "and the scrum sells around it" in the Internal mode Now line above, are overtaken.** They are not edited and not removed.

Now: no open Stack Tranche order shrinks or holds a scrum, a distribution sale or a Manual Fire sale. Each takes the units above the Target at its read, past only the sales the bot already sent that still rest at or under the price. Before the sale goes out, each open Stack Tranche order whose fill after the sale would take the held units below the Target is cancelled. Where the venue refuses that cancel, nothing is sold until the next read books what the order did (`src/trading/scrumming_bot.py, in ScrummingBot._clear_room_for_sale`).

`src/trading/scrumming_bot.py, in ScrummingBot._clear_room_for_sale`

```python
        past = past_target_after_sale(
            RestingSale(price, units),
            self._held_sales(),
            self._open_stack_sales(),
            self._current_holdings,
            self._target_balance,
            float(self._quote_to_usd or 1.0),
        )
```

**The words "every filled buy ladders the units it bought above its fill" in the first Stack Mode Now line above are overtaken.** They are not edited and not removed.

Now: a scrum writes on each Stack Tranche it leaves unfilled or part filled that it left it. The next buy opens no ladder while one stands. The lowest-priced one in Internal mode grows instead by that scrum's profit against the buy, in units, held to the units above the Target. An Order Book one keeps its open order as it stands, and the lowest-priced one gets one more open order of those units at its price, joined to it. That order takes only the room above the Target that every resting sale leaves, and one under the venue's minimum is not sent. A refused or unanswered order leaves the tranche as it was, and the bot log names why (`src/trading/scrumming_bot.py, in ScrummingBot._grow_standing_stack`).

`src/trading/scrumming_bot.py, in ScrummingBot._grow_standing_stack`

```python
        standing, grown, units, why = self._stack_growth(price)
        if grown is None:
            return False
        at = as_finite_float(grown.get("price")) or 0.0
        if units > 0.0 and holds_live_order(grown):
            why = await self._join_stack_order(grown, units)
        elif units > 0.0:
            grown["size"] = (as_finite_float(grown.get("size")) or 0.0) + units
```

**The words "in Internal mode" and "An Order Book Stack Tranche fills on the venue" in the Now line above on a scrum's settled pieces, the words "in Internal mode" and "An Order Book one keeps its open order as it stands, and the lowest-priced one gets one more open order of those units at its price, joined to it. That order takes only the room above the Target that every resting sale leaves, and one under the venue's minimum is not sent. A refused or unanswered order leaves the tranche as it was" in the Now line above on a buy that opens no ladder, and the code block above, are overtaken.** They are not edited and not removed.

Now: a Stack Tranche keeps no open order of its own in either visibility. Before a scrum's sale goes out, each Stack Tranche whose fill after the sale would take the held units below the Target is cancelled with no venue call, and each settled piece of the sale spends the pending ones at or under its price. The next buy grows the lowest-priced standing one in its own size. One that still holds an order sent before this change does not grow until the venue closes that order, and the bot log names why (`src/trading/scrumming_bot.py, in ScrummingBot._grow_standing_stack`).

`src/trading/scrumming_bot.py, in ScrummingBot._grow_standing_stack`

```python
        if units > 0.0 and holds_live_order(grown):
            why = (
                f"the one at ${at:.8f} still holds an open order this bot cancels at its "
                f"next read, so it does not grow, and that sale's profit stays in the "
                f"position"
            )
        elif units > 0.0:
            grown["size"] = (as_finite_float(grown.get("size")) or 0.0) + units
```

**The Now line above on open Stack Tranche orders and the code block under it are overtaken, and so are these words in the Now lines above: "Self Destruct and a dated contract's expiry close sell as they did before" on a Detonation, "because each exit sells everything" on New Trading Rule 1, "It first cancels each open Stack Tranche order whose fill after the sale would take the held units below the Target." on a Manual Fire sale, and "Before a scrum's sale goes out, each Stack Tranche whose fill after the sale would take the held units below the Target is cancelled with no venue call, and" on a Stack Tranche that keeps no open order.** They are not edited and not removed.

Now: a scrum, a distribution sale and a Manual Fire sale each count every open sale this bot sent, at any price, its Stack Tranche orders among them. Each takes the units above the Target less the units in those open sales. A Stack Tranche that holds no venue order counts in no sale. No sale cancels an open order or a Stack Tranche before it goes out, except the one order a Yes to a Manual Fire press's question names. Where those open sales leave a scrum or a distribution sale no units, or fewer than the venue's minimum order, nothing is sent, and its SCRUM HELD or DIST HELD line names the open sale with the highest price (`src/trading/scrumming_bot.py, in ScrummingBot._trade_room_units`).

`src/trading/scrumming_bot.py, in ScrummingBot._trade_room_units`

```python
        return units_above_target(
            self._current_holdings - self._open_order_units("sell"),
            self._target_balance,
            price,
            float(self._quote_to_usd or 1.0),
        )
```

Now: each read cancels a Stack Tranche that holds a venue order and a Stack Tranche a sale opened. It also cancels each other Stack Tranche, and each open scrum, distribution or Manual Fire sale this bot sent, whose fill would take the held units below the Target. It cancels them lowest price first, and no read cancels any other open sale this bot sent (`src/trading/scrumming_bot.py, in ScrummingBot._sales_to_cancel`).

Now: a Detonation sells the units above the anchor Target less the units in the open sales this bot sent. Where those open sales leave it no units, or fewer than the venue's minimum order, nothing is sold, and the DETONATION HELD line names the open sale with the highest price (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_detonation`).

Now: Self Destruct sells the asset's whole venue balance less the units in the open sales this bot sent, and those open sales stay at the venue. Where they hold every unit, nothing is sold, and the SELF-DESTRUCT HELD line names the open sale with the highest price (`src/trading/scrumming_bot.py, in ScrummingBot.self_destruct`).

Now: a dated contract's expiry close sells the position less the units in the open sales this bot sent, and those open sales stay at the venue. Where they leave no units, or fewer than the venue's minimum order, nothing is sold, and the EXPIRY CLOSE HELD line names the open sale with the highest price (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_expiry_close`).

Split Distance - This setting determines the spacing between tranches if Tranche Spread (not available yet) is being used.

Now: Split Distance sets the percent gap between Stack tranches while Stack Mode is on, and no Tranche Spread row exists (`src/trading/stack_math.py, in ladder_offsets_pct`).

Tranche Spread - This allows a given Scrum or Fold to divide its result X# of times across multiple incremented (as dictated by Split Distance) positions.

Now: no Tranche Spread row exists; Stack Mode splits a buy's units across rising prices, and a scrum goes out as one order (`src/trading/stack_math.py, in split_scrum_into_tranches`).

Tranche Count - This can also be referred to as Spread Count. It determines how pieces a given Scrum or Fold is split into and distributed across incremented tranches as opposed to just one.

Now: Tranche Count is the sell tranches one Stack ladder aims for, 2 to 20, and a fold buys in one order (`src/trading/scrumming_bot.py, in ScrummingBot._spawn_stack_from_fold`).

Spacing - This adds a scaling factor Split Distance and works in conjunction with Tranche Spread and Tranche Count to induce curves and more aggressive growth within the ladder structure.

Now: Spacing multiplies Split Distance tranche by tranche: Linear 1, 2, 3; Quadratic 1, 4, 9; Exponential 1, 2, 4 (`src/trading/stack_math.py, in level_multipliers`).

Personal Hold - Setting to be removed.

Now: no Personal Hold row or config field exists, and the bot drops a saved value when it loads (`src/trading/container/config.py, in _sanitize_deprecated_kwargs`).

![The Scrumming Settings group.](p19-i0.png)

Scrolling down we next find the first block of Scrumming Settings. These are the core or basic metrics for a Scrumming Bot.

Opposing Trade Interval - Establishes the minimum travel distance required by price action from the point a given trade in order the next trade of the opposite type to occur.

Now: a scrum needs this share of target as Target Delta, and after a fold this interval plus the fee; a fold rebuy adds Band Travel, and the distance is at least two fees (`src/trading/scrumming/sizing.py, in eligible_fold_tranches`).

**The clause above on a fold rebuy is overtaken for the live bot.** It is not edited and not removed.

Now: a fold from the tick pays no Fold Tranche back, so Band Travel sets no live fold. A fold needs the Target Delta past this interval, and after a scrum the Minimum Opposing Trade Distance still holds it (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_fold_target_delta`).

**The words "a fold from the tick pays no Fold Tranche back, so Band Travel sets no live fold" in the Now line above are overtaken.** They are not edited and not removed.

Now: a fold from the tick pays each unmarked queued Fold Tranche whose rebuy price, this interval plus the fee and Band Travel under its sale price, its price reaches. The interval and the Minimum Opposing Trade Distance still decide whether it fires (`src/trading/scrumming/sizing.py, in eligible_fold_tranches`).

BB Tolerance - Determines the minimum distance of the Bollinger Band extent price action must be in order for a trade action to occur.

Now: BB Tolerance sets how close to a band, as a percent of price, price must sit to count as at that band. It counts only on the side the Target Delta points to, and it also sets the Landing Strip (`src/trading/indicators/bb_proximity.py, in band_zone`).

Now: inside that zone the vote sets when the bot trades, never whether. The bot waits while the vote reads price going deeper, and trades the size that re-zeroes the Target Delta once it reads price slipping out (`src/trading/vote_boost.py, in zone_timing`).

**The words "The bot waits while the vote reads price going deeper" in the Now line above are overtaken at the band itself.** They are not edited and not removed.

Now: inside the zone the bot also reads the live band. This is the panel's own Bollinger Bands over the candles the bot holds, with the read price as the close of the forming candle, so the touch adds no venue read. A touch counts at the first read where price, or the highest or lowest price read inside the forming candle, sits at or past that band on the Target Delta's side, so a wick between two reads counts. The bot then re-zeroes the whole Target Delta in one trade, whatever the vote reads, unless a continuing trend holds it. It is a fold at the lower band and a scrum at the upper band (`src/trading/band_touch.py, in touch_read`).

Now: a continuing trend holds a touch while the two newest closed candles both touched that band and the newer closed the move's way with a larger body than the older. A touching candle that loses momentum, with a smaller body or the other colour, ends the hold, so the next touch re-zeroes. The same reading holds a scrum at the upper band and a fold at the lower band, and it adds no figure of its own (`src/trading/band_touch.py, in band_walk`).

```python
older, newer = closed[-2], closed[-1]
if not (
    band_reached(older, bands[-2], side) and band_reached(newer, bands[-1], side)
):
    return False
way = 1.0 if side == SCRUM_SIDE else -1.0
body = (newer.close - newer.open) * way
return body > 0.0 and body > (older.close - older.open) * way
```

Now: a band that moves faster than its normal pace marks a large candle, and the bot holds the fire until a read where the band steadies. The normal pace is the median move of that band edge over the last 20 closed candles. The fire holds while the edge's move since the last read, scaled to one candle, is more than 4.58 times that pace. That figure is the cut that best split large candles from ordinary ones over 317,291 stored 5-minute touch steps (`src/trading/band_touch.py, in BAND_PACE_MULTIPLE`).

`src/trading/band_touch.py, in touch_side`

```python
if delta > 0 and price >= band.upper:
    return SCRUM_SIDE
if delta < 0 and price <= band.lower:
    return FOLD_SIDE
return ""
```

**The words "and the bot holds the fire until a read where the band steadies" in the Now line above this block are overtaken.** They are not edited and not removed.

Now: the band-pace hold keeps the fold side only. At the first read at or past the upper band, the scrum is never held for the band's pace, however fast the band moves. A fold at the lower band still waits for a read where the band steadies (`src/trading/gate_chain.py, in build_scrumming_fold_chain`).

`src/trading/gate_chain.py, in GateChain.releases`

```python
if ctx.band_touch and not (ctx.band_racing and self._has_band_pace):
    rules.append((BAND_TOUCH_RELEASE, TOUCH_RELEASED_GATES[self._side]))
```

Now: New Trading Rule 1 holds the band touch while the candle is the wrong colour: no scrum at the upper band while the forming candle is red, and no fold at the lower band while it is green. From the first read of a new candle the bot knows its open, so a touch at a candle's start goes out ([07-indicators.md](07-indicators.md#new-trading-rule-1), `src/trading/gate_chain.py, in CandleColourGate`).

Now: the vote reads the same candles as the live band. The bot asks its venue for 100 candles of its TA timeframe, once per candle. An interval with no trade between two candles the venue sent reads at the close before it, with volume 0. This is the previous-tick practice for an interval with no trade. The read price then closes the forming candle, so the vote follows the price inside the candle with no new venue read. A forming candle the venue has not sent yet opens at the first price the bot read inside it, the same open New Trading Rule 1 reads (`src/trading/band_touch.py, in vote_candles`).

`src/trading/band_touch.py, in vote_candles`

```python
filled = fill_empty_intervals(candles, timeframe_ms, count)
if not (math.isfinite(price) and price > 0.0):
    return filled
return live_candles(filled, price, now_ms, timeframe_ms, opened_at)[-count:]
```

Now: inside the zone, the zone timing reads the TA-IVP as an early reversal radar. Four readings count as a vote for the turn, not as a vote for price going deeper: the Vortex line of the move at its ceiling, the MACD histogram turning back toward zero, the Stochastic RSI %K saturated at that band, and a falling ADX with the DI of the move on top. The panel, Net, Comp and every gate outside the zone keep each indicator's own vote (`src/trading/vote_boost.py, in radar_signals`).

**The words "The panel, Net, Comp and every gate outside the zone keep each indicator's own vote" in the Now line above are overtaken for the MACD.** They are not edited and not removed.

Now: on the first bar of a new MACD histogram colour, the panel, Net, Comp and every gate read the MACD as a momentum reversal, inside the zone and outside it. A rising bar votes bullish and a falling bar votes bearish, at the larger of the MACD's own reading that way and how near price stands to the band on that side (`src/trading/vote_boost.py, in colour_turn_signals`).

Now: inside the zone the gate chain passes the TA gate, trend hold, ADX, the efficiency ratio and the z-score on a scrum, and the tranche gate, the TA gate and the z-score on a fold. Each of those lights reads overridden by band_zone. The phantom lock, the higher-timeframe defer, the Minimum Opposing Trade Distance and its two-fee floor, a queued tranche's rebuy price, a circuit breaker, the Price Age Limit, missing funds and the position ceiling still hold a trade (`src/trading/gate_chain.py, in GateChain.releases`).

**The words "a queued tranche's rebuy price" in the Now line above are overtaken.** They are not edited and not removed.

Now: a queued Fold Tranche's rebuy price holds no fold, and an activated Stack Tranche no longer sells in place of a scrum: an armed scrum sells the Target Delta, and the Stack Tranches stay queued (`src/trading/scrumming_bot.py, in ScrummingBot.tick`).

`src/trading/gate_chain.py, in ZONE_RELEASED_GATES`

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
        TranchesQueuedGate.name,
        TADirectionGate("fold").name,
        ZScoreExtremityGate.name,
    ),
}
```

**The words "and the Stack Tranches stay queued" in the Now line above this block are overtaken.** They are not edited and not removed.

**The `TranchesQueuedGate.name` entry in the block above is overtaken.** It is not edited and not removed.

Now: the fold chain holds no tranche gate, so inside the zone the fold side passes the vote and the z-score gate alone (`src/trading/gate_chain.py, in ZONE_RELEASED_GATES`).

```python
    "fold": (
        TADirectionGate("fold").name,
        ZScoreExtremityGate.name,
    ),
```

Now: the armed scrum spends the Internal-mode Stack Tranches at or under its price, as the Stack Mode lines say (`src/trading/stack_math.py, in sale_rung_spend`).

Now: at the band, the touch passes those gates, the zone timing and the higher-timeframe defer too, and each of their lights reads overridden by band_touch. At a touch only the continuing-trend gate reads the trend, and the band-pace gate holds a fold's touch while the band moves past its normal pace. The phantom lock, the Minimum Opposing Trade Distance, a circuit breaker, the Price Age Limit, the Target Balance on either side, the venue's minimum and size step, the cash for a fold, an open order on the same side and the position ceiling still hold it. The bot's log names each hold in one line (`src/trading/gate_chain.py, in GateChain.releases`).

`src/trading/gate_chain.py, in TOUCH_RELEASED_GATES`

```python
TOUCH_RELEASED_GATES: dict[str, tuple[str, ...]] = {
    side: ZONE_RELEASED_GATES[side]
    + (ZoneTimingGate(side).name, HTFDeferGate(side).name)
    for side in ("scrum", "fold")
}
```

Now: the band-pace gate holds a fold's touch only, and a scrum's touch is never held for the band's pace. The Minimum Opposing Trade Distance still holds a touch on both sides, and each other hold that Now line names still holds its own side. The sale then passes the slippage check, as [A sale and the venue's book spread](#a-sale-and-the-venues-book-spread) sets out (`src/trading/gate_chain.py, in HysteresisGate`).

Now: New Trading Rule 1 also still holds a trade inside the zone and at the band, on both sides: a scrum while the forming candle is red, and a fold while it is green (`src/trading/gate_chain.py, in CandleColourGate`).

Now: a visit opens when price enters the zone on the Target Delta's side with the Target Delta past the interval, and a fill on that side closes it. A visit with no fill stays open for the first read after price leaves the zone. On that read, with the Target Delta still past the interval, the bot takes the re-zeroing trade unless a safety hold stops it, and the log reads LATE TURN (`src/trading/vote_boost.py, in zone_visit`).

BB Proximity Boost - Raises the bar for waiting inside the zone as price nears the band edge.

Now: the bar for waiting is the vote's three-indicator line times one plus the boost share. This figure adds its percent times how close price sits to the band edge, from 0 at the zone's far side to 1 at the edge or on a BB Bullseye touch, and the box opens at 0% (`src/trading/vote_boost.py, in proximity_scale`).

Landing Strip Candles - Determines the strictness of Landing Strip detection. Minimum is three candles. Longer Landing Strips are historically more likely to indicate an impending market reversal than shorter ones assuming the taper remains intact or grows tighter.

Now: the box runs 2 to 10 and opens at 3; the band check reads it, and the shrinking-body check keeps its own fixed 3 (`src/trading/indicators/bb_proximity.py, in detect_bb_proximity`).

Landing Strip Boost - Raises the bar for waiting inside the zone for each tapering candle of the Landing Strip.

Now: a run of tapering candles at least Landing Strip Candles long adds this percent once per candle, up to 12 candles, and the box opens at 0.13% (`src/trading/vote_boost.py, in landing_strip_steps`).

TA Timeframe - This is the timeframe at which the bot operates and denotes the price chart it will monitor for trade decisions.

Target Balance - This is the intended starting and locked value for the investment position that the Scrumming Bot is controlling.

Now: Target Balance is the starting value and the anchor; fold surplus grows the live target above it, and Apply Changes can move both (`src/trading/scrumming_bot.py, in ScrummingBot._apply_fold_target_growth`).

Now: only Surplus grows the live Target. Surplus is the dollars of the Fold Tranches a fold reaches, less the fold's cost and fee at its own price. Surplus past the room that Max Target Growth % leaves in a cycle waits as standing surplus (`src/trading/scrumming/sizing.py, in tranche_surplus_usd`). A Manual Tranche Fire spends its tranche's own dollars, so it leaves Surplus only when it fills under its order price by more than the fee. A Manual Fire buy pays the Fold Tranches its price reaches the same way, a marked one among them, and its order adds to the Target Delta the growth their Surplus books (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_manual_rebalance`).

Max Entry Price - If the new bot does not detect the requisite amount (as dictated by Target Balance) of the Target Asset, this price threshold sets a limit at which it will attempt to perform the initiating Fold.

Now: every fold, hedge and entry buy refuses above this price; sells and a bot row's Fire never read it, and 0 means no ceiling (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_buy`).

Min Entry (Should Be Exit) Price - If the new bot detects a requisite amount (as dictated by the Target Balance) of the Target Asset, this price threshold sets a limit at which it will attempt to perform the initiating Scrum.

Now: every fold, hedge and entry buy refuses below this price; no sell reads it, and 0 means no floor (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_buy`).

Trading Fee % - This allows the trading fee for the target exchange to be set. This is added to Minimum Opposing Trade Distance to further ensure buys / sells are properly distant and that a given bot is not losing an excessive amount to fee chop in volatile but overly tight market regimes.

Now: the distance adds the larger of this box and the highest fee the venue has charged this bot, a box of 0 reads as 0.6, and it never falls under two fees (`src/trading/otd_math.py, in trading_fee_pct_from_config`).

Max Target Growth % - This determines the maximum amount of growth the Target Balance can increase in a given Market Cycle with a cycle being a Fold / Scrum / Fold sequence. Essentially any Fold preceded by a Scrum will be allowed to Fold an amount of profit back in and, if Surplus remains after the Target Delta is re-zero’d, it can be used to increase Target Balance up to this hard limit for that cycle. This is the organic compounding mechanic.

Now: a cycle ends at a plain scrum fill or at the opposite band extreme; this figure caps target growth and each fold order, and only a fold spends wire credits (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._book_scrum_fill`).

**The words "and each fold order" in the Now line above are overtaken.** They are not edited and not removed.

Now: this figure caps only the Surplus that grows the Target in one cycle. A fold from the tick buys the whole Target Delta, and Surplus past the cap waits as standing surplus until the next growth in a cycle with room adds it (`src/trading/scrumming/sizing.py, in target_growth_applied`).

`src/trading/scrumming/sizing.py, in target_growth_applied`

```python
    available = surplus + standing
    applied = min(available, room)
    return applied, max(0.0, available - applied)
```

Now: a fold writes on each Fold Tranche it leaves unfilled or part filled that it left it. The next sale queues no Fold Tranche while one stands. The one with the highest sale price grows instead by that sale's profit against the fold: its proceeds after the wires, past buying its units back at the fold's price with the buy fee. The rest of the sale's dollars stay out of the queue, and a later fold that reaches the tranche counts that profit in its Surplus (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._queue_sale_tranches`).

`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._queue_sale_tranches`

```python
        profit = left_cycle_profit_usd(proceeds_usd, sold_units, mark)
        grown["usd"] = (as_finite_float(grown.get("usd")) or 0.0) + profit
        grown[CYCLE_PROFIT_KEY] = held_cycle_profit(grown) + profit
```

Scrum Fold Ratio - This precedes Surplus calculation as described under Max Target Growth %. It determines how much of a given trade’s profits will be redistributed to directly contribute to its own organic compounding. Note that this does not interfere with normal Target Delta re-zeroing and is intended to only serve as a “cushion” to slow runaway compounding when Wire Credits are being received from multiple sources.

Now: on a plain scrum or cartridge sale this share of proceeds, after wire routing, queues for buy-back and the rest stays cash; a Stack tranche fill queues nothing (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._apply_scrum_fold_pct`).

**The Scrum Fold Ratio passage above and its Now line are overtaken.** Neither is edited and neither is removed.

Now: the Scrum Fold Ratio is retired, so no screen offers it and a sale's buy-back tranche keeps every unit it sold and every dollar the sale leaves after the wires; a saved bot that still holds a figure loads as if it read 100%, because the figure is dropped before the bot is built (`src/trading/container/config.py, in _sanitize_deprecated_kwargs`).

`src/trading/container/config.py, in _DEPRECATED_KWARGS`

```python
"wire_inflow_stack_pct",
"scrum_fold_pct",
```

![The Advanced Scrumming and Hedge Rebalance groups.](p20-i0.png)

Next are the “advanced” Scrumming settings which primarily affect when the bot is allowed to fire a trade. These can be thought of as “calibrating the scope”.

Detect Threshold - Intended as the point at which the bot “takes the safety off” and starts looking for a shot. To be re-evaluated.

Fire Threshold - The final Bollinger Band approach metric. Once satisfied, the bot can fire a trade.

BB Midline Gate - This is another, perhaps redundant layer, of Bollinger Band travel protection. It is different in that it is concerned with distance from the midline instead of the entire local width.

Read Rate - To be re-evaluated.

**The Detect Threshold, Fire Threshold and BB Midline Gate passages above are overtaken.** None is edited and none is removed.

Now: the three settings are retired, so no settings page or wizard draws them. A saved bot that still holds a figure loads as if it held none, because each figure is dropped before the bot is built (`src/trading/container/config.py, in _sanitize_deprecated_kwargs`).

Now: BB Tolerance is the one test of "at the band". The ramp reads FIRE while price sits inside the zone on the Target Delta's side, TRACK while the Target Delta is at or past Max Cartridge Size, and SEARCH otherwise (`src/trading/scrumming/target_ramp.py, in zone_ramp_mode`). The midline gate holds a trade on the phantom lock, inside the zone and out.

`src/trading/container/config.py, in _DEPRECATED_KWARGS`

```python
"scrum_detect_pct",
"scrum_fire_pct",
"bb_midline_gate",
"scrum_read_rate_min",
```

Now: Read Rate offers each candle size the bot's venue serves below the TA Timeframe, shortest first. In SEARCH the bot reads once per candle of it, and in TRACK, in FIRE and past Max Cartridge Size ten times as often. A saved size the venue does not serve, or a saved count of minutes, loads as the longest size offered, and a TA Timeframe of 1m reads at 1m (`src/exchange/timeframes.py, in read_timeframe`).

Now: where the saved size is one the venue does not serve, the settings page names the venue, the saved size and the size it now reads, until a new pick clears the line (`src/gui/live_settings/settings_tab.py, in SettingsTabMixin._add_read_rate_row`).

`src/exchange/timeframes.py, in read_timeframes`

```python
served = available_timeframes(exchange_id)
if ta_timeframe not in ALL_TIMEFRAMES:
    return served[:1]
cut = ALL_TIMEFRAMES.index(ta_timeframe)
below = tuple(tf for tf in served if ALL_TIMEFRAMES.index(tf) < cut)
return below or (ta_timeframe,)
```

**The Read Rate Now line and the block above are overtaken.** They are not edited and not removed.

Now: Read Rate offers one size, the size a bot's TA-IVP refreshes on outside the band zone: 1m for 5m, 5m for 30m, 30m for 1h and 1h for 1d. For another TA Timeframe it is the longest size the exchange serves below it, such as 5m for 15m, 1h for 2h and 2h for 6h. Outside the zone the bot runs its full check once per candle of that size, at the candle's start on the UTC clock. Inside the zone it runs it at each 5-second block. The ten-times rate of TRACK, FIRE and Max Cartridge Size is gone (`src/exchange/timeframes.py, in refresh_timeframe`).

`src/exchange/timeframes.py, in REFRESH_BELOW`

```python
REFRESH_BELOW: dict[str, str] = {"5m": "1m", "30m": "5m", "1h": "30m", "1d": "1h"}
```

Band Travel - Previously described. To be re-evaluated.

BB Bullseye Check - If current price and Bollinger Band thresholds are equal, the user can opt to perform a double-sized trade.

Now: a close within 0.5% of the band, or a wick within 0.2%, reads as the band edge for BB Proximity Boost, and no trade doubles (`src/trading/vote_boost.py, in band_touch`).

**The BB Bullseye Check passage above is overtaken.** It is not edited and not removed.

Now: BB Bullseye Check is retired, so no settings page or wizard draws it. A saved bot that still holds it loads as if it held none, because the key is dropped before the bot is built (`src/trading/container/config.py, in _sanitize_deprecated_kwargs`).

Now: the touch it named always counts. A close within 0.5% of the band, or a wick within 0.2%, reads as the band edge for BB Proximity Boost on every bot. Price at or past the live band fires one trade that re-zeroes the Target Delta, as the BB Tolerance lines above describe (`src/trading/vote_boost.py, in zone_side_boost`).

`src/trading/container/config.py, in _DEPRECATED_KWARGS`

```python
"scrum_read_rate_min",
"bb_bullseye_check",
```

Wire Inflow Stack - To be re-evaluated.

Now: no Wire Inflow Stack row or config field exists; incoming wire dollars spread evenly over open fold tranches, or park until a sale opens one (`src/trading/scrumming/wire_routing.py, in WireRoutingMixin.apply_wire_income`).

Hedge Rebalance Active - Determines if Current Price drifting below Initial Entry Price will have a limited amount of funds that can be used to keep re-zeroing the Target Delta at key bearish thresholds or areas of possible reversal.

Now: while ticked, the reserve reads no entry price and buys from 1% under target, past the interval or with a tranche queued, with band position under 0.40 and no bullish vote, and a bot that has made no first buy waits for the band and its own vote first (`src/trading/scrumming_bot.py, in ScrummingBot.tick`).

**The words "waits for the band and its own vote first" in the Now line above are overtaken at the band itself.** They are not edited and not removed. A bot with no first buy that reads price at or past the live lower band clears whatever its vote reads (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._first_buy_read`).

Hedge Balance - Sets a limit on the amount of additional liquidity a given bot is allowed to absorb when Current Price drifts below Initial Entry Price.

Now: Hedge Balance caps a dollar reserve separate from Target Balance; each hedge buy spends up to half of it, and 8% of compound growth refills it (`src/trading/scrumming_bot.py, in ScrummingBot.tick`). A hedge or an entry holds its dollars on the in-flight ledger until its send ends, so a second buyer cannot pass on them (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_buy`). Every venue call of a hedge buy, from its open-orders read to its send, waits its turn in the venue's call queue, and a full queue does not refuse it (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_buy`).

Now: New Trading Rule 1 holds a hedge buy while the candle is green (`src/trading/scrumming_bot.py, in ScrummingBot.tick`).

![The Circuit Breakers group.](p21-i0.png)

Now we arrive at some safety controls. Circuit Breakers are designed to fully inhibit trade actions for a given period should an extreme volatility (pump and dump) event occur. Soft Circuit Breakers have a candle-count based timer whereas Hard Circuit Breakers require the user to clear the bot to continue trading.

Now: an up candle stops scrums and a down candle stops folds for the cooldown, and a hard breaker stops every order until you press Reset All Breakers (`src/trading/bot_container.py, in BotContainer.guarded_place_order`).

Soft CB Threshold - The amount of instantaneous, single-candle price action required for the bot to pause trading for a number of candles denoted by Soft CB Cooldown.

Now: each breaker reads a candle once, when the shared candles first show it, and takes the high-to-low range it has reached by then against its open; a move later in that candle is not read, and the soft breaker shuts only that candle's side (`src/trading/scrumming/circuit_breakers.py, in CircuitBreakerMixin._check_circuit_breakers`).

Hard CB Threshold - The amount of instantaneous, single-candle price action required for the bot to be hard stopped at which point the user must re-authorize trading.

Now: a trip refuses every order until you press Reset All Breakers: the bot reads HELD and sends one alert, and an order already at the venue can still fill and books. Fire and Self-Destruct say they were refused, keep nothing, and must be pressed again after the reset, and a trip that lands while one of them waits refuses it even when the reset comes first. A detonation, an expiry close and a first entry decide again on the first tick after it (`src/trading/bot_container.py, in BotContainer.order_refusal`).

Soft CB Cooldown - This is the number of candles that must close before the Soft Circuit Breaker opens again.

Now: the count falls by one each time the shared candles show a new newest candle, which means the one before it has closed, and the side opens at zero; no count falls while the hard breaker holds (`src/trading/scrumming/circuit_breakers.py, in CircuitBreakerMixin._read_breaker_candle`).

Max Cartridge Size - This is the maximum amount of deviation allowed for the Target Delta. At this threshold the bot is actively and aggressively looking for a trade opportunity.

Now: at this share of Target Balance the bot fires a market rebalance past the band and vote gates, unless the opposing distance holds it or no queued tranche qualifies, and it spends only dollars no other bot's queued buy-backs or wire credits hold (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_manual_rebalance`); a bot that has made no first buy waits for the band and its own vote first (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._first_buy_clears`). A cartridge with no dollars it may spend sends nothing and writes one refusal line, and the tick goes on to the fold gates, so a fold still spends its own tranche (`src/trading/scrumming_bot.py, in ScrummingBot.tick`). The unfilled dollars of another bot's resting fold left the free balance, so they count once (`src/trading/container/aggregation.py, in FleetAggregationMixin._one_sibling_hold`). A bot the restore did not load still holds every queued buy-back and wire credit its saved record names on that venue and wallet, and a saved record that cannot be read lets nothing spend (`src/trading/container/aggregation.py, in saved_record_hold`). A fold's balance check and every venue call of its rebalance wait their turn in the venue's call queue, and a full queue does not refuse them; a balance the venue does not confirm still refuses the fold (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_cartridge_fire`). The wallet balance it reads is newer than the last fill any bot has seen on that venue, on spot and contract markets alike: a send, a re-read that finds a fill and a booked resting fill each end the stored balance of every currency the trade moves (`src/trading/bot_container.py, in BotContainer._invalidate_symbol_balances`). A balance read still in flight at that moment is read again (`src/exchange/data_pool.py, in MarketDataPool.get_or_fetch_balance`).

**The words "a bot that has made no first buy waits for the band and its own vote first" in the Now line above are overtaken at the band itself.** They are not edited and not removed. A bot with no first buy that reads price at or past the live lower band clears whatever its vote reads (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._first_buy_read`).

Now: each piece another bot's resting sale has sold holds its dollars from the moment the venue reports the fill, before that bot books it. A resting sale with nothing sold holds nothing, and a venue that does not answer lets nothing spend (`src/trading/container/aggregation.py, in FleetAggregationMixin.read_sibling_held_usd`).

**The Now line above, on another bot's resting sale, is overtaken.** It is not edited and not removed.

Now: no buy counts another bot's sales, Fold Tranches or wire credits against the cash it may spend. Each buy reads the cash the venue reports free, less the orders sent and not yet answered and the sale cash the venue has not settled (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._free_cash`).

**The first Max Cartridge Size Now line above is overtaken.** It is not edited and not removed.

Now: at this share of Target Balance the bot reads ten times as often and Cartridge Boost is full; the gate chain decides every trade, and no order goes out on a cartridge path (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._note_cartridge_reach`).

**The words "the bot reads ten times as often and" in the Now line above are overtaken.** They are not edited and not removed. At this share the bot reads at its Read Rate outside the band zone and each 5 seconds inside it, as at any other share (`src/exchange/fleet_clock.py, in block_runs_full`).

Now: inside BB Tolerance of the lower band with no tranche queued, the fold chain passes its tranche gate, and a slipping read buys the whole Target Delta as one FOLD under every hold the zone keeps (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_calibrating_fold`). Inside the upper zone a scrum sells the whole Target Delta, as every scrum does.

**The words "with no tranche queued, the fold chain passes its tranche gate" in the Now line above are overtaken.** They are not edited and not removed. The fold chain holds no tranche gate, so the zone reads the same with Fold Tranches queued or none (`src/trading/gate_chain.py, in build_scrumming_fold_chain`).

Now: with Fold Tranches queued, a slipping read past the Scrumming Interval still buys the whole Target Delta as one FOLD, and they stay queued unchanged (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_fold_target_delta`).

**The words "and they stay queued unchanged" in the Now line above are overtaken.** They are not edited and not removed.

**On a market that trades only whole units, the words "buys the whole Target Delta as one FOLD", "a scrum sells the whole Target Delta, as every scrum does" and "a slipping read past the Scrumming Interval still buys the whole Target Delta" above are overtaken.** They are not edited and not removed.

Now: on such a market a scrum or a FOLD trades the whole units the Target Delta holds, once the Target Delta reaches the larger of the Scrumming Interval and the Single Unit Tolerance (`src/trading/scrumming/sizing.py, in trade_trigger_usd`).

Now: that FOLD pays each unmarked queued Fold Tranche whose rebuy price its price reaches, and the others stay queued unchanged (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._reached_fold_plan`).

Cartridge Boost - Raises the bar for waiting inside the zone as the Target Delta grows toward Max Cartridge Size, in full from there.

Now: this figure adds its percent times the Target Delta's share of Max Cartridge Size, held at the whole percent from Max Cartridge Size on, and the box opens at 0% (`src/trading/vote_boost.py, in cartridge_scale`).

Smart Cartridge - This allows the Max Cartridge Size to organically resize in response to current price range as defined by the current-candle Bollinger Band reading.

Smart Ceiling - To be re-evaluated.

![The Risk Controls and Strategy Gate Flags groups.](p22-i0.png)

After Circuit Breakers, which help defend against extreme volatility, we come to Risk Controls. These are designed to cap the amount of profit or growth a given bot can earn before performing a full position exit.

Now: Risk Controls cap accumulation: folds taper toward the ceiling and stop, and a detonation sells what sits above the anchor while the bot keeps trading (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_detonation`).

Enable Position Ceiling - Enables a growth cap for a given position.

Ceiling Multiple - This setting caps the maximum amount of growth a position at a multiple of the Target Balance (anchor) and, once reached (and under higher timeframe bullish conditions with Detonation enabled) will allow the entire position to be sold and the corresponding bot will pause all further operations. Without Detonation enabled, this becomes a user notification.

Now: folds taper from half the ceiling and stop at it, which the log records, and a detonation ignores the ceiling while the bot runs on (`src/trading/scrumming_bot.py, in ScrummingBot._check_detonation_trigger`).

Enable Detonation - Enables an entire remaining position to be sold after the Ceiling Multiple growth threshold is crossed.

Now: a detonation sells only the value above the anchor, on a new bullish higher-timeframe turn, whether or not any ceiling is set or crossed (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_detonation`).

Detonation TF - Selects the timeframe for the chart that is being evaluated for bullish conditions that will allow the detonation to occur.

Min Confidence - This is the minimum technical analysis confidence index (via the Indicator Voting Panel) that will allow the detonation to occur.

Now: a detonation also needs three agreeing indicators, so a vote that only two indicators could reach waits at any bar, `src/trading/scrumming_bot.py, in ScrummingBot._check_detonation_trigger`.

Next we use the Strategy Gate Flags which allows top-level trade restrictions to be enabled or disabled thus relaxing or restricting the conditions under which a trade action can occur. The settings, in this case, are self-descriptive.

Now: on a running Scrumming bot this group also holds a Hunger tick box and a Hunger Pace box, which ease the scrum and fold vote floor over idle candles (`src/gui/live_settings/settings_tab.py, in SettingsTabMixin._add_hunger_rows`), and an Accumulation Shadow tick box, which sends a bearish fold's extra units to a Shadow Tranche (`src/gui/live_settings/settings_tab.py, in SettingsTabMixin._add_shadow_row`).

![The Profit Routing group.](p22-i1.png)

Moving onto the final section, we have Profit Routing which was intended to allow profits to be routed differently during initial set-up. This will be re-evaluated and potentially removed.

Now: the wizard carries no Profit Routing group, and you route profit with Smart Wires on the Swarm tab, by dragging between bot tiles or through Quick Routing (`src/gui/bot_wizard.py, in TradingParamsPage.set_mode`).

Route - Destination for profits.

Now: no Route row exists, and each Smart Wire names its target bot and the percent it carries (`src/trading/smart_wire.py, in SmartWireManager.register_wire`).

Target bot ID - Field for manually a bot ID which was intended to create a Smart Wire under the Bot Swarm tab.

Now: no Target bot ID row exists, and dragging from one bot tile to another opens the box that sets the wire's percent (`src/gui/bot_visualizer.py, in BotVisualizationTab._show_wire_config`).

![The Phantom Bots page.](p23-i0.png)

Lastly we have the selection for the Phantom (Balance) Bots. These are intended to provide trade action overrides from higher timeframe charts and indicator sets which, in turn, may result in an improved trade or prevent a premature one.

Now: a phantom is a read-only observer on one higher timeframe that feeds the Composite Net and the defer gates, so it can refuse a trade and never places one (`src/trading/scrumming_bot.py, in ScrummingBot.tick`).

### Extractor Bot (Partially Built; Untested)

The second type of bot offered within Acervator is the Extractor. These operate quite differently from Scrumming Bots and actually operate as Siblings of them. In fact, an Extractor Bot cannot even be called unless a corresponding Base Currency Scrumming Bot (i.e. A15:USD or A14:USD) is already active. This is due to the core operating principle of the Extractor bot to acquire more of these base currencies by performing trades against available alternate currency pairings. It does this by using and blocking off a portion of the Parent’s position within an Extractor Tranche that represents an active position taken against one of the available alternate pairs. The Extractor Tranche remains open until its opposing accumulating (or Short Position if preferred by the user) or profit taking trade is filled. Extractor Tranches can be of any size but should generally be a relatively small fraction of the Parent’s total position which will allow the Extractor to take multiple positions if available and allowed by the specific user.

Now: creation stops unless exactly one Scrumming Bot on that exchange holds the base currency; the bot then claims its chunk, buys fixed Artillery rounds and never shorts (`src/gui/main_window.py, in MainWindow._extractor_parent_refusal`).

![The Trading Mode page with the Extractor selected.](p24-i0.png)

![The Extractor Pool page.](p24-i1.png)

![The Extractor group of the parameter page, first nine rows.](p25-i0.png)

Chunk size (USD) - This determines the maximum amount of the parent’s pool that the Extractor can use.

Artillery size (USD) - This determines the individual size of Extractor Tranches.

Watch list top-N - The determines the number of Alternate Currency pairs the bot will scan for potential extraction.

Watch list refresh - This determines the rate at which the Extractor will scan its watched markets. This is the equivalent of a Timeframe for the Extractor but covers multiple pairs.

Now: this row sets how many candles pass before the bot ranks its list again, and the bot reads the listed pairs about every five seconds (`src/trading/extractor_bot.py, in ExtractorBot._refresh_interval_seconds`).

Pool Reserve - To be re-evaluated.

Now: no Pool Reserve row exists; a round fires while the free chunk, which exits refill with their gains, still holds its size (`src/trading/extractor_bot.py, in ExtractorBot._has_chunk_capacity`).

Exit % - To be re-evaluated.

Max compounding tier - Allows the Extractor to attempt a number of compounding Swing Trades with a given Extractor Tranche with subsequent re-entries based upon the Parent Scrumming Bot’s Minimum Opposing Trade Distance + Trade Fee + Bollinger Band extension settings.

Now: no Max compounding tier row exists; each exit returns its base currency to the pool, and the pair enters again only on a later bearish signal (`src/trading/extractor_bot.py, in ExtractorBot._book_exit`).

Max cost-basis multiple - To be re-evaluated.

Now: no Max cost-basis multiple row exists; the bot holds one position per pair and adds no round while that pair stays open (`src/trading/extractor_bot.py, in ExtractorBot.tick`).

Direction - To be re-evaluated.

Now: no Direction row exists; the Extractor buys an alternate pair on a bearish signal and sells on a bullish one only when the sale nets more base after fees (`src/trading/extractor_bot.py, in ExtractorBot._evaluate_open_position`).

![The Extractor group, remaining five rows.](p26-i0.png)

Standing alt units (inverted) - To be re-evaluated.

Now: no Standing alt units row exists; every position starts from a bought round, and the bot keeps no standing alternate holding (`src/trading/extractor_bot.py, in ExtractorBot._book_artillery`).

Correction skip candles - To be re-evaluated.

Now: no Correction skip candles row exists; the bot adds no correction buys to an open position and only waits for its exit (`src/trading/extractor_bot.py, in ExtractorBot._evaluate_open_position`).

Drawdown threshold - To be re-evaluated.

Now: no Drawdown threshold row exists; a position reads drawdown whenever its dollar value sits below its entry value, by any amount (`src/trading/extractor_bot.py, in ExtractorBot._is_in_drawdown`).

Trend Strength Threshold - To be re-evaluated.

Now: no Trend Strength Threshold row exists; the Extractor reads only the bullish or bearish consensus and ignores trend strength (`src/trading/extractor_bot.py, in ExtractorBot._entry_signal_matched`).

### Additional Main Window > Trading Tab Features

#### Trade Logic and Gate Activity

This spool displays the trading logic and gate activity.

![The Trading Gate Activity pane.](p26-i1.png)

Now: the pane's title reads Trading Gate Activity on the Live, Sim and Paper tabs in both builds, and an empty pane reads Trading Gate Activity... (`src/gui/main_tabs/trading_tab_surface.py, in ACTIVITY_LABEL_TEXT`). On the React build, each tab's page keeps every line sent to it while the page loads (`src/gui/main_tabs/status_log_surface.py, in waiting_models`).

#### API Interaction Log

This spool displays API handshake information and data transfer speeds for these messages.

Now: this spool lists each API entry with its reason, endpoint, result, the venue's answer time in milliseconds, any wait for a worker and a data usage note (`src/gui/main_tabs/main_window_surface.py, in api_event_block`). Every line wraps inside the pane on the Live, Paper and Sim tabs in both builds, so no line runs past its right edge (`src/gui/main_tabs/trading_tab_surface.py, in API_LOG_VIEW`).

![The API Interaction Log pane.](p26-i2.png)

### Add Crypto Exchange Button (to be changed - Add Exchange)

Now: on each venue's row the button reads +Exchange, left of +Bot, in the colour of the Market Sector the tab shows (`src/gui/main_tabs/exchange_tab_surface.py, in ADD_EXCHANGE_LABEL`). The Get Started card's button still reads + Add, the active class name, then Exchange or Broker, and the Exchange menu item reads Add Exchange (`src/gui/main_tabs/asset_class_surface.py, in add_exchange_label`).

While the initial set up of Acervator requires at least one valid exchange API, additional exchanges can be added and have their own bot swarms. The current upper operational limit of Acervator is unknown. Multi-exchange testing has yet to be attempted as of 8/25/26 with API compatibility work pending. This button also currently opens the Settings Panel but on the incorrect ‘User’ Tab when it should be ‘Exchanges’.

Now: the button, the Exchange menu and Start on a broker, or on Robinhood on the Crypto class, with no stored key all open Settings on the Exchanges tab, and a first launch opens with no exchange (`src/gui/main_window.py, in MainWindow._run_settings_window`).

![The Add Crypto Exchange button.](p27-i0.png)

## How to use the Trading tab

This part is for lookup. Each row names one control, says what it does and what it reads, and cites the code behind it.

### Two builds of this tab

A frozen build draws the variant stamped into it. A source run reads `ACERVATOR_VARIANT` and draws React when nothing names a variant (`src/_variant.py, in resolve_variant`).

Every press on this page runs the same handler on both builds. The React page sends each press to `src/gui/react_trading_tab.py, in TradingTabReact.run_press`, which calls the handler the Qt button holds.

### The menu row and the status bar

| Control | What it does and what it reads |
| --- | --- |
| File > Settings | Opens Settings on its User tab. `src/gui/main_window.py, in MainWindow._open_settings` |
| File > Reset All Settings | Asks Yes or No, then clears every setting, exchange and stored key. The box names the orders resting at each stored venue, and the system log gets VENUE KEPT or VENUE REMOVED for each venue. `src/gui/main_window.py, in MainWindow._reset_settings`, `src/gui/main_tabs/settings_dialog_surface.py, in reset_resting_words` |
| File > Exit | Closes the window. `src/gui/main_window.py, in MainWindow._setup_menu` |
| Exchange > Add Exchange | Opens Settings on the Exchanges tab, in both builds. A class with no venue logs a note instead. `src/gui/main_window.py, in MainWindow._add_exchange` |
| Theme | Repaints the window in one of five themes and remembers it. Reads the `theme` and `accent_color` settings. `src/gui/main_window.py, in MainWindow._switch_theme` |
| Help > About | Shows the version and a feature list. `src/gui/main_tabs/main_window_surface.py, in about_text` |
| API load pill | Names the busiest exchange, its calls per minute, its busy share, its answer time and any refused calls. Amber above 50% and red above 75% of the worse of busy share and 600 calls a minute. Reads each call the exchange's worker ran in the last 60 seconds, a call still running included. The busy share is the time those calls held the worker, and the answer time is the slowest answer among them. A venue with no such worker is read from the API log. While the shared reads come less often than each 2.5 seconds, the pill adds "waits" and the seconds from one shared read to the next. `src/exchange/api_load_monitor.py, in APILoadMonitor.sample` |
| AI state label | Shows AI: OFF, READY or NO PACKAGE, then AUTH or UNAUTH once feedback arrives. Reads the `ai_monitor` settings and `ai.feedback` events. `src/gui/main_window.py, in MainWindow._on_ai_feedback` |

**The words "Amber above 50% and red above 75% of the worse of busy share and 600 calls a minute" in the API load pill row above are overtaken.** They are not edited and not removed.

Now: the pill's colour moves along the one gradient every bar takes, from green with no load, through yellow and orange, to red. It reaches red at the share where new phantom sets are refused, which its mouse-over names, and it stays red above that share (`src/gui/main_tabs/main_window_surface.py, in api_pill`).

```python
colour = bar_reading(API_FIGURE, sample.load_score, 0.0, safety_pct).color
```

**The words "from green with no load, through yellow and orange," above are overtaken.** They are not edited and not removed.

Now: the pill's colour reads the one colour scale every bar takes. With no load it is white. With any load it starts at blue, then runs through green, yellow and orange to red at the share where new phantom sets are refused (`src/gui/bar_gradient.py, in bar_reading`).

```python
if is_zero(bar, number, direction):
    rgb = rgb_of(ZERO_COLOR)
else:
    rgb = gradient_rgb(color_position(bar, share, direction))
```

**The words "While the shared reads come less often than each 2.5 seconds" in the API load pill row above are overtaken.** They are not edited and not removed.

Now: the pill adds "waits" and the seconds from one shared read to the next while the shared reads come less often than each 5 seconds, one fleet-clock block (`src/gui/main_tabs/main_window_surface.py, in api_pill`).

```python
if 0.0 < interval_s < pace_s:
    text += API_PILL_WAITS_FORMAT.format(pace_s=pill_figure(pace_s, 1))
```

### The calls behind the API load pill

Each call the pill counts feeds one figure or one decision. A call runs only as often
as the figure it feeds needs. The table names each kind of call, what it feeds, how
often it runs and what sets that rate.

| Call | What it feeds | How often it runs | What sets the rate |
| --- | --- | --- | --- |
| The shared price read | Each bot's stored price, its decisions and the Current Position Value cell | Each 2.5 seconds | Half of a price's 5 seconds in the store. `src/trading/bot_container.py, in TICKER_REFRESH_INTERVAL_S` |
| The shared account read | Each bot's stored balance and its holdings audit | Each 5 seconds, in every second turn of the shared reads | Half of a balance's 10 seconds in the store. `src/exchange/data_pool.py, in ACCOUNT_READ_PERIOD_S` |
| A balance read at a buy | The position check before a buy | Once for each buy attempt | `src/trading/buy_safety.py, in verify_buy_safe_or_refuse` |
| Open orders before a buy | The refusal of a second buy while one is open | Once for each buy attempt | `src/trading/scrumming/execution.py, in ExecutionEngineMixin._refuses_stacked_buy` |
| The order book at an order | The spread check of a buy or a sale | Once for each buy or sale attempt | `src/trading/scrumming/execution.py, in ExecutionEngineMixin._book_spread_pct` |
| An order by its own id | An order whose send brought no order back | Once for each lost send | `src/exchange/ccxt_connector.py, in CCXTConnector.get_order_by_client_id` |
| A bot's candles | The TA vote and the band of each bot | Once for each candle of the bot's timeframe | `src/exchange/data_pool.py, in TF_SECONDS` |
| The chart's candles | The candles of the market the Charts tab shows | Each 30 seconds | `src/gui/main_tabs/trade_charts_tab_surface.py, in FETCH_THROTTLE_S` |
| The rate strip | The two rates of the strip and the Target-denom cells | Each 60 seconds at most | `src/exchange/currency_rate_monitor.py, in DEFAULT_REFRESH_SECONDS` |
| A bot's fill walk: its fill history and its YTD windows | Realised P/L, fees, average entry, the YTD trade count and the YTD dollars. Each fill the platform books moves them at once | Each hour for each bot, from the year's anchor | `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.FILL_WALK_REFRESH_SEC` |
| A bot's open orders | The counts of open buy and sell orders, which this read and every other read of the venue's open orders on the bot's market set from the venue's list | Each 300 seconds for each bot | `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.EXCHANGE_HEALTH_REFRESH_COOLDOWN_SEC` |
| The spot positions | Unrealised P/L and the venue's basis | Each 60 seconds at most | `src/exchange/ccxt_connector.py, in SPOT_POSITIONS_CACHE_SEC` |
| Held orders and Stack rungs | The booking of their fills | Each tick of 5 seconds, while a bot holds one | `src/trading/scrumming_bot.py, in ScrummingBot.tick_interval` |
| An order and its settled reads | The order, then its filled count and average price | Once for each order, and up to 3 settled reads | `src/trading/bot_container.py, in SETTLE_REREADS` |
| The pairs scout | The two Target columns and the Target rows of the Detail window | After a rest of 10 seconds, or of twice the time its answers took | `src/exchange/market_pairs_scout.py, in MarketPairsScout._read` |
| The Market Inspector | The 24 hour volumes, and a scan | Each 15 minutes, and a scan on a press | `src/exchange/market_inspector_fetcher.py, in DEFAULT_MIN_REFRESH_S` |
| The market list | The market rules | Once for each start | `src/exchange/ccxt_connector.py, in CCXTConnector.sync_connect` |
| The trade history scan | The history analysis of each bot | Once for each bot after a connect. It runs off the worker, so the pill does not count it | `src/core/trade_historian.py, in TradeHistorian._fetch_sync` |

**The rows The shared price read, The shared account read, A bot's fill walk, Held orders and Stack rungs, The market list and The trade history scan in the table above are overtaken.** They are not edited and not removed.

Now: each call runs only when something it feeds can have changed. The table names that change for each call.

| Call | What it feeds | What makes it due | How often | Code |
| --- | --- | --- | --- | --- |
| The shared price read | Each bot's stored price, Current Position Value, Target Delta and the place against the bands | The fleet clock's 5-second block began | Each 5 seconds, on the UTC clock | `src/trading/bot_container.py, in BotManager._refresh_exchange` |
| The shared account read | Each bot's stored balance, the holdings check and the cash check at a buy | A balance with no answer yet, an order of ours that ended a balance, or the block that opens the fastest TA-IVP rate on the exchange | Inside the price read, only for one of those causes | `src/exchange/data_pool.py, in MarketDataPool.account_due_at` |
| A bot's check | Its decisions on the shared price and the bands it holds | Its exchange's block landed | Each 5 seconds. It asks the exchange nothing | `src/trading/bot_container.py, in BotContainer._run_with_guard` |
| A bot's full check | The TA-IVP vote and the gates. It asks the exchange only through the other rows | Its first check, a Manual Fire, price in the band zone, or a new candle of its Read Rate | Each 5 seconds in the zone; outside it once per candle of the Read Rate | `src/exchange/fleet_clock.py, in block_runs_full` |
| Held orders and Stack Tranche orders | The booking of their fills | An order of ours held unfilled units at the last answer | At each full check while one is held | `src/trading/bot_container.py, in BotContainer._read_resting_orders` |
| A bot's YTD windows | The YTD trade count and the YTD dollars | The hourly walk is due | Each hour. Only fills inside the 7-day settle lag are asked for; settled windows replay from what this run holds | `src/trading/scrumming/reconciliation.py, in ytd_walk_cause` |
| The market list | The market rules | A connect: Start, Restart, or a key check in Settings | Once for each connect | `src/exchange/ccxt_connector.py, in CCXTConnector.sync_connect` |
| The trade history scan | The History tab and the stored fills | A connect, or a bot that names a market after the connect | Once for each market at those moments. Each request writes one API log line | `src/exchange/ccxt_connector.py, in CCXTConnector._scan_trade_history` |
| A call asked again | What the first attempt fed | The last attempt ended in a refusal a later attempt can clear | Up to 3 attempts for a read, 1 and 2 seconds apart. A refusal the exchange gives the same request each time is not asked again | `src/exchange/ccxt_connector.py, in answer_can_change` |

Now: a read is asked again only after a refusal the ccxt library files as temporary, its OperationFailed family, or a call the exchange did not answer in time. An exchange error, such as a rejected key or a bad request, ends the read at once. The market list at a connect follows the same rule.

`src/exchange/ccxt_connector.py, in answer_can_change`

```python
if isinstance(exc, TurnMissed):
    return False
return isinstance(
    exc, _ccxt_error_types(("OperationFailed", "NetworkError")) + (TimeoutError,)
)
```

**The rows A balance read at a buy, Open orders before a buy and The order book at an order in the first table above are overtaken.** They are not edited and not removed.

Now: a buy reads the open orders, the balance and the order book only after it passes every check on the figures in hand: its budget, the Position Ceiling and the free cash. A buy short of free cash asks the exchange nothing at its next checks. Its line, written once for each free-cash figure, says it waits for the exchange's free cash to move, and the first check after that figure moves tries the buy again (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._buy_exceeds_free_cash`).

```python
if await self._buy_exceeds_free_cash(_cost_usd, price, _watch):
    return None
if self.held_by_age(_watch, "BUY") or await self._refuses_stacked_buy(
    price
):
    return None
```

**The code block above is overtaken.** It is not edited and not removed.

Now: the open-order read before a sale or a buy refuses it only while the venue lists an open order on its side that this bot did not send, or while that list cannot be read. The bot's own open orders on that side count in the trade's size instead. The P0b STACKED line names the order that refuses it, the one with the highest sale price or the lowest buy price. A Fold Tranche's Fire is refused while any open buy stands, the bot's own among them (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._open_order_refusal`).

```python
if await self._buy_exceeds_free_cash(_cost_usd, price, _watch):
    return None
if self.held_by_age(_watch, "BUY") or await self._open_order_refusal(
    SIDE_BUY, price, _watch, own_orders_hold=_own_tranche
):
    return None
```

Now: an order the exchange accepts and leaves open joins its side's open-order count when that answer arrives, on every bot on that exchange and market. It leaves the count when a fill or a read finds it closed, and when the exchange takes the bot's cancel of an open sale. Every read of the exchange's open orders on that market writes the exchange's counts over them, and no read is added (`src/trading/bot_container.py, in BotContainer._note_open_order`).

Now: open-order reads that wait at the same moment on one exchange share one call to it. Reads for one market share that market's call on every exchange. Reads for different markets share one call that names no market, on each exchange whose own documentation says that call answers every market: Coinbase, Kraken, OKX, Gate, Bitfinex, Gemini, Poloniex and Crypto.com. Each read takes its own market's orders from the answer. On Coinbase and OKX that call reads up to 10 pages of 100 orders, and where an answer fills its pages, or holds 100 orders of one market, each read takes a call of its own. A read joins only a call that has not yet gone to the exchange, so each answer comes after the read asked.

`src/exchange/base.py, in SharedCall.ask`

```python
joined = self._joinable(key, order_line)
if joined is None:
    return await self._send(key, order_line, start)
```

The shared account read runs each 5 seconds, in every second turn of the shared reads.
A balance lives 10 seconds in the store, so each balance stays at half its lifetime, as
each price does. A balance with no answer yet is read in the next turn. A fill still
ends its balance, and the bot reads it alone.

`src/exchange/data_pool.py, in MarketDataPool.refresh_all_balances`

```python
if not reads.account_due() and not self._balance_unread(exchange_id):
    return 0
```

**The paragraph and the block above are overtaken.** They are not edited and not removed.

Now: the shared account read rides inside a block's price read, and only for a cause. A balance with no answer yet, an order of ours that ended a balance since the last account read, and the block that opens the fastest TA-IVP rate of any bot on that exchange each make it due. That last cause takes the changes made on the exchange's own site. A balance answer stands until an order of ours ends it. A fill still ends its balance, and the bot reads it alone.

`src/exchange/data_pool.py, in MarketDataPool.account_due_at`

```python
if self._balance_unread(exchange_id):
    return "a balance this venue holds has no answer yet"
if self._venue_ended(exchange_id) > reads.account_ended:
    return "an order of ours ended a balance since the last account read"
if opens_interval(block_s, self.fastest_refresh_s(exchange_id)):
```

A bot's fill walk runs once an hour. Each fill the platform books moves the Trades
count, the YTD dollars, realised P/L, fees and average entry at the fill, so the walk
reads the venue only for what the platform did not book. A fill made outside the
platform moves the stored balance at the next account read, and these figures within
the hour. A walk the venue refuses is tried again at the next position read.

`src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.refresh_exchange_position_health`

```python
_walks = force or _now - self._fill_walk_ts >= self.FILL_WALK_REFRESH_SEC
```

Now: on an exchange whose own documentation says one fills call answers every market, the YTD windows of every running bot on that exchange are read together, once an hour. One call reads each 30-day window for all their markets, and each bot counts its own market's fills from that answer. Coinbase, Kraken, Bitfinex and Alpaca answer that way. A window whose answer holds as many fills as one call returns is read again in two halves on Coinbase and Kraken, which take an end time. Where the halves would cost as many calls as the window has markets, and for a market with 500 fills in one window, each market reads its own as before. Each bot's fill history keeps its own call (`src/trading/scrumming/reconciliation.py, in walk_ytd_together`).

Now: after the first walk of a run, each hourly walk asks only for fills from 7 days back, the settle lag, to now. Older windows cannot change on the exchange, so they replay from the fills this run already holds. A walk that starts inside a 30-day window splits it at the settle lag. A fill the exchange adds more than 7 days late is counted at the next start of the program (`src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._ytd_resume_point`).

`src/trading/scrumming/reconciliation.py, in walk_ytd_together`

```python
answered = await exchange.get_fills(
    markets,
    cursor,
    walk.YTD_TRADE_PAGE_LIMIT,
    {"paginate": True, "until": end_ms},
)
```

Now: on eleven exchanges, ccxt's fills read misses fills. There, a request that names only its end time gets a fixed span before that time, or one request returns a capped page with nothing behind it. On those exchanges the walk reads each window in spans that name both their start and their end, no wider than the exchange allows, and asks for each exchange's documented page. A span whose answer fills a whole page is read again as two spans: the span before the oldest fill of that answer and the span after its newest fill. Each bot's fill history there makes one such read from where its last whole read ended (`src/exchange/ccxt_connector.py, in WINDOWED_FILLS`).

`src/exchange/ccxt_connector.py, in WINDOWED_FILLS`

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

Now: a bot's candles run on one clock for each venue, the moments the venue opens a new candle. The first read of a market after a candle opens asks the venue once for that market's candles, and every later read in that candle takes them from the store. So every bot on one venue refreshes after the same open, each market asks once in each candle, and every vote after a candle closes reads the finished candle. The clock takes its opens from the newest candle the venue sent, so a venue that opens its daily candle at 16:00 UTC refreshes at 16:00 UTC (`src/exchange/data_pool.py, in CacheEntry.candle_open_s`).

`src/exchange/data_pool.py, in CacheEntry.is_old`

```python
return self.asked_at < self.candle_open_s(at_s)
```

Now: a read whose stored candles are older than one candle of the bot's timeframe, 300 seconds for 5-minute candles, asks the venue before it votes. So no vote reads candles older than one candle (`src/exchange/data_pool.py, in CacheEntry.can_serve`).

`src/exchange/data_pool.py, in CacheEntry.can_serve`

```python
if self.is_stale or self.is_old(time.time()):
    return False
```

### The header strip

Every figure but TRADING TIMER repaints each 2 seconds (`src/gui/main_window.py, in MainWindow._refresh_header_strip`). With Sim or Paper in front, the strip reads that tab's own fleet. Otherwise figures cover the whole fleet, except AMMO TOTAL, BUYERS and SELLERS, which read the active class, EXCHANGES, which reads the active layer, and CYCLE TIME, which reads the selected bot, or the active class's bots with no bot selected.

| Cell | What it shows and what it reads |
| --- | --- |
| SPENDABLE | Cash each exchange reports, available plus held, in USD and USDC, added across exchanges. The mouse-over names each exchange's figure, to read against that exchange's own screen. An exchange not read yet adds nothing, and the mouse-over says so. A dash until an exchange answers, and while cash and positions both read zero. `src/trading/container/aggregation.py, in exchange_cash`, `src/gui/main_tabs/header_strip_surface.py, in exchange_cash_lines` |
| LOCKED | Dollar value of all positions: holdings times price times the quote's dollar rate, summed. A dash until cash or positions read above zero. `src/trading/container/aggregation.py, in FleetAggregationMixin._bot_position_usd` |
| MATURE | Position value above three times cost, summed, once an exchange answers. `src/trading/container/aggregation.py, in FleetAggregationMixin._add_bot_stats` |
| AMMO TOTAL | BUYERS plus SELLERS as drawn, in whole dollars. Green when more bots sit above their Target than below, red when more sit below, and plain text when the two counts are equal. A dash, in the caption colour, while the fleet reports no reading. `src/gui/main_tabs/header_strip_surface.py, in ammo_column` |
| BUYERS | The dollars the bots below their Target are short, added together, in whole dollars, in red. A dash while no bot sits below its Target. `src/gui/main_tabs/header_strip_surface.py, in ammo_sides` |
| SELLERS | The dollars the bots above their Target hold over it, added together, in whole dollars, in green. A dash while no bot sits above its Target. `src/gui/main_tabs/header_strip_surface.py, in ammo_sides` |
| QUINT | The Quint balance's place. It is drawn inactive, with no dot, and reads no balance until the Quint chain and its token are live. `src/gui/main_tabs/header_strip_surface.py, in KPI_COLUMNS` |
| P/L | Unrealised profit and loss, signed, as the exchange reports it. `src/gui/main_tabs/header_strip_surface.py, in unrealised_amount` |
| SCRUMMED, FOLDED | Dollars sold and bought this year, read from the exchange's trade history. A zero year shows the app's own running total. `src/trading/container/aggregation.py, in FleetAggregationMixin.get_aggregate_stats` |
| ACCUMULATED | Each bot's live target less its anchor, summed. `src/trading/container/aggregation.py, in FleetAggregationMixin.get_aggregate_stats` |
| TRADE NOW | Running Scrumming bots whose order to re-zero the Target Delta the venue answered on their newest read inside the BB Tolerance zone, a late turn among them. Their Fire buttons glow solid. `src/trading/zone_phase.py, in next_zone_count` |
| WAITING | Running Scrumming bots in Zone Travel with no order answered on their newest read: the vote reads deeper, a gate, a later check or the large-candle hold holds the order, or the order went out on an earlier read. `src/trading/zone_phase.py, in next_zone_count` |
| OUTSIDE | Running Scrumming bots whose MOTD + BBEx is unmet, whose price is in Zone Approach, or whose newest read has no phase, or not read yet. A bot that is not running, and every Extractor bot, counts in none of the three. `src/trading/container/aggregation.py, in FleetAggregationMixin._add_zone_reading` |
| CYCLES TODAY | Cycles that ended since 00:00 on the computer's own clock, in its own time zone, over every bot. A cycle is three points of a bot's zig-zag of 5-minute candles that touch its Bollinger Bands, and it ends as the first candle of its third point closes. `src/trading/market_cycles.py, in cycle_figures` |
| TOTAL CYCLES | Cycles since each bot was created, summed over every bot. A bot saved before creation times were kept counts from the first candle its Stone Tablet holds. `src/trading/market_cycles.py, in count_start_ms` |
| CYCLE TIME | Hours, minutes and seconds of the selected bot's mean cycle length: the bot the bot list highlights and the TA-IVP's Bot selector shows. With no bot selected, the mean over every cycle of the bots in the active class. A dash while those bots hold no cycle, and with Sim or Paper in front. `src/gui/main_tabs/header_strip_surface.py, in cycle_time_s` |
| TRADES / FILLS PER DAY | Orders filled since 00:00 on the computer's own clock, in its own time zone, one per order, each market a bot trades counted once from the stored trade record. Where the orders hold more fills, the fills follow a slash. A + follows while a market has had no whole read since launch, and the mouse-over names it with the trades no bot made. `src/trading/container/aggregation.py, in local_day_start_s` |
| TOTAL TRADES / FILLS | Orders filled since 1 April on the computer's own clock, one per order, read as TRADES / FILLS PER DAY reads them. `src/exchange/history_store.py, in HistoryStore.fleet_counts` |
| TRADING TIMER | Hours, minutes and seconds since the newest verified fill on any venue. It counts up each second, starts again at each new fill, and shows a dash while no fill is on record. `src/gui/main_tabs/header_strip_surface.py, in timer_cell` |
| EXCHANGES | Exchange sub-tabs on the active layer. `src/gui/main_window.py, in MainWindow._refresh_header_strip` |
| BOTS | Running bots. `src/trading/container/aggregation.py, in FleetAggregationMixin._read_one_bot` |
| ERRORS | Bot errors since the last reset. A press opens the Error Log, with Recent events, Per-bot snapshot and Reset all errors. `src/gui/main_window.py, in MainWindow._build_error_log_dialog` |
| Round cell dots | Hide that cell behind asterisks. Filled shows and hollow hides. `src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_header_strip` |

**The words "repaints each 2 seconds" at the head of this section are overtaken.** They are not edited and not removed.

Now: the window redraws once each exchange's 5-second fleet block lands and every bot's check of it is done, 4 seconds at most, so every figure moves at the same moment (`src/gui/main_window.py, in MainWindow._on_fleet_refreshed`). The 2-second timer redraws only while no block landed in the last 10 seconds, as with no live bot running (`src/gui/main_window.py, in MainWindow._refresh_unfed_dashboard`).

```python
if time.monotonic() - self._fleet_refreshed_s > FLEET_REFRESH_LAPSE_S:
    self._refresh_dashboard()
```

The row holds two panels of equal width. The money strip fills the left half, so the gap between the two panels sits at the window's centre. The right half holds the grey counters panel, then the class group square. The money strip reads, left to right, SPENDABLE, LOCKED and MATURE in one column, then AMMO, QUINT and P/L.

`src/gui/main_tabs/header_strip_surface.py, in TOP_ROW_STRETCH`

```python
TOP_ROW_ORDER = [SPENDABLE_SLOT, COUNTERS_SLOT]
TOP_ROW_STRETCH = [1, 1]
```

The AMMO column holds three figures, each under its caption: AMMO TOTAL on top, then BUYERS, then SELLERS. No caption carries a colour word. BUYERS is the dollars the bots below their Target are short, added together, and draws in red. SELLERS is the dollars the bots above their Target hold over it, added together, and draws in green. A bot at its Target counts in neither. Both figures come from the per-bot readings the AMMO total read, so BUYERS plus SELLERS is that whole-dollar total. A side with no bot reads a dash.

`src/trading/target_bands.py, in fleet_ammo`

```python
delta = target_delta(position_value, target_usd)
total_usd += abs(delta)
if delta < 0:
    short_usd -= delta
    buyer_bots += 1
elif delta > 0:
    over_usd += delta
    seller_bots += 1
```

Each side keeps its whole dollars. The dollars still needed to reach the rounded total go one at a time to the side with the larger part of a dollar left, so the two figures always add up to the total.

`src/gui/main_tabs/header_strip_surface.py, in ammo_sides`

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

AMMO TOTAL shows BUYERS plus SELLERS as drawn, a dash counting as no dollars, so it is the rounded total. It takes its colour from the side that holds more bots, counted in bots and never in dollars: green when more bots sit above their Target, red when more sit below, and the plain text of LOCKED and MATURE when the two counts are equal. It counts the bots that BUYERS and SELLERS sum. So a bot inside its parking band, 0.1% of its Target, counts on its side here, as it does under BUYERS or SELLERS, while its own Ammo cell in the bot list draws grey. With no reading, AMMO TOTAL shows a dash in the caption colour.

`src/gui/main_tabs/header_strip_surface.py, in ammo_column`

```python
buyers, sellers = sides
return {
    AMMO_TOTAL_KEY: (buyers or 0) + (sellers or 0),
    AMMO_BUYERS_KEY: buyers,
    AMMO_SELLERS_KEY: sellers,
    AMMO_MAJORITY_KEY: majority_side(
        whole_count(held.get("buyer_bots")) or 0,
        whole_count(held.get("seller_bots")) or 0,
    ),
}
```

`src/gui/main_tabs/header_strip_surface.py, in majority_side`

```python
if seller_bots > buyer_bots:
    return RENDER_SELLERS
if buyer_bots > seller_bots:
    return RENDER_BUYERS
return ""
```

QUINT sits right of AMMO, one rule past it. Its caption and its dash draw in the design system's disabled colour. It has no dot, and it reads no balance until the Quint chain and its token are live. P/L sits at the far right and shows the one figure it showed before. SPENDABLE, LOCKED and MATURE share one column and one dot.

`src/gui/main_tabs/header_strip_surface.py, in KPI_COLUMNS`

```python
KPI_COLUMNS = (
    {
        "key": "spendable",
        "field_id": "kpi.spendable",
        "lines": ("spendable", "locked", "mature"),
    },
    {
        "key": "ammo",
        "field_id": "kpi.ammo",
        "lines": (AMMO_TOTAL_KEY, AMMO_BUYERS_KEY, AMMO_SELLERS_KEY),
    },
    {"key": "quint", "field_id": "", "lines": ("quint",)},
    {"key": "pnl", "field_id": "kpi.pnl", "lines": ("pnl",)},
)
```

The four columns share the money strip's text room equally, with one rule of 18 pixels between two. So each column draws as wide as the others at every window.

`src/gui/main_tabs/header_strip_surface.py, in kpi_places`

```python
count = len(KPI_COLUMNS)
rules = (count - 1) * SEGMENT_RULE_PX
column_w = (float(panel_w) - 2 * PANEL_TEXT_INSET_PX - rules) / count
```

The money strip's least width holds its four columns, each at the room its widest figure needs at 14 pixels. Both halves share the wider of that floor and the grey panel's, and the grey panel's is the wider. So the narrowest window is 1400 pixels under the machine's own font, the floor the window holds of its own.

`src/gui/main_tabs/header_strip_surface.py, in half_floor_w`

```python
return max(spendable_natural_w(), slot_min_w(COUNTERS_SLOT))
```

The grey panel has six segments with a rule between two. Each segment starts where its card stood before. A segment narrower than its text pushes the next rule out by the least distance. Each caption and figure keeps its place where its segment still holds it. Where it does not, it moves sideways by the least distance that keeps it inside. Where the panel is too narrow for every segment's least width, the segments with room to spare give it back, the rightmost first, so every caption keeps its whole width on one line and no segment left of the spare room moves. A money segment's least width counts its figure at 10 pixels, the size it draws at before it loses a digit. The panel never draws narrower than the widest caption of each segment needs in the face the window draws them in, so at the narrowest window every caption still fits. Before a window exists, or on a machine with no installed font, the floor reads those captions in DejaVu Serif Bold. The second and third segments hold ZONE and CYCLES. The fifth holds EXCHANGES, BOTS and ERRORS, and the sixth, which ERRORS left, is empty.

`src/gui/main_tabs/header_strip_surface.py, in counters_floor_w`

```python
floors = max(
    sum(segment_floor_w(segment) for segment in COUNTER_SEGMENTS),
    counter_text_floor_w(),
)
```

`src/gui/main_tabs/header_strip_surface.py, in COUNTER_SEGMENTS`

```python
COUNTER_SEGMENTS = (
    {"key": "totals", "lines": ("scrummed", "folded", "accumulated")},
    {"key": "zone", "lines": ("zone_trade_now", "zone_waiting", "zone_outside")},
    {"key": "cycles", "lines": ("cycles_today", "cycles", CYCLE_TIME_KEY)},
    {"key": "trades", "lines": ("trades_today", "trades", TIMER_KEY)},
    {"key": "bots", "lines": ("exchanges", "bots", "errors")},
    {"key": "market_fear", "lines": ()},
)
```

Both panels divide their height inside the border into seven rows of equal height. Each caption sits on the row above its figure. SCRUMMED, FOLDED and ACCUMULATED use rows 1 to 6, in that order, and so do SPENDABLE, LOCKED and MATURE, and EXCHANGES, BOTS and ERRORS. Every segment with one figure, in both panels, uses rows 3 and 4. Row 7 holds one privacy dot for each segment that shows figures.

EXCHANGES keeps the colours, the count and the empty mouse-over that EXCH had in the money strip: its caption in `ds.CARD_METRIC_LABEL` and its figure in `ds.TEXT_NEUTRAL`. Only the ERRORS line answers a press, which opens the Error Log, so a press on EXCHANGES or BOTS opens nothing.

`src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_counters`

```python
line = segment.add_line(
    model["label"],
    model["initial_text"],
    money=model["format"] == surface.MONEY_FORMAT,
    caption_colour=surface.counter_caption_colour(model),
)
line.set_value_skin(surface.counter_value_skin(model))
```

`src/gui/main_tabs/header_strip_surface.py, in panel_rows`

```python
def panel_rows(height: Any) -> list:
    inner = max(int(height) - 2 * PANEL_FRAME_BORDER_PX, 0)
    edges = [
        PANEL_FRAME_BORDER_PX + round(inner * at / PANEL_ROWS)
        for at in range(PANEL_ROWS + 1)
    ]
    return [(edges[at], edges[at + 1]) for at in range(PANEL_ROWS)]
```

The AMMO column's three pairs use rows 1 to 6, AMMO TOTAL above BUYERS above SELLERS, on the same seven rows as the grey panel's text, so each AMMO caption sits level with SCRUMMED, FOLDED or ACCUMULATED. QUINT uses rows 3 and 4, and row 7 holds no dot under it.

`src/gui/main_tabs/header_strip_surface.py, in line_rows`

```python
held = max(0, min(int(count), TEXT_ROWS // 2))
first = TEXT_ROWS // 2 - held
return [(first + 2 * at, first + 2 * at + 1) for at in range(held)]
```

Every caption draws on one line, at 10 pixels and weight 600. Every figure draws at 14 pixels, bold. A money figure draws smaller, down to 10 pixels, before it loses a digit. The dot under SCRUMMED, FOLDED and ACCUMULATED masks and shows all three together. The privacy store holds the three as one group, so a saved state that differs between them loads masked. The dot under SPENDABLE, LOCKED and MATURE and the dot under EXCHANGES, BOTS and ERRORS each do the same for their three.

`src/core/privacy_mask_registry.py, in MASK_GROUPS`

```python
MASK_GROUPS = (
    ("counter.scrummed", "counter.folded", "counter.accumulated"),
    ("kpi.spendable", "kpi.locked", "kpi.mature"),
    ("kpi.exch", "counter.bots", "counter.errors"),
)
```

The Trades segment holds TRADES / FILLS PER DAY, TOTAL TRADES / FILLS and TRADING TIMER on rows 1 to 6, in that order. Its one dot on row 7 masks all three. TRADES / FILLS PER DAY counts the orders that filled at or after 00:00 on the computer's clock, in its own time zone, so the count starts again at midnight. TOTAL TRADES / FILLS is the count the TRADES caption drew before. TRADING TIMER counts up each second from the newest verified fill on any venue in any sector. A newer fill starts it again, and for one second the figure takes the colour of that fill's Market Sector, on the tint the sector's own button wears when pressed. A refused order moves none of the three.

`src/gui/main_tabs/header_strip_surface.py, in timer_cell`

```python
held = as_finite_float(last_s)
shown = held if held is not None and held > 0 else 0.0
seen = as_finite_float(seen_s)
newer = seen is not None and shown > seen
return {
    "text": timer_text(last_s, now_s),
    "skin": timer_skin(sector) if newer else "",
    "seen": shown if seen is None else max(shown, seen),
}
```

One order can fill in several pieces. The header counts trades and fills: each trade is one filled order, and where any order filled in more than one piece, the count of fills follows a slash. The venue's statement lists one row for each fill, so its rows match the fills. An order cancelled before any piece fills counts in neither figure. Every caption over such a figure names both in the order they print, from one name: the header's two captions, the bot list's Trades / Fills column, the Status tab's Total Trades / Fills row and the Swarm card's trades / fills line. The header's mouse-overs and the History tab's summary line count trades and fills in the same words. The Trades segment widens to the right as far as its captions need, and BOTS and ERRORS shift right beside it.

`src/exchange/history_store.py, in figure_text`

```python
TRADES_FILLS_WORDS = "Trades / Fills"

text = str(counts.orders)
if counts.fills != counts.orders:
    text = f"{text} / {counts.fills}"
return text if complete else text + COUNTING_MARK
```

The ZONE segment holds TRADE NOW, WAITING and OUTSIDE on rows 1 to 6, in that order. Each counts the running Scrumming bots by the Timing row's phase of their newest read and by the orders they send, so the three add up to every running Scrumming bot. A bot counts in TRADE NOW on the read on which the venue answers its order to re-zero the Target Delta, and its Fire button glows solid on that read. On its next read it counts in WAITING while the Timing row still reads Zone Travel. A bot in Zone Travel counts in WAITING, and stays there until a read shows price outside the zone, or back inside its MOTD + BBEx price. A read that tests no zone keeps each bot where it was, so a read under the Scrumming Interval and a change of vote move no bot out. OUTSIDE holds the rest. A bot that is not running, and every Extractor bot, counts in none of the three. Its one dot on row 7 masks all three, and a figure moves at the first refresh after a tick or a start or stop changes it. Each figure's mouse-over lists its bots by phase, within twenty words, and names no bot while the dot masks.

`src/trading/zone_phase.py, in next_zone_count`

```python
if sent_side in (SCRUM_SIDE, FOLD_SIDE):
    return ZoneCount(ZONE_TRADE_NOW, sent_side, fresh.phase, read, fresh)
if held.count == ZONE_TRADE_NOW:
    kept = ZONE_WAITING if held.phase == PHASE_TRAVEL else ZONE_OUTSIDE
    held = replace(held, count=kept)
if read is held.read or figure(state_figures(read), "price") <= 0.0:
    return held
if fresh.phase == PHASE_TRAVEL:
    return ZoneCount(ZONE_WAITING, fresh.side, fresh.phase, read, fresh)
return ZoneCount(ZONE_OUTSIDE, "", fresh.phase, read, fresh)
```

The CYCLES segment holds CYCLES TODAY, TOTAL CYCLES and CYCLE TIME on rows 1 to 6, in that order. A cycle is counted from the market, never from trades. Each bot reads the 5-minute candles of its market's Stone Tablet. A candle touches a band when its high is within the bot's BB Tolerance of the upper band, or its low within that reach of the lower band. The band is the one the Voting panel draws, 20 closes and 2 deviations. A candle within reach of both bands touches neither, and an interval with no candle takes a candle at the last close, as the vote fills one. CYCLES TODAY counts from 00:00, as TRADES PER DAY does. Its one dot masks all three. With Sim or Paper in front, all six ZONE and CYCLES figures draw a dash, as TRADES PER DAY does there.

`src/trading/indicators/bb_proximity.py, in candle_band`

```python
at_upper = high >= upper - band_reach(high, tolerance_pct)
at_lower = low <= lower + band_reach(low, tolerance_pct)
if at_upper == at_lower:
    return ""
return BAND_UPPER if at_upper else BAND_LOWER
```

> Cycles - Refinement - When counting based on BB contacts be sure only count each contact once when multiple candles of a given swing touch.  Just a cautionary counting error prevention...

Now: every candle of one swing that touches the same band counts as one contact, even with candles inside the bands between them. A new contact counts only once price touches the other band, and a candle that reaches both bands counts as neither.

`src/trading/market_cycles.py, in zigzag_points`

```python
points: list[tuple[int, str]] = []
for at_ms, band in touches:
    if not points or points[-1][1] != band:
        points.append((int(at_ms), band))
return tuple(points)
```

Consecutive touches of one band make one point, at its first candle. From the first point, every third point completes a cycle, and the count starts again at the next point. A cycle runs from the open of its first point's candle to the close of the candle that completes it, and a point left over waits for the next two.

`src/trading/market_cycles.py, in cycle_spans`

```python
counted = len(points) - len(points) % POINTS_PER_CYCLE
return tuple(
    (points[last + 1 - POINTS_PER_CYCLE][0], points[last][0] + STEP_5M_MS)
    for last in range(POINTS_PER_CYCLE - 1, counted, POINTS_PER_CYCLE)
)
```

A bot counts from the first candle that opens at or after it was created. A bot saved before creation times were kept counts from the first candle its tablet holds, 1 April 2026 at the earliest. Once a minute the program reads each bot's new candles on a worker thread, and it counts a tablet again from its start when an older candle arrives.

`src/trading/market_cycles.py, in CycleReader.read_bot`

```python
bot.market_cycles = await asyncio.to_thread(
    read_market,
    self._root,
    market,
    state,
    datetime.now(timezone.utc).timestamp(),
)
return write_missed(bot)
```

Each cycle that completes while the program runs and holds none of the bot's fills writes one line on the Trading Gate Activity: MISSED CYCLE, the bot's pair, and the cycle's start and end in local time. A bot's cycles are judged once its fills of the year have been read, and each cycle writes its line once, because the bot saves the end of the last cycle it judged. The first judgement after launch writes one line for the bot instead: MISSED CYCLES, the pair, how many cycles held no trade, and the first start and the last end. The diagnostics log keeps the MISSED CYCLE line of every one of those cycles, so the pane keeps room for the gates.

`src/trading/market_cycles.py, in write_missed`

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

CYCLE TIME shows the selected bot's mean cycle length: the bot the TA-IVP's Bot selector shows and every bot list highlights. With no bot selected, it shows the mean over every cycle of the bots in the active class. It changes when a cycle completes, at each change of selection and at each press of a class.

`src/gui/main_tabs/header_strip_surface.py, in cycle_time_s`

```python
if chosen and (
    statuses is None or chosen in {str(row.get("bot_id")) for row in rows}
):
    named = [chosen]
else:
    named = [
        str(row.get("bot_id")) for row in class_filter_surface.bots_of_class(rows)
    ]
return mean_cycle_s(held[name] for name in named if name in held)
```

The History scan counts no cycles. Its scrum and fold pairs, with their profitable count and total advantage, print on their own line on the Console as Scrum and Fold pairs.

`src/core/trade_historian.py, in HistoryAnalysis.summary`

```python
if self.pairs:
    lines.append(
        f"  Scrum and Fold pairs: {len(self.pairs)}  "
        f"({self.profitable_pairs} profitable)  "
        f"total advantage ${self.total_advantage_usd:+,.2f}"
    )
```

Read in both builds at 1920 by 1197, and at 1600, 1440 and 1400 pixels wide: the gap between the two panels sits on the window's centre, and the money strip's captions and figures sit within 1 pixel of their places beside the six cards. Each grey caption moves only as far as its segment needs. Every caption draws whole on one line, in each build's own face and in DejaVu Serif, also with a Trades caption as wide as TRADING TIMER.

Read again with ZONE and CYCLES filled, in both builds at 1920 by 1197 and at 1600, 1440 and 1428 pixels wide: every caption still draws whole on one line, and the text rows of both panels sit level. At 1920 by 1197 no other caption or figure moves. CYCLES TODAY needs more room than the empty segment had, so in each build's own face the Trades text moves right by 3 to 7 pixels at 1440 and 1428 pixels wide. In DejaVu Serif Bold it moves from 1600 pixels wide down, by up to 41.

Read again with BUYERS, SELLERS and QUINT, in both builds at 1920 by 1197, at 1468 pixels wide and at 1452 pixels wide, the narrowest window now, over five fleets: bots on both sides of their Target, all below it, all above it, all at it, and none. With Live in front, BUYERS plus SELLERS equals the AMMO figure each fleet read before, a dash counting as no dollars. Over 20,000 seeded fleets, the two figures add up to the AMMO figure every time, where rounding each side on its own misses it on 2,705. With the privacy mask on, each figure reads four asterisks and a dash stays a dash. Every caption draws whole on one line, each caption and figure sits within 1 pixel of its row, and no other caption or figure moves. In Segoe UI the QUINT caption needs 32 pixels, and its column holds 75 at 1920 and 40 at 1452.

Read once more in Segoe UI and in DejaVu Sans, in both builds, at 1920 by 1197 and at the narrowest window, with every figure at its widest: no caption, dot or rule in the money strip asks more room than it holds. In DejaVu Sans at 1484 pixels, each of SPENDABLE, P/L, LOCKED and MATURE shrinks its widest figure, $999,999.99 or $-999,999.99, to fit its 90 pixels, as the fit rule draws it, and no figure is cut.

Read again with AMMO TOTAL, in both builds at 1536 by 937 at 125 percent, at 1440 by 900, which the header holds at 1452 pixels wide, and at 1452 pixels wide, the narrowest window, over twelve fleets with Live in front and two with Paper and Sim in front, with the privacy mask off and on. Each AMMO caption's top sits level with SCRUMMED, FOLDED or ACCUMULATED, 0 pixels apart, where BUYERS and SELLERS sat one row, 20.5 to 21 pixels, below them before. AMMO TOTAL equals BUYERS plus SELLERS as drawn on every fleet, and draws green, red or plain text by the side that holds more bots. No other caption or figure of either panel moves, and the narrowest window stays 1452 pixels. The AMMO TOTAL caption needs 67 pixels in Qt and 64 on the page in Segoe UI, 77 in DejaVu Sans Bold and 80 in DejaVu Serif Bold, in a column 90 pixels wide.

With Paper or Sim in front, AMMO TOTAL, BUYERS and SELLERS read a dash in both builds, because the strip reads no fleet rows from those tabs (`src/gui/main_window.py, in MainWindow._fleet_rows`).

Read again with the cycles counted from the bands, in both builds, over ten fleets: touches and no fills, a fill inside each cycle, touches in a row on one band, a candle within reach of both bands, three intervals with no candle, fewer candles than the band needs, bots created a day and sixty days back, a selected bot, no bot selected in Crypto and in Stocks, and a save and a restore. Each fleet drew the counts, the CYCLE TIME and the MISSED CYCLE lines it was built to show, and a restored bot wrote no line twice. A second count, written from the rule above with no platform code, read the same cycles on every fleet and on two tracked tablets at BB Tolerances of 0.25 and 1 percent. No venue call and no bot figure differs from the build before, and no header caption or figure moves.

Read again with the money strip in four columns and EXCHANGES, BOTS and ERRORS in one grey segment, in both builds and on the browser page, at 1440 by 900 and at 1536 by 937 at 125 percent, with Live, Paper and Sim in front. Each moved figure, its colours, its mouse-over and its pulse read as they did before, and a press on ERRORS opens the Error Log while a press on any other cell opens nothing. The four money columns draw at one width. The narrowest window falls from 1452 to 1400 pixels in Segoe UI, from 1514 to 1494 in DejaVu Sans and from 1586 to 1576 in DejaVu Serif.

### The asset class group

One square holds six segments: Crypto, Stock, Commodities, Forex, Indices and Futures / Perps. A press retitles the window, moves the Live layer and filters the tabs again (`src/gui/main_tabs/header_strip.py, in HeaderStripMixin.select_asset_class`). A class with no venue draws Get Started and a greyed button that says so (`src/gui/main_tabs/asset_class_surface.py, in class_state`).

The Privacy Mode button sits under the square, level with the main tabs, and spans the square's width. It shows while the Live tab is shown. A press masks every registered field, or shows them all again when all are masked (`src/gui/main_tabs/privacy_slot.py, in PrivacySlotMixin._on_privacy_slot_pressed`). The button reads Privacy: On only when all are masked, and Privacy: Off otherwise, and its mouse-over starts with Privacy Mode (`src/gui/main_tabs/exchange_tab_surface.py, in privacy_slot_label`). Both builds place it from the square's edges.

`src/gui/main_tabs/privacy_slot.py`, in `PrivacySlotMixin`

```python
    def _place_privacy_slot(self, _left_x: Any = None) -> None:
        """Hand ``_main_tabs`` the sector square's left and right edges, in window pixels."""
        square = self._class_group_widget
        left = square.mapTo(square.window(), QPoint(0, 0)).x()
        self._main_tabs.set_privacy_slot(left, left + square.width())

    def _show_privacy_slot(self, tab_name: str) -> None:
        """Show the Privacy Mode button while ``tab_name`` is ``LIVE_TAB``, and hide it otherwise."""
        self._main_tabs.set_privacy_shown(tab_name == LIVE_TAB)
```

Read in both builds at 1536 by 937 at 125 percent, at 1400 by 900 and at 2560 by 1440: the button spans the square's width under it, its words fit with room to spare, and its bottom edge is level with the main tabs' bottom edge. It hides on the Charts tab. A press masks all 21 registered fields and the six header figures, and a second press shows them again.

**The words "and its bottom edge is level with the main tabs' bottom edge" above are overtaken.** They are not edited and not removed.

Now: the Privacy Mode button is 27 pixels tall in both builds, and it sits centred in the height of the main tab row. In the Qt build the row is the tab bar, and the corner sets the button's margins from the bar's top and height (`src/gui/main_tab_book.py, in PrivacySlot._fit`).

```python
        if self._rows is not None:
            row_y, row_px = self._rows
            tall = self.button.height()
            top = max(0, row_y + (row_px - tall) // 2 - at.y())
            bottom = max(0, self.height() - top - tall)
```

Now: in the React build the row is the bar page's tab strip, and the button sits at half its height (`src/gui/web/main_window.js, in PrivacyButton`). Each move of the square also hands the TA-IVP panels the square's edges (`src/gui/main_tabs/privacy_slot.py, in PrivacySlotMixin._place_privacy_slot`).

### The tab row

| Tab | What it does | Follows the class | Page |
| --- | --- | --- | --- |
| Sim | Replays bots on stored history. | Yes | [simulator.md](08-tabs/simulator.md) |
| Paper | Runs bots on live prices with a pretend balance. | Yes | [paper-trader.md](08-tabs/paper-trader.md) |
| Live | Trades on real venues with real orders. | Yes | this page |
| Charts | Draws one chart per traded symbol. | Yes | [asset-charts.md](08-tabs/asset-charts.md) |
| Inspector | Scans markets and proposes topologies. | Yes | [market-inspector.md](08-tabs/market-inspector.md) |
| Swarm | Draws bots as nodes, with wires. | Yes | [bot-swarm.md](08-tabs/bot-swarm.md) |
| PoA | Draws on the bar, and no press opens it. | No | [proof-of-accumulation.md](08-tabs/proof-of-accumulation.md) |
| Quint | Draws on the bar for the Quintessence Wallet, and no press opens it. | No | [proof-of-accumulation.md](08-tabs/proof-of-accumulation.md) |
| History | Shows venue trades, paired and graded. | Yes | [history.md](08-tabs/history.md) |
| Status | Shows subsystem health. | No | [system-status.md](08-tabs/system-status.md) |
| Console | Shows every log line and signal check. | No | [console.md](08-tabs/console.md) |

The class-following tabs are declared in `src/gui/main_tabs/class_filter_tab.py, in CLASS_TAB_ATTRS`, and each tab's mouse-over in `src/gui/main_tabs/main_window_surface.py, in TAB_TOOLTIPS`.

The eleven tabs share the width from the bar's left edge to the Live tab's vertical bar, one equal share each, with no gap between two tabs. They widen and narrow as the vertical bar moves. While another tab is shown, they keep the width the vertical bar last set. Each label keeps 4 pixels of space at each side, and the bot pane never draws narrower than eleven tabs of 72 pixels, so no label is cut. Both builds take the shares from one function.

`src/gui/main_tabs/main_window_surface.py`, in `tab_widths`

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

On each venue page, the news line and the data pool line under it end at the left edge of the next-to-last main tab. Beside them, the three add buttons fill a block two tab places wide and two rows high: +Exchange under the next-to-last tab and +Bot under the last tab on the news line's row, and +Fleet under +Exchange on the data pool line's row. The news line starts at the data pool line's left margin. All three buttons fill with the colour of the Market Sector the tab shows, and both builds take the sheet from one function. The exchange tab row holds no add button.

`src/gui/main_tabs/exchange_tab_surface.py`, in `add_button_style`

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

Read in both builds at the same three sizes, in all six Market Sectors: each button fills with its sector's colour, the news line's words start within 1 pixel of the data pool line's, a two-line headline takes two lines, and no letter is cut. A headline over 220 characters ends at a word with an ellipsis (`src/gui/main_tabs/crypto_news_ticker_surface.py, in capped_title`).

Now: the three add buttons share one width and one height, in both builds. The width is the narrower of the last two tab places, less the 1 pixel each button keeps clear at each side, so two buttons of one colour stay apart. The buttons keep no padding, so "+Exchange" fits whole on a tab of 72 pixels, the narrowest the bar draws. The two button rows split the height of the news line's row and the data pool line's row, so each row stays as tall as its own line and the buttons move no row below them. The block follows the tabs at each move of the vertical bar (`src/gui/main_tabs/exchange_tab_surface.py, in venue_layout`). A press on +Fleet opens the fleet menu on that venue, described under [The fleet menu](#the-fleet-menu).

```python
block = held[-1 - ADD_BLOCK_PLACES :]
places = [right - left for left, right in zip(block, block[1:])]
...
    ADD_WIDTH: min(places) - 2 * ADD_CELL_INSET_PX,
    ADD_LEFTS: {
        ADD_EXCHANGE_KEY: block[0] + ADD_CELL_INSET_PX,
        ADD_BOT_KEY: block[1] + ADD_CELL_INSET_PX,
        ADD_FLEET_KEY: block[0] + ADD_CELL_INSET_PX,
    },
```

| Control | What it does and what it reads |
| --- | --- |
| Get Started tab | Shows until the class has an exchange, with a heading, an Add Exchange button and a hint. `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._build_trading_tab` |
| +Exchange | Sits under the next-to-last main tab, left of +Bot, in the Market Sector's colour. Opens Settings on the Exchanges tab, and greys when the class has no venue. `src/gui/main_window.py, in MainWindow._add_exchange` |
| Exchange sub-tabs | One page per stored exchange, seated on every class it serves. Reads the stored exchange list, and the tabs change when a Settings window closes. A press changes the page. An exchange that a saved bot names gets a page too, on the next 2-second refresh, even when Settings does not list it. `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._show_exchange_tab`, `src/gui/main_window.py, in MainWindow._sync_exchange_tabs` |
| Exchange tab arrows | Show in the last place of the exchange tab row while more exchange tabs exist than fit. A press moves the row one tab; at either end the arrow toward that end greys and moves nothing. `src/gui/main_tab_book.py, in ArrowSlot` |
| +Bot | Sits under the last main tab, right of +Exchange, in the Market Sector's colour. Opens the Create Auto Trader wizard on this class. It refuses while the fleet is sealed or no stored venue serves the class. `src/gui/main_window.py, in MainWindow._create_bot` |
| +Fleet | Sits under +Exchange, beside the data pool line, in the Market Sector's colour. Opens the fleet menu on this venue. It refuses as +Bot refuses, and while a batch or a pre-flight check is on its way. `src/gui/fleet_creation.py, in FleetCreationMixin._create_fleet` |
| Data pool line | Shows cache slots, freshest and oldest ages, stale count and cache-hit share, each second. `src/gui/main_tabs/exchange_tab_surface.py, in pull_rate_text` |
| DATA POOL STOPPED banner | A red line. It shows when this venue made no calls and the newest reading is over 60 seconds old. `src/exchange/fetch_stall.py, in stall_seconds` |
| API ACCESS REQUIRED line | An amber line. It shows while Settings holds no API keys for this exchange, and counts the bots below that wait. `src/gui/main_tabs/exchange_tab_surface.py, in access_wait_words` |
| News line | One headline each 15 seconds from ten RSS feeds, fetched hourly. A long headline wraps onto a second line, and one longer than two lines ends at a word with an ellipsis. Hover pauses it, and a press opens the story. `src/gui/crypto_news_ticker.py, in fitted_lines`, `src/gui/crypto_news_ticker.py, in open_story` |

### The exchange tab row

Now: each exchange tab takes the place and the height of the main tab above it, in both builds, and follows it at each move of the vertical bar. The React build reads the height off its main tab bar. The tabs abut, and each keeps 4 pixels of space at each side of its words, as a main tab does. The Get Started tab takes the first place the same way. The last place, under the last main tab, holds the blue arrows of the TA-IVP's Bot selector, with the same glyphs, size and sheet, so ten exchange tabs fit beside eleven main tabs. The arrows show only while more exchange tabs exist than places. A press on the right arrow moves the row one tab, and the left arrow moves it back. At either end, the arrow toward that end greys and a press moves nothing. When the selected exchange is out of view, the row moves the fewest tabs that bring it into view. A venue name wider than its place shrinks one pixel at a time, to 9 pixels at the least, as the bot lists' figures do. The Qt build reads `src/gui/main_tabs/trading_tab_surface.py, in exchange_row`, and the React build reads the same rule in `src/gui/web/trading_tab.js, in exchangeRow`.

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

### The fleet menu

Now: +Fleet opens one menu over the venue it was pressed on. Its fields stand in this order: Base Currency, Target Balance, the Hedging box, Preset, the "Show targeted assets" box, and the asset matrix (`src/gui/main_tabs/fleet_menu_surface.py, in FIELD_ORDER`). The Qt build draws it with widgets and the React build draws it in a page, and both read one model.

```python
FIELD_ORDER = ("base", "target_balance", "hedging", "preset", "show_targeted", "matrix")
```

Now: the Base Currency list and the asset matrix are the New Bot wizard's own lists for that venue and sector, read from the venue's recorded markets (`src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.filter_assets`). While the "Show targeted assets" box is off, the matrix leaves out each asset a Scrumming bot of the fleet trades, on any venue and in any Base Currency. The box is off at each open, and a tick lists every asset again. A Base Currency the venue quotes no market in draws the wizard's no-market line.

```python
def shown(self) -> list:
    """The ``listed`` markets the matrix draws: untargeted ones, or all with ``show_targeted``."""
    return [one for one in self.listed() if self.show_targeted or not one["targeted"]]
```

Now: Target Balance takes a figure from 1 to 1,000,000 dollars, the span of the wizard's own box. Zero, a negative figure, an empty entry, NaN and an infinite figure turn Create off, and the line under the matrix names the refusal (`src/gui/main_tabs/fleet_menu_surface.py, in entered_figure`).

Now: the Hedging box is checked at each open. While a batch is on its way it is locked, as the other fields are. Each bot a batch makes takes the Target Balance as its Hedge Balance. While the box is checked the bot's hedging is on, and while it is clear the bot's hedging is off, whatever the Preset holds (`src/gui/main_tabs/fleet_menu_surface.py, in FleetMenuModel.bot_config`).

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

Now: Create takes the checked markets one at a time, in matrix order, and names each one made or refused in the menu (`src/gui/fleet_creation.py, in FleetBatch`). A market first meets the wizard's own checks: a readable Preset in the Scrumming mode, a sector that offers its Scrumming variant, and no refusal from the wizard's market rule. A refused market is skipped, and the rest of the batch goes on.

Now: the pre-flight check then reads each symbol from one market read of the venue (`src/gui/preflight_check.py, in market_check`). A failed check, a pre-flight warning and the phantom call-load warning each refuse the market, because a batch asks no Yes or No for one market. A market that passes is made idle through the wizard's own creation step (`src/gui/main_window.py, in MainWindow._create_from_config`). The fleet file is written once when the batch ends with a bot made.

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

Now: while a batch is on its way, a second +Fleet or +Bot press writes one Trading Gate Activity line and opens nothing (`src/gui/main_window.py, in MainWindow._held_preflight`). Close ends the batch: each market not yet reached is named and is not made, and each bot already made stays.

Now: each bot takes every setting of the Preset but its two hedging settings, the menu's venue, Base Currency, asset, Target Balance and Hedging box, and the tab's sector. Its voting weights start where a wizard bot's start, and a phantom timeframe the wizard would refuse is dropped (`src/gui/main_tabs/fleet_menu_surface.py, in FleetMenuModel.bot_config`).

```python
ta = str(config["ta_timeframe"])
held_ta = snapped_timeframe(self.exchange_id, ta) or ta
config["phantom_timeframes"] = phantom_kept(
    config["phantom_timeframes"], held_ta, offered
)
return with_new_bot_weights(config)
```

### The bot tables

On the Scrumming table, a press on a row draws that bot on the Indicator Voting Panel, and a second press on the same row clears the panel (`src/gui/main_tabs/bot_status_table_surface.py, in selection_after_press`). A press on a column label sorts that column, and blanks sink (`src/gui/main_tabs/bot_status_table_surface.py, in order_statuses`). A press on an Extractor row only selects it for the command bar (`src/gui/react_exchange_tab.py, in ExchangeTabReact.select_extractor`). A held bot's Symbol cell turns red, and it and the Fire button name the hold in their mouse-over (`src/gui/main_tabs/bot_status_table_surface.py, in held_tooltip`).

Now: the columns of both lists line up with the main tabs' edges in both builds, and follow them at each move of the vertical bar. The Scrumming list fills its row and leaves no empty space beside it. Its first seven columns take one tab place each, Ammo takes the places under Quint and History, and Fire and Detail take the places under Status and Console, below +Exchange and +Bot. The list runs to the frame line beside the vertical bar. While its rows pass its height, its scroll bar takes the right end of the place under Console, and Detail ends at the scroll bar's left edge. The Extractor list's eight columns take the first eight places. The first column starts on the first pixel inside the main tab book's frame. That frame's line runs down from the first tab's left edge, so nothing lies between the line and the column. The Live page keeps no left margin, and in Qt the layer's tab book draws no left frame line. The last column of both lists draws its right rule in both builds (`src/gui/widgets/exchange_tab.py, in ExchangeTab._fix_columns`, `src/gui/web/exchange_tab.js, in TableSpace`).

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

Now: each figure in both lists shrinks its text as its digits grow, so the whole figure stays on one line in its cell. The figures are Value, Trades / Fills, Target, Target A15, Target A14 and Ammo, and the Extractor list's Trades, Pool and Liquid. A figure starts at its list's own size and steps down one pixel at a time, to 9 pixels at the least, and keeps 3 pixels clear of each cell edge. Both builds run the one rule (`src/gui/main_tabs/bot_status_table_surface.py, in fitted_font_px`). A figure still wider than its cell at 9 pixels draws on two lines in Qt and ends with an ellipsis in React.

```python
def fitted_font_px(width_at: Any, room_px: float, start_px: int) -> int:
    if start_px <= CELL_MIN_FONT_PX:
        return start_px
    for size in range(start_px, CELL_MIN_FONT_PX, -1):
        if width_at(size) <= room_px:
            return size
    return CELL_MIN_FONT_PX
```

Now: every caption in the bot list draws on one line, in both builds. The Trades column reads Trades / Fills, the two figures it prints, and its mouse-over names both. The Current Position Value column reads Value.

`src/gui/main_tabs/bot_status_table_surface.py, in COLUMN_LABELS`

```python
COLUMN_LABELS = (
    "Asset",
    "Symbol",
    "Value",
    TRADES_FILLS_WORDS,
```

| Scrumming Bots column | What it shows and what it reads |
| --- | --- |
| Asset | The asset's kept logo, else its name. A press opens the asset's organisation site over https, and an asset with no address opens nothing. `src/gui/main_tabs/bot_status_table_surface.py, in organisation_address` |
| Symbol | The pair, coloured by bot state. A press opens the pair's chart on the exchange's site. `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel._symbol_cell` |
| Value | The Current Position Value: held units at a fresh exchange price. Blank when the price is missing or over 20 seconds old. `src/gui/main_tabs/table_cells_surface.py, in TableCellsModel.position_value_cell`. The 20 is the stored limit an order reads too. `src/core/price_age.py, in price_age_limit_s`. The Price Age Limit row of [Settings > Trading](08-tabs/settings.md#settings--trading) sets it. |
| Trades / Fills | The bot's trade count. It is its market's orders since 1 April from the stored trade record, then the fills after a slash where more, and a + while the market has had no whole read since launch. `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel._write_row`, `src/exchange/history_store.py, in stats_figure` |
| Target | The balance the bot returns to: the grown target, else the Target Balance. `src/gui/main_tabs/bot_status_table_surface.py, in target_value` |
| Target A15, Target A14 | The target restated in that asset, with its 24-hour drift. Blank when the asset is that market, a dash when the pair is unlisted, and pending until the rate arrives. `src/gui/main_tabs/table_cells_surface.py, in TableCellsModel.target_denom_cell` |
| Ammo | Distance from target, unsigned. Green above target, red below, grey when stale. It is Current Position Value less the Target, from the same units. `src/gui/main_tabs/table_cells_surface.py, in TableCellsModel.ammo_cell` |
| Fire | One press on one bot. The next section covers it. While the hard breaker holds, a press is refused and keeps nothing, so press it again after Reset All Breakers. On a bot no tick runs, it is refused the same way, so press it again after Start. `src/trading/bot_container.py, in BotManager.force_fire`. On a price past its age limit the tick drops the press, so press it again once a fresh price is in. `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_waits_for_price` |
| Detail button | Opens the bot settings window and selects the row. `src/gui/main_window.py, in MainWindow._on_bot_clicked` |
| Round header dots | Hides that column behind asterisks. Filled shows and hollow hides. Target's three columns share one field, as do Position Value and Ammo. `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel.on_privacy_toggled` |

Now: when the exchange confirms a fill, the units the Ammo cell reads move in the same step as the units Current Position Value prices, on every fill path, so both cells show the fill in the same redraw (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._book_sale`). After a sale is booked, the bot reads the exchange once, and that reading stands (`src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.refresh_priced_figures_after_fill`).

Now: the Ammo cell is Current Position Value less the Target, from the units that cell prices, in both builds. A balance reading moves those units only through the holdings audit and the start-up read, so a reading that still holds the units from before a sale cannot put the old figure back in the cell. Stop and Start leave the figure as it is. With no exchange price, Current Position Value is blank and the Ammo figure is marked stale (`src/gui/main_tabs/table_cells_surface.py, in TableCellsModel.ammo_cell`).

Now: when the exchange confirms a buy with Stack Mode on, the Trades count and the other figures the fill settles are written before the first rung of its ladder goes out, so Trades moves in the same redraw as Current Position Value. The fill is announced once, after the rungs, and names the rungs it opened (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._book_then_ladder`).

Now: while a new bot's first buy waits, the mouse-over of its Symbol cell has one more line that names the hold. The line under the header of its Detail window names it too, and an open Detail window reads it again at each bot tick. The words change at the tick the hold changes. They clear at the tick the first buy goes out, at the tick the position stops reading empty, and at the tick the first buy reads made. The Symbol cell keeps its state colour (`src/gui/main_tabs/bot_status_table_surface.py, in symbol_tooltip`).

`src/gui/main_tabs/bot_status_table_surface.py` — `symbol_tooltip`

```python
held = held_tooltip(tooltip, status)
line = first_buy_line(first_buy_hold_of(status))
return held + TOOLTIP_LINE_GAP + line if line else held
```

| Extractor Bots column | What it shows and what it reads |
| --- | --- |
| Bot ID | The bot's id. `src/gui/main_tabs/extractor_bot_table_surface.py, in row_values` |
| Symbol | The pool's base currency, with a coin mark. `src/gui/main_tabs/extractor_bot_table_surface.py, in row_values` |
| Mode | The word extractor, coloured by state. `src/gui/main_tabs/extractor_bot_table_surface.py, in row_values` |
| Trades | The bot's trade count. `src/gui/main_tabs/extractor_bot_table_surface.py, in row_values` |
| Pool | The pool budget in dollars, from the configured chunk size. `src/gui/main_tabs/extractor_bot_table_surface.py, in row_values` |
| Liquid | The pool's share not in a position, in green, yellow or red. The mouse-over counts positions. `src/gui/main_tabs/extractor_bot_table_surface.py, in deployment_split` |
| Fire | Always off. Manual Fire sits per position in the Detail window. `src/gui/main_tabs/extractor_bot_table_surface.py, in buttons` |
| Detail button | Opens the bot settings window. `src/gui/main_window.py, in MainWindow._on_bot_clicked` |

### The Fire button

A press queues an order to target on the next tick, past the gates, and it refuses inside 1% of target (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_manual_rebalance`). A press that buys also sends nothing while the venue lists an open buy on the market, or while that list cannot be read (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._refuses_stacked_buy`).

While the hard breaker holds a bot, a press queues nothing and the status log names the breaker, and the button keeps its colour (`src/trading/bot_container.py, in BotManager.force_fire`).

Now: while the hold stands, the button reads Held, dotted, and its mouse-over names the hold (`src/gui/main_tabs/bot_status_table_surface.py, in refused_fire`).

Now: a press that buys spends only dollars no other bot's queued buy-backs or wire credits hold, and the log names those dollars when none are left (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._held_for_other_bots`). A press on a tranche whose fold still waits on the venue's answer sends nothing and reads refused (`src/trading/bot_container.py, in BotContainer.guarded_place_order`).

**The first sentence of the Now line above is overtaken.** It is not edited and not removed.

Now: a press that buys spends the cash the venue reports free, less the orders sent and not yet answered and the sale cash the venue has not settled. No Fold Tranche's dollars or wire credits, this bot's or another's, count against it. A rebalance buy is cut to that figure, and a tranche's Fire it cannot cover is refused, keeps nothing and asks to be pressed again once the venue reports the cash free (`src/trading/container/order_watch.py, in OrderWatch.press_again`).

Now: a press that sells takes only the units above the Target past the bot's open sale orders, and the order door refuses it where a newer price shows it would take the held units below the Target. A part the venue leaves open counts as an open sale order until it fills or a read cancels it. The venue count a press checks leaves out the units other bots on that venue hold (`src/trading/scrumming_bot.py, in ScrummingBot._resting_sales`).

**The words "past the bot's open sale orders" in the Now line above and in the No Trade, dotted row below are overtaken.** They are not edited and not removed.

Now: a press that sells takes the units above the Target past only the sales the bot already sent. An open Stack Tranche order does not shrink it, and one whose fill after the sale would take the held units below the Target is cancelled first. The mouse-over reads "no units stand above the Target past the sales this bot already sent" (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._manual_sale_plan`).

Now: a press sends one order that fills at once, and the table names the order each market receives. An immediate-or-cancel limit order is priced off the venue's own book, read at the send. A buy takes the offers and a sale the bids, from the best level on, until the levels read hold its units. The venue fills what it can at once and cancels what it cannot fill, so the press leaves no open order (`src/trading/bot_container.py, in BotContainer.guarded_place_order`).

| Market | The order the venue receives |
| --- | --- |
| A whole-unit spot buy on Binance, Bitget, Bybit, Coinbase, Gate, HTX, MEXC or Poloniex, whose market buy names a cash amount | An immediate-or-cancel limit buy in whole units. `src/trading/scrumming/sizing.py, in whole_unit_buy_needs_limit` |
| Any other spot buy on those venues | A market buy of the cash its units cost at the venue's last price. `src/exchange/ccxt_connector.py, in CCXTConnector.prepare_order` |
| A market that takes no market order, such as Gemini and Interactive Brokers crypto | An immediate-or-cancel limit order of the same size. `src/trading/scrumming/sizing.py, in market_replaces_market_order` |
| Every other market | A market order of the same size. |

With no book read, nothing goes out, and the press reads REFUSED with why. A US equity press outside the regular session sends nothing, and the press reads REFUSED, the market is outside the venue's session. Self-Destruct, the expiry close, detonation, the sale and buy of a bot that trades invisible, and an Extractor's exit and buy send their market orders the same way.

`src/trading/scrumming/sizing.py, in taker_limit_price`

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

Now: the Fire button's mouse-over opens with the newest press, its time and what became of it: QUEUED, SENT, FILLED, HELD or REFUSED. A refused press reads refused and names its cause there, cut to fit the mouse-over's 20 words (`src/gui/main_tabs/bot_status_table_surface.py, in press_tooltip`). The bot's Detail window shows the whole line under its header, with why. Both builds show the same words. A held press names the earlier open order, its units and its price (`src/gui/main_tabs/bot_status_table_surface.py, in press_line`).

`src/gui/main_tabs/bot_status_table_surface.py, in PRESS_LINE_FORMAT`

```python
PRESS_LINE_FORMAT = "LAST FIRE PRESS {at}, {kind}: {words}."
```

Now: a press while the bot has an earlier open order asks first, in both builds. That order is an earlier press's order, or, for a press that buys, the bot's own buy. Yes cancels that order at the venue, books what it filled, and sends this press at the bot's next tick. No sends nothing, and the line reads HELD. A press that reaches its tick while such an order is open also sends nothing and reads HELD. A press that buys while the venue lists an open buy the bot did not record, or while that list cannot be read, sends nothing and reads REFUSED with why (`src/gui/main_window.py, in MainWindow._on_bot_fire`).

`src/trading/bot_container.py, in BotContainer.order_holding_press`

```python
held = self._resting_order_for(*PRESS_BOOKERS)
if held is None and buys:
    held = self._resting_order_for(*PRESS_BUY_HOLDERS)
return held
```

Fire and Ammo use their colours differently. Ammo is green above target, and Fire is red to sell above target.

| What the button shows | What it means |
| --- | --- |
| Solid red, glowing | Above target, and the venue answered the bot's order to sell back to target on its newest read, so the header counts it in TRADE NOW. A press sells what still stands above target, and the mouse-over says when nothing does. `src/gui/main_tabs/bot_status_table_surface.py, in armed_fire` |
| Dashed red | Above target, and no order to sell went out on this read: a gate or a later check holds the sale, or the order went out on an earlier read. The mouse-over names any gate that holds it, and for a refused sale it reads Auto-scrum refused with the cause. A press sells anyway. `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel._armed_fire`. A press does not pass a price past its age limit. `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_waits_for_price` |
| Solid green, glowing | Below target, and the venue answered the bot's order to buy back to target on its newest read, so the header counts it in TRADE NOW. A press buys what still stands below target, and the mouse-over says when nothing does. `src/gui/main_tabs/bot_status_table_surface.py, in armed_fire` |
| Dashed green | Below target, and no order to buy went out on this read: a gate or a later check holds the buy, or the order went out on an earlier read. A press buys anyway. `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel._armed_fire`. A press does not pass a price past its age limit. `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_waits_for_price` |
| Muted, dashed, glowing | The position ceiling stops automatic buys. A press buys past it. `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel._armed_fire` |
| Amber fill, amber text or red text | Parked at target: at the band, tracking or searching. A press does nothing. `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel._armed_fire` |
| No Trade, dotted | A press will not act. The distance sits inside 1% of target, or the exchange disputes the bot's unit count. A press that sells also will not act while no units stand above the Target past the bot's open sale orders, or too few for the venue's minimum order, and the mouse-over names which. `src/gui/main_tabs/bot_status_table_surface.py, in manual_fire_verdict` |
| Held, dotted | A press will not act. The hard breaker holds every order, and the mouse-over names the hold. `src/gui/main_tabs/bot_status_table_surface.py, in manual_fire_verdict` |
| Grey, off | The bot is neither running nor paused. `src/gui/main_tabs/bot_status_table_surface.py, in BotStatusTableModel._fire_button` |

Now: a press also will not act while New Trading Rule 1 holds its side: a press that sells while the forming candle is red, and a press that buys while it is green. The button then reads No Trade, dotted, and its mouse-over reads MANUAL FIRE WILL NOT ACT with the rule's words. A press the rule holds reads REFUSED with those words (`src/trading/scrumming_bot.py, in ScrummingBot.manual_press_refusal`).

**The second sentence of the first paragraph under The Fire button, the Now line above on a press that sells past only the sales the bot already sent, the words "That order is an earlier press's order, or, for a press that buys, the bot's own buy." in the Now line above on a press that asks first, and the code block under that line are overtaken.** They are not edited and not removed.

Now: a press that buys counts every open buy this bot sent, at any price, and buys the units below the Target less those. It sends nothing while the venue lists an open buy on the market that the bot did not send, or while that list cannot be read, and the press reads REFUSED with why (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_manual_rebalance`).

Now: a press that sells takes the units above the Target less every open sale this bot sent, at any price, its Stack Tranche orders among them. A part of a press the venue leaves open counts as an open sale until it fills, the venue closes it, a Yes to a later press's question cancels it, or a read cancels it because its fill would take the held units below the Target. Where open Stack Tranche orders alone leave the press no units, or fewer than the venue's minimum order, the button reads No Trade, dotted, and the mouse-over names the one with the highest price. With no open sale and no units above the Target, the mouse-over reads "no units stand above the Target past the open sales this bot sent" (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._manual_sale_plan`).

Now: the order a press asks about is an earlier press's order. Where none is open, and the open orders this bot sent on the press's side leave the press no units or fewer than the venue's minimum order, it is the one of them with the highest sale price or the lowest buy price. A press that sells and a press that buys ask the same way, and the box never names an open Stack Tranche order. Yes cancels that one order, and at the next tick the press goes out for what the other open orders leave (`src/trading/bot_container.py, in BotContainer.order_holding_press`).

`src/trading/scrumming_bot.py, in ScrummingBot.press_covering_order`

```python
side = SIDE_BUY if buys else SIDE_SELL
at = as_finite_float(self.stats.current_price if price is None else price)
if self._target_trade_holder(buys, at or 0.0) is None:
    return None
return farthest_from_market(super()._open_orders_of(side), side)
```

Now: where the open orders this bot sent leave an automatic scrum or fold no units, or fewer than the venue's minimum order, the Held by line of the Fire button's mouse-over names one of them alone: the one with the highest sale price or the lowest buy price, with its id, its side, its unfilled units and its price. The gate record and the bot log line name it in the same words, and both builds show the same words (`src/gui/main_tabs/bot_status_table_surface.py, in blockers_text`).

```python
holds = open_order_holds(blockers)
if holds:
    return BLOCKERS_TIP_FORMAT.format(blockers=holds[0])
```

### An order and the age of its price

An order starts on a price at most 20 seconds old, the start figure of the Price Age Limit row. The age counts from the moment the venue answered, whichever read brought the price. The bot's own read, the shared read and a price kept after a refused read all keep that moment (`src/exchange/data_pool.py, in TickerEntry.take`). On Robinhood and on a broker it is the moment the program read the answer (`src/exchange/base.py, in Ticker`).

Two clocks count the age, and the larger figure stands. A wall clock that steps back cannot make a price young (`src/core/price_age.py, in ReadMoment.age_s`).

The bot reads the age at its decision, after each wait, and at the last moment before the order leaves. An order that waits behind other calls is read at its turn, and once more at its own request to the venue (`src/exchange/ccxt_connector.py, in reads_hold_at_post`).

Past the limit the order does not start. Nothing is booked, spent or queued, and no error is counted. The bot's log reads HELD or PRICE WAIT with the age and the limit, and the Fire button's mouse-over names the wait. The bot decides again at its next read of the price, which its Read Rate sets (`src/trading/bot_container.py, in BotContainer.order_refusal`).

A bot whose quote is not a dollar sizes its orders with the quote's dollar rate. The rate keeps the moment it was read, and the same limit holds the order (`src/trading/scrumming_bot.py, in ScrummingBot.price_reads`).

The limit is one stored figure, 20 at the start, and the Current Position Value cell reads it too. The Price Age Limit row of [Settings > Trading](08-tabs/settings.md#settings--trading) sets it, from 10 to 60 whole seconds, and Save hands it to every running bot. A stored value that is not a whole number from 10 to 60 reads as 20 (`src/core/price_age.py, in price_age_limit_s`).

| Path | On a price past the limit |
| --- | --- |
| An order a tick sends on its own | Not sent. `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_waits_for_price` |
| A rung of the ladder a filled fold opens | Sent. Its price is the fold's own cost, and no market price decides it. `src/trading/scrumming_bot.py, in ScrummingBot._spawn_stack_from_fold` |
| Fire on a bot's row | Dropped by the tick it asked for, and the status log says to press it again. `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_waits_for_price` |
| Fire on a queued tranche | Refused in words, and the tranche stays as it is. `src/trading/scrumming_bot.py, in ScrummingBot._refuse_tranche_fire` |
| Self-Destruct, the expiry close | Sent at market, at any age. Where the market takes no market order, it goes as an immediate-or-cancel limit order priced off the venue's book, read at the send. With no book read nothing goes out: the close tries again at the next tick, and Self-Destruct reads failed and leaves the bot as it was. `src/trading/bot_container.py, in BotContainer._book_taker_price` |
| The start handshake, the start-up pull, the holdings audit | No unit is adopted and no lot is booked at it. The audit reads the price again first. Each says so and tries again. `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._lot_price` |
| An Extractor's buy, exit and Fire | Held the same way. `src/trading/extractor_bot.py, in ExtractorBot._fire_artillery` |
| A resend of an order with no answer | Waits and keeps its id. `src/exchange/idempotency.py, in IdempotencyLayer.withdraw_send` |
| A cancel | Always sent, because it carries no price. `src/exchange/ccxt_connector.py, in CCXTConnector.cancel_order` |

### A sale and the venue's book spread

Before a sale goes out, the bot reads the venue's best bid and ask. The slippage check judges their spread against the tolerance of the asset's class (`src/core/execution_discipline.py, in verify_book_spread`).

Now: the asset's class is the bot's own class, the class its gate record names (`src/trading/bot_container.py, in BotContainer._asset_class`). It is the class the venue recorded for the market, else the class the bot was created with, else crypto. Crypto tolerates a spread of 4% of the mid price and stocks 2%, and a class with no figure of its own tolerates 2% (`src/trading/scrumming/sizing.py, in class_tolerance`). No asset's name decides its class.

A saved bot whose config names no class takes its venue's class when the app restores it. That is stocks where the venue's broker route serves stocks and none of its routes serves crypto, and crypto on every other venue (`src/exchange/api_access.py, in venue_class`).

| Sale | Order | What the check does |
| --- | --- | --- |
| A scrum, a distribution sale | Limit at the bot's price, or market while the bot trades invisible (an immediate-or-cancel limit where the venue takes no market order) | Past the tolerance the sale is not sent, and the log reads SELL CANCELED (VH). With no book read the sale is held, and the log reads SELL HELD (no book spread). `src/trading/scrumming/execution.py, in ExecutionEngineMixin._checked_sale` |
| A Fire press that sells | Market (an immediate-or-cancel limit where the venue takes no market order) | Past the tolerance, or with no book read, the press sends nothing. The log and the trade line read MANUAL FIRE WILL NOT ACT and say why. `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_manual_rebalance` |
| Detonation, Self-Destruct, the expiry close | Market (an immediate-or-cancel limit where the venue takes no market order) | The log names the spread and the tolerance in a SPREAD line, or says no spread was read, and the exit sells all the same. `src/trading/scrumming/execution.py, in ExecutionEngineMixin._exit_spread_note` |
| A Stack Tranche order, opened or joined | Limit at the tranche's own price, cancelled on the spot when the bot trades aggressive | No check. The limit price bounds the fill. `src/trading/scrumming_bot.py, in ScrummingBot._join_stack_order` |

**The row "A Stack Tranche order, opened or joined" in the table above is overtaken.** It is not edited and not removed.

Now: a Stack Tranche sends no order. The sale at its price is the scrum the gates call for, the table's first row (`src/trading/scrumming_bot.py, in ScrummingBot._open_fold_stack`).

Each venue's connector answers the book. A venue reached through ccxt answers its order book. Robinhood and each broker answer the best bid and ask of their quote, one level deep. A broker whose quote names no price answers no book, so a sale it would send is held (`src/stocks/broker_exchange.py, in BrokerExchange.get_orderbook`).

`src/trading/scrumming/execution.py, in ExecutionEngineMixin._checked_sale`

```python
judged = await self._counted_book_spread(price)
if judged.spread_pct is None:
    return SaleCheck(judged.status, None, SPREAD_UNREAD_REFUSAL)
```

### A buy and the venue's book spread

Before a buy goes out, the bot reads the venue's best bid and ask, and the slippage check judges their spread against the same tolerance of the bot's own class (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._judged_book_spread`).

| Buy | Order | What the check does |
| --- | --- | --- |
| A fold, an entry, a hedge buy, a Fire on a queued tranche | Limit at the bot's price, or market while the bot trades invisible (an immediate-or-cancel limit where the venue takes no market order) | Past the tolerance the buy is not sent, and the log reads BUY CANCELED (VH). With no book read the buy goes out. `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_buy` |
| A Fire press that buys | Market (an immediate-or-cancel limit where the venue takes no market order) | Past the tolerance the press sends nothing. The log and the trade line read MANUAL FIRE WILL NOT ACT and say why. With no book read the buy goes out. `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_manual_rebalance` |

A refusal on either side names the class and the tolerance the check used, as in "the venue book spread 5.0000% is past the crypto class tolerance of 4.00%". The bot log, Trading Gate Activity, the gate log, the order log, the REFUSED trade line, the Fire button's mouse-over and the Detail window's LAST FIRE PRESS line read the same words (`src/trading/scrumming/execution.py, in spread_refusal`). Each exit's SPREAD line names the same class and tolerance.

`src/trading/scrumming/execution.py, in ExecutionEngineMixin._judged_book_spread`

```python
symbol = self.config.symbol
asset_class = self._asset_class(symbol)
tolerance = class_tolerance(asset_class)
kept, status, spread = verify_book_spread(
    price, await self._book_spread_pct(symbol), tolerance
)
```

### An order's path

Every order a bot sends, on every venue, automatic or from a Fire press, writes each step of its path to the order log, orders.log in the trade folder of the log folder. Each line names the step, the side and the market. It names the order's venue id, or, before the venue answers, the id the bot gave the order (`src/trading/bot_container.py, in BotContainer.order_step`).

`src/trading/container/order_path.py, in STEP_LINE_FORMAT`

```python
STEP_LINE_FORMAT = "ORDER {step}: {head}: {words}."
```

| Step | What the line says | Code |
| --- | --- | --- |
| SENT | The order about to leave | `src/trading/bot_container.py, in BotContainer.guarded_place_order` |
| ANSWERED | The venue's answer: the order's status, the units it filled and their average price. An answer that is an error names the error | `src/trading/bot_container.py, in BotContainer.guarded_place_order` |
| NO ANSWER | The call timed out or lost its connection. No order is known, so the id stays held, and the next send of the same decision reads the venue under it | `src/exchange/ccxt_connector.py, in send_unanswered` |
| OPEN | The venue holds the order open with units unfilled | `src/trading/bot_container.py, in BotContainer._hold_resting_order` |
| FILLED | A fill the bot books: its units, its price and how it was booked | `src/trading/bot_container.py, in BotContainer._announce_fill` |
| REFUSED | A check or the venue stopped the trade, and the cause | `src/trading/bot_container.py, in BotContainer.refusal_step` |
| CANCEL SENT, CANCEL REFUSED | A cancel the bot sent, and whether the venue took it | `src/trading/scrumming_bot.py, in ScrummingBot._cancel_sales` |
| CLOSED | The venue closed an open order the bot held, and what it filled | `src/trading/bot_container.py, in BotContainer._retire_resting_order` |
| READ | A read of the venue's open orders that differs from the one before: each order it lists, and each order the bot's record lacks or no longer finds | `src/trading/bot_container.py, in BotContainer._note_listing` |
| RESTORED | An open order the bot takes back from its saved state when it starts | `src/trading/bot_container.py, in BotContainer._import_resting_orders` |

A refused trade names its cause in four places: the Fire button's mouse-over, Trading Gate Activity, the bot log and the gate log. The mouse-over of an automatic sale reads Auto-scrum refused, and of an automatic buy Auto-fold refused, each with the cause. The gate row's blocker carries the cause in brackets (`src/trading/gate_vocabulary.py, in refused_blocker`).

`src/trading/gate_vocabulary.py, in REFUSED_BLOCKER_FORMAT`

```python
REFUSED_BLOCKER_FORMAT = "{label}({cause})"
```

A refused Fire press writes a gate row of its own, and its mouse-over opens with the press time and the cause (`src/trading/scrumming/snapshots.py, in SnapshotEmitterMixin._note_press_refusal_row`).

A sale or a buy that the venue holds open with nothing filled is not refused. Its trade line reads PLACED and names that open order (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._note_unfilled_send`).

A broker's refusal reads as a crypto venue's does. An answer the broker's own documentation names a refusal, and an order its connector stops before the order request goes out, read REFUSED with the cause in all four places, and no ORDER LOST line follows (`src/exchange/base.py, in answer_error`). Any other answer keeps the send held, as a send with no answer does.

| Broker | What reads as a refusal | Code |
| --- | --- | --- |
| Alpaca | Create Order answering 403 or 422 | `src/stocks/alpaca_connector.py, in ORDER_REFUSALS` |
| tastytrade | Submit Order answering 422 | `src/stocks/tastytrade_connector.py, in ORDER_REFUSALS` |
| E*TRADE | Place Order answering 400 | `src/stocks/etrade_connector.py, in ORDER_REFUSALS` |
| Interactive Brokers | The order route answering 400 | `src/stocks/ibkr_connector.py, in ORDER_REFUSALS` |
| Webull | The order route answering 401 | `src/stocks/webull_connector.py, in ORDER_REFUSALS` |
| Robinhood | HTTP 400, 401 or 403, a JSON-RPC request error, or a tool call that reports it failed | `src/stocks/robinhood_broker.py, in ORDER_REFUSALS` |
| Schwab, Fidelity | Every order, before any request. Schwab serves its order fields only to a signed-in developer, and Fidelity publishes no order route | `src/stocks/schwab_connector.py, in SchwabConnector.place_order` |
| Every broker | Anything that stops the order while it is prepared, an E*TRADE preview with no preview id among them | `src/stocks/broker_exchange.py, in BrokerExchange.place_order` |

Each read of the venue's open orders on the bot's market sets the Status tab's Active Buys and Active Sells from the venue's list. Where a read finds an order the bot's record lacks, or misses one the record holds, its READ line names each one on the bot log too (`src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._take_listing`).

The order log rotates at 50 MB and keeps five backups, as the trade log does. An order the venue fills at once writes about 1.1 KB, and a limit sale left open and then filled about 3 KB. A refusal writes one line of at most about 0.5 KB, once for each cause on each side, until another step on that side follows (`src/core/logging_engine.py, in LogManager.log_order_step`).

### A market's hours

Each market a bot trades carries a session, and the session sets the hours the market is open. One place answers for every session: whether the market is open at a moment, when it next opens, and when it next closes (`src/trading/scrumming/sizing.py, in session_open`).

| Session | Open | Next open and next close | Where the hours come from |
| --- | --- | --- | --- |
| Continuous | At every moment | None. The market does not close. | The venue's own words for Alpaca, tastytrade and Webull crypto. A Coinbase spot pair or perpetual, whose record holds no window. `src/trading/scrumming/sizing.py, in CITED_VENUE_SESSIONS` |
| US equity | 9:30 to 16:00 Eastern, Monday to Friday. Closed on an NYSE holiday. On an NYSE early-close day the market closes at 13:00, and the after-hours window at 17:00. | The next regular open and the next regular close. `src/stocks/market_hours.py, in next_regular_open` | NYSE's own calendar for 2026 to 2028, and ICE's notices for 2025. `src/stocks/market_hours.py, in US_MARKET_HOLIDAYS` |
| A dated contract | From the record's open time to its close time, and closed inside its maintenance span | The record's open time, or the end of its maintenance, while still ahead. The start of its maintenance, or the record's close time. | The venue's product record. `src/exchange/ccxt_connector.py, in market_session_window` |
| No session | Not known | None | Nothing names the hours. The futures sectors of five venues hold no session, because each venue sets hours per contract. Fidelity's crypto and metal desks hold none, because their hours fit neither session. |

A moment that is not a number, or is not finite, answers "not known". It is never read as open. The NYSE calendar runs to the end of 2028, so a later holiday is not held.

The order path reads this place at the last moment before an order leaves. A US equity order outside the regular session is held, and the next tick decides again. A paper order and a back-test order are held the same way. A bot does not yet sleep when its market closes.

```python
# src/trading/scrumming/sizing.py, in outside_session
def outside_session(session: Optional[str], moment_s: Any) -> bool:
    return session == SESSION_US_EQUITY and session_open(session, moment_s) is False
```

| Session | Source |
| --- | --- |
| US equity, 2026 to 2028 | https://www.nyse.com/markets/hours-calendars |
| US equity, 2025 | https://ir.theice.com/press/news-details/2022/NYSE-Group-Announces-2023-2024-and-2025-Holiday-and-Early-Closings-Calendar/default.aspx |
| US equity, the closure of 9 January 2025 | https://ir.theice.com/press/news-details/2024/The-New-York-Stock-Exchange-Will-Close-Markets-on-January-9-to-Honor-the-Passing-of-Former-President-Jimmy-Carter-on-National-Day-of-Mourning/default.aspx |
| A dated contract | https://docs.cdp.coinbase.com/api-reference/advanced-trade-api/rest-api/products/get-product |
| Continuous, Alpaca crypto | https://docs.alpaca.markets/docs/crypto-trading |
| Continuous, tastytrade crypto | https://tastytrade.com/crypto/ |
| Continuous, Webull crypto | https://developer.webull.com/apis/docs/trade-api/crypto/ |
| No session, Webull futures | https://developer.webull.com/apis/docs/trade-api/futures |
| No session, E*TRADE futures | https://us.etrade.com/what-we-offer/investment-choices/futures |

### The command bar

Each command acts on the selected row. With no row selected it logs "Select a bot first." Hold SHIFT for the all-bots form.

Now: Start, Pause, Stop, Restart and Delete each span two list columns and stand on those columns' outer edges, with no gap between two buttons, in both builds. Start spans the first two tab places. Restart spans the seventh column and Ammo, three places, and Delete spans Fire and Detail, the last two places, so the edge between Restart and Delete is the edge between the History and Status tabs (`src/gui/main_tabs/exchange_tab_surface.py, in venue_layout`).

```python
commands = COMMAND_SPAN_COLUMNS * len(COMMAND_BUTTONS)
...
scrum = filling_rights(held, scrum_columns)
...
    COMMAND_RIGHTS: scrum[
        COMMAND_SPAN_COLUMNS - 1 : commands : COMMAND_SPAN_COLUMNS
    ],
```

| Button | What it does and what it reads |
| --- | --- |
| Start | Connects to the exchange, then starts the bot. `src/gui/main_window.py, in MainWindow._on_bot_command`. A bot whose exchange has no stored API keys is not started, as [A bot whose exchange has no keys](#a-bot-whose-exchange-has-no-keys) says. A bot keeps one tick loop in any state: Start resumes the loop a paused or errored bot already has. It does not end a hard hold: the log names the breaker and writes no RUNNING line. `src/trading/bot_container.py, in BotContainer.start` |
| Pause, Stop | Pauses or stops the bot. `src/gui/main_window.py, in MainWindow._on_bot_command`. A paused or stopped bot reads nothing and sends nothing on its own, and a fill books at the first worked tick after Start. `src/trading/scrumming_bot.py, in ScrummingBot.tick_stop_reason` |
| Restart | Stops the bot, connects again and starts it. A bot whose exchange has no stored API keys is left as it is. `src/gui/main_window.py, in MainWindow._on_bot_command` |
| Delete | Asks Yes or No first. Yes stops the bot and removes it. SHIFT changes nothing. `src/gui/main_window.py, in MainWindow._on_bot_command` |
| SHIFT: Start All | Starts every idle or stopped bot, one at a time, with a progress window. A held bot is passed at once and listed with its hold. A bot whose exchange has no stored API keys is passed at once and listed as held: API Access Required. `src/gui/main_window.py, in MainWindow.run_fleet_sequence` |
| SHIFT: Restart All | Restarts every bot the manager holds, one at a time. A bot whose exchange has no stored API keys is passed the same way. `src/gui/main_window.py, in MainWindow.run_fleet_sequence` |
| SHIFT: Pause All, Stop All | Pause All takes every running bot and Stop All takes every bot, on every exchange and class. `src/gui/main_window.py, in MainWindow._global_bot_cmd` |

Each command that reaches the handler writes one BOT COMMAND line to the system log. It names the command, the route it came by, the branch that runs and the venue. The route reads the React Live page command bar, the Live tab command bar on the Qt build, or the fleet sequence, which runs at launch and on Start All and Restart All. A command no branch answers, or a bot the manager no longer holds, writes BOT COMMAND WITH NO BRANCH (`src/gui/main_window.py, in MainWindow._on_bot_command`).

On the React build, the Live page then writes LIVE PAGE COMMAND. It names the command, SHIFT, the venue and what the page did with the press: sent to the bot handler, sent to the fleet handler, or refused with no bot highlighted. A press no venue page holds, or one with no handler, writes LIVE PAGE COMMAND DROPPED (`src/gui/react_trading_tab.py, in TradingTabReact.run_press`).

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

A Start, a Restart, Start All, Restart All and the start at launch ask the venue off the window's thread. The window, its heartbeat and every running bot go on while the venue answers.

The connect loads the market list on the venue's own worker, and all its tries end inside 307.2 seconds. The account read comes from the shared balance read where that read holds the bot's coins, or from one read of its own. Each of these calls ends inside its own time limit, and a venue that does not answer in time ends the start in the same failure line as before, with the reason. Start All counts its 8 seconds for a bot from the moment the venue answers. While a bot waits, the progress window shows it as starting, and the sequence starts no other bot.

A second Start of a bot that waits writes one line and starts nothing. Pause, Stop, Restart, Delete, a fleet lock, a venue removal and a window close each end a start that waits. The line names the reason, nothing starts, and the next Start asks the venue again.

`src/gui/main_window.py` — the two lines a start that waits can write

```python
START_ON_WAY_FORMAT = "Bot {bot_id} is already starting: it waits for {venue}."
START_ENDED_FORMAT = (
    "Bot {bot_id}: its start waited for {venue} and ended: {reason}. "
    "Nothing was started."
)
```

### A bot whose exchange has no keys

A bot waits when Settings holds no API keys for its exchange. The check reads the same stored fields that a Start reads (`src/exchange/api_access.py, in api_access_required`). A bot whose exchange has keys starts as before.

A waiting bot stays Idle. A press of its own Start or Restart writes one Trading Gate Activity line and opens no window. Start All, Restart All and the launch auto-start pass the bot at once. The progress window lists it as held: API Access Required, and the next bot starts.

Each exchange that a saved bot names gets its own sub-tab, so a waiting bot is always on a screen. The API ACCESS REQUIRED line on that sub-tab counts the bots that wait. An imported fleet brings no keys, so each of its exchanges that Settings does not already hold shows this line until its keys are saved.

```python
def api_access_required(settings: Any, exchange_id: Any, sector: Any = "") -> bool:
    """True where ``settings`` holds no ``exchange_id`` entry or leaves a ``start_key_fields`` field empty."""
    entry = settings.get_exchange(exchange_id) if settings is not None else None
    if not entry:
        return True
    return not all(entry.get(name) for name in start_key_fields(exchange_id, sector))
```

Saving an exchange's keys offers to start the bots that waited on it. The Settings window notes the waiting bots when it opens. When it closes after a save that gives their exchange keys, a box asks "Start the waiting bots?" (`src/gui/main_window.py, in MainWindow._offer_released_starts`). The box names each bot on that exchange that waited with API Access Required. It names no bot on another exchange, and no running or paused bot. A save that leaves no bot waiting shows no box.

The box has two buttons. Start runs the named bots through the Start All sequence, one at a time, with its progress window. Not now starts none, and the bots stay Idle until Start or Start All. Each answer writes one Trading Gate Activity line. With either answer the API ACCESS REQUIRED line is gone, because the exchange now has keys.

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

The window opens maximized (`main.py, in main`). Three bars divide the Live tab, and a drag moves each one. The vertical bar and the bar above the logs open where the operator's reference picture of the Live tab puts them. Each splitter scales its two sizes to its own length, so each bar opens at the same share on a screen of any size. Nothing stores a bar's place, so each launch opens on these sizes again.

| Bar | Where it opens | What follows it |
| --- | --- | --- |
| Vertical bar, between the bot pane and the voting panel | The bot pane and the voting panel at 949 to 566. The bot pane never draws narrower than 792 pixels. `src/gui/main_tabs/trading_tab_surface.py, in LIVE_TOP_SPLITTER_SIZES_PX`. In the React build, the voting panel keeps the width of the TA-IVP header's three parts side by side only where the bot pane's 792 pixels leave room for it. `src/gui/web/trading_tab.js, in Splitter` | The main tabs. `src/gui/main_tab_book.py, in HandleEdgeFollower`, `src/gui/react_trading_tab.py, in TradingTabReact.show_bot_pane_edge` |
| Bar above the Trading Gate Activity and API logs | The panes above and below it at 558 to 115. `src/gui/main_tabs/trading_tab_surface.py, in LIVE_MAIN_SPLITTER_SIZES_PX` | Nothing else moves. |
| Bar between the two logs | Half to each log. `src/gui/main_tabs/trading_tab_surface.py, in LOG_SPLITTER_SIZES_PX` | Nothing else moves. |

### The two log panes

| Control | What it does and what it reads |
| --- | --- |
| Trading Gate Activity | Timestamped bot lines, gate lights and system messages. It keeps 5,000 lines. `src/gui/widgets/status_log.py, in StatusLog` |
| Pause Console | Holds new lines until Resume Console. The buffer holds 2,000, and a full buffer drops the newest. `src/gui/widgets/status_log.py, in StatusLog.log` |
| API Interaction Log | One block per API entry, each line wrapped inside the pane. It keeps 2,000 lines. `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._build_trading_tab` |
| Pause API Log | Holds new entries until Resume API Log. The buffer holds 2,000, and a full buffer drops the oldest. `src/gui/main_window.py, in MainWindow._on_api_event` |

Now: each exchange call writes one API Interaction Log entry whose reason names what the call feeds and why it is asked now, as `fetch_open_orders <market> for <what it feeds>; asked now because <the cause>`. A call no caller named reads "no caller named what this read feeds or why it is asked now" (`src/exchange/api_logger.py, in why_now`).

```python
if cause is None:
    return f"{what}; {UNNAMED_CAUSE}"
return f"{what} for {cause.feeds}; asked now because {cause.because}"
```

Now: a bot past its interval whose vote cannot read writes one Trading Gate Activity line that says why. A failed candle fetch writes its error. A short answer writes the count of candles the venue sent and the intervals they cover, and a market listed fewer than 30 intervals ago waits and its line says so. After a failed fetch, that market's candles wait out the data pool's cool-off before the next ask: 30 seconds at first, doubling to 300 while fetches keep failing (`src/trading/candle_feed.py, in FeedRead.line`).

`src/trading/candle_feed.py, in FeedRead.line`

```python
if self.error:
    return (
        f"TA NOT READ: the {frame} candle fetch failed ({self.error}). "
        f"No vote and no trade until a fetch answers."
    )
```

Now: a venue candle that a read cannot use no longer stops the read. The read names that candle once, by its open time, and goes on. A candle with no volume keeps its prices for the vote and the band, and a candle whose prices do not read counts as an interval with no trade. No later read tries the same copy again, and a new copy from the venue takes its place. This adds no call to the venue (`src/trading/candle_feed.py, in CandleRepairs.read`).

`src/trading/candle_feed.py, in BAD_CANDLE_KEPT_FORMAT`

```python
BAD_CANDLE_KEPT_FORMAT: str = (
    "TA CANDLE WITHOUT VOLUME: the venue's {frame} candle at {at} UTC came back "
    "with {reason}. The vote reads its prices, and the volume indicators read the "
    "candles after it. No read tries this copy again, and a new copy from the "
    "venue takes its place."
)
```

Now: the market's next candle fetch asks the venue once more for a candle a read could not use. That fetch runs anyway, after the next candle open, and its window reaches back past the bad candle's open time, so the refresh adds no call. A copy that comes back bad again is never asked for again, because each later window starts after it (`src/exchange/data_pool.py, in CacheEntry.next_window`).

`src/exchange/data_pool.py, in CacheEntry.next_window`

```python
if self.bad_settled_ms:
    first_ms = max(self.bad_settled_ms) + period_ms
```

Now: every venue the platform trades hands a candle field the venue left out or blank to the read as no number. ccxt's own parser does it for the ccxt venues, the Robinhood candle reader does it for Robinhood, and `src/stocks/broker_exchange.py, in bar_figure` does it for the brokers. Two candle paths take no start time, Gemini's candles and every broker's bars, so there the venue may send a known-bad candle again, and the platform drops it before the store (`src/stocks/broker_exchange.py, in BrokerExchange.get_ohlcv`).

| Venue | Candle sizes | Refresh of a bad candle |
| --- | --- | --- |
| Coinbase, Binance, Kraken, KuCoin, Bybit, OKX, OKX US, Gate, Bitget, HTX, MEXC, Bitfinex, Poloniex, Bitstamp, Crypto.com | each venue's own list (`src/exchange/timeframes.py, in available_timeframes`) | the window starts after a known-bad candle |
| Gemini | 1m, 5m, 15m, 30m, 1h, 6h, 1d | the venue sends its whole set, and the parser drops the known-bad candle |
| Robinhood | 5m, 1h, 1d, read from Coinbase's public candles | the window starts after a known-bad candle |
| Alpaca, IBKR, Robinhood stocks, Webull | each broker's own bar widths | the bar count ends before a known-bad candle while no market close lies after it |
| E*TRADE, Schwab, Fidelity, Tastytrade | none: each connector answers no bar (`src/stocks/fidelity_connector.py, in FidelityConnector.get_bars`) | none |

### The Indicator Voting Panel on this tab

![The Indicator Voting Panel, at the right of the Trading tab.](p27-i1.png)

[07-indicators.md](07-indicators.md) holds the indicator formulae.

| Control | What it does and what it reads |
| --- | --- |
| Title | Reads TA-IVP at 12 pixels, larger than the header's other text at 10 pixels. The header splits its width into three even parts: the title at the left, the Timing row in the middle, and the Bot selector with its arrows and privacy dot at the right. Text wider than its part wraps onto another line, and the header grows to hold it. `src/gui/main_tabs/indicator_panel_surface.py, in HEADER` and `src/gui/widgets/header_parts.py, in HeaderParts`. In the React build, where the panel is narrower than the three parts side by side, the parts stack in one column, each the full width, so the selector and its arrows stay in view. `src/gui/web/indicator_panel.js, in headerColumns`. On the React Sim page the flip button shares the title's third, and the vertical bar stops at 347 pixels, where both fit whole. |
| Timing row | Shows what the selected bot's last read did in the BB Tolerance zone: outside the zone, waiting while the vote reads deeper, trade now, late turn, or held, with the gate that held it. The row shows short words, such as Scrum held by MOTD, and the mouse-over opens with the full words, such as Scrum held by Minimum Opposing Trade Distance. The bar is the vote's confidence over the waiting bar, as a share of the room above that bar, and it is empty when the trade fires. Where the part is too narrow, the bar and its figure move under the words. The mouse-over gives the line, the boost and the bar as figures. Before a new bot's first buy, the row reads the first buy's own test of the lower zone, so it shows outside the zone, Fold waiting or Fold trade now. After a switch of bot the row reads no reading yet until that bot's next refresh. Net and Comp stay the pure vote. `src/trading/vote_boost.py, in zone_state` and `src/gui/main_tabs/indicator_panel_surface.py, in timing_payload` |
| Bot selector | Picks the bot whose votes draw. It lists every Scrumming bot, on every class. Each entry is the bot's pair alone, with no bot id. Where two bots trade one pair, the later ones read the pair with #2, #3 and on, in the order the bot list holds them, which on Live is the order the bots were added. Its words draw at 10 pixels and wrap onto a second line where the part is too narrow. `src/gui/indicator_panel.py, in IndicatorVotingPanel.update_bot_list` and `src/gui/main_tabs/indicator_panel_surface.py, in selector_labels`. Each entry sits centred in its field, in the closed selector and in the open list, in both builds. The closed selector draws no drop-down arrow in either build. `src/gui/main_tabs/indicator_panel_surface.py, in SELECTOR_TEXT_ALIGNMENT` |
| Previous, next | Step the selector one bot, and stop at each end. `src/gui/indicator_panel.py, in IndicatorVotingPanel._step_bot` |
| Staleness label | An amber line naming stored votes and their age, or the cause when no votes exist. `src/gui/indicator_panel.py, in IndicatorVotingPanel.show_no_data` |
| Rate strip | A15 and A14 dollar prices, small units per dollar and per cent, and the source. `src/gui/indicator_panel.py, in IndicatorVotingPanel.update_currency_rates` |
| Privacy dot | Masks the selector text. The votes stay visible. `src/gui/indicator_panel.py, in IndicatorVotingPanel._apply_privacy_mask` |
| TF column | One row per timeframe, the bot's own plus its phantoms', shortest first. `src/gui/main_tabs/indicator_panel_surface.py, in timeframe_rows` |
| Twelve voter columns | BB, VTX, MACD, SRsi, Ichi, Vol, Sling, ADX, STrd, ZSc, KER and RSI. Each cell shows direction and confidence; ADX, ZSc and KER show raw readings. `src/gui/main_tabs/indicator_panel_surface.py, in indicator_cell_text`. A cell's mouse-over shows its vote, then the readings that fit within twenty words. `src/gui/main_tabs/indicator_panel_surface.py, in indicator_cell_tooltip` |
| Net | The signed bull-minus-bear tally for that row. `src/gui/main_tabs/indicator_panel_surface.py, in net_cell` |
| Comp | Net blended with the higher-timeframe phantoms, and a dash on phantom rows. `src/gui/main_tabs/indicator_panel_surface.py, in comp_cell` |
| Conf | A painted bar over the agreement percentage. The bar spans the cell and fills the percent the figure prints, in the figure's colour. A row with no vote draws no bar. `src/gui/main_tabs/indicator_panel_surface.py, in conf_cell` |
| Bars | One bar per voter and one pillar each for Net, Comp and Conf, for the first-listed timeframe. `src/gui/main_tabs/indicator_panel_surface.py, in collated_pillars` |
| Locks line | Reads No active timeframe locks. Nothing creates a lock, so it stays. `src/gui/indicator_panel.py, in IndicatorVotingPanel._setup_ui` |

Now: the votes are the selected bot's own read at its TA timeframe, made at the top of each worked tick. A bot whose last candle fetch failed shows its stored votes with their age, and the staleness label names the fetch's error. A bot whose market holds fewer than 30 intervals names the intervals it holds, as the Trading Gate Activity line does (`src/gui/main_window.py, in MainWindow._ivp_empty_state_cause`).

`src/gui/main_window.py, in MainWindow._ivp_empty_state_cause`

```python
feed = getattr(bot, "ta_feed", None)
feed_cause, feed_detail = feed.cause() if feed is not None else ("", {})
if feed_cause:
    detail.update(feed_detail)
    detail["symbol"] = getattr(bot.config, "symbol", "") or ""
    return feed_cause, detail
```

Now: the Timing row's vote, its confidence and its bar are the vote the zone timing read, with each indicator's early reversal reading counted for the turn. The voter columns, Net and Comp keep each indicator's own vote (`src/trading/vote_boost.py, in zone_state`).

**The words "so it shows outside the zone, Fold waiting or Fold trade now" in the Timing row above are overtaken.** They are not edited and not removed. A first buy that a racing band holds shows Fold held by band pace, as a later fold does, and the mouse-over reads the band moving past its normal pace, a large candle (`src/gui/main_tabs/indicator_panel_surface.py, in ZONE_GATE_WORDS`).

Now: a trade New Trading Rule 1 holds shows Rule 1 as its hold in the Timing row, and the mouse-over names the rule and the colour that holds the side (`src/gui/main_tabs/indicator_panel_surface.py, in ZONE_GATE_WORDS`).

**The words "such as Scrum held by MOTD", "such as Scrum held by Minimum Opposing Trade Distance" and "The bar is the vote's confidence over the waiting bar, as a share of the room above that bar, and it is empty when the trade fires" in the Timing row above are overtaken.** They are not edited and not removed.

Now: the Timing row names the phase the bot's last read stands in, in the strategy's terms, and gives each phase its own bar: MOTD + BBEx, Zone Approach and Zone Travel. The figure after the bars is the percent of the phase the row names (`src/trading/zone_phase.py, in zone_phase`).

| Phase | 0% | 100% | Colour |
| --- | --- | --- | --- |
| MOTD + BBEx | the previous Scrum or Fold's price | the Minimum Opposing Trade Distance from that price, with its BB Extension where the local band lies past that distance, when the next re-zero opposes the previous trade; the Scrumming Interval when it does not | red until the bot's own distance checks pass, green once they do |
| Zone Approach | the end of MOTD + BBEx, or the band's midline for a bot that knows no previous Scrum or Fold | the zone's edge, where BB Tolerance first reads the zone | grey |
| Zone Travel | the zone's edge | the band price, touched or breached, a wick inside the forming candle included | amber while the read waits, green when the trade fires, red while a gate holds it |

Now: the row measures from the previous Scrum or Fold, on Live, Paper and Sim alike. MOTD + BBEx turns green on the same read the Minimum Opposing Trade Distance and the Scrumming Interval let the trade through, so Zone Travel reads only once both are met, and a band contact reads Zone Travel 100%. A bot restored from a save that holds no previous Scrum or Fold price takes the fill price of the last Scrum or Fold its save names, and never the price of a later hedge, DIST sale or detonation (`src/trading/scrumming/state_io.py, in restored_opposing_fill`). A bot that knows no previous Scrum or Fold, a new one or a restored one whose save names none, starts at Zone Approach until its next Scrum or Fold, and where the zone's edge falls inside MOTD + BBEx the Zone Approach bar does not show (`src/trading/zone_phase.py, in meter_anchor`).

Now: inside the zone, the words add what the read did, in short words: waiting, trade now, late turn, or the short name of the gate that holds it. At the band, Zone Travel reads 100%, and the words name trade now, or band pace while a large candle holds the trade. The words read trade now or late turn only on the read on which the venue answers the order to re-zero, as the header's TRADE NOW count does, and a read whose gate chain fired with no answered order reads check, for a check after the gate chain. A bot the header counts in OUTSIDE never reads waiting, and a read that tests no zone shows the phase the header kept. The mouse-over opens with the side and the full words, such as Scrum Zone Travel, held by Minimum Opposing Trade Distance, then gives each bar's percent. A figure of three digits draws one pixel smaller (`src/gui/main_tabs/indicator_panel_surface.py, in timing_payload`).

```python
PHASE_MOTD: str = "MOTD + BBEx"
PHASE_APPROACH: str = "Zone Approach"
PHASE_TRAVEL: str = "Zone Travel"
```

**The words "or band pace while a large candle holds the trade" in the Now line above this block are overtaken on the scrum side.** They are not edited and not removed.

Now: the words name band pace for a fold only. A scrum at the upper band is never held by band pace, and a gate that still holds it is named by its short name, such as MOTD (`src/gui/main_tabs/indicator_panel_surface.py, in HOLD_WORDS`).

**The words "larger than the header's other text at 10 pixels" in the Title row, "Its words draw at 10 pixels" in the Bot selector row, and "Where the part is too narrow, the bar and its figure move under the words" in the Timing row above are overtaken.** They are not edited and not removed.

Now: the header's three parts each fill a third of its width. Every header text draws in the colour of the Bot selector's arrows. All of it draws at one size: 10 pixels, or 9 where the selector's widest entry needs 9 to fit. The title keeps 12 pixels. A selector entry still too wide at 9 pixels wraps onto a second line (`src/gui/main_tabs/indicator_panel_surface.py, in header_text_px`).

```python
def header_text_px(width_at: Any, room_px: float) -> int:
    from .bot_status_table_surface import fitted_font_px

    return fitted_font_px(width_at, room_px, HEADER_TEXT_FONT_PX)
```

Now: in the Qt build the header lays out and draws again only when its words, its size or its text size change. A refresh that brings the words and the size the header already shows asks for no layout and no redraw, so with nothing changing the window's main thread waits idle (`src/gui/widgets/header_parts.py, in WrappedComboBox.set_text_px` and `src/gui/widgets/zone_timing_row.py, in ZoneTimingRow.draw`).

```python
def set_text_px(self, text_font_px: int) -> None:
    if int(text_font_px) == self._text_font_px:
        return
    self._text_font_px = int(text_font_px)
    self.updateGeometry()
    self.update()
```

**The words "gives each phase its own bar" and "A figure of three digits draws one pixel smaller" above, and the Colour column of the phase table, are overtaken.** They are not edited and not removed.

Now: the Timing row shows the phase's name, one bar and the percent, on one line. The bar is the bar of the phase the name gives, and it takes the width its third leaves. It fills exactly the percent the figure prints, so 13% fills 13% of the bar. A phase not yet reached reads at most 99%, and its bar stops there. The bar's colour is the gradient's at that percent, red at 0% and green at 100%. What the read did, such as held by Minimum Opposing Trade Distance, moves to the mouse-over (`src/gui/main_tabs/indicator_panel_surface.py, in timing_share`).

```python
def timing_share(bar: dict) -> Optional[float]:
    if bar.get("reached") is True:
        return gradient.FULL_SHARE
    read = gradient.bar_reading(gradient.TIMING_BAR, bar.get("share"))
    if not read.readable:
        return None
    percent = min(TIMING_UNREACHED_CEILING, gradient.whole(read.share * PERCENT_SCALE))
    return percent / PERCENT_SCALE
```

**The words "red at 0% and green at 100%" above are overtaken.** They are not edited and not removed.

Now: the Timing bar's colour reads the one colour scale at its percent. It is white at 0%, red from 1%, orange at 25%, yellow at 50%, green at 75% and blue at 100% (`src/gui/main_tabs/indicator_panel_surface.py, in timing_bar_reading`).

```python
def timing_bar_reading(bar: dict) -> gradient.BarReading:
    return gradient.bar_reading(gradient.TIMING_BAR, timing_share(bar))
```

Now: every bar on the panel fills its value's share of its own range, with no least height. Every bar takes its colour from one gradient: red at 0, orange at a quarter, yellow at a half and green at 1. A voter's bar fills its confidence. Its colour reads the signed vote, so a strong bearish vote is red, no vote is yellow and a strong bullish vote is green. The Net pillar fills Net's share of minus to plus the weight that voted, and it stands half full at zero. The Comp pillar does the same against the largest weight of the rows it blends. Each of the two takes the gradient's colour at its share. The Conf pillar fills the confidence and the Conf cell's bar fills the percent its figure prints, and both read the signed vote, as a voter's bar does. Each voter, Net, Comp and Conf figure draws in its own bar's colour. A reading the panel cannot read draws an empty bar and a grey figure (`src/gui/bar_gradient.py, in bar_reading`).

```python
number = as_finite_float(value)
low = as_finite_float(lowest)
high = as_finite_float(highest)
if number is None or low is None or high is None or high == low:
    return BarReading(
        EMPTY_SHARE, rgb_of(UNREADABLE_COLOR), UNREADABLE_COLOR, False
    )
share = min(max((number - low) / (high - low), EMPTY_SHARE), FULL_SHARE)
rgb = gradient_rgb(color_position(bar, share, direction))
return BarReading(share, rgb, color_of(rgb), True)
```

**The words "red at 0, orange at a quarter, yellow at a half and green at 1" and "no vote is yellow and a strong bullish vote is green" above are overtaken.** They are not edited and not removed.

Now: every bar takes its colour from the one colour scale. Red sits at 0, orange at a quarter, yellow at a half, green at three quarters and blue at 1, and a bar whose value is exactly 0 is white. A voter's bar reads the signed vote, so a strong bearish vote is red, a weak vote is yellow, a neutral vote is white and a strong bullish vote is blue (`src/gui/bar_gradient.py, in GRADIENT_STOPS`).

```python
GRADIENT_STOPS: tuple[tuple[float, str], ...] = (
    (EMPTY_SHARE, ds.ERROR),
    (0.25, ds.WARNING_STRONG),
    (HALF_SHARE, ds.ACCENT_GOLD),
    (0.75, ds.SUCCESS),
    (FULL_SHARE, ds.SCALE_BLUE),
)
```

**The words "Reads TA-IVP at 12 pixels", "The header splits its width into three even parts: the title at the left, the Timing row in the middle, and the Bot selector with its arrows and privacy dot at the right", "and the header grows to hold it" and "In the React build, where the panel is narrower than the three parts side by side, the parts stack in one column, each the full width, so the selector and its arrows stay in view" in the Title row, and the words "the header's three parts each fill a third of its width", "All of it draws at one size: 10 pixels, or 9 where the selector's widest entry needs 9 to fit" and "The title keeps 12 pixels" above, are overtaken.** They are not edited and not removed.

Now: the TA-IVP header lines up with the panels above it, in both builds, on the Live, Paper and Sim tabs. Those pages keep no right margin, and the main tab book draws no right frame line, so the panel's right edge meets the Market Sector square's right edge (`src/gui/main_tabs/trading_tab_surface.py, in CONTAINER_MARGINS_PX` and `src/gui/main_tab_book.py, in MAIN_PANE_STYLE`).

Now: the window hands each panel the square's left and right edges (`src/gui/main_tabs/privacy_slot.py, in PrivacySlotMixin._place_privacy_slot`). The Bot selector and its two arrows fill the square's width. The privacy dot sits left of the square, 2 pixels from the left arrow. On Paper and Sim the Bot: label takes the left arrow's place. The Timing row keeps its size, a third of the header, and ends 2 pixels left of the dot. The title draws at 15 pixels, centred in the room left of the Timing row (`src/gui/main_tabs/indicator_panel_surface.py, in header_spans`).

```python
    selector_left = max(left, anchors["left_x"] - gap - lead_px)
    timing_right = max(left, selector_left - gap)
    timing_left = min(timing_right, max(left + title_px + gap, timing_right - share))
    return {
        "title": (left, max(left, timing_left - gap)),
        "timing": (timing_left, timing_right),
        "selector": (selector_left, min(width_px, anchors["right_x"])),
    }
```

Now: the selector is as tall as the Privacy Mode button, 27 pixels, and sits centred in the header's height. Each arrow is 14 pixels wide: its 10-pixel glyph, a 1-pixel border and 1 pixel clear on each side. The selector shows the chosen pair on one line at 10 pixels, or at 9 pixels where the pair needs 9 to fit. Each build measures the words in its own font, and one function decides the size (`src/gui/main_tabs/indicator_panel_surface.py, in selector_text_px`). A pair still too wide at 9 pixels wraps onto a second line inside the selector. The Timing row keeps 10 pixels.

```python
def selector_text_px(width_at: Any, room_px: float) -> int:
    from .bot_status_table_surface import fitted_font_px

    return fitted_font_px(width_at, room_px, HEADER_TEXT_FONT_PX)
```

Now: the header is as tall as its tallest part, with 2 pixels above and below. On Live and Paper, and on every React page, that part is the 27-pixel selector. On the Qt Sim page it is the 35-pixel flip button. Text wider than its part does not make the header taller (`src/gui/widgets/header_parts.py, in AnchoredParts.sizeHint`).

```python
return QSize(
    sum(one.width() for one in hints)
    + gaps
    + margins.left()
    + margins.right(),
    max((one.height() for one in hints), default=0)
    + margins.top()
    + margins.bottom(),
)
```

Now: once the window hands a React page the anchors, each part sits at its span and the parts never stack. A page stacks them in one column only before the anchors arrive (`src/gui/web/indicator_panel.js, in HeaderRow`).

```javascript
var local = localAnchors(spot);
var spans = local ? headerSpans(head, spot, local) : null;
```

**The words "The Bot selector and its two arrows fill the square's width" and "once the window hands a React page the anchors, each part sits at its span and the parts never stack. A page stacks them in one column only before the anchors arrive" above, and the code line `selector_left = max(left, anchors["left_x"] - gap - lead_px)`, are overtaken.** They are not edited and not removed.

Now: the selector part sits under the Market Sector square only while the square, the privacy dot and a 2-pixel gap lie wholly over the header. Where they do not, as when a 1024-pixel screen holds the window and the square sits past the window's right edge, each build lays the header out as it does with no anchors. The React page stacks the parts in one column where the panel is narrower than the three side by side, so the selector and its arrows stay in view. Qt gives each part an even share (`src/gui/main_tabs/indicator_panel_surface.py, in square_over_header`).

```python
return (
    anchors["left_x"] - CONTAINER_SPACING_PX - lead_px >= HEADER_MARGINS_PX[0]
    and anchors["right_x"] <= width_px + HEADER_ANCHOR_SLACK_PX
)
```

**The words "every bar on the panel fills its value's share of its own range", "A voter's bar fills its confidence", "The Net pillar fills Net's share of minus to plus the weight that voted, and it stands half full at zero" and "The Comp pillar does the same against the largest weight of the rows it blends" above are overtaken.** They are not edited and not removed.

Now: each voter's bar and the Net and Comp pillars start from a centre line across the middle of their space, in both builds, on Live, Paper and Sim. A bullish reading fills up from the line and a bearish one fills down. The fill is the reading's share of half the space, to the nearest whole pixel, so a full reading reaches the top or the bottom edge. A reading of 0 draws no fill, so its white shows in its figure alone, and a neutral vote reads 0. A reading under half a pixel draws no fill. The arrow inside a voter's bar keeps its direction. The Timing bar, the Conf pillar and the Conf cell's bar still fill from their base (`src/gui/main_tabs/indicator_panel_surface.py, in fill_edges_px`).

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

![The Trading tab in the Electron shell](../audits/2026-09-07_units/trading_tab_electron.png)

## How to use the Bot Wizard

The wizard's title reads Create Auto Trader. The Qt build draws `BotCreationWizard` and the React build draws `BotWizardReactDialog`, and a failed React import falls back to Qt (`src/gui/main_window.py, in MainWindow._create_bot`).

### The walk through the wizard

| Step | What it does and what it reads |
| --- | --- |
| Scrumming order | Trading Mode, Select Asset Pair, Trading Parameters, Phantom Bots, Finish. `src/gui/bot_wizard.py, in BotCreationWizard.nextId` |
| Extractor order | Trading Mode, Extractor Pool, Trading Parameters, Finish. `src/gui/bot_wizard.py, in BotCreationWizard.nextId` |
| Back, Next, Cancel | Back returns one page and keeps your entries. Cancel closes the wizard and makes no bot. `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.go_back` |
| Finish | Closes the wizard and builds the bot, which waits IDLE until Start. `src/gui/main_window.py, in MainWindow._create_bot` |
| A market no bot can trade | Finish keeps the wizard open and names why no built variant trades that market. `src/gui/bot_wizard.py, in BotCreationWizard.accept` |
| Pre-flight check | Scrumming only, after Finish. A missing venue, a missing symbol or a failed market read stops creation, and a failed price read does not. An inactive market, or a target under 3x the minimum cost, asks Yes or No. The check runs off the window's thread, and the status bar says what it waits for. No answer in 332.2 seconds stops creation as a failed market read. A second New Bot while it waits writes one line, and closing the window while it waits creates no bot. +Fleet runs the same market check on each market of a batch, from one market read. `src/gui/preflight_check.py, in check_symbol`, `src/gui/preflight_check.py, in market_check` |
| Parent check | Extractor only, after Finish. It stops creation unless exactly one Scrumming Bot holds the base currency. `src/gui/main_window.py, in MainWindow._refuse_extractor_without_parent` |

### Trading Mode page

| Class | What it offers |
| --- | --- |
| Crypto | Crypto Scrumming, ticked, and Base Currency Extractor (Multi-Target). `src/gui/main_tabs/bot_wizard_surface.py, in mode_offer` |
| Stock, Commodities, Forex, Indices, Futures / Perps | One ticked row: that class's own Scrumming option. No Extractor. `src/gui/main_tabs/bot_wizard_surface.py, in mode_offer` |

### Select Asset Pair page

| Row | What it does and what it reads |
| --- | --- |
| Exchange | Lists the stored venues that serve the class. Picking one loads its markets. The load runs off the window's thread, the status line says what it waits for, and Next waits until the markets land. `src/gui/bot_wizard.py, in AssetSelectionPage._fetch_markets` |
| Base Currency | Seven declared money legs, then any other leg the venue quotes. It opens on a leg the venue quotes. `src/gui/main_tabs/bot_wizard_surface.py, in opening_base_index` |
| Target Asset | Markets quoted in that base, highest volume first. A market no bot can trade says so and says why. `src/gui/bot_wizard.py, in AssetSelectionPage._filter_assets` |
| Information button | The Qt build opens the asset's description. The React build always answers that no description is available. `src/gui/main_tabs/bot_wizard_surface.py, in BotWizardModel.show_info` |
| Status line | Counts the pairs, and counts those that cannot carry a bot. `src/gui/bot_wizard.py, in AssetSelectionPage._filter_assets` |

### Trading Parameters rows

The first column gives each row's range and factory opening value. Order Visibility, Aggressive Trading, Target Balance, Enable Phantom Bots and Candles to lock open on your stored default (`src/gui/bot_wizard.py, in TradingParamsPage`). On a running bot the same rows wait for Apply Changes and reach the next tick.

| Row | What it does and what it reads |
| --- | --- |
| Order Visibility (Order Book) | Order Book sends limit orders and rests tranches on the book. Internal sends market orders and tracks tranches in the app. Reads `visibility`. `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_sell` |
| Aggressive Trading (off) | Sends Stack tranches in Order Book mode as immediate-or-cancel limits. A tranche above the market cancels unfilled. Reads `aggressive_trading`. `src/trading/scrumming_bot.py, in ScrummingBot._open_fold_stack` |
| Stack Mode (on) | Ladders a buy's units above its fill. Every filled buy ladders its units, the first buy, a hedge, a Manual Fire and a calibrating fold among them, and a buy that opens no ladder writes why to the bot log. A scrum sells as one order and opens no ladder. While a Stack Tranche a scrum left stands, a buy opens no ladder and grows that one instead. Reads `stack_mode`. `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_execute_scrum` and `src/trading/scrumming_bot.py, in ScrummingBot._spawn_stack_from_fold` |
| Split Distance (0.1 to 20%, 1%) | Sets the percent gap between tranches. Reads `split_distance`. `src/trading/stack_math.py, in ladder_offsets_pct` |
| Tranche Count (2 to 20, 3) | Sets the tranches a ladder aims for. Fewer appear under the venue minimum, or where two prices merge within 0.1%. Reads `stack_tranche_count_target`. `src/trading/stack_math.py, in split_scrum_into_tranches` |
| Spacing (Linear) | Picks the multipliers: Linear, Quadratic or Exponential. Reads `stack_spacing_mode`. `src/trading/stack_math.py, in level_multipliers` |

**The words "and rests tranches on the book" in the Order Visibility row above, and the Aggressive Trading row above, are overtaken.** They are not edited and not removed.

Now: Order Book sends limit orders and Internal sends market orders, and neither rests a Stack Tranche on the book (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_sell`). The page has no Aggressive Trading row, so the words "Aggressive Trading," in the paragraph above the table are overtaken too (`src/gui/bot_wizard.py, in TradingParamsPage`).

### Scrumming Settings rows

| Row | What it does and what it reads |
| --- | --- |
| Opposing Trade Interval (0.1 to 20%, 1%) | Sets the Target Delta a scrum needs, and the base of the opposing trade distance. Reads `scrumming_interval_pct`. `src/trading/otd_math.py, in minimum_opposing_trade_distance_pct` |
| BB Tolerance (0.25 to 5%, 1%) | Sets how close to a band, in percent of price, price counts as at that band on the Target Delta's side, for the band gate, FIRE and the Landing Strip. Reads `bb_tolerance_pct`. `src/trading/indicators/bb_proximity.py, in band_zone` |
| BB Proximity Boost (0 to 500%, 0%) | Inside the zone, raises the bar for waiting by up to this share as price nears the band edge. Reads `proximity_boost_pct`. `src/trading/vote_boost.py, in proximity_scale` |
| Landing Strip Candles (2 to 10, 3) | Sets the tight Heikin Ashi candles the band check needs. Reads `bb_landing_strip_candles`. `src/trading/indicators/bb_proximity.py, in detect_bb_proximity` |
| Landing Strip Boost (0 to 500%, 0.13%) | Inside the zone, raises the bar for waiting by this share per tapering candle of a run at least Landing Strip Candles long. Reads `landing_strip_boost_pct`. `src/trading/vote_boost.py, in landing_strip_steps` |
| TA Timeframe (the venue's list, 1h) | Sets the candle length for votes, bands and breakers. Reads `ta_timeframe`. `src/trading/scrumming_bot.py, in ScrummingBot.tick` |
| Target Balance ($1 to $1,000,000, $200) | Sets the value the bot trades toward. On Apply, a figure above the anchor keeps accrued growth, and one at or below moves both. Reads `target_balance`. `src/trading/scrumming_bot.py, in ScrummingBot.set_target_balance_live` |
| Max Entry Price (0 to 10,000,000, 0 off) | Refuses fold, hedge, entry and tranche Fire buys above this price. Reads `max_entry_price`. `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_buy` |
| Min Entry Price (0 to 10,000,000, 0 off) | Refuses the same buys below this price. Reads `min_entry_price`. `src/trading/scrumming/execution.py, in ExecutionEngineMixin._execute_buy` |
| Trading Fee % (0 to 5%, 0.6%) | Sets the fee inside the opposing distance. A higher fee the venue charged replaces it. Reads `trading_fee_pct`. `src/trading/otd_math.py, in trading_fee_pct_from_config` |
| Max Target Growth % (0 to 100%, 1%) | Caps target growth per cycle and the size of each fold order. 0% freezes the target and stops folds. Reads `max_target_growth_pct`. `src/trading/scrumming_bot.py, in ScrummingBot.cycle_growth_cap_usd` |
| Scrum Fold Ratio (1 to 100%, 100%) | On a plain scrum or cartridge sale, queues this share of proceeds for buy-back, and the rest stays cash. A Stack tranche fill queues nothing. Reads `scrum_fold_pct`. `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._apply_scrum_fold_pct` |
| Unit lines under this group | Name the market's unit rule. A whole-unit market adds its minimum, interval and position notes. `src/gui/main_tabs/bot_wizard_surface.py, in unit_notes` |

**The Scrum Fold Ratio row above is overtaken.** It is not edited and not removed. No screen offers the row now, and a sale's tranche keeps every unit it sold (`src/trading/scrumming/sizing.py, in fold_tranche_records`).

**The words "and the size of each fold order" and "and stops folds" in the Max Target Growth % row above are overtaken.** They are not edited and not removed.

Now: Max Target Growth % caps only the Surplus that grows the Target in a cycle, and 0% freezes the Target. No fold reads it, so a fold still buys the whole Target Delta (`src/trading/scrumming/sizing.py, in target_growth_applied`).

Now: the unit lines of a whole-unit market also name its Single Unit Tolerance, one unit's price in dollars at the current price, and say that each trade leaves the position within that amount of the Target (`src/gui/main_tabs/bot_wizard_surface.py, in tolerance_note`).

### Advanced Scrumming rows

| Row | What it does and what it reads |
| --- | --- |
| Read Rate (a size the venue serves below TA Timeframe, the longest) | Sets the candle size that spaces full reads in SEARCH, from the sizes `src/exchange/timeframes.py, in read_timeframes` offers. TRACK, FIRE and past Max Cartridge Size read ten times faster, and a bot the hard breaker holds reads at the SEARCH rate. Reads `scrum_read_timeframe`. `src/trading/container/config.py, in bot_read_timeframe` |
| Band Travel (0 to 100%, 70%) | Widens the fold distance by this share of band width, and lifts trend hold after that much travel. 0 is off. Reads `band_travel_pct`. `src/trading/otd_math.py, in band_extension_pct` |
| BB Bullseye Check (on) | Counts a band touch within 0.5%, or a wick within 0.2%, as the band edge for BB Proximity Boost. Reads `bb_bullseye_check`. `src/trading/vote_boost.py, in band_touch` |

**The BB Bullseye Check row above is overtaken.** It is not edited and not removed. No screen offers the row now, a saved bot that holds the key loads without it, and the touch it named always counts (`src/trading/container/config.py, in _sanitize_deprecated_kwargs`).

**The Read Rate row above is overtaken.** It is not edited and not removed. Read Rate offers the one size `src/exchange/timeframes.py, in refresh_timeframe` names, and it spaces the full checks outside the band zone in every ramp mode.

### Hedge Rebalance rows

| Row | What it does and what it reads |
| --- | --- |
| Hedge Rebalance Active (on) | Lets the reserve buy into a gap under target. Apply fills the reserve on tick and freezes it on untick. Reads `hedge_rebalance_active`. `src/trading/scrumming_bot.py, in ScrummingBot.set_hedge_rebalance_active_live` |
| Hedge Balance ($0 to $999,999,999, $200) | Sets the reserve ceiling. Apply leaves the current reserve alone. Reads `hedge_balance`. `src/trading/scrumming_bot.py, in ScrummingBot.set_hedge_balance_live` |

### Circuit Breakers rows

| Row | What it does and what it reads |
| --- | --- |
| Soft CB Threshold (0 to 100%, 25%, 0 off) | Shuts one side when a candle's range reaches this share of its open at the one read of that candle. Reads `circuit_breaker_soft_pct`. `src/trading/scrumming/circuit_breakers.py, in breaker_move` |
| Hard CB Threshold (0 to 100%, 35%, 0 off) | Trips the hard breaker at this range, and every order stops until a reset. The bot reads HELD and sends one alert. Each candle is read once, when the shared candles first show it, so a move after that does not count. Reads `circuit_breaker_hard_pct`. `src/trading/scrumming/circuit_breakers.py, in CircuitBreakerMixin._check_circuit_breakers` |
| Soft CB Cooldown (1 to 100, 3) | Sets how many new candles the shared candles must show before the shut side opens again. Reopening the app reads the newest candle as new, so it spends one. Reads `circuit_breaker_cooldown_candles`. `src/trading/scrumming/circuit_breakers.py, in CircuitBreakerMixin._read_breaker_candle` |
| Max Cartridge Size (0 to 200%, 10%, 0 off) | At this share of target the bot reads ten times as often and Cartridge Boost is full. A bot that has made no first buy holds a fold until the band and its own vote clear: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._first_buy_clears`. Reads `max_cartridge_size_pct`. `src/trading/scrumming/sizing.py, in cartridge_reached` |
| Cartridge Boost (0 to 500%, 0%) | Inside the zone, raises the bar for waiting by up to this share as the Target Delta grows toward Max Cartridge Size, the whole share from there. Reads `cartridge_boost_pct`. `src/trading/vote_boost.py, in cartridge_scale` |
| Smart Cartridge (on) | Replaces that percent with the Bollinger range of the last read, floored at the interval, so Max Cartridge Size moves with the band each candle. A new bot starts with "Calibrate to BB range" ticked in every bot wizard, and a saved bot keeps its own setting. Reads `max_cartridge_smart`. `src/trading/scrumming/sizing.py, in smart_cartridge_pct` |
| Smart Ceiling (1 to 100%, 30%) | Caps the Smart Cartridge figure. Reads `max_cartridge_smart_ceiling_pct`. `src/trading/container/config.py, in smart_cartridge_ceiling_pct` |

**The words "until the band and its own vote clear" in the Max Cartridge Size row above are overtaken at the band itself.** They are not edited and not removed. A bot with no first buy that reads price at or past the live lower band buys whatever its vote reads (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._first_buy_read`).

**The words "the bot reads ten times as often and" in the Max Cartridge Size row above are overtaken.** They are not edited and not removed. The bot reads at its Read Rate outside the band zone and each 5 seconds inside it (`src/exchange/fleet_clock.py, in block_runs_full`).

### Risk Controls rows

| Row | What it does and what it reads |
| --- | --- |
| Enable Position Ceiling (off) | Tapers folds from half the ceiling and stops them at it. Scrums continue. Reads `position_ceiling_enabled`. `src/trading/scrumming_bot.py, in ScrummingBot.fold_size_taper` |
| Ceiling Multiple (1 to 10x, 5x) | Sets the ceiling as a multiple of the anchor. Reads `position_ceiling_multiple`. `src/trading/scrumming/sizing.py, in position_ceiling` |
| Enable Detonation (off) | Sells the value above the anchor on a new bullish turn, then resets the target, the fold queue and the lots. Reads `detonation_enabled`. `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_detonation` |
| Detonation TF (1d or 1w, 1d) | Picks the chart the hourly check reads. Reads `detonation_timeframe`. `src/trading/scrumming_bot.py, in ScrummingBot._check_detonation_trigger` |
| Min Confidence (0 to 1, 0.75) | Sets the bullish confidence bar. Confidence must also top what two indicators reach. Reads `detonation_confidence_min`. `src/trading/scrumming_bot.py, in ScrummingBot._check_detonation_trigger` |

### Strategy Gate Flags rows

Now: inside the BB Tolerance zone the two TA flags and the uptrend flag pass, and the vote sets only when the trade goes; the two higher-timeframe flags still hold a trade there (`src/trading/gate_chain.py, in GateChain.releases`).

| Row | What it does and what it reads |
| --- | --- |
| SCRUM requires bullish TA (on) | Asks for a bullish vote outside the BB Tolerance zone; inside it the vote sets when the scrum goes. Reads `scrum_require_ta_bullish`. `src/trading/gate_chain.py, in effective_gate_flags` |
| SCRUM holds in sustained uptrend (on) | Holds past 13 of 20 up candles, outside the BB Tolerance zone. Reads `scrum_hold_in_uptrend`. `src/trading/gate_chain.py, in TrendHoldGate` |
| SCRUM defers to higher-TF bullish (on) | Refuses a scrum while the phantom bias reads bullish, inside the BB Tolerance zone and out. Reads `scrum_defer_to_htf`. `src/trading/gate_chain.py, in HTFDeferGate` |
| FOLD requires bearish TA (on) | Asks for a bearish vote outside the BB Tolerance zone; inside it the vote sets when the fold goes. Reads `fold_require_ta_bearish`. `src/trading/gate_chain.py, in effective_gate_flags` |
| FOLD defers to higher-TF bearish (on) | Refuses a fold while the phantom bias reads bearish, inside the BB Tolerance zone and out. Reads `fold_defer_to_htf`. `src/trading/gate_chain.py, in HTFDeferGate` |

### Phantom Bots rows

| Row | What it does and what it reads |
| --- | --- |
| Enable Phantom Bots (on) | Starts one read-only observer when the bot initialises, and again on the first worked tick after a Stop or a Restart. Reads `enable_phantoms`. `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._start_phantom_set` |
| Timeframe boxes | Picks one timeframe above the bot's own. Timeframes the venue lacks grey out. Reads `phantom_timeframes`. `src/gui/bot_wizard.py, in PhantomConfigPage._timeframe_refusal` |
| Candles to lock (1 to 10, 2) | Stores a lock length. Nothing creates a lock, so nothing uses it. Reads `lock_candle_count`. `src/trading/phantom_balance.py, in TimeframeCoordinator` |

### Extractor rows

The Extractor Pool page sets the venue and the base currency, and the parameter page sets the rest.

| Row | What it does and what it reads |
| --- | --- |
| Exchange | The same venue list. Picking one fills the alternate pair list again. `src/gui/bot_wizard.py, in ExtractorPoolPage._on_exchange_changed` |
| Pool Base Currency | Five declared currencies, opening on the first. It sets what the pool grows and which pairs it may trade. `src/trading/extractor_bot.py, in ExtractorBot._pair_filter_matches` |
| Alternate pair list | A read-only view of pairs quoted in that base. The bot ranks its own. `src/gui/bot_wizard.py, in ExtractorPoolPage._refresh_alt_list` |
| Chunk size (USD) ($10 to $10,000,000, $100) | Base currency the bot may put to work, turned into base units on its first run. Reads `extractor_chunk_size_usd`. `src/trading/extractor_bot.py, in ExtractorBot.set_initial_chunk_rate` |
| Artillery size (USD) ($0.50 to $100,000, $5) | The dollar size of every round. A round larger than the free chunk does not fire. Reads `extractor_artillery_size_usd`. `src/trading/extractor_bot.py, in ExtractorBot._fire_artillery` |
| Watch list top-N (5 to 10, 8) | How many top-volume pairs it watches. A pair it holds stays listed on top of that. Reads `extractor_scan_top_n`. `src/trading/extractor_bot.py, in ExtractorBot._refresh_watch_list` |
| Watch list refresh (10 to 240 candles, 60) | Candles between rankings of the list. Reads `extractor_scan_refresh_candles`. `src/trading/extractor_bot.py, in ExtractorBot._refresh_interval_seconds` |
| Exit % (10 to 100%, 100%) | The share sold on a bullish exit. Below 100 the rest stays open. Reads `extractor_exit_pct`. `src/trading/extractor_bot.py, in ExtractorBot._execute_bullish_exit` |

### Whole-Unit Market and Contract Expiry rows

Each group shows only for a market that needs it.

| Row | What it does and what it reads |
| --- | --- |
| Whole-Unit Market group | Shows for a Scrumming market sized in whole units, or one whose session takes whole units out of hours. `src/gui/bot_wizard.py, in TradingParamsPage.set_market` |
| Open Position At (0 to 1,000 units, 0) | The opening size. 0 or 1 leaves the two-unit minimum. Reads `whole_unit_opening_units`. `src/trading/container/config.py, in whole_unit_opening_units` |
| Contract Expiry group | Shows for a Scrumming market with an expiry date. `src/gui/main_tabs/bot_wizard_surface.py, in market_expires` |
| Expiry Close (Finish the sell ladder) | Finishes the sell ladder or sells the whole position inside the lead time. Buys stop there either way. Reads `expiry_close_action`. `src/trading/bot_container.py, in BotContainer.guarded_place_order`. The age of the price never stops a market sale of the whole position. `src/trading/bot_container.py, in BotContainer.exit_watch` |
| Expiry Lead Mode (Share of the contract's life) | Picks a share of the contract's life or a number of days. Reads `expiry_lead_mode`. `src/trading/container/config.py, in expiry_lead_resolved_days` |
| Lead Fraction (0 to 1, 0.20) | The share of life left at bot start. 0 is off. Reads `expiry_lead_fraction`. `src/trading/container/config.py, in expiry_lead_resolved_days` |
| Lead Days (0 to 36,500, 11) | Days before expiry, read in days mode only. 0 is off. Reads `expiry_lead_days`. `src/trading/container/config.py, in expiry_lead_resolved_days` |
| Expiry Horizon (0 to 36,500 days, 365) | Treats a later contract as non-expiring. 0 turns the close off. Reads `expiry_horizon_days`. `src/trading/container/config.py, in expiry_close_decision` |

**The words "sells the whole position inside the lead time" in the Expiry Close row above are overtaken.** They are not edited and not removed.

Now: inside the lead time, the sale of the whole position leaves out the units in the open sales this bot sent, and those open sales stay at the venue. Where they leave no units, or fewer than the venue's minimum order, nothing is sold, and the EXPIRY CLOSE HELD line names the open sale with the highest price (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_expiry_close`).

### Presets

A Preset is a named set of bot settings. It holds one value for every bot setting except the venue, the Base Currency, the target asset, Target Balance, Max Entry Price and Min Entry Price. It also names the market sector its bots trade in.

Now: the store keeps each saved Preset by name in one file in the home folder, and a save under a name it already holds replaces that Preset (`src/trading/bot_presets.py, in PresetStore.save`). A value outside the span or list that a running bot's Settings tab offers, or a value of another kind, is refused, and the file is not written. A read of a name the file does not hold answers that no such Preset is saved. A file that is not a Preset file is never written over.

Now: a Preset saved while it held a retired setting, such as BB Bullseye Check, reads without that setting, as a saved bot does (`src/trading/bot_presets.py, in preset_from_entry`).

Now: Ekthelius's Prototyping Baseline is never saved. Each read counts the settings of the bots the app has loaded, and each setting takes the value most of them hold (`src/trading/bot_presets.py, in baseline_preset`). On a tie, the app's own default wins when it is one of the tied values, and otherwise the value of the bot loaded first wins. A setting no bot holds a value for takes the app's own default. A change made on a running bot's Settings tab shows at the next read.

Now: the fleet menu lists Ekthelius's Prototyping Baseline first and then each saved Preset by name, and Create reads the one it shows (`src/gui/fleet_creation.py, in FleetCreationMixin._fleet_menu`). See [The fleet menu](#the-fleet-menu).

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

The Detail button opens the bot settings window. A Scrumming bot's window carries Status, Settings, Fold Tranches, Stack Tranches, Bot Swarm, Market Inspector and Phantom Bots. An Extractor's carries Status, Settings and Positions Held (`src/gui/bot_live_settings.py, in BotLiveSettingsDialog._setup_ui`).

### The window's own buttons

| Button | What it does |
| --- | --- |
| Apply Changes | Writes every pending edit at once, with no restart. `src/gui/bot_live_settings.py, in BotLiveSettingsDialog._apply_changes` |
| Close | Closes the window and drops unapplied edits. `src/gui/bot_live_settings.py, in BotLiveSettingsDialog._setup_ui` |
| Prev, Next | Closes this window and opens the neighbouring bot at the same tab position, dropping unapplied edits. The walk covers every bot the manager holds and wraps at both ends. Both buttons hide below two bots. Ctrl+Left and Ctrl+Right do the same. `src/gui/bot_live_settings.py, in BotLiveSettingsDialog._navigate_to_sibling` |
| Pending line | Names the fields waiting for Apply, then counts what Apply changed. `src/gui/bot_live_settings.py, in BotLiveSettingsDialog._mark_changed` |
| Hold line | Shows under the header while a hard breaker holds the bot, while its first buy waits, or after a Fire press, and names each. `src/gui/main_tabs/bot_live_settings_surface.py, in hold_lines` |

### Rows only a running bot shows

These sit on the Settings tab beside the wizard's rows.

| Row | What it does and what it reads |
| --- | --- |
| Live target | The traded target, the anchor and accrued growth, as the tab opened. `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._create_settings_tab` |
| Standing surplus | Fold surplus parked past the cycle cap, which later folds drain. `src/trading/scrumming_bot.py, in ScrummingBot._apply_fold_target_growth` |
| Cycle growth budget | This cycle's cap and what it has consumed. `src/trading/scrumming_bot.py, in ScrummingBot.cycle_growth_cap_usd` |
| Over-cap tranches | Shows when a tranche exceeds one cycle's budget. `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._create_settings_tab` |
| Target A15, Target A14 | The target in that asset and its 24-hour gap against the dollar pair, each 5 seconds. `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._refresh_target_denom_rows` |
| Profit Folding Active (on) | Lets fold surplus grow the target. Reads `profit_folding_active`. `src/trading/scrumming_bot.py, in ScrummingBot._apply_fold_target_growth` |
| Tranche Despawn Timer (0 to 365 days, Off) | Removes fold and stack tranches this old on each tick. It places no order, and a tranche with a resting order stays. A hard hold removes nothing, and time under a hold does not count toward the age. Reads `tranche_despawn_days`. `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._despawn_aged_tranches` |
| Reset All Breakers | Clears both breakers at once, and it is the only press that ends a hard hold. A bot the hard breaker paused runs again, a bot paused by hand stays paused, and a bot with no tick loop waits for Start. Hold SHIFT to clear every bot in the fleet, after Yes or No. `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._on_cb_reset_all` |
| Self-Destruct | After you type SELF-DESTRUCT, it sells the asset's whole venue balance at market, clears the fold queue and pauses the bot. The pause lands once the sale has gone to the venue, whether it filled, rests or lost its reply, and it holds until you press Start. Reopening the app starts the bot with the fleet. A later piece books after Start and never pauses the bot again. A sale that lost its reply books at the first worked tick after Start, once the venue shows those units gone. A sale the venue refuses flat leaves the bot as it was, and the log says so. Shadow Tranches join the sale only once an order comes back. `src/trading/scrumming_bot.py, in ScrummingBot.self_destruct`. While the hard breaker holds, the press shows a box that names the hold, changes nothing and says to press it again after the reset. `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._on_self_destruct_clicked`. The age of the price never stops the sale. `src/trading/bot_container.py, in BotContainer.exit_watch` |
| Hunger (off) | Eases the vote floor after idle candles past the opposing distance. It never lets two indicators trade. Reads `hunger_enabled`. `src/trading/scrumming_bot.py, in ScrummingBot._count_hunger_candle` |
| Hunger Pace (a dash means none) | Sets the idle candles to full hunger. A dash does nothing. Reads `hunger_pace_candles`. `src/trading/container/config.py, in BotConfig.hunger_gain_per_candle` |
| Accumulation Shadow (off) | In a bearish regime, each fold's extra units go to a Shadow Tranche, held until a bullish regime. Reads `shadow_enabled`. `src/trading/scrumming/shadow.py, in ShadowTrancheMixin._mark_shadow_rows` |

**The words "it sells the asset's whole venue balance at market" in the Self-Destruct row above are overtaken.** They are not edited and not removed.

Now: Self-Destruct sells at market the asset's whole venue balance less the units in the open sales this bot sent, and those open sales stay at the venue. Where they hold every unit, it sells nothing, and its refusal names the open sale with the highest price (`src/trading/scrumming_bot.py, in ScrummingBot.self_destruct`).

### The window's other tabs

| Tab | What it holds |
| --- | --- |
| Status | Read-only at open: realised profit and loss, trades, open orders, price, uptime and last error. `src/gui/live_settings/status_tab.py, in StatusTabMixin._create_status_tab` |
| Fold Tranches | The queued buy-backs and their counters. Fire buys one tranche with its own sale dollars, skipping the vote and Target Delta gates. While the hard breaker holds it refuses and leaves the tranche as it is, so press it again after the reset. On a paused bot it still buys, and its Stack rungs do not open. Each Clear button asks first and places no order. `src/trading/scrumming_bot.py, in ScrummingBot.manual_fire_tranche`. On a price past its age limit Fire refuses and leaves the tranche as it is, so press it again once a fresh price is in. `src/trading/scrumming_bot.py, in ScrummingBot._refuse_tranche_fire` |
| Fold Tranches: Projected Accumulation | The tokens a tranche's buy-back gains at the Minimum Opposing Trade Distance after the buy fee, held to Max Growth Per Cycle. It stands where Original cost stood. A row with no figure shows a dash, and its mouse-over says why. `src/gui/main_tabs/fold_tranches_tab_surface.py, in fold_projected_accumulation` |
| Fold Tranches: Surplus, Re-zero $, Cap room | Surplus is what the tranche keeps after it re-zeroes its units at Re-zero $, buy fee included. Re-zero $ is the tranche's buy-back price at the distance the bot re-zeros at, which is the plain Minimum Opposing Trade Distance. A tranche whose dollars cannot buy its units back there shows the lower price where they can. Cap room is the room Max Growth Per Cycle leaves this cycle. Projected Accumulation is the smaller of Surplus and Cap room, divided by Re-zero $ times one plus the buy fee. Each figure works from the value the row shows, so the sum checks by hand. `src/gui/main_tabs/fold_tranches_tab_surface.py, in held_projection` |
| Fold Tranches: Wire Credits column | The credits loaded into that tranche. `src/gui/main_tabs/fold_tranches_tab_surface.py, in wire_cell` |
| Fold Tranches: Wire Credits field | The Fold-Tranche Cycle Health box shows the credits parked in the bot's Wire Credit bucket over the credits loaded into its open Fold Tranches. The parked figure is the Pending wire credits figure on the Bot Swarm tab, and the loaded figure is the sum of the Wire Credits column. `src/gui/main_tabs/fold_tranches_tab_surface.py, in wire_credit_split` |
| Fold Tranches: Order, Filter | Order sets the row order, and Filter hides rows that do not match. `src/gui/live_settings/fold_chrome.py, in build_fold_row_controls` |
| Fold Tranches: Arbiter button | Flips one label on an Extractor tranche and moves no money. `src/gui/live_settings/fold_tranches_tab.py, in FoldTranchesTabMixin._on_arbiter_toggle_clicked` |
| Stack Tranches | The rising sell levels and their counters. Clear keeps a tranche that holds a resting order, and Clear Lifetime Counters asks first. `src/trading/scrumming_bot.py, in ScrummingBot.clear_stack_tranches` |
| Stack Tranches: Projected Accumulation | The tokens a level's sale gains when its dollars buy back at its price less the Minimum Opposing Trade Distance, after both fees, held to Max Growth Per Cycle. It follows Age. A cancelled level and a Shadow Tranche show a dash, and the mouse-over says why. `src/gui/main_tabs/stack_tranches_tab_surface.py, in stack_projected_accumulation` |
| Stack Tranches: Surplus, Re-zero $, Cap room, Wire Credits | Each Stack Tranche line shows these four fields beside Projected Accumulation, worked out the same way as on a Fold Tranche row. Re-zero $ is the Stack Tranche's sale price less the distance the bot re-zeros at. `src/gui/main_tabs/stack_tranches_tab_surface.py, in stack_row_cells` |
| Stack Tranches: Shadow Tranches | A summary row and one detail row for each Shadow Tranche the bot holds. `src/gui/main_tabs/stack_tranches_tab_surface.py, in compose_shadow_rows` |
| Fold Tranches, Stack Tranches: layout | Every field of a tranche row sits centred in a column as wide as its widest text. On both builds the window opens wide enough to show a whole tranche row, up to the width of the screen. `src/gui/main_tabs/bot_live_settings_surface.py, in page_open_width_px` |
| Bot Swarm | Read-only: wires, lifetime totals, pending credits and recent transfers. Wires change on the main Swarm tab. `src/gui/live_settings/bot_swarm_tab.py, in BotSwarmTabMixin._create_bot_swarm_tab` |
| Market Inspector | Read-only: this bot's card from the Inspector's last scan. `src/gui/main_tabs/market_inspector_tab_surface.py, in per_bot_view` |
| Phantom Bots | Three controls that wait for Apply, and the phantoms' state. A running phantom keeps its timeframe until restart. `src/trading/scrumming_bot.py, in ScrummingBot.update_phantom_config` |

Now: Fire on the Fold Tranches tab buys the tranche's own sale dollars, and its confirmation shows that figure as Buy (`src/trading/scrumming_bot.py, in ScrummingBot.manual_fire_tranche`). The tab's total reads Fold queue USD, the dollars of every open Fold Tranche with the wire credits fed in, and Clear Wire Credits says the credit is no longer fed into a Fold Tranche.

Now: New Trading Rule 1 refuses that Fire while the forming candle is green. The Manual Fire refused box names the rule and says to press again when the candle's colour allows the trade (`src/trading/scrumming_bot.py, in ScrummingBot.manual_fire_tranche`).

Now: on both builds the Status tab draws Active Buys and Active Sells from the bot's open-order counts each time it is drawn. Qt draws it when the window opens, and the browser build when the page loads and after each press (`src/gui/react_bot_live_settings.py, in tab_payload`).

Now: the Status tab's trade row reads Total Trades / Fills on both builds, over the bot's trades and, after a slash, its fills where an order filled in pieces. It takes those words from the name the header and the bot list read (`src/gui/main_tabs/live_status_tab_surface.py, in TOTAL_TRADES_ROW_LABEL`).

Now: each wire row on the Bot Swarm tab ends in a Carries money cell. Yes shows the dollars the wire takes from the Profit of a sale the size of the scrumming interval, and the dollars it carries now until they reach a whole cent; No names why it carries nothing: its target trades another wallet, no bot with that id is in the fleet, or such a sale leaves no Profit (`src/gui/main_tabs/bot_swarm_tab_surface.py, in carry_text`).

`src/gui/main_tabs/bot_swarm_tab_surface.py` — `carry_text`

```python
if carry.idle_reason is None:
    return CARRIES_FORMAT.format(
        share=carry.share_usd, profit=carry.profit_usd, carried=carry.carried_usd
    )
return IDLE_FORMAT.format(reason=carry.idle_reason)
```

### A running Extractor

The Extractor's Settings tab draws the Scrumming rows except Opposing Trade Interval, BB Tolerance, Landing Strip Candles, TA Timeframe, Target Balance, Hunger and Hunger Pace, and Apply accepts them (`src/gui/live_settings/settings_tab.py, in SettingsTabMixin._create_settings_tab`). The engine reads only the five Extractor rows and Trading Fee % (`src/trading/extractor_bot.py, in ExtractorBot.tick`).

A started Extractor ranks its watch list and places no order, because its signal reader keeps the stand-in exchange the bot was built with (`src/trading/extractor_bot.py, in ExtractorBot.__init__`).

| Control | What it does and what it reads |
| --- | --- |
| Pool color | Green with nothing open, yellow with positions open, red with one or more in drawdown. `src/trading/extractor_bot.py, in ExtractorBot.pool_color` |
| Chunk size, Chunk free | The chunk in base units and dollars, and the base units not in a position. `src/gui/live_settings/positions_held_tab.py, in PositionsHeldTabMixin._create_positions_held_tab` |
| Lifetime extracted | The running base-unit gain from sales. `src/trading/extractor_bot.py, in ExtractorBot._book_exit` |
| Position rows | Pair, state, units held and dollar size at entry. Current and its change are priced at the average buy price, so neither follows the market. `src/trading/extractor_bot.py, in ExtractorBot.positions_for_gui` |
| Fire, per position | After Yes, it sells the whole position at market and skips the profit check. `src/gui/live_settings/positions_held_tab.py, in PositionsHeldTabMixin._on_fire_position`. A price past its age limit when the sale starts sells nothing, and the log says to press it again. `src/trading/extractor_bot.py, in ExtractorBot.manual_fire_position` |
| Reset All Breakers, Self-Destruct | An Extractor has neither. Self-Destruct shows a refusal, and Reset reads Reset failed. `src/gui/live_settings/settings_tab.py, in SettingsTabMixin._on_self_destruct_clicked` |

### Two mechanisms with no control on this tab

The Fair Value Gap reading has no control, and nothing builds it (`src/trading/indicators/fvg.py, in FVGIndicator`). Boost Fold has no control either, and the crypto engine sets its fields to zero and reads none of them (`src/trading/scrumming_bot.py, in ScrummingBot.__init__`).
