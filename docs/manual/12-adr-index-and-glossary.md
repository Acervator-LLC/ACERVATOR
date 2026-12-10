# Decision Records and Glossary

Reference. Where this repository records a decision, and the words the manual
uses, each anchored to the module that implements it.

## Where a decision is recorded

Two places hold the decisions this repository has made. Each answers a
different question.

- `.claude/rules/` — three binding standards, on code comments, on documentation
  and on tests. `CLAUDE.md` at the root holds the repository rules above them:
  one role per folder, and no machine-specific path anywhere committed.
- `CHANGELOG.md` and the commit history. See
  [09-updates-and-versioning.md](../reference/09-updates-and-versioning.md) for what the
  changelog holds.

No other place holds a decision. The repository has no engineering-notes
directory and no ledger file, and `tests/` holds only its conftest, so no
decision is held as an executable guard.

Beside those, `docs/audits/` holds one directory per audit and one audit page.
An audit records one measurement, and the issue it answers cites it by name.

## Glossary

Every term below names something in the code, and carries the module or symbol
that implements it. The technical-analysis vocabulary is in
[07-indicators.md](07-indicators.md) with the twelve published formulae, and is
not repeated here.

### The accumulation cycle

- **Target** — the dollar value a bot aims to hold in an asset. The scrum sells
  above it and the fold buys beneath it
  (`src/trading/container/config.py, in BotConfig.target_balance`).
- **Scrum** — a sell of the excess above the target. The Scrumming Bot decides
  and places it (`src/trading/scrumming_bot.py, in ScrummingBot`).
- **Fold** — the buy on the dip that follows a scrum. A fold from the tick buys
  the whole Target Delta past the trade trigger
  (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_fold_target_delta`),
  and the bot grows its target from the surplus while Profit Folding Active is
  on (`src/trading/scrumming_bot.py, in ScrummingBot._apply_fold_target_growth`).
- **Interval** — the smallest price move between two fires, in percent, default
  1.0 (`src/trading/container/config.py, in BotConfig.scrumming_interval_pct`).
- **Scrum/Fold cycle** — three points of a bot's zig-zag of orders, Fold, Scrum,
  Fold or Scrum, Fold, Scrum, run against volatility rather than against a
  price forecast. A completed cycle ends holding more of the asset than it
  started with. The header's CYCLES count the market's cycles instead, three
  points of a zig-zag of Bollinger Band touches
  (`src/trading/market_cycles.py, in cycle_figures`).
- **Price floor** — a Fold after a Scrum buys below that Scrum's sell. A fold
  pays a Fold Tranche only at or under the price of the sale that queued it,
  less the bot's distance
  (`src/trading/scrumming/sizing.py, in tranche_rebuy_price`). Section 13 of
  [05-novel-concepts.md](05-novel-concepts.md) holds the rule.
- **Fold Tranche** — a soft boundary a Scrum (Sell) spawns around the Fold (Buy)
  that follows it: the price level where that Fold can happen, and the amount
  of the position expected to be transacted once price meets it. Section 11 of
  [05-novel-concepts.md](05-novel-concepts.md) holds the concept, and
  `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin` keeps
  the queue.
- **Merge** — a sale's dollars join a part-spent Fold Tranche, and one sale's
  many lots join into one Fold Tranche, with no dollar lost
  (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._top_up_remnant_fold_tranches`,
  `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._bound_new_fold_tranches`).
- **Combine** — two queued Fold Tranches within a tenth of a percent in price
  become one
  (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._combine_fold_tranches_within_distance`).
- **Despawn** — a Fold Tranche older than the bot's threshold leaves the queue
  and counts as discarded, never as closed
  (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._despawn_aged_tranches`).
