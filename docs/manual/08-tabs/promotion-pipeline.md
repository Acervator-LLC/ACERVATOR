# The Promotion Pipeline

This reference page tells you how a strategy moves toward real money. Here a strategy is a set of bots, one for each market, and any Smart Wires between them. It can pass through four steps: the Market Inspector, the Simulator, the Paper Trader and Live. On the tab bar, they are Inspector, Sim, Paper and Live.

Code: `src/gui/main_window.py, in MainWindow._setup_ui`; `src/gui/main_tabs/main_window_surface.py, in CANONICAL_TAB_ORDER`

The Market Inspector proposes a strategy. The Simulator tests it on past candles. The Paper Trader tests it on live prices, with money that is not real. Live trades it with real money.

Code: `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._build_market_inspector_tab`; `src/gui/main_tabs/simulator_tab.py, in SimulatorTabMixin._build_simulator_tab`; `src/gui/main_tabs/paper_trader_tab.py, in PaperTraderTabMixin._build_paper_trader_tab`; `src/gui/main_tabs/trading_tab.py, in TradingTabMixin._build_trading_tab`

Today only the Market Inspector hands a strategy on, and it hands it to each of the other three steps. The Simulator and the Paper Trader hand nothing on. Each of them can copy Live's saved bots with its Import Live Fleet button.

Code: `src/gui/main_tabs/market_inspector_tab.py, in MarketInspectorTabMixin._build_market_inspector_tab`; `src/simulator/fleet_source.py, in FleetSource.import_live_fleet`; `src/paper/fleet_source.py, in PaperFleetSource.import_live_fleet`

```mermaid
flowchart LR
    MI["Market Inspector<br/>proposes a strategy"]
    SIM["Simulator<br/>tests it on past candles"]
    PAP["Paper Trader<br/>tests it on live prices"]
    LIVE["Live<br/>trades it with real money"]

    MI -->|Push to Sim| SIM
    MI -->|Push to Paper| PAP
    MI -. "Adopt" .-> LIVE
    LIVE -->|Import Live Fleet| SIM
    LIVE -->|Import Live Fleet| PAP
```

Code: `src/gui/main_window.py, in MainWindow._push_candidate_to_sim`; `src/gui/main_window.py, in MainWindow._push_candidate_to_paper`; `src/gui/main_window.py, in MainWindow._adopt_topology_proposal`; `src/simulator/fleet_source.py, in FleetSource.import_live_fleet`; `src/paper/fleet_source.py, in PaperFleetSource.import_live_fleet`

## What each step contributes

Each step reads its own prices and gives you its own result. Only Live spends real money.

Code: `src/simulator/tablet_source.py, in TabletSource`; `src/paper/paper_exchange.py, in PaperExchange`; `src/trading/bot_container.py, in BotContainer.guarded_place_order`

| Step | What it reads | What it gives you | Code |
| --- | --- | --- | --- |
| Market Inspector | The daily and weekly candles of the 100 busiest markets on one exchange, and the list of bots | Two kinds of strategy. An opposing pair is two markets that move against each other. A Bot Swarm topology is a group of bots joined by Smart Wires. | `src/exchange/market_inspector_fetcher.py, in DEFAULT_TOP_N`; `src/trading/market_inspector.py, in MarketInspector._find_opposing_pairs`; `src/trading/topology_proposals.py, in detect_all_topologies` |
| Simulator | Stone Tablets, the stored past candles of each market. It fetches the candles a tablet lacks from the exchange. | Validation runs the gate chains again on the candle of each recorded trade, and sets its gate lights beside the lights Live recorded. Back Test runs Live's own bots together over the stored candles, and Portfolio Battery walks each bot over them. | `src/simulator/tablet_source.py, in TabletSource`; `src/simulator/validation.py, in _validate`; `src/simulator/live_run.py, in run_fleet`; `src/simulator/back_test.py, in walk` |
| Paper Trader | The live prices of each bot's exchange, read every 5 seconds, and a paper budget, which is not real money | Paper trades, each written to the paper log | `src/paper/paper_exchange.py, in PaperExchange`; `src/paper/paper_run.py, in TICK_INTERVAL_S`; `src/paper/fake_balance.py, in opening_ledger`; `src/paper/paper_log.py, in append_row` |
| Live | The exchange: its prices, its balances and its fills | Real orders. Each bot also checks the units it holds against the exchange's balance. | `src/trading/bot_container.py, in BotContainer.guarded_place_order`; `src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._audit_holdings` |

