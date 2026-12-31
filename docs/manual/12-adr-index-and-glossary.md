# Decision Records and Glossary

This reference page lists where the project records its decisions. It also explains the words this manual uses, and names the code behind each word.

## Where the project records its decisions

The repository holds the project's decisions in five places. Each place answers a different question.

| Place | What it holds | Code |
| --- | --- | --- |
| The repository rules | Each folder has one role. No committed file names a path on one person's own machine. | `CLAUDE.md` |
| Three written standards | How code comments, documentation and tests are written | `.claude/rules/code-comments.md`; `.claude/rules/documentation.md`; `.claude/rules/tests.md` |
| The skills | How each kind of work is done, one skill to a subject | `dev_harness/skills/` |
| The changelog and the commit history | What changed in each release | `CHANGELOG.md` |
| The audits | One piece of research or one measurement each, named by its date and its subject | `docs/audits/` |

[The updates and versioning page](../reference/09-updates-and-versioning.md) describes what the changelog holds.

The tests folder holds one file and no tests, so no test holds a decision. That one file keeps every test away from the program's own data folders, and it stops the run if one of them changes.

Code: `tests/conftest.py, in _live_roots`; `tests/conftest.py, in _snapshot`

## Glossary

Each entry below explains one word this manual uses. The Code line under an entry names the module and symbol behind it. The technical-analysis words, with the twelve published formulas behind them, are on [the Indicator Voting Panel page](07-indicators.md). This page does not repeat them.

### The accumulation cycle

**Target Balance.** The set point, in dollars, at which a bot holds one asset. The value of the position swings around it as the price moves. A Scrum sells what the position holds above it. A Fold buys what the position lacks below it.

Code: `src/trading/container/config.py, in BotConfig.target_balance`; `src/trading/target_bands.py, in target_territory`

**Target Delta.** How far the value of the position sits from the Target Balance, in dollars. Above the Target Balance, it is what a Scrum can sell. Below it, it is what a Fold can buy.

Code: `src/trading/target_bands.py, in target_delta`

**Scrum.** A sale of the part of a position worth more than its Target Balance. A Scrum is also called a Harvest. The Scrumming Bot decides each Scrum and places it.

Code: `src/trading/scrumming_bot.py, in ScrummingBot`; `src/trading/gate_chain.py, in build_scrumming_scrum_chain`

**Fold.** A buy on a dip. A Fold waits until the value of the position falls below the Target Balance by more than the Opposing Trade Interval. Once the Fold's gate chain lets it through, it buys the whole Target Delta. Only the Position Ceiling and the hedge budget can make it smaller, and a queued Fold Tranche never changes its size. While Profit Folding Active is ticked, a Fold can also grow the Target Balance from its Surplus.

Code: `src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_fold_target_delta`; `src/trading/scrumming_bot.py, in ScrummingBot._apply_fold_target_growth`

**Opposing Trade Interval.** The least distance the value of the position must move from the Target Balance before a Scrum or a Fold. It is a percent of the Target Balance, and the default is 1 percent. The interval is also the base of the Minimum Opposing Trade Distance.

Code: `src/trading/container/config.py, in BotConfig.scrumming_interval_pct`; `src/trading/scrumming/sizing.py, in trade_trigger_usd`

**Minimum Opposing Trade Distance.** How far the price must travel from the last Scrum or Fold before the bot makes the opposite trade. It is the Opposing Trade Interval plus the trading fee, or two fees where the interval is smaller than one fee. It is never more than 50 percent. The distance keeps the bot from selling low and buying higher.

Code: `src/trading/otd_math.py, in minimum_opposing_trade_distance_pct`; `src/trading/gate_chain.py, in HysteresisGate`

**Scrum/Fold cycle.** A bot's repeating pattern of trades: Fold, Scrum, Fold, or Scrum, Fold, Scrum. The cycle follows the price as it swings, and it never tries to guess where the price goes next. A completed cycle ends holding more of the asset than it started with.

Code: `src/trading/market_cycles.py, in POINTS_PER_CYCLE`

