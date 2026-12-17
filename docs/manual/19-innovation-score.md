# Innovation Score

This part scores the platform out of 10. The score reads how much of the
platform is new to the market and how much of it works today. It reads both from
one numbered table of the platform's features, taken from the pages of this
manual. Each row says whether a competing platform offers the feature and
whether the feature works today.

## The score

The platform scores 6.8 out of 10.

| Criterion | Weight | Reading from the feature table | Out of 10 |
| --- | --- | --- | --- |
| Novelty | 1/3 | 20.5 of 39 | 5.26 |
| Implementation | 1/3 | 29.5 of 39 | 7.56 |
| Implemented novelty | 1/3 | 15.75 of 20.5 | 7.68 |
| Score | | the mean of the three | 6.8 |

```
novelty               N = 20.5 / 39          = 0.526
implementation        C = 29.5 / 39          = 0.756
implemented novelty   I = 15.75 / 20.5       = 0.768
score                 10 x (N + C + I) / 3   = 6.8
```

Of the 39 features, none of the seven platforms checked offers 12, a related
form exists for 17, and 10 are offered. 24 features work, and 3 of those are
complete. 11 work in part, and 4 do not work yet.

## How the score is calculated

The score follows the Oslo Manual 2018, the guidelines of the OECD and Eurostat
for measuring innovation. Eurostat's glossary entry
[Product innovation](https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Glossary:Product_innovation)
quotes its definition:

> A product innovation is a new or improved good or service that differs significantly from the firm's previous goods or services and that has been introduced on the market.

Eurostat's glossary entry
[Innovation](https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Glossary:Innovation)
grades how new an innovation is. An innovation is new to the enterprise, and a
product innovation does not have to be new to the market. A feature that no
competing platform offers is new to the market.

Two tests come from these definitions. A feature is new when it differs
significantly from what the market offers. A feature is introduced when it runs
in the program the operator opens.

### The three criteria

| Criterion | Weight | How a row moves it | Source |
| --- | --- | --- | --- |
| Novelty | 1/3 | A feature no platform checked offers adds 1. A feature with a related form adds 0.5. An offered feature adds 0. The sum is divided by the 39 features. | New to the market, from the glossary entry Innovation |
| Implementation | 1/3 | A complete or working feature adds 1. A partial feature adds 0.5. A feature that is not functional adds 0. The sum is divided by the 39 features. | Introduced on the market, from the glossary entry Product innovation |
| Implemented novelty | 1/3 | Each feature adds its novelty points times its implementation points. The sum is divided by the novelty sum. | New and introduced at once, as the product innovation definition asks |

The equal weights, the half points and the scale of 0 to 10 are this manual's
own. The Oslo Manual defines the terms, and it sets no score.

### The platforms checked

One public page of each platform was read for this part.