## How a strategy moves between the steps

Each hand-off starts with a press. The table gives each press, the step it starts from, the step it reaches and what it makes.

Code: `src/gui/main_tabs/market_inspector_surface.py, in candidate_push_actions`; `src/gui/market_inspector_topologies.py, in TopologyPreviewDialog`

| Press | From | To | What it does | Code |
| --- | --- | --- | --- | --- |
| Push to Sim | Market Inspector | Simulator | Adds one simulated bot for each market to the Back Test fleet, with the Smart Wires between them. The Sim tab then shows Back Test. | `src/gui/main_window.py, in MainWindow._push_candidate_to_sim`; `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.push_to_back_test` |
| Push to Paper | Market Inspector | Paper Trader | Makes one idle paper bot for each market, with the Smart Wires between them | `src/gui/main_window.py, in MainWindow._push_candidate_to_paper`; `src/paper/fleet_source.py, in PaperFleetSource.push_candidate` |
| Adopt | Market Inspector | Live | Opens the Bot Wizard for each new bot, then draws the Smart Wires between the live bots | `src/gui/main_window.py, in MainWindow._adopt_topology_proposal` |
| Import Live Fleet | Live | Simulator | Copies the saved live bots of one exchange into the fleet of the run mode the Sim tab shows. Each copy is idle. | `src/simulator/fleet_source.py, in FleetSource.import_live_fleet` |
| Import Live Fleet | Live | Paper Trader | Copies the saved live bots of one exchange into the paper fleet. Each copy is idle. | `src/paper/fleet_source.py, in PaperFleetSource.import_live_fleet` |

An open entry in the Opposing Trades zone carries Push to Sim and Push to Paper. The preview of a Bot Swarm topology carries the same two buttons, and Adopt. Only a topology can go straight to Live.

Code: `src/gui/main_tabs/market_inspector_surface.py, in pair_entry`; `src/gui/market_inspector_topologies.py, in TopologyPreviewDialog`

A Market Inspector press hands the strategy on with the exchange that the last Refresh scan read. A strategy that names no exchange makes no bot, and one line in the Trading Gate Activity pane says why.

Code: `src/gui/main_tabs/market_inspector_surface.py, in stamped_candidate`; `src/trading/ata_spm.py, in candidate_venue`