The header's cycle counts read the market, not the bot's trades. Each run of candles of the bot's TA Timeframe that touch one Bollinger Band makes one point. Three points make one cycle, and the third point begins the next cycle.

Code: `src/trading/market_cycles.py, in zigzag_points`; `src/trading/market_cycles.py, in cycle_ends`; `src/trading/market_cycles.py, in cycle_figures`

**Initial-Purchase-Price Floor on Folds.** A Fold after a Scrum buys below that Scrum's sale price. A Fold pays a Fold Tranche only once the price sits at least the Minimum Opposing Trade Distance below the sale that queued it. A Fold Tranche whose own dollars cannot buy back its units there waits for a lower price where they can. The Fold Tranches table shows that price as Min rebuy $. Entry 13 of [the novel concepts page](05-novel-concepts.md) holds the rule.

Code: `src/trading/scrumming/sizing.py, in tranche_rebuy_price`

**Surplus.** What the dollars of the Fold Tranches a Fold pays hold past the cost of that Fold, fee included. Only the share from Fold Tranches whose Min rebuy $ sits below the position's average entry price at the venue grows the Target Balance. The Max Target Growth % setting caps that growth for each cycle.

Code: `src/trading/scrumming/sizing.py, in tranche_surplus_usd`; `src/trading/scrumming/sizing.py, in surplus_share_below_vwap`

### The tranches and their queue

**Fold Tranche.** A soft boundary that a Scrum (Sell) spawns for the Fold (Buy) that follows it. It marks the price level where that Fold can happen, and the amount of the position expected to change hands there. A tranche holds no money and decides no trade. The queue keeps a bot's Fold Tranches in order, highest sale price first.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin`; `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._fold_discharge_order`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._buy_exceeds_free_cash`

**Stack Tranche.** A soft boundary that a Fold (Buy) spawns for the Scrum (Sell) that follows it. On a bot with Stack Mode ticked, each filled buy opens Stack Tranches above its fill price. Each one is sized to the units above the Target Balance at its own price.

Code: `src/trading/scrumming_bot.py, in ScrummingBot._spawn_stack_from_fold`; `src/trading/scrumming/sizing.py, in sales_within_target`

**Shadow Tranche.** Part of an Accumulation Shadow, which stays off until the bot's Accumulation Shadow box is ticked. In a bearish regime, a sale marks its Fold Tranches for a Shadow. A Fold that pays a marked Fold Tranche moves its extra units onto a Shadow Tranche. In a bullish regime, each Shadow Tranche at or over its floor detonates, which sells it all at once. The Stack Tranches tab lists each one with SHADOW in its Mode column.

Code: `src/trading/scrumming/shadow.py, in ShadowTrancheMixin._mark_shadow_rows`; `src/trading/scrumming/shadow.py, in ShadowTrancheMixin._tick_shadow`; `src/gui/main_tabs/stack_tranches_tab_surface.py, in compose_shadow_rows`

**Extractor Tranche.** The position an Extractor Bot opens on an Alternate Currency pair. It lasts until that position is sold. On exit, the base currency goes back to the parent Scrumming Bot, which raises its Target Balance by the amount that arrived.

Code: `src/trading/extractor_bot.py, in ExtractorBot.tranche_id_for_position`; `src/trading/scrumming_bot.py, in ScrummingBot.apply_extractor_tranche_return`

**Merge.** One sale can sell units from more than one earlier buy. The bot still opens one Fold Tranche for that sale, and no dollar is lost. In a strong trend, the sale keeps one Fold Tranche for each earlier buy. A strong trend is more than 13 of the last 20 candles closing up.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._bound_new_fold_tranches`

**Combine.** After each sale, the bot looks for queued Fold Tranches within a tenth of a percent of each other in sale price. It combines each such pair into one. The one that remains keeps the lower sale price and adds up the dollars and the units. A Fold Tranche marked for a Shadow never combines.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._combine_fold_tranches_within_distance`; `src/trading/scrumming/sizing.py, in merge_fold_tranches_within_distance`