- **Clear** — the operator's Clear discards every queued Fold Tranche but a
  marked one, and trades nothing
  (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin.clear_fold_tranches`).

A Fold Tranche also leaves the queue when a fold pays it in full, when it holds
no sale price, when a sale queues it with no units and no dollars, when its sale
dollars are spent and only wire credits remain, and when a load sweep drops it
(`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin`).

A filled Fire press removes the Fold Tranche it fired, and a self-destruct
removes every one
(`src/trading/scrumming_bot.py, in ScrummingBot._book_manual_tranche_fill`,
`src/trading/scrumming_bot.py, in ScrummingBot._book_self_destruct`).
[08-tabs/bot-swarm.md](08-tabs/bot-swarm.md#merge-combine-despawn-and-clear)
describes merge, combine, despawn and clear in full.

### Bots and what they hold

- **Scrumming Bot** — the accumulation bot, one per traded symbol
  (`src/trading/scrumming_bot.py, in ScrummingBot`).
- **Extractor Bot** — a chunked state machine rather than a scrum/fold engine
  (`src/trading/extractor_bot.py, in ExtractorBot`).
- **Smart Wire** — a capital reinforcement link between two bots.
  `src/trading/smart_wire.py, in SmartWireManager` holds the wires and one
  ledger per bot, and books each transfer as one `WireTransaction`.
- **Profit** — what a sale's proceeds hold past the dollars that buy its units
  back at the re-zero price with the buy fee. Each wire takes its share of it in
  whole cents and carries the rest
  (`src/trading/scrumming/sizing.py, in sale_profit_usd`). A Fold Tranche's
  Surplus is a different figure.
- **Phantom Bot** — a read-only observer that runs its own voting engine on one
  timeframe, keeps the summary, builds no order and holds no position
  (`src/trading/phantom_balance.py, in PhantomBot`). One manager owns each
  parent bot's set, and the coordinator weights their summaries by timeframe
  rank and answers the parent bot
  (`src/trading/phantom_balance.py, in PhantomBalanceManager`). A bot's hold on
  a quantity of an asset is the Capital claim entry.
- **Capital claim** — one bot's hold on a quantity of an asset. The registry
  answers holdings minus every other bot's claim on the same asset, never the
  caller's own
  (`src/trading/capital_reservation.py, in CapitalReservationRegistry.effective_available`).
- **Fleet** — the bots a run holds, with their wires, ledgers and tranches. All
  of it loads from `bot_state.json` through
  `src/core/state_manager.py, in StateManager`, which is the only source.

### Deciding a trade

- **Voter** — one indicator's contribution to a direction and a confidence.
  `src/trading/ta_engine.py, in VotingEngine` runs the twelve.
- **Gate chain** — the ordered checks a candidate trade passes before it fires.
  `src/trading/gate_chain.py, in GateChain` evaluates every gate for one side,
  over the inputs each tick builds once
  (`src/trading/gate_chain.py, in GateContext`). The sell chain and the buy
  chain differ, and [07-indicators.md](07-indicators.md) lists both.
- **Heikin-Ashi candle** — a smoothed price bar.
  `src/trading/indicators/landing_strip.py, in detect_landing_strip_v2` reads
  them.
- **Landing Strip** — a tightening detector,
  `src/trading/indicators/landing_strip.py, in detect_landing_strip_v2`.
- **Trade grade** — a letter per completed trade, from four scored axes:
  execution, timing, strategic and outcome
  (`src/trading/trade_grader.py, in grade_trade`). The market regime is
  recorded beside them and never scored. See
  [10-live-trade-history.md](10-live-trade-history.md).

### Getting a strategy to real money

- **Promotion pipeline** — Market Inspector, then Simulator, then Paper Trader,
  then Live. Each step is a gate rather than a mode, and
  [08-tabs/promotion-pipeline.md](08-tabs/promotion-pipeline.md) holds the
  entry and exit criteria for each.
- **Gate-latch criterion** — the Simulator's own criterion. It passes when the
  gates latch identically on the same candles as live, not when profit or trade
  count matches. See [08-tabs/simulator.md](08-tabs/simulator.md#the-gate-latch-criterion).
- **Stone Tablet** — a stored candle history a Simulator run reads.
  `src/simulator/tablet_source.py, in TabletSource` serves the candles, and
  `src/simulator/back_test.py, in walk` walks them through the live gate chain.
- **Paper Trader** — the step between Simulator and Live, defined by running the
  same logic against a real-time feed and a fake budget
  (`src/gui/paper/paper_trading_tab.py, in PaperTradingTab`). The shelved stock
  window's model defaults its Paper Trader flag to False
  (`src/gui/main_tabs/stock_main_window_surface.py, in StockMainWindowModel`).
  See [08-tabs/paper-trader.md](08-tabs/paper-trader.md).
- **Proof of Accumulation** — a competition between bots, in design. No code
  holds it, and the bar draws a PoA tab that does not open. See
  [08-tabs/proof-of-accumulation.md](08-tabs/proof-of-accumulation.md).

### The development harness

- **Archetype** — a domain quality gate under `dev_harness/harness/`. Each one
  reports one verdict
  (`dev_harness/harness/report.py, in ArchetypeReport.passed`).
- **Handoff** — the highest-numbered `ACERVATOR_HOP*.md` at the repository root,
  which `tools/hop_check.py, in newest_hop` finds and the same tool measures for
  drift.
- **Rule id** — an RN name in `unreached/core/rule_registry.py, in RULE_META`.
  No file in the tree imports the registry, and the ids bind nothing.

[11-hop-protocol-and-rules-registry.md](../reference/11-hop-protocol-and-rules-registry.md)
describes all three.

### The title page

- **Solve et coagula** — dissolve and reform, the sense the epigraph
  *Turbator aequilibrii dissolvendus reformandusque* carries on
  [01-title.md](01-title.md). No code in the tree holds the phrase.

## The operator's own words

These name a posture rather than a component. They appear in the manual because
the operator uses them, and no module implements any of them.

- **Accumulation trading** — the product category he places Acervator in:
  harvesting volatility to end holding more of the asset, rather than predicting
  a direction.
- **Conceptual hopscotch** — his name for a session hopping across a context
  boundary, which the handoff file exists to carry.
- **Ekthelius the Accumulator** — his handle.