The Simulator and the Paper Trader take a strategy whole or not at all. When they cannot make one of its bots or wires, they make nothing. [Push to the Simulator, the Paper Trader and Live](market-inspector.md#push-to-the-simulator-the-paper-trader-and-live) gives each refusal.

Code: `src/gui/simulator/sim_trading_tab.py, in SimTradingTab.push_to_back_test`; `src/paper/fleet_source.py, in PaperFleetSource.push_candidate`

Both builds take the same path. The React build's Market Inspector uses the Qt build's code for each press.

Code: `src/gui/react_market_inspector_tab.py, in MarketInspectorReactTab`; `src/gui/react_market_inspector_tab.py, in TopologiesPaneHost.act`

Import Live Fleet reads the live fleet file and writes nothing to it. [The Simulator page](simulator.md) and [the Paper Trader page](paper-trader.md) describe the button on each tab.

Code: `src/simulator/fleet_source.py, in FleetSource.stored_records`; `src/paper/fleet_source.py, in PaperFleetSource.stored_records`

## One logic, three data sources

Live, the Paper Trader and the Simulator decide a trade the same way. A gate chain is a list of checks, and a bot trades only when its chain lets the trade through. All three use the same two chains: the Scrum chain before a sale, and the Fold chain before a buy. All three size an order with the same sizing code.

Code: `src/trading/gate_chain.py, in build_scrumming_scrum_chain`; `src/trading/gate_chain.py, in build_scrumming_fold_chain`; `src/trading/scrumming/sizing.py, in sized_order`

A Live bot builds the two chains once, when the program sets the bot up.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.__init__`

```python
        self._scrum_chain = build_scrumming_scrum_chain()
        self._fold_chain = build_scrumming_fold_chain()
```

The Simulator and the Paper Trader build the same two chains through one function, at each check.

Code: `src/simulator/validation.py, in latch`

```python
def latch(context: GateContext) -> dict:
    """The shipped scrum and fold chains evaluated on ``context``, with each
    refusal an override replaced named per side, and each blocked gate's name."""
    scrum = build_scrumming_scrum_chain().evaluate(context)
    fold = build_scrumming_fold_chain().evaluate(context)
```

Each step runs its own loop around this shared code. A Back Test checks Live's bots together at each candle close of the run's clock. A Portfolio Battery walks each bot over stored candles. Both run as fast as the computer allows. The Paper Trader checks each running paper bot every 5 seconds, as a Live bot does.

Code: `src/simulator/live_run.py, in TabletBlocks`; `src/simulator/back_test.py, in walk`; `src/paper/paper_run.py, in PaperRunner.advance`; `src/paper/paper_run.py, in TICK_INTERVAL_S`; `src/exchange/fleet_clock.py, in BLOCK_S`

The three steps differ in where the prices and the money come from. The Simulator and the Paper Trader cannot reach a live bot, and neither sends an order to any exchange.

Code: `src/gui/main_tabs/simulator_tab.py, in SimulatorTabMixin._build_simulator_tab`; `src/gui/main_tabs/paper_trader_tab.py, in PaperTraderTabMixin._build_paper_trader_tab`; `src/paper/paper_exchange.py, in PaperExchange`

## The dashed edge

The dashed line in the diagram is Adopt. Adopt is the one hand-off that skips the Simulator and the Paper Trader. It makes real bots and real Smart Wires on the live fleet.

Code: `src/gui/main_window.py, in MainWindow._adopt_topology_proposal`

Before Adopt makes anything, a box asks you to confirm. It opens with the proposal's name, the count of new bots with their combined Target Balance, and the count of wires to draw.

Code: `src/gui/main_window.py, in MainWindow._adopt_topology_proposal`

```python
            summary_lines = [
                f"Adopt proposal: {proposal.get('title', 'topology')}",
                "",
                f"New bots to create: {new_count} (${new_budget:,.0f} total)",
                f"Wires to draw: {len(wires)}",
            ]
```

The box then lists each proposed wire that already exists, with its old rate and its new one. It lists up to 12, and counts the rest. When it lists any, it says the old rates go to a snapshot file before anything changes.

Code: `src/gui/main_window.py, in MainWindow._topology_wire_collisions`; `src/gui/main_window.py, in MainWindow._snapshot_wires_for_adopt`

```python
def _topology_wire_collisions(
    self, wires: list, asset_to_bot: dict
) -> list[dict]:
    """Return one dict per proposal wire whose bot pair is already wired."""
```

Adopt makes nothing until you press OK. Then the Bot Wizard opens for each new bot. A cancel in any wizard stops the adopt, and it draws no wire. The bots made before the cancel stay, and the Trading Gate Activity pane names them.

Code: `src/gui/main_window.py, in MainWindow._adopt_topology_proposal`; `src/gui/main_window.py, in MainWindow._report_adopt_orphans`

While the saved fleet is sealed, Adopt makes nothing. A box says to unlock the fleet first, on the User tab of Settings. [Adopt](market-inspector.md#adopt) on the Market Inspector page says more.

Code: `src/gui/main_window.py, in MainWindow._refuse_while_sealed`; `src/gui/main_tabs/main_window_surface.py, in FLEET_SEALED_CREATE_TEXT`

## Where the chain breaks today

No step hands its result to the next step. The Simulator hands nothing to the Paper Trader or to Live, and the Paper Trader hands nothing to Live. No button on the Sim tab or the Paper tab sends a strategy on.

Code: `src/gui/main_tabs/simulator_tab_surface.py, in ACTION_TOOLTIPS`; `src/gui/paper/paper_trading_tab_surface.py, in CORNER_BUTTONS`

Each test step keeps its own fleet in its own file. The Simulator saves the sim fleet file, and the Paper Trader saves the paper fleet file. Live reads neither file.

Code: `src/simulator/fleet_source.py, in FleetSource.save`; `src/paper/fleet_source.py, in PaperFleetSource.save`

[The manual's parts](../04-manual-parts.md) list two more hand-offs for the Simulator: to the Paper Trader, and to Live. Neither is built.

Code: `src/gui/main_tabs/simulator_tab_surface.py, in ACTION_TOOLTIPS`

A paper trade goes to the paper log. No screen reads that log as history yet, so no screen grades a paper trade. [Paper History](history.md#paper-history) on the History page says the same.

Code: `src/paper/paper_log.py, in append_row`; `src/paper/paper_paths.py, in paper_trader_log_path`

Back to [the subsystem index](README.md).