**Despawn.** Once a Fold Tranche is older than the bot's Tranche Despawn Timer, in days, the bot removes it from the queue. It counts as discarded, not closed, because a closed Fold Tranche is one a Fold paid. The timer is off at 0, its default. A Fold Tranche marked for a Shadow stays at any age.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._despawn_aged_tranches`; `src/trading/container/config.py, in BotConfig.tranche_despawn_days`

**Clear.** The Clear Fold Tranches button removes every queued Fold Tranche except one marked for a Shadow. It buys and sells nothing. The holdings, the Target Balance and the pooled Wire Credits stay as they are.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin.clear_fold_tranches`; `src/gui/main_tabs/fold_tranches_tab_surface.py, in CLEAR_FOLD_IDLE_TEXT`

A Fold Tranche leaves the queue in each case the table lists.

Code: `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin`

| When a Fold Tranche leaves the queue | Code |
| --- | --- |
| A Fold pays all of it. | `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._settle_fold_plan` |
| A press of its Fire button fills it in full. A part fill pays part of it, and it stays. | `src/trading/scrumming_bot.py, in ScrummingBot._book_manual_tranche_fill` |
| It holds no sale price. | `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._drop_malformed_fold_tranches` |
| The sale that queued it sold no units and took no dollars. | `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._drop_empty_fresh_tranches` |
| Its sale dollars are spent, and only Wire Credits remain on it. The Wire Credits go back to the bot's pool. | `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin.close_spent_tranches` |
| When the bot loads, it holds an amount that no sale produced. | `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin.retire_unaligned_tranches` |
| When the bot loads, its Fold Tranches mark more units than the bot holds. The oldest go first. | `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin.retire_tranches_above_held` |
| The Fold Tranches of the running bots add up to more dollars than the cash the venue reports free. The oldest go first. A bot with a buy order open on the venue keeps its own. | `src/trading/container/aggregation.py, in FleetAggregationMixin.fit_fold_budget`; `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin.retire_tranches_over_spendable` |
| It ages past the Tranche Despawn Timer. | `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._despawn_aged_tranches` |
| The operator presses Clear Fold Tranches. | `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin.clear_fold_tranches` |
| A Self-Destruct sale settles. | `src/trading/scrumming_bot.py, in ScrummingBot._book_self_destruct` |

[The Bot Swarm page](08-tabs/bot-swarm.md#merge-combine-despawn-and-clear) describes Merge, Combine, Despawn and Clear in full.

### Bots and what they hold

**Scrumming Bot.** The bot that runs the Harvest-Fold method. Each Scrumming Bot trades one market. It sells above its Target Balance and buys back below it.

Code: `src/trading/scrumming_bot.py, in ScrummingBot`; `src/trading/container/config.py, in BotConfig`

**Extractor Bot.** A bot that grows a pool of one base currency. It takes a fixed dollar chunk of the base currency and buys an Alternate Currency on a dip. It sells back on a rally, for more of the base currency than it spent. It watches many pairs at once.

Code: `src/trading/extractor_bot.py, in ExtractorBot`; `src/trading/extractor_bot.py, in ExtractorBot._fire_artillery`

**Smart Wire.** A link that sends part of one bot's Profit to another bot that trades from the same wallet. Each wire carries its own percent. What a wire delivers arrives as Wire Credits on the receiving bot. One manager holds the wires and one ledger for each bot, and books each transfer on both bots' ledgers.

Code: `src/trading/smart_wire.py, in SmartWireManager`; `src/trading/smart_wire.py, in SmartWireManager.book_transfer`

**Wire Credit.** Profit that arrives at a bot along a Smart Wire. It lands on the bot's Fold Tranches whose Min rebuy $ sits below the position's average entry price at the venue. When none can take it, it waits in the bot's pool. Only a Fold spends a Wire Credit.

Code: `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._spread_wire_usd_over_fold_queue`; `src/trading/scrumming/wire_routing.py, in WireRoutingMixin._park_wire_credits`

**Profit.** What a sale's money holds past the dollars that would buy the same units back at the re-zero price, buy fee included. The re-zero price is the sale price less the Minimum Opposing Trade Distance. Each Smart Wire takes its percent of the Profit, booked in whole cents. A share under one cent waits on the wire. Profit is a different figure from a Fold Tranche's Surplus.

Code: `src/trading/scrumming/sizing.py, in sale_profit_usd`; `src/trading/smart_wire.py, in wire_booking`

**Phantom Bot.** A watcher that reads the market for one Scrumming Bot on a longer timeframe, such as 15 minutes for a 5-minute bot. It works out its own votes and keeps the result. It places no order and holds no position. A bullish reading on the longer timeframe holds the bot's Scrum, and a bearish one holds its Fold. One manager keeps each bot's set of Phantom Bots.

Code: `src/trading/phantom_balance.py, in PhantomBot`; `src/trading/phantom_balance.py, in PhantomBalanceManager`; `src/trading/gate_chain.py, in HTFDeferGate`

**Capital claim.** The units of one asset that one bot claims as its own. A bot claims the units its Target Balance buys at the current price, plus a tenth. Where two or more bots trade one asset, each one may use only the holdings the other bots do not claim.

Code: `src/trading/capital_reservation.py, in CapitalReservationRegistry.effective_available`; `src/trading/scrumming/capital_reservation_mixin.py, in CapitalReservationMixin._compute_reservation_qty`

**Fleet.** All the bots the program runs, with their Smart Wires, ledgers, Fold Tranches and Stack Tranches. At start, it all loads from one saved file, the fleet file. A restored bot places no order until the operator starts it.

Code: `src/core/state_manager.py, in StateManager`; `src/trading/container/restore.py, in StateRestoreMixin.restore_bots_from_state`

### Deciding a trade

**Voter.** One indicator's vote: bullish, bearish or neutral, with a confidence. [The Indicator Voting Panel](07-indicators.md) runs twelve voters for each bot. It weighs each vote by the indicator's weight and its confidence, and turns the votes into one consensus.

Code: `src/trading/ta_engine.py, in VotingEngine`; `src/trading/indicators/types.py, in SignalDirection`

**Gate chain.** The checks a trade must clear before the bot sends it. The Scrum side and the Fold side each have their own chain. Each time the bot runs its checks, it reads the market once, and every check reads that reading. Each check either lets the trade through or holds it. While price sits close to the band on the trade's side, within the bot's BB Tolerance, some holds lift. A touch of that band lifts a few more. A trade goes out only when no hold is left. [The Indicator Voting Panel page](07-indicators.md) lists both chains.

Code: `src/trading/gate_chain.py, in GateChain`; `src/trading/gate_chain.py, in GateContext`; `src/trading/gate_chain.py, in GateChain.releases`

**Heikin-Ashi candle.** A smoothed candle. Its close is the average of the open, high, low and close of the plain candle. Its open is halfway between the open and the close of the Heikin-Ashi candle before it. The bot's Landing Strip reading and the Market Inspector's both read these candles.

Code: `src/trading/indicators/heikin_ashi.py, in compute_heikin_ashi`; `src/trading/indicators/bb_proximity.py, in detect_bb_proximity`; `src/trading/indicators/landing_strip.py, in detect_landing_strip_v2`

**Landing Strip.** A run of small Heikin-Ashi candle bodies close to a Bollinger Band, a sign that the price may turn there. The bot marks one when price sits within BB Tolerance of one band. The last bodies must also stay small for at least the Landing Strip Candles count. The bot log then writes a LANDING STRIP line. The Market Inspector reads Landing Strips with a detector of its own.

Code: `src/trading/indicators/bb_proximity.py, in bb_tolerance_reading`; `src/trading/indicators/landing_strip.py, in detect_landing_strip_v2`

**Trade grade.** A letter for each completed trade: A+, A, B, C, D or F. The letter comes from the average of up to four scores: Execution, Timing, Strategic and Outcome. A score with no data is left out of the average. The market regime at the time is written beside the grade, and it has no score. [The History page](08-tabs/history.md#trade-grading) and [the trade record page](10-live-trade-history.md) describe the grades.

Code: `src/trading/trade_grader.py, in grade_trade`; `src/trading/trade_grader.py, in _letter_from_numeric`

### Getting a strategy to real money

**Promotion pipeline.** The order a strategy takes before it trades real money: Market Inspector, then Simulator, then Paper Trader, then Live. The Market Inspector can send a candidate to the Simulator, to the Paper Trader, or to Live through Adopt. Neither the Simulator nor the Paper Trader hands its result on to the next step. [The Promotion Pipeline page](08-tabs/promotion-pipeline.md) describes each step.

Code: `src/gui/main_tabs/market_inspector_surface.py, in push_to_sim_actions`; `src/gui/paper/paper_trading_tab.py, in PaperTradingTab.push_to_paper`; `src/gui/main_window.py, in MainWindow._adopt_topology_proposal`

**Validation baseline.** What a Simulator Validation run checks. The Simulator's copy of each bot runs over its tablet with the bot's recorded fills laid over its run. At each candle where a recorded trade occurred, the run asks whether the copy's own order is on the recorded side. Profit plays no part. [The Simulator page](08-tabs/simulator.md#the-validation-baseline) describes the check.

Code: `src/simulator/validation.py, in answer_candles`

**Stone Tablet.** One market's candle history, stored on this computer. The Simulator reads Stone Tablets and walks their candles through the live gate chains. The header's cycle counts read them too.

Code: `src/simulator/tablet_source.py, in TabletSource`; `src/simulator/back_test.py, in walk`; `src/trading/market_cycles.py, in CycleReader`

**Paper Trader.** The step between the Simulator and Live. Paper bots trade on live prices against a fake budget, and they send no order to any exchange. The tab bar names it Paper. [The Paper Trader page](08-tabs/paper-trader.md) describes it.

Code: `src/gui/paper/paper_trading_tab.py, in PaperTradingTab`; `src/paper/paper_exchange.py, in PaperExchange`

**Proof of Accumulation.** A trading tournament between bots, still in design. No code runs it. The tab bar draws a PoA tab, and the tab does not open. [The Proof of Accumulation page](08-tabs/proof-of-accumulation.md) describes the design.

Code: `src/gui/main_tabs/main_window_surface.py, in INACTIVE_TABS`

### The development harness

**Archetype.** A review program in the development harness. Each archetype reads one kind of file, such as code, a screen or a manual page, with established tools. It gives one verdict on each file it reads.

Code: `dev_harness/harness/report.py, in ArchetypeReport.passed`

**Handoff.** The file that carries the work from one working session to the next. It sits in the top folder of the repository, and the newest one has the highest number. A check tool finds it. The tool reports the commits made since the handoff was written, and each file or commit it names that is gone.

Code: `tools/hop_check.py, in newest_hop`; `tools/hop_check.py, in main`

**Rule id.** A rule's short name: R and a number, such as R1. A registry file lists them, in the folder that holds code no part of the program reaches. No file imports that registry, so the ids control nothing.

Code: `unreached/core/rule_registry.py, in RULE_META`

[The handoff and rules reference page](../reference/11-hop-protocol-and-rules-registry.md) describes all three.

### The title page

**Solve et coagula.** Dissolve and reform. The words give the sense of the Latin line on [the title page](01-title.md), *Turbator aequilibrii dissolvendus reformandusque*. That line means: the disturber of the balance is to be dissolved and reformed. The launch screen shows the Latin line, then fades to its English translation.

Code: `src/gui/main_tabs/splash_screen_surface.py, in LATIN_PHRASE`; `src/gui/main_tabs/splash_screen_surface.py, in ENGLISH_PHRASE`

## The operator's own words

These words name a posture rather than a component. They appear in the manual because
the operator uses them, and no module implements any of them.

- **Accumulation trading** — the product category he places Acervator in:
  harvesting volatility to end holding more of the asset, rather than predicting
  a direction.
- **Conceptual hopscotch** — his name for a session hopping across a context
  boundary, which the handoff file exists to carry.
- **Ekthelius the Accumulator** — his handle.