| Platform | Page read |
| --- | --- |
| 3Commas | [3commas.io](https://3commas.io/) |
| Bitsgap | [bitsgap.com](https://bitsgap.com/) |
| Freqtrade | [freqtrade.io](https://www.freqtrade.io/en/stable/) |
| Hummingbot | [hummingbot.org](https://hummingbot.org/) |
| Gunbot | [gunbot.com](https://www.gunbot.com/) |
| Pionex | [its help center](https://intercom.help/pionex/en/articles/15065306-which-bot-should-i-start-with-on-pionex) |
| Cryptohopper | [the review by Coin Bureau](https://coinbureau.com/review/cryptohopper) |

The main sites of Pionex and Cryptohopper refused the read. Pionex is read from
its help center, and Cryptohopper from a review by Coin Bureau.

A cell names the platform and its feature in the page's own words. Offered means
that a page names the same function. Related means that a page names a feature
that does the same job by a different rule. A grid bot buys and sells at fixed
price steps, and the Harvest-Fold engine holds a dollar target. Not listed means
that no page read names the function.

A platform that offers a feature its page does not name reads as not listed.
Seven platforms are not the whole market.

### The status of each feature

Each status reads the manual page that describes the feature and the open rows
of the living issue for its area.

| Status | What it means | Points |
| --- | --- | --- |
| Complete | It works, and no open row names it | 1 |
| Working | It works, and open rows refine it | 1 |
| Partial | It works, and a part the manual describes does not | 0.5 |
| Not functional | It does not work yet | 0 |

A screen's status also reads the conversion table in
[Subsystem Tabs](08-tabs.md). Its totals count 42 screens that the running
window reaches, and 35 of them render in the React build.

## The feature table

| No. | Feature | Offered by a platform checked | Working or complete |
| --- | --- | --- | --- |
| 1 | Harvest-Fold and the Scrumming Bot, [Novel Concepts](05-novel-concepts.md) entry 1 | Related: Grid Bot (3Commas); GRID Bot, which "buys lower and sells higher" (Bitsgap); Spot Grid Bot (Pionex) | Working |
| 2 | The Phantom Bot, entry 2 | Related: strategies that "use broader market context alongside shorter execution timeframes" (Gunbot) | Partial: replacing multi-screen monitoring is not built |
| 3 | The Landing Strip, entry 3 | Not listed | Working |
| 4 | Bollinger Band Travel Detection, entry 4 | Related: grid steps of a fixed size (Bitsgap, Gunbot, Pionex) | Complete |
| 5 | Position-Aware Technical Analysis, entry 5 | Not listed | Working |
| 6 | The Market Inspector: opposing pairs, swarm topologies and adopt, entry 6 | Related: Crypto-Signals (3Commas); trading signals (Cryptohopper) | Partial: the arbitrage zone draws no panel |
| 7 | Bot Swarm and the Smart Wire network with provenance, entry 7 | Not listed | Partial: deploying a pre-connected cluster from the Market Inspector is not built |
| 8 | Hunger and Satiety, entry 8 | Not listed | Working, and off on each bot until its Hunger box is ticked |
| 9 | Accumulation Shadows, entry 9 | Not listed | Working |
| 10 | The Charge Up Permission Gate, entry 10 | Not listed | Not functional: not built |
| 11 | Fold, Stack, Extractor and Shadow Tranches and the provenance queue, entry 11 | Related: DCA Bot, which "adds safety orders as the price moves against it" (Bitsgap); dollar cost averaging (Cryptohopper) | Partial: Extractor Tranches wait on the Extractor Bot, feature 33 |
| 12 | Indicator Confidence Tiers, entry 12 | Not listed | Not functional: not built as tiers |
| 13 | The Initial-Purchase-Price Floor on Folds, entry 13 | Not listed | Complete |
| 14 | The Position Ceiling and Detonation, entry 14 | Related: Multiple Take Profit (3Commas); take profit (ROI) (Freqtrade) | Working |
| 15 | Proof of Accumulation, the PoA and Quint tabs, entry 15 and [Proof of Accumulation](08-tabs/proof-of-accumulation.md) | Related: the leaderboard (Gunbot) | Not functional: drawn on the bar, and it does not open |
| 16 | The Confidence Index and goodness of fit, entry 16 | Not listed | Complete |
| 17 | Tiered strategy validation through the Market Inspector, the Simulator, the Paper Trader and Live, entry 17 and [Promotion Pipeline](08-tabs/promotion-pipeline.md) | Offered: Backtest, Dry-Run mode and Live-Trade mode (Freqtrade); Paper Trading Accounts and a pre-live testing hub (Cryptohopper) | Partial: no step hands its result to the next |
| 18 | The Live tab: bots on real venues, Fire, the gate activity and the API log, [Trading Tab](06-trading-tab.md) | Offered: Terminal and its bots (3Commas); Trading terminal (Bitsgap) | Working |
| 19 | The Indicator Voting Panel, twelve weighted voters, [Indicators](07-indicators.md) | Related: "11 indicators in bot logic" (3Commas); Double CCI RSIOMA (Gunbot); "more than 130 technical indicators" (Cryptohopper) | Working |
| 20 | The gate chain that every order passes, [Indicators](07-indicators.md) | Related: advanced risk management in bots (3Commas) | Working |
| 21 | Asset Charts, [Asset Charts](08-tabs/asset-charts.md) | Offered: Price Charts (3Commas); standard plots (Freqtrade); TradingView charts (Gunbot) | Working |
| 22 | The Simulator: Validation, Back Test and Portfolio Battery over the Stone Tablets, [Simulator](08-tabs/simulator.md) | Offered: backtesting (3Commas, Bitsgap, Freqtrade, Gunbot); backtest results (Pionex) | Partial: in the React build, a later layer that shows a venue has an empty page |
| 23 | The Paper Trader, [Paper Trader](08-tabs/paper-trader.md) | Offered: Demo mode (Bitsgap); Dry-Run mode (Freqtrade); Paper Trading Accounts (Cryptohopper) | Partial: the panel draws no votes, and no screen reads the paper log as history |
| 24 | History: venue trades with grading and gate analysis, [History](08-tabs/history.md) | Related: Trading Journal (3Commas); trading history (Freqtrade) | Working |
| 25 | The Console: the log tail and the emitter signal stream, [Console](08-tabs/console.md) | Related: control and monitor by Telegram and WebUI (Freqtrade) | Working |
| 26 | System Status: the Emitter Network and the Watchdog, [System Status](08-tabs/system-status.md) | Related: the reporting dashboard (Hummingbot) | Working |
| 27 | Settings, nine pages, [Settings](08-tabs/settings.md) | Offered: secure API connection (Bitsgap); linking the bot to an exchange by API (Cryptohopper) | Partial: the window draws no Profit Folding page and no Logging page |
| 28 | Notifications and Alerts, [Alerts](08-tabs/alerts.md) | Offered: control and monitor by Telegram (Freqtrade); push alerts (Cryptohopper) | Partial: both builds of the screen are complete, and the window opens neither |
| 29 | The Main Window: the header strip, the portfolio panels and Start All, [Portfolio Panels](08-tabs/portfolio-panels.md) | Offered: Portfolio (Bitsgap); monitor balances (Gunbot) | Working |
| 30 | The hedge, a reserve that keeps buying as a position falls, [Trading Tab](06-trading-tab.md) | Related: DCA safety orders (Bitsgap); adding to holdings at set intervals in a bear market (Cryptohopper) | Working |
| 31 | The circuit breakers, a hard or a soft trip on a fast candle, [Trading Tab](06-trading-tab.md) | Related: rules to "pause buying during adverse trends" (Gunbot) | Working |
| 32 | Self-Destruct, which sells the position and stops the bot on one press, [Trading Tab](06-trading-tab.md) | Related: Trailing Stop Loss (3Commas); stop-loss (Freqtrade); trailing stop loss (Cryptohopper) | Working |
| 33 | The Extractor Bot, which trades alternate pairs with a chunk of its parent's base currency, [Trading Tab](06-trading-tab.md) | Related: Arbitrage Bot (3Commas); BitRage arbitrage (Gunbot); Arbitrage (Pionex) | Not functional: the Trading Tab page marks it partially built and untested, and a started Extractor places no order yet |
| 34 | The AI review of the running fleet, [Settings](08-tabs/settings.md) | Offered: AI agents that "review recorded activity" (Gunbot); AI Assistant (3Commas, Bitsgap) | Partial: its trade lines read zero, because nothing writes the monitor's journal |
| 35 | Many venues on one order path, [Settings](08-tabs/settings.md) | Offered: cross-exchange automation (3Commas); 17 exchanges (Bitsgap); all major exchanges (Freqtrade); connectors to numerous exchanges (Hummingbot); 14 exchanges (Cryptohopper) | Working |
| 36 | Stocks through brokers, [Executive Summary](03-executive-summary.md) | Not listed | Partial: the platform is developed for the blockchain first, and the stock side's living issue holds 13 open rows |
| 37 | Venue sign-in with a browser, [Settings](08-tabs/settings.md) | Not listed: Gunbot and Cryptohopper name exchange API keys | Working |
| 38 | The Fleet Lock, which seals the stored keys under a passphrase, [Settings](08-tabs/settings.md) | Related: secure API connection (Bitsgap) | Working |
| 39 | The review archetypes that read every change, [Glossary](12-adr-index-and-glossary.md) | Not listed | Working |

### The code behind each feature

Each feature in the table above runs in the module and symbol below.

| No. | Code that runs it |
| --- | --- |
| 1 | `src/trading/scrumming_bot.py, in ScrummingBot.tick` |
| 2 | `src/trading/scrumming_bot.py, in ScrummingBot._refresh_phantom_lock` |
| 3 | `src/trading/indicators/bb_proximity.py, in bb_tolerance_reading` |
| 4 | `src/trading/otd_math.py, in DistanceSettings.distance_at_band` |
| 5 | `src/trading/ta_engine.py, in two_indicator_ceiling` |
| 6 | `src/trading/market_inspector.py, in MarketInspector._find_opposing_pairs`; the arbitrage zone, `src/gui/main_tabs/market_inspector_surface.py, in arbitrage_text` |
| 7 | `src/trading/scrumming/sizing.py, in wire_credit_tranches` |
| 8 | `src/trading/scrumming_bot.py, in ScrummingBot._count_hunger_candle` |
| 9 | `src/trading/scrumming/shadow.py, in ShadowTrancheMixin._tick_shadow` |
| 10 | `src/trading/gate_chain.py, in build_scrumming_fold_chain`, which holds no tranche gate |
| 11 | `src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._queue_sale_tranches` |
| 12 | `src/trading/ta_engine.py, in new_bot_weights`, one weight for each indicator |
| 13 | `src/trading/scrumming/sizing.py, in tranche_rebuy_price` |
| 14 | `src/trading/scrumming/sizing.py, in fold_size_taper` |
| 15 | `src/gui/main_tabs/main_window_surface.py, in INACTIVE_TABS` |
| 16 | `src/trading/indicators/types.py, in Signal.weighted_score` |
| 17 | `src/gui/main_tabs/main_window_surface.py, in CANONICAL_TAB_ORDER` |
| 18 | `src/gui/react_trading_tab.py, in TradingTabReact.run_press` |
| 19 | `src/trading/ta_engine.py, in VotingEngine._aggregate` |
| 20 | `src/trading/gate_chain.py, in build_scrumming_scrum_chain` |
| 21 | `src/gui/main_tabs/charts_tab.py, in ChartsTabMixin._build_charts_tab` |
| 22 | `src/gui/main_tabs/simulator_tab.py, in SimulatorTabMixin._build_simulator_tab` |
| 23 | `src/gui/paper/paper_trading_tab.py, in PaperTradingTab` |
| 24 | `src/exchange/history_read_contract.py, in STATUS_TEXT` |
| 25 | `src/gui/main_window.py, in MainWindow._drain_signals` |
| 26 | `src/gui/main_tabs/system_status_tab_surface.py, in view_model` |
| 27 | `src/gui/settings_dialog.py, in SettingsDialog.__init__` |
| 28 | `src/gui/alerts_tab.py, in AlertsTab._toggle_route` |
| 29 | `src/gui/main_tabs/header_strip.py, in HeaderStripMixin._build_header_strip` |
| 30 | `src/trading/scrumming_bot.py, in ScrummingBot._tick_hedge_replenish` |
| 31 | `src/trading/scrumming/circuit_breakers.py, in CircuitBreakerMixin._check_circuit_breakers` |
| 32 | `src/trading/scrumming_bot.py, in ScrummingBot.self_destruct` |
| 33 | `src/trading/extractor_bot.py, in ExtractorBot` |
| 34 | `src/trading/live_monitor.py, in LiveMonitor.analyze` |
| 35 | `src/exchange/ccxt_connector.py, in CCXTConnector.place_order` |
| 36 | `src/stocks/alpaca_connector.py, in AlpacaConnector.get_quote` |
| 37 | `src/trading/ata_spm_signin.py, in LoopbackReceiver.wait` |
| 38 | `src/gui/settings_dialog.py, in SettingsDialog._clear_fleet_lock` |
| 39 | `dev_harness/harness/report.py, in ArchetypeReport.passed` |

## Progress since 9.0

| Score | What it assessed | How it was set |
| --- | --- | --- |
| 9.0 | The first assessment, beside the position-aware reading of momentum and the Phantom Balance simulation | Judgement, with no category scores kept |
| 8.3 | The same round's report: ten categories, Strategy Originality at 9.5 and Production Readiness at 6.5 among them | The mean of ten judgement scores, 8.35 |
| 9.4 | Simulation results across asset classes, the Smart Wire network, and the MR Inspector with the Boosted Fold | Judgement, with no category scores kept |
| 9.8 | Band Travel Detection, beside Production Readiness at 7.5 | Judgement, with no category scores kept |
| 9.9 | The hedge rebalance, and the Innovation Assessment section of the earlier manual: thirteen categories | Judgement; the mean of its thirteen categories is 9.19 |
| 6.8 | The 39 features of the platform today, against seven platforms | Computed from the feature table |

No score of 9.6 is recorded.

The earlier figures are judgement scores, one for each category, each with a
line that gives its basis. No category carries a weight, no competitor page is
cited, and no reading says whether a feature runs. This part computes its figure
from the feature table. The totals therefore sit on two scales, and the table
below reads each category of the 9.9 assessment on today's features.

| Category in the 9.9 assessment | Score then | Feature today | Reading today |
| --- | --- | --- | --- |
| Strategy Originality | 9.5 | 1 | Related; working |
| Cross-Asset Validation | 10.0 | 22 | Offered; partial |
| Smart Wire Network | 9.5 | 7 | Not listed; partial |
| Band Travel Detection | 9.5 | 4 | Related; complete |
| Compound Profit Folding | 9.5 | 1, its growth cap | Related; working |
| MR Inspector and Boost Fold | 9.0 | 6, the nearest feature | Related; partial |
| Hedge Rebalance | 9.5 | 30 | Related; working |
| AI Integration | 9.0 | 34 | Offered; partial |
| Multi-TF Coordination | 9.0 | 2 | Related; partial |
| Position-Aware TA | 9.0 | 5 | Not listed; working |
| Landing Strip Detection | 9.0 | 3 | Not listed; working |
| BB Bullseye Check | 9.0 | none | No bot offers it now |
| Production Readiness | 8.0 | the Implementation criterion | 7.56 |

The 9.9 assessment's table is in Japanese, and these names translate it. No bot
offers BB Bullseye Check now, `src/trading/container/config.py, in _sanitize_deprecated_kwargs`.
